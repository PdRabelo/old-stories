"""Peças de bloco com modelo 3D (docs/FORJA_ITENS_V3.md 5.7): o motor das formas que dão caráter ao lugar.

Tipos (META["kind"]) e o que o arquivo do bloco define:

    shape      peça solta presa ao chão, à parede ou ao teto (placa, lanterna, barril, caixote)
               model(m, face, variant)   face em META["faces"] (subconjunto de floor, wall, ceiling, lying)
               lying = DEITADA no chão (barril, tora solta, saco): o jogador escolhe agachando ao pôr no chão
    pillar     coluna e tora vertical que emenda em cima e embaixo
               model(m, part)            part em single, base, middle, top
    beam       viga e tora horizontal, ponta só nas pontas (o jogo escolhe o eixo X ou Z)
               model(m, part)            part em single, end_a, middle, end_b
    connected  móvel e parapeito que emendam na horizontal (mesa, banco, balaústre, prateleira)
               model(m, part)            part em single, left, middle, right
               model(m, part, variant)   com META["variants"] > 1 (arranjos sorteados por posição)
               META["support"] = "wall": peça de parede (parede ATRÁS, z > 8); sem isso, apoia no chão

Referencial de autoria (o mesmo para todos, px do bloco, origem no centro do chão):
    x e z de -8 a 8, y de 0 a 16; a FRENTE da peça olha para o norte (-Z).
    shape: cada face tem o próprio desenho, porque o suporte muda (a lanterna de parede tem braço, a de teto
      tem corrente). Hospedeiro: floor = bloco embaixo (y < 0); wall = parede ATRÁS (z > 8); ceiling = bloco
      em cima (y > 16); lying = chão embaixo, como floor (desenhe a peça já deitada, eixo em Z, frente para o
      norte). O jogo só gira em volta de Y (a `facing`), nunca deita o modelo sozinho.
    beam: desenhe ao longo do X; end_a é a ponta em -X (oeste). No eixo Z o jogo gira 90° (end_a vai para o
      norte).
    connected: left é a peça da ponta -X (o vizinho fica em +X); right a da ponta +X; middle tem vizinho dos
      dois lados. O jogo gira pela `facing` (a frente da peça).

Outros campos de META: name, name_en, sound, light (0..15), k (1 padrão; 2 só em peça pequena de detalhe),
collision (padrão: True em pillar/beam/connected, False em shape), render_type ("minecraft:cutout" padrão),
ao (oclusão de ambiente, padrão False), particle (textura de partícula, ex. "oldstories:block/imperial_brick"),
animate = dict(frames=4, frametime=15, interpolate=True) (textura animada: model() lê a fase em m.phase, de 0 a 1,
e só a pintura muda), particles = lista de partículas que a peça solta (connected; ParticleConnectedBlock),
looks = ["bota", "gaiola", ...] (shape, até 8: desenhos À ESCOLHA pela propriedade `look`, em vez de sorteados; o
model() recebe o índice em `variant`), look_yaw = {desenho: graus} (gira o modelo inteiro em y, no sentido contrário ao
relógio: a pétala na diagonal continua podendo inclinar) e look_box = {desenho: caixa} (contorno e colisão dele), sway (shape de teto que balança com o vento: sway.py), light_parts (pillar:
{parte: luz}, para acender só a ponta),
variants e weights (shape, connected e pillar: desenhos alternativos sorteados por posição), seat e seat_height (connected e shape:
sentar com a mão vazia),
states = dict(prop=[valores]) (connected e shape: propriedades de estado além de facing e part; o model() lê m.state, um dict),
state_default = dict (o estado do item, do cartão e de quem é posto no mundo), state_fix = fn(estado) -> estado
(combinação que não existe aponta para outra, que existe), state_meta = fn(estado) -> dict que troca campos do META
naquele estado (animate, particles, light), backdrop (fundo do cartão: "wall" ou "floor"), outline ("bounds": colisão e contorno de
seleção = UMA caixa em volta da peça; o padrão é uma caixa por parte, que num barril desenha cada aduela).

Biblioteca de partes: forge.block.parts (tábua, suporte, corrente, gaiola, tora, balaústre...). Pele de bloco
(a textura 16x16 de um bloco da forja, contínua entre blocos): skin(). Emblema pintado numa face: decal().

Autocrítica (5.7.3), feita no build:
  erro   limites do formato (forge.elements.check), elemento solto no ar (não toca outro nem o hospedeiro),
         faces coplanares sobrepostas (z-fighting), estado de conexão sem modelo
  aviso  densidade k=2 em peça grande, silhueta que some a 6 blocos, contraste baixo contra pedra, tábua e
         reboco, número de cores, mais de 60 elementos
O cartão (<nome>_card.png) mostra as partes, a peça sobre os 3 fundos, a 6 e a 16 blocos de dia e com luz
baixa, e a conexão montada (sozinha, ponta, meio).
"""
from __future__ import annotations

import itertools
import math

import numpy as np
from PIL import Image

from forge import elements as E
from forge import elements_render as ER
from forge import render as R
from forge.color import quantize_lab, srgb_to_oklab
from forge.core import Model, Paint

from . import motion as MO
from . import node as N
from . import sag as SG
from . import scene as S
from . import sway as SW

FACES = ("floor", "wall", "wall2", "wall4", "wall6", "ceiling", "lying")
WALL_GAPS = {"wall": 0, "wall2": 2, "wall4": 4, "wall6": 6}   # px que a face do hospedeiro passa do limite do bloco
FACINGS = ("north", "south", "west", "east")
Y_OF = {"north": 0, "east": 90, "south": 180, "west": 270}
MAX_LOOKS = 8                      # a propriedade `look` do jogo (LookShapeBlock) vai de 0 a 7
PARTS = {"pillar": ("single", "base", "middle", "top"), "beam": ("single", "end_a", "middle", "end_b"),
         "connected": ("single", "left", "middle", "right")}
CORNER_PARTS = ("corner_out", "corner_in")     # connected com META["corner"]: balcão que dobra em L
PIECE_KINDS = ("shape", "pillar", "beam", "connected")
OFFSET = (8.0, 0.0, 8.0)
ELEMENT_WARN = 60
MAX_COLORS = 40                    # quantização final da textura da peça (META["max_colors"]; 0 desliga)
SILHOUETTE_MIN = 120               # px de tela a 6 blocos (57 px/bloco); placa 12x7 dá ~1100, banco ~600
K2_WARN_VOLUME = 8.0 ** 3          # px³: peça maior que isso em k=2 recebe aviso de densidade


def model_name(name, key):
    return f"{name}_{key}"


def tex_ref(mname):
    return f"oldstories:block/piece/{mname}"


