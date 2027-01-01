"""O servidor e o cliente de laboratório (docs/LAB_COMBATE.md 2 e 4.8).

- Servidor: run `labServer` do Gradle, pasta run-lab/, mundo vazio (superplano de ar, bioma the_void), porta 25599,
  RCON 25598. O Python conduz tudo pelo RCON.
- Cliente: run `labClient`, pasta run-lab-cliente/, entra sozinho no servidor de laboratório, roda os roteiros do
  pedido (corpo/pedido-cliente.json) e fecha. Só para a suíte de conformidade.

As pastas do usuário (run/ e run-server/) não são tocadas. Sem eula.txt: no ambiente de desenvolvimento o servidor
não pede (Eula: SharedConstants.IS_RUNNING_IN_IDE), como no run-server/ do usuário.
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import time
from pathlib import Path

from .rcon import Rcon

RAIZ = Path(__file__).resolve().parents[3]
RUN_LAB = RAIZ / "run-lab"
RUN_CLIENTE = RAIZ / "run-lab-cliente"
LAB = RAIZ / "art" / "forge" / "out" / "lab"
PORTA, PORTA_RCON, SENHA = 25599, 25598, "lab"

PROPRIEDADES = {
    "level-name": "lab",
    "level-type": "minecraft\\:flat",
    "generator-settings": '{"layers"\\:[{"block"\\:"minecraft\\:air","height"\\:1}],"biome"\\:"minecraft\\:the_void"}',
    "generate-structures": "false",
    "spawn-monsters": "false",
    "spawn-animals": "false",
    "spawn-npcs": "false",
    "online-mode": "false",
    "enforce-secure-profile": "false",
    "server-ip": "127.0.0.1",
    "server-port": str(PORTA),
    "enable-rcon": "true",
    "rcon.port": str(PORTA_RCON),
    "rcon.password": SENHA,
    "broadcast-rcon-to-ops": "false",
    "allow-flight": "true",
    "difficulty": "normal",
    "gamemode": "survival",
    "force-gamemode": "true",
    "view-distance": "6",
    "simulation-distance": "6",
    "spawn-protection": "0",
    "max-tick-time": "-1",
    "sync-chunk-writes": "false",
    "player-idle-timeout": "0",
    "motd": "Old Stories - laboratorio de combate",
}

OPCOES_CLIENTE = {
    "lang": "pt_br",
    "pauseOnLostFocus": "false",
    "autoJump": "false",
    "renderDistance": "6",
    "simulationDistance": "6",
    "maxFps": "60",
    "soundCategory_master": "0.0",
    "onboardAccessibility": "false",
    "skipMultiplayerWarning": "true",
    "joinedFirstServer": "true",
    "tutorialStep": "none",
    "toggleSprint": "false",
    "toggleCrouch": "false",
}


def _gradlew() -> list[str]:
    # caminho absoluto: o cmd pode não procurar programas na pasta atual (NoDefaultCurrentDirectoryInExePath)
    return ["cmd", "/c", str(RAIZ / "gradlew.bat")] if os.name == "nt" else [str(RAIZ / "gradlew")]


def _escreve_propriedades(arquivo: Path, valores: dict[str, str], sep: str) -> None:
    linhas: dict[str, str] = {}
    if arquivo.exists():
        for linha in arquivo.read_text(encoding="utf-8").splitlines():
            if sep in linha and not linha.startswith("#"):
                k, v = linha.split(sep, 1)
                linhas[k] = v
    linhas.update(valores)
    arquivo.write_text("\n".join(f"{k}{sep}{v}" for k, v in linhas.items()) + "\n", encoding="utf-8")


def preparar_pastas() -> None:
    RUN_LAB.mkdir(exist_ok=True)
    RUN_CLIENTE.mkdir(exist_ok=True)
    _escreve_propriedades(RUN_LAB / "server.properties", PROPRIEDADES, "=")
    _escreve_propriedades(RUN_CLIENTE / "options.txt", OPCOES_CLIENTE, ":")


def ambiente() -> dict[str, str]:
    """O ambiente do processo, com o JAVA_HOME do JDK 21 quando ele falta (no Mac, o do Homebrew não fica no PATH de
    quem não abriu um terminal)."""
    env = dict(os.environ)
    if not env.get("JAVA_HOME") and shutil.which("java") in (None, "/usr/bin/java"):
        for base in ("/opt/homebrew/opt", "/usr/local/opt"):
            jdk = Path(base) / "openjdk@21" / "libexec" / "openjdk.jdk" / "Contents" / "Home"
            if jdk.is_dir():
                env["JAVA_HOME"] = str(jdk)
                break
    return env


def matar_arvore(proc: subprocess.Popen) -> None:
    """Mata o gradlew e o que ele abriu (matar só ele deixaria o jogo vivo)."""
    if os.name == "nt":
        subprocess.run(["taskkill", "/T", "/F", "/PID", str(proc.pid)], capture_output=True)
    else:
        proc.terminate()                    # o daemon do Gradle cancela a tarefa e derruba o jogo junto
        try:
            proc.wait(timeout=20)
        except subprocess.TimeoutExpired:
            proc.kill()


def rcon_pronto(porta: int = PORTA_RCON) -> bool:
    try:
        with Rcon(porta=porta, senha=SENHA, timeout=3.0):
            return True
    except OSError:
        return False


class ServidorLab:
    """Liga o servidor de laboratório (ou usa um já ligado) e o conduz pelo RCON. As constantes da classe são o que
    outro servidor sem tela troca (o da mesa: worldgen/mesa/jogo.py)."""

    TAREFA = "runLabServer"
    PORTA_RCON = PORTA_RCON

    def __init__(self, log: Path | None = None):
        self.proc: subprocess.Popen | None = None
        self.log = log or (LAB / "servidor.log")
        self.rcon: Rcon | None = None

    def ligar(self, espera: float = 600.0, mundo_novo: bool = True) -> None:
        if rcon_pronto(self.PORTA_RCON):
            self.rcon = Rcon(porta=self.PORTA_RCON, senha=SENHA)
            return
        self.preparar(mundo_novo)
        self.log.parent.mkdir(parents=True, exist_ok=True)
        saida = open(self.log, "w", encoding="utf-8", errors="replace")
        self.proc = subprocess.Popen(_gradlew() + [self.TAREFA, "--console=plain"], cwd=RAIZ, stdout=saida,
                                     stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, env=ambiente())
        fim = time.time() + espera
        while time.time() < fim:
            if self.proc.poll() is not None:
                raise RuntimeError(f"o servidor de laboratório caiu ao ligar; veja {self.log}")
            if rcon_pronto(self.PORTA_RCON):
                self.rcon = Rcon(porta=self.PORTA_RCON, senha=SENHA)
                return
            time.sleep(0.5)
        raise TimeoutError(f"o servidor de laboratório não ligou em {espera:.0f} s; veja {self.log}")

    def preparar(self, mundo_novo: bool) -> None:
        preparar_pastas()
        if mundo_novo:
            # o mundo do laboratório é descartável: sem sobras de arenas e passadas antigas
            shutil.rmtree(RUN_LAB / "lab", ignore_errors=True)
            from . import mobs_teste
            mobs_teste.escrever(RUN_LAB / "lab")     # os mobs de teste (F4) só existem neste mundo

    def cmd(self, texto: str) -> str:
        assert self.rcon is not None
        return self.rcon.comando(texto)

    def esperar_passadas(self, espera: float = 600.0, intervalo: float = 1.0) -> None:
        """Espera não ter passada ativa (o /lab estado conta as passadas)."""
        fim = time.time() + espera
        while time.time() < fim:
            resposta = self.cmd("lab estado")
            if "passadas ativas 0" in resposta or "lab: 0 runs" in resposta:
                return
            time.sleep(intervalo)
        raise TimeoutError("as passadas não terminaram a tempo")

    def desligar(self) -> None:
        if self.rcon is not None:
            try:
                self.cmd("stop")
            except OSError:
                pass
            self.rcon.fechar()
            self.rcon = None
        if self.proc is not None:
            try:
                self.proc.wait(timeout=40)
            except subprocess.TimeoutExpired:
                # o processo é o gradlew: matar só ele deixa o servidor (filho) vivo, com o RCON aberto, e o próximo
                # lote acha que há servidor ligado e espera para sempre (aconteceu na F4). Mata a árvore inteira.
                print("  o servidor não desligou em 40 s; matando a árvore do processo", flush=True)
                matar_arvore(self.proc)
                fim = time.time() + 30
                while rcon_pronto(self.PORTA_RCON) and time.time() < fim:
                    time.sleep(1.0)
            self.proc = None
        else:
            # servidor ligado por outro processo: espera o RCON cair e o mundo ser salvo
            fim = time.time() + 120
            while rcon_pronto(self.PORTA_RCON) and time.time() < fim:
                time.sleep(1.0)
            time.sleep(5.0)


def rodar_cliente(roteiros: list[str], espera: float = 1200.0) -> int:
    """Abre o cliente de laboratório para os roteiros e espera ele fechar sozinho. Devolve o código de saída."""
    preparar_pastas()
    pedido = LAB / "corpo" / "pedido-cliente.json"
    pedido.parent.mkdir(parents=True, exist_ok=True)
    pedido.write_text(json.dumps({"roteiros": roteiros}), encoding="utf-8")
    log = LAB / "cliente.log"
    with open(log, "w", encoding="utf-8", errors="replace") as saida:
        proc = subprocess.Popen(_gradlew() + ["runLabClient", "--console=plain"], cwd=RAIZ, stdout=saida,
                                stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, env=ambiente())
        try:
            return proc.wait(timeout=espera)
        except subprocess.TimeoutExpired:
            proc.kill()
            raise TimeoutError(f"o cliente de laboratório não fechou em {espera:.0f} s; veja {log}")
