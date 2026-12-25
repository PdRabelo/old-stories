"""Espírito de cristal v3: quarto caso da validação da forja V3 (docs/FORJA_MOBS_V3.md).

Mesmo mob da v2 (espirito_cristal.py, que não muda): só existe para a marcha com passada informada à
mão. O espírito não tem pé apoiado (o véu desliza), então o motor não tem o que medir e exige
`stride`: os blocos por ciclo que a animação "promete". 2,7 blocos por ciclo de 1,6 s dá taxa ~0,8 no
passeio e ~1,7 na perseguição (velocidade 0,22). Também é o caso de cor com brilho dominante: a mesma
pintura da v2, mas em color="free" (contínua), com o Lume acendendo pela âncora mais próxima.
"""
from forge.mobs.exemplos import espirito_cristal_base as base

STRIDE = 2.7      # blocos por ciclo (na escala 1 do modelo)


def sounds(m):
    """A voz (receita `forge/sound/receitas/espirito_cristal.py`). A lâmina: os cacos se juntam no começo, a aresta corta no
    tick 8 (toca sempre, até esquivada) e o acerto só no golpe (tick 10)."""
    snd = lambda name, volume=1.0, pitch=1.0, jitter=0.05: {"sound": f"oldstories:fx.mob_espirito_cristal_{name}",
                                                            "volume": volume, "pitch": pitch, "pitch_jitter": jitter}
    m.mob_json["sounds"] = {"ambient": snd("ambient", 0.7), "ambient_interval_ticks": 180,
                            "hurt": snd("hurt", 0.9), "death": snd("death", 1.0)}
    attack = m.mob_json["model"]["attacks"][0]
    attack["sound"] = snd("chop_warn", 0.9, 1.0, 0.03)
    attack["sounds"] = [dict(snd("chop_swing", 1.0), tick=8)]
    attack["hits"][0]["sound"] = snd("chop_hit", 1.0)


def build(ident="espirito_cristal", name=base.MOB_NAME):
    m = base.build(ident, name)
    m.color = "free"          # brilho dominante em cor contínua: o Lume acende pela âncora mais próxima
    m.body = "floating"
    m.waive = {"skull_block": "a cabeça é um cristal de uma peça só (conceito da v2)",
               "focal_point": "o ponto focal do espírito é o núcleo aceso no peito (conceito da v2)"}
    m.gait("walk", stride=STRIDE)
    sounds(m)
    return m
