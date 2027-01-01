"""Rede Amontoada (Vau): a Rede de Pesca largada no chão do cais.

A ideia: um monte MOLE. Um miolo baixo e escuro, a malha aberta e clara jogada por cima e escorrendo para o chão, a
corda das boias atravessando tudo e os pesos de barro esparramados.

Desenhos (`look`): 0 o monte, 1 o monte com um peixe seco esquecido, 2 arrastada (puxada para um lado, mais rasa).
"""
import numpy as np

from forge.block.blocks import _net as N
from forge.block.blocks import _vau as V
from forge.core import Paint

META = dict(name="Rede Amontoada", name_en="Heaped Net", kind="shape", faces=["floor"], k=2,
            looks=["monte", "peixe", "arrastada"], texture=256, sound="wool", collision=False, outline="bounds",
            quantize="lab", max_colors=40, desc="Rede largada do jeito que saiu do barco. Alguém volta para desfazer os nós.")

FISH = [(76, 66, 56), (112, 98, 78), (146, 130, 102), (176, 162, 130), (200, 188, 156)]
TW = np.array(N.TWINE, float)
# em cima do monte a corda já secou: um tom acima, para a malha aparecer contra o escuro de dentro
DRY = [(66, 54, 39), (88, 74, 51), (114, 97, 66), (146, 127, 88), (172, 153, 111)]


def tangle(shift=0.0):
    """O miolo: a sombra de dentro do monte, só com um resto de fio. A beirada é roída, sem quina."""
    def fn(c):
        x, y, z = (np.asarray(c[i], float) for i in ("X", "Y", "Z"))
        up = c["n"][1] > 0.9
        cube = c["cube"]
        a, b = (x, z) if up else (x + z, y * 1.6 + 3)
        f = N.mesh(a + shift, b + 11, 2.2)
        lv = np.where(f[0], 3, np.where(f[1], 2, 1))
        if not up:
            lv = lv - np.where(y < cube.frm[1] + 1.0, 1, 0)
        if up:
            d = np.minimum(x - cube.frm[0], cube.to[0] - x) + np.minimum(z - cube.frm[2], cube.to[2] - z)
            keep = d > 1.6 + 1.2 * N.noise(x * 0.5, z * 0.5, 5)
        else:
            i = 0 if c["n"][2] else 2
            side = x if c["n"][2] else z
            d = np.minimum(side - cube.frm[i], cube.to[i] - side)
            top = cube.to[1] - y
            keep = (d + top > 1.6) & ((top > 0.5) | (N.noise(side, side * 0, 9) > 0.45))
        return Paint(rgb=TW[lv], alpha=keep.astype(float))
    fn._face = True
    return fn


def drape(shift=0.0, axis="z", tip=1):
    """Um pano de malha aberta. axis: para onde ele escorre; tip: o sinal. A ponta de fora leva a corda da barra."""
    def fn(c):
        x, z = np.asarray(c["X"], float), np.asarray(c["Z"], float)
        cube = c["cube"]
        a, i = (z, 2) if axis == "z" else (x, 0)
        s, j = (x, 0) if axis == "z" else (z, 2)
        far = cube.frm[i] if tip < 0 else cube.to[i]
        d = np.abs(a - far)                                          # 0 na barra de fora
        length = cube.to[i] - cube.frm[i]
        u, v = s + shift, (length - d) * 1.1 + 2
        rgb, keep = N.net_rgb(u, v, ramp=DRY)
        side = np.minimum(s - cube.frm[j], cube.to[j] - s)
        wave = 0.7 + 0.7 * np.sin(s * 0.9 + shift)
        band = (d >= wave) & (d < wave + 1.0)
        rgb = np.where(band[..., None], N.rope_rgb(s, d, ramp=DRY), rgb)
        keep = (keep | band) & (d >= wave) & (side > np.clip(2.0 - d * 0.4, 0, 1.6))
        return Paint(rgb=rgb, alpha=keep.astype(float))
    fn._face = True
    return fn


def spread(cx, cz, rx, rz, shift=0.0):
    """A malha aberta em volta do monte ou por cima dele: contorno torto, nunca um círculo."""
    def fn(c):
        x, z = np.asarray(c["X"], float), np.asarray(c["Z"], float)
        rgb, keep = N.net_rgb(x + shift + z * 0.35, z + 12, ramp=DRY)
        ang = np.arctan2(z - cz, x - cx)
        r = np.hypot((x - cx) / rx, (z - cz) / rz)
        edge = 1.0 + 0.16 * np.sin(ang * 3 + shift) + 0.10 * np.sin(ang * 5 + 1.7)
        band = (r <= edge) & (r > edge - 1.0 / rx) & (np.sin(ang * 2 + shift) > -0.2)
        rgb = np.where(band[..., None], N.rope_rgb(ang * rx, r * rx, ramp=DRY), rgb)
        return Paint(rgb=rgb, alpha=((keep & (r <= edge)) | band).astype(float))
    fn._face = True
    return fn


