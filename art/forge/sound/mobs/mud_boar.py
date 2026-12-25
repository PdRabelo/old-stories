"""Os sons do Javali-de-barro (receita `mud_boar`). Percussivos com `gain_db` negativo: o ataque fica solto e o volume se acerta no JSON."""
from ..bank import Sound


def _s(kind, variants, gain, pt, en):
    return Sound(f"mob_mud_boar_{kind}", "mud_boar", kind=kind, variants=variants, gain_db=gain, subtitle=(pt, en))


SOUNDS = [
    _s("ambient", 4, -12.0, "Javali fuça na lama", "Boar roots in the mud"),
    _s("charge", 3, -5.0, "Javali raspa o chão e investe", "Boar paws the ground and charges"),
    _s("charge_hit", 3, -3.0, "Javali atropela", "Boar rams"),
    _s("gore_warn", 4, -6.0, "Javali grunhe", "Boar grunts"),
    _s("gore_hit", 4, -5.0, "Javali crava as presas", "Boar gores"),
    _s("hurt", 4, -6.0, "Javali guincha", "Boar squeals"),
    _s("death", 2, -6.0, "Javali morre", "Boar dies"),
]
