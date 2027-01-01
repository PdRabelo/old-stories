"""Gárgula de Beiral (`eave_gargoyle`): a gárgula de bica do telhado, filha menor da Gárgula de Torre. Construto.

Ficha: art/forge/fichas/eave_gargoyle.md. Kit de família: a geometria, a pintura e as animações vêm da Gárgula de
Torre (`tower_gargoyle.py`, que ganhou parâmetros com padrão idêntico) e este arquivo muda só o que a ficha pede:
sem brasão no peito (só os olhos acendem), sem corrente e sem costelas soltas, asas 25% maiores em proporção, chifre
esquerdo quebrado, orelha rasgada numa variante, escala visual menor (render_mul) e três texturas (limpa, musgosa,
lascada e suja) que o jogo sorteia no nascimento.

Fase 3 (forma): só geometria e pintura.
"""
import numpy as np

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


# ======================================================================================== animação
# Tempos de impacto: UMA constante por golpe, usada na animação e no tick do JSON (segundos x 20).
SWOOP_LUNGE, SWOOP_H, SWOOP_LEN = 0.50, 0.65, 1.00      # dash: arma até a investida, garra no meio do mergulho
BUTT_H, BUTT_LEN = 0.45, 0.90                            # cabeçada
TICKS = tg.TICKS


def swoop(m):
    """Dash: a animação do rasante da grande, com os tempos da pequena (arma 0,5 s, garra em 0,65 s, 1,0 s no total).
    As constantes do módulo da grande são trocadas só durante a chamada."""
    saved = (tg.SWOOP_LUNGE, tg.SWOOP_H, tg.SWOOP_LEN)
    tg.SWOOP_LUNGE, tg.SWOOP_H, tg.SWOOP_LEN = SWOOP_LUNGE, SWOOP_H, SWOOP_LEN
    try:
        tg.swoop(m)
    finally:
        tg.SWOOP_LUNGE, tg.SWOOP_H, tg.SWOOP_LEN = saved


def horn_butt(m):
    """Cabeçada de perto. Armação 0,00-0,32 (o corpo recua, o pescoço vai para trás e a cabeça sobe: o aviso), impacto
    em BUTT_H (o corpo avança, o pescoço despenca e os chifres vão à frente com a boca fechada), recuperação até BUTT_LEN."""
    L, H = BUTT_LEN, BUTT_H
    a = m.anim("horn_butt", L)
    a.keys("pelvis", "pos", {0: (0, 0, 0), 0.32: ((0, -0.8, 1.6), "inout"), H: ((0, 0.2, -2.6), "snap"),
                             0.70: ((0, 0, -0.6), "inout"), L: ((0, 0, 0), "inout")})
    a.keys("pelvis", "rot", {0: (0, 0, 0), 0.32: ((8, 0, 0), "inout"), H: ((-14, 0, 0), "snap"), 0.70: ((-4, 0, 0), "inout"),
                             L: ((0, 0, 0), "inout")})
    a.keys("spine", "rot", {0: (0, 0, 0), 0.32: ((-8, 0, 0), "inout"), H: ((8, 0, 0), "snap"), L: ((0, 0, 0), "inout")})
    a.keys("chest", "rot", {0: (0, 0, 0), 0.32: ((-6, 0, 0), "inout"), H: ((8, 0, 0), "snap"), L: ((0, 0, 0), "inout")})
    a.keys("neck", "rot", {0: (0, 0, 0), 0.32: ((-24, 0, 0), "inout"), H: ((28, 0, 0), "snap"), 0.70: ((8, 0, 0), "inout"),
                           L: ((0, 0, 0), "inout")})
    a.keys("head", "rot", {0: (0, 0, 0), 0.32: ((-10, 0, 0), "inout"), H: ((16, 0, 0), "snap"), L: ((0, 0, 0), "inout")})
    a.keys("jaw", "rot", {0: (0, 0, 0), 0.32: ((-12, 0, 0), "inout"), H: ((6, 0, 0), "hit"), 0.7: ((-2, 0, 0), "inout"),
                          L: ((0, 0, 0), "inout")})
    for s, sg in tg.SG.items():
        a.keys(f"arm_{s}", "rot", {0: (0, 0, 0), 0.32: ((-24, 0, sg * 14), "inout"), H: ((18, 0, 0), "snap"),
                                   L: ((0, 0, 0), "inout")})
        a.keys(f"ear_{s}", "rot", {0: (0, 0, 0), 0.32: ((0, 0, sg * 10), "inout"), H: ((0, 0, sg * -12), "snap"),
                                   L: ((0, 0, 0), "inout")})
    tg.wing_keys(a, {0: (dict(lift=0, fold=0, pitch=0, sweep=0), None),
                     0.32: (dict(lift=18.0, fold=-40.0, pitch=-10.0, sweep=0.0), "inout"),
                     H: (dict(lift=-6.0, fold=14.0, pitch=6.0, sweep=14.0), "snap"),
                     0.75: (dict(lift=10.0, fold=-24.0, pitch=-6.0, sweep=0.0), "inout"),
                     L: (dict(lift=0, fold=0, pitch=0, sweep=0), "settle")})
    tg.tail_follow(a, lambda t: np.array([-0.8 * a.track("pelvis", "rot").value(t)[0], 0.0, 0.0]))
    tg.fly_layer(a, L, flaps=2)


