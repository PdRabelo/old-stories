"""Pedra no ar (MESA_RELEVO.md, R2): arcos, beirais e cogumelos de pedra.

O relevo é um mapa de alturas (um chão por coluna) e as câmaras tiram pedra de dentro dele; estes pincéis põem pedra
onde é ar. Cada item vira uma forma 3D (campo de distância + ruído 3D), assentada no chão e vestida com a pele das
paredes (parede.py) nas faces e um bloco de topo (grama, musgo) onde fica de cara para o céu. Vai ao jogo como peça
(template sem ar, `reserve: false`, o caminho das árvores): o Java não muda. No relevo os pincéis não mexem
(como a câmara); a prévia, o chão (sem árvore nem planta embaixo) e o pacote leem a forma daqui.

    - id: arco_do_vale
      pincel: arco
      pontos: [[x1, z1], [x2, z2]]   # os dois pés (o arco vai de um ao outro; pés em alturas diferentes = ponte de pedra)
      vao: 28                        # altura livre debaixo do meio, acima do pé mais alto (ou `topo: y` do alto do arco)
      grossura: 9                    # espessura de cima a baixo no meio
      largura: 12                    # espessura de lado (o arco visto de cima)
      pe: 2.0                        # o pé engrossa até tantas vezes (padrão 2)
      curva: 0.6                     # 0.4 = ombros cheios, quase meia-lua; 1.0 = ogiva
      aspero: 2.5                    # ruído da rocha, em blocos (padrão 2.5)
      soltas: [[x, z, 2.5], ...]     # opcional: pedras caídas dele, [onde, raio]: sem elas o arco parece trazido de fora
      luzes: [[0.5, 3]]              # opcional: lanterna pendurada do teto do vão, [onde entre os pés, elos de corrente]

    - id: beiral_da_gaveta
      pincel: beiral
      pontos: [[x, z], ...]          # a beira do paredão, na linha onde o chão de cima acaba
      avanco: 12                     # quanto o lábio sai para o vazio (varia com o ruído entre 55% e 100%)
      grossura: 7                    # espessura na raiz (afina até a ponta)
      lado: auto                     # auto = para o lado mais baixo; ou esquerda / direita (andando pelos pontos)
      y: 200                         # opcional: o y do bloco de cima do lábio (padrão: o chão de cima, ponto a ponto)

    - id: cogumelos_do_campo
      pincel: cogumelo
      pontos: [[x, z], ...]          # um cogumelo de pedra em cada ponto
      altura: [14, 22]               # o pé acima do chão (número ou faixa sorteada por ponto)
      raio_pe: 3.5                   # raio do pé no chão
      cintura: 0.55                  # o pé afina até tanto do raio, a 2/3 da altura
      chapeu: [8, 11]                # raio do chapéu
      chapeu_altura: 5               # espessura do chapéu
      inclina: 3                     # a ponta pende até tantos blocos

    - id: cipos_da_face
      pincel: cipo
      pontos: [[x, z], ...]          # perto de uma face: a cortina pende das colunas de parede a até `raio` dali
      raio: 9                        # o tamanho da cortina em volta de cada ponto (varia com o ruído)
      parede_min: 8                  # só pende de face com pelo menos tantos blocos de altura
      chega: 0.4                     # fração das colunas que descem até 1-2 blocos do chão (dá para subir)

O `cipo` não é pedra: é trepadeira de verdade (minecraft:vine, escalável) presa à face (a propriedade do lado da
parede ligada), da crista para baixo, em comprimentos desiguais. Vai ao jogo como peça, como as rochas.

Comuns: `pele` (nome de uma parede do vegetacao/chao.yaml; padrão: estratos de pedra cinza), `topo_bloco` (pesos do
bloco de cima; padrão grama com musgo), `enterra` (quantos blocos a forma desce no chão: 3).
"""

from __future__ import annotations

import json
import math
from dataclasses import dataclass, field

import numpy as np

from osw.core.noise import fbm3