def n_variants(meta):
    """Quantos desenhos por face ou parte: os sorteados (variants) ou os escolhidos (looks)."""
    looks = meta.get("looks")
    if not looks:
        return int(meta.get("variants", 1))
    if meta["kind"] != "shape" or meta.get("variants") or meta.get("weights"):
        raise SystemExit(f"{meta.get('name')}: looks só em shape, sem variants nem weights")
    if not 2 <= len(looks) <= MAX_LOOKS or any(meta.get(k) for k in ("motion", "states", "anvil", "bench", "seat")):
        raise SystemExit(f"{meta.get('name')}: looks de 2 a {MAX_LOOKS}, sem motion, states, anvil, bench ou seat")
    return len(looks)


def keys(meta):
    """[(chave do modelo, face ou parte, variante)] na ordem do blockstate."""
    kind = meta["kind"]
    if kind == "shape":
        faces = list(meta.get("faces", ["floor"]))
        bad = [f for f in faces if f not in FACES]
        if bad or not faces:
            raise SystemExit(f"{meta.get('name')}: faces {faces} (use {FACES})")
        nv = n_variants(meta)
        return [(f if nv == 1 else f"{f}_v{v}", f, v) for f in faces for v in range(nv)]
    nv = int(meta.get("variants", 1))
    if nv > 1 and kind not in ("connected", "pillar"):
        raise SystemExit(f"{meta.get('name')}: variants só em shape, connected e pillar (não em {kind})")
    return [(p if nv == 1 else f"{p}_v{v}", p, v) for p in parts_of(meta) for v in range(nv)]


def state_id(state):
    """Sufixo do modelo e chave no JSON: os valores na ordem das propriedades."""
    return "_".join(str(v) for v in state.values())


def combos(meta):
    """[(estado pedido, estado desenhado)] de todas as combinações de META["states"], na ordem declarada."""
    props = meta.get("states")
    if not props:
        return []
    if meta["kind"] not in ("connected", "shape") or meta.get("corner") or meta.get("motion"):
        raise SystemExit(f"{meta.get('name')}: states só em connected sem corner e em shape sem partes móveis")
    fix = meta.get("state_fix", lambda s: s)
    out = []
    for values in itertools.product(*props.values()):
        asked = dict(zip(props, values))
        out.append((asked, dict(fix(dict(asked)))))
    return out


def drawn_states(meta):
    """Os estados que têm desenho próprio, o padrão primeiro."""
    if not meta.get("states"):
        return [{}]
    default = dict(meta["state_default"])
    out = [default]
    for _, s in combos(meta):
        if s not in out:
            out.append(s)
    return out


def state_key(meta, key, state):
    """Chave do modelo de `key` num estado: o padrão fica sem sufixo."""
    if not state or state == meta["state_default"]:
        return key
    return f"{key}_{state_id(state)}"


def meta_for(meta, state):
    fn = meta.get("state_meta")
    return {**meta, **fn(dict(state))} if fn and state else meta


def parts_of(meta):
    """As partes que o arquivo do bloco desenha (com os cantos, se META["corner"])."""
    extra = CORNER_PARTS if meta["kind"] == "connected" and meta.get("corner") else ()
    return PARTS[meta["kind"]] + extra


def part_models(built, part):
    """Os modelos de uma parte (ou face), um por variante, na ordem das variantes."""
    return [built["models"][key] for key, sel, _ in built["keys"] if sel == part]


# ============================================================================ pele e decalque

def _rgba(img):
    if hasattr(img, "bake") and not isinstance(img, Image.Image):          # Sprite ou Tile da forja
        out = img.bake()
        if hasattr(img, "image"):
            return np.asarray(img.image().convert("RGBA"), float)
        return np.asarray(out, float)
    if isinstance(img, Image.Image):
        return np.asarray(img.convert("RGBA"), float)
    return np.asarray(img, float)


def face_uv(c):
    """(u, v) da UV PADRÃO do jogo (a que o jogo calcula pela posição quando o modelo não diz uv; é a que
    deixa a textura contínua entre blocos vizinhos) para cada texel de uma face, em px do bloco, e o eixo
    da normal (0, 1, 2). Conferido em FaceBakery/BlockElement (1.21.1): down (x, 16-z), up (x, z),
    north (16-x, 16-y), south (x, 16-y), west (z, 16-y), east (16-z, 16-y)."""
    n = np.asarray(c["n"], float)
    x, y, z = c["wx"] + 8.0, c["wy"], c["wz"] + 8.0
    ax = int(np.argmax(np.abs(n)))
    if ax == 0:
        u = 16 - z if n[0] > 0 else z
        v = 16 - y
    elif ax == 2:
        u = 16 - x if n[2] < 0 else x
        v = 16 - y
    else:
        u = x
        v = z if n[1] > 0 else 16 - z
    return u, v, ax


def skin(side, end=None, axis="y", tone=1.0):
    """Pinta as faces com a textura 16x16 de um bloco (imagem, Tile da forja ou nome de bloco da forja),
    amostrada pela posição no bloco: a peça fica com a MESMA pele do bloco cheio e emenda com ele. `end` é a
    textura das faces cujo normal está no `axis` (topo e base de uma coluna). tone: multiplica o brilho
    (sombra de uma moldura, por exemplo). Precisa de k=1 para casar texel a texel com o bloco."""
    A = _skin_array(side)
    B = _skin_array(end) if end is not None else A
    ai = "xyz".index(axis)

    def fn(c):
        u, v, ax = face_uv(c)
        img = B if ax == ai else A
        h, w = img.shape[:2]
        iu = np.floor(u * w / 16.0).astype(int) % w
        iv = np.floor(v * h / 16.0).astype(int) % h
        return Paint(rgb=np.clip(img[iv, iu, :3] * tone, 0, 255))
    fn._face = True
    return fn


_SKINS = {}


def _skin_array(src):
    if isinstance(src, str):
        if src not in _SKINS:
            _SKINS[src] = np.asarray(block_image(src), float)
        return _SKINS[src]
    return _rgba(src)


def block_image(name, face="all", variant=0):
    """A textura de um bloco da forja (build na hora, sem instalar): para pele, fundo de cartão e vitrine."""
    import importlib
    mod = importlib.import_module(f"forge.block.blocks.{name}")
    faces = mod.build(variant) if int(mod.META.get("variants", 1)) > 1 else mod.build()
    t = faces.get(face) or next(iter(faces.values()))
    t.bake()
    return t.image().convert("RGBA")


_SCREEN = {  # normal -> (direita, baixo) vistos de fora, em coordenadas do modelo
    (0, 0, -1): ((-1, 0, 0), (0, -1, 0)), (0, 0, 1): ((1, 0, 0), (0, -1, 0)),
    (-1, 0, 0): ((0, 0, 1), (0, -1, 0)), (1, 0, 0): ((0, 0, -1), (0, -1, 0)),
    (0, 1, 0): ((1, 0, 0), (0, 0, 1)), (0, -1, 0): ((1, 0, 0), (0, 0, -1)),
}
_FACE_N = {"north": (0, 0, -1), "south": (0, 0, 1), "west": (-1, 0, 0), "east": (1, 0, 0), "up": (0, 1, 0),
           "down": (0, -1, 0)}


