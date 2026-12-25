"""Os sons da Gárgula de Beiral (receita `eave_gargoyle`). Percussivos com `gain_db` negativo: o ataque fica solto e o volume se acerta no JSON."""
from ..bank import Sound


def _s(kind, variants, gain, pt, en, category=None):
    return Sound(f"mob_eave_gargoyle_{kind}", "eave_gargoyle", kind=kind, variants=variants, gain_db=gain, subtitle=(pt, en), category=category)


SOUNDS = [
    _s("ambient", 3, -6, "Gárgula pequena estala", "Small gargoyle clicks"),
    _s("hurt", 5, -10, "Gárgula pequena guincha e lasca", "Small gargoyle screeches and chips"),
    _s("death", 2, -8, "Gárgula pequena se desfaz", "Small gargoyle crumbles"),
    _s("claw_warn", 4, -11, "Gárgula pequena arma a garra", "Small gargoyle readies its claw"),
    _s("claw_hit", 5, -7, "Garrinha de pedra arranha", "Small stone claw scratches"),
    _s("swoop_warn", 3, -10, "Gárgula pequena bate as asas", "Small gargoyle flaps"),
    _s("swoop_air", 3, -11, "Gárgula pequena corta o ar", "Small gargoyle cuts the air"),
    _s("swoop_hit", 4, -7, "Gárgula pequena investe", "Small gargoyle strikes"),
    _s("butt_warn", 3, -10, "Gárgula pequena recua a cabeça", "Small gargoyle rears its head"),
    _s("butt_hit", 4, -7, "Cabeçada de pedra", "Stone headbutt"),
    _s("wake", 2, -6, "Gárgula pequena desperta", "Small gargoyle awakens"),
]
