"""Derruba o que um `mesa run` anterior (ou um Gradle na mão) deixou ligado deste repositório.

Tudo é encerrado na hora, sem pedir nem esperar: do mundo, o que mudou depois do último salvamento do servidor se
perde. A ordem importa: primeiro outros `mesa run` que estejam esperando, para não subirem nada no meio; depois o
servidor, o cliente, os Gradle do runServer/runClient (cancela o que ainda compila), as janelas do mesa e a página.
Os daemons do Gradle ficam.
"""

from __future__ import annotations

import json
import os
import re
import signal
import subprocess
import sys
import time
from pathlib import Path

WINDOWS = os.name == "nt"
TITULOS_JANELA = ("mesa - pagina", "mesa - servidor", "mesa - cliente")   # as janelas que o run.py abre

ORDEM = ("outro mesa run", "servidor do Minecraft", "cliente do Minecraft", "Gradle", "janela do mesa", "página")


def processos() -> list[dict]:
    if not WINDOWS:
        return _processos_posix()
    comando = ("[Console]::OutputEncoding = [Text.Encoding]::UTF8; Get-CimInstance Win32_Process | "
               "Select-Object ProcessId, ParentProcessId, Name, CommandLine | ConvertTo-Json -Compress")
    r = subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command", comando],
                       capture_output=True, encoding="utf-8", errors="replace", check=True)
    return [{"pid": p["ProcessId"], "pai": p["ParentProcessId"], "nome": (p["Name"] or "").lower(),
             "linha": p["CommandLine"] or ""} for p in json.loads(r.stdout)]


def _processos_posix() -> list[dict]:
    r = subprocess.run(["ps", "-axww", "-o", "pid=,ppid=,command="], capture_output=True, encoding="utf-8",
                       errors="replace", check=True)
    lista = []
    for linha in r.stdout.splitlines():
        partes = linha.split(None, 2)
        if len(partes) < 3 or not (partes[0].isdigit() and partes[1].isdigit()):
            continue
        comando = partes[2]
        lista.append({"pid": int(partes[0]), "pai": int(partes[1]),
                      "nome": os.path.basename(comando.split(" ", 1)[0]).lower(), "linha": comando})
    return lista


def classificar(nome: str, linha: str, repo: str) -> str | None:
    """O que o processo é para o mesa; None = não é nosso, não se mexe."""
    nome = nome.removesuffix(".exe")                 # "java.exe" no Windows, "java" no Mac
    texto = re.sub(r"\\+", r"\\", linha.replace("/", "\\")).lower()
    repo = repo.replace("/", "\\").lower().rstrip("\\") + "\\"
    if nome.startswith("python"):
        if re.search(r"-m mesa\b.*\bserve\b", texto):
            return "página"
        return "outro mesa run" if re.search(r"-m mesa\b.*\brun\b", texto) else None
    if nome == "cmd" and re.search(r"title mesa - (servidor|cliente|pagina)", texto):
        return "janela do mesa"
    if nome not in ("java", "javaw", "cmd") or repo not in texto:
        return None
    if "serverrunprogramargs.txt" in texto:
        return "servidor do Minecraft"
    if "clientrunprogramargs.txt" in texto:
        return "cliente do Minecraft"
    return "Gradle" if re.search(r"gradle.*\brun(server|client)\b", texto) else None


def alvos(lista: list[dict], repo: str, eu: int, com_servidor: bool = True) -> list[tuple[str, int]]:
    """(o que é, pid) na ordem de derrubar, sem este processo nem os pais dele."""
    pais = {p["pid"]: p["pai"] for p in lista}
    meus: set[int] = set()
    while eu and eu not in meus:
        meus.add(eu)
        eu = pais.get(eu, 0)
    achados = []
    for p in lista:
        tipo = classificar(p["nome"], p["linha"], repo)
        if tipo is None or p["pid"] in meus:
            continue
        if not com_servidor:
            linha = p["linha"].lower()
            if tipo == "servidor do Minecraft" or (tipo in ("Gradle", "janela do mesa")
                                                   and ("runserver" in linha or "mesa - servidor" in linha)):
                continue
        achados.append((tipo, p["pid"]))
    return sorted(achados, key=lambda x: ORDEM.index(x[0]))


def _vivo(pid: int) -> bool:
    if not WINDOWS:
        try:
            os.kill(pid, 0)
        except ProcessLookupError:
            return False
        except PermissionError:
            pass
        return True
    r = subprocess.run(["tasklist", "/FI", f"PID eq {pid}", "/NH", "/FO", "CSV"], capture_output=True, text=True,
                       errors="replace")
    return f'"{pid}"' in r.stdout


def _esperar_sair(pid: int, segundos: int) -> bool:
    fim = time.time() + segundos
    while time.time() < fim:
        if not _vivo(pid):
            return True
        time.sleep(1)
    return not _vivo(pid)


def _matar(pid: int) -> None:
    if not WINDOWS:
        try:
            os.kill(pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        return
    subprocess.run(["taskkill", "/F", "/PID", str(pid)], capture_output=True)


def _fechar_janelas_mac(com_servidor: bool) -> None:
    """Fecha as abas do Terminal que o run.py abriu (o título delas é o do `title` do Windows)."""
    titulos = [t for t in TITULOS_JANELA if com_servidor or t != "mesa - servidor"]
    lista = ", ".join(f'"{t}"' for t in titulos)
    script = ('tell application "Terminal"\n if it is running then\n  repeat with w in (reverse of (get windows))\n'
              '   try\n    if (custom title of selected tab of w) is in {' + lista + '} then close w saving no\n'
              '   end try\n  end repeat\n end if\nend tell')
    try:
        subprocess.run(["osascript", "-e", script], capture_output=True, timeout=15)
    except (OSError, subprocess.TimeoutExpired):
        pass


def derrubar(repo: Path, passo, seco: bool, com_servidor: bool = True) -> bool:
    """Derruba tudo; False se sobrou algum processo."""
    achados = alvos(processos(), str(repo), os.getpid(), com_servidor)
    if not achados:
        passo("nada ligado de antes")
        return True
    for tipo, pid in achados:
        passo(f"derrubando: {tipo} (pid {pid})")
        if not seco:
            _matar(pid)
    if seco:
        return True
    sobrou = [(t, p) for t, p in achados if not _esperar_sair(p, 5)]
    if sys.platform == "darwin":
        _fechar_janelas_mac(com_servidor)
    for tipo, pid in sobrou:
        passo(f"não consegui derrubar: {tipo} (pid {pid})")
    time.sleep(1)                                    # solta as portas e os arquivos do mundo
    return not sobrou