def decal(paint, sprite, face="north", offset=(0, 0), wear=0.2, peel=0.25, seed=0, at=None):
    """Pinta um sprite (Sprite da forja de pixel V3, imagem RGBA ou array) por cima de uma face, 1 pixel do
    sprite por texel, centrado (offset em texels: + direita, + baixo, vistos de fora). É o emblema da placa,
    o rótulo do barril, o brasão: a mesma tábua serve a outra profissão trocando só o sprite.
    wear: desgaste (a tinta perde força onde o ruído passa do limiar); peel: tinta descascada na borda do
    desenho (texels do contorno somem por sorteio). at=(x, y, z): o centro do desenho num ponto do modelo em
    vez do centro de cada face; use quando a superfície é feita de várias caixas (a tampa do lid(), que são 3)
    e o desenho tem que atravessar todas sem se repetir. Devolve uma pintura de face para Model.box."""
    spr = _rgba(sprite)
    sh, sw = spr.shape[:2]
    nface = np.array(_FACE_N[face], float)
    right, down = (np.array(v, float) for v in _SCREEN[_FACE_N[face]])
    a = spr[..., 3] / 255.0
    solid = a > 0.5
    # distância à borda do desenho (0 = contorno), para descascar só na borda
    edge = np.zeros((sh, sw))
    cur = solid.copy()
    for d in range(1, 4):
        nb = cur.copy()
        nb[1:] &= cur[:-1]; nb[:-1] &= cur[1:]; nb[:, 1:] &= cur[:, :-1]; nb[:, :-1] &= cur[:, 1:]
        edge[cur & ~nb] = d - 1
        cur = nb
    edge[cur] = 3
    jj, ii = np.mgrid[0:sh, 0:sw]
    rnd = ((ii * 73856093 ^ jj * 19349663 ^ (seed * 83492791)) % 1000) / 1000.0
    keep = solid & ~((edge < 1) & (rnd < peel))
    fade = wear * (((ii * 2654435761 + jj * 40503 + seed * 7) % 997) / 997.0 > 0.55)

    def fn(c):
        base = paint(c)
        n = np.asarray(c["n"], float)
        if float(n @ nface) < 0.9:
            return base
        P = np.stack([c["wx"], c["wy"], c["wz"]], -1)
        k = c.get("k", 1) or 1
        sx, sy = P @ right, P @ down
        ix = np.floor((sx - (sx.min() - 0.5 / k)) * k + 1e-6).astype(int)
        iy = np.floor((sy - (sy.min() - 0.5 / k)) * k + 1e-6).astype(int)
        W, H = ix.max() + 1, iy.max() + 1
        ox, oy = (W - sw) // 2 + offset[0], (H - sh) // 2 + offset[1]
        if at is not None:
            A = np.asarray(at, float)
            ix = np.floor((sx - float(A @ right)) * k + sw / 2 + 1e-6).astype(int)
            iy = np.floor((sy - float(A @ down)) * k + sh / 2 + 1e-6).astype(int)
            ox, oy = offset
        px, py = ix - ox, iy - oy
        inside = (px >= 0) & (px < sw) & (py >= 0) & (py < sh)
        pxc, pyc = np.clip(px, 0, sw - 1), np.clip(py, 0, sh - 1)
        m = inside & keep[pyc, pxc]
        f = 1.0 - fade[pyc, pxc]
        rgb = np.asarray(base.rgb, float).copy()
        col = spr[pyc, pxc, :3]
        rgb[m] = rgb[m] * (1 - f[m, None]) + col[m] * f[m, None]
        return base._replace(rgb=rgb)
    fn._face = True
    return fn


def caps(side, cap, axis="y"):
    """Pintura por face: `cap` nas faces cujo normal está no eixo (a ponta da tora, o topo do poste), `side`
    nas outras."""
    ai = "xyz".index(axis)

    def fn(c):
        n = np.asarray(c["n"], float)
        return cap(c) if abs(n[ai]) > 0.9 else side(c)
    fn._face = True
    return fn


# ============================================================================ build

def _new_model(mname, k, texture=64):
    m = Model(mname, texture=texture, k=k, color="free")
    m.bone("root")
    return m


def _host(kind, sel, support="floor"):
    """Predicado: o elemento (lo, hi em px do bloco) encosta no que segura a peça?"""
    eps = 1e-3
    if kind == "shape":
        return {"floor": lambda lo, hi: lo[1] <= eps, "lying": lambda lo, hi: lo[1] <= eps,
                **{w: (lambda lo, hi, g=g: hi[2] >= 16 + g - eps) for w, g in WALL_GAPS.items()},
                "ceiling": lambda lo, hi: hi[1] >= 16 - eps}[sel]
    if kind == "pillar":
        return lambda lo, hi: lo[1] <= eps or hi[1] >= 16 - eps
    if kind == "beam":
        return lambda lo, hi: lo[0] <= eps or hi[0] >= 16 - eps
    # connected: o chão, ou o lado onde está o vizinho (a peça do meio de uma mesa se apoia nas pontas)
    side = {"single": lambda lo, hi: False, "left": lambda lo, hi: hi[0] >= 16 - eps,
            "right": lambda lo, hi: lo[0] <= eps,
            "middle": lambda lo, hi: lo[0] <= eps or hi[0] >= 16 - eps,
            # braços do canto (modelo canônico = o canto "left" de facing north): leste+sul e leste+norte
            "corner_out": lambda lo, hi: hi[0] >= 16 - eps or hi[2] >= 16 - eps,
            "corner_in": lambda lo, hi: hi[0] >= 16 - eps or lo[2] <= eps}[sel]
    if support == "wall":                                    # peça de parede que emenda: a parede fica atrás
        return lambda lo, hi: hi[2] >= 16 - eps or side(lo, hi)
    return lambda lo, hi: lo[1] <= eps or side(lo, hi)


def floating(elements, touches_host):
    """Elementos que não se ligam ao hospedeiro por uma cadeia de contatos (caixas que se tocam)."""
    boxes = [N._element_box(el) for el in elements]
    n = len(boxes)
    seen = {i for i, (lo, hi) in enumerate(boxes) if touches_host(lo, hi)}
    stack = list(seen)
    tol = 0.02
    while stack:
        i = stack.pop()
        lo, hi = boxes[i]
        for j in range(n):
            if j in seen:
                continue
            lo2, hi2 = boxes[j]
            if np.all(lo2 <= hi + tol) and np.all(lo <= hi2 + tol):
                seen.add(j)
                stack.append(j)
    return [elements[i].get("name", str(i)) for i in range(n) if i not in seen]


