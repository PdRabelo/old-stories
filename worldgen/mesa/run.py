"""`mesa run`: sobe tudo o que a mesa usa, cada coisa na sua janela.

1. sem o olho de região, monta o terreno antes (~3 min);
2. com o servidor desligado, instala o pacote pendente do último `construir`;
3. a página (`mesa serve`), que usa o olho de região como fundo;
4. o servidor do Minecraft (`gradlew runServer`), e o cliente com --cliente;
5. abre a página no navegador. O olho puro (/regiao/index.html) é só de olhar, sem ferramentas: abre com --olho.

O que já está ligado não sobe de novo.
"""

from __future__ import annotations

import socket
import subprocess
import sys
import time
import webbrowser
from pathlib import Path

WORLDGEN = Path(__file__).resolve().parent.parent
REPO = WORLDGEN.parent


def porta_ocupada(porta: int) -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.settimeout(0.5)
        return s.connect_ex(("127.0.0.1", porta)) == 0


def porta_do_servidor(arq: Path = REPO / "run-server" / "server.properties") -> int:
    if arq.exists():
        for linha in arq.read_text(encoding="utf-8", errors="replace").splitlines():
            chave, _, valor = linha.partition("=")
            if chave.strip() == "server-port" and valor.strip().isdigit():
                return int(valor)
    return 25565


def _janela(titulo: str, comando: list[str], pasta: Path) -> None:
    """Abre o comando num console novo, que fica aberto no fim para o erro não sumir."""
    linha = f"title {titulo} && {subprocess.list2cmdline(comando)}"
    subprocess.Popen(f'cmd /k "{linha}"', cwd=pasta, creationflags=subprocess.CREATE_NEW_CONSOLE)


def _esperar_porta(porta: int, segundos: int = 30) -> bool:
    fim = time.time() + segundos
    while time.time() < fim:
        if porta_ocupada(porta):
            return True
        time.sleep(0.5)
    return False


def rodar(a, vitrine_arg: str, save: Path, servidor_ligado: bool) -> int:
    from .construir import PENDENTE
    mesa = [sys.executable, "-m", "mesa", "--vitrine", vitrine_arg]
    regiao = WORLDGEN / "out" / "terreno" / "regiao" / "info.json"
    porta_mc = porta_do_servidor()
    mc_ligado = servidor_ligado or porta_ocupada(porta_mc)

    def passo(texto: str) -> None:
        print(("[seco] " if a.seco else "") + texto, flush=True)

    if not regiao.exists():
        passo("sem o olho de região: montando o terreno (~3 min)")
        if not a.seco and subprocess.call(mesa + ["terreno"], cwd=WORLDGEN) != 0:
            return 1

    if (PENDENTE / "save.txt").exists():
        if mc_ligado:
            passo("há um pacote pendente e o servidor está ligado: desligue-o e rode 'mesa instalar'")
        else:
            passo("instalando o pacote pendente do último construir")
            if not a.seco and subprocess.call(mesa + ["instalar"], cwd=WORLDGEN) != 0:
                return 1

    if porta_ocupada(a.porta):
        passo(f"a página já está no ar (porta {a.porta})")
    else:
        passo(f"subindo a página na porta {a.porta}")
        if not a.seco:
            _janela("mesa - pagina", mesa + ["serve", "--porta", str(a.porta)], WORLDGEN)

    gradlew = str(REPO / "gradlew.bat")
    if a.sem_servidor:
        passo("servidor do Minecraft: pulado (--sem-servidor)")
    elif mc_ligado:
        passo(f"o servidor do Minecraft já está ligado (save {save.name}, porta {porta_mc})")
    else:
        passo(f"subindo o servidor do Minecraft (compila o mod antes; localhost:{porta_mc})")
        if not a.seco:
            _janela("mesa - servidor", [gradlew, "runServer"], REPO)

    if a.cliente:
        passo("abrindo o cliente do Minecraft")
        if not a.seco:
            _janela("mesa - cliente", [gradlew, "runClient"], REPO)

    base = f"http://127.0.0.1:{a.porta}"
    enderecos = ([base + "/regiao/index.html"] if a.olho else []) + [base + "/"]   # a mesa por último: fica na frente
    for url in enderecos:
        passo(f"{'' if a.sem_navegador else 'abrindo '}{url}")
    if not (a.seco or a.sem_navegador):
        if not _esperar_porta(a.porta):
            print("a página não respondeu em 30 s; veja a janela 'mesa - pagina'")
            return 1
        for url in enderecos:
            webbrowser.open(url)
    return 0