def animate(m):
    tg.perch(m)
    tg.wake(m)
    tg.recover(m)
    tg.idle(m)
    tg.walk(m)
    tg.claw(m)
    swoop(m)
    horn_butt(m)
    tg.hurt(m)


# ======================================================================================== comportamento
DUST, EMBER, PLUME = tg.DUST, tg.EMBER, tg.PLUME
SWEEP, CRIT, POOF, CHIPS = tg.SWEEP, tg.CRIT, tg.POOF, tg.CHIPS


def mob_json(ident, name):
    # sons próprios (art/forge/sound/receitas/eave_gargoyle.py): `oldstories:fx.mob_eave_gargoyle_<gesto>`; tom 1.0, o volume acerta o conjunto
    snd = lambda name, volume=1.0, pitch=1.0, jitter=0.05: {"sound": f"oldstories:fx.mob_eave_gargoyle_{name}", "volume": volume,
                                                           "pitch": pitch, "pitch_jitter": jitter}
    H1, H2 = tg.CLAW_H1, tg.CLAW_H2
    attacks = [
        {   # garra rápida e curta, duas passadas (a animação da grande): pressão colada
            "anim": "claw", "weight": 3, "min_range": 0, "max_range": 1.2, "length_ticks": TICKS(tg.CLAW_LEN),
            "cooldown_ticks": 10, "turn_speed": 30, "track": True,
            "sound": snd("claw_warn", 0.8),
            "hits": [
                {"tick": TICKS(H1), "damage": 0.5, "reach": 0.9, "arc": 120, "knockback": 0.1, "aoe": True,
                 "sound": snd("claw_hit", 1.0),
                 "particles": [{"particle": SWEEP, "count": 1, "offset": [0.2, 0.5, 0.6], "spread": [0.3, 0.2, 0.2]},
                               {"particle": CRIT, "count": 4, "offset": [0, 0.5, 0.7], "spread": [0.3, 0.2, 0.2], "speed": 0.12}]},
                {"tick": TICKS(H2), "damage": 0.5, "reach": 0.9, "arc": 120, "knockback": 0.12, "aoe": True,
                 "sound": snd("claw_hit", 1.0),
                 "particles": [{"particle": SWEEP, "count": 1, "offset": [-0.2, 0.5, 0.6], "spread": [0.3, 0.2, 0.2]},
                               {"particle": CRIT, "count": 4, "offset": [0, 0.5, 0.7], "spread": [0.3, 0.2, 0.2], "speed": 0.12}]},
            ],
        },
        {   # o dash: sobe e recua (asas ao alto, olhos acendem), investe mirando onde o alvo vai estar, garras no meio
            "anim": "swoop", "weight": 4, "min_range": 2.5, "max_range": 7.0, "length_ticks": TICKS(SWOOP_LEN),
            "cooldown_ticks": 40, "turn_speed": 30, "track": True,
            "sound": snd("swoop_warn", 0.9),
            "sounds": [dict(snd("swoop_air", 1.0), tick=TICKS(SWOOP_H) - 2)],         # o ar da passada toca sempre, mesmo esquivado; a pedra só no acerto
            "effects": [{"tick": TICKS(SWOOP_LUNGE), "particle": POOF, "count": 5, "offset": [0, 0.6, -0.2],
                         "spread": [0.4, 0.2, 0.2], "speed": 0.04}],
            "lunges": [{"tick": TICKS(SWOOP_LUNGE), "forward": 2.0, "up": 0.0}],
            "hits": [{"tick": TICKS(SWOOP_H), "damage": 1.0, "reach": 1.0, "arc": 140, "knockback": 0.5, "lift": 0.1,
                      "aoe": True, "sound": snd("swoop_hit", 1.0),
                      "particles": [{"particle": SWEEP, "count": 2, "offset": [0, 0.5, 0.6], "spread": [0.4, 0.2, 0.2]},
                                    {"particle": CRIT, "count": 7, "offset": [0, 0.5, 0.6], "spread": [0.4, 0.2, 0.3], "speed": 0.18}]}],
        },
        {   # cabeçada: recua a cabeça, bate com os chifres; empurra bastante e machuca pouco
            "anim": "horn_butt", "weight": 2, "min_range": 0.4, "max_range": 1.6, "length_ticks": TICKS(BUTT_LEN),
            "cooldown_ticks": 24, "turn_speed": 25, "track": True,
            "sound": snd("butt_warn", 0.8),
            "hits": [{"tick": TICKS(BUTT_H), "damage": 0.6, "reach": 0.9, "arc": 90, "knockback": 0.9, "lift": 0.12,
                      "aoe": False, "sound": snd("butt_hit", 1.0),
                      "particles": [{"particle": PLUME, "count": 6, "offset": [0, 0.6, 0.8], "spread": [0.3, 0.2, 0.2], "speed": 0.08}]}],
        },
    ]
    chips = [{"particle": CHIPS, "count": 8, "anchor": "mob", "offset": [0, 0.5, 0], "tick": t, "spread": [0.3, 0.35, 0.3],
              "speed": 0.12} for t in (12, 18, 24, 30)]
    return {
        "name": name, "level": 4, "behavior": "melee", "scale": 1.0,
        "texture": f"oldstories:textures/entity/{ident}.png",
        "size": "small", "nature": "construct", "health": 55, "damage": 7, "defense": 5, "speed": 0.27, "follow_range": 24, "xp": 25,
        "coins_min": 1, "coins_max": 4,
        "drops": [{"item": "oldstories:corisco", "chance": 0.12, "min": 1, "max": 1}],
        "sounds": {"ambient": snd("ambient", 0.5, 1.0, 0.06), "ambient_interval_ticks": 260,
                   "hurt": snd("hurt", 1.0, 1.0, 0.05), "death": snd("death", 1.0, 1.0, 0.03)},
        "model": {
            "geo": f"oldstories:{ident}", "width": 0.7, "height": 1.1, "hurt_ticks": TICKS(tg.HURT_LEN),
            "family": "gargoyle",
            "texture_variants": [f"oldstories:textures/entity/{ident}_{suffix}.png" for suffix, _ in VARIANTS],
            "attacks": attacks,
            "flight": {"hover_height": 2.0, "max_height": 6.0, "climb_speed": 0.08, "combat_height": 0.8,
                       "flying_speed": 0.30, "cruise_speed": 7.5, "accel": 30, "turn_rate": 25,
                       "combat": {"orbit_radius": 3.5, "orbit_height": 1.8, "orbit_speed": 0.9, "orbit_min_ticks": 4,
                                  "orbit_max_ticks": 24, "engage_speed": 1.4, "engage_timeout_ticks": 50, "lead_ticks": 10,
                                  "recover_ticks": 8, "recover_distance": 2.5, "recover_height": 1.5, "max_divers": 2}},
            "dormant": {"wake_range": 14, "wake_height": 16, "wake_on_damage": True, "wake_anim": "wake",
                        "wake_ticks": TICKS(tg.WAKE_LEN), "rest_ticks": 80, "leash_range": 32, "leash_range_alert": 48,
                        "regen_per_second": 0.08, "rest_anim": "recover", "rest_anim_ticks": TICKS(tg.REST_LEN),
                        "wake_sound": snd("wake", 1.2, 1.0, 0.03),         # um som só: a casca rachando até o guincho, aos 1,0 s
                        "wake_particles": [
                            {"particle": PLUME, "count": 14, "anchor": "ground", "shape": "disc", "radius": 1.0,
                             "offset": [0, 0.15, 0], "spread": [0.1, 0.2, 0.1], "speed": 0.06},
                            {"particle": EMBER, "count": 6, "anchor": "mob", "offset": [0, 0.6, -0.2],
                             "spread": [0.2, 0.2, 0.15], "speed": 0.04}] + chips},
            "ambient": [{"particle": EMBER, "count": 1, "anchor": "mob", "offset": [0, 0.6, -0.3], "spread": [0.15, 0.15, 0.1],
                         "speed": 0.0, "every_ticks": 17}],
        },
        "movement": {"stroll": 0.4, "chase": 1.15, "return_home": 1.0},
    }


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
    m.mob_json = mob_json(ident, name)
    animate(m)
    poses = zfight.sample_poses(m, per_anim=8)
    first, left = zfight.resolve_poses(m, poses, cap=0.6)
    m.notes.append(f"z-fighting: {first} pares de faces coplanares separados por inflate; sobraram {left}")
    m.preview = {"view": (35, 14), "size": (320, 320), "scale": 5.0, "center": (0, 14, 0)}
    return m
