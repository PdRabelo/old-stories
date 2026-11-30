"""Cadinho (lote da ferraria). Investimento: de ofício. Pote cônico de barro refratário, boca larga com bico de verter
e borda queimada até o preto. Visto de frente e um pouco de cima, para a boca escura aparecer. Vai no braseiro com o
minério e despeja na lingoteira (OFICIOS_FERRARIA 8.1). Não pode ler como vaso de flor: boca larga, sem planta, bico.

O5 ("Boca acesa", ficha art/forge/fichas/item_ferraria_estados.md): variantes pela propriedade oldstories:crucible
(CrucibleContents.look() no Java): vazio (o ícone), minério (torrões de ferro cru passando da borda), derretido (a boca
vira metal líquido, o ponto mais claro) e escória (placas foscas boiando no derretido).

O5b-5: vira held3d. O 3D (em pé) é o que aparece no ninho do braseiro e na tenaz; o ícone fica no inventário. A escória
saiu do jogo na O5b: o estado 3 desenha como o derretido."""
from forge.core import Model
from forge.elements import surface
from forge.pixel.core import Canvas, Sprite
from forge.pixel.items import _smithy as S

META = dict(name="Cadinho", name_en="Crucible", kind="held3d", out="item/crucible.png", stack=16,
            focus=(7, 10), silhouette="cone", compare=["flower_pot", "cauldron"],
            desc="Barro que aguenta o fogo. O minério derrete aqui dentro.",
            variants=dict(property="oldstories:crucible", names=["empty", "ore", "molten", "slag"]))

STATES = ["empty", "ore", "molten", "slag"]
# o ferro cru (pardo-cinza, sem copiar o raw_iron) e o metal líquido (a rampa da brasa do braseiro, sem o branco)
CRU = [(28, 26, 30), (52, 48, 50), (80, 74, 72), (110, 102, 96), (140, 130, 120)]
LIQUIDO = [(110, 30, 12), (176, 64, 18), (226, 116, 30), (248, 170, 58), (255, 214, 112)]
ESCORIA = [(58, 52, 46), (92, 84, 74), (126, 116, 102), (160, 150, 134)]
LUMPS = [((11.4, 7.6), (3.0, 2.6)), ((16.6, 6.0), (3.4, 3.0)), ((21.4, 7.8), (2.8, 2.4))]
SLAG = [[(8.4, 9.6), (12.6, 8.4), (15.0, 10.0), (11.0, 11.6)], [(18.0, 8.6), (22.6, 8.4), (24.0, 10.2), (19.4, 11.4)]]


def _shape(c, kind="cone"):
    if kind == "cone":
        body = c.poly([(5.0, 10.0), (27.0, 10.0), (22.0, 27.0), (10.0, 27.0)]) | c.ellipse((16, 27), (6.0, 1.6))
    elif kind == "bojudo":
        body = c.ellipse((16, 18), (10.5, 9.0)) | c.rect(7, 9, 25, 13)
    else:   # copo
        body = c.poly([(7.0, 10.0), (25.0, 10.0), (24.0, 27.0), (8.0, 27.0)])
    rim = c.ellipse((16, 10), (11.5, 3.2))
    spout = c.poly([(3.0, 7.6), (7.6, 8.4), (7.6, 11.4), (5.0, 10.6)])
    mouth = c.ellipse((16, 10), (9.0, 2.0))
    return body, rim, spout, mouth


def silhouettes():
    c = Canvas(32)
    return {k: S.union(*_shape(c, k)[:3]) for k in ("cone", "bojudo", "copo")}


