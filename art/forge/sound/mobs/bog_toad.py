"""Os sons do Sapo-boi do Brejo (receita `bog_toad`). Percussivos com `gain_db` negativo: o ataque fica solto e o volume se acerta no JSON."""
from ..bank import Sound


def _s(kind, variants, gain, pt, en):
    return Sound(f"mob_bog_toad_{kind}", "bog_toad", kind=kind, variants=variants, gain_db=gain, subtitle=(pt, en))


SOUNDS = [
    _s("ambient", 5, -10.0, "Sapo coaxa", "Toad croaks"),
    _s("hurt", 4, -5.0, "Sapo coaxa de dor", "Toad croaks in pain"),
    _s("death", 2, -5.0, "Sapo morre", "Toad dies"),
    _s("croak_warn", 3, -4.0, "Sapo enche o papo", "Toad swells its throat"),
    _s("croak_burst", 2, -2.0, "Papo do sapo estoura", "Toad's throat bursts"),
    _s("slam_mud", 3, -4.0, "Lama estala", "Mud slaps"),
    _s("slam_spray", 3, -8.0, "Água espirra", "Water sprays"),
    _s("tongue_warn", 3, -12.5, "Sapo abre a boca", "Toad opens its mouth"),
    _s("tongue_hit", 4, 0.0, "Língua estala", "Tongue snaps"),
]