PINCEIS_ROCHA = ("arco", "beiral", "cogumelo", "cipo")
ENTERRA = 3
ROCHA_PADRAO = {"faixas": [{"blocos": {"minecraft:stone": 3, "minecraft:andesite": 2}, "altura": 4},
                           {"blocos": {"minecraft:tuff": 2, "minecraft:stone": 1}, "altura": 2},
                           {"blocos": {"minecraft:andesite": 2, "minecraft:cobblestone": 1}, "altura": 3}],
                "ondula": 2, "manchas": {"minecraft:mossy_cobblestone": 1, "minecraft:cobblestone": 1},
                "manchas_frac": 0.08}
TOPO_PADRAO = {"minecraft:grass_block": 4, "minecraft:moss_block": 1}
FBM3_NORM = 2.2          # fbm3 de 3 oitavas tem desvio ~0.15: assim fica ~0.33, como o fbm 2D da campo.py


class ErroRocha(ValueError):
    pass


def eh_rocha(it: dict) -> bool:
    return it.get("pincel") in PINCEIS_ROCHA


def _faixa(v, r: float):
    if isinstance(v, (list, tuple)):
        return float(v[0]) + (float(v[1]) - float(v[0])) * r
    return float(v)


def _semente(it: dict, *extra) -> int:
    from osw.core.seeds import seed
    return seed("rocha", it["id"], *extra) & 0x7FFFFFFF


def _r01(it, *extra) -> float:
    return (_semente(it, *extra) % 100003) / 100003.0


def _ruido(it, X, Y, Z, comp=9.0):
    return np.clip(fbm3(X + 0.5, Y + 0.5, Z + 0.5, _semente(it, "ruido"), comp, 3) * FBM3_NORM, -1.5, 1.5)


# ------------------------------------------------------------------ o chão

class Chao:
    """O primeiro ar de cada coluna (int), com a borda repetida fora da grade. `h` é a altura fina [z, x] local."""

    def __init__(self, h: np.ndarray, x0: int = 0, z0: int = 0):
        self.hi = np.ceil(np.asarray(h) - 0.5).astype(np.int64)
        self.x0, self.z0 = int(x0), int(z0)

    def __call__(self, xs, zs):
        nz, nx = self.hi.shape
        i = np.clip(np.asarray(xs, np.int64) - self.x0, 0, nx - 1)
        j = np.clip(np.asarray(zs, np.int64) - self.z0, 0, nz - 1)
        return self.hi[j, i]

    def topo_em(self, x, z, r=2) -> int:
        """O chão de cima perto de (x, z): o maior primeiro ar num quadrado de 2r+1 (a beira não puxa para baixo)."""
        xs, zs = np.meshgrid(np.arange(-r, r + 1) + int(round(x)), np.arange(-r, r + 1) + int(round(z)))
        return int(self(xs, zs).max())

    def pe_em(self, x, z, r=3) -> int:
        """O chão debaixo de um pé: a mediana num quadrado de 2r+1 (o pé num degrau não sobe no degrau)."""
        xs, zs = np.meshgrid(np.arange(-r, r + 1) + int(round(x)), np.arange(-r, r + 1) + int(round(z)))
        return int(np.median(self(xs, zs)))


# ------------------------------------------------------------------ a caixa de cada forma (antes do chão)

def caixa(it: dict) -> tuple[int, int, int, int]:
    """(x0, z0, x1, z1) locais que a forma pode ocupar (inclusive)."""
    p = np.asarray(it["pontos"], float).reshape(-1, 2)
    pc = it["pincel"]
    asp = float(it.get("aspero", 2.5)) * 1.6 + 2
    if pc == "arco":
        r = max(float(it.get("largura", 12)), float(it.get("grossura", 9))) / 2 * float(it.get("pe", 2.0)) + asp
    elif pc == "beiral":
        r = float(it.get("avanco", 12)) + 8 + asp
    elif pc == "cipo":
        r = float(it.get("raio", 9)) * 1.4 + 2
    else:
        ch = it.get("chapeu", 9)
        r = max(ch) if isinstance(ch, (list, tuple)) else float(ch)
        r = r * 1.15 + float(it.get("inclina", 3)) + asp
    q = [(x, z, r) for x, z in p] + [(x, z, 1.5 * s + 3) for x, z, s in it.get("soltas") or []]
    return (int(math.floor(min(x - s for x, _, s in q))), int(math.floor(min(z - s for _, z, s in q))),
            int(math.ceil(max(x + s for x, _, s in q))), int(math.ceil(max(z + s for _, z, s in q))))


