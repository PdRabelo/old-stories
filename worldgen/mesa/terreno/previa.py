"""Prévia rápida do relevo (protótipo da peça 3.1 de docs/MESA_RELEVO.md): roda só os pincéis num recorte e
desenha, em segundos, a vista de cima (sombreado + curvas de nível) e uma vista oblíqua em voxels, com as
câmaras (o vão) escavadas e a pedra no ar (arcos, beirais, cogumelos: rochas.py) por cima. Com a água de verdade
(lagos, rios, pedras e a lâmina das quedas); sem árvores nem obras.

    python -m mesa relevo previa <x0 z0 largura profundidade | id> [--de sul|leste|norte|oeste|todos] [--k 0.35]
    (ou python -m mesa.terreno.previa campina ..., os mesmos argumentos)
"""

from __future__ import annotations

import argparse
import time
from pathlib import Path

import numpy as np
from PIL import Image

from .campo import Grade, fbm

COR_BLOCO = {
    "minecraft:grass_block": (98, 146, 60), "minecraft:snow_block": (240, 244, 248), "minecraft:powder_snow": (236, 240, 246),
    "minecraft:stone": (125, 125, 125), "minecraft:andesite": (136, 136, 134), "minecraft:tuff": (108, 109, 102),
    "minecraft:gravel": (130, 124, 122), "minecraft:coarse_dirt": (119, 85, 59), "minecraft:basalt": (80, 80, 86),
    "minecraft:blackstone": (42, 36, 41), "minecraft:magma_block": (142, 64, 30), "minecraft:lava": (230, 110, 20),
    "minecraft:calcite": (222, 223, 218), "minecraft:diorite": (190, 190, 190), "minecraft:packed_ice": (140, 180, 250),
    "minecraft:dirt": (134, 96, 67), "minecraft:podzol": (91, 63, 24), "minecraft:sand": (214, 201, 152),
    "minecraft:smooth_basalt": (72, 72, 78), "minecraft:cobblestone": (120, 120, 120), "minecraft:mud": (60, 57, 60),
    "minecraft:dirt_path": (148, 122, 65), "minecraft:moss_block": (89, 110, 45), "minecraft:vine": (64, 112, 38),
    "minecraft:azalea_leaves": (92, 124, 44), "minecraft:flowering_azalea_leaves": (118, 122, 78),
    "minecraft:oak_leaves": (72, 110, 34), "minecraft:mossy_cobblestone": (104, 120, 92),
    "minecraft:granite": (149, 103, 85), "minecraft:polished_granite": (154, 106, 89),
    "minecraft:terracotta": (152, 94, 67), "minecraft:white_terracotta": (210, 178, 161),
    "minecraft:light_gray_terracotta": (135, 107, 98), "minecraft:brown_terracotta": (77, 51, 36),
    "minecraft:yellow_terracotta": (186, 133, 35), "minecraft:orange_terracotta": (162, 84, 38),
    "minecraft:red_terracotta": (143, 61, 47), "minecraft:dripstone_block": (134, 107, 92),
    "minecraft:sandstone": (216, 203, 155), "minecraft:smooth_sandstone": (223, 214, 170),
    "minecraft:deepslate": (80, 80, 82), "minecraft:cobbled_deepslate": (77, 77, 80),
    "minecraft:mossy_stone_bricks": (115, 121, 105), "minecraft:packed_mud": (142, 106, 79),
    "minecraft:rooted_dirt": (144, 103, 76), "minecraft:water": (52, 92, 190), "minecraft:clay": (160, 166, 179),
    "minecraft:moss_carpet": (89, 110, 45), "minecraft:azalea": (98, 124, 48), "minecraft:flowering_azalea": (124, 116, 110),
    "minecraft:fern": (80, 120, 50), "minecraft:brown_mushroom": (150, 112, 82), "minecraft:glow_lichen": (112, 140, 122),
    "minecraft:cave_vines_plant": (96, 116, 40), "minecraft:cave_vines": (220, 160, 60),
    "minecraft:pointed_dripstone": (130, 104, 90),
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


def paredes(v, h, X, Z, rocha=None):
    """A pele das faces (parede.py) no recorte: (índice [z, x] com 0 = nada, k = specs[k-1], specs) ou None."""
    from .chao import _mascara_area
    from .parede import FACE_MIN, mais_baixo
    cfg = (v.vegetacao or {}).get("chao") or {}
    areas = [(i, a) for i, a in enumerate(cfg.get("areas") or []) if a.get("parede") is not None]
    queda = (cfg.get("paredes") or {}).get("rocha_da_queda")
    if not areas and (rocha is None or not queda):
        return None
    g = Grade(X[0], Z[:, 0])
    y = np.floor(h - 0.5).astype(np.int64)
    face = (y - mais_baixo(y)) >= FACE_MIN
    idx = np.zeros(h.shape, np.int64)
    specs, nomes_ = [], []
    for i, a in areas:
        if a["parede"] not in nomes_:
            nomes_.append(a["parede"])
            specs.append(cfg["paredes"][a["parede"]])
        idx[_mascara_area(g, a, 100 + i, X, Z) & face] = nomes_.index(a["parede"]) + 1
    if rocha is not None and queda:
        specs.append(queda)
        idx[rocha & face & (idx == 0)] = len(specs)
    return (idx, specs) if idx.any() else None


AGUA_RASA = np.array((92, 158, 214), np.float64)
AGUA_FUNDA = np.array((24, 52, 128), np.float64)
ESPUMA = np.array((196, 224, 244), np.float64)
PEDRA_RIO = (118, 120, 112)


def agua_do_recorte(v, pl, terreno_v, x0, z0, w, d):
    """A água de verdade (a vitrine inteira, ~8 s) cortada no recorte: (chão já cavado, topo da água [z, x] com
    -inf no seco, lâmina das quedas [z, x] com o y de onde a água cai, pedras de rio) ou None fora da vitrine."""
    from .montar import fino_e_agua
    cfg = v.config.get("tamanho") or {}
    if not (v.agua.get("rios") or v.agua.get("lagos")) or not cfg:
        return None
    if x0 < 0 or z0 < 0 or x0 + w > cfg["x"] or z0 + d > cfg["z"]:
        return None
    _, _, _, _, h, ag = fino_e_agua(terreno_v, pl)
    sl = (slice(z0, z0 + d), slice(x0, x0 + w))
    topo = ag.nivel.copy()
    cai = np.full(topo.shape, -np.inf)                 # na coluna de baixo, até onde sobe a lâmina da queda
    molhado = ag.dono >= 0
    for dz, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
        viz = np.roll(np.where(molhado, topo, -np.inf), (dz, dx), (0, 1))
        cai = np.maximum(cai, np.where(molhado & (viz >= topo + 2), viz, -np.inf))
    return h[sl].copy(), topo[sl], cai[sl], ag.pedras[sl], ag.rocha[sl]


def cor_de(n):
    return COR_BLOCO.get(n.split("[", 1)[0], (125, 125, 125))


def _rochas_do_recorte(vd, terreno, ctx, h, x0, z0, w, d):
    """A pedra no ar que toca o recorte, assentada no chão. Se alguma forma passa da beira do recorte, o chão dela
    vem de um relevo maior (sem água), para o pé não assentar na beira repetida."""
    from .relevo import relevo_recorte
    from .rochas import Chao, caixa, eh_rocha, rochas
    its = [it for it in terreno if eh_rocha(it)]
    if not its:
        return []
    cx = (x0, z0, x0 + w - 1, z0 + d - 1)
    toca = []
    for it in its:
        a = caixa(it)
        if not (a[2] < cx[0] or cx[2] < a[0] or a[3] < cx[1] or cx[3] < a[1]):
            toca.append((it, a))
    if not toca:
        return []
    ux0 = min([x0] + [a[0] for _, a in toca]); uz0 = min([z0] + [a[1] for _, a in toca])
    ux1 = max([x0 + w - 1] + [a[2] for _, a in toca]); uz1 = max([z0 + d - 1] + [a[3] for _, a in toca])
    if (ux0, uz0, ux1, uz1) == cx:
        chao = Chao(h, x0, z0)
    else:
        hu = relevo_recorte(ux0, uz0, ux1 - ux0 + 1, uz1 - uz0 + 1, terreno, ctx)
        hu[z0 - uz0:z0 - uz0 + d, x0 - ux0:x0 - ux0 + w] = h           # dentro do recorte, o chão já com a água
        chao = Chao(hu, ux0, uz0)
    return rochas([it for it, _ in toca], chao, getattr(vd, "vegetacao", None))


def _rochas_de_cima(h, cor, lista, x0, z0):
    """A vista de cima com a pedra no ar: onde o alto da rocha passa do chão, vale a rocha (altura e cor do topo)."""
    if not lista:
        return h, cor
    nz, nx = h.shape
    h, cor = h.copy(), cor.copy()
    for r in lista:
        i, j = r.x - x0, r.z - z0
        ok = (i >= 0) & (i < nx) & (j >= 0) & (j < nz)
        if not ok.any():
            continue
        i, j, y, b = i[ok], j[ok], r.y[ok], r.bloco[ok]
        ordem = np.lexsort((y, j * nx + i))                # por coluna, o mais alto por último
        col = (j * nx + i)[ordem]
        ult = np.r_[col[1:] != col[:-1], True]
        jj, ii, yy, bb = j[ordem][ult], i[ordem][ult], y[ordem][ult], b[ordem][ult]
        sobe = yy + 1 > h[jj, ii]
        pal = np.array([cor_de(n) for n in r.nomes], np.float64)
        h[jj[sobe], ii[sobe]] = yy[sobe] + 1.0
        cor[jj[sobe], ii[sobe]] = pal[bb[sobe]]
    return h, cor


def obliqua(h, cor, camaras, x0, z0, de="sul", k=0.55, escala=2, parede=None, agua=None, rochas=None, teto=None):
    """Vista oblíqua em voxels, fatia por fatia de trás para a frente (pintor ao contrário: a da frente primeiro,
    só pinta onde ainda está vazio). As câmaras viram ar de verdade. `parede` = paredes(...): as faces pintadas
    com a mesma escolha de bloco do jogo. `rochas` = lista de rochas.Rocha (pedra no ar), com os blocos delas."""
    from .parede import deslocamento, escolher, nomes as nomes_parede
    from osw.core.cavemodel import chamber_air
    nz, nx = h.shape
    hi = np.ceil(h - 0.5).astype(int)              # primeiro ar
    chao_i = hi.copy()
    topo_agua = np.full(h.shape, -10 ** 6)
    base_queda = np.full(h.shape, 10 ** 6)
    if agua is not None:                             # a água entra como coluna até o nível; a queda, como lâmina
        nivel, cai = agua
        molhado = np.isfinite(nivel)
        topo_agua[molhado] = np.maximum(nivel, cai)[molhado].astype(int)
        base_queda[molhado] = nivel[molhado].astype(int)
        hi = np.where(molhado, np.maximum(hi, topo_agua + 1), hi)
    ymin = int(hi.min()) - 6
    ymax = int(hi.max()) + 1
    rochas = [r for r in (rochas or []) if len(r)]
    if rochas:
        ymax = max(ymax, max(int(r.y.max()) for r in rochas) + 2)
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
        sol[j0:j1, :, i0:i1] &= ~chamber_air(c, teto, xx, yy, zz)
    rk = None
    if rochas:                                       # a pedra no ar: índice + 1 na paleta de todas as rochas
        rk = np.zeros(sol.shape, np.uint16)
        pal_r, base_ = [], 0
        for r in rochas:
            pal_r += [cor_de(n) for n in r.nomes]
            i, j, yy = r.x - x0, r.z - z0, r.y - ymin
            ok = (i >= 0) & (i < nx) & (j >= 0) & (j < nz) & (yy >= 0) & (yy < ny)
            rk[j[ok], yy[ok], i[ok]] = r.bloco[ok] + 1 + base_
            base_ += len(r.nomes)
        pal_r = np.array([(0, 0, 0)] + pal_r, np.float64)
        sol |= rk > 0
    # gira para a câmera
    rot = {"sul": lambda a: a, "norte": lambda a: a[::-1, :, ::-1],
           "leste": lambda a: np.transpose(a, (2, 1, 0))[:, :, ::-1], "oeste": lambda a: np.transpose(a, (2, 1, 0))[::-1]}[de]
    rotc = {"sul": lambda a: a, "norte": lambda a: a[::-1, ::-1], "leste": lambda a: np.transpose(a, (1, 0, 2))[:, ::-1],
            "oeste": lambda a: np.transpose(a, (1, 0, 2))[::-1]}[de]
    sol = rot(sol)
    if rk is not None:
        rk = rot(rk)
    cor = rotc(cor)
    hi = rotc(hi[..., None])[..., 0]
    chao_i, topo_agua, base_queda = (rotc(a[..., None])[..., 0] for a in (chao_i, topo_agua, base_queda))
    if parede is not None:                          # índice, x, z locais e o deslocamento das faixas, girados
        pidx, specs = parede
        Xl, Zl = np.meshgrid(Xw, Zw)
        off = np.zeros(pidx.shape)
        for q, sp in enumerate(specs):
            m = pidx == q + 1
            off[m] = deslocamento(sp, Xl[m], Zl[m])
        pg = rotc(np.stack([pidx, Xl, Zl, off], -1).astype(np.float64))
        p_idx, p_x, p_z, p_off = pg[..., 0].astype(np.int64), pg[..., 1], pg[..., 2], pg[..., 3]
        pal = [np.array([COR_BLOCO.get(n, (125, 125, 125)) for n in nomes_parede(sp)], np.float64) for sp in specs]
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
        if parede is not None and (p_idx[z] > 0).any():
            rocha = rocha.copy()
            for q, sp in enumerate(specs):
                sel = p_idx[z] == q + 1
                if sel.any():
                    ii = escolher(sp, p_x[z][sel][None, :].astype(np.int64), Y[:, None], p_z[z][sel][None, :].astype(np.int64),
                                  p_off[z][sel][None, :])
                    rocha[:, sel] = pal[q][ii]
        c = np.where(superf[..., None], base, rocha)
        if rk is not None and rk[z].any():
            c = np.where((rk[z] > 0)[..., None], pal_r[rk[z]], c)
        molha = (Y[:, None] >= chao_i[z][None, :]) & (Y[:, None] <= topo_agua[z][None, :])
        if molha.any():
            fundo_ = np.clip((topo_agua[z] - chao_i[z]) / 8.0, 0, 1)[None, :, None]
            cor_a = AGUA_RASA + (AGUA_FUNDA - AGUA_RASA) * fundo_
            queda = (Y[:, None] > base_queda[z][None, :])[..., None]
            cor_a = np.where(queda, ESPUMA - 26 * ((np.arange(nx)[None, :, None] + Y[:, None, None] // 3) % 2), cor_a)
            c = np.where(molha[..., None], cor_a, c)
        luz = np.where(topo_, 1.0, np.where(frente, 0.74, 0.6))
        luz = luz * np.where(s & ~esq, 1.08, 1.0) * np.where(s & ~dirt, 0.86, 1.0)
        # dentro do vão (piso da câmara abaixo da superfície da coluna; parede cuja frente é ar escavado): sombra
        hi_frente = hi[z + 1] if z + 1 < nz else np.full(nx, -10**6)
        vao = (topo_ & (Y[:, None] < hi[z][None, :] - 2)) | (frente & (Y[:, None] < hi_frente[None, :] - 1))
        luz = np.where(vao, luz * 0.5, luz)
        c = c * luz[..., None]
        off = int(round(z * k))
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


OUT = Path(__file__).resolve().parents[2] / "out" / "relevo"
LADOS = ("sul", "leste", "norte", "oeste")
MAX_LADO = 1024


def caixa_de(v, alvo: str, margem: int = 48):
    """(x0, z0, largura, profundidade) de um item de terreno (id em terreno/*.yaml) ou de uma marca da mesa."""
    pts = None
    for it in list(v.terreno) + list(getattr(v, "terreno_propostas", [])):
        if it.get("id") == alvo:
            if it.get("pontos"):
                pts = np.asarray(it["pontos"], float)
                r = float(it.get("raio", 0)) if len(pts) == 1 else float(it.get("largura", 0)) / 2
            else:
                pts = np.asarray([it["centro"]], float)
                r = max(float(x) for x in it["raio"]) if isinstance(it.get("raio"), list) else float(it.get("raio", 0))
            break
    if pts is None:
        import json
        arq = v.pasta / "marcas.json"
        dados = json.loads(arq.read_text(encoding="utf-8")) if arq.exists() else {}
        for m in dados.get("marcas", dados if isinstance(dados, list) else []):
            if m.get("id") == alvo and m.get("pontos"):
                pts, r = np.asarray(m["pontos"], float), float(m.get("raio", 0))
                break
    if pts is None:                       # o nome de um relevo (/relevo): a caixa do rascunho ou da ficha
        import json
        import yaml
        rasc, ficha = OUT / alvo / "proposta.yaml", OUT / alvo / "ficha.json"
        if rasc.exists() and (yaml.safe_load(rasc.read_text(encoding="utf-8")) or {}).get("caixa"):
            return tuple(int(q) for q in yaml.safe_load(rasc.read_text(encoding="utf-8"))["caixa"])
        if ficha.exists():
            return tuple(int(q) for q in json.loads(ficha.read_text(encoding="utf-8"))["alvo"]["caixa"])
        raise ValueError(f"'{alvo}' não é item de terreno, marca da mesa nem relevo (out/relevo/<id>)")
    x0, z0 = pts.min(axis=0) - r - margem
    x1, z1 = pts.max(axis=0) + r + margem
    return int(x0), int(z0), int(x1 - x0), int(z1 - z0)


def _delta(h, antes):
    """Imagem do delta de altura: vermelho sobe, azul desce, cinza não muda."""
    dl = h - antes
    a = np.clip(np.abs(dl) / 30.0, 0, 1)[..., None]
    sobe = np.array([214, 60, 40]); desce = np.array([40, 90, 214]); nada = np.array([128, 128, 128])
    cor = np.where((dl > 0)[..., None], nada + (sobe - nada) * a, nada + (desce - nada) * a)
    cor[np.abs(dl) < 0.5] = nada
    return Image.fromarray(cor.astype(np.uint8))


def com_propostas(v, propostas=None) -> list:
    """Os pincéis valendo com as propostas do /relevo (`estado: proposta`, MESA_RELEVO.md R1) no fim, tirando os que
    elas substituem (`substitui: [ids]`). É a ordem do construir depois de aceitas: terreno/relevo_<id>.yaml vem
    depois de formas.yaml."""
    props = list(getattr(v, "terreno_propostas", []) if propostas is None else propostas)
    tira = {s for p in props for s in (p.get("substitui") or [])}
    return [it for it in v.terreno if it.get("id") not in tira] + props


def vitrine_com(v, propostas=None):
    """Uma cópia rasa da vitrine em que as propostas já valem (para a prévia, os croquis e as câmaras)."""
    import copy
    vd = copy.copy(v)
    vd.terreno = com_propostas(v, propostas)
    vd.terreno_propostas = []
    return vd


def rodar(v, x0, z0, w, d, de="sul", nome=None, k=0.35, sem=None, lados=None, pasta=None, propostas=None):
    """Roda a prévia no recorte e grava em out/relevo/<nome>/: cima.png, obliqua_<lado>.png, delta.png (quando há
    o que comparar) e previa.json. As propostas (`propostas`, padrão: os pincéis de `estado: proposta` da vitrine)
    entram no "depois"; o "antes" é o terreno valendo. `sem` = ids a tirar para o "antes" em vez disso.
    Devolve o dicionário do previa.json."""
    import json
    from .marcas import plano as fazer_plano
    from .montar import Contexto, _itens
    from .relevo import relevo_recorte
    w, d = min(int(w), MAX_LADO), min(int(d), MAX_LADO)
    x0, z0 = int(x0), int(z0)
    t0 = time.time()
    pl = fazer_plano(v)
    props = list(getattr(v, "terreno_propostas", []) if propostas is None else propostas)
    vd = vitrine_com(v, props)
    terreno, _ = _itens(vd, pl)
    ctx = Contexto(vitrine=v.semente, nivel_do_mar=int(v.config["nivel_do_mar"]),
                   tamanho=(v.config["tamanho"]["x"], v.config["tamanho"]["z"]))
    g = Grade.blocos(x0, z0, w, d)
    h = relevo_recorte(x0, z0, w, d, terreno, ctx)
    if sem:
        antes = relevo_recorte(x0, z0, w, d, [it for it in terreno if it.get("id") not in set(sem)], ctx)
    elif props:
        sem = [it["id"] for it in props]
        antes = relevo_recorte(x0, z0, w, d, _itens(v, pl)[0], ctx)
    else:
        antes = None
    t1 = time.time()
    X, Z = g.malha()
    hp = np.pad(h, 1, mode="edge")
    incl = np.maximum(np.abs(hp[1:-1, 2:] - hp[1:-1, :-2]), np.abs(hp[2:, 1:-1] - hp[:-2, 1:-1])) / 2.0
    molhado_ = agua_ = None
    h_relevo = h
    try:
        agua_ = agua_do_recorte(v, pl, vd, x0, z0, w, d)
    except ValueError as e:                          # a água de uma proposta ainda quebrada não derruba a forma
        print(f"  prévia sem água: {e}")
    if agua_ is not None:
        h_relevo = h
        h, nivel_, cai_, pedras_, rocha_ = agua_
        molhado_ = np.isfinite(nivel_)
        hp = np.pad(h, 1, mode="edge")
        incl = np.maximum(np.abs(hp[1:-1, 2:] - hp[1:-1, :-2]), np.abs(hp[2:, 1:-1] - hp[:-2, 1:-1])) / 2.0
    cor = pele(v, h, X, Z, incl)
    if agua_ is not None:
        cor[pedras_] = PEDRA_RIO
        cor[rocha_ & (incl >= 0.75)] = PEDRA_RIO
    cams = _camaras(vd, x0, z0, w, d)
    from .vaos import teto
    pedras_ar = _rochas_do_recorte(vd, terreno, ctx, h, x0, z0, w, d)
    if cams and x0 >= 0 and z0 >= 0:                  # a caverna viva do recorte (o chão de fora vem do recorte)
        from .caverna import vida
        hv = np.full((z0 + d, x0 + w), 0.0)
        hv[z0:, x0:] = h
        cv, rel_cv = vida(vd, hv, cams, teto(vd), caixa=(x0, z0, w, d))
        pedras_ar = pedras_ar + cv
    par = paredes(v, h, X, Z, None if agua_ is None else rocha_)
    pasta = Path(pasta) if pasta else OUT / (nome or f"{x0}_{z0}")
    pasta.mkdir(parents=True, exist_ok=True)
    cima_h, cima_cor = h, cor
    if molhado_ is not None:
        fundo_ = np.clip((nivel_ - (np.ceil(h - 0.5) - 1)) / 8.0, 0, 1)
        cima_h = np.where(molhado_, np.where(molhado_, nivel_, 0) + 1.0, h)
        cima_cor = np.where(molhado_[..., None], AGUA_RASA + (AGUA_FUNDA - AGUA_RASA) * np.nan_to_num(fundo_)[..., None],
                            cor)
        cima_cor = np.where((molhado_ & np.isfinite(cai_))[..., None], ESPUMA, cima_cor)
    cima_h, cima_cor = _rochas_de_cima(cima_h, cima_cor, pedras_ar, x0, z0)
    de_cima(cima_h, cima_cor).save(pasta / "cima.png")
    imgs = {"cima": "cima.png"}
    for lado in (lados or [de]):
        obliqua(h, cor, cams, x0, z0, de=lado, k=k, parede=par,
                agua=None if agua_ is None else (nivel_, cai_), rochas=pedras_ar,
                teto=teto(vd)).save(pasta / f"obliqua_{lado}.png")
        imgs[f"obliqua_{lado}"] = f"obliqua_{lado}.png"
    info = {"x0": x0, "z0": z0, "largura": w, "profundidade": d, "imagens": imgs,
            "chao": [float(h.min() - 1), float(h.max() - 1)], "camaras": [c.id for c in cams],
            "rochas": [{"id": r.id, "blocos": len(r), "y": [int(r.y.min()), int(r.y.max())] if len(r) else None}
                       for r in pedras_ar],
            "tempo": {"relevo": round(t1 - t0, 1), "imagens": round(time.time() - t1, 1)}}
    from .carta import avisos, medidas
    info["carta"] = {"medidas": medidas(h_relevo)}
    info["carta"]["avisos"] = avisos(info["carta"]["medidas"])
    if antes is not None:
        _delta(h_relevo, antes).save(pasta / "delta.png")
        dl = h_relevo - antes
        info["imagens"]["delta"] = "delta.png"
        mexe = np.abs(dl) >= 0.5
        info["delta"] = {"sem": list(sem), "sobe_ate": round(float(dl.max()), 1), "desce_ate": round(float(-dl.min()), 1),
                         "colunas": int(mexe.sum()), "media": round(float(np.abs(dl[mexe]).mean()), 1) if mexe.any() else 0.0}
    (pasta / "previa.json").write_text(json.dumps(info, ensure_ascii=False, indent=1), encoding="utf-8")
    dt = info["tempo"]
    extra = f"; delta: sobe até {info['delta']['sobe_ate']}, desce até {info['delta']['desce_ate']}" if antes is not None else ""
    print(f"prévia {x0},{z0} {w}x{d}: relevo {dt['relevo']} s, imagens {dt['imagens']} s; chão "
          f"{info['chao'][0]:.0f}..{info['chao'][1]:.0f}; {len(cams)} câmara(s), {len(pedras_ar)} pedra(s) no ar{extra} -> {pasta}")
    cm = info["carta"]["medidas"]
    print(f"carta: morno {cm['morno']:.0%}, protagonista {cm['protagonista']:.0f}, maior paredão {cm['maior_face']:.0f}, "
          f"parede {cm['faces_altas']:.1%} do recorte, desnível p90 {cm['desnivel_p90']:.0f}")
    for a_ in info["carta"]["avisos"]:
        print("  aviso da carta: " + a_)
    return info


def argumentos(ap):
    """Os argumentos da prévia (os mesmos em `python -m mesa relevo previa`)."""
    ap.add_argument("caixa", nargs="*", help="x0 z0 largura profundidade (locais), ou o id de um item de terreno ou "
                                              "de uma marca da mesa")
    ap.add_argument("--de", default="sul", choices=LADOS + ("todos",), help="de que lado a câmera olha")
    ap.add_argument("--k", type=float, default=0.35, help="inclinação da câmera (0.15 rasante, 0.55 de cima)")
    ap.add_argument("--nome", help="pasta em out/relevo (padrão: o id ou x0_z0)")
    ap.add_argument("--sem", help="ids separados por vírgula a tirar para o delta (padrão: os de estado: proposta)")
    ap.add_argument("--margem", type=int, default=48, help="com id: folga em volta, em blocos")


def de_argumentos(v, a):
    if len(a.caixa) == 1:
        x0, z0, w, d = caixa_de(v, a.caixa[0], a.margem)
        nome = a.nome or a.caixa[0]
    elif len(a.caixa) == 4:
        x0, z0, w, d = (int(float(x)) for x in a.caixa)
        nome = a.nome
    else:
        raise SystemExit("prévia: dê x0 z0 largura profundidade, ou o id de um item de terreno ou marca")
    lados = list(LADOS) if a.de == "todos" else [a.de]
    sem = [s for s in a.sem.split(",") if s] if a.sem else None
    return rodar(v, x0, z0, w, d, de=lados[0], nome=nome, k=a.k, sem=sem, lados=lados)


def main():
    from mesa.dados import carregar
    ap = argparse.ArgumentParser()
    ap.add_argument("vitrine")
    argumentos(ap)
    a = ap.parse_args()
    v = carregar(Path(__file__).resolve().parents[2] / "vitrines" / a.vitrine)
    de_argumentos(v, a)


if __name__ == "__main__":
    main()
