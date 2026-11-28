"""Prévia rápida do relevo (protótipo da peça 3.1 de docs/MESA_RELEVO.md): roda só os pincéis num recorte e
desenha, em segundos, a vista de cima (sombreado + curvas de nível) e uma vista oblíqua em voxels, com as
câmaras (o vão) escavadas. Não tem água, árvores nem obras: mostra a forma do chão e a pele aproximada.

    python -m mesa.terreno.previa campina x0 z0 largura profundidade [--de sul|norte|leste|oeste] [--nome N]
"""

from __future__ import annotations

import argparse
import time
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from .campo import Grade, fbm

COR_BLOCO = {
    "minecraft:grass_block": (98, 146, 60), "minecraft:snow_block": (240, 244, 248), "minecraft:powder_snow": (236, 240, 246),
    "minecraft:stone": (125, 125, 125), "minecraft:andesite": (136, 136, 134), "minecraft:tuff": (108, 109, 102),
    "minecraft:gravel": (130, 124, 122), "minecraft:coarse_dirt": (119, 85, 59), "minecraft:basalt": (80, 80, 86),
    "minecraft:blackstone": (42, 36, 41), "minecraft:magma_block": (142, 64, 30), "minecraft:lava": (230, 110, 20),
    "minecraft:calcite": (222, 223, 218), "minecraft:diorite": (190, 190, 190), "minecraft:packed_ice": (140, 180, 250),
    "minecraft:dirt": (134, 96, 67), "minecraft:podzol": (91, 63, 24), "minecraft:sand": (214, 201, 152),
    "minecraft:smooth_basalt": (72, 72, 78), "minecraft:cobblestone": (120, 120, 120), "minecraft:mud": (60, 57, 60),
    "minecraft:dirt_path": (148, 122, 65), "minecraft:moss_block": (89, 110, 45),
}
ROCHA = np.array([(125, 125, 125), (136, 136, 134), (108, 109, 102), (118, 112, 104)], dtype=np.float64)


def _cor_area(tp: dict) -> tuple:
    """Cor média ponderada do topo de um tipo de chão."""
    soma, peso = np.zeros(3), 0.0
    for b, w in (tp.get("topo") or {}).items():
        soma += np.array(COR_BLOCO.get(b, (110, 140, 70))) * float(w)
        peso += float(w)
    return tuple(soma / max(peso, 1e-9))


def _camaras(v, x0, z0, w, d):
    from mesa.terreno.vaos import camaras
    out = []
    for c in camaras(v):
        cx, _, cz = c.center
        rx, _, rz = c.radius
        if cx + rx < x0 or cx - rx > x0 + w or cz + rz < z0 or cz - rz > z0 + d:
            continue
        out.append(c)
    return out


def pele(v, h, X, Z, incl):
    """Cor por coluna: grama, pedra na encosta forte e as áreas de chão com `acima`/`ingreme` (neve, cinza)."""
    from .chao import _mascara_area
    cor = np.empty(h.shape + (3,))
    cor[:] = COR_BLOCO["minecraft:grass_block"]
    ing = incl >= 0.9
    k = (np.floor(h / 3.0).astype(int) + (fbm(X, Z, 7, 30, 2) * 2).astype(int)) % len(ROCHA)
    cor[ing] = ROCHA[k[ing]]
    cfg = (v.vegetacao or {}).get("chao") or {}
    tipos = cfg.get("tipos") or {}
    g = Grade(X[0], Z[:, 0])
    y = np.floor(h - 0.5)
    for i, a in enumerate(cfg.get("areas") or []):
        if "acima" not in a and "ingreme" not in a and "abaixo" not in a:
            continue
        m = _mascara_area(g, a, 100 + i, X, Z)
        m &= _filtro_altura(a, y, X, Z, 300 + i)
        modo = a.get("ingreme", False)
        if modo == "so":
            m &= ing
        elif not modo:
            m &= ~ing
        cor[m] = _cor_area(tipos[a["tipo"]])
    return cor


def _filtro_altura(a, y, X, Z, semente):
    """`acima`/`abaixo` (y do bloco), com a linha ondulando `faixa` blocos (a linha da neve não é reta)."""
    ok = np.ones(y.shape, dtype=bool)
    fx = float(a.get("faixa", 6))
    if "acima" in a:
        ok &= y >= float(a["acima"]) + fx * fbm(X, Z, semente, 40, 3)
    if "abaixo" in a:
        ok &= y <= float(a["abaixo"]) + fx * fbm(X, Z, semente + 1, 40, 3)
    return ok


