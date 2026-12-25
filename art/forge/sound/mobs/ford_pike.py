"""Os sons do Bocudo do Vau (receita `ford_pike`). Percussivos com `gain_db` negativo: o ataque fica solto e o volume se acerta no JSON."""
from ..bank import Sound


def _s(kind, variants, gain, pt, en):
    return Sound(f"mob_ford_pike_{kind}", "ford_pike", kind=kind, variants=variants, gain_db=gain, subtitle=(pt, en))


SOUNDS = [
    _s("ambient", 5, -10.0, "Peixe ondula a água", "Fish stirs the water"),
    _s("bite_warn", 4, -8.0, "Peixe arma o bote", "Fish coils to strike"),
    _s("bite", 4, 0.0, "Peixe morde", "Fish bites"),
    _s("nip", 4, -5.0, "Peixe belisca", "Fish nips"),
    _s("hurt", 4, -6.0, "Peixe se debate", "Fish thrashes"),
    _s("death", 2, -6.0, "Peixe morre", "Fish dies"),
    _s("splash", 4, -6.0, "Peixe espirra água", "Fish splashes"),
]
