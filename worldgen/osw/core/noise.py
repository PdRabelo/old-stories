"""Ruído determinístico: A ESPECIFICAÇÃO. O Java (com.oldstories.worldgen.Noise) faz as mesmas contas,
na mesma ordem, com inteiros de 64 bits e double. Mudou aqui, muda lá; o golden.json confere.

Ruído de gradiente 2D (estilo Perlin) sobre uma grade inteira:
  hash(ix, iz, seed)  = splitmix64(seed ^ (ix * K1) ^ (iz * K2))           (aritmética mod 2^64)
  gradiente           = ((h & 0xFFFF) / 32768 - 1, ((h >> 16) & 0xFFFF) / 32768 - 1)
  fade(t)             = t*t*t*(t*(t*6 - 15) + 10)
  perlin(x, z)        = bilinear dos 4 produtos gradiente·offset, pesos fade(fx), fade(fz)
  fbm(x, z)           = soma_o gain^o * perlin(x * f * 2^o, z * f * 2^o, seed + o) / soma_o gain^o
                        com f = 1 / wavelength

Ruído 3D (cavernas, W5), mesma ideia com três eixos:
  hash3(ix, iy, iz, seed) = splitmix64(seed ^ (ix * K1) ^ (iy * K3) ^ (iz * K2))
  gradiente               = três campos de 16 bits (bits 0, 16 e 32), cada um / 32768 - 1
  perlin3                 = trilinear dos 8 produtos, pesos fade(fx), fade(fy), fade(fz) (ordem: x, depois z, depois y)
  fbm3                    = como o fbm, com seed + o por oitava

Só operações exatas em IEEE 754 (soma, produto, floor). Nada de sin, exp ou pow aqui: o Java daria
outra última casa decimal.
"""

from __future__ import annotations

import numpy as np

MASK = (1 << 64) - 1
K1 = np.uint64(0x9E3779B97F4A7C15)
K2 = np.uint64(0xC2B2AE3D27D4EB4F)
K3 = np.uint64(0x165667B19E3779F9)
M1 = np.uint64(0xBF58476D1CE4E5B9)
M2 = np.uint64(0x94D049BB133111EB)
S30, S27, S31, S16, S32 = np.uint64(30), np.uint64(27), np.uint64(31), np.uint64(16), np.uint64(32)
LOW16 = np.uint64(0xFFFF)


def to_signed(seed: int) -> int:
    """Seed sem sinal de 64 bits -> long do Java (o que vai no JSON)."""
    seed &= MASK
    return seed - (1 << 64) if seed >= 1 << 63 else seed


def _u64(seed: int) -> np.uint64:
    return np.uint64(seed & MASK)


def hash2(ix, iz, seed: int):
    """ix, iz: arrays int64. Devolve uint64."""
    with np.errstate(over="ignore"):
        a = np.asarray(ix, dtype=np.int64).astype(np.uint64) * K1
        b = np.asarray(iz, dtype=np.int64).astype(np.uint64) * K2
        h = _u64(seed) ^ a ^ b
        h = (h ^ (h >> S30)) * M1
        h = (h ^ (h >> S27)) * M2
        h = h ^ (h >> S31)
    return h


def _grad_dot(ix, iz, seed, dx, dz):
    h = hash2(ix, iz, seed)
    gx = (h & LOW16).astype(np.float64) / 32768.0 - 1.0
    gz = ((h >> S16) & LOW16).astype(np.float64) / 32768.0 - 1.0
    return gx * dx + gz * dz


def fade(t):
    return t * t * t * (t * (t * 6.0 - 15.0) + 10.0)


PEDACO = 1 << 15          # pontos por vez: as contas intermediárias cabem no cache do processador


def perlin(x, z, seed: int):
    x = np.asarray(x, dtype=np.float64)
    z = np.asarray(z, dtype=np.float64)
    if x.size <= PEDACO or x.shape != z.shape:
        return _perlin(x, z, seed)
    out = np.empty(x.size)
    xr, zr = x.ravel(), z.ravel()
    for i in range(0, x.size, PEDACO):
        out[i:i + PEDACO] = _perlin(xr[i:i + PEDACO], zr[i:i + PEDACO], seed)
    return out.reshape(x.shape)


def _gradientes(ix, iz, seed):
    """Os gradientes dos nós da malha que os pontos usam, sorteados uma vez cada, e o índice do nó de cada ponto.
    None quando a malha é maior que os pontos (onda curta ou pontos espalhados): aí sai mais barato sortear por ponto."""
    if ix.size < 64:
        return None
    x0, z0 = int(ix.min()), int(iz.min())
    largo, fundo = int(ix.max()) - x0 + 2, int(iz.max()) - z0 + 2
    if largo * fundo > ix.size:
        return None
    nx, nz = np.meshgrid(np.arange(x0, x0 + largo), np.arange(z0, z0 + fundo))
    h = hash2(nx, nz, seed).ravel()
    gx = (h & LOW16).astype(np.float64) / 32768.0 - 1.0
    gz = ((h >> S16) & LOW16).astype(np.float64) / 32768.0 - 1.0
    return gx, gz, (iz - z0) * largo + (ix - x0), largo