def on_cord(elements):
    """Anda com a peça inteira para o cordão (o que chega a y = 16) ficar no meio do bloco, onde a corda de cima acaba."""
    tops = [b for b in (N._element_box(el) for el in elements if not el.get("rotation"))
            if b[1][1] >= 16 - 1e-3 and (b[1] - b[0])[[0, 2]].max() <= 5]
    if not tops:
        return
    lo, hi = np.min([b[0] for b in tops], 0), np.max([b[1] for b in tops], 0)
    d = np.round((8 - (lo + hi) / 2) * 4) / 4
    d[1] = 0
    for el in elements:
        for k in ("from", "to"):
            el[k] = [round(float(v + q), 4) for v, q in zip(el[k], d)]
        if el.get("rotation"):
            el["rotation"]["origin"] = [round(float(v + q), 4) for v, q in zip(el["rotation"]["origin"], d)]


def reaches_cord(elements, half=0.5):
    """Um elemento encosta em y = 16 no quadrado do meio, que é onde a corda e a corrente acabam?"""
    return any(hi[1] >= 16 - 1e-3 and lo[0] <= 8 + half and hi[0] >= 8 - half and lo[2] <= 8 + half and hi[2] >= 8 - half
               for lo, hi in map(N._element_box, elements))


_AX = {"down": 1, "up": 1, "north": 2, "south": 2, "west": 0, "east": 0}
_HI = {"up", "south", "east"}


def coplanar(elements):
    """Pares de faces com a mesma direção, no mesmo plano e com área em comum: o jogo desenha as duas e elas
    piscam (z-fighting). Compara elementos sem rotação entre si e, à parte, elementos com a MESMA rotação
    (mesmo eixo, ângulo e origem: no referencial deles a conta é a mesma), como as aduelas diagonais de um ring."""
    out = []
    groups = {}
    for el in elements:
        r = el.get("rotation") or {}
        key = None if not r.get("angle") else (r["axis"], float(r["angle"]), tuple(r["origin"]), bool(r.get("rescale")))
        groups.setdefault(key, []).append((el, np.array(el["from"], float), np.array(el["to"], float)))
    for flat in groups.values():
        for i in range(len(flat)):
            a, alo, ahi = flat[i]
            for j in range(i + 1, len(flat)):
                b, blo, bhi = flat[j]
                for face in set(a.get("faces", {})) & set(b.get("faces", {})):
                    ax = _AX[face]
                    pa = ahi[ax] if face in _HI else alo[ax]
                    pb = bhi[ax] if face in _HI else blo[ax]
                    if abs(pa - pb) > 1e-4:
                        continue
                    others = [q for q in range(3) if q != ax]
                    ov = [min(ahi[q], bhi[q]) - max(alo[q], blo[q]) for q in others]
                    if ov[0] > 1e-4 and ov[1] > 1e-4:
                        out.append(f"{a.get('name')} x {b.get('name')} ({face})")
    return out


def _model_json(mname, elements, meta):
    t = tex_ref(mname)
    out = {"parent": "minecraft:block/block", "render_type": meta.get("render_type", "minecraft:cutout"),
           "ambientocclusion": bool(meta.get("ao", False)),
           "textures": {"0": t, "particle": meta.get("particle", t)}, "elements": elements}
    if meta.get("yaw"):                          # o modelo inteiro girado (NeoForge): só o loader de elementos lê o transform
        out.update(loader="neoforge:elements", transform={"origin": "center", "rotation": {"y": float(meta["yaw"])}})
    return out


def _export(mname, draw, meta, kind, sel):
    """draw(fase) -> Model já desenhado. Com META["animate"], pinta um quadro por fase (0..1) sobre a MESMA
    geometria; os quadros são reduzidos de cores juntos (o que não anima sai igual em todos)."""
    m = draw(0.0)
    if not m.cubes:
        raise SystemExit(f"{mname}: nenhum cubo")
    geo = R.Geo(m.geo_json())
    img, glow, _ = m.paint_texture(geo)
    anim = meta.get("animate")
    n_frames = int(anim.get("frames", 4)) if anim else 1
    w, h = img.size
    if n_frames > 1:
        imgs, glows = [img], [glow]
        for f in range(1, n_frames):
            other = draw(f / n_frames)
            if other.geo_json() != m.geo_json():
                raise SystemExit(f"{mname}: a animação só muda a pintura, não a geometria (quadro {f})")
            i2, g2, _ = other.paint_texture(geo)
            imgs.append(i2)
            glows.append(g2)
        img, glow = _stack(imgs), _stack(glows)
    mc = meta.get("max_colors", MAX_COLORS)
    if mc and meta.get("quantize") == "lab":     # guarda cor rara e saturada (latão, marca) que o median cut apaga
        img = Image.fromarray(quantize_lab(np.asarray(img.convert("RGBA")), int(mc))[0], "RGBA")
        gl = np.array(glow.convert("RGBA"))
        gl[gl[..., 3] > 0, :3] = np.asarray(img)[gl[..., 3] > 0, :3]
        glow = Image.fromarray(gl, "RGBA")
    elif mc:
        img, glow = E.quantize(img, glow, int(mc))
    strip = mcmeta = None
    if n_frames > 1:
        strip, img, glow = img, img.crop((0, 0, w, h)), glow.crop((0, 0, w, h))   # a prévia usa o 1o quadro
        mcmeta = {"animation": {"frametime": int(anim.get("frametime", 10)),
                                "interpolate": bool(anim.get("interpolate", True)), "width": w, "height": h}}
    elements, errors = E.to_elements(m, geo, OFFSET)
    if sel == "ceiling" and meta.get("hang") == "cord":
        on_cord(elements)
    if sel == "ceiling" and kind == "shape" and not meta.get("sag") and not reaches_cord(elements):
        errors.append(f"{mname}: pende do teto, mas nada chega ao meio da face de cima. Numa corda ele fica solto "
                      "(META hang='cord' põe o cordão no meio)")
    model = _model_json(mname, elements, meta)
    e2, warnings = E.check(model, (geo.tw, geo.th), atlas="block")
    errors += e2
    # o varal (sag) se prende pelos lados, nos vizinhos e nos postes, como uma viga
    host = _host("beam", sel) if meta.get("sag") else _host(kind, sel, meta.get("support", "floor"))
    for nm in floating(elements, host):
        errors.append(f"{mname}/{nm}: solto no ar (não toca outro elemento nem o hospedeiro)")
    for pair in coplanar(elements):
        errors.append(f"{mname}: faces coplanares sobrepostas {pair} (z-fighting)")
    for el in elements:
        lo, hi = N._element_box(el)
        if lo.min() < -1.0 or hi.max() > 17.0:
            warnings.append(f"{mname}/{el.get('name')}: sai do bloco ({lo.round(2)}..{hi.round(2)})")
            break
    if len(elements) > ELEMENT_WARN:
        warnings.append(f"{mname}: {len(elements)} elementos (> {ELEMENT_WARN})")
    lo, hi = m.bounds()
    if m.k >= 2 and float(np.prod(hi - lo)) > K2_WARN_VOLUME and kind != "shape":
        warnings.append(f"{mname}: k={m.k} numa peça grande ({(hi - lo).round(1)} px): densidade diferente dos "
                        f"blocos vizinhos (k=1)")
    return dict(model=model, tex=img, glow=glow, errors=errors, warnings=warnings,
                boxes=N.shape_boxes(elements), notes=list(m.notes), strip=strip, mcmeta=mcmeta)


