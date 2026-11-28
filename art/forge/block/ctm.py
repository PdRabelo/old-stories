"""Textura conectada e padrão multibloco (docs/FORJA_ITENS_V3.md 5.7.2, `ctm`), sem depender de outro mod.

O arquivo do bloco define `build()` -> dict com uma ou duas camadas, desenhadas na ordem:

    pattern = (imagem RGBA 16N x 16M, (N, M))     um desenho grande cortado em N x M blocos: cada face usa o
                                                  pedaço (posição do bloco módulo N, M) -> enxaimel, painel
                                                  entalhado 2x2, mosaico
    connect = {single, horizontal, vertical,      a borda que some entre blocos iguais (método "compacto" do
               inner, center}: 5 imagens 16x16    CTM: 5 desenhos cobrem as 47 combinações). Com `pattern`
                                                  embaixo, a borda é uma sobreposição (transparente no meio);
                                                  sozinha (vidro), cada imagem traz o preenchimento também

    Com as duas camadas, o install NÃO manda duas camadas ao jogo: compõe a folha `composed` (5 tipos de borda x
    pedaços do padrão, ver composed()) e o jogo desenha um quad por quadrante. Quads coplanares piscavam.

    isolated = imagem 16x16 (opcional)              o desenho do bloco SEM vizinho no plano da face, no lugar
                                                  do pedaço do padrão (a janela 1x1 mostra a roseta inteira,
                                                  não um pedaço qualquer da folha). O padrão só depende da
                                                  posição (módulo N): não há como centrar um desenho numa área
                                                  conectada; desenhe a folha para ficar boa em qualquer corte

    connect_set(frame_h, frame_v, fill, width, corner) monta os 5 desenhos a partir de uma moldura; `corner`
    (enfeite de canto) vai só no desenho `single`, cujos quadrantes só aparecem nos 4 cantos de fora da área
    conectada inteira (botão de chumbo, cantoneira de ferro);
    material_tile(material, ramp) pinta um tile com um material de forge.materials (vidro: glass_block).

Como o jogo escolhe (carregador `oldstories:ctm`, client/render/CtmModel.java, a mesma conta de face_quadrants):
cada face é dividida em 4 quadrantes de 8x8; cada quadrante olha 3 vizinhos no plano da face (o do lado, o de
cima ou de baixo e a diagonal) e usa o quadrante correspondente de:
    lado e vertical iguais, diagonal igual -> center     lado e vertical iguais, diagonal não -> inner
    só o lado igual -> horizontal (borda em cima/embaixo)  só o vertical igual -> vertical (borda nos lados)
    nenhum -> single (moldura inteira)
"Igual" = o mesmo bloco. Eixos de cada face (vista de fora; direita r, cima u, em blocos), os mesmos da UV
padrão do jogo: north r=-x; south r=+x; west r=+z; east r=-z (u=+y nas quatro); up r=+x u=-z; down r=+x u=+z.
Pedaço do padrão: coluna = (p . r) mod N, linha = (-(p . u)) mod M, contando de cima.

META: kind="ctm", render_type ("minecraft:cutout" padrão; "minecraft:translucent" para vidro), glass (True:
não desenha a face entre dois blocos iguais e deixa a luz passar, como o vidro vanilla), light, sound.
"""
from __future__ import annotations

import numpy as np
from PIL import Image

ORDER = ("single", "horizontal", "vertical", "inner", "center")
AXES = {  # face -> (r, u) em blocos
    "north": ((-1, 0, 0), (0, 1, 0)), "south": ((1, 0, 0), (0, 1, 0)),
    "west": ((0, 0, 1), (0, 1, 0)), "east": ((0, 0, -1), (0, 1, 0)),
    "up": ((1, 0, 0), (0, 0, -1)), "down": ((1, 0, 0), (0, 0, 1)),
}


def _arr(img):
    return np.asarray(img.convert("RGBA") if isinstance(img, Image.Image) else img, np.uint8)