def _perlin(x, z, seed: int):
    fx0 = np.floor(x)
    fz0 = np.floor(z)
    ix = fx0.astype(np.int64)
    iz = fz0.astype(np.int64)
    fx = x - fx0
    fz = z - fz0
    malha = _gradientes(ix, iz, seed)
    if malha is None:
        n00 = _grad_dot(ix, iz, seed, fx, fz)
        n10 = _grad_dot(ix + 1, iz, seed, fx - 1.0, fz)
        n01 = _grad_dot(ix, iz + 1, seed, fx, fz - 1.0)
        n11 = _grad_dot(ix + 1, iz + 1, seed, fx - 1.0, fz - 1.0)
    else:
        gx, gz, k, largo = malha
        fx1, fz1 = fx - 1.0, fz - 1.0
        n00 = gx[k] * fx + gz[k] * fz
        n10 = gx[k + 1] * fx1 + gz[k + 1] * fz
        n01 = gx[k + largo] * fx + gz[k + largo] * fz1
        n11 = gx[k + largo + 1] * fx1 + gz[k + largo + 1] * fz1
    u = fade(fx)
    v = fade(fz)
    a = n00 + (n10 - n00) * u
    b = n01 + (n11 - n01) * u
    return a + (b - a) * v


def fbm(x, z, seed: int, wavelength: float, octaves: int = 1, gain: float = 0.5):
    """Soma de oitavas normalizada (valor típico em [-0.7, 0.7], limite teórico [-1, 1])."""
    x = np.asarray(x, dtype=np.float64)
    z = np.asarray(z, dtype=np.float64)
    f = 1.0 / wavelength
    total = np.zeros(np.broadcast(x, z).shape)
    amp = 1.0
    norm = 0.0
    for o in range(octaves):
        total = total + amp * perlin(x * f, z * f, (seed + o) & MASK)
        norm = norm + amp
        amp = amp * gain
        f = f * 2.0
    return total / norm


def hash3(ix, iy, iz, seed: int):
    with np.errstate(over="ignore"):
        a = np.asarray(ix, dtype=np.int64).astype(np.uint64) * K1
        b = np.asarray(iy, dtype=np.int64).astype(np.uint64) * K3
        c = np.asarray(iz, dtype=np.int64).astype(np.uint64) * K2
        h = _u64(seed) ^ a ^ b ^ c
        h = (h ^ (h >> S30)) * M1
        h = (h ^ (h >> S27)) * M2
        h = h ^ (h >> S31)
    return h


def _grad_dot3(ix, iy, iz, seed, dx, dy, dz):
    h = hash3(ix, iy, iz, seed)
    gx = (h & LOW16).astype(np.float64) / 32768.0 - 1.0
    gy = ((h >> S16) & LOW16).astype(np.float64) / 32768.0 - 1.0
    gz = ((h >> S32) & LOW16).astype(np.float64) / 32768.0 - 1.0
    return gx * dx + gy * dy + gz * dz


def perlin3(x, y, z, seed: int):
    x = np.asarray(x, dtype=np.float64)
    y = np.asarray(y, dtype=np.float64)
    z = np.asarray(z, dtype=np.float64)
    fx0, fy0, fz0 = np.floor(x), np.floor(y), np.floor(z)
    ix, iy, iz = fx0.astype(np.int64), fy0.astype(np.int64), fz0.astype(np.int64)
    fx, fy, fz = x - fx0, y - fy0, z - fz0
    u, v, w = fade(fx), fade(fy), fade(fz)
    lay = []
    for k in (0, 1):
        oy = fy - k
        n00 = _grad_dot3(ix, iy + k, iz, seed, fx, oy, fz)
        n10 = _grad_dot3(ix + 1, iy + k, iz, seed, fx - 1.0, oy, fz)
        n01 = _grad_dot3(ix, iy + k, iz + 1, seed, fx, oy, fz - 1.0)
        n11 = _grad_dot3(ix + 1, iy + k, iz + 1, seed, fx - 1.0, oy, fz - 1.0)
        a = n00 + (n10 - n00) * u
        b = n01 + (n11 - n01) * u
        lay.append(a + (b - a) * w)
    return lay[0] + (lay[1] - lay[0]) * v


def fbm3(x, y, z, seed: int, wavelength: float, octaves: int = 1, gain: float = 0.5):
    x = np.asarray(x, dtype=np.float64)
    y = np.asarray(y, dtype=np.float64)
    z = np.asarray(z, dtype=np.float64)
    f = 1.0 / wavelength
    total = np.zeros(np.broadcast(x, y, z).shape)
    amp = 1.0
    norm = 0.0
    for o in range(octaves):
        total = total + amp * perlin3(x * f, y * f, z * f, (seed + o) & MASK)
        norm = norm + amp
        amp = amp * gain
        f = f * 2.0
    return total / norm


def ridged(x, z, seed: int, wavelength: float, octaves: int = 3, gain: float = 0.5):
    """Ruído de cristas (só na ferramenta, não vai para o Java): 1 nas cristas, ~0 nos vales."""
    r = 1.0 - np.abs(fbm(x, z, seed, wavelength, octaves, gain)) * 1.6
    return np.clip(r, 0.0, 1.0)