def _stack(frames):
    """Quadros de uma textura animada, um embaixo do outro."""
    w, h = frames[0].size
    out = Image.new("RGBA", (w, h * len(frames)), (0, 0, 0, 0))
    for i, f in enumerate(frames):
        out.paste(f.convert("RGBA"), (0, i * h))
    return out


def build(name, mod):
    """-> dict(models={chave: info}, keys, shapes, weights, errors, warnings, stats)."""
    meta = mod.META
    kind = meta["kind"]
    if kind not in PIECE_KINDS:
        raise SystemExit(f"{name}: kind {kind!r} não é peça 3D")
    k = int(meta.get("k", 1))
    if k not in (1, 2):
        raise SystemExit(f"{name}: k={k} (use 1, ou 2 em peça pequena de detalhe)")
    ks = keys(meta)
    nv = n_variants(meta)
    if meta.get("sway"):
        SW.check_meta(name, meta)
    weights = list(meta.get("weights", [1] * nv))
    if len(weights) != nv:
        raise SystemExit(f"{name}: weights {weights} precisa de {nv} pesos")
    models, errors, warnings = {}, [], []
    for (key, sel, v), state in [(kk, st) for st in drawn_states(meta) for kk in ks]:
        key = state_key(meta, key, state)
        mn = model_name(name, key)
        def draw(phase, mn=mn, sel=sel, v=v, state=state):
            m = _new_model(mn, k, int(meta.get("texture", 64)))
            m.phase = phase                          # só importa com META["animate"]
            m.state = dict(state)                    # só importa com META["states"]
            if kind == "shape" or (kind in ("connected", "pillar") and nv > 1):
                mod.model(m, sel, v)
            else:
                mod.model(m, sel)
            return m

        info = _export(mn, draw, {**meta_for(meta, state), "yaw": (meta.get("look_yaw") or {}).get(v)}, kind, sel)
        if meta.get("outline") == "bounds" and info["boxes"]:
            b = np.array(info["boxes"])
            info["boxes"] = [[int(x) for x in np.r_[b[:, :3].min(0), b[:, 3:].max(0)]]]
        if meta.get("collision_box"):                        # peça maior que o bloco: shape_boxes recorta a 0..16
            info["boxes"] = [[int(x) for x in meta["collision_box"]]]
        if v in (meta.get("look_box") or {}):
            info["boxes"] = [[int(x) for x in meta["look_box"][v]]]
        models[key] = info
        errors += info["errors"]
        warnings += info["warnings"]
    if meta.get("sag"):                                      # corda com barriga (forge.block.sag)
        e2, w2 = SG.build(name, mod, models, _export, _new_model)
        errors += e2
        warnings += w2
    if meta.get("motion"):                                   # partes móveis (forge.block.motion)
        e2, w2 = MO.build(name, mod, models, _export, _new_model)
        errors += e2
        warnings += w2
    if kind == "shape":
        shapes = {f: [models[key]["boxes"] for key, sel, v in ks if sel == f] for f in meta["faces"]}
        if meta.get("looks"):                                # uma chave por desenho: quem escolhe é o estado
            shapes = {f"{f}_{i}": [b] for f, lst in shapes.items() for i, b in enumerate(lst)}
        if meta.get("sway"):
            for key, *_ in ks:
                for el in models[key]["model"]["elements"]:
                    if N._element_box(el)[1][1] > 16.01:
                        errors.append(f"{key}/{el.get('name')}: passa de y = 16 e entra no bloco de cima ao balançar")
                        break
    else:
        shapes = {p: [models[key]["boxes"] for key, sel, _ in ks if sel == p] for p in parts_of(meta)}
    for key, *_ in ks:
        if key not in models:
            errors.append(f"estado {key} sem modelo")
    n_el = sum(len(i["model"]["elements"]) for i in models.values())
    glowing = sum(1 for i in models.values() for el in i["model"]["elements"] if "neoforge_data" in el)
    stats = f"{len(models)} modelos, {n_el} elementos ({glowing} com brilho), k={k}"
    if meta.get("states"):
        stats += f", {len(drawn_states(meta))} estados desenhados"
    built = dict(models=models, keys=ks, shapes=shapes, weights=weights, errors=errors, warnings=warnings,
                 stats=stats, kind=kind, name=name)
    warnings += qa_views(name, meta, built)
    return built


# ============================================================================ blockstate e definições

def _var(mname, y=0, w=1):
    v = {"model": f"oldstories:block/piece/{mname}"}
    if y:
        v["y"] = y
    if w != 1:
        v["weight"] = int(w)
    return v


def blockstate(name, meta, built):
    kind = meta["kind"]
    variants = {}
    if kind == "shape":
        faces = list(meta["faces"])
        for face in FACES:
            f = face if face in faces else faces[0]
            ks = [key for key, sel, v in built["keys"] if sel == f]
            for facing in FACINGS:
                if meta.get("looks") or meta.get("sway"):    # o LookShapeBlock tem sempre os 8 números
                    for i in range(MAX_LOOKS):
                        variants[f"face={face},facing={facing},look={i}"] = _var(model_name(name, ks[i % len(ks)]),
                                                                                 Y_OF[facing])
                    continue
                for asked, drawn in combos(meta) or [({}, {})]:
                    lst = [_var(model_name(name, state_key(meta, key, drawn)), Y_OF[facing], w)
                           for key, w in zip(ks, built["weights"])]
                    extra = "".join(f",{a}={b}" for a, b in asked.items())
                    variants[f"face={face},facing={facing}{extra}"] = lst if len(lst) > 1 else lst[0]
    elif kind == "pillar":
        for p in PARTS["pillar"]:
            lst = [_var(model_name(name, key), 0, built["weights"][v]) for key, sel, v in built["keys"] if sel == p]
            variants[f"part={p}"] = lst if len(lst) > 1 else lst[0]
    elif kind == "beam":
        for p in PARTS["beam"]:
            variants[f"axis=x,part={p}"] = _var(model_name(name, p))
            variants[f"axis=z,part={p}"] = _var(model_name(name, p), 90)
    elif kind == "connected" and meta.get("states"):
        for facing in FACINGS:
            for p in PARTS["connected"]:
                for asked, drawn in combos(meta):
                    lst = [_var(model_name(name, state_key(meta, key, drawn)), Y_OF[facing], built["weights"][v])
                           for key, sel, v in built["keys"] if sel == p]
                    extra = "".join(f",{a}={b}" for a, b in asked.items())
                    variants[f"facing={facing},part={p}{extra}"] = lst if len(lst) > 1 else lst[0]
    elif kind == "connected":
        for facing in FACINGS:
            for p in PARTS["connected"]:
                lst = [_var(model_name(name, key), Y_OF[facing], built["weights"][v])
                       for key, sel, v in built["keys"] if sel == p]
                variants[f"facing={facing},part={p}"] = lst if len(lst) > 1 else lst[0]
            if meta.get("corner"):
                # como na escada: o canto "right" é o modelo "left" girado (por fora +90, por dentro -90)
                for c, turn in (("corner_out", 90), ("corner_in", 270)):
                    for side, y in (("left", Y_OF[facing]), ("right", (Y_OF[facing] + turn) % 360)):
                        lst = [_var(model_name(name, key), y, built["weights"][v])
                               for key, sel, v in built["keys"] if sel == c]
                        variants[f"facing={facing},part={c}_{side}"] = lst if len(lst) > 1 else lst[0]
    return {"variants": variants}