def connect_set(frame_h, frame_v=None, fill=None, width=2, inner_size=None, corner=None):
    """Os 5 desenhos da borda conectada a partir de uma moldura.
    frame_h: textura 16x16 das réguas horizontais (madeira com veio deitado); frame_v: das verticais (padrão:
    frame_h girada 90°); fill: o miolo (None = transparente, para sobrepor a um `pattern`); width: espessura da
    moldura em texels; inner_size: o quadradinho do canto de dentro (padrão = width); corner: imagem 16x16 RGBA composta por cima de
    `single` (os pixels opacos perto dos cantos viram enfeite dos 4 cantos de fora da área inteira).
    -> {nome: Image RGBA}."""
    H = _arr(frame_h)
    V = _arr(frame_v) if frame_v is not None else np.rot90(H).copy()
    F = _arr(fill) if fill is not None else np.zeros((16, 16, 4), np.uint8)
    w = int(width)
    s = int(inner_size or w)
    yy, xx = np.mgrid[0:16, 0:16]
    top, bot = yy < w, yy >= 16 - w
    left, right = xx < w, xx >= 16 - w
    out = {}
    for name in ORDER:
        img = F.copy()
        if name == "single":
            img[top | bot] = H[top | bot]
            img[left | right] = V[left | right]
        elif name == "horizontal":
            img[top | bot] = H[top | bot]
        elif name == "vertical":
            img[left | right] = V[left | right]
        elif name == "inner":
            cmask = ((yy < s) | (yy >= 16 - s)) & ((xx < s) | (xx >= 16 - s))
            img[cmask] = V[cmask]
        if name == "single" and corner is not None:
            C = _arr(corner)
            on = C[..., 3] > 127
            img[on] = C[on]
        out[name] = Image.fromarray(img, "RGBA")
    return out


def material_tile(material, ramp, size=16, seed=0, hue_shift=(-8, 6), **params):
    """Um tile (RGBA) pintado com um material de forge.materials (glass_block, plaster, metal_forged...): face
    plana de frente, borda = distância à borda do tile, u ao longo de X. O alfa do material (vidro) vai para a
    imagem. O ruído dos materiais NÃO é periódico: use em desenho que não repete visivelmente (vidro, miolo
    liso) ou cubra a costura com a moldura."""
    from forge.color import RampSet, to_rgb
    from forge.materials import MATERIALS, SurfaceField
    n = size
    yy, xx = np.mgrid[0:n, 0:n].astype(float)
    edge = np.minimum.reduce([xx, yy, n - 1 - xx, n - 1 - yy])
    normal = np.zeros((n, n, 3))
    normal[..., 2] = 1.0
    f = SurfaceField(mask=np.ones((n, n), bool), edge=edge, normal=normal, I=np.full((n, n), 0.62),
                     u=xx / (n - 1), v=1 - 2 * yy / (n - 1), au=xx, av=yy, y=yy / (n - 1), axis=(1.0, 0.0),
                     texel=1.0, hue_shift=hue_shift, seed=seed)
    surf = MATERIALS[material](f, RampSet().dense(ramp), **params)
    rgba = np.zeros((n, n, 4), np.uint8)
    rgba[..., :3] = np.clip(np.rint(to_rgb(surf.color)), 0, 255)
    a = np.ones((n, n)) if surf.alpha is None else np.clip(surf.alpha, 0, 1)
    rgba[..., 3] = np.rint(a * 255)
    return Image.fromarray(rgba, "RGBA")


