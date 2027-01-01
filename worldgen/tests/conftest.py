import hashlib
import pickle
import sys
from pathlib import Path

import numpy as np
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


def _continente_guardado() -> Path:
    """O nome leva o hash de tudo que decide o continente (o osw inteiro, design/, Python e numpy): mudou um byte, monta de novo."""
    h = hashlib.sha1(f"{sys.version} {np.__version__}".encode())
    raiz = DESIGN.parent
    for p in sorted([*(raiz / "osw").rglob("*.py"), *(q for q in DESIGN.rglob("*") if q.is_file())]):
        h.update(p.relative_to(raiz).as_posix().encode())
        h.update(p.read_bytes())
    return raiz / "out" / "testes" / f"continente_{h.hexdigest()[:16]}.pkl"


@pytest.fixture(scope="session")
def continent():
    """O continente de design/, montado uma vez para todos os testes (~1 min) e guardado até o osw ou o design mudarem."""
    alvo = _continente_guardado()
    if alvo.exists():
        return pickle.loads(alvo.read_bytes())
    mundo = build(DESIGN)
    alvo.parent.mkdir(parents=True, exist_ok=True)
    for velho in alvo.parent.glob("continente_*.pkl"):
        velho.unlink()
    meio = alvo.with_suffix(".parte")
    meio.write_bytes(pickle.dumps(mundo, 5))
    meio.replace(alvo)
    return mundo