def item_model(name, meta, built):
    if meta.get("motion"):
        return MO.item_model(name, meta)
    return {"parent": f"oldstories:block/piece/{model_name(name, built['keys'][0][0])}"}


def definition_extra(meta, built):
    kind = meta["kind"]
    out = {"collision": bool(meta.get("collision", kind != "shape")), "shapes": built["shapes"],
           "weights": built["weights"]}
    if kind == "shape":
        out["faces"] = list(meta["faces"])
    if meta.get("looks") or meta.get("sway"):
        out["looks"] = n_variants(meta)
        out["weights"] = [1]
        out["state_default"] = dict(look=0)
    if meta.get("sway"):
        out["sway"] = SW.definition(built["name"], meta)
        if meta.get("sag"):
            out["sag"] = SG.definition(built["name"], meta)
        if not meta.get("looks"):
            out["shapes"] = {f"{f}_0": v for f, v in built["shapes"].items()}
    if meta.get("light_parts"):
        if kind != "pillar" or set(meta["light_parts"]) - set(PARTS["pillar"]):
            raise SystemExit(f"{meta.get('name')}: light_parts só em pillar, por parte ({PARTS['pillar']})")
        out["light_parts"] = {k: int(v) for k, v in meta["light_parts"].items()}
    if meta.get("waterlog"):
        if kind not in ("pillar", "shape") or kind == "shape" and (not meta.get("looks") or meta.get("particles") or meta.get("sway")):
            raise SystemExit(f"{meta.get('name')}: waterlog só em pillar (WaterPillarBlock) ou em shape com looks, sem partículas nem sway "
                             f"(WaterShapeBlock)")
        out["waterlog"] = True
    if meta.get("on_water"):
        if kind != "shape" or list(meta["faces"]) != ["floor"]:
            raise SystemExit(f"{meta.get('name')}: on_water só em shape de face floor")
        out["on_water"] = True
    if meta.get("motion"):
        out["motion"] = MO.definition(built["name"], meta)
    if meta.get("anvil"):
        if kind != "shape" or meta.get("motion"):
            raise SystemExit(f"{meta.get('name')}: anvil só em shape sem partes móveis (AnvilBlock)")
        out["anvil"] = meta["anvil"]
    if meta.get("bench"):
        if kind != "shape" or meta.get("motion") or meta.get("anvil"):
            raise SystemExit(f"{meta.get('name')}: bench só em shape sem partes móveis nem anvil (AssemblyBenchBlock)")
        out["bench"] = meta["bench"]
    if kind in ("connected", "shape") and meta.get("seat"):
        out["seat"] = True
        out["seat_height"] = float(meta.get("seat_height", 0.45))
    if kind == "connected" and meta.get("corner"):
        out["corner"] = True
    if meta.get("particles"):
        if kind not in ("connected", "shape") or meta.get("corner"):
            raise SystemExit(f"{meta.get('name')}: particles só em shape (EmitterShapeBlock) ou connected sem corner")
        if kind == "shape" and (meta.get("sway") or meta.get("motion") or meta.get("states")):
            raise SystemExit(f"{meta.get('name')}: shape com particles não balança, não gira nem tem estados (o Java é outro)")
        out["particles"] = list(meta["particles"])
    if meta.get("sound_loop"):
        if kind != "shape" or not meta.get("particles"):
            raise SystemExit(f"{meta.get('name')}: sound_loop só em shape com particles (EmitterShapeBlock)")
        out["sound_loop"] = dict(meta["sound_loop"])
    if meta.get("row_layout"):
        out["row_layout"] = meta["row_layout"]
        out["shapes"] = {state_key(meta, p, st): [built["models"][state_key(meta, p, st)]["boxes"]]
                         for p in PARTS["connected"] for st in drawn_states(meta)}
    if meta.get("states"):
        out["states"] = {k: list(v) for k, v in meta["states"].items()}
        out["state_default"] = dict(meta["state_default"])
        # por combinação pedida ("hot_full"): luz e partículas do estado que ela desenha
        out["state_light"] = {state_id(a): int(meta_for(meta, d).get("light", 0)) for a, d in combos(meta)}
        out["state_particles"] = {state_id(a): list(meta_for(meta, d).get("particles") or []) for a, d in combos(meta)}
    return out


# ============================================================================ prévias

BACKDROPS = (("pedra", "stone"), ("tábua V3", "archipelago_plank"), ("reboco", "town_plaster"))
_BG = {}


def backdrop(name):
    if name not in _BG:
        if name == "stone":
            from forge.pixel.preview import vanilla
            img = vanilla("stone")
        else:
            try:
                img = block_image(name)
            except Exception:
                img = None
        _BG[name] = img if img is not None else Image.new("RGBA", (16, 16), (128, 128, 128, 255))
    return _BG[name]


def _host_cubes(sc, kind, sel, bg, span=1, support="floor"):
    """Hospedeiro e entorno da peça na posição (0, 0, 0): parede atrás, chão embaixo ou teto."""
    r = range(-span, span + 1)
    if (kind == "shape" and sel in WALL_GAPS) or (kind == "connected" and support == "wall"):
        gap = WALL_GAPS.get(sel, 0)
        for x in r:
            for y in r:
                if gap == 0:
                    sc.cube((x, y, 1), bg)
        if gap:                                   # hospedeiro fino: um poste de (16 - 2 gap) px, de cima a baixo
            for y in r:
                sc.model(_post_model(gap), backdrop("archipelago_plank"), (0, y, 0))
    elif kind == "shape" and sel == "ceiling":
        for x in r:
            for z in r:
                sc.cube((x, 1, z), bg)
    else:
        for x in r:
            for z in r:
                sc.cube((x, -1, z), bg)
    return sc