def check(name, built, meta):
    """-> (erros, avisos)."""
    errors, warnings = [], []
    if not built.get("pattern") and not built.get("connect"):
        errors.append("ctm sem camada (pattern e/ou connect)")
    if built.get("pattern"):
        img, (n, m) = built["pattern"]
        if img.size != (16 * n, 16 * m):
            errors.append(f"pattern {img.size} não é 16N x 16M para N, M = {n}, {m}")
        if _arr(img)[..., 3].min() < 255 and "translucent" not in meta.get("render_type", ""):
            warnings.append("pattern com transparência num bloco cutout (buracos na parede)")
    if built.get("connect"):
        c = built["connect"]
        miss = [k for k in ORDER if k not in c]
        if miss:
            errors.append(f"connect sem {miss}")
        for k, img in c.items():
            if img.size != (16, 16):
                errors.append(f"connect.{k} {img.size} (precisa 16x16)")
    if built.get("isolated") is not None and built["isolated"].size != (16, 16):
        errors.append(f"isolated {built['isolated'].size} (precisa 16x16)")
    imgs = ([built["pattern"][0]] if built.get("pattern") else []) + list((built.get("connect") or {}).values())
    if built.get("isolated") is not None:
        imgs.append(built["isolated"])
    if imgs:
        allpx = np.concatenate([_arr(i).reshape(-1, 4) for i in imgs])
        op = allpx[allpx[..., 3] > 0]
        ncol = len(np.unique(op[:, :3], axis=0)) if len(op) else 0
        if ncol > 64:
            warnings.append(f"{ncol} cores nas texturas (> 64: ruído; junte tons)")
        if "translucent" in meta.get("render_type", ""):
            al = op[:, 3] / 255.0
            glassy = (al > 0.05) & (al < 0.95)
            if not glassy.any():
                warnings.append("translucent sem nenhum texel translúcido (alfa todo 0 ou 1): use cutout")
            else:
                med = float(np.median(al[glassy]))
                if not 0.15 <= med <= 0.75:
                    warnings.append(f"vidro com alfa mediano {med:.2f} (fora de 0,15..0,75: some ou vira parede)")
    a = None
    if built.get("connect") and not built.get("pattern"):
        a = _arr(built["connect"]["center"])[..., 3]
    if a is not None and (a < 255).any() and (a > 0).any() and "translucent" not in meta.get("render_type", ""):
        warnings.append("alfa parcial com render_type cutout: o jogo recorta em 0,5 (use translucent no vidro)")
    return errors, warnings


# ============================================================================ a conta (igual à do Java)

def quadrants(same, pos, face):
    """Para uma face do bloco em `pos`, o desenho de cada quadrante: {(qu, qv): nome}. same(p) -> bool diz se o
    bloco em p é igual. qu = 0 esquerda / 1 direita; qv = 0 cima / 1 baixo (vistos de fora)."""
    r, u = (np.array(v) for v in AXES[face])
    p = np.array(pos)
    out = {}
    for qu in (0, 1):
        for qv in (0, 1):
            h = r if qu else -r
            v = u if qv == 0 else -u
            a, b, d = same(tuple(p + h)), same(tuple(p + v)), same(tuple(p + h + v))
            out[(qu, qv)] = ("center" if d else "inner") if (a and b) else \
                ("horizontal" if a else ("vertical" if b else "single"))
    return out


def isolated(same, pos, face):
    """Nenhum vizinho igual nos 4 lados no plano da face (o bloco aparece sozinho naquela face)."""
    r, u = (np.array(v) for v in AXES[face])
    p = np.array(pos)
    return not any(same(tuple(p + d)) for d in (r, -r, u, -u))


def pattern_piece(pos, face, n, m):
    r, u = (np.array(v) for v in AXES[face])
    p = np.array(pos)
    return int(np.dot(p, r)) % n, int(-np.dot(p, u)) % m


def over(bottom, top):
    """Composição alfa "por cima" (float RGBA 0..255), a mesma do jogo para uma camada sobre a outra."""
    ta, ba = top[..., 3:4] / 255.0, bottom[..., 3:4] / 255.0
    oa = ta + ba * (1 - ta)
    rgb = np.where(oa > 0, (top[..., :3] * ta + bottom[..., :3] * ba * (1 - ta)) / np.maximum(oa, 1e-6), 0)
    return np.concatenate([rgb, oa * 255.0], -1)


def piece_index(built, pos, face, same):
    """A linha da folha composta que a face usa: o pedaço do padrão (j * N + i) ou o desenho isolado (N * M)."""
    if not built.get("pattern"):
        return 0
    n, m = built["pattern"][1]
    if built.get("isolated") is not None and isolated(same, pos, face):
        return n * m
    i, j = pattern_piece(pos, face, n, m)
    return j * n + i


