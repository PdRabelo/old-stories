"""Os sons do Vigia do Sepulcro (receita `crypt_watcher`). Percussivos com `gain_db` negativo: o ataque fica solto e o volume se acerta no JSON.
Hierarquia: `break_burst` é o mais forte, depois `beam_start` e `wake_roar`; o `ambient` é o mais fraco."""
from ..bank import Sound


def _s(kind, variants, gain, pt, en, seed=1):
    return Sound(f"mob_crypt_watcher_{kind}", "crypt_watcher", kind=kind, variants=variants, gain_db=gain, subtitle=(pt, en), seed=seed)


SOUNDS = [
    _s("ambient", 3, 0.0, "Vigia respira fundo", "Watcher breathes deeply"),
    _s("hurt", 4, -5.0, "Vigia geme", "Watcher groans"),
    _s("death", 2, -3.0, "Vigia morre", "Watcher dies"),
    _s("stir", 3, -6.0, "Vigia se agita nas correntes", "Watcher strains at its chains"),
    _s("wake_eye", 5, -12.0, "Olho do Vigia se abre", "Watcher's eye opens"),
    _s("wake_roar", 2, -2.0, "Vigia ruge, acordando", "Watcher roars awake"),
    _s("aim_wound", 3, -8.0, "Vigia inspira, afiado", "Watcher draws a sharp breath"),
    _s("aim_weight", 3, -8.0, "Vigia murmura, grave", "Watcher murmurs low"),
    _s("aim_wither", 3, -8.0, "Vigia chocalha na garganta", "Watcher rattles in its throat"),
    _s("aim_repel", 3, -8.0, "Vigia arfa seco", "Watcher gasps dry"),
    _s("lock", 5, -5.0, "Vigia trava a mira", "Watcher locks its aim"),
    _s("fire", 5, -9.0, "Vigia solta o raio", "Watcher looses a ray"),
    _s("bite_warn", 3, -5.0, "Vigia escancara a boca", "Watcher gapes its jaws"),
    _s("bite", 3, -4.0, "Vigia morde", "Watcher bites"),
    _s("lash_warn", 3, -5.0, "Correntes se enrolam", "Chains wind up"),
    _s("lash_swing", 3, -3.0, "Correntes chicoteiam o ar", "Chains whip the air"),
    _s("lash_hit", 3, -5.0, "Correntes acertam", "Chains strike"),
    _s("fan_warn", 2, -6.0, "Hastes se abrem em leque", "Stalks fan open"),
    _s("beam_charge", 2, -4.0, "Vigia enche o olhar", "Watcher gathers its gaze"),
    _s("beam_start", 2, -1.0, "Vigia abre o olhar", "Watcher unleashes its gaze"),
    _s("beam_loop", 4, -2.0, "Olhar do Vigia queima", "Watcher's gaze burns"),
    _s("beam_end", 2, -6.0, "Olhar do Vigia se apaga", "Watcher's gaze fades"),
    _s("break_burst", 2, 0.0, "Aro do Vigia arrebenta", "Watcher's ring bursts"),
]