def _post_model(gap):
    """Poste de prévia para as paredes de hospedeiro fino (wall2/4/6): cerca, muro, tora de 12 px."""
    w = 16 - 2 * gap
    face = {"uv": [0, 0, 16, 16], "texture": "#t"}
    el = {"from": [8 - w / 2, 0, 16 + gap], "to": [8 + w / 2, 16, 16 + gap + w],
          "faces": {f: dict(face) for f in ("north", "south", "east", "west", "up", "down")}}
    return {"textures": {"t": "oldstories:block/archipelago_plank"}, "elements": [el]}


def _scene_for(info, kind, sel, bg, span=1, pos=(0, 0, 0), support="floor"):
    sc = S.Scene()
    _host_cubes(sc, kind, sel, bg, span, support)
    MO.put(sc, info, pos)
    return sc


def assembled(name, built, kind):
    """A conexão montada: sozinha, e uma fileira ponta-meio-ponta (pilha base-meio-topo na coluna)."""
    md = built["models"]
    if kind in ("connected", "pillar"):
        md = {p: part_models(built, p)[0] for p in PARTS[kind]}
    sc = S.Scene()
    if kind == "pillar":
        sc.model(md["single"]["model"], md["single"]["tex"], (0, 0, 0))
        for i, p in enumerate(("base", "middle", "top")):
            sc.model(md[p]["model"], md[p]["tex"], (2, i, 0))
        if len(part_models(built, "middle")) > 1:            # uma pilha alta, com os arranjos alternados
            for i, p in enumerate(("base", "middle", "middle", "middle", "top")):
                vs = part_models(built, p)
                sc.model(vs[i % len(vs)]["model"], vs[i % len(vs)]["tex"], (4, i, 0))
    elif kind == "beam":
        sc.model(md["single"]["model"], md["single"]["tex"], (0, 0, -2))
        for i, p in enumerate(("end_a", "middle", "end_b")):
            sc.model(md[p]["model"], md[p]["tex"], (i, 0, 0))
        for i, p in enumerate(("end_a", "middle", "end_b")):            # eixo Z: girado 90
            sc.model(md[p]["model"], md[p]["tex"], (4, 0, i - 1), y=90)
    else:
        sc.model(md["single"]["model"], md["single"]["tex"], (0, 0, -2))
        for i, p in enumerate(("left", "middle", "middle", "right")):
            vs = part_models(built, p)                       # variantes alternadas ao longo da fileira
            pick = vs[i % len(vs)]
            sc.model(pick["model"], pick["tex"], (i - 1, 0, 0))
    return sc


def assembled_corner(built, which):
    """Um L com o canto por fora (freguês em volta) ou por dentro (freguês no vão do L), 3 blocos por braço."""
    md = {p: part_models(built, p)[0] for p in PARTS["connected"] + CORNER_PARTS}
    sc = S.Scene()
    for x in range(-3, 4):
        for z in range(-3, 4):
            sc.cube((x, -1, z), backdrop("archipelago_plank"))
    sc.model(md[which]["model"], md[which]["tex"], (0, 0, 0))
    for p, x in (("middle", 1), ("right", 2)):
        sc.model(md[p]["model"], md[p]["tex"], (x, 0, 0))
    side, yaw = (1, 270) if which == "corner_out" else (-1, 90)     # braço de facing west / east
    for p, z in (("middle", 1), ("left", 2)):
        sc.model(md[p]["model"], md[p]["tex"], (0, 0, side * z), y=yaw)
    return sc


def wall_row(name, built, parts=("left", "middle", "middle", "middle", "middle", "right"), wall="town_plaster"):
    """Fileira montada na parede, com as variantes sorteadas pela posição como no jogo (peça de parede que
    emenda): a cena que julga a repetição."""
    from .preview import variant_at
    sc = S.Scene()
    bg = backdrop(wall)
    for x in range(-1, len(parts) + 1):
        for y in range(-1, 2):
            sc.cube((x, y, 1), bg)
    for x, p in enumerate(parts):
        vs = part_models(built, p)
        pick = vs[variant_at(x, 2, 1, built["weights"]) if len(vs) > 1 else 0]
        sc.model(pick["model"], pick["tex"], (x, 0, 0))
    return sc