def composed(built):
    """A folha que o jogo usa quando há padrão E borda: 5 colunas (ORDER) x P linhas (os pedaços do padrão e,
    se houver, o desenho isolado), cada célula 16x16 = o pedaço com a borda daquele tipo já composta por cima.
    Desenhar as duas camadas como quads coplanares (como a grama) piscava: o padrão é um quad 16x16 e a borda
    são 4 quads 8x8, então o jogo rasteriza profundidades um pouco diferentes (z-fighting na parede e na mão)
    e, no vidro translúcido, a ordem dos quads muda com a câmera. Composta, cada quadrante é um quad só.
    -> (Image RGBA 80 x 16P, P)."""
    img, (n, m) = built["pattern"]
    pat = _arr(img).astype(float)
    pieces = [pat[16 * j:16 * j + 16, 16 * i:16 * i + 16] for j in range(m) for i in range(n)]
    if built.get("isolated") is not None:
        pieces.append(_arr(built["isolated"]).astype(float))
    c = {k: _arr(v).astype(float) for k, v in built["connect"].items()}
    sheet = np.zeros((16 * len(pieces), 16 * len(ORDER), 4), float)
    for r, piece in enumerate(pieces):
        for t, k in enumerate(ORDER):
            sheet[16 * r:16 * r + 16, 16 * t:16 * t + 16] = over(piece, c[k])
    return Image.fromarray(np.clip(np.rint(sheet), 0, 255).astype(np.uint8), "RGBA"), len(pieces)


def face_image(built, pos, face, same):
    """A face como o jogo a desenha (16x16 RGBA), para a prévia e a vitrine."""
    out = np.zeros((16, 16, 4), float)
    if built.get("pattern"):
        img, (n, m) = built["pattern"]
        i, j = pattern_piece(pos, face, n, m)
        out = _arr(img)[16 * j:16 * j + 16, 16 * i:16 * i + 16].astype(float)
        if built.get("isolated") is not None and isolated(same, pos, face):
            out = _arr(built["isolated"]).astype(float)
    if built.get("connect"):
        c = {k: _arr(v).astype(float) for k, v in built["connect"].items()}
        for (qu, qv), nm in quadrants(same, pos, face).items():
            sl = (slice(8 * qv, 8 * qv + 8), slice(8 * qu, 8 * qu + 8))
            top = c[nm][sl]
            out[sl] = over(out[sl], top) if built.get("pattern") else top
    return Image.fromarray(np.clip(np.rint(out), 0, 255).astype(np.uint8), "RGBA")


def add_to_scene(sc, built, cells, glass=False):
    """Põe os blocos ctm `cells` (conjunto de posições) na Scene com a textura escolhida face a face. Vidro:
    as faces entre dois blocos iguais não são desenhadas (como o jogo) e vão para a camada translúcida."""
    from . import scene as S
    same = lambda p: p in cells
    for pos in cells:
        faces = {f: face_image(built, pos, f, same) for f in AXES}
        if not glass:
            sc.cube(pos, faces)
            continue
        els, texs = [], []
        for f, d in S.DIRS.items():
            if tuple(a + b for a, b in zip(pos, d)) in cells:
                continue
            el = {"from": [0, 0, 0], "to": [16, 16, 16], "faces": {f: {"uv": [0, 0, 16, 16]}}}
            sc.glass({"elements": [el]}, faces[f], pos)
    return sc


# ============================================================================ modelo do jogo

def tex_name(name, key):
    return f"{name}_{key}"


def _both(built):
    return bool(built.get("pattern")) and bool(built.get("connect"))


def textures(name, built):
    """{nome do arquivo (sem .png): Image} na pasta textures/block/ctm/. Padrão + borda: só a folha composta
    (composed()) e uma partícula 16x16; uma camada só: a imagem dela."""
    out = {}
    if _both(built):
        sheet, _ = composed(built)
        out[tex_name(name, "composed")] = sheet
        out[tex_name(name, "particle")] = sheet.crop((16 * ORDER.index("center"), 0, 16 * ORDER.index("center") + 16, 16))
        return out
    if built.get("pattern"):
        out[tex_name(name, "pattern")] = built["pattern"][0]
        if built.get("isolated") is not None:
            out[tex_name(name, "isolated")] = built["isolated"]
    for k, img in (built.get("connect") or {}).items():
        out[tex_name(name, f"c_{k}")] = img
    return out


