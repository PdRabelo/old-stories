"""O jogo sem tela, conduzido pela mesa: o servidor `mesaServer` do Gradle, na pasta run-mesa/, porta 25597 e RCON 25596.

É o servidor do laboratório de combate (art/forge/lab/servidor.py) com outra pasta. O save do usuário nunca é aberto
aqui: quem precisa dele trabalha numa cópia (o gabarito do `mesa recolher`, o estúdio do `mesa foto`).
"""

from __future__ import annotations

import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
if str(REPO / "art") not in sys.path:
    sys.path.append(str(REPO / "art"))

from forge.lab.servidor import SENHA, ServidorLab, _escreve_propriedades, _gradlew, ambiente, matar_arvore  # noqa: E402,F401

RUN_MESA = REPO / "run-mesa"
RUN_CLIENTE = REPO / "run-mesa-cliente"
PORTA = 25597
LOGS = REPO / "worldgen" / "out" / "jogo"


class ServidorMesa(ServidorLab):
    TAREFA = "runMesaServer"
    PORTA_RCON = 25596

    def __init__(self, nome: str, propriedades: dict[str, str] | None = None):
        super().__init__(LOGS / f"servidor-{nome}.log")
        self.nome = nome
        self.extra = propriedades or {}

    @property
    def mundo(self) -> Path:
        return RUN_MESA / self.nome

    def preparar(self, mundo_novo: bool) -> None:
        RUN_MESA.mkdir(exist_ok=True)
        _escreve_propriedades(RUN_MESA / "server.properties", {
            "level-name": self.nome, "generate-structures": "false", "spawn-monsters": "false",
            "spawn-animals": "false", "spawn-npcs": "false", "online-mode": "false", "enforce-secure-profile": "false",
            "server-ip": "127.0.0.1", "server-port": str(PORTA), "enable-rcon": "true",
            "rcon.port": str(self.PORTA_RCON), "rcon.password": SENHA, "broadcast-rcon-to-ops": "false",
            "allow-flight": "true", "difficulty": "peaceful", "gamemode": "spectator", "force-gamemode": "true",
            "view-distance": "4", "simulation-distance": "4", "spawn-protection": "0", "max-tick-time": "-1",
            "sync-chunk-writes": "false", "motd": "Old Stories - mesa", **self.extra}, "=")

    def ligar(self, espera: float = 600.0, mundo_novo: bool = False) -> None:
        from forge.lab.servidor import rcon_pronto
        if rcon_pronto(self.PORTA_RCON):
            raise RuntimeError(f"já há um servidor da mesa ligado (RCON {self.PORTA_RCON}); espere ele terminar")
        super().ligar(espera, mundo_novo)