def qa_views(name, meta, built):
    """Avisos que saem de olhar a peça: silhueta a 6 blocos e contraste contra os fundos."""
    kind = meta["kind"]
    key, sel, _ = built["keys"][0]
    info = built["models"][key]
    out = []
    sc = MO.put(S.Scene(), info)                   # peça móvel: com as partes em repouso
    ppb = 57                                       # px de tela por bloco a 6 blocos (480 px de altura, FOV 70)
    img = sc.render_scale(ppb, yaw=20, pitch=10, size=(ppb * 2, ppb * 2), center=(8, 8, 8), bg=(255, 0, 255),
                          ssaa=1)
    a = np.asarray(img, int)
    cover = ~((a[..., 0] == 255) & (a[..., 1] == 0) & (a[..., 2] == 255))
    tones = len(np.unique((a[cover] // 24), axis=0)) if cover.any() else 0
    if cover.sum() < SILHOUETTE_MIN or tones < 3:
        out.append(f"silhueta a 6 blocos: {int(cover.sum())} px, {tones} tons (some ou vira mancha)")
    if cover.any():
        L = float(srgb_to_oklab(a[cover].mean(0).astype(float))[0])
        for label, bgname in BACKDROPS:
            bgL = float(srgb_to_oklab(np.asarray(backdrop(bgname), float)[..., :3].reshape(-1, 3).mean(0))[0])
            if abs(L - bgL) < 0.06:
                out.append(f"contraste baixo contra {label} (L {L:.2f} x {bgL:.2f})")
    cols = len(np.unique(np.asarray(info["tex"])[..., :3][np.asarray(info["tex"])[..., 3] > 0], axis=0))
    if cols > MAX_COLORS + 8:
        out.append(f"{cols} cores na textura (> {MAX_COLORS + 8}: ruído de material, junte tons)")
    return out


def state_rows(name, built, meta):
    """Uma linha por estado desenhado: de perto e de cima, de frente a 6 blocos, de noite e a fileira montada
    (peça solta: no lugar da fileira, de cima, como quem olha a boca ou o tampo de perto)."""
    stone = backdrop("stone")
    rows = []
    first, face, _ = built["keys"][0]
    shape = meta["kind"] == "shape"
    for state in drawn_states(meta):
        info = built["models"][state_key(meta, first, state)]
        label = ", ".join(f"{a}={b}" for a, b in state.items())
        sc = _scene_for(info, meta["kind"], face if shape else "single", stone, span=1)
        row = [ER.label(sc.render_scale(200, yaw=15, pitch=38, size=(240, 240), center=(8, 8, 8)), label)]
        for dim, lbl in ((1.0, "6 blocos"), (0.3, "6 blocos, luz baixa")):
            im = sc.render_scale(57, yaw=20, pitch=12, size=(120, 120), center=(8, 8, 8),
                                 bg=S.SKY if dim == 1 else S.NIGHT, dim=dim)
            row.append(ER.label(S.nearest(im, 2), lbl))
        if shape:
            row.append(ER.label(sc.render_scale(260, yaw=0, pitch=62, size=(240, 240), center=(8, 14, 8)), "de cima"))
        else:
            view = {**built, "models": {key: built["models"][state_key(meta, key, state)]
                                        for key, _, _ in built["keys"]}}
            row.append(ER.label(assembled(name, view, "connected").render_fit(yaw=200, pitch=32, size=(420, 240)),
                                "sozinha | fileira"))
        rows.append(ER.hstack(row))
    return rows


def card(name, built, meta):
    kind = built["kind"]
    md = built["models"]
    support = meta.get("support", "floor")
    rows = []
    # 1. cada chave sobre o hospedeiro (pedra)
    stone = backdrop("stone")
    row = []
    for key, sel, v in built["keys"]:
        sc = _scene_for(md[key], kind, sel, stone, span=0)
        pitch = -18 if (kind == "shape" and sel == "ceiling") else 22
        row.append(ER.label(sc.render_fit(yaw=35, pitch=pitch, size=(170, 170), bg=S.SKY), key))
    for i in range(0, len(row), 6):
        rows.append(ER.hstack(row[i:i + 6]))
    # 2 e 3: para cada face desenhada (shape) ou a primeira chave: os três fundos de frente, e a 6 e a 16 blocos
    # de dia e com luz baixa (16 blocos só na primeira)
    firsts, seen = [], set()
    for key, sel, v in built["keys"]:
        if sel not in seen:
            seen.add(sel)
            firsts.append((key, sel))
    if kind != "shape":
        firsts = firsts[:1]
    for n, (key, sel) in enumerate(firsts):
        row = []
        for label, bgname in BACKDROPS:
            sc = _scene_for(md[key], kind, sel, backdrop(bgname), span=1, support=support)
            pitch = -10 if sel == "ceiling" else 12
            row.append(ER.label(sc.render_scale(150, yaw=20, pitch=pitch, size=(200, 200), center=(8, 8, 8)),
                                f"{sel if kind == 'shape' else ''} sobre {label}".strip()))
        rows.append(ER.hstack(row))
        row = []
        dists = ((6, 57), (16, 21)) if n == 0 else ((6, 57),)
        for dist, ppb in dists:
            for dim, lbl in ((1.0, "dia"), (0.3, "luz baixa")):
                sc = _scene_for(md[key], kind, sel, stone, span=2, support=support)
                im = sc.render_scale(ppb, yaw=20, pitch=10, size=(ppb * 3, ppb * 3),
                                     center=(8, 8, 8), bg=S.SKY if dim == 1 else S.NIGHT, dim=dim)
                im = S.nearest(im, max(1, 171 // im.width))
                row.append(ER.label(im, f"{sel + ', ' if kind == 'shape' else ''}{dist} blocos, {lbl}"))
        rows.append(ER.hstack(row))
    # 3b. peça de parede vista da rua (de lado, dos dois sentidos, e de três quartos): a placa perpendicular à
    # fachada some nas vistas de frente
    for wsel in [w for w in WALL_GAPS if kind == "shape" and w in [sel for _, sel, _ in built["keys"]]]:
        key = next(k for k, sel, _ in built["keys"] if sel == wsel)
        lo = np.min([N._element_box(el)[0] for el in md[key]["model"]["elements"]], 0)
        hi = np.max([N._element_box(el)[1] for el in md[key]["model"]["elements"]], 0)
        c = tuple(((lo + hi) / 2 - np.array(OFFSET) + np.array([8.0, 0.0, 8.0])).tolist())
        row = []
        for yaw, lbl in ((90, "da rua, de um lado"), (270, "do outro lado"), (60, "de três quartos")):
            sc = _scene_for(md[key], kind, wsel, backdrop("town_plaster"), span=2)
            row.append(ER.label(sc.render_scale(100, yaw=yaw, pitch=8, size=(240, 240), center=c), f"{wsel}: {lbl}"))
        rows.append(ER.hstack(row))
    # 4. a conexão montada
    if support == "wall" and kind == "connected":
        for yaw, lbl in ((0, "de frente"), (35, "de três quartos")):
            rows.append(ER.label(wall_row(name, built).render_scale(96, yaw=yaw, pitch=8, size=(700, 220),
                                                                    center=(48, 8, 8)),
                                 f"fileira de 6 na parede, {lbl} (arranjos sorteados como no jogo)"))
    elif meta.get("row_layout"):
        # Mesmo arranjo do RowDisplayBlock. Exibir as duas paridades e as chamas ? noite.
        centered = meta["row_layout"] == "center"
        for length in ((2, 5, 6) if centered else (6,)):
            sc = S.Scene()
            for i in range(length):
                j = length - 1 - i
                part = "left" if i == 0 else "right" if j == 0 else "middle"
                index = ({0: 0, 1: 1, -1: 2}.get(j-i, 3 + min(i, j) % 3) if centered else i % 6)
                info = md[state_key(meta, part, {"layout": str(index)})]
                sc.model(info["model"], info["tex"], (i, 0, 0))
            night = centered and length == 6
            rows.append(ER.label(sc.render_fit(yaw=14, pitch=23, size=(720, 240),
                                               bg=S.NIGHT if night else S.SKY, dim=.34 if night else 1),
                                 f"fileira de {length}" + (", luz baixa" if night else "")))
    elif kind in PARTS:
        rows.append(ER.label(assembled(name, built, kind).render_fit(yaw=210, pitch=24, size=(520, 260)),
                             "conexão: sozinha | ponta-meio-ponta"))
    if meta.get("corner"):
        for which, lbl in (("corner_out", "L, canto por fora"), ("corner_in", "L, canto por dentro")):
            rows.append(ER.hstack([ER.label(assembled_corner(built, which).render_fit(yaw=y, pitch=35,
                                                                                      size=(280, 240)),
                                            f"{lbl} (giro {y})") for y in (45, 135, 225, 315)]))
    if meta.get("motion"):
        rows += MO.card_rows(built)
    if meta.get("states") and not meta.get("row_layout"):
        rows += state_rows(name, built, meta)
    if meta.get("sway"):
        rows += SG.card_rows(built, meta) if meta.get("sag") else SW.card_rows(built, meta)
    head = ER.label(Image.new("RGB", (720, 2), (250, 248, 252)), f"{meta.get('name', name)} — {built['stats']}")
    return ER.vstack([head] + rows)