def _grade(x0, z0, x1, z1, y0, y1):
    X, Y, Z = np.meshgrid(np.arange(x0, x1 + 1), np.arange(y0, y1 + 1), np.arange(z0, z1 + 1), indexing="ij")
    return X.ravel(), Y.ravel(), Z.ravel()


def _min_dist_curva(P, C, chunk=60000):
    """Para cada ponto de P [n, 3], a menor distância à polilinha C [m, 3] e o índice fracionário (i + t)."""
    a, b = C[:-1], C[1:]
    ab = b - a
    L2 = np.maximum((ab ** 2).sum(1), 1e-9)
    dmin = np.empty(len(P))
    smin = np.empty(len(P))
    for k in range(0, len(P), chunk):
        p = P[k:k + chunk, None, :]
        t = np.clip(((p - a[None]) * ab[None]).sum(-1) / L2[None], 0, 1)
        q = a[None] + t[..., None] * ab[None]
        d2 = ((p - q) ** 2).sum(-1)
        i = d2.argmin(1)
        r = np.arange(len(i))
        dmin[k:k + chunk] = np.sqrt(d2[r, i])
        smin[k:k + chunk] = i + t[r, i]
    return dmin, smin


# ------------------------------------------------------------------ as formas

def _arco(it, chao: Chao):
    (ax, az), (bx, bz) = (np.asarray(q, float) for q in it["pontos"][:2])
    ya, yb = chao.pe_em(ax, az), chao.pe_em(bx, bz)
    grossura = float(it.get("grossura", 9))
    largura = float(it.get("largura", 12))
    pe = float(it.get("pe", 2.0))
    asp = float(it.get("aspero", 2.5))
    curva = float(it.get("curva", 0.6))
    enterra = int(it.get("enterra", ENTERRA))
    if "topo" in it:
        y_alto = float(it["topo"]) - grossura / 2
    else:
        y_alto = max(ya, yb) + float(it.get("vao", 24)) + grossura / 2
    comp = math.hypot(bx - ax, bz - az)
    if comp < 8:
        raise ErroRocha(f"{it['id']}: os pés do arco estão a menos de 8 blocos")
    # a linha do meio no plano vertical (u ao longo de A->B, y), descendo `enterra + 2` abaixo de cada pé
    m = max(64, int(comp / 1.5))
    t = np.linspace(0, 1, m)
    base = (ya - enterra - 2) + (yb - ya) * t
    meio = (ya + yb) / 2 - enterra - 2
    y = base + (y_alto - meio) * np.sin(np.pi * t) ** curva
    # o pé engrossa perto do chão (de 1 no alto até `pe` no pé)
    f = 1 + (pe - 1) * (1 - np.sin(np.pi * t)) ** 2
    r = grossura / 2 * f
    esc = largura / grossura          # o lado é a largura: espaço escalado no eixo de lado
    C = np.stack([t * comp, np.zeros(m), y], -1)
    ux, uz = (bx - ax) / comp, (bz - az) / comp
    x0, z0, x1, z1 = caixa(it)
    X, Y, Z = _grade(x0, z0, x1, z1, int(min(ya, yb)) - enterra - 2, int(y_alto + grossura / 2 + asp + 2))
    dx, dz = X + 0.5 - ax, Z + 0.5 - az
    u = dx * ux + dz * uz
    lado = (-dx * uz + dz * ux) / esc
    d, s = _min_dist_curva(np.stack([u, lado, Y + 0.5], -1), C)
    rr = np.interp(s, np.arange(m), r)
    sol = d < rr + asp * _ruido(it, X, Y, Z)
    partes = [np.stack([X[sol], Y[sol], Z[sol]])]
    for x, z, r in it.get("soltas") or []:
        y = chao.pe_em(x, z, r=1) + 0.3 * r
        k = int(r * 1.5) + 2
        X, Y, Z = _grade(int(x) - k, int(z) - k, int(x) + k, int(z) + k, int(y) - k, int(y) + k)
        d = np.sqrt((X + 0.5 - x) ** 2 + ((Y + 0.5 - y) * 1.25) ** 2 + (Z + 0.5 - z) ** 2)
        sol = d < r * (1 + 0.45 * _ruido(it, X, Y, Z))
        partes.append(np.stack([X[sol], Y[sol], Z[sol]]))
    return tuple(np.unique(np.concatenate(partes, axis=1), axis=1))


