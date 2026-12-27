"""O fotógrafo do laboratório: abre o cliente de verdade no servidor de laboratório, monta uma cena e tira fotos.

    python -m forge lab foto campeao_fim        a luta com as falas no chat, a derrota e a fita azul

O servidor sem tela mede a luta, mas não vê: a fita que cai, a cor do chat, a barra do chefe. Aqui o Python monta a cena
por RCON e o cliente de laboratório (`PhotoRunner.java`) grava o quadro que o jogador vê em `out/lab/foto/`. Abre uma
janela do jogo por uns dois minutos, sem som. Cada cena é uma função que recebe o `Estudio`.
"""
from __future__ import annotations

import json
import re
import subprocess
import time
from pathlib import Path

from .servidor import LAB, RAIZ, ServidorLab, _gradlew, preparar_pastas

PASTA = LAB / "foto"
CHEFE = "@e[tag=foto_chefe,limit=1]"


class Estudio:
    def __init__(self, s: ServidorLab, jogador: str):
        self.s, self.j, self.fotos = s, jogador, []

    def cmd(self, texto: str) -> str:
        return self.s.cmd(texto)

    def como(self, texto: str) -> str:
        """O comando na pele do jogador, no lugar dele."""
        return self.cmd(f"execute as {self.j} at {self.j} run {texto}")

    def onde(self, quem: str) -> tuple[float, float, float] | None:
        r = self.como(f"data get entity {quem} Pos")
        n = re.findall(r"-?\d+\.\d+", r)
        return tuple(float(x) for x in n[-3:]) if len(n) >= 3 else None

    def foto(self, nome: str, olhar: tuple | None = None, espera: float = 6.0) -> None:
        pedir = PASTA / "pedir.json"
        tmp = PASTA / "pedir.tmp"
        tmp.write_text(json.dumps({"nome": nome, **({"olhar": list(olhar)} if olhar else {})}), encoding="utf-8")
        tmp.replace(pedir)
        fim = time.time() + espera
        while pedir.exists() and time.time() < fim:
            time.sleep(0.02)
        self.fotos.append(PASTA / f"{nome}.png")


def campeao_fim(e: Estudio) -> None:
    """A luta no salão: as falas (dele e da sombra) no chat, a queda e a fita."""
    e.cmd(f"gamemode survival {e.j}")            # em criativo ou espectador ele não vê ninguém e volta para o lugar
    e.cmd(f"effect give {e.j} minecraft:resistance infinite 255 true")
    e.cmd(f"effect give {e.j} minecraft:night_vision infinite 0 true")
    e.cmd(f"effect give {e.j} minecraft:saturation infinite 5 true")
    e.cmd(f"tp {e.j} 0.5 120 0.5 0 0")
    e.cmd("forceload add -32 -32 32 32")
    print(" ", e.como("function oldstories:teste/salao_campeao"))
    time.sleep(3)
    print(" ", e.cmd(f"execute as {e.j} positioned 0.5 121 11 rotated 180 0 run oldstories spawn oldstories:fallen_champion"))
    e.cmd("tag @e[type=oldstories:geo_rpg_mob] add foto_chefe")
    time.sleep(2)
    e.foto("0_salao", e.onde(CHEFE))
    bate = lambda n: e.como(f"damage {CHEFE} {n} minecraft:player_attack by {e.j}")
    e.cmd(f"execute as {e.j} at @s run tp @s 0.5 120 2.5 0 0")
    for i in range(4):
        bate(30)
        time.sleep(2)
    e.foto("1_fase1", e.onde(CHEFE))
    for fase in (2, 3):
        e.como(f"function oldstories:teste/campeao_fase{fase}")
        bate(30)
        time.sleep(8)
        e.foto(f"{fase}_fase{fase}", e.onde(CHEFE))
        time.sleep(6)
        e.foto(f"{fase}_fase{fase}b", e.onde(CHEFE))
    time.sleep(12)
    e.foto("4_antes_do_fim", e.onde(CHEFE))
    e.como("function oldstories:teste/campeao_fim")
    for _ in range(8):                          # a guarda e o Iai seguram: bate até ele cair
        bate(400)
        time.sleep(0.4)
    c = e.onde(CHEFE)
    if c:
        # de frente para ele, do lado do salão: ele pode ter caído de cara para a parede
        dx, dz = 0.5 - c[0], 0.5 - c[2]
        n = max(0.1, (dx * dx + dz * dz) ** 0.5)
        e.cmd(f"tp {e.j} {c[0] + dx / n * 3.2:.2f} {c[1] + 0.3:.2f} {c[2] + dz / n * 3.2:.2f}")
        for k in range(16):
            e.foto(f"5_fim_{k:02d}", (c[0], c[1] + 0.7, c[2]))
            time.sleep(0.6)


CENAS = {"campeao_fim": campeao_fim}


def rodar(nome: str) -> list[Path]:
    PASTA.mkdir(parents=True, exist_ok=True)
    for a in (*PASTA.glob("*.png"), PASTA / "sair", PASTA / "pedir.json"):
        a.unlink(missing_ok=True)
    s = ServidorLab()
    s.ligar()
    preparar_pastas()
    pedido = LAB / "corpo" / "pedido-cliente.json"
    pedido.parent.mkdir(parents=True, exist_ok=True)
    pedido.write_text(json.dumps({"foto": nome, "roteiros": []}), encoding="utf-8")
    proc = None
    try:
        with open(LAB / "cliente.log", "w", encoding="utf-8", errors="replace") as saida:
            proc = subprocess.Popen(_gradlew() + ["runLabClient", "--console=plain"], cwd=RAIZ, stdout=saida,
                                    stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL)
        jogador, fim = None, time.time() + 240
        while jogador is None and time.time() < fim:
            m = re.search(r"online:\s*(\S+)", s.cmd("list"))
            jogador = m.group(1).strip(",") if m else None
            time.sleep(1)
        if jogador is None:
            raise TimeoutError("o cliente não entrou; veja out/lab/cliente.log")
        time.sleep(6)
        e = Estudio(s, jogador)
        CENAS[nome](e)
        return [f for f in e.fotos if f.exists()]
    finally:
        (PASTA / "sair").write_text("", encoding="utf-8")
        if proc is not None:
            try:
                proc.wait(timeout=40)
            except subprocess.TimeoutExpired:
                subprocess.run(["taskkill", "/T", "/F", "/PID", str(proc.pid)], capture_output=True)
        s.desligar()