def model_json(name, built, meta):
    tex = lambda key: f"oldstories:block/ctm/{tex_name(name, key)}"
    t, layers = {}, []
    if _both(built):
        _, pieces = composed(built)
        t["composed"] = tex("composed")
        t["particle"] = tex("particle")
        layers.append({"type": "composed", "texture": "#composed", "size": list(built["pattern"][1]),
                       "isolated": built.get("isolated") is not None})
        return {"parent": "minecraft:block/block", "loader": "oldstories:ctm",
                "render_type": meta.get("render_type", "minecraft:cutout"), "textures": t, "layers": layers}
    if built.get("pattern"):
        t["pattern"] = tex("pattern")
        layer = {"type": "pattern", "texture": "#pattern", "size": list(built["pattern"][1])}
        if built.get("isolated") is not None:
            t["isolated"] = tex("isolated")
            layer["isolated"] = "#isolated"
        layers.append(layer)
    if built.get("connect"):
        for k in ORDER:
            t[f"c_{k}"] = tex(f"c_{k}")
        layers.append({"type": "connect", "textures": [f"#c_{k}" for k in ORDER]})
    t["particle"] = t.get("pattern", t.get("c_single"))
    return {"parent": "minecraft:block/block", "loader": "oldstories:ctm",
            "render_type": meta.get("render_type", "minecraft:cutout"), "textures": t, "layers": layers}


def blockstate(name):
    return {"variants": {"": {"model": f"oldstories:block/{name}"}}}


def item_model(name):
    return {"parent": f"oldstories:block/{name}"}


# ============================================================================ prévias

def arrow_built():
    """Teste de orientação (como o do passo 3): padrão 2x2 de setas numeradas (cada pedaço diz a sua coluna e
    linha) e borda vermelha conectada. Numa parede 4x4, de fora, os números têm que ler 0 1 0 1 da esquerda
    para a direita e as setas apontar para cima, nas 4 direções e no chão."""
    from PIL import ImageDraw
    sheet = Image.new("RGBA", (32, 32), (230, 226, 214, 255))
    d = ImageDraw.Draw(sheet)
    for i in range(2):
        for j in range(2):
            x0, y0 = 16 * i, 16 * j
            d.polygon([(x0 + 8, y0 + 2), (x0 + 12, y0 + 7), (x0 + 4, y0 + 7)], fill=(40, 40, 160, 255))
            d.rectangle([x0 + 7, y0 + 7, x0 + 8, y0 + 12], fill=(40, 40, 160, 255))
            for b in range(i + 1):                        # coluna = pontos à direita
                d.point((x0 + 12 + b * 2, y0 + 12), fill=(10, 120, 10, 255))
            for b in range(j + 1):                        # linha = pontos à esquerda
                d.point((x0 + 2, y0 + 10 + b * 2), fill=(160, 20, 20, 255))
    red = Image.new("RGBA", (16, 16), (200, 30, 30, 255))
    return dict(pattern=(sheet, (2, 2)), connect=connect_set(red, red, None, width=1))


def _wall_scene(built, glass, window, wall_img, back_img, wall=(7, 5)):
    """A peça como ela aparece: janela/painel `window` (posições) numa parede de `wall_img`, com um cômodo atrás
    (parede de fundo e chão a 3 blocos), para a translucidez aparecer."""
    from . import scene as S
    sc = S.Scene()
    W, H = wall
    for x in range(W):
        for y in range(H):
            if (x, y, 0) not in window:
                sc.cube((x, y, 0), wall_img)
            sc.cube((x, y, 4), back_img)
        for z in range(1, 4):
            sc.cube((x, -1, z), back_img)
    add_to_scene(sc, built, set(window), glass)
    return sc


