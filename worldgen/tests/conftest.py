from pathlib import Path

import pytest

from osw.pipeline import build

DESIGN = Path(__file__).resolve().parent.parent / "design"

# A história de teste do protótipo e da Campina, congelada em 2026-12-25: a do jogo muda, e estes testes medem a
# ferramenta. Os mobs de teste que ela cita já não existem no mod.
HISTORIA_CONGELADA = Path(__file__).resolve().parent / "dados" / "historia_congelada"
MOBS_CONGELADOS = {"bandit": 2, "bandit_archer": 2, "bandit_captain": 5, "ash_scorpion": 4, "espirito_cristal": 5}


def catalogo_congelado():
    from historia.catalogo import carregar_catalogo
    c = carregar_catalogo(Path(__file__).resolve().parents[2])
    for mob, nivel in MOBS_CONGELADOS.items():
        c.mobs.setdefault(f"oldstories:{mob}", {"level": nivel, "drops": []})
    c.fonte("minecraft:leather", "drop de oldstories:bandit")
    return c


@pytest.fixture(scope="session")
def continent():
    """O continente de design/ montado uma vez para todos os testes (leva ~40 s)."""
    return build(DESIGN)
