from pathlib import Path

import pytest

from osw.pipeline import build

DESIGN = Path(__file__).resolve().parent.parent / "design"


@pytest.fixture(scope="session")
def continent():
    """O continente de design/ montado uma vez para todos os testes (leva ~40 s)."""
    return build(DESIGN)
