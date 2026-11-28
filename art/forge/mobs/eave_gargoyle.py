"""Gárgula de Beiral (`eave_gargoyle`): a gárgula de bica do telhado, filha menor da Gárgula de Torre. Construto.

Ficha: art/forge/fichas/eave_gargoyle.md. Kit de família: a geometria, a pintura e as animações vêm da Gárgula de
Torre (`tower_gargoyle.py`, que ganhou parâmetros com padrão idêntico) e este arquivo muda só o que a ficha pede:
sem brasão no peito (só os olhos acendem), sem corrente e sem costelas soltas, asas 25% maiores em proporção, chifre
esquerdo quebrado, orelha rasgada numa variante, escala visual menor (render_mul) e três texturas (limpa, musgosa,
lascada e suja) que o jogo sorteia no nascimento.

Fase 3 (forma): só geometria e pintura.
"""
from forge.core import Model
from forge.mobs import tower_gargoyle as tg
from forge import zfight

MOB_NAME = "Gárgula de Beiral"
SCALE = 0.52                  # tamanho visual em relação à grande (~1,1 bloco de altura, envergadura ~1,6)
WING_SCALE = 1.25

# --------------------------------------------------------------------------- variantes de textura
BASE = dict(seed=0, moss=0.6, crack=0.8, crack_add=0.0, soot=1.0, soot_add=0.0, warm=1.0, tear=False)
MOSSY = dict(seed=11, moss=2.4, crack=0.5, crack_add=0.0, soot=0.5, soot_add=0.0, warm=0.5, tear=False)
CHIPPED = dict(seed=23, moss=0.25, crack=1.9, crack_add=0.5, soot=2.2, soot_add=0.24, warm=1.7, tear=True)
VARIANTS = (("b", MOSSY), ("c", CHIPPED))


def _use(variant):
    def setup():
        tg.VARIANT.clear()
        tg.VARIANT.update(variant)
    return setup


def halos(m):
    """Luz de verdade só nos dois olhos (a pequena não tem brasão): a brasa é o ponto focal."""
    EMBER = (240, 130, 50)
    for sg in (1, -1):
        m.halo("head", offset=(sg * 1.75, 3.5, -3.8), radius=2.2, color=EMBER, alpha=0.55, pulse=0.15, period=2.6,
               toward_camera=1)


def make(ident, arm_extra):
    tg.POLY.clear()
    tg.SPARS.clear()
    m = Model(ident, texture=256, nature="construto", k=2, color="free", body="biped")
    m.glow_keys = set()
    tg.geometry(m, arm_extra, crest=False, chain=False, ribs=False, wing_scale=WING_SCALE, horn_break=True)
    for s in "RL":               # braços verticais apesar da curva do tronco
        m.hang(f"arm_{s}")
    return m


def build(ident="eave_gargoyle", name=MOB_NAME):
    probe = make(ident, 0.0)
    extra = round((probe.rest_min_y(["hand_R"]) - tg.FIST_CLEAR) * 2) / 2
    m = make(ident, extra)
    tg.assign_zones(m)
    tg.paint(m)
    halos(m)
    m.render_mul = SCALE
    m.stone_skin = tg.petrify
    m.tex_base_setup = _use(BASE)
    m.tex_variants = [(suffix, _use(v)) for suffix, v in VARIANTS]
    if hasattr(tg, "animate_minion"):
        pass
    poses = zfight.sample_poses(m, per_anim=8)
    first, left = zfight.resolve_poses(m, poses, cap=0.6)
    m.notes.append(f"z-fighting: {first} pares de faces coplanares separados por inflate; sobraram {left}")
    m.preview = {"view": (35, 14), "size": (320, 320), "scale": 5.0, "center": (0, 14, 0)}
    return m