def _girar(arr, de):
    """Gira [z, x] para que a câmera olhe do lado `de` (a frente da imagem fica embaixo)."""
    return {"sul": arr, "norte": arr[::-1, ::-1], "leste": np.rot90(arr, 1), "oeste": np.rot90(arr, -1)}[de]


def obliqua(h, cor, camaras, x0, z0, de="sul", k=0.55, escala=2):
    """Vista oblíqua em voxels, fatia por fatia de trás para a frente (pintor ao contrário: a da frente primeiro,
    só pinta onde ainda está vazio). As câmaras viram ar de verdade."""
    from osw.core.cavemodel import chamber_air
    nz, nx = h.shape
    hi = np.ceil(h - 0.5).astype(int)              # primeiro ar
    ymin = int(hi.min()) - 6
    ymax = int(hi.max()) + 1
    ny = ymax - ymin
    Xw = np.arange(nx) + x0
    Zw = np.arange(nz) + z0
    Y = np.arange(ymin, ymax)
    # sólido [z, y, x] (pequeno o bastante: 512 x 260 x 512 bool = 68 MB)
    sol = (Y[None, :, None] < hi[:, None, :])
    for c in camaras:
        cx, _, cz = c.center
        rx, ry, rz = c.radius
        j0, j1 = max(int(cz - rz - z0), 0), min(int(cz + rz - z0) + 2, nz)
        i0, i1 = max(int(cx - rx - x0), 0), min(int(cx + rx - x0) + 2, nx)
        if j0 >= j1 or i0 >= i1:
            continue
        zz, yy, xx = np.meshgrid(Zw[j0:j1], Y, Xw[i0:i1], indexing="ij")
        sol[j0:j1, :, i0:i1] &= ~chamber_air(c, None, xx, yy, zz)
    # gira para a câmera
    rot = {"sul": lambda a: a, "norte": lambda a: a[::-1, :, ::-1],
           "leste": lambda a: np.transpose(a, (2, 1, 0))[:, :, ::-1], "oeste": lambda a: np.transpose(a, (2, 1, 0))[::-1]}[de]
    rotc = {"sul": lambda a: a, "norte": lambda a: a[::-1, ::-1], "leste": lambda a: np.transpose(a, (1, 0, 2))[:, ::-1],
            "oeste": lambda a: np.transpose(a, (1, 0, 2))[::-1]}[de]
    sol = rot(sol)
    cor = rotc(cor)
    hi = rotc(hi[..., None])[..., 0]
    nz, ny, nx = sol.shape
    altura_img = ny + int(np.ceil(nz * k)) + 2
    img = np.zeros((altura_img, nx, 3))
    pintado = np.zeros((altura_img, nx), dtype=bool)
    ar_frente = np.ones((ny, nx), dtype=bool)
    for z in range(nz - 1, -1, -1):
        s = sol[z]                                   # [y, x]
        if not s.any():
            ar_frente = ~s
            continue
        acima = np.vstack([s[1:], np.zeros((1, nx), bool)])
        esq = np.hstack([np.zeros((ny, 1), bool), s[:, :-1]])
        dirt = np.hstack([s[:, 1:], np.zeros((ny, 1), bool)])
        topo_ = s & ~acima
        frente = s & ar_frente & ~topo_
        superf = (Y[:, None] >= hi[z][None, :] - 1)  # a camada de cima da coluna
        base = np.where(superf[..., None], cor[z][None, :, :], 0)
        kk = (np.floor((Y - ymin) / 4.0).astype(int)[:, None] + (np.arange(nx)[None, :] // 23)) % len(ROCHA)
        rocha = ROCHA[kk] * 0.92
        c = np.where(superf[..., None], base, rocha)
        luz = np.where(topo_, 1.0, np.where(frente, 0.74, 0.6))
        luz = luz * np.where(s & ~esq, 1.08, 1.0) * np.where(s & ~dirt, 0.86, 1.0)
        # dentro do vão (teto e piso das câmaras abaixo da superfície): sombra
        fundo_ = (Y[:, None] < hi[z][None, :] - 2)
        luz = np.where(fundo_ & (topo_ | frente), luz * 0.55, luz)
        c = c * luz[..., None]
        nevoa = 0.25 * (z / max(nz - 1, 1)) * 0  # sem névoa: perde a leitura da profundidade de cima
        off = int(round((z) * k))
        rows = slice(off, off + ny)
        bloco_img = img[rows][::-1] if False else None
        # y cresce para cima: linha da imagem = off + (ny - 1 - y)
        alvo = img[off:off + ny][::-1]
        mask = pintado[off:off + ny][::-1]
        novo = s & ~mask
        alvo[novo] = c[novo]
        mask[novo] = True
        img[off:off + ny] = alvo[::-1]
        pintado[off:off + ny] = mask[::-1]
        ar_frente = ~s
    img[~pintado] = (176, 196, 222)
    out = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8))
    return out.resize((out.width * escala, out.height * escala), Image.NEAREST)


