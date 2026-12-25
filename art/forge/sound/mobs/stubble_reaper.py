"""Os sons do Ceifador de Restolho (receita `stubble_reaper`). Percussivos com `gain_db` negativo: o ataque fica solto e o volume se acerta no JSON."""
from ..bank import Sound


def _s(kind, variants, gain, pt, en, seconds=None):
    return Sound(f"mob_stubble_reaper_{kind}", "stubble_reaper", kind=kind, variants=variants, gain_db=gain, seconds=seconds, subtitle=(pt, en))


SOUNDS = [
    _s("ambient", 3, -2.0, "Armação range ao vento", "Frame creaks in the wind"),
    _s("hurt", 4, -7.0, "Ceifador é atingido", "Reaper is struck"),
    _s("death", 2, -5.0, "Ceifador desaba", "Reaper collapses"),
    _s("wake", 3, -11.0, "Armação desperta rangendo", "Frame wakes, creaking"),
    _s("wake_straw", 3, -10.0, "Palha farfalha", "Straw rustles"),
    _s("wake_snap", 3, -8.0, "Cabeça se ergue num estalo", "Head snaps up"),
    _s("wake_arm", 3, -8.0, "Braço de bronze cai", "Bronze arm drops"),
    _s("kick_warn", 4, -11.0, "Joelho de bronze trava", "Bronze knee locks"),
    _s("kick_hit", 4, -2.0, "Ceifador chuta", "Reaper kicks"),
    _s("reap_warn", 4, -10.0, "Foice amola na pedra", "Scythe grinds"),
    _s("reap_hit", 4, -6.0, "Foice corta", "Scythe cuts"),
    _s("reap_air", 4, -7.0, "Foice corta o ar", "Scythe cuts the air"),
    _s("reap_air_back", 3, -6.0, "Foice volta cortando o ar", "Scythe sweeps back"),
    _s("whirl_air", 3, -7.0, "Foice gira no ar", "Scythe whirls through the air"),
    _s("reap_back", 3, -5.0, "Foice volta cortando", "Scythe cuts back"),
    _s("hook_warn", 4, -11.0, "Foice trava em catraca", "Scythe ratchets"),
    _s("hook_hit", 4, -6.0, "Foice crava e arrasta", "Scythe hooks and drags"),
    _s("reap2_warn", 4, -11.0, "Foice amola depressa", "Scythe grinds fast"),
    _s("whirl_warn", 3, -11.0, "Foice gira sobre a cabeça", "Scythe spins overhead"),
    _s("whirl_hit", 4, -6.0, "Foice gira cortando", "Scythe whirls through"),
    _s("stake_warn", 3, -10.0, "Gaiola de bronze treme", "Bronze cage shudders"),
    _s("stake_hit", 3, -2.0, "Foice crava no chão", "Scythe pierces the ground"),
    _s("stake_dust", 3, -9.0, "Terra cai em chuva", "Earth rains down"),
    _s("stake_clods", 3, -9.0, "Torrões voltam ao chão", "Clods thud down"),
    _s("stake_iron", 3, -10.0, "Ferro ressoa no chão", "Iron rings in the ground"),
    _s("break_creak", 2, -10.0, "Gaiola treme inteira", "Cage shakes apart"),
    _s("break_pulse", 2, -7.0, "Núcleo pulsa no bronze", "Core pulses in the bronze"),
    _s("break_straw", 3, -4.0, "Palha estoura", "Straw bursts"),
    _s("break_metal", 3, -5.0, "Bronze rasga", "Bronze tears"),
    _s("break_wood", 3, -9.0, "Madeira estala", "Wood snaps"),
    _s("break_release", 2, -6.0, "Gaiola exala", "Cage exhales"),
]
