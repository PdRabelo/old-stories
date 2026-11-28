"""Efeito de teste do motor V2 (passo 1 da FORJA_EFEITOS_V2): clarão, anel de faíscas para fora, espiral que
gira para o centro e sobe, poeira, três sons do vanilla. Não é skill: serve para conferir o motor e a
sincronia entre dois clientes (`/oldstories fx send oldstories:v2_test`).

Era escrito à mão no passo 1; daqui em diante sai daqui (`python -m forge.fx.v2 install v2_test`).
Desde o passo 3 tem também um som nosso (`oldstories:fx.v2_test_zap`, descarga elétrica sintetizada): confere
no jogo que um evento só do `sounds.json`, sem registro no Java, toca.
"""
from forge.fx.v2 import Fx, disc, ring, smooth
from forge.sound import Sound

CONST = {
    "impact": 0,          # clarão, anel e sons de estalo
    "spiral": (2, 30),    # a espiral começa logo depois do impacto
    "dust": (0, 6),
    "tail_sound": (6, 24),
}

SPARK = "oldstories:veil_spark"   # folha da forja de itens V3 (passo 5), já instalada
GLOW = "oldstories:fx_glow"       # sprite comum do motor (forge/fx/v2/textures.py)


def fx():
    c = CONST
    t = Fx("v2_test", name="Teste do motor V2", radius=1.5)
    t.particle("clarao", at=c["impact"], burst=1, sprite=GLOW, blend="additive", frames="random",
               offset=(0, 0.6, 0), life=10,
               size=[[0, 0.4], [0.25, 1.6], [1, 2.0]],
               color=[[0, "#ffffff"], [1, "#4fb8ff"]],
               alpha=smooth([[0, 1], [1, 0]]))
    t.particle("anel", at=c["impact"], burst=48, sprite=SPARK, blend="additive", frames="life",
               shape=ring(0.4), offset=(0, 0.15, 0),
               life=(14, 20), dir="out", speed=(0.22, 0.3), drag=0.86,
               size=[[0, 0.18], [1, 0.08]],
               color=[[0, "#ffffff"], [0.4, "#8fe4ff"], [1, "#2f6bff"]],
               alpha=[[0, 1], [0.6, 0.9], [1, 0]])
    t.particle("espiral", at=c["spiral"], rate=[[0, 6], [0.7, 4], [1, 0]],
               sprite=GLOW, blend="additive", frames="random",
               shape=ring(1.5), life=(24, 32),
               vortex={"spin": 0.16, "pull": 0.035, "lift": 0.06},
               turbulence={"strength": 0.004, "scale": 1.2, "speed": 0.08},
               size=[[0, 0.0], [0.15, 0.22], [1, 0.05]], size_var=0.3,
               color=[[0, "#c8f4ff"], [1, "#6a5cff"]],
               alpha=[[0, 0], [0.15, 0.9], [1, 0]])
    t.particle("poeira", at=c["dust"], rate=5, sprite=GLOW, blend="translucent", frames="random",
               shape=disc(1.6), offset=(0, 0.05, 0),
               life=(30, 44), dir="out", speed=(0.01, 0.03), gravity=-0.002, drag=0.95,
               turbulence={"strength": 0.003, "scale": 2.0, "speed": 0.05},
               size=[[0, 0.2], [1, 0.55]], size_var=0.25,
               color="#5a6070", alpha=[[0, 0.0], [0.2, 0.35], [1, 0]])
    t.sound("som_estalo", at=c["impact"], sound="minecraft:block.amethyst_block.chime",
            volume=1.0, pitch=1.3, pitch_var=0.08)
    t.sound("som_conjura", at=c["impact"], sound="minecraft:entity.illusioner.cast_spell",
            volume=0.7, pitch=1.5, pitch_var=0.05)
    t.sound("som_descarga", at=c["impact"], sound="oldstories:fx.v2_test_zap", volume=0.9, pitch_var=0.06)
    t.sound("som_cauda", at=c["tail_sound"], every=6, sound="minecraft:block.amethyst_block.resonate",
            volume=0.35, pitch=1.8, pitch_var=0.1)
    return [t]


def sounds():
    return [Sound("v2_test_zap", "electric_arc", kind="strike", variants=3,
                  subtitle=("Descarga elétrica", "Electric discharge"))]


PREVIEW = {"v2_test": {"seed": 7, "view": {"height": 0.7}}}
