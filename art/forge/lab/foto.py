"""O fotógrafo do laboratório: abre o cliente de verdade no servidor de laboratório, monta uma cena e tira fotos.

    python -m forge lab foto campeao_fim        a luta com as falas no chat, a derrota e a fita azul
    python -m forge lab foto camera_ombro       a câmera de ombro: a mira contra o olhar do servidor, paredes, andar

O servidor sem tela mede a luta, mas não vê: a fita que cai, a cor do chat, a barra do chefe. Aqui o Python monta a cena
por RCON e o cliente de laboratório (`PhotoRunner.java`) grava o quadro que o jogador vê em `out/lab/foto/`. Abre uma
janela do jogo por uns dois minutos, sem som. Cada cena é uma função que recebe o `Estudio`.
"""
from __future__ import annotations

import json
import math
import re
import subprocess
import time
from pathlib import Path

from .servidor import LAB, RAIZ, RUN_CLIENTE, ServidorLab, _gradlew, ambiente, matar_arvore, preparar_pastas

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

    def foto(self, nome: str, olhar: tuple | None = None, espera: float = 6.0, ticks: int = 0,
             **mais) -> None:
        """{ticks}: quantos esperar no jogo antes da foto. {mais}: os outros campos do pedido (camera, girar, teclas, clicar,
        medir; ver PhotoRunner.java)."""
        pedir = PASTA / "pedir.json"
        tmp = PASTA / "pedir.tmp"
        tmp.write_text(json.dumps({"nome": nome, **({"olhar": list(olhar)} if olhar else {}),
                                   "espera": ticks, **mais}),
                       encoding="utf-8")
        tmp.replace(pedir)
        fim = time.time() + espera
        while pedir.exists() and time.time() < fim:
            time.sleep(0.02)
        self.fotos.append(PASTA / f"{nome}.png")

    def medir(self, nome: str, **mais) -> dict:
        """Foto e medida: a câmera, os olhos e o olhar no cliente, e o olhar que o servidor tem."""
        self.foto(nome, medir=True, **mais)
        m = json.loads((PASTA / f"{nome}.json").read_text(encoding="utf-8"))
        time.sleep(0.15)
        m["servidor"] = [float(x) for x in re.findall(r"(-?\d+(?:\.\d+)?(?:E-?\d+)?)f",
                                                       self.cmd(f"data get entity {self.j} Rotation"))]
        return m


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


# --- A câmera de ombro (docs/CAMERA_OMBRO.md) ---

def _direcao(yaw: float, pitch: float) -> tuple[float, float, float]:
    y, p = math.radians(yaw), math.radians(pitch)
    return -math.sin(y) * math.cos(p), -math.sin(p), math.cos(y) * math.cos(p)


def _raio(de, d, caixa) -> float | None:
    """Distância até a caixa (x0, y0, z0, x1, y1, z1), ou None se o raio passa ao lado."""
    perto, longe = 0.0, 1e9
    for i in range(3):
        if abs(d[i]) < 1e-9:
            if not caixa[i] <= de[i] <= caixa[i + 3]:
                return None
            continue
        a, b = (caixa[i] - de[i]) / d[i], (caixa[i + 3] - de[i]) / d[i]
        perto, longe = max(perto, min(a, b)), min(longe, max(a, b))
    return perto if perto <= longe else None


def _graus(a: float, b: float) -> float:
    return abs((a - b + 180) % 360 - 180)


