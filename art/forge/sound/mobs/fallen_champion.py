"""Os sons do Campeão Caído (receita `fallen_champion`). `gain_db` sobre o alvo de impacto (-11 LUFS); volume 1.0 no JSON."""
from ..bank import Sound


def _s(kind, variants, gain, pt, en, recipe="fallen_champion", make=None):
    return Sound(f"mob_fallen_champion_{kind}", recipe, kind=make or kind, variants=variants, gain_db=gain,
                 subtitle=(pt, en))


SOUNDS = [
    _s("hurt", 4, -10.0, "Campeão geme", "Champion grunts"),
    _s("death", 2, -6.0, "Campeão tomba", "Champion falls"),
    _s("wake", 1, -14.0, "Armadura se mexe", "Armor stirs"),
    _s("draw", 1, -10.0, "Espada sai da pedra", "Sword leaves the stone"),
    _s("salute", 1, -12.0, "Campeão saúda", "Champion salutes"),
    _s("guard", 2, -8.0, "Campeão se guarda", "Champion guards"),
    _s("guard_break", 2, -4.0, "Guarda se quebra", "Guard breaks"),
    _s("wind_warn", 3, -7.0, "Ar se junta na lâmina", "Air gathers on the blade", "champion_wind", "warn"),
    _s("fissure_warn", 3, -7.0, "O chão treme", "The ground trembles", "champion_quake", "fissure_warn"),
    _s("leap", 3, -10.0, "Campeão salta", "Champion leaps"),
    _s("hop", 4, -12.0, "Bota na pedra", "Boot on stone"),
]