def _lado_baixo(it, chao: Chao, pts) -> np.ndarray:
    """As normais (para fora, para o vazio) em cada ponto da beira."""
    tg = np.gradient(pts, axis=0) if len(pts) > 1 else np.array([[1.0, 0.0]])
    tg /= np.maximum(np.linalg.norm(tg, axis=1, keepdims=True), 1e-9)
    esq = np.stack([tg[:, 1], -tg[:, 0]], -1)            # à esquerda de quem anda pelos pontos (z cresce para o sul)
    lado = it.get("lado", "auto")
    if lado == "esquerda":
        return esq
    if lado == "direita":
        return -esq
    a = sum(chao.pe_em(*(p + 10 * n), r=2) for p, n in zip(pts, esq))
    b = sum(chao.pe_em(*(p - 10 * n), r=2) for p, n in zip(pts, esq))
    return esq if a < b else -esq


def _beiral(it, chao: Chao):
    pts = np.asarray(it["pontos"], float).reshape(-1, 2)
    if len(pts) < 2:
        raise ErroRocha(f"{it['id']}: 'beiral' pede pelo menos 2 pontos")
    # a beira refinada a cada ~2 blocos, com a normal para o vazio e o y de cima ponto a ponto
    seg = [np.linspace(pts[i], pts[i + 1], max(2, int(np.linalg.norm(pts[i + 1] - pts[i]) / 2)), endpoint=False)
           for i in range(len(pts) - 1)] + [pts[-1:]]
    P = np.concatenate(seg)
    N = _lado_baixo(it, chao, P)
    if "y" in it:
        ytopo = np.full(len(P), float(it["y"]))
    else:                                   # o chão de cima, 6 blocos para dentro; alisado ao longo da beira
        ytopo = np.array([chao.topo_em(*(p - 6 * n), r=3) - 1 for p, n in zip(P, N)], float)
        k = np.ones(7) / 7
        ytopo = np.convolve(np.pad(ytopo, 3, mode="edge"), k, mode="valid")
    avanco = float(it.get("avanco", 12))
    grossura = float(it.get("grossura", 7))
    asp = float(it.get("aspero", 2.0))
    enterra = int(it.get("enterra", ENTERRA))
    x0, z0, x1, z1 = caixa(it)
    X, Y, Z = _grade(x0, z0, x1, z1, int(ytopo.min() - grossura - asp * 2 - 2), int(ytopo.max() + 2))
    # o ponto da beira mais perto de cada coluna (no plano), a distância para fora e para o lado
    colunas, inv = np.unique(np.stack([X, Z], -1), axis=0, return_inverse=True)
    inv = inv.ravel()
    cxz = colunas + 0.5
    d2 = ((cxz[:, None, :] - P[None]) ** 2).sum(-1)
    k = d2.argmin(1)
    fora_c = ((cxz - P[k]) * N[k]).sum(-1)                 # >0 = sobre o vazio
    perto_c = np.sqrt(d2[np.arange(len(k)), k])
    longe_c = np.abs(perto_c ** 2 - fora_c ** 2) ** 0.5    # ao longo da beira, além do último ponto
    sem2 = _semente(it, "ponta")
    from osw.core.noise import fbm
    pc = cxz[:, 0], cxz[:, 1]
    alcance = avanco * (0.55 + 0.45 * np.clip(0.5 + 1.6 * fbm(pc[0], pc[1], sem2, 14.0, 2), 0, 1))
    fora, alc, topo_ = fora_c[inv], alcance[inv], ytopo[k][inv]
    ponta_ok = (longe_c[inv] < 2.5)
    q = np.clip(fora / np.maximum(alc, 1), 0, 1)
    baixo = topo_ - enterra - grossura * (1 - q) ** 0.6 - 1
    rz = asp * _ruido(it, X, Y, Z, comp=7.0)
    dentro = (fora > -6) & (fora < alc + rz) & ponta_ok
    sol = dentro & (Y + 0.5 <= topo_ + 1 + 0.4 * rz) & (Y + 0.5 >= baixo + rz)
    return X[sol], Y[sol], Z[sol]


