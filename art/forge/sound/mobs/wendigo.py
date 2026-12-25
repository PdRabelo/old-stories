"""Os sons do Wendigo (receita `wendigo`). Percussivos com `gain_db` negativo: o ataque fica solto e o volume se acerta no JSON."""
from ..bank import Sound


def _s(kind, variants, gain, pt, en):
    return Sound(f"mob_wendigo_{kind}", "wendigo", kind=kind, variants=variants, gain_db=gain, subtitle=(pt, en))


SOUNDS = [
    _s("ambient", 3, -1.0, "Wendigo respira faminto", "Wendigo breathes, starving"),
    _s("hurt", 4, -5.0, "Wendigo grita de dor", "Wendigo cries out"),
    _s("death", 2, -5.0, "Wendigo morre", "Wendigo dies"),
    _s("claw_warn", 4, -7.0, "Wendigo inspira, faminto", "Wendigo gasps hungrily"),
    _s("claw_hit", 4, -7.0, "Wendigo rasga", "Wendigo claws"),
    _s("rake_warn", 3, -6.0, "Wendigo geme", "Wendigo groans"),
    _s("rake_hit", 3, -5.0, "Wendigo rasga com as duas garras", "Wendigo rakes with both claws"),
    _s("bite_warn", 4, -8.0, "Mandíbula estala", "Jaw clacks"),
    _s("bite_hit", 4, -3.0, "Wendigo morde", "Wendigo bites"),
    _s("gore_warn", 3, -6.0, "Wendigo berra e baixa a galhada", "Wendigo bellows and lowers antlers"),
    _s("gore_hit", 3, -4.0, "Galhada acerta", "Antlers strike"),
    _s("pounce_warn", 4, -6.0, "Wendigo grita e se agacha", "Wendigo screams and crouches"),
    _s("pounce_land", 3, -3.0, "Wendigo cai em cima", "Wendigo crashes down"),
    _s("pounce_hit", 3, -5.0, "Wendigo derruba alguém", "Wendigo bowls someone over"),
    _s("slam_warn", 3, -5.0, "Garras arrastam no gelo", "Claws drag across the ice"),
    _s("slam_hit", 3, -2.0, "Gelo racha sob as garras", "Ice cracks under the claws"),
    _s("howl_warn", 2, -4.0, "Wendigo lamenta, faminto", "Wendigo wails hungrily"),
    _s("howl_burst", 2, -2.0, "Uivo da fome", "Hunger howl"),
]
