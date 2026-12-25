"""Os sons do Lobo (receita `wolf`). Percussivos com `gain_db` negativo: o ataque fica solto e o volume se acerta no JSON."""
from ..bank import Sound


def _s(kind, variants, gain, pt, en):
    return Sound(f"mob_wolf_{kind}", "wolf", kind=kind, variants=variants, gain_db=gain, subtitle=(pt, en))


SOUNDS = [
    _s("ambient", 4, -10.0, "Lobo fareja", "Wolf sniffs"),
    _s("growl", 4, -5.0, "Lobo rosna", "Wolf growls"),
    _s("howl", 2, -3.0, "Lobo uiva", "Wolf howls"),
    _s("bite_warn", 4, -5.0, "Lobo arreganha os dentes", "Wolf snarls"),
    _s("bite", 4, -5.0, "Lobo morde", "Wolf bites"),
    _s("leap_warn", 3, -4.0, "Lobo late e se agacha", "Wolf barks and crouches"),
    _s("leap_bite", 3, -4.0, "Lobo salta e abocanha", "Wolf pounces"),
    _s("hurt", 4, -5.0, "Lobo gane", "Wolf yelps"),
    _s("death", 2, -5.0, "Lobo morre", "Wolf dies"),
]