def _cogumelo(it, chao: Chao):
    Xs, Ys, Zs = [], [], []
    for n, (px, pz) in enumerate(np.asarray(it["pontos"], float).reshape(-1, 2)):
        r1, r2, r3, r4 = (_r01(it, n, q) for q in range(4))
        alt = _faixa(it.get("altura", [14, 22]), r1)
        rpe = _faixa(it.get("raio_pe", 3.5), r2)
        cint = float(it.get("cintura", 0.55))
        rch = _faixa(it.get("chapeu", [8, 11]), r3)
        ach = _faixa(it.get("chapeu_altura", 5), r2)
        inc = _faixa(it.get("inclina", 3), r4)
        ang = 2 * math.pi * _r01(it, n, 9)
        asp = float(it.get("aspero", 2.0))
        enterra = int(it.get("enterra", ENTERRA))
        y0 = chao.pe_em(px, pz) - enterra
        topo = y0 + enterra + alt + ach
        R = int(math.ceil(max(rch, rpe) * 1.15 + inc + asp * 1.6 + 2))
        X, Y, Z = _grade(int(px) - R, int(pz) - R, int(px) + R, int(pz) + R, y0, int(topo + asp + 2))
        sub = (Y + 0.5 - y0) / max(topo - y0, 1)              # 0 no pé, 1 no alto
        cx = px + inc * math.cos(ang) * sub ** 2
        cz = pz + inc * math.sin(ang) * sub ** 2
        dh = np.hypot(X + 0.5 - cx, Z + 0.5 - cz)
        # o pé: afina até a cintura a 2/3, alarga de novo no pescoço
        a = np.clip((Y + 0.5 - y0) / max(alt + enterra, 1), 0, 1)
        r_pe = rpe * np.where(a < 0.66, 1 - (1 - cint) * (a / 0.66) ** 1.3, cint + (1 - cint) * 1.4 * ((a - 0.66) / 0.34) ** 2)
        rn = _ruido(it, X + 31 * n, Y, Z - 17 * n, comp=6.0)
        pe_ = (Y + 0.5 <= y0 + enterra + alt + 1) & (dh < r_pe + 0.6 * asp * rn)
        # o chapéu: elipsoide achatado, com a barriga mais reta que o cocuruto
        yc = topo - ach * 0.62
        dy = (Y + 0.5 - yc) / np.where(Y + 0.5 > yc, ach * 0.62, ach * 0.38)
        chap = (dh / rch) ** 2 + dy ** 2 < 1 + 0.12 * asp * rn
        sol = pe_ | chap
        Xs.append(X[sol]); Ys.append(Y[sol]); Zs.append(Z[sol])
    return np.concatenate(Xs), np.concatenate(Ys), np.concatenate(Zs)


FORMAS = {"arco": _arco, "beiral": _beiral, "cogumelo": _cogumelo}

LADOS_CIPO = ((1, 0, "east"), (-1, 0, "west"), (0, 1, "south"), (0, -1, "north"))


