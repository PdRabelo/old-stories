"""Os sons do Ermitão-roda (receita `wheel_hermit`). Percussivos com `gain_db` negativo: o ataque fica solto e o volume se acerta no JSON."""
from ..bank import Sound


def _s(kind, variants, gain, pt, en):
    return Sound(f"mob_wheel_hermit_{kind}", "wheel_hermit", kind=kind, variants=variants, gain_db=gain, subtitle=(pt, en))


SOUNDS = [
    _s("ambient", 4, -10.0, "Ermitão-roda remexe", "Wheel hermit shuffles"),
    _s("pinch_warn", 4, -10.0, "Ermitão-roda abre a pinça", "Wheel hermit opens its claw"),
    _s("pinch", 4, -1.0, "Ermitão-roda pinça", "Wheel hermit snaps its claw"),
    _s("pinch_hit", 4, -3.0, "Pinça acerta", "Claw hits"),
    _s("roll_warn", 3, -7.0, "Ermitão-roda se recolhe e balança", "Wheel hermit tucks in and rocks"),
    _s("counter_warn", 3, -7.0, "Ermitão-roda destrava e balança", "Wheel hermit unlatches and rocks"),
    _s("roll_run", 4, -5.0, "Roda rola na areia", "Wheel rolls across sand"),
    _s("roll_hit", 3, -3.0, "Roda atropela", "Wheel runs over"),
    _s("roll_end", 3, -5.0, "Roda tomba e assenta", "Wheel topples and settles"),
    _s("emerge_warn", 3, -7.0, "Areia se mexe", "Sand shifts"),
    _s("emerge_burst", 3, -4.0, "Ermitão-roda irrompe da areia", "Wheel hermit bursts from the sand"),
    _s("emerge_hit", 3, -4.0, "Areia e casca acertam", "Sand and shell hit"),
    _s("guard_enter", 3, -5.0, "Ermitão-roda se fecha na concha", "Wheel hermit shuts itself in its shell"),
    _s("guard_hit", 5, -1.0, "Golpe na concha fechada", "Blow on the shut shell"),
    _s("hurt", 4, -4.0, "Ermitão-roda estala", "Wheel hermit cracks"),
    _s("death", 2, -4.0, "Ermitão-roda racha", "Wheel hermit splits"),
]