def card(name, built, meta, title=None):
    from forge import elements_render as ER
    from . import scene as S
    from .pieces import backdrop
    rows = []
    glass = bool(meta.get("glass"))
    # parede 4x4 de frente (norte), um bloco sozinho, um L e o piso 3x3
    wall = {(x, y, 0) for x in range(4) for y in range(4)}
    sc = add_to_scene(S.Scene(), built, wall, glass)
    rows.append(ER.label(S.nearest(sc.render_scale(16, yaw=0, pitch=0, size=(72, 72), center=(32, 32, 0)), 4),
                         "4x4 sozinho, de frente (1:1, ampliada)"))
    shapes = [({(0, 0, 0)}, "sozinho"), ({(x, y, 0) for x in range(3) for y in range(3)} - {(2, 2, 0)}, "L / canto"),
              ({(x, 0, z) for x in range(3) for z in range(3)}, "piso 3x3")]
    row = []
    for cells, lbl in shapes:
        s2 = add_to_scene(S.Scene(), built, cells, glass)
        row.append(ER.label(s2.render_fit(yaw=30, pitch=28, size=(200, 200)), lbl))
    rows.append(ER.hstack(row))
    # embutido numa parede (reboco e pedra), com um cômodo atrás: uma área 2x2 e uma 1x1
    window = {(1, 1, 0), (2, 1, 0), (1, 2, 0), (2, 2, 0), (4, 2, 0)}
    if not glass:                              # parede: a área embutida é maior (é ela que se julga)
        window = {(x, y, 0) for x in range(1, 4) for y in range(1, 4)} | {(5, 2, 0)}
    row = []
    for label, bg in (("na parede de reboco", "town_plaster"), ("na parede de pedra", "stone")):
        sc = _wall_scene(built, glass, window, backdrop(bg), backdrop("archipelago_plank"))
        row.append(ER.label(sc.render_persp(eye=(3.5, 2.5, -6.0), target=(3.5, 2.3, 0.5), size=(300, 220), fov=50),
                            label))
    sc = _wall_scene(built, glass, window, backdrop("town_plaster"), backdrop("archipelago_plank"))
    row.append(ER.label(sc.render_persp(eye=(3.5, 2.5, -6.0), target=(3.5, 2.3, 0.5), size=(300, 220), fov=50,
                                        bg=S.NIGHT, dim=0.3), "luz baixa"))
    rows.append(ER.hstack(row))
    row = []
    for dist, ppb in ((6, 57), (16, 21)):
        im = sc.render_scale(ppb, yaw=0, pitch=0, size=(ppb * 4, ppb * 3), center=(56, 40, 0))
        row.append(ER.label(S.nearest(im, max(1, 228 // im.width)), f"{dist} blocos"))
    rows.append(ER.hstack(row))
    head = ER.label(Image.new("RGB", (640, 2), (250, 248, 252)), f"{title or name} (ctm)")
    return ER.vstack([head] + rows)


def orientation_card():
    """O teste de setas: paredes 4x4 voltadas para as 4 direções e o piso, cada uma vista de fora."""
    from forge import elements_render as ER
    from . import scene as S
    b = arrow_built()
    row = []
    views = (("north", (0, 0, -1)), ("east", (1, 0, 0)), ("south", (0, 0, 1)), ("west", (-1, 0, 0)))
    yaw_of = {"north": 0, "east": 270, "south": 180, "west": 90}
    for face, n in views:
        if n[2]:
            cells = {(x, y, 0) for x in range(4) for y in range(4)}
        else:
            cells = {(0, y, z) for z in range(4) for y in range(4)}
        sc = add_to_scene(S.Scene(), b, cells)
        c = np.mean([np.array(p) * 16 + 8 for p in cells], 0)
        img = sc.render_scale(16, yaw=yaw_of[face], pitch=0, size=(72, 72), center=tuple(c))
        row.append(ER.label(S.nearest(img, 3), f"parede {face}"))
    cells = {(x, 0, z) for x in range(4) for z in range(4)}
    sc = add_to_scene(S.Scene(), b, cells)
    img = sc.render_scale(16, yaw=0, pitch=90, size=(72, 72), center=(32, 16, 32))
    row.append(ER.label(S.nearest(img, 3), "piso (de cima; sul no alto, seta = norte)"))
    return ER.hstack(row)
