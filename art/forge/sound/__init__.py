"""Forja de som (seção 8 da FORJA_EFEITOS_V2): síntese em numpy, receitas por material, QA e OGG."""
from .bank import Sound  # noqa: F401
from . import airblade, arms, blood, cleave, crushing, cry, fireball, steps, shield  # noqa: F401  (registram as receitas)
from . import leap, unshaken  # noqa: F401  (Salto Esmagador e Inabalável)
from . import impetus  # noqa: F401  (Arremesso e Arrastão)
from . import bubble, whirl  # noqa: F401  (Bolha d'Água e Redemoinho)
from . import arcane_glass  # noqa: F401  (Barreira Arcana e Piscar)
from . import stone  # noqa: F401  (Lança de Pedra e Esmagar)
from . import ley  # noqa: F401  (Linha de Ley e Enxame Rúnico)
from . import receitas  # noqa: F401  (carrega sozinho tudo o que estiver em receitas/)
