"""Um problema achado ao ler ou verificar a história."""
from __future__ import annotations

from dataclasses import dataclass

ERRO = "erro"
AVISO = "aviso"


@dataclass(frozen=True)
class Problema:
    codigo: str        # H00..H17
    severidade: str    # erro | aviso
    onde: str          # "quest:road_threat", "npc:guard_captain", "historia/prototipo/npcs/x.yaml"
    mensagem: str

    def __str__(self):
        return f"{self.codigo} {self.severidade:5} {self.onde}: {self.mensagem}"


def erros(problemas):
    return [p for p in problemas if p.severidade == ERRO]


def codigos(problemas, severidade=None):
    return {p.codigo for p in problemas if severidade is None or p.severidade == severidade}