def build(variant=0):
    state = STATES[variant]
    s = Sprite("crucible", size=32, color="free", focus=META["focus"])
    c = s.c
    body, rim, spout, mouth = _shape(c, META["silhouette"])
    s.silhouette = silhouettes()[META["silhouette"]]
    s.part("body", body - rim, S.BARRO, material="stone", axis=(0, 1), z=0, profile="round", depth=2.0)
    r = s.part("rim", (rim | spout) - mouth, S.BARRO[:4], material="crust", z=1, sep="dark")
    r.mark(spout, -1)
    if state in ("molten", "slag"):       # o metal líquido enche a boca; o barro de dentro esquenta
        lq = s.part("mouth", mouth, LIQUIDO, material="plain", z=2, normal=(0.0, 0.0, 1.0), lo=0.45, hi=0.98)
        lq.mark(c.ellipse((16, 10.2), (5.0, 1.0)) & mouth, 1)
        r.mark(c.ellipse((16, 10), (10.0, 2.6)) - mouth, (120, 48, 28))
        if state == "slag":
            slag = S.union(*[c.poly(pts) for pts in SLAG]) & mouth
            s.part("slag", slag, ESCORIA, material="stone", z=3, sep="dark")
    else:
        s.part("mouth", mouth, [(14, 10, 10), (34, 24, 22), (60, 44, 38)], material="plain", z=2,
               normal=(0.3, 0.6, 1.0))
    if state == "ore":                    # torrões passando da borda
        for i, (center, radius) in enumerate(LUMPS):
            s.part(f"ore{i}", c.ellipse(center, radius), CRU, material="stone", z=3 + i, sep="dark",
                   profile="round", depth=1.4)
    body_p = s.parts[0]
    body_p.mark(c.rect(5, 10, 27, 14) - rim, -2)            # fuligem logo abaixo da borda
    return s


# ---------------------------------------------------------------- modelo 3D (O5b-5)
BOCA_VAZIA = [(14, 10, 10), (24, 18, 16), (34, 24, 22), (48, 34, 30), (60, 44, 38)]


def model3d(variant=0):
    """Em pé: pote que abre para cima (três anéis de largura), a boca 0,5 px abaixo da borda, o bico na frente (-Z).
    Minério: torrões passando da borda. Derretido: a boca vira metal líquido com brilho."""
    state = STATES[variant]
    m = Model("crucible", texture=64, k=2, color="free")
    m.bone("root")
    clay = surface("stone", S.BARRO, span=(0, 6.5))
    burnt = surface("crust", S.BARRO[:4], span=(5.5, 6.5))
    m.box("root", "foot", (-2, 0, -2), (2, 1, 2), clay)
    m.box("root", "belly", (-2.5, 1, -2.5), (2.5, 4, 2.5), clay)
    m.box("root", "neck", (-3, 4, -3), (3, 5.5, 3), clay)
    m.box("root", "rim_n", (-3, 5.5, -3), (3, 6.5, -2.5), burnt)
    m.box("root", "rim_s", (-3, 5.5, 2.5), (3, 6.5, 3), burnt)
    m.box("root", "rim_w", (-3, 5.5, -2.5), (-2.5, 6.5, 2.5), burnt)
    m.box("root", "rim_e", (2.5, 5.5, -2.5), (3, 6.5, 2.5), burnt)
    m.box("root", "spout", (-0.5, 5.5, -3.5), (0.5, 6.5, -3), burnt)
    molten = state in ("molten", "slag")
    if molten:
        m.box("root", "melt", (-2.5, 5.5, -2.5), (2.5, 6, 2.5), surface("metal", LIQUIDO, band=0.4, glow=True),
              tags=("glow",))
    else:
        m.box("root", "mouth", (-2.5, 5.5, -2.5), (2.5, 6, 2.5), surface("stone", BOCA_VAZIA))
    if state == "ore":
        ore = surface("stone", CRU)
        m.box("root", "ore0", (-2, 6, -1.5), (-0.5, 7, 0), ore)
        m.box("root", "ore1", (-0.5, 6, -0.5), (1.5, 7.5, 1.5), ore)
        m.box("root", "ore2", (0.5, 6, -2), (2, 6.5, -0.5), ore)
    return dict(model=m, hold="held", grip=(0, 3.25, 0), display=None)
