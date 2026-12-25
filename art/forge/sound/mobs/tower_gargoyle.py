"""Os sons da Gárgula de Torre (receita `tower_gargoyle`). Percussivos com `gain_db` negativo: o ataque fica solto e o volume se acerta no JSON."""
from ..bank import Sound


def _s(kind, variants, gain, pt, en, category=None):
    return Sound(f"mob_tower_gargoyle_{kind}", "tower_gargoyle", kind=kind, variants=variants, gain_db=gain, subtitle=(pt, en), category=category)


SOUNDS = [
    _s("ambient", 3, 0.0, "Gárgula de pedra range", "Stone gargoyle grinds"),
    _s("hurt", 5, -6, "Gárgula rosna e lasca", "Gargoyle growls and chips"),
    _s("death", 2, -4, "Gárgula desmorona", "Gargoyle crumbles"),
    _s("claw_warn", 4, -9, "Gárgula arma a garra", "Gargoyle cocks its claw"),
    _s("claw_hit", 5, -5, "Garra de pedra arranha", "Stone claw rakes"),
    _s("swoop_warn", 3, -8, "Gárgula mergulha", "Gargoyle dives"),
    _s("swoop_air", 3, -10, "Asa de pedra corta o ar", "Stone wing cuts the air"),
    _s("swoop_hit", 4, -5, "Gárgula investe", "Gargoyle strikes"),
    _s("buffet_warn", 3, -8, "Asa de pedra range", "Stone wing grinds"),
    _s("buffet_air", 3, -10, "Asa de pedra varre o ar", "Stone wing sweeps the air"),
    _s("buffet_hit", 3, -4.5, "Asa de pedra varre", "Stone wing sweeps"),
    _s("slam_warn", 2, -6, "Gárgula range antes da queda", "Gargoyle grinds before the fall"),
    _s("slam_hit", 3, -2, "Gárgula despenca", "Gargoyle crashes down"),
    _s("slam_debris", 3, -10, "Entulho cai", "Rubble falls"),
    _s("roar", 2, -2, "Gárgula ruge e chama", "Gargoyle roars a call"),
    _s("wake", 2, -4, "Estátua desperta", "Statue awakens"),
]
