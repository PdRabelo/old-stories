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
import subprocess
import time
from pathlib import Path

ORDEM = ("outro mesa run", "servidor do Minecraft", "cliente do Minecraft", "Gradle", "janela do mesa", "página")


def processos() -> list[dict]:
    comando = ("[Console]::OutputEncoding = [Text.Encoding]::UTF8; Get-CimInstance Win32_Process | "
               "Select-Object ProcessId, ParentProcessId, Name, CommandLine | ConvertTo-Json -Compress")
    r = subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command", comando],
                       capture_output=True, encoding="utf-8", errors="replace", check=True)
    return [{"pid": p["ProcessId"], "pai": p["ParentProcessId"], "nome": (p["Name"] or "").lower(),
             "linha": p["CommandLine"] or ""} for p in json.loads(r.stdout)]


def classificar(nome: str, linha: str, repo: str) -> str | None:
    """O que o processo é para o mesa; None = não é nosso, não se mexe."""
    texto = re.sub(r"\\+", r"\\", linha.replace("/", "\\")).lower()
    repo = repo.replace("/", "\\").lower().rstrip("\\") + "\\"
    if nome.startswith("python"):
        if re.search(r"-m mesa\b.*\bserve\b", texto):
            return "página"
        return "outro mesa run" if re.search(r"-m mesa\b.*\brun\b", texto) else None
    if nome == "cmd.exe" and re.search(r"title mesa - (servidor|cliente|pagina)", texto):
        return "janela do mesa"
    if nome not in ("java.exe", "javaw.exe", "cmd.exe") or repo not in texto:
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
    subprocess.run(["taskkill", "/F", "/PID", str(pid)], capture_output=True)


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
    for tipo, pid in sobrou:
        passo(f"não consegui derrubar: {tipo} (pid {pid})")
    time.sleep(1)                                    # solta as portas e os arquivos do mundo
    return not sobrou