def lump(m, name, x0, z0, x1, z1, y0, y1, ang=0.0, shift=0.0):
    m.box("root", name, (x0, y0, z0), (x1, y1, z1), tangle(shift), pivot=((x0 + x1) / 2, y0, (z0 + z1) / 2), rot=(0, ang, 0))


def flat(m, name, x0, z0, x1, z1, y, paint, **kw):
    m.card("root", name, (x0, y, z0), (x1, y, z1), paint, **kw)


def rope(m, i, x, y, z, n, ang, axis="y"):
    """Um lance da corda das boias. axis "y" serpenteia no plano; "z" sobe ou desce pelo monte."""
    m.box("root", f"corda{i}", (x - n / 2, y + 0.5, z - 0.5), (x + n / 2, y + 1.0, z + 0.5),
          V.cord_paint("x", ramp=DRY, pitch=4.0), pivot=(x, y + 0.5, z), rot=(0, ang, 0) if axis == "y" else (0, 0, ang),
          inflate=i / 128)


def cork(m, i, x, y, z, ang, axis="y"):
    """A boia enfiada na corda: um barrilzinho deitado no sentido dela."""
    kw = dict(pivot=(x, y, z), rot=(0, ang, 0) if axis == "y" else (0, 0, ang))
    N.ball(m, f"boia{i}", N.CORK, x, y, z, 2.0, 2.0, 2.0, inflate=i / 160, **kw)
    N.ball(m, f"boia{i}_meio", N.CORK, x, y, z, 3.0, 1.0, 1.5, inflate=i / 160 + 1 / 320, **kw)


def floats(m, points):
    """A corda das boias passando por cima do monte: (x, y, z, giro, eixo) de cada boia."""
    for i, (x, y, z, ang, axis) in enumerate(points):
        rope(m, i, x, y - 0.75, z, (5.0 if axis == "z" else 6.0) if i else 4.5, ang, axis)
        cork(m, i, x, y, z, ang, axis)


def weight(m, i, x, z, ang=22.5):
    N.ball(m, f"peso{i}", N.CLAY, x, 0.5 + i / 128, z, 1.5, 1.0, 2.0, band=0.5, pivot=(x, 0.5, z), rot=(0, ang, 0))


def heap(m):
    flat(m, "chao", -10.0, -9.0, 10.0, 10.0, 0.25, spread(0.0, 0.5, 9.5, 9.0, 1.0))
    lump(m, "base", -5.0, -3.5, 4.5, 4.0, 0.0, 2.0, shift=0.0)
    lump(m, "meio", -3.0, -3.5, 3.5, 2.5, 1.0, 3.5, 22.5, 4.0)
    lump(m, "alto", -2.5, -2.0, 2.0, 2.0, 2.0, 5.0, -22.5, 9.0)
    # a malha por cima: a coroa e quatro panos que descem até o chão
    flat(m, "coroa", -5.0, -4.5, 4.5, 4.0, 5.5, spread(-0.25, -0.25, 4.25, 3.75, 6.0), pivot=(0, 5.5, 0), rot=(0, 0, 22.5))
    flat(m, "pano_frente", -6.5, -7.5, 2.0, -1.0, 4.25, drape(0.0, "z", -1), pivot=(0, 4.25, -1.0), rot=(-22.5, 0, 0))
    flat(m, "pano_tras", -3.0, 1.0, 5.5, 7.0, 4.75, drape(7.0, "z", 1), pivot=(0, 4.75, 1.0), rot=(45, 0, 0))
    flat(m, "pano_esq", -8.5, -2.0, -1.0, 5.0, 4.0, drape(3.0, "x", -1), pivot=(-1.0, 4.0, 0), rot=(0, 0, 22.5))
    flat(m, "pano_dir", 1.0, -4.0, 7.0, 4.0, 5.0, drape(11.0, "x", 1), pivot=(1.0, 5.0, 0), rot=(0, 0, -45))


def model(m, face, look):
    if look in (0, 1):
        heap(m)
        floats(m, [(-8.0, 1.25, 3.5, 22.5, "y"), (-3.5, 3.75, 1.5, 22.5, "z"), (1.0, 6.0, 0.0, -22.5, "y"),
                   (5.0, 3.25, -1.0, -45.0, "z")])
        weight(m, 0, -7.0, -5.5)
        weight(m, 1, 7.0, 5.0, -22.5)
        weight(m, 2, -1.0, -8.5, 45.0)
        if look == 1:
            fish(m, 5.0, -6.5, 22.5)
    else:
        dragged(m)