def camera_ombro(e: Estudio) -> None:
    """Zumbis parados a várias distâncias: com a mira neles, o olhar do servidor tem de acertá-los; depois paredes e andar."""
    falhas = []

    def confere(nome: str, certo: bool, conta: str) -> None:
        print(f"  {'ok   ' if certo else 'FALHA'} {nome}: {conta}", flush=True)
        if not certo:
            falhas.append(nome)

    def mirar(nome: str, ponto, **mais) -> dict:
        """Gira a câmera pelo mouse até a mira cair no ponto (a câmera anda com o giro: algumas passadas)."""
        m = e.medir(nome, camera="third_person_back", ticks=8, **mais)
        for _ in range(12):
            v = [ponto[i] - m["camera"][i] for i in range(3)]
            yaw = math.degrees(math.atan2(-v[0], v[2]))
            pitch = -math.degrees(math.atan2(v[1], math.hypot(v[0], v[2])))
            if _graus(yaw, m["camera_yaw"]) < 0.3 and abs(pitch - m["camera_pitch"]) < 0.3:
                break
            m = e.medir(nome, girar=[(yaw - m["camera_yaw"] + 180) % 360 - 180, pitch - m["camera_pitch"]], ticks=4)
        return m

    def zumbi(z: float, x: float = 0.5) -> tuple:
        e.cmd("tag @e[type=zombie] remove foto_alvo")        # o anterior ainda leva um segundo morrendo
        e.cmd("kill @e[type=zombie]")
        e.cmd(f"summon zombie {x} 121 {z} {{Tags:[\"foto_alvo\"],NoAI:1b,Silent:1b,PersistenceRequired:1b,Rotation:[180f,0f],"
              "ArmorItems:[{},{},{},{id:\"minecraft:leather_helmet\",count:1}]}")
        return x - 0.3, 121, z - 0.3, x + 0.3, 122.95, z + 0.3

    j = e.j
    e.cmd(f"gamemode survival {j}")
    for efeito in ("resistance infinite 255", "saturation infinite 5"):
        e.cmd(f"effect give {j} minecraft:{efeito} true")
    e.cmd("time set 6000")
    e.cmd("forceload add -32 -32 32 48")
    e.cmd("fill -20 120 -10 20 120 40 grass_block")
    e.cmd("fill -20 121 -10 20 128 40 air")
    e.cmd(f"clear {j}")
    e.cmd(f"tp {j} 0.5 121 0.5 0 0")
    e.cmd(f"item replace entity {j} weapon.mainhand with oldstories:ford_greatsword")   # sem requisito
    time.sleep(1.5)

    def ombro(lado: str) -> None:
        """Pela configuração, com o jogo aberto (ele relê o arquivo)."""
        arquivo = RUN_CLIENTE / "config" / "oldstories-camera-client.toml"
        texto = arquivo.read_text(encoding="utf-8")
        novo = re.sub(r'(?m)^ombro = "\w+"', f'ombro = "{lado}"', texto)
        if novo != texto:
            arquivo.write_text(novo, encoding="utf-8")
            time.sleep(2)

    ombro("DIREITO")

    for d in (1.2, 2.0, 3.0, 6.0, 12.0, 20.0):
        caixa = zumbi(0.5 + d)
        m = mirar(f"mira_{d:g}", (0.5, 122.2, 0.5 + d))
        yaw, pitch = m["servidor"]
        confere(f"mira a {d:g} blocos", _raio(m["olhos"], _direcao(yaw, pitch), caixa) is not None
                and _raio(m["camera"], _direcao(m["camera_yaw"], m["camera_pitch"]), caixa) is not None,
                f"câmera {m['camera_yaw']:.1f}, olhar no servidor {yaw:.1f}")

    # adiantar o tiro: a mira 0,6 ao lado de um mob a 8 blocos, com o fundo longe
    zumbi(8.5)
    m = mirar("foco", (-0.6, 122.2, 8.5))
    d = _direcao(*m["servidor"])
    x = m["olhos"][0] + d[0] * (8.5 - m["olhos"][2]) / d[2]
    confere("tiro ao lado do mob", abs(x + 0.6) < 0.25, f"passa a {abs(x + 0.6):.2f} bloco da mira na distância dele")

    # o golpe de verdade, com o mob fora da linha reta do corpo
    zumbi(2.8, 1.3)
    mirar("golpe", (1.3, 122.2, 2.8))
    for _ in range(3):                           # o golpe ainda pode errar no dado
        e.foto("golpe_1", clicar=["key.attack"], ticks=27)
        vida = e.cmd("data get entity @e[tag=foto_alvo,limit=1] Health").strip()
        if not vida.endswith("20.0f"):
            break
    confere("o golpe acerta o que está na mira", not vida.endswith("20.0f"), vida[-60:])

    # baú colado, com arma na mão: usa o que está debaixo da mira, não o que está na frente do corpo
    e.cmd("kill @e[type=zombie]")
    e.cmd(f"tp {j} 0.5 121 0.5 0 0")
    e.cmd("fill -2 121 2 2 122 2 stone_bricks")
    e.cmd("setblock -1 122 2 chest[facing=north]")
    time.sleep(0.4)
    m = mirar("bau", (-0.5, 122.4, 2.06))
    confere("baú debaixo da mira", m.get("bloco") == [-1, 122, 2], f"escolheu {m.get('bloco')}")
    e.cmd("fill -2 121 2 2 122 2 air")

    # montado, a câmera volta para trás do jogador
    e.cmd("summon minecart 0.5 121 0.5 {Tags:[\"foto_carro\"]}")
    e.cmd(f"ride {j} mount @e[tag=foto_carro,limit=1]")
    m = e.medir("montado", ticks=25)
    d = _direcao(m["camera_yaw"], 0)
    lado = (m["camera"][0] - m["olhos"][0]) * d[2] - (m["camera"][2] - m["olhos"][2]) * d[0]
    confere("montado, câmera no centro", abs(lado) < 0.1, f"{lado:.2f} bloco para o lado")
    e.cmd(f"ride {j} dismount")
    e.cmd("kill @e[tag=foto_carro]")
    e.cmd(f"tp {j} 0.5 121 0.5 0 0")
    time.sleep(0.5)

    # andar para a frente com a mira num mob perto (o olhar torto): o corpo segue a câmera
    zumbi(3.5, 1.5)
    antes = mirar("andar_0", (1.5, 122.2, 3.5))
    e.foto("andar_1", teclas=["key.back"], ticks=12)
    depois = e.medir("andar_2", teclas=[], ticks=1)
    rumo = math.degrees(math.atan2(depois["pes"][0] - antes["pes"][0], -(depois["pes"][2] - antes["pes"][2])))
    confere("andar segue a câmera", _graus(rumo, antes["camera_yaw"]) < 3,
            f"rumo {rumo:.1f}, câmera {antes['camera_yaw']:.1f}, olhar {antes['yaw']:.1f}")
    e.cmd("kill @e[type=zombie]")

    # paredes: nas costas, do lado, e o canto dos dois
    for nome, muros in (("costas", ["-3 121 -1 3 124 -1"]), ("lado", ["-1 121 -3 -1 124 3"]),
                        ("canto", ["-3 121 -1 3 124 -1", "-1 121 -3 -1 124 3"])):
        e.cmd("fill -20 121 -10 20 128 40 air")
        for muro in muros:
            e.cmd(f"fill {muro} stone_bricks")
        zumbi(4.5)
        e.cmd(f"tp {j} 0.32 121 0.32 0 0")
        time.sleep(0.5)
        m = mirar(f"parede_{nome}", (0.5, 122.2, 4.5))
        c = m["camera"]
        dentro = (c[2] < 0.0 if nome != "lado" else False) or (c[0] < 0.0 if nome != "costas" else False)
        confere(f"parede: {nome}", not dentro, f"câmera em {c[0]:.2f} {c[1]:.2f} {c[2]:.2f}")

    # os dois ombros e a quina que só a câmera vence
    e.cmd("fill -20 121 -10 20 128 40 air")
    e.cmd(f"tp {j} 0.5 121 0.5 0 0")
    zumbi(5.5)
    time.sleep(0.5)
    m = mirar("ombro_1", (0.5, 122.2, 5.5))
    ombro("ESQUERDO")
    n = e.medir("ombro_2", ticks=20)
    ombro("DIREITO")
    confere("direito e esquerdo", m["camera"][0] < 0.5 < n["camera"][0],     # olhando para o sul, a direita é o x menor
            f"x da câmera {m['camera'][0]:.2f} e {n['camera'][0]:.2f}")
    e.cmd("fill 0 121 2 4 123 2 stone_bricks")
    zumbi(9.5, -1.5)
    mirar("quina", (-1.5, 122.2, 9.5))
    print("  tudo certo" if not falhas else f"  {len(falhas)} falha(s): {', '.join(falhas)}")


CENAS = {"campeao_fim": campeao_fim, "camera_ombro": camera_ombro}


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
                                    stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, env=ambiente())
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
                matar_arvore(proc)
        s.desligar()
