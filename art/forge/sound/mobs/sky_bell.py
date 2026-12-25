"""Os sons do Sino-do-Céu (receita `sky_bell`). Percussivos com `gain_db` negativo: o ataque fica solto e o volume se acerta no JSON."""
from ..bank import Sound


def _s(kind, variants, gain, pt, en, category=None):
    return Sound(f"mob_sky_bell_{kind}", "sky_bell", kind=kind, variants=variants, gain_db=gain, subtitle=(pt, en), category=category)


SOUNDS = [
    _s("ambient", 2, 0.0, "Sino-do-Céu canta", "Sky bell sings"),
    _s("hurt", 4, -10, "Sino-do-Céu estremece", "Sky bell shudders"),
    _s("death", 2, -10, "Sino-do-Céu se apaga", "Sky bell fades out"),
    _s("sting_warn", 4, -10, "Sino-do-Céu fecha as pétalas", "Sky bell closes its petals"),
    _s("sting_lash", 4, -13, "Fio do Sino-do-Céu corta o ar", "Sky bell thread cuts the air"),
    _s("sting_hit", 5, -8, "Fio do Sino-do-Céu ferroa", "Sky bell's thread stings"),
    _s("dive_warn", 4, -10, "Sino-do-Céu canta antes de mergulhar", "Sky bell hums before diving"),
    _s("dive_hit", 3, -8, "Sino-do-Céu mergulha e ferroa", "Sky bell dives and stings"),
]