def dragged(m):
    """Puxada pelo cais: um bolo de corda numa ponta e a malha aberta e comprida atrás, com as boias em fila."""
    flat(m, "chao", -17.0, -8.0, 9.0, 9.0, 0.25, spread(-4.0, 0.5, 12.5, 7.0, 4.0))
    lump(m, "base", 0.5, -4.0, 7.0, 4.0, 0.0, 1.5, shift=2.0)
    lump(m, "dobra", 0.0, -2.5, 5.5, 2.5, 0.0, 3.0, 22.5, 8.0)
    lump(m, "sulco", -10.0, -1.5, -4.0, 1.5, 0.0, 1.0, -22.5, 5.0)
    flat(m, "coroa", 0.0, -4.0, 7.5, 3.5, 3.75, spread(3.75, -0.25, 3.5, 3.5, 2.0), pivot=(3.75, 3.75, 0), rot=(0, 0, -22.5))
    flat(m, "pano_esq", -8.0, -4.5, 1.5, 3.5, 3.25, drape(5.0, "x", -1), pivot=(1.5, 3.25, 0), rot=(0, 0, 22.5))
    flat(m, "pano_frente", 0.0, -8.0, 8.5, -1.5, 3.0, drape(9.0, "z", -1), pivot=(0, 3.0, -1.5), rot=(-22.5, 0, 0))
    floats(m, [(-13.0, 1.25, 3.5, 22.5, "y"), (-7.5, 1.25, 5.5, 0.0, "y"), (-2.0, 2.0, 3.5, 22.5, "z"),
               (3.5, 4.25, 1.0, -22.5, "y")])
    weight(m, 0, -11.0, -4.5)
    weight(m, 1, -5.0, -6.0, 45.0)
    weight(m, 2, 8.0, 3.0, -45.0)


def fish(m, cx, cz, ang, y=1.25):
    """O peixe seco: de lado no chão. O corpo é um bloquinho e a silhueta (cabeça em ponta, rabo em V) um recorte."""
    R = np.array(FISH, float)
    half = np.array([0.4, 1.1, 1.7, 2.0, 2.0, 1.8, 1.4, 0.9, 0.6, 1.4, 2.1, 2.4])      # meia largura, px a px

    def skin(x, z):
        t = x - (cx - 6.0)                                           # 0 no focinho, 12 na ponta do rabo
        dz = z - cz
        h = half[np.clip(np.floor(t).astype(int), 0, 11)]
        keep = (t >= 0) & (t <= 12) & (np.abs(dz) <= h) & ~((t > 10.0) & (np.abs(dz) < (t - 10.0) * 0.9))
        lv = np.where(dz > 0.5, 1, np.where(dz > -0.75, 2, 3))       # dorso escuro, barriga clara
        lv = lv + np.where((np.mod(np.floor(t * 2) + np.floor(dz * 2), 4) == 0) & (t > 3.5) & (t < 8.0), 1, 0)
        lv = np.where(t > 9.0, np.where(np.mod(np.floor(dz * 2), 2) == 0, 1, 2), lv)
        lv = np.where((np.abs(t - 3.25 + 0.4 * np.abs(dz)) < 0.3) & (t > 2.0), 0, lv)       # guelra
        rgb = R[np.clip(lv, 0, 4)]
        ring = (np.abs(t - 1.75) < 0.8) & (np.abs(dz - 0.25) < 0.8)
        eye = (np.abs(t - 1.75) < 0.3) & (np.abs(dz - 0.25) < 0.3)
        rgb = np.where(ring[..., None], R[4], rgb)
        rgb = np.where(eye[..., None], np.array((36, 29, 26), float), rgb)
        return rgb, keep

    def fn(c):
        x, z = np.asarray(c["X"], float), np.asarray(c["Z"], float)
        if c["n"][1] < 0.9:                                          # o lombo, visto de lado
            return Paint(rgb=np.broadcast_to(R[1], x.shape + (3,)))
        rgb, keep = skin(x, z)
        return Paint(rgb=rgb, alpha=keep.astype(float))
    fn._face = True

    def fin(c):                                                      # a silhueta inteira: cabeça, rabo e barbatanas
        x, z = np.asarray(c["X"], float), np.asarray(c["Z"], float)
        rgb, keep = skin(x, z)
        return Paint(rgb=rgb, alpha=keep.astype(float))
    fin._face = True

    kw = dict(pivot=(cx, y, cz), rot=(0, ang, 0))
    m.box("root", "peixe", (cx - 4.5, y - 0.75, cz - 1.0), (cx + 1.0, y + 0.75, cz + 1.0), fn, **kw)
    m.card("root", "peixe_borda", (cx - 6.0, y, cz - 2.5), (cx + 6.0, y, cz + 2.5), fin, **kw)
