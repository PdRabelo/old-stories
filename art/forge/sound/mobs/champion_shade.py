"""Os sons da Sombra do Campeão (receita `champion_shade`). `gain_db` sobre o alvo de impacto (-11 LUFS); volume 1.0 no JSON."""
from ..bank import Sound


def _s(kind, variants, gain, pt, en):
    return Sound(f"mob_champion_shade_{kind}", "champion_shade", kind=kind, variants=variants, gain_db=gain,
                 subtitle=(pt, en))


SOUNDS = [
    _s("cleave_warn", 3, -8.0, "Sombra ergue o braço", "Shade raises its arm"),
    _s("bite_warn", 2, -8.0, "Sombra suga o ar", "Shade draws breath in"),
    _s("bite", 2, -5.0, "Sombra morde", "Shade bites"),
    _s("dive_warn", 2, -8.0, "Sombra mira o mergulho", "Shade aims a dive"),
    _s("claw_warn", 2, -8.0, "Sombra abre as garras", "Shade spreads its claws"),
    _s("claw_hit", 2, -6.0, "Sombra puxa", "Shade pulls"),
    _s("scream_warn", 2, -8.0, "Sombra toma fôlego", "Shade takes a breath"),
    _s("scream", 2, -5.0, "Sombra grita sem voz", "Shade screams voicelessly"),
    _s("rag_warn", 2, -8.0, "Trapos se torcem", "Rags twist"),
    _s("rag_hit", 2, -7.0, "Trapos estalam", "Rags lash"),
    _s("hurt", 3, -9.0, "Sombra cambaleia", "Shade reels"),
    _s("vanish", 1, -8.0, "Sombra se desfaz", "Shade unravels"),
    _s("emerge", 1, -10.0, "Sombra surge", "Shade rises"),
]
