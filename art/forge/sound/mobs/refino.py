"""Os sons da bancada do refino (receita `refine`). Não é um mob: mora aqui porque é daqui que o `lote` lê conjuntos soltos.

    python -m forge.sound.lote gerar|instalar refino"""
from ..bank import Sound


def _s(kind, variants, pt, en, gain=-6.0):
    return Sound(f"refine_{kind}", "refine", kind=kind, variants=variants, gain_db=gain, subtitle=(pt, en))


SOUNDS = [
    _s("strike", 5, "Martelo na bigorna", "Hammer on anvil"),
    _s("up", 3, "A bigorna canta", "Anvil rings"),
    _s("fail", 3, "O pó queima à toa", "Dust fizzles"),
    _s("drop", 3, "Um rebite salta", "A rivet pops loose"),
    _s("break", 2, "A arma parte", "Weapon snaps"),
    _s("saved", 2, "A pedra vira pó", "Stone crumbles"),
    _s("mend", 2, "Duas peças viram uma", "Two pieces become one"),
]