def de_cima(h, cor, escala=1):
    hp = np.pad(h, 1, mode="edge")
    gx = (hp[1:-1, 2:] - hp[1:-1, :-2]) / 2
    gz = (hp[2:, 1:-1] - hp[:-2, 1:-1]) / 2
    n = np.stack([-gx, np.full_like(h, 1.0), -gz], -1)
    n /= np.linalg.norm(n, axis=-1, keepdims=True)
    L = np.array([-0.6, 0.65, -0.45])
    L /= np.linalg.norm(L)
    sh = np.clip(n @ L, 0, 1) * 0.75 + 0.35
    img = cor * sh[..., None]
    y = np.floor(h)
    for passo, f in ((10, 0.72), (50, 0.45)):
        lin = (np.floor(y / passo) != np.floor(np.roll(y, 1, 0) / passo)) | (np.floor(y / passo) != np.floor(np.roll(y, 1, 1) / passo))
        img[lin] *= f
    out = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8))
    return out.resize((out.width * escala, out.height * escala), Image.NEAREST)


def rodar(v, x0, z0, w, d, de="sul", nome=None, k=0.55):
    from .marcas import plano as fazer_plano
    from .montar import Contexto, _itens
    from .relevo import relevo
    t0 = time.time()
    terreno, _ = _itens(v, fazer_plano(v))
    ctx = Contexto(vitrine=v.id, nivel_do_mar=int(v.config["nivel_do_mar"]))
    g = Grade.blocos(x0, z0, w, d)
    h = relevo(g, terreno, ctx)
    t1 = time.time()
    X, Z = g.malha()
    hp = np.pad(h, 1, mode="edge")
    incl = np.maximum(np.abs(hp[1:-1, 2:] - hp[1:-1, :-2]), np.abs(hp[2:, 1:-1] - hp[:-2, 1:-1])) / 2.0
    cor = pele(v, h, X, Z, incl)
    cams = _camaras(v, x0, z0, w, d)
    cima = de_cima(h, cor)
    obl = obliqua(h, cor, cams, x0, z0, de=de, k=k)
    pasta = Path("out/relevo") / (nome or f"{x0}_{z0}")
    pasta.mkdir(parents=True, exist_ok=True)
    cima.save(pasta / "cima.png")
    obl.save(pasta / f"obliqua_{de}.png")
    print(f"relevo {t1 - t0:.1f} s, imagens {time.time() - t1:.1f} s; chão {h.min() - 1:.0f}..{h.max() - 1:.0f}; "
          f"{len(cams)} câmara(s) -> {pasta}")
    return h


def main():
    from mesa.dados import carregar
    ap = argparse.ArgumentParser()
    ap.add_argument("vitrine")
    ap.add_argument("x0", type=int)
    ap.add_argument("z0", type=int)
    ap.add_argument("w", type=int)
    ap.add_argument("d", type=int)
    ap.add_argument("--de", default="sul", choices=["sul", "norte", "leste", "oeste"])
    ap.add_argument("--nome")
    ap.add_argument("--k", type=float, default=0.55)
    a = ap.parse_args()
    v = carregar(Path("vitrines") / a.vitrine)
    rodar(v, a.x0, a.z0, a.w, a.d, a.de, a.nome, a.k)


if __name__ == "__main__":
    main()
