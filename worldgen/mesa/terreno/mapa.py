"""O olho do terreno (sessão 1 do E3): mapa de cima sombreado e vista isométrica geral da vitrine.

As cores imitam a média das texturas vanilla (grama tingida pela cor do bioma, areia, pedra, cascalho, água).
O olho de região em ladrilhos texturizados com zoom é o regiao.py (docs/MESA_TERRENO.md, seção 4).
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from .montar import COSTA, MAR, RASTER, SERRA, MUNDO_MIN, Terreno

COR = {
    "grama": (104, 148, 62), "grama_serra": (96, 136, 70), "areia": (214, 201, 152), "pedra": (122, 122, 120),
    "cascalho": (132, 126, 122), "lama": (78, 70, 64), "agua": (52, 98, 196), "agua_rasa": (70, 132, 214),
}
INCLINACAO = {0: 1.0, SERRA: 0.8, COSTA: 1.1, MAR: 9.0}    # acima disto a encosta vira pedra (como o slope_surface)


def _fonte(tam=14):
    for nome in ("arial.ttf", "DejaVuSans.ttf", "segoeui.ttf"):
        try:
            return ImageFont.truetype(nome, tam)
        except OSError:
            continue
    return ImageFont.load_default()


def superficie(t: Terreno):
    """Por coluna: chão, topo da água (ou -inf), inclinação, bioma e a cor base (sem sombra)."""
    chao = t.h - 1.0
    tz, tx = chao.shape
    ox, oz = t.origem
    agua_top = np.maximum(t.agua.nivel, t.ctx.nivel_do_mar - 1)
    molhado = agua_top > np.floor(chao + 0.5)
    hp = np.pad(t.h, 1, mode="edge")
    incl = np.maximum(np.abs(hp[1:-1, 2:] - hp[1:-1, :-2]), np.abs(hp[2:, 1:-1] - hp[:-2, 1:-1])) / 2.0
    j0 = (ox - MUNDO_MIN) // RASTER
    i0 = (oz - MUNDO_MIN) // RASTER
    bio = np.repeat(np.repeat(t.bioma[i0:i0 + tz // RASTER, j0:j0 + tx // RASTER], RASTER, 0), RASTER, 1)
    lim = np.vectorize(lambda b: INCLINACAO.get(int(b), 1.0))(bio)
    cor = np.zeros((tz, tx, 3), dtype=np.float64)
    cor[:] = COR["grama"]
    cor[bio == SERRA] = COR["grama_serra"]
    cor[(bio == COSTA) | (bio == MAR)] = COR["areia"]
    cor[incl >= lim] = COR["pedra"]
    # leito: cascalho no rio, areia no mar
    fundo = np.where(t.mar_local[..., None], np.array(COR["areia"]), np.array(COR["cascalho"]))
    cor = np.where(molhado[..., None], fundo, cor)
    return chao, np.where(molhado, agua_top, -np.inf), incl, bio, cor


def _sombra(h):
    """Sombra de relevo com luz do noroeste."""
    hp = np.pad(h, 1, mode="edge")
    dx = (hp[1:-1, 2:] - hp[1:-1, :-2]) / 2.0
    dz = (hp[2:, 1:-1] - hp[:-2, 1:-1]) / 2.0
    n = np.sqrt(dx * dx + dz * dz + 1.0)
    luz = np.array([-1.0, -1.0, 1.4])
    luz = luz / np.linalg.norm(luz)
    return np.clip(((-dx) * luz[0] + (-dz) * luz[1] + luz[2]) / n, 0.25, 1.0)


def mapa(t: Terreno, destino: Path, rotulos=True) -> Path:
    chao, agua, incl, bio, cor = superficie(t)
    sh = _sombra(t.h)
    rgb = cor * (0.55 + 0.6 * sh[..., None])
    # altura como leve clareamento (mais alto = mais claro)
    rgb = rgb * (0.85 + 0.25 * np.clip((chao - 60) / 140, 0, 1))[..., None]
    molhado = np.isfinite(agua)
    prof = np.where(molhado, agua - chao, 0)
    agua_cor = np.array(COR["agua_rasa"]) + (np.array(COR["agua"]) - np.array(COR["agua_rasa"])) * \
        np.clip(prof / 6, 0, 1)[..., None]
    rgb = np.where(molhado[..., None], rgb * 0.25 + agua_cor * 0.75, rgb)
    # curvas de nível: fina a cada 4 blocos, forte a cada 20
    q4 = np.floor(chao / 4)
    q20 = np.floor(chao / 20)
    borda4 = (q4 != np.roll(q4, 1, 0)) | (q4 != np.roll(q4, 1, 1))
    borda20 = (q20 != np.roll(q20, 1, 0)) | (q20 != np.roll(q20, 1, 1))
    seco = ~molhado
    rgb = np.where((borda4 & seco)[..., None], rgb * 0.9, rgb)
    rgb = np.where((borda20 & seco)[..., None], rgb * 0.72, rgb)
    img = Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8))
    if rotulos:
        _rotulos(t, img)
    destino.parent.mkdir(parents=True, exist_ok=True)
    img.save(destino)
    return destino


def _rotulos(t: Terreno, img):
    d = ImageDraw.Draw(img, "RGBA")
    f = _fonte(16)
    fp = _fonte(12)
    tz, tx = t.h.shape
    for k in range(256, max(tx, tz), 256):
        d.line([(k, 0), (k, tz)], fill=(255, 255, 255, 50))
        d.line([(0, k), (tx, k)], fill=(255, 255, 255, 50))
        d.text((k + 3, 3), str(k), font=fp, fill=(255, 255, 255, 200))
        d.text((3, k + 3), str(k), font=fp, fill=(255, 255, 255, 200))

    def etiqueta(x, z, texto):
        w = d.textlength(texto, font=f)
        d.rectangle([x - w / 2 - 4, z - 11, x + w / 2 + 4, z + 11], fill=(20, 20, 20, 150))
        d.text((x - w / 2, z - 9), texto, font=f, fill=(255, 255, 255, 235))

    for it in t.vitrine.terreno:
        if it["pincel"] in ("base", "mar"):
            continue
        p = np.asarray(it["pontos"], dtype=float)
        if it["pincel"] == "serra":
            c = p[len(p) // 2]
            c = (min(max(c[0], 80), tx - 80), min(max(c[1], 60), tz - 60))
        else:
            c = p.mean(axis=0)
        if 0 <= c[0] < tx and 0 <= c[1] < tz:
            etiqueta(c[0], c[1], it["id"])
    for r in t.agua.rios:
        i = r.controle[len(r.controle) // 2 + 1]
        x, z = r.centro[i]
        etiqueta(x + 60, z, r.id)
        for (iq, alt) in r.quedas[:1]:
            x, z = r.centro[iq]
            soma = int(r.nivel[max(iq - 2, 0)] - r.nivel[min(iq + 16, len(r.nivel) - 1)])
            etiqueta(x - 70, z - 26, f"queda ~{soma}")
    for lg in t.agua.lagos:
        p = np.asarray(lg["contorno"], dtype=float)
        c = p.mean(axis=0)
        etiqueta(c[0], c[1] + 70, lg["id"])
    etiqueta(tx / 2, tz - 40, "mar_do_sul")


def iso(t: Terreno, destino: Path, passo: int = 2, vy: float = 0.5) -> Path:
    """Vista isométrica de sudeste (o norte e a serra ao fundo). Cada célula de `passo` x `passo` blocos é um
    pixel de largura 2; a face de frente desce até o vizinho mais baixo."""
    chao, agua, incl, bio, cor = superficie(t)
    sh = _sombra(t.h)
    tz, tx = chao.shape
    n_z, n_x = tz // passo, tx // passo

    def red(a, f):
        return f(a[:n_z * passo, :n_x * passo].reshape(n_z, passo, n_x, passo), axis=(1, 3))

    topo = red(np.where(np.isfinite(agua), np.maximum(agua + 1, chao + 1), chao + 1), np.max)
    c = cor[:n_z * passo:passo, :n_x * passo:passo]
    molhado = np.isfinite(agua)[:n_z * passo:passo, :n_x * passo:passo]
    s = sh[:n_z * passo:passo, :n_x * passo:passo]
    prof = np.where(np.isfinite(agua), agua - chao, 0)[:n_z * passo:passo, :n_x * passo:passo]
    agua_cor = np.array(COR["agua_rasa"]) + (np.array(COR["agua"]) - np.array(COR["agua_rasa"])) * \
        np.clip(prof / 6, 0, 1)[..., None]
    base = np.where(molhado[..., None], agua_cor * (0.8 + 0.2 * s[..., None]), c * (0.55 + 0.6 * s[..., None]))

    J, I = np.meshgrid(np.arange(n_x), np.arange(n_z))      # J = x, I = z
    u = (J - I) + n_z                                       # coluna da tela
    escala = vy / passo * 2                                  # px por bloco de altura
    v0 = (J + I) * 0.5
    vtopo = v0 - topo * escala
    # face da frente: desce até o mais baixo dos vizinhos de frente (x+1 e z+1)
    tp = np.pad(topo, ((0, 1), (0, 1)), mode="edge")
    frente = np.minimum(tp[1:, :-1], tp[:-1, 1:])
    queda = np.clip((topo - frente) * escala, 0, 400)
    vmin = int(np.floor(vtopo.min())) - 2
    H = int(np.ceil((v0 + queda).max() - vmin)) + 4
    W = n_x + n_z + 2
    img = np.zeros((H, W, 3), dtype=np.float64)
    img[:] = (190, 214, 236)
    ordem = np.argsort((J + I).ravel(), kind="stable")      # de trás para a frente
    uu = u.ravel()[ordem]
    vv = (vtopo.ravel() - vmin)[ordem]
    qq = queda.ravel()[ordem]
    cc = base.reshape(-1, 3)[ordem]
    lado = (np.where(molhado[..., None], agua_cor * 0.7, c * 0.62)).reshape(-1, 3)[ordem]
    # paredes: uma lista de pixels por célula (comprimento = queda + 1)
    n = np.ceil(qq).astype(int) + 1
    idx = np.repeat(np.arange(len(uu)), n)
    off = np.arange(n.sum()) - np.repeat(np.cumsum(n) - n, n)
    py = np.floor(vv[idx] + off).astype(int)
    pxs = [uu[idx], uu[idx] + 1]
    corp = np.where((off == 0)[:, None], cc[idx], lado[idx])
    for px in pxs:
        ok = (py >= 0) & (py < H) & (px >= 0) & (px < W)
        img[py[ok], px[ok]] = corp[ok]           # o último escrito (o da frente) fica
    destino.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).save(destino)
    return destino