def _cipo(it: dict, chao: Chao) -> "Rocha":
    """Cortinas de trepadeira presas às faces perto de cada ponto (ver o topo do arquivo)."""
    from .chao import branco
    raio = float(it.get("raio", 9))
    minimo = int(it.get("parede_min", 8))
    chega = float(it.get("chega", 0.4))
    s = _semente(it, "cipo") % 997
    feitos: dict[tuple, str] = {}
    for k, (px, pz) in enumerate(np.asarray(it["pontos"], float).reshape(-1, 2)):
        r = int(math.ceil(raio * 1.4))
        xs, zs = np.meshgrid(np.arange(-r, r + 1) + int(round(px)), np.arange(-r, r + 1) + int(round(pz)))
        xs, zs = xs.ravel(), zs.ravel()
        d = np.hypot(xs - px, zs - pz)
        borda = raio * (0.6 + 0.5 * branco(xs // 3, zs // 3 + 7 * k, s))      # cortina de contorno torto
        perto = d <= borda
        hi = chao(xs, zs)
        melhor = np.zeros(len(xs))
        lado = np.full(len(xs), -1)
        topo = np.zeros(len(xs), np.int64)
        for q, (dx, dz, _) in enumerate(LADOS_CIPO):
            alto = chao(xs + dx, zs + dz) - hi
            m = (alto >= minimo) & (alto > melhor)
            melhor[m], lado[m], topo[m] = alto[m], q, (hi + alto)[m]
        for i in np.nonzero(perto & (lado >= 0))[0]:
            x, z, h0, t = int(xs[i]), int(zs[i]), int(hi[i]), int(topo[i])
            altura = t - h0                                     # da primeira coluna de ar até a crista
            w = float(branco(np.array([x]), np.array([z + 31 * k]), s + 5)[0])
            if w < chega:
                comp = altura - 1 - int(w * 3)                    # chega a 1-3 blocos do chão: dá para subir
            else:
                comp = int(altura * (0.25 + 0.6 * w))
            nome = "minecraft:vine[" + ",".join(f"{n}={'true' if j == lado[i] else 'false'}"
                                                for j, (_, _, n) in enumerate(LADOS_CIPO)) + ",up=false]"
            for y in range(t - 1, t - 1 - max(comp, 2), -1):
                if y < h0:
                    break
                feitos.setdefault((x, y, z), nome)
    if not feitos:
        return Rocha(it["id"], np.zeros(0, np.int64), np.zeros(0, np.int64), np.zeros(0, np.int64), [],
                     np.zeros(0, np.int64))
    ks = list(feitos)
    nomes = sorted(set(feitos.values()))
    idx = np.array([nomes.index(feitos[q]) for q in ks], np.int64)
    a = np.array(ks, np.int64)
    return Rocha(it["id"], a[:, 0], a[:, 1], a[:, 2], nomes, idx)


# ------------------------------------------------------------------ assentar e vestir

@dataclass
class Rocha:
    id: str
    x: np.ndarray        # int, locais
    y: np.ndarray
    z: np.ndarray
    nomes: list = field(default_factory=list)
    bloco: np.ndarray = None   # índice em nomes

    def __len__(self):
        return len(self.x)


def _spec_pele(it, vegetacao) -> dict:
    nome = it.get("pele")
    if not nome:
        return ROCHA_PADRAO
    paredes = ((vegetacao or {}).get("chao") or {}).get("paredes") or {}
    if nome not in paredes:
        raise ErroRocha(f"{it['id']}: pele '{nome}' não é parede do vegetacao/chao.yaml")
    return paredes[nome]


def forma(it: dict, chao: Chao, vegetacao=None) -> Rocha:
    """A forma do item assentada no chão (só do chão - `enterra` para cima) e vestida."""
    from .parede import deslocamento, escolher, nomes as nomes_parede
    if it["pincel"] == "cipo":
        return _cipo(it, chao)
    X, Y, Z = FORMAS[it["pincel"]](it, chao)
    hi = chao(X, Z)
    enterra = int(it.get("enterra", ENTERRA))
    ok = Y >= hi - enterra
    X, Y, Z = X[ok].astype(np.int64), Y[ok].astype(np.int64), Z[ok].astype(np.int64)
    if not len(X):
        return Rocha(it["id"], X, Y, Z, [], np.zeros(0, np.int64))
    # topo = sem rocha nem chão logo acima
    chave = lambda x, y, z: ((x + 8192) * 16384 + (z + 8192)) * 1024 + (y + 256)
    k = chave(X, Y, Z)
    ks = np.sort(k)
    acima = chave(X, Y + 1, Z)
    pos = np.clip(np.searchsorted(ks, acima), 0, len(ks) - 1)
    tem_acima = (ks[pos] == acima) | (Y + 1 < hi[ok])

    def tem(dx, dz):
        q = chave(X + dx, Y, Z + dz)
        i = np.clip(np.searchsorted(ks, q), 0, len(ks) - 1)
        return (ks[i] == q) | (Y < chao(X + dx, Z + dz))
    # grama só onde a cara de cima é quase plana (3 dos 4 vizinhos de lado são pedra): a face áspera fica rocha
    lados = tem(1, 0).astype(int) + tem(-1, 0) + tem(0, 1) + tem(0, -1)
    topo = ~tem_acima & (lados >= 3)
    spec = _spec_pele(it, vegetacao)
    lista = nomes_parede(spec)
    idx = escolher(spec, X, Y, Z, deslocamento(spec, X, Z, _semente(it, "faixa") % 997), _semente(it, "pele") % 997)
    tb = it.get("topo_bloco") or TOPO_PADRAO
    nomes_t = [n for n in tb if n not in lista]
    lista = lista + nomes_t
    if topo.any():
        from .chao import branco
        w = branco(X[topo], Z[topo] * 3 + Y[topo], _semente(it, "topo") % 997)
        tot = float(sum(tb.values()))
        c = 0.0
        sel_idx = np.empty(int(topo.sum()), np.int64)
        for q, (n, p) in enumerate(tb.items()):
            fim = 1.0 if q == len(tb) - 1 else c + float(p) / tot
            sel_idx[(w >= c) & ((w < fim) | (q == len(tb) - 1))] = lista.index(n)
            c = fim
        idx = idx.copy()
        idx[topo] = sel_idx
    return _luzes(it, Rocha(it["id"], X, Y, Z, lista, idx), chao)


def _luzes(it, r: Rocha, chao: Chao) -> Rocha:
    """As lanternas do vão: alguém passa por aqui à noite."""
    extra = []
    for u, elos in it.get("luzes") or []:
        (ax, az), (bx, bz) = it["pontos"][:2]
        x, z = round(ax + (bx - ax) * u), round(az + (bz - az) * u)
        chao_ = int(chao(np.array([x]), np.array([z]))[0])
        teto = r.y[(r.x == x) & (r.z == z) & (r.y > chao_ + 3)]
        if not len(teto) or int(teto.min()) - elos - 1 < chao_ + 3:
            raise ErroRocha(f"{it['id']}: não cabe a lanterna em {u} com {elos} elos e passagem embaixo")
        t = int(teto.min())
        extra += [(x, t - 1 - k, z, "minecraft:chain[axis=y,waterlogged=false]") for k in range(elos)]
        extra.append((x, t - 1 - elos, z, "minecraft:lantern[hanging=true,waterlogged=false]"))
    if not extra:
        return r
    nomes = r.nomes + sorted({e[3] for e in extra} - set(r.nomes))
    a = np.array([e[:3] for e in extra], np.int64)
    return Rocha(r.id, np.r_[r.x, a[:, 0]], np.r_[r.y, a[:, 1]], np.r_[r.z, a[:, 2]], nomes,
                 np.r_[r.bloco, [nomes.index(e[3]) for e in extra]])


def rochas(itens, chao: Chao, vegetacao=None, caixa_xz=None) -> list[Rocha]:
    """As formas de todos os itens de pedra no ar (só os que tocam `caixa_xz` = (x0, z0, x1, z1), se dada)."""
    out = []
    for it in itens:
        if not eh_rocha(it):
            continue
        if caixa_xz is not None:
            a = caixa(it)
            b = caixa_xz
            if a[2] < b[0] or b[2] < a[0] or a[3] < b[1] or b[3] < a[1]:
                continue
        r = forma(it, chao, vegetacao)
        if not len(r):          # lição da gaveta: uma prateleira sumiu calada (a linha caiu dentro da parede)
            print(f"  aviso: '{it['id']}' ({it['pincel']}) ficou vazio: a forma caiu toda dentro do chão; "
                  f"a linha/os pontos estão dentro da rocha (afaste para o lado do vazio)")
        out.append(r)
    return out


def da_vitrine(t) -> list[Rocha]:
    """As rochas valendo da vitrine (terreno.montar.Terreno), assentadas no chão fino com a água; guardadas em t."""
    if getattr(t, "_rochas", None) is None:
        v = t.vitrine
        t._rochas = rochas(v.terreno, Chao(t.h), getattr(v, "vegetacao", None))
    return t._rochas


def checar(it: dict) -> list[str]:
    pc = it["pincel"]
    pts = it.get("pontos") or []
    if pc == "arco" and len(pts) != 2:
        return [f"{it.get('id')}: 'arco' pede 2 pontos (os pés)"]
    if pc == "beiral" and len(pts) < 2:
        return [f"{it.get('id')}: 'beiral' pede pelo menos 2 pontos (a beira)"]
    if pc in ("cogumelo", "cipo") and len(pts) < 1:
        return [f"{it.get('id')}: '{pc}' pede pelo menos 1 ponto"]
    if pc == "beiral" and it.get("lado", "auto") not in ("auto", "esquerda", "direita"):
        return [f"{it.get('id')}: 'lado' é auto, esquerda ou direita"]
    return []


# ------------------------------------------------------------------ consumidores

def estado_de(nome: str):
    """'minecraft:x[a=1,b=true]' -> State (folha ganha persistent, como na parede)."""
    from osw.build.template import State
    from .parede import estado
    if "[" not in nome:
        return estado(nome)
    base, props = nome[:-1].split("[", 1)
    return State.of(base, **dict(p.split("=", 1) for p in props.split(",")))


def cor_de(nome: str):
    from .previa import COR_BLOCO
    return COR_BLOCO.get(nome.split("[", 1)[0], (125, 125, 125))


def estados(r: Rocha):
    return [estado_de(n) for n in r.nomes]


def pecas(lista: list[Rocha], origem, vitrine_id: str, data_version: int):
    """Uma peça por item (template sem ar, reserve false)."""
    from osw.build.template import Template
    from osw.core.items import Piece
    ox, oz = origem
    pieces, templates = [], {}
    for r in lista:
        if not len(r):
            continue
        t = Template()
        est = estados(r)
        for x, y, z, b in zip(r.x.tolist(), r.y.tolist(), r.z.tolist(), r.bloco.tolist()):
            t.set(x, y, z, est[b])
        (x0, y0, z0), _ = t.bounds()
        nome = f"mesa/{vitrine_id}/{'caverna' if r.id.startswith('caverna_') else 'rochas'}/{r.id}"
        templates[nome] = t.to_nbt(data_version)
        pieces.append(Piece(id=nome, template=nome, pos=(ox + x0, y0, oz + z0), size=t.size(), reserve=False))
    return pieces, templates


def pegada(lista: list[Rocha], forma_: tuple[int, int], hi: np.ndarray, livre_arvore: int = 24):
    """(sem_arvore, sem_planta) [z, x]: árvore não nasce onde há rocha até `livre_arvore` acima do chão (nem a 2 em
    volta); planta não nasce onde a rocha encosta no chão."""
    tz, tx = forma_
    sa = np.zeros(forma_, bool)
    sp = np.zeros(forma_, bool)
    for r in lista:
        ok = (r.x >= 0) & (r.x < tx) & (r.z >= 0) & (r.z < tz)
        x, y, z = r.x[ok], r.y[ok], r.z[ok]
        h = hi[z, x]
        sa[z[y < h + livre_arvore], x[y < h + livre_arvore]] = True
        sp[z[y <= h], x[y <= h]] = True
    if sa.any():
        p = np.pad(sa, 2)
        sa = np.zeros_like(sa)
        for dz in range(5):
            for dx in range(5):
                sa |= p[dz:dz + tz, dx:dx + tx]
    return sa, sp


def resumo(lista: list[Rocha]) -> list[str]:
    out = []
    for r in lista:
        if len(r):
            out.append(f"{r.id}: {len(r)} blocos, y {int(r.y.min())}..{int(r.y.max())}")
        else:
            out.append(f"{r.id}: vazio (a forma ficou toda dentro do chão)")
    return out


def assinatura(it: dict) -> str:
    return json.dumps(it, sort_keys=True, default=str)
