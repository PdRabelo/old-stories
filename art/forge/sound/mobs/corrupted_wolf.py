"""Os sons do Lobo Corrompido (receita `corrupted_wolf`). Percussivos com `gain_db` negativo: o ataque fica solto e o volume se acerta no JSON."""
from ..bank import Sound


def _s(kind, variants, gain, pt, en):
    return Sound(f"mob_corrupted_wolf_{kind}", "corrupted_wolf", kind=kind, variants=variants, gain_db=gain, subtitle=(pt, en))


SOUNDS = [
    _s("ambient", 4, -12.0, "Lobo corrompido arfa", "Corrupted wolf wheezes"),
    _s("bite_warn", 4, -6.0, "Lobo corrompido engasga um rosnado", "Corrupted wolf chokes on a growl"),
    _s("bite", 4, -6.0, "Lobo corrompido morde", "Corrupted wolf bites"),
    _s("bite_two", 4, -5.0, "Lobo corrompido morde de novo", "Corrupted wolf bites again"),
    _s("pounce_warn", 4, -4.0, "Lobo corrompido ganiu", "Corrupted wolf keens"),
    _s("pounce_bite", 4, -4.0, "Lobo corrompido salta e abocanha", "Corrupted wolf pounces and clamps"),
    _s("pounce_leap", 4, -8.0, "Lobo corrompido salta", "Corrupted wolf leaps"),
    _s("pounce_land", 4, -5.0, "Lobo corrompido cai e derrapa", "Corrupted wolf lands and skids"),
    _s("hurt", 4, -6.0, "Lobo corrompido gane", "Corrupted wolf yelps"),
    _s("death", 2, -6.0, "Lobo corrompido morre", "Corrupted wolf dies"),
]
