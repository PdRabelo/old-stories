"""O fotógrafo do laboratório: abre o cliente de verdade no servidor de laboratório, monta uma cena e tira fotos.

    python -m forge lab foto campeao_fim        a luta com as falas no chat, a derrota e a fita azul
    python -m forge lab foto teclas_luta        as teclas de luta: skills, item rápido, usar, escudo
    python -m forge lab foto duas_skills        duas skills por tecla, as teclas que acendem e a barra na árvore
    python -m forge lab foto hud                a HUD de luta no Guerreiro: barra, vida baixa, tecla de usar, oficina
    python -m forge lab foto hud_mago           a HUD de luta no Mago: dez teclas, segurar, sem mana, janelas; e o chefe
    python -m forge lab foto estados            os estados no corpo do mob: atordoado, sangrando, armadura rachada, molhado...
    python -m forge lab foto cajados            os cajados na mão de quem joga: 1ª pessoa, costas, frente, conjurando
    python -m forge lab foto gestos             os gestos de conjurar com o cajado, em 1ª e 3ª pessoa
    python -m forge lab foto lugares            os papéis do inventário: pegar, equipar, colher, construir, oficina
    python -m forge lab foto pagina_teclas      a página das teclas: trocar a tecla, arrastar skills, as duas da mesma tecla
    python -m forge lab foto caderno            o caderno: a página do personagem, a mochila, os atributos e o baú, clicando de verdade
    python -m forge lab foto telas              skills, diário, ofícios, conversa, loja, cartaz, morte e mini-jogos da ferraria
    python -m forge lab foto ferraria           a oficina sem frases: cada passo do ciclo, a recusa, a espada pronta, a liga
    python -m forge lab foto refino             a bancada do ferreiro: a conversa, cada resultado, a quebra, o conserto (docs/REFINO.md)
    python -m forge lab foto sorteio            o equipamento sorteado: a ficha, a mochila, a luz no chão
    python -m forge lab foto tempera            a Têmpera de Corisco: a arma na bigorna e as três batidas do jogador
    python -m forge lab foto armadura           a armadura no corpo: todos os lados, golpe, 1ª pessoa, mochila, chão, bancada
    python -m forge lab foto conjuntos           os seis conjuntos de armadura: manequins, no corpo, na 1ª pessoa e na ficha
    python -m forge lab foto campeao_paga       o Campeão ajoelha e paga a XP e as moedas dele
    python -m forge lab foto conversa [--shaders]  a conversa: câmera, desfoque, gestos, dano, corredor, janelas (cópia do save ensaio)
    python -m forge lab foto camera_ombro       a câmera de ombro: a mira contra o olhar do servidor, paredes, andar

O servidor sem tela mede a luta, mas não vê: a fita que cai, a cor do chat, a barra do chefe. Aqui o Python monta a cena
por RCON e o cliente de laboratório (`PhotoRunner.java`) grava o quadro que o jogador vê em `out/lab/foto/`. Abre uma
janela do jogo por uns dois minutos, sem som. Cada cena é uma função que recebe o `Estudio`.
"""
from __future__ import annotations

import json
import math
import re
import shutil
import subprocess
import time
from contextlib import contextmanager
from pathlib import Path

from .servidor import LAB, RAIZ, RUN_CLIENTE, RUN_LAB, ServidorLab, _escreve_propriedades, _gradlew, ambiente, matar_arvore, preparar_pastas

PASTA = LAB / "foto"
CHEFE = "@e[tag=foto_chefe,limit=1]"
CAJADOS = ("gnarled_staff", "scorched_staff")


class Estudio:
    def __init__(self, s: ServidorLab, jogador: str):
        self.s, self.j, self.fotos = s, jogador, []

    def cmd(self, texto: str) -> str:
        return self.s.cmd(texto)

    def como(self, texto: str) -> str:
        """O comando na pele do jogador, no lugar dele."""
        return self.cmd(f"execute as {self.j} at {self.j} run {texto}")

    def itens(self) -> dict[int, str]:
        """Lugar -> item do jogador, no servidor (a mão esquerda é o -106 do save)."""
        fora, fundo, raso = {}, 0, ""
        texto = self.cmd(f"data get entity {self.j} Inventory")
        for c in texto[texto.index("["):]:
            if c == "}":
                fundo -= 1
                if fundo == 0:                       # fechou um item: só o que é dele, sem os componentes
                    s, i = re.search(r"Slot: (-?\d+)b", raso), re.search(r'id: "[a-z_]+:([a-z_0-9]+)"', raso)
                    fora[int(s.group(1))] = i.group(1)
                    raso = ""
            elif c == "{":
                fundo += 1
            elif fundo == 1:
                raso += c
        return fora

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


# --- As teclas de luta (docs/INTERFACE_COMBATE.md 3) ---

def teclas_luta(e: Estudio) -> None:
    """Aperta cada tecla pelo caminho do teclado e confere no cliente e no servidor: skill, item rápido, usar, escudo."""
    j, falhas = e.j, []
    K = "key.oldstories."

    def confere(nome: str, certo: bool, conta) -> None:
        print(f"  {'ok   ' if certo else 'FALHA'} {nome}: {conta}", flush=True)
        if not certo:
            falhas.append(nome)

    def aperta(nome: str, *teclas: str, ticks: int = 4, **mais) -> dict:
        return e.medir(nome, clicar=list(teclas), ticks=ticks, **mais)

    def casa(n: int) -> str:
        """O item da casa n (0 a 8) da hotbar, no servidor."""
        m = re.search(r'"([a-z_:0-9]+)"\s*$', e.cmd(f"data get entity {j} Inventory[{{Slot:{n}b}}].id"))
        return m.group(1).split(":")[1] if m else ""

    def na_mao() -> int:
        return int(re.search(r"(\d+)\s*$", e.cmd(f"data get entity {j} SelectedItemSlot")).group(1))

    def tem(efeito: str) -> bool:
        return efeito in e.cmd(f"data get entity {j} active_effects")

    e.cmd(f"gamemode survival {j}")
    e.cmd(f"effect give {j} minecraft:resistance infinite 255 true")
    e.cmd("time set 6000")
    e.cmd("forceload add -32 -32 32 48")
    e.cmd("fill -12 120 -10 12 120 20 grass_block")
    e.cmd("fill -12 121 -10 12 128 20 air")
    e.cmd(f"clear {j}")
    e.cmd(f"tp {j} 0.5 121 0.5 0 0")
    for c in ("class set oldstories:warrior", "setlevel 50", "skill reset", "skill learn oldstories:war_cry 5",
              "skill learn oldstories:crushing_blow 5", "skill learn oldstories:warrior_charge 3"):
        e.como(f"oldstories {c}")
    for n in range(1, 11):
        e.como(f"oldstories skill bar {n}")
    for n, s in ((2, "warrior_charge"), (4, "war_cry"), (9, "crushing_blow")):
        e.como(f"oldstories skill bar {n} oldstories:{s}")
    e.cmd(f"item replace entity {j} hotbar.0 with oldstories:ford_sword")
    e.cmd(f"item replace entity {j} hotbar.2 with bread 5")
    e.cmd(f'item replace entity {j} hotbar.1 with potion[potion_contents={{potion:"minecraft:healing"}}]')
    time.sleep(1)
    m = e.medir("1_pronto", camera="first_person", ticks=6)
    confere("pronto para lutar sem apertar nada", m["combate"], m["combate"])

    # o item rápido: um toque, sem segurar. As desistências vêm antes, porque a poção bebida recarrega por 20 s
    def bebendo(m: dict) -> bool:
        return m["usando"] == "main_hand" and m["casa"] == 1

    m = aperta("2_goles", K + "quick_1", ticks=10)
    confere("Z leva a poção à mão e bebe", bebendo(m) and na_mao() == 1, (m["usando"], m["casa"]))
    m = aperta("2_esquiva", K + "dodge", ticks=5)
    confere("esquivar larga a poção sem gastar", m["usando"] == "" and na_mao() == 0 and casa(1) == "potion", (m["casa"], casa(1)))
    time.sleep(1)
    antes = aperta("3_goles", K + "quick_1", ticks=10)
    m = aperta("3_skill", K + "skill_4", ticks=26)                              # o Brado leva 20 para sair, e só então recarrega
    confere("skill no meio do gole: sai, e a poção fica", bebendo(antes) and m["recargas"][3] > 0 and na_mao() == 0
            and casa(1) == "potion", (antes["usando"], m["recargas"][3], casa(1)))
    time.sleep(1.5)
    e.foto("4_golpe", clicar=["key.attack"], ticks=1)
    antes = aperta("4_fila", K + "quick_1", ticks=1)
    m = e.medir("4_goles", ticks=14)
    confere("Z no meio de um golpe espera o fim dele", antes["usando"] == "" and bebendo(m), (antes["usando"], m["usando"]))
    m = e.medir("4_bebeu", ticks=36)
    confere("bebeu e a arma voltou", m["usando"] == "" and m["casa"] == 0 and na_mao() == 0 and casa(1) == ""
            and "glass_bottle" in e.cmd(f"data get entity {j} Inventory") and tem("oldstories:mending"), (m["casa"], casa(1), tem("oldstories:mending")))

    # as teclas divididas com o jogo
    confere("Q não largou a arma", casa(0) == "ford_sword", casa(0))
    m = aperta("5_e", K + "skill_5", ticks=4)
    confere("E não abre o inventário", m["tela"] == "", m["tela"])
    m = aperta("5_seis", "key.hotbar.6", ticks=4)
    confere("6 não troca a mão", m["casa"] == 0, m["casa"])
    m = aperta("5_vazia", K + "quick_4", ticks=4)
    confere("lugar rápido vazio não faz nada", m["usando"] == "" and m["casa"] == 0, m["casa"])
    m = aperta("5_i", K + "backpack", ticks=4)
    confere("B abre a mochila", m["tela"] == "BagScreen", m["tela"])
    e.foto("5_fecha", fechar=True, ticks=2)

    # o botão lateral, que nem todo mouse tem, e o direito
    m = aperta("6_lateral", K + "skill_2_side", ticks=6)
    confere("botão lateral solta a skill 2", m["recargas"][1] > 0, m["recargas"][1])
    time.sleep(1.5)
    e.cmd(f"tp {j} 0.5 121 0.5 0 0")
    e.cmd("setblock 0 122 2 chest[facing=north]")
    time.sleep(0.6)
    m = aperta("7_direito", K + "skill_9", ticks=22, olhar=[0.5, 122.4, 2.06])
    confere("botão direito solta a skill 9, e não abre o baú", m["recargas"][8] > 0 and m["tela"] == "", (m["recargas"][8], m["tela"]))
    time.sleep(1.5)
    m = aperta("7_usar", K + "use", ticks=8, olhar=[0.5, 122.4, 2.06])
    confere("F abre o baú", m["tela"] == "BagScreen" and "bau_0" in m["caderno"], m["tela"])
    e.foto("7_fecha", fechar=True, ticks=2)
    e.cmd("setblock 0 122 2 air")
    e.cmd(f"item replace entity {j} weapon.offhand with oldstories:ford_shield")
    time.sleep(1)
    antes = e.medir("8_antes", ticks=1)
    m = aperta("8_escudo", K + "skill_9", ticks=6, teclas=["key.use"])
    confere("com escudo, o botão direito é o escudo", m["usando"] == "off_hand" and m["recargas"][8] <= antes["recargas"][8],
            (m["usando"], antes["recargas"][8], m["recargas"][8]))
    e.foto("8_solta", teclas=[], ticks=3)
    m = aperta("8_usar", K + "use", ticks=2, olhar=[0.5, 120.5, 2.5])
    confere("F no chão não levanta o escudo", m["usando"] == "", m["usando"])

    # construindo, as teclas são as do Minecraft
    m = aperta("9_construir", K + "toggle_combat", ticks=6)
    confere("H passa a construir", not m["combate"], m["combate"])
    m = aperta("9_dois", "key.hotbar.3", ticks=4)
    confere("construindo, 3 troca a mão", m["casa"] == 2 and m["recargas"][2] == 0, m["casa"])
    m = aperta("9_inventario", "key.inventory", ticks=4)
    confere("construindo, E abre a mochila", m["tela"] == "BagScreen", m["tela"])
    e.foto("9_fecha", fechar=True, ticks=2)
    aperta("9_larga", "key.drop", ticks=6)
    confere("construindo, Q larga o item", "count: 4" in e.cmd(f"data get entity {j} Inventory[{{Slot:2b}}]"), casa(2))
    print("  tudo certo" if not falhas else f"  {len(falhas)} falha(s): {', '.join(falhas)}")


# --- Os lugares do inventário (docs/INTERFACE_COMBATE.md 5.1) ---

def lugares(e: Estudio) -> None:
    """Cada lugar com o seu papel: o que se pega vai para onde é dele, equipar troca, a ferramenta vai à mão sozinha ao colher, a
    oficina e a construção emprestam a hotbar e devolvem."""
    j, falhas = e.j, []
    K = "key.oldstories."
    EQUIPAR, ARRUMAR = 0, 1

    def confere(nome: str, certo: bool, conta) -> None:
        print(f"  {'ok   ' if certo else 'FALHA'} {nome}: {conta}", flush=True)
        if not certo:
            falhas.append(nome)

    def tudo() -> dict[int, str]:
        return e.itens()

    def na_mao() -> int:
        return int(re.search(r"(\d+)\s*$", e.cmd(f"data get entity {j} SelectedItemSlot")).group(1))

    def dar(*itens: str) -> dict[int, str]:
        for i in itens:
            e.cmd(f"give {j} {i}")
        time.sleep(0.2)
        return tudo()

    def pede(nome: str, acao: int, lugar: int = 0) -> dict[int, str]:
        e.foto(nome, mochila=[acao, lugar], ticks=5)
        return tudo()

    def onde_esta(item: str) -> list[int]:
        return sorted(k for k, v in tudo().items() if v == item)

    e.cmd("kill @e[type=item]")                                                 # o que outra cena largou no chão
    e.cmd(f"gamemode survival {j}")
    e.cmd(f"effect give {j} minecraft:resistance infinite 255 true")
    e.cmd("time set 6000")
    e.cmd("forceload add -32 -32 32 48")
    e.cmd("fill -12 120 -10 12 120 20 grass_block")
    e.cmd("fill -12 121 -10 12 128 20 air")
    e.cmd(f"clear {j}")
    e.cmd(f"tp {j} 0.5 121 0.5 0 0")
    e.como("oldstories class set oldstories:warrior")
    e.como("oldstories setlevel 50")
    e.como("oldstories attribute strength 3")                                   # o que a maça de ferro pede
    e.cmd(f"clear {j}")
    m = e.medir("0_entrou", camera="first_person", ticks=10)
    confere("entra pronto para lutar", m["combate"] and m["casa"] == 0, (m["combate"], m["casa"]))

    # pegar
    t = dar("oldstories:ford_sword", "oldstories:iron_mace", "bread 3", "cooked_beef 2", "oldstories:harvest_pick", "dirt 10", "iron_helmet")
    confere("a arma vai à mão vazia, e a segunda para a mochila", t.get(0) == "ford_sword" and t.get(9) == "iron_mace", t)
    confere("a comida vai ao cinto vazio; a outra, para a mochila", t.get(1) == "bread" and t.get(10) == "cooked_beef", t)
    confere("a ferramenta vai para as ferramentas", t.get(5) == "harvest_pick", t.get(5))
    confere("o resto vai para a mochila", t.get(11) == "dirt" and t.get(12) == "iron_helmet", t)
    e.cmd(f"item replace entity {j} hotbar.3 with cobblestone 5")
    e.cmd(f"item replace entity {j} hotbar.7 with diamond 2")
    time.sleep(1.4)
    t = tudo()
    confere("o que cai num lugar que não é dele volta para a mochila", 3 not in t and 7 not in t and onde_esta("cobblestone")[0] >= 9
            and onde_esta("diamond")[0] >= 9, t)

    # equipar
    t = pede("1_equipa", EQUIPAR, 9)
    confere("equipar a maça troca com a espada", t.get(0) == "iron_mace" and t.get(9) == "ford_sword", (t.get(0), t.get(9)))
    t = pede("1_elmo", EQUIPAR, 12)
    confere("o elmo vai para a cabeça", t.get(103) == "iron_helmet" and 12 not in t, t.get(103))
    t = pede("1_cinto", EQUIPAR, 10)
    confere("a carne vai para o cinto", t.get(2) == "cooked_beef" and 10 not in t, t.get(2))
    dar("oldstories:ford_shield", "oldstories:ford_greatsword")
    t = pede("1_escudo", EQUIPAR, onde_esta("ford_shield")[0])
    confere("o escudo vai para a mão esquerda", t.get(-106) == "ford_shield", t.get(-106))
    t = pede("1_espadao", EQUIPAR, onde_esta("ford_greatsword")[0])
    confere("a arma de duas mãos manda o escudo para a mochila", t.get(0) == "ford_greatsword" and -106 not in t and onde_esta("ford_shield")[0] >= 9, t)
    t = pede("1_escudo2", EQUIPAR, onde_esta("ford_shield")[0])
    confere("e o escudo manda a arma de duas mãos", t.get(-106) == "ford_shield" and 0 not in t and onde_esta("ford_greatsword")[0] >= 9, t)
    pede("1_espada", EQUIPAR, onde_esta("ford_sword")[0])
    t = pede("1_tira", EQUIPAR, 2)
    confere("tirar do cinto volta para a mochila", 2 not in t and onde_esta("cooked_beef")[0] >= 9, t.get(2))
    pede("1_arruma", ARRUMAR)
    t = tudo()
    ordem = [t[k] for k in sorted(t) if 9 <= k < 36]
    confere("arrumar: armas, escudo, comida, materiais", ordem[:3] == ["ford_greatsword", "iron_mace", "cooked_beef"]
            and sorted(t.keys() & set(range(9, 36))) == list(range(9, 9 + len(ordem))), ordem)

    # mochila cheia: nada no chão, e o que sobrou volta
    e.cmd(f"clear {j} cobblestone")
    e.cmd(f"clear {j} diamond")
    antes = tudo()
    for n in range(9, 36):
        if n not in antes:
            e.cmd(f"item replace entity {j} inventory.{n - 9} with stick 64")
    e.cmd(f"item replace entity {j} hotbar.3 with emerald 7")
    time.sleep(1.4)
    chao = e.cmd("execute if entity @e[type=item]")
    confere("mochila cheia: o que não cabe não cai no chão", 3 not in tudo() and not onde_esta("emerald") and "passed" not in chao, (tudo().get(3), chao[:60]))
    e.cmd(f"clear {j} stick 64")
    time.sleep(1.4)
    confere("abriu espaço: volta", len(onde_esta("emerald")) == 1, onde_esta("emerald"))
    e.cmd(f"clear {j} stick")
    e.cmd(f"clear {j} emerald")

    # colher
    e.como("oldstories profession learn oldstories:mining")
    e.cmd("setblock 0 121 2 oldstories:iron_outcrop")
    time.sleep(0.5)
    pedra = [0.5, 121.4, 2.5]
    e.foto("2_mira", olhar=pedra, ticks=4)           # o jogo só sabe o que está na mira no quadro seguinte
    m = e.medir("2_colhendo", clicar=[K + "use"], olhar=pedra, ticks=20)
    confere("colher põe a picareta na mão", m["casa"] == 5 and na_mao() == 5, (m["casa"], na_mao()))
    m = e.medir("2_colheu", ticks=60)
    confere("colheu, e a arma voltou", m["casa"] == 0 and na_mao() == 0 and tudo().get(0) == "ford_sword"
            and "passed" not in e.cmd("execute if block 0 121 2 oldstories:iron_outcrop"), (m["casa"], tudo()))
    e.cmd("setblock 0 121 2 air")
    e.cmd("setblock 0 121 2 oldstories:iron_outcrop")
    time.sleep(0.5)
    a = e.medir("2_de_novo", clicar=[K + "use"], olhar=pedra, ticks=16)
    m = e.medir("2_golpe", clicar=["key.attack"], ticks=3)
    confere("atacar no meio da coleta: a arma volta na hora", a["casa"] == 5 and m["casa"] == 0 and na_mao() == 0, (a["casa"], m["casa"]))
    e.cmd("setblock 0 121 2 air")
    e.cmd(f"item replace entity {j} hotbar.5 with air")
    e.cmd(f"item replace entity {j} inventory.20 with oldstories:harvest_pick")
    e.cmd("setblock 0 121 2 oldstories:iron_outcrop")
    time.sleep(0.8)
    m = e.medir("2_da_mochila", clicar=[K + "use"], olhar=pedra, ticks=20)
    confere("a picareta da mochila também serve", m["casa"] == 5 and tudo().get(5) == "harvest_pick", (m["casa"], tudo().get(5)))
    e.medir("2_fim", ticks=60)
    e.cmd("setblock 0 121 2 air")

    # sentar com a arma na mão
    e.cmd("setblock 0 121 2 oldstories:bar_stool")
    time.sleep(0.4)
    e.foto("3_sentar", clicar=[K + "use"], olhar=pedra, ticks=8)
    monta = e.cmd(f"execute as {j} on vehicle run data get entity @s Pos")
    confere("senta com a arma na mão", "has the following" in monta, monta[:70])
    e.cmd(f"ride {j} dismount")
    e.cmd("setblock 0 121 2 air")
    e.cmd(f"tp {j} 0.5 121 0.5 0 0")

    # a loja não compra o que está em uso
    dar("oldstories:ford_sword")
    e.como("oldstories shop open oldstories:ferreiro")
    m = e.medir("4_loja", ticks=8)
    e.foto("4_fecha", fechar=True, ticks=2)

    # construir
    antes = tudo()
    m = e.medir("5_construir", clicar=[K + "toggle_combat"], ticks=8)
    t = tudo()
    confere("H: construção, com os blocos na hotbar", not m["combate"] and t.get(1) == "dirt" and t.get(0) == "ford_sword", t)
    m = e.medir("5_volta", clicar=[K + "toggle_combat"], ticks=8)
    confere("H de novo: tudo volta para o lugar", m["combate"] and tudo() == antes, (tudo(), antes))
    e.cmd(f"gamemode adventure {j}")
    m = e.medir("5_criativo_0", ticks=6)
    e.cmd(f"gamemode creative {j}")
    m = e.medir("5_criativo", ticks=6)
    confere("no criativo, mãos livres", not m["combate"], m["combate"])
    e.cmd(f"gamemode survival {j}")
    m = e.medir("5_sobrevivencia", ticks=6)
    confere("de volta ao jogo, pronto para lutar", m["combate"] and tudo() == antes, m["combate"])

    # a oficina empresta a hotbar
    e.como("oldstories profession learn oldstories:smithing")
    dar("oldstories:smith_tongs", "oldstories:smith_hammer", "charcoal 8")
    antes = tudo()
    confere("tenaz e martelo vão para as ferramentas", {antes.get(6), antes.get(7)} == {"smith_tongs", "smith_hammer"}, antes)
    time.sleep(6)                                    # fora de combate
    e.cmd("setblock 0 121 2 oldstories:forge_hearth")
    m = e.medir("6_oficina", ticks=24)
    t = tudo()
    confere("perto do braseiro entra na oficina: tenaz, martelo e carvão na hotbar", not m["combate"] and t.get(0) == "smith_tongs"
            and t.get(1) == "smith_hammer" and t.get(3) == "charcoal", t)
    m = e.medir("6_saiu", clicar=[K + "workshop"], ticks=10)
    confere("G sai: tudo volta para o lugar", m["combate"] and tudo() == antes and m["casa"] == 0, tudo())
    e.cmd("setblock 0 121 2 air")

    # morrer
    e.cmd("gamerule keepInventory true")
    e.cmd(f"effect clear {j}")
    e.cmd(f"kill {j}")
    time.sleep(1)
    e.foto("7_renasce", renascer=True, ticks=20)
    m = e.medir("7_renasceu", ticks=20)
    confere("renasce pronto para lutar", m["combate"] and tudo().get(0) == "ford_sword", (m["combate"], tudo().get(0)))
    print("  tudo certo" if not falhas else f"  {len(falhas)} falha(s): {', '.join(falhas)}")


# --- O caderno (docs/INTERFACE_COMBATE.md 5) ---

def caderno(e: Estudio) -> None:
    """A página do personagem do jeito que se usa: arrastar, clicar, o botão direito, as teclas, girar o corpo, gastar pontos, o baú."""
    j, falhas = e.j, []
    K = "key.oldstories."
    ESQ, DIR = 0, 1
    m: dict = {}

    def confere(nome: str, certo: bool, conta) -> None:
        print(f"  {'ok   ' if certo else 'FALHA'} {nome}: {conta}", flush=True)
        if not certo:
            falhas.append(nome)

    def mede(nome: str, **mais) -> dict:
        nonlocal m
        m = e.medir(nome, **{"ticks": 4, **mais})
        return m

    def ponto(nome: str) -> list[float]:
        return m["caderno"][nome]

    def clica(foto: str, nome: str, botao: int = 0, **mais) -> dict:
        return mede(foto, clique=[*ponto(nome), botao], **mais)

    def arrasta(foto: str, de: str, para: str, **mais) -> dict:
        return mede(foto, arrastar=[*ponto(de), *ponto(para)], **mais)

    def tudo() -> dict[int, str]:
        return e.itens()

    e.cmd(f"gamemode survival {j}")
    e.cmd("time set 6000")
    e.cmd("gamerule announceAdvancements false")
    e.cmd("forceload add -32 -32 32 48")
    e.cmd("fill -12 120 -10 12 120 20 grass_block")
    e.cmd("fill -12 121 -10 12 128 20 air")
    e.cmd(f"tp {j} 0.5 121 0.5 0 0")
    e.como("oldstories class set oldstories:warrior")
    e.como("oldstories setlevel 32")
    e.como("oldstories attribute strength 3")                                   # o que o machado de ferro pede
    e.cmd(f"clear {j}")
    for item in ("oldstories:ford_sword", "oldstories:iron_war_axe", "oldstories:ford_shield", "oldstories:ford_greatsword", "bread 12", "potion[potion_contents={potion:healing}]",
                 "cooked_beef 5", "oldstories:harvest_pick", "iron_helmet", "iron_chestplate", "iron_ingot 34", "oldstories:veil_dust 18", "dirt 40", "oldstories:scorched_staff"):
        e.cmd(f"give {j} {item}")
    time.sleep(0.3)
    t = tudo()
    onde = lambda i: next((k for k, v in tudo().items() if v == i), None)

    # a página, nas duas escalas
    mede("0_janela", janela=[1856, 1010], camera="first_person", fechar=True, clicar=[K + "backpack"], ticks=10)
    mede("0_fecha", fechar=True)
    mede("1_personagem", clicar=[K + "notebook"], ticks=10)
    confere("Tab abre o caderno na última página, a mochila", m["tela"] == "BagScreen" and "lugar_9" in m["caderno"], m["tela"])
    mede("1_machado", mouse=ponto(f"lugar_{onde('iron_war_axe')}"), ticks=4)
    mede("1_espadao", mouse=ponto(f"lugar_{onde('ford_greatsword')}"), ticks=4)
    mede("1_pocao", mouse=ponto(f"lugar_{onde('potion')}"), ticks=4)

    # clicar e arrastar
    a = onde("iron_war_axe")
    arrasta("2_na_mao", f"lugar_{a}", "lugar_0")
    t = tudo()
    confere("arrastar o machado para a mão troca com a espada", t.get(0) == "iron_war_axe" and t.get(a) == "ford_sword", (t.get(0), t.get(a)))
    clica("2_escudo", f"lugar_{onde('ford_shield')}", DIR)
    confere("botão direito põe o escudo", tudo().get(-106) == "ford_shield", tudo().get(-106))
    clica("2_elmo", f"lugar_{onde('iron_helmet')}", DIR)
    arrasta("2_peito", f"lugar_{onde('iron_chestplate')}", "corpo", ticks=6)
    t = tudo()
    confere("elmo no direito, peitoral solto em cima do corpo", t.get(103) == "iron_helmet" and t.get(102) == "iron_chestplate", (t.get(103), t.get(102)))
    d = onde("dirt")
    arrasta("2_terra", f"lugar_{d}", "lugar_1")
    confere("terra não entra no cinto", tudo().get(d) == "dirt" and m["caderno"]["no_mouse"] == "", (tudo().get(d), m["caderno"]["no_mouse"]))
    clica("2_pega", f"lugar_{d}")
    confere("um clique pega", "dirt" in m["caderno"]["no_mouse"], m["caderno"]["no_mouse"])
    clica("2_solta", "lugar_35")
    confere("outro clique solta", m["caderno"]["no_mouse"] == "" and tudo().get(35) == "dirt", tudo().get(35))
    clica("2_divide", "lugar_35", DIR)
    confere("o direito num material pega metade", "dirt" in m["caderno"]["no_mouse"] and tudo().get(35) == "dirt", m["caderno"]["no_mouse"])
    clica("2_larga", "fora")
    confere("soltar fora do caderno joga no chão", m["caderno"]["no_mouse"] == "" and "passed" in e.cmd("execute if entity @e[type=item]"), m["caderno"]["no_mouse"])
    p = onde("potion")
    mede("2_mira_pocao", mouse=ponto(f"lugar_{p}"))
    mede("2_tecla", mouse=ponto(f"lugar_{p}"), tecla_tela=90)
    confere("Z em cima da poção põe no lugar do Z", tudo().get(1) == "potion", tudo().get(1))
    clica("2_arruma", "arruma")
    mochila = [v for k, v in sorted(tudo().items()) if 9 <= k < 36]
    confere("arrumar põe o equipamento na frente", mochila[:1] == ["ford_greatsword"] or mochila[0] in ("ford_sword", "ford_greatsword", "scorched_staff"), mochila)
    clica("3_filtro", "filtro_gear", mouse=ponto("fora"))
    clica("3_tudo", "filtro_all")

    # o corpo gira
    x, y = ponto("corpo")
    mede("3_gira", arrastar=[x, y, x + 60, y], ticks=8)
    clica("3_duas_maos", f"lugar_{onde('ford_greatsword')}", DIR)
    confere("o espadão ocupa as duas mãos", tudo().get(0) == "ford_greatsword" and -106 not in tudo(), (tudo().get(0), tudo().get(-106)))
    mede("3_espadao", mouse=ponto("fora"))

    # atributos
    clica("4_atributos", "vira", ticks=16)
    forca = lambda: re.search(r"strength: (\d+)", e.cmd(f"data get entity {j}"))
    f0 = forca()
    for n in range(3):
        clica(f"4_mais_{n}", "mais_strength", ticks=3)
    f1 = forca()
    confere("três cliques no + de Força", f0 and f1 and int(f1.group(1)) == int(f0.group(1)) + 3, (f0 and f0.group(1), f1 and f1.group(1)))
    for qual, n in (("strength", 20), ("vitality", 14), ("agility", 9), ("dexterity", 11), ("luck", 5)):       # segurar o + repete
        mede(f"4_segura_{qual}", arrastar=[*ponto(f"mais_{qual}"), *ponto(f"mais_{qual}")], segurar=True, ticks=n * 2)
        clica(f"4_solta_{qual}", "fora", ticks=2)
    f2 = forca()
    confere("segurar o + continua gastando", f1 and f2 and int(f2.group(1)) > int(f1.group(1)) + 3, f2 and f2.group(1))
    mede("4_agilidade", mouse=ponto("mais_agility"), ticks=14)
    clica("4_volta", "vira")

    # as fitas e as teclas
    clica("5_teclas", "fita_teclas", ticks=6)
    confere("a fita das teclas abre a página delas", m["tela"] == "KeysScreen", m["tela"])
    clica("5_skills", "fita_skills", ticks=6)
    confere("a fita das skills abre a árvore", m["tela"] == "SkillsScreen", m["tela"])
    mede("5_fecha", fechar=True)
    mede("5_tab", clicar=[K + "notebook"], ticks=6)
    confere("Tab volta na última página", m["tela"] == "SkillsScreen", m["tela"])
    mede("5_mochila", tecla_tela=66, ticks=6)
    confere("B leva para a mochila", m["tela"] == "BagScreen", m["tela"])
    mede("5_sai", tecla_tela=66, ticks=4)
    confere("B de novo fecha", m["tela"] == "", m["tela"])

    # o baú
    e.cmd("setblock 0 121 2 chest[facing=north]{Items:[{Slot:0b,id:'minecraft:diamond',count:3},{Slot:4b,id:'oldstories:iron_mace',count:1},{Slot:26b,id:'minecraft:bread',count:4}]}")
    time.sleep(0.4)
    e.foto("6_mira", olhar=[0.5, 121.4, 2.06], ticks=4)
    mede("6_bau", clicar=[K + "use"], olhar=[0.5, 121.4, 2.06], ticks=10)
    confere("F abre o baú no caderno", m["tela"] == "BagScreen" and "bau_26" in m["caderno"], m["tela"])
    clica("6_pega", "bau_0", DIR)
    confere("o direito pega do baú", onde("diamond") is not None and onde("diamond") >= 9, onde("diamond"))
    clica("6_guarda", f"lugar_{onde('diamond')}", DIR)
    confere("e guarda nele", onde("diamond") is None and "diamond" in e.cmd("data get block 0 121 2 Items"), onde("diamond"))
    clica("6_tudo", "pega_tudo")
    confere("pegar tudo esvazia o baú", onde("diamond") is not None and onde("iron_mace") is not None and "diamond" not in e.cmd("data get block 0 121 2"), (onde("diamond"), onde("iron_mace")))
    mede("6_fecha", tecla_tela=256)
    confere("Esc fecha", m["tela"] == "", m["tela"])
    e.cmd("setblock 0 121 2 air")

    # a janela menor: a folha em escala 1
    mede("7_janela", janela=[1280, 720], ticks=6)
    mede("7_menor", clicar=[K + "backpack"], ticks=8)
    mede("7_fim", janela=[854, 480], ticks=6)
    mede("7_fecha", fechar=True)
    print("  tudo certo" if not falhas else f"  {len(falhas)} falha(s): {', '.join(falhas)}")


# --- A página das teclas (docs/INTERFACE_COMBATE.md 3) ---

def pagina_teclas(e: Estudio) -> None:
    """Trocar a tecla, pôr, trocar e tirar skills arrastando, e os botões laterais; no mago (dez teclas) e no guerreiro (nove e a
    esquiva)."""
    j, falhas = e.j, []
    K, ESQ, DIR = "key.oldstories.", 0, 1
    m: dict = {}

    def confere(nome: str, certo: bool, conta) -> None:
        print(f"  {'ok   ' if certo else 'FALHA'} {nome}: {conta}", flush=True)
        if not certo:
            falhas.append(nome)

    def mede(nome: str, **mais) -> dict:
        nonlocal m
        m = e.medir(nome, **{"ticks": 5, **mais})
        return m

    ponto = lambda nome: m["caderno"][nome]
    clica = lambda foto, nome, botao=0, **mais: mede(foto, clique=[*ponto(nome), botao], **mais)
    arrasta = lambda foto, de, para, **mais: mede(foto, arrastar=[*ponto(de), *ponto(para)], **{"ticks": 10, **mais})
    tecla = lambda nome: m["teclas"][K + nome]

    e.cmd(f"gamemode survival {j}")
    e.cmd("time set 6000")
    e.cmd("gamerule announceAdvancements false")
    e.cmd("forceload add -32 -32 32 48")
    e.cmd("fill -12 120 -10 12 120 20 grass_block")
    e.cmd("fill -12 121 -10 12 128 20 air")
    e.cmd(f"clear {j}")
    e.cmd(f"tp {j} 0.5 121 0.5 0 0")
    e.como("oldstories setlevel 50")
    e.como("oldstories class set oldstories:mage")
    e.como("oldstories skill reset")
    e.como("oldstories skill points add 200")
    aprende = ("arcane_bolt", "fireball", "wind_blade", "whirlwind", "water_bubble", "stone_lance", "tremor", "arcane_blast", "ley_line",
               "rune_swarm")
    for s, n in zip(aprende, (5, 1, 5, 1, 3, 5, 1, 1, 1, 1)):
        e.como(f"oldstories skill learn oldstories:{s} {n}")
    for n in range(1, 11):
        e.como(f"oldstories skill bar {n}")
    for n, s in ((1, "arcane_bolt"), (4, "water_bubble"), (5, "fireball"), (6, "arcane_blast"), (7, "stone_lance"), (9, "wind_blade")):
        e.como(f"oldstories skill bar {n} oldstories:{s}")
    e.como("oldstories skill second 5 oldstories:whirlwind")
    for item in ("oldstories:scorched_staff", "bread 6", "potion[potion_contents={potion:healing}]"):
        e.cmd(f"give {j} {item}")

    mede("0_janela", janela=[1856, 1010], camera="first_person", ticks=20)
    mede("1_abre", clicar=[K + "backpack"], ticks=12)
    clica("1_teclas", "fita_teclas", ticks=10)
    confere("a fita abre a página das teclas", m["tela"] == "KeysScreen" and "tecla_9" in m["caderno"], m["tela"])
    clica("1_escolhe_e", "tecla_4")
    confere("clicar na tecla escolhe", m["caderno"]["escolhida"] == K + "skill_5", m["caderno"]["escolhida"])

    # arrastar
    E, Q, ALT = 4, 3, 9
    arrasta("2_alt", "skill_rune_swarm", "tecla_9")
    confere("arrastar da lista para o Alt", m["barra"][ALT] == "rune_swarm", m["barra"])
    arrasta("2_par", "skill_tremor", "tecla_3")
    confere("numa tecla com uma skill, entra de segunda", m["barra"][Q + 10] == "tremor" and m["barra"][Q] == "water_bubble", m["barra"])
    e.foto("2_no_ar", arrastar=[*ponto("tecla_8"), *ponto("tecla_6")], segurar=True, ticks=4)
    clica("2_solta", "tecla_3")
    arrasta("2_troca", "par_3", "par_13")
    confere("arrastar uma em cima da outra troca as duas", m["barra"][Q] == "tremor" and m["barra"][Q + 10] == "water_bubble", m["barra"])
    clica("2_tira", "tecla_3", DIR, ticks=8)
    confere("o direito numa tecla com duas tira a segunda", m["barra"][Q] == "tremor" and m["barra"][Q + 10] == "", m["barra"])
    arrasta("2_fora", "tecla_6", "fora")
    confere("largar fora tira da tecla", m["barra"][6] == "", m["barra"])

    # trocar a tecla
    f0, r0 = tecla("skill_8"), tecla("skill_6")
    clica("3_espera", f"letra_{K}skill_8")
    confere("clicar na letra espera a tecla nova", m["caderno"]["espera"] == K + "skill_8", m["caderno"]["espera"])
    mede("3_andar", tecla_tela=87)
    confere("W não: é de andar", m["caderno"]["espera"] == K + "skill_8" and tecla("skill_8") == f0, tecla("skill_8"))
    mede("3_troca", tecla_tela=82)
    confere("R já era da 6: as duas trocam", tecla("skill_8") == r0 and tecla("skill_6") == f0, (tecla("skill_8"), tecla("skill_6")))
    clica("3_espera2", f"letra_{K}skill_8")
    mede("3_fora", tecla_tela=71)
    confere("G fica fora do desenho e aparece embaixo", tecla("skill_8") == "key.keyboard.g", tecla("skill_8"))
    clica("3_espera3", f"letra_{K}skill_8")
    mede("3_desiste", tecla_tela=256)
    confere("Esc desiste sem fechar", m["tela"] == "KeysScreen" and tecla("skill_8") == "key.keyboard.g" and not m["caderno"]["espera"], m["tela"])
    clica("3_laterais", "laterais")
    confere("sem botões laterais", tecla("skill_2_side") == "key.keyboard.unknown", tecla("skill_2_side"))
    clica("3_restaura", "restaura")
    confere("restaurar devolve tudo", tecla("skill_8") == f0 and tecla("skill_6") == r0 and tecla("skill_2_side") != "key.keyboard.unknown"
            and tecla("workshop") == "key.keyboard.g", (tecla("skill_8"), tecla("skill_6"), tecla("skill_2_side"), tecla("workshop")))
    mede("3_fecha", tecla_tela=256)
    confere("Esc fecha", m["tela"] == "", m["tela"])

    # o Alt solta a décima
    e.cmd("lab encher")
    m = mede("4_alt", clicar=[K + "skill_10"], ticks=12)
    confere("o Alt do mago solta a skill dele", m["recargas"][ALT] > 0, m["recargas"][ALT])

    # o guerreiro: nove, e o Alt é a esquiva
    e.como("oldstories class set oldstories:warrior")
    e.como("oldstories skill points add 60")
    for s in ("warrior_charge", "crushing_blow", "war_cry"):
        e.como(f"oldstories skill learn oldstories:{s} 1")
    mede("5_abre", clicar=[K + "backpack"], ticks=14)
    clica("5_teclas", "fita_teclas", ticks=10)
    confere("no guerreiro o Alt não é lugar de skill", "tecla_9" not in m["caderno"] and "tecla_0" in m["caderno"], m["tela"])
    mede("5_menor", janela=[1280, 720], ticks=8)
    mede("5_fim", janela=[854, 480], ticks=6)
    mede("5_fecha", fechar=True)
    print("  tudo certo" if not falhas else f"  {len(falhas)} falha(s): {', '.join(falhas)}")


# --- Duas skills por tecla e as teclas que acendem (docs/INTERFACE_COMBATE.md 3.2) ---

ESTADOS = {"Queimando": "burning", "Molhado": "wet", "No ar": "airborne", "Desequilibrado": "unbalanced", "Atordoado": "stunned"}


def _tracos_escritos(arvore: str) -> dict[str, tuple[set, set]]:
    """O que os textos de combinação da árvore (escritos à mão) dizem que cada skill deixa e aproveita."""
    dados = json.loads((RAIZ / "src/main/resources/data/oldstories/oldstories/skill_tree" / f"{arvore}.json").read_text(encoding="utf-8"))
    fora = {}
    for no in dados["nodes"]:
        deixa, usa = set(), set()
        for frase in no.get("combos", []):
            antes = frase.split(":")[0]
            quais = {e for nome, e in ESTADOS.items() if nome in antes}
            (deixa if "eixa " in antes else usa).update(quais)
        fora[no["skill"]] = (deixa, usa)
    return fora


def duas_skills(e: Estudio) -> None:
    """O mago com três pares: a troca da tecla, o acender com o estado do alvo, a tela da árvore; e a leitura automática das skills
    contra os textos da árvore."""
    j, falhas = e.j, []
    K = "key.oldstories."
    ALVO = "@e[tag=alvo,limit=1]"
    frente, longe = [0.5, 121.1, 5.4], [0.5, 140.0, -30.0]                       # nos pés: a Bola de Fogo mira o chão

    def confere(nome: str, certo: bool, conta) -> None:
        print(f"  {'ok   ' if certo else 'FALHA'} {nome}: {conta}", flush=True)
        if not certo:
            falhas.append(nome)

    def mede(nome: str, *teclas: str, ticks: int = 3, **mais) -> dict:
        return e.medir(nome, clicar=[K + t for t in teclas], ticks=ticks, olhar=mais.pop("olhar", frente), **mais)

    def acesas(m: dict) -> dict:
        """Lugar aceso -> estado."""
        return {m["mostra"][k]: s for k, s in enumerate(m["acesas"]) if s}

    def alvo() -> None:
        e.cmd("kill @e[tag=alvo]")
        e.cmd('summon husk 0.5 121 5.5 {Tags:["alvo"],NoAI:1b,Silent:1b,PersistenceRequired:1b,Health:1000f,'
              'attributes:[{id:"minecraft:generic.max_health",base:1000}]}')

    def estado(nome: str | None) -> None:
        for s in ESTADOS.values():
            e.cmd(f"effect clear {ALVO} oldstories:{s}")
        if nome:
            e.cmd(f"effect give {ALVO} oldstories:{nome} 30 0 true")

    e.cmd(f"gamemode survival {j}")
    e.cmd(f"effect give {j} minecraft:resistance infinite 255 true")
    e.cmd("time set 6000")
    e.cmd("forceload add -32 -32 32 48")
    e.cmd("fill -12 120 -10 12 120 20 grass_block")
    e.cmd("fill -12 121 -10 12 128 20 air")
    e.cmd(f"clear {j}")
    e.cmd(f"tp {j} 0.5 121 0.5 0 0")
    e.como("oldstories setlevel 50")

    # a leitura do JSON das skills bate com o que a árvore diz
    for classe, arvore in (("warrior", "warrior"), ("mage", "mage")):
        e.como(f"oldstories class set oldstories:{classe}")
        e.como("oldstories skill reset")                                        # a cena anterior pode ter deixado ranks, e o marco muda a skill
        lido = {}
        for m in re.finditer(r"  ([^\n]*?) \d+/\d+[^\n]*? · deixa \[([^\]]*)\] · aproveita \[([^\]]*)\]", e.como("oldstories skill tree")):
            lista = lambda t: {x.split("=")[0] for x in t.split(", ") if x}
            lido[m.group(1)] = (lista(m.group(2)), lista(m.group(3)))
        for skill, escrito in _tracos_escritos(arvore).items():
            d = json.loads((RAIZ / "src/main/resources/data/oldstories/oldstories/skill" / f"{skill.split(':')[1]}.json")
                           .read_text(encoding="utf-8"))
            if "passive" not in d:
                confere(f"{d['name']} deixa e aproveita o que a árvore diz", lido.get(d["name"]) == escrito, lido.get(d["name"]))

    e.como("oldstories skill reset")
    e.como("oldstories skill points add 200")                                   # os do nível contam desde a escolha da classe
    for s, n in (("arcane_bolt", 5), ("fireball", 1), ("wind_blade", 5), ("whirlwind", 1), ("water_bubble", 3), ("stone_lance", 5),
                 ("tremor", 1), ("arcane_blast", 1), ("ley_line", 1), ("rune_swarm", 1)):
        e.como(f"oldstories skill learn oldstories:{s} {n}")
    for n in range(1, 11):
        e.como(f"oldstories skill bar {n}")
    for n, s in ((1, "arcane_bolt"), (4, "water_bubble"), (5, "fireball"), (6, "arcane_blast"), (7, "stone_lance"), (8, "rune_swarm"),
                 (9, "wind_blade")):
        e.como(f"oldstories skill bar {n} oldstories:{s}")
    for n, s in ((1, "ley_line"), (4, "tremor"), (5, "whirlwind")):
        e.como(f"oldstories skill second {n} oldstories:{s}")
    alvo()
    e.cmd("lab encher")

    Q, E, UM, DIR = 3, 4, 0, 8
    dois = lambda tecla: tecla + 10
    quer = ["arcane_bolt", "", "", "water_bubble", "fireball", "arcane_blast", "stone_lance", "rune_swarm", "wind_blade", "",
            "ley_line", "", "", "tremor", "whirlwind", "", "", "", "", ""]
    fim = time.time() + 20                                                      # o cliente acabou de entrar e ainda está recebendo
    while (m := mede("0_barra", ticks=5, camera="first_person"))["barra"] != quer:
        if time.time() > fim:
            raise SystemExit(f"a barra não montou: {m['barra']}; {e.como('oldstories skill tree')}")
    e.cmd("lab encher")
    m = mede("1_pronto", ticks=10)
    confere("tudo pronto: cada tecla mostra a primeira, nada aceso", m["mostra"] == list(range(10)) and not acesas(m), (m["mostra"], acesas(m)))

    estado("burning")
    time.sleep(0.4)
    m = mede("2_queimando")
    confere("queimando: acende a Lâmina de Vento, e o E continua na Bola de Fogo", acesas(m) == {DIR: "burning"}, acesas(m))
    m = mede("2_longe", olhar=longe)
    confere("sem ninguém na mira nem acertado, apaga", not acesas(m), acesas(m))
    estado(None)

    m = mede("3_bola", "skill_5", ticks=4)
    confere("conjurando a Bola de Fogo, o E já mostra o Redemoinho", m["mostra"][E] == dois(E), m["mostra"][E])
    m = mede("3_acertou", ticks=26)
    confere("a Bola acertou: E (Redemoinho) e a Lâmina acesas", acesas(m) == {dois(E): "burning", DIR: "burning"}, acesas(m))
    m = mede("3_longe", olhar=longe)
    confere("sem ninguém na mira, vale o último acertado", dois(E) in acesas(m), acesas(m))
    m = mede("3_redemoinho", "skill_5", ticks=16)
    confere("o segundo toque no E solta o Redemoinho", m["recargas"][dois(E)] > 0 and m["recargas"][E] > 0, m["recargas"][E::10])
    confere("usada a segunda, o E volta a mostrar a primeira", m["mostra"][E] == E, m["mostra"][E])
    e.cmd("lab encher")

    alvo()
    time.sleep(0.5)
    estado("airborne")
    time.sleep(0.4)
    m = mede("4_no_ar")
    confere("no ar: acendem a Lança e o Enxame, e o Q continua na Bolha", acesas(m) == {6: "airborne", 7: "airborne"}, acesas(m))
    estado("stunned")
    time.sleep(0.4)
    m = mede("4_atordoado")
    confere("atordoado: só o arremate acende", acesas(m) == {7: "stunned"}, acesas(m))
    estado(None)
    time.sleep(0.4)
    m = mede("5_bolha", "skill_4", ticks=24)
    confere("a Bolha prendeu: o Q mostra o Tremor aceso", m["mostra"][Q] == dois(Q) and acesas(m).get(dois(Q)) == "airborne", (m["mostra"][Q], acesas(m)))
    m = mede("5_tremor", "skill_4", ticks=30)
    confere("o segundo toque no Q solta o Tremor", m["recargas"][dois(Q)] > 0, m["recargas"][Q::10])

    # cargas: a primeira ainda tem uma, e a tecla espera 3 s na segunda
    e.cmd("lab encher")
    time.sleep(1)
    m = mede("6_projetil", "skill_1", ticks=6)
    confere("gastou uma carga: o 1 fica na segunda", m["recargas"][UM] == 0 and m["mostra"][UM] == dois(UM), (m["recargas"][UM], m["mostra"][UM]))
    m = mede("6_depois", ticks=70)
    confere("3 s sem usar: volta para a primeira", m["mostra"][UM] == UM, m["mostra"][UM])

    # segurar a tecla não gasta as duas (com mana para a segunda, senão não prova nada)
    e.cmd("lab encher")
    m = mede("7_segura", "skill_1", ticks=8, teclas=[K + "skill_1"], sem_foto=True)
    m = mede("7_segurando", "skill_1", ticks=8, sem_foto=True)
    confere("segurar não solta a segunda", m["mostra"][UM] == dois(UM) and m["recargas"][dois(UM)] == 0, (m["mostra"][UM], m["recargas"][UM::10]))
    m = mede("7_solta", ticks=3, teclas=[], sem_foto=True)
    e.cmd("lab esvaziar")
    m = mede("7_sem_mana", "skill_1", ticks=4, sem_foto=True)
    confere("sem mana, o toque não tira a segunda da tecla", m["mostra"][UM] == dois(UM), m["mostra"][UM])
    e.cmd("lab encher")
    m = mede("7_segunda", "skill_1", ticks=26, sem_foto=True)
    confere("o aperto novo solta a segunda", m["recargas"][dois(UM)] > 0, m["recargas"][UM::10])
    confere("os pares ficam no save", re.search(r'bar_second: \["oldstories:ley_line"', e.cmd(f"data get entity {j}")) is not None, "bar_second")

    # a tela
    m = e.medir("8_arvore", clicar=[K + "skills"], ticks=8)
    confere("K abre a árvore", m["tela"] == "SkillsScreen", m["tela"])
    onde = m["caderno"]
    lugar = lambda p: onde[f"tecla_{p}"]
    e.foto("9_segunda", mouse=lugar(dois(E)), ticks=4)
    e.foto("9_arrastando", arrastar=[*lugar(DIR), *lugar(dois(E))], segurar=True, ticks=4)
    m = e.medir("9_trocou", arrastar=[*lugar(DIR), *lugar(dois(E))], ticks=12)
    confere("arrastar troca as duas de lugar", m["barra"][dois(E)] == "wind_blade" and m["barra"][DIR] == "whirlwind", (m["barra"][dois(E)], m["barra"][DIR]))
    e.foto("9_fecha", fechar=True, ticks=2)
    e.cmd("kill @e[tag=alvo]")
    print("  tudo certo" if not falhas else f"  {len(falhas)} falha(s): {', '.join(falhas)}")


class _Hud:
    """O pátio e as ferramentas das cenas da HUD de luta."""
    K = "key.oldstories."
    ALVO = "@e[tag=alvo,limit=1]"
    POCAO = 'potion[potion_contents={potion:"minecraft:healing"}]'
    FRENTE, LONGE = [0.5, 121.9, 5.4], [0.5, 124.0, -30.0]

    def __init__(self, e: Estudio):
        self.e, self.j, self.falhas = e, e.j, []
        for c in (f"gamemode survival {e.j}", "time set 6000", "gamerule announceAdvancements false", "gamerule doMobSpawning false",
                  "gamerule doMobLoot false", "forceload add -32 -32 32 48", "fill -14 119 -14 14 120 20 stone_bricks",
                  "fill -14 121 -14 14 130 20 air", "kill @e[type=!player]", f"effect clear {e.j}", f"tp {e.j} 0.5 121 0.5 0 0"):
            e.cmd(c)

    def confere(self, nome: str, certo: bool, conta) -> None:
        print(f"  {'ok   ' if certo else 'FALHA'} {nome}: {conta}", flush=True)
        if not certo:
            self.falhas.append(nome)

    def mede(self, nome: str, *teclas: str, ticks: int = 4, **mais) -> dict:
        return self.e.medir(nome, clicar=[self.K + t for t in teclas], ticks=ticks, olhar=mais.pop("olhar", self.FRENTE), **mais)

    def numero(self, comando: str) -> float:
        return float(re.findall(r"-?\d+(?:\.\d+)?", self.e.como(comando))[-1])

    def vida(self, parte: float) -> None:
        """Deixa a vida nesta parte da cheia, sem matar: a defesa e os estados cortam o dano, então são vários golpes."""
        cheia = self.numero("attribute @s minecraft:generic.max_health get")
        for _ in range(8):
            agora = self.numero("data get entity @s Health")
            if agora <= cheia * (parte + 0.02):
                break
            self.e.cmd(f"damage {self.j} {agora - cheia * parte:.1f} minecraft:generic")
            time.sleep(0.55)                                                    # o tempo em que o jogo não aceita outro golpe
        agora = self.numero("data get entity @s Health")
        self.confere(f"vida em {parte:.0%}", 0 < agora <= cheia * (parte + 0.06), f"{agora:.0f} de {cheia:.0f}")

    def classe(self, nome: str, ordem: str, primeira: dict, segunda: dict, itens: tuple) -> None:
        """{ordem}: as skills a aprender, com a exigida antes de quem exige."""
        e = self.e
        e.cmd(f"clear {self.j}")
        for c in (f"class set oldstories:{nome}", "setlevel 50", "skill reset", "skill points add 200"):
            e.como(f"oldstories {c}")
        e.como("oldstories attribute " + ("intelligence" if nome == "mage" else "strength") + " 13")     # sem o atributo, a arma sai da mão
        faltou = [s for s in ordem.split() if "5" not in e.como(f"oldstories skill learn oldstories:{s} 5")]
        self.confere(f"{nome}: aprendeu as skills", not faltou, faltou or "todas")
        for n in range(1, 11):
            e.como(f"oldstories skill bar {n}")
            e.como(f"oldstories skill second {n}")
        for n, s in primeira.items():
            e.como(f"oldstories skill bar {n} oldstories:{s}")
        for n, s in segunda.items():
            e.como(f"oldstories skill second {n} oldstories:{s}")
        for lugar, item in itens:
            e.cmd(f"item replace entity {self.j} {lugar} with {item}")
        e.cmd("lab encher")
        e.cmd(f"effect give {self.j} minecraft:instant_health 1 12 true")

    def alvo(self) -> None:
        self.e.cmd("kill @e[tag=alvo]")
        self.e.cmd('summon husk 0.5 121 5.5 {Tags:["alvo"],NoAI:1b,Silent:1b,PersistenceRequired:1b,Health:1000f,'
                   'attributes:[{id:"minecraft:generic.max_health",base:1000}]}')

    def fim(self) -> None:
        print("  tudo certo" if not self.falhas else f"  {len(self.falhas)} falha(s): {', '.join(self.falhas)}")


def hud(e: Estudio) -> None:
    """A HUD de luta no metal (T5), no Guerreiro: a barra, a recarga, o alvo aberto, a vida baixa, a poção, a tecla de usar, a construção
    e a oficina."""
    h = _Hud(e)
    j, mede, confere = h.j, h.mede, h.confere
    h.classe("warrior", "endurance sturdiness hot_blood mastery_sword mastery_shield war_cry crushing_blow warrior_charge blood_strike hurl "
             "plow hungry_blade crushing_leap last_breath unshakable",
             {1: "war_cry", 2: "hungry_blade", 3: "last_breath", 4: "hurl", 5: "crushing_blow", 6: "blood_strike", 7: "unshakable"},
             {4: "crushing_leap", 5: "warrior_charge", 6: "plow"},
             (("weapon.offhand", "oldstories:ford_shield"), ("hotbar.0", "oldstories:ford_sword"), ("hotbar.1", h.POCAO), ("hotbar.2", "bread 5")))
    h.alvo()
    m = mede("0_guerreiro", ticks=30, camera="first_person", janela=[1920, 1080])
    confere("nove casas, nada aceso, nada brilhando", m["combate"] and not any(m["acesas"]) and len(m["brilho"]) == 9, m["brilho"])
    mede("1_conjurando", "skill_1", ticks=8)
    m = mede("1_brado", ticks=16)
    confere("o Brado foi para a recarga", m["recargas"][0] > 0, m["recargas"][0])
    m = mede("1_golpe", "skill_5", ticks=22)
    confere("o Golpe Esmagador também", m["recargas"][4] > 0, m["recargas"][4])
    m = mede("2_voltou", ticks=4, brilhar=200, espera=14)                       # espera até 200 ticks por um brilho
    confere("a recarga acabou: a tecla brilha", m["brilho"][4], m["brilho"])
    m = mede("2_apagou", ticks=16)
    confere("o brilho passa", not m["brilho"][4], m["brilho"])
    e.cmd(f"effect give {h.ALVO} oldstories:unbalanced 30 0 true")
    time.sleep(0.4)
    m = mede("2_aberto", "skill_2", ticks=12)
    confere("alvo aberto: os arremates acendem", m["acesas"][4:6] == ["unbalanced"] * 2, m["acesas"])
    for ef in ("mending 20", "muddy 12", "last_breath 30"):
        e.cmd(f"effect give {j} oldstories:{ef} 0 false")
    e.cmd(f"effect give {j} minecraft:slowness 25 0 false")
    h.vida(0.3)
    mede("3_vida_baixa", ticks=3)
    h.vida(0.12)
    mede("3_vida_no_fim", ticks=6)
    m = mede("4_bebendo", "quick_1", ticks=16)
    confere("a poção vai à mão", m["usando"] == "main_hand", m["usando"])
    mede("4_bebeu", ticks=30)
    e.cmd(f"effect give {j} minecraft:instant_health 1 12 true")
    e.cmd(f"effect give {j} minecraft:resistance infinite 255 true")
    e.cmd("say Uma linha no chat para ver onde ele cai na tela")
    e.cmd(f'title {j} actionbar {{"text":"Um recado do jogo acima das barras","color":"red"}}')
    mede("4_recado", ticks=10)

    # --- A tecla de usar
    e.cmd("kill @e[type=!player]")
    for verbo, bloco in (("open", "chest"), ("open", "oak_door[half=lower]"), ("harvest", "oldstories:field_herb[stage=3]"),
                         ("", "stone"), ("use", "lever[face=floor]")):
        e.cmd(f"setblock 0 121 2 {bloco}")
        nome = bloco.split("[")[0].split(":")[-1]
        m = mede(f"5_{nome}", olhar=[0.5, 121.1 if bloco.startswith(("lever", "oldstories")) else 121.5, 2.5], ticks=5)
        confere(f"mira em {nome}: {verbo or 'nada'}", m["usar"] == verbo, m["usar"])
        e.cmd("setblock 0 121 2 air")
    e.como("oldstories npc spawn oldstories:guard_captain")
    e.cmd("tp @e[type=oldstories:npc] 0.5 121 3.4 180 0")
    time.sleep(0.6)
    m = mede("5_npc", olhar=[0.5, 122.4, 3.4], ticks=6)
    confere("mira num NPC: falar", m["usar"] == "talk", m["usar"])
    e.cmd("kill @e[type=!player]")

    # --- Construir e oficina: a mesma placa com os nove lugares da mão
    m = mede("6_construir", "toggle_combat", ticks=8, olhar=h.LONGE)
    confere("construindo, a barra é a da mão", not m["combate"], m["combate"])
    mede("6_voltou", "toggle_combat", ticks=6, olhar=h.LONGE)
    e.como("oldstories profession learn oldstories:smithing")
    for item in ("oldstories:smith_tongs", "oldstories:smith_hammer", "charcoal 8"):
        e.cmd(f"give {j} {item}")
    time.sleep(6)                                                               # fora de combate
    e.cmd(f"tp {j} 0.5 121 -0.6")
    e.cmd("setblock 0 121 2 oldstories:forge_hearth")
    time.sleep(0.6)                                                             # o recuo chega ao cliente antes de ele mirar
    m = mede("6_oficina", ticks=24, olhar=[0.5, 121.5, 2.5])
    confere("na oficina também, e a mira diz usar", not m["combate"] and m["usar"] == "use", (m["combate"], m["usar"]))
    e.cmd("setblock 0 121 2 air")
    mede("6_saiu", ticks=30, olhar=h.LONGE)
    h.fim()


def hud_mago(e: Estudio) -> None:
    """A HUD de luta no Mago, com dez casas: conjurar, segurar, o escudo, sem mana; as janelas pequenas; e o chefe no salão dele."""
    h = _Hud(e)
    j, mede, confere = h.j, h.mede, h.confere
    h.classe("mage", "mana_flow concentration arcane_bolt arcane_barrier arcane_blast ley_line stone_lance fireball water_bubble wind_blade "
             "arcane_blink rune_swarm tremor whirlwind",
             {1: "arcane_bolt", 2: "arcane_barrier", 3: "ley_line", 4: "water_bubble", 5: "fireball", 6: "arcane_blast", 7: "stone_lance",
              8: "rune_swarm", 9: "wind_blade", 10: "arcane_blink"}, {4: "tremor", 5: "whirlwind"},
             (("hotbar.0", "oldstories:scorched_staff"), ("hotbar.1", h.POCAO)))
    h.alvo()
    m = mede("8_mago", ticks=20, camera="first_person", janela=[1920, 1080])
    confere("dez casas", len(m["brilho"]) == 10, len(m["brilho"]))
    for w, a in ((1366, 768), (854, 480), (1920, 1009), (2560, 1440)):
        mede(f"9_{w}", ticks=12, janela=[w, a])
    time.sleep(6)                                                               # o chat das preparações some
    mede("8_barreira", "skill_2", ticks=12, janela=[1920, 1080])
    mede("8_projetil", "skill_1", ticks=14)
    mede("8_conjurando", "skill_5", ticks=6)
    mede("8_queimando", ticks=30)
    mede("8_segurando", "skill_7", ticks=10, teclas=[h.K + "skill_7"])
    mede("8_segurou", ticks=22)
    mede("8_soltou", ticks=4, teclas=[])
    e.cmd("lab esvaziar")
    mede("8_sem_mana", ticks=4)
    e.cmd("lab encher")
    e.cmd("fill -3 121 -3 3 125 3 glass")
    e.cmd("fill -2 121 -2 2 125 2 water")
    mede("9_agua", ticks=60, janela=[1280, 720])
    e.cmd("fill -3 121 -3 3 125 3 air")

    # --- O chefe
    e.cmd("kill @e[type=!player]")
    e.cmd(f"effect give {j} minecraft:resistance infinite 255 true")
    e.cmd(f"effect give {j} minecraft:night_vision infinite 0 true")
    e.como("function oldstories:teste/salao_campeao")
    e.cmd(f"execute as {j} positioned 0.5 122 11 rotated 180 0 run oldstories spawn oldstories:fallen_champion")
    e.cmd("tag @e[type=oldstories:geo_rpg_mob] add foto_chefe")
    time.sleep(1)
    confere("o Campeão está no salão", e.onde(CHEFE) is not None, e.onde(CHEFE))
    e.como(f"damage {CHEFE} 30 minecraft:player_attack by {j}")
    e.foto("7_chefe_acorda", e.onde(CHEFE), ticks=16, janela=[1920, 1080])
    time.sleep(4)
    for _ in range(3):
        e.como(f"damage {CHEFE} 700 minecraft:player_attack by {j}")
        time.sleep(0.6)
    e.foto("7_chefe", e.onde(CHEFE), ticks=2)
    e.como("function oldstories:teste/campeao_fase2")
    e.como(f"damage {CHEFE} 30 minecraft:player_attack by {j}")
    e.cmd(f"tp {j} 0.5 121 -10")
    for k in range(5):
        e.foto(f"7_chefe_fase2{'abcde'[k]}", e.onde(CHEFE), ticks=2)
        time.sleep(0.9)
    h.fim()


def estados(e: Estudio) -> None:
    """Os estados no corpo do alvo: cada um se lê no mob, sem ícone em cima. Só a Armadura rachada tem o dela, solto."""
    h = _Hud(e)
    h.classe("warrior", "endurance sturdiness hot_blood mastery_sword mastery_shield war_cry crushing_blow", {1: "war_cry", 5: "crushing_blow"}, {}, ())
    time.sleep(8)                                                               # de mão vazia, e com o chat das preparações já sumido

    def fila(nome: str, mob: str, quais: tuple, z: float, passo: float, olhar: list, **mais) -> None:
        for c in ("tp @e[type=!player] 0 -80 0", "kill @e[type=!player]"):      # longe, para a fumaça da morte não sair na foto
            e.cmd(c)
        for i, estado in enumerate(quais):
            x = 0.5 + ((len(quais) - 1) / 2 - i) * passo                        # da esquerda para a direita na tela
            if mob == "husk":
                e.cmd(f'summon husk {x} 121 {z} {{Tags:["novo"],NoAI:1b,Silent:1b,PersistenceRequired:1b,Rotation:[180f,0f]}}')
            else:
                e.cmd(f"execute as {h.j} positioned {x} 121 {z} rotated 180 0 run oldstories spawn oldstories:{mob}")
                e.cmd("tag @e[type=oldstories:geo_rpg_mob,tag=!velho] add novo")
                e.cmd("data merge entity @e[tag=novo,limit=1] {NoAI:1b,Silent:1b,Rotation:[180f,0f]}")
            for um in estado.split("+"):
                h.confere(f"{mob}: {um}", "Applied" in (r := e.cmd(f"effect give @e[tag=novo,limit=1] oldstories:{um} 60 0 true")), r.strip()[:70])
            e.cmd("tag @e[tag=novo] add velho")
            e.cmd("tag @e[tag=novo] remove novo")
        time.sleep(2.5)                                                         # a fumaça de quem nasce passa
        for k in "ab":                                                          # dois instantes: o tornadinho gira, a gota cai
            h.mede(f"{nome}_{k}", olhar=olhar, ticks=9, **mais)

    fila("1_armas", "husk", ("stunned", "bleeding", "armor_crack", "stunned+bleeding+armor_crack"), 4.6, 1.7, [0.5, 122.5, 4.6],
         camera="first_person", janela=[1920, 1080])
    fila("2_antigos", "husk", ("wet", "muddy", "burning", "cracked", "unbalanced", "taunted"), 6.0, 1.7, [0.5, 122.3, 6.0])
    fila("3_lobo", "wolf", ("stunned", "bleeding", "armor_crack"), 5.0, 2.6, [0.5, 121.9, 5.0])
    fila("4_gargula", "tower_gargoyle", ("stunned", "bleeding", "armor_crack"), 7.5, 3.6, [0.5, 122.6, 7.5])
    fila("5_longe", "husk", ("stunned", "bleeding", "armor_crack", "wet"), 13.0, 2.4, [0.5, 122.2, 13.0])
    e.cmd("time set 18000")
    fila("6_noite", "husk", ("stunned", "bleeding", "armor_crack"), 4.6, 1.8, [0.5, 122.4, 4.6])
    h.fim()


def cajados(e: Estudio) -> None:
    """Os cajados na mão de quem joga (sobrevivência): 1ª pessoa, de costas e de frente, parado e conjurando; e sem o requisito."""
    h = _Hud(e)
    j, confere = h.j, h.confere
    h.classe("mage", "arcane_bolt arcane_barrier", {1: "arcane_bolt", 2: "arcane_barrier"}, {}, ())
    time.sleep(6)                                                               # o chat das preparações some
    m = h.mede("0_vazia", ticks=10, olhar=h.LONGE, camera="first_person", janela=[1280, 720])
    confere("pronto para lutar, como quem joga", m["combate"], m["combate"])
    for n, cajado in enumerate(CAJADOS, 1):
        e.cmd(f"clear {j}")
        e.cmd(f"give {j} oldstories:{cajado}")
        time.sleep(1.2)
        confere(f"{cajado} foi para a mão", e.itens().get(0) == cajado, e.itens())
        h.mede(f"{n}_{cajado}_1a", ticks=14, olhar=[0.5, 122.4, 9.0], camera="first_person")
        h.mede(f"{n}_{cajado}_1a_conjura", "skill_1", ticks=5, olhar=[0.5, 122.4, 9.0])
        h.mede(f"{n}_{cajado}_costas", ticks=24, olhar=[0.5, 122.4, 9.0], camera="third_person_back")
        h.mede(f"{n}_{cajado}_frente", ticks=8, olhar=[0.5, 122.4, 9.0], camera="third_person_front")
    # do criativo para a sobrevivência, com o cajado numa casa qualquer da barra
    e.cmd(f"gamemode creative {j}")
    time.sleep(0.6)
    e.cmd(f"clear {j}")
    e.cmd(f"item replace entity {j} hotbar.3 with oldstories:{CAJADOS[0]}")
    h.mede("8_criativo", ticks=10, olhar=[0.5, 122.4, 9.0], camera="first_person")
    e.cmd(f"gamemode survival {j}")
    time.sleep(1.2)
    confere("ao voltar do criativo, o cajado vai para a mão", e.itens().get(0) == CAJADOS[0], e.itens())
    h.mede("8_voltou_1a", ticks=14, olhar=[0.5, 122.4, 9.0])
    h.mede("8_voltou_costas", ticks=10, olhar=[0.5, 122.4, 9.0], camera="third_person_back")
    # o mesmo, já com outra arma na casa 1: vale a arma que estava escolhida
    e.cmd(f"gamemode creative {j}")
    time.sleep(0.6)
    e.cmd(f"clear {j}")
    e.cmd(f"item replace entity {j} hotbar.0 with oldstories:ford_sword")
    e.cmd(f"item replace entity {j} hotbar.3 with oldstories:{CAJADOS[0]}")
    e.medir("8_escolhido", ticks=10, olhar=[0.5, 122.4, 9.0], camera="first_person", clicar=["key.hotbar.4"])
    e.cmd(f"gamemode survival {j}")
    time.sleep(1.2)
    confere("com outra arma na casa 1, fica na mão o cajado escolhido", e.itens().get(0) == CAJADOS[0], e.itens())
    h.mede("8_escolhido_voltou", ticks=14, olhar=[0.5, 122.4, 9.0])
    # sem o requisito (atributos zerados): a arma sai da mão para a mochila, o elmo também, e nenhum dos dois volta
    e.cmd(f"clear {j}")
    e.cmd(f"give {j} oldstories:{CAJADOS[1]}")
    time.sleep(1.2)
    confere("com o atributo, o cajado de INT 10 fica na mão", e.itens().get(0) == CAJADOS[1], e.itens())
    e.como("oldstories attribute intelligence 1")
    h.mede("9_sem_requisito_1a", ticks=30, olhar=[0.5, 122.4, 9.0], camera="first_person")
    tem = e.itens()
    confere("zerou os atributos: o cajado vai para a mochila", 0 not in tem and CAJADOS[1] in tem.values(), tem)
    e.cmd(f"clear {j}")
    e.cmd(f"give {j} oldstories:{CAJADOS[1]}")
    time.sleep(1.2)
    tem = e.itens()
    confere("pegou sem o atributo: não vai para a mão", 0 not in tem and CAJADOS[1] in tem.values(), tem)
    e.cmd(f"item replace entity {j} hotbar.0 with oldstories:{CAJADOS[1]}")
    h.mede("9_posto_a_forca", "skill_1", ticks=30, olhar=[0.5, 122.4, 9.0])
    confere("posto à força na mão, sai", 0 not in e.itens(), e.itens())
    h.fim()


#: estilo -> (skill, ticks de conjuração): os gestos de golpes/staff.py
GESTOS = {"thrust": ("arcane_bolt", 0), "swing": ("wind_blade", 0), "lob": ("fireball", 15), "raise": ("whirlwind", 10),
          "slam": ("tremor", 20), "ward": ("arcane_barrier", 0), "lance": ("stone_lance", 20)}


def gestos(e: Estudio) -> None:
    """Os gestos de conjurar com o cajado, em 1ª e 3ª pessoa: no meio da conjuração, na saída e na volta."""
    h = _Hud(e)
    h.classe("mage", "mana_flow concentration arcane_bolt arcane_barrier stone_lance fireball water_bubble wind_blade tremor whirlwind", {n: s for n, (s, _) in enumerate(GESTOS.values(), 1)}, {}, (("hotbar.0", f"oldstories:{CAJADOS[0]}"),))
    e.cmd("time set 6000")
    time.sleep(6)
    h.mede("0", ticks=10, olhar=h.LONGE, camera="first_person", janela=[960, 540])
    fotos = {}
    for camera in ("first_person", "third_person_back", "third_person_front"):
        e.cmd(f"item replace entity {h.j} hotbar.0 with oldstories:{CAJADOS[camera != 'first_person']}")
        for n, (estilo, (_, conjura)) in enumerate(GESTOS.items(), 1):
            e.cmd("lab descansar")
            e.cmd(f"tp {h.j} 0.5 121 0.5 0 0")
            nome = f"{estilo}_{camera.split('_')[-1]}"
            olhar = [0.5, 122.2, 12.0]
            h.mede(f"{nome}_a", f"skill_{n}", ticks=max(2, conjura * 2 // 3), olhar=olhar, camera=camera)
            fotos[nome] = [f"{nome}_a"]
            for letra, t in (("b", conjura - conjura * 2 // 3 - 2 if conjura else 2), ("c", 2)):
                e.foto(f"{nome}_{letra}", ticks=max(1, t))
                fotos[nome].append(f"{nome}_{letra}")
            time.sleep(0.6)
    # olhando para baixo e para cima, em 1ª pessoa: o corpo não acompanha a cabeça
    for nome, y in (("baixo", 119.0), ("cima", 127.0)):
        e.cmd("lab descansar")
        h.mede(f"olhar_{nome}", "skill_1", ticks=3, olhar=[0.5, y, 5.0], camera="first_person")
        time.sleep(0.8)
    _folha(fotos, "gestos")
    h.fim()


def _folha(fotos: dict[str, list[str]], nome: str, largura: int = 480) -> None:
    """Uma imagem só com as fotos da cena, uma linha por chave."""
    from PIL import Image
    linhas = [[Image.open(PASTA / f"{f}.png").convert("RGB") for f in fs] for fs in fotos.values()]
    altura = round(largura * linhas[0][0].height / linhas[0][0].width)
    folha = Image.new("RGB", (largura * max(map(len, linhas)), altura * len(linhas)))
    for y, linha in enumerate(linhas):
        for x, im in enumerate(linha):
            folha.paste(im.resize((largura, altura)), (x * largura, y * altura))
    folha.save(PASTA / f"folha_{nome}.png")
    print(f"  folha: {PASTA / f'folha_{nome}.png'}")


def _sem_pulo(h: "_Hud", nome: str, **mais) -> None:
    """Quadro a quadro, a caixa da oficina e a ferramenta dentro dela. Pulo é o passo que se destaca dos vizinhos: andando ou virando a caixa corre
    a tela, mas em ritmo contínuo. {limite}: px (ou graus) além do que o ritmo em volta explicaria."""
    r = h.mede(nome, rastro=True, **mais)["rastro"]
    andou = (lambda p, q: math.hypot(q[1] - p[1], q[2] - p[2]), lambda p, q: math.hypot(q[3] - p[3], q[4] - p[4]), lambda p, q: abs(q[5] - p[5]))
    for o_que, d, limite in (("a caixa", andou[0], 30), ("a ferramenta", andou[1], 5), ("o giro", andou[2], 14)):
        passos = [(d(p, q), q[0] - p[0]) for p, q in zip(r, r[1:])]
        sobra = []
        for i, (px, ms) in enumerate(passos):                    # o relógio do quadro treme: a conta é pela janela de 5 passos de cada lado
            volta = passos[max(0, i - 5):i] + passos[i + 1:i + 6]
            tempo = max(ms, passos[i - 1][1] if i else 0, 17)    # o giro de um quadro só aparece no seguinte
            sobra.append(px - sum(v[0] for v in volta) / max(1, sum(v[1] for v in volta)) * tempo * 1.5)
        k = max(range(len(sobra)), key=sobra.__getitem__)
        h.confere(f"{nome}: {o_que} não pula", sobra[k] <= limite, f"{len(r)} quadros, maior passo {max(p[0] for p in passos):.1f}, pior destaque {sobra[k]:.1f} "
                  f"aos {r[k][0] - r[0][0]:.0f} ms, correu {sum(p[0] for p in passos):.0f}")


def sorteio(e: Estudio) -> None:
    """O equipamento sorteado (docs/REFINO.md 6.1): a ficha, a mochila, o ponto a mais do atributo e a luz no chão."""
    h = _Hud(e)
    j = e.j
    m: dict = {}

    def mede(nome: str, **mais) -> dict:
        nonlocal m
        m = e.medir(nome, **{"ticks": 5, **mais})
        return m

    def peca(item: str, qualidade: str, *bonus, refino: int = 0) -> str:
        lista = ",".join(f'{{stat:"{s}",value:{v}f}}' for s, v in bonus)
        mais = {"fine": 1.05, "excellent": 1.1, "masterwork": 1.18}.get(qualidade, 1)
        return f'oldstories:{item}[oldstories:equipment_state={{quality:"{qualidade}",stat_bonus:{mais}f,refine:{refino},bonuses:[{lista}]}}]'

    e.cmd("gamerule doMobLoot true")
    e.cmd(f"clear {j}")
    for c in ("class set oldstories:warrior", "setlevel 20", "attribute strength 13", "coins set 300"):
        e.como(f"oldstories {c}")
    e.cmd(f"give {j} oldstories:iron_mace")
    for item in (peca("iron_mace", "fine", ("accuracy", 4)), peca("iron_spear", "excellent", ("strength", 2), ("crit_chance", 1)),
                 peca("iron_war_axe", "masterwork", ("strength", 3), ("attack_speed", 5), ("crit_chance", 2), refino=4),
                 peca("iron_dagger", "excellent", ("agility", 1), ("crit_chance", 3)), peca("gnarled_staff", "fine", ("mana_regen", 0.3)),
                 peca("ford_shield", "masterwork", ("vitality", 2), ("max_health", 20), ("max_stamina", 3)), "oldstories:corisco 4", "oldstories:empire_fragment 1"):
        e.cmd(f"give {j} {item}")
    time.sleep(0.4)
    tenho = {v: k for k, v in e.itens().items() if v != "iron_mace"}
    h.confere("as peças com bônus chegaram", {"iron_spear", "iron_war_axe", "ford_shield"} <= set(tenho), tenho)
    K = h.K
    mede("0_janela", janela=[1920, 1080], camera="first_person", fechar=True, clicar=[K + "backpack"], ticks=16)
    for item in ("iron_war_axe", "iron_spear", "iron_dagger", "gnarled_staff", "ford_shield"):
        mede(f"1_{item}", mouse=m["caderno"][f"lugar_{tenho[item]}"])
    mede("1_maca_boa", mouse=m["caderno"]["lugar_1"])
    # na mão: o atributo a mais, à parte
    mede("2_na_mao", arrastar=[*m["caderno"][f"lugar_{tenho['iron_war_axe']}"], *m["caderno"]["lugar_0"]], ticks=8)
    mede("2_atributos", clique=[*m["caderno"]["vira"], 0], ticks=16)
    mede("2_fecha", fechar=True, ticks=3)
    # o chão
    e.cmd(f"clear {j}")
    e.cmd("time set 6000")
    for x, q in ((-2.5, "common"), (-0.8, "fine"), (1.0, "excellent"), (2.8, "masterwork")):
        item = peca("iron_mace", q).split("[", 1)
        e.cmd(f'summon item {x} 121.2 6 {{PickupDelay:32767,Age:-32768,Tags:["chao"],Item:{{id:"oldstories:iron_mace",count:1,components:{{"oldstories:equipment_state":'
              + item[1][:-1].replace("oldstories:equipment_state=", "") + '}}}')
    for n in range(4):
        mede(f"3_chao_{n}", olhar=[0.2, 121.6, 6.0], ticks=14)
    e.cmd("time set 18000")
    mede("3_noite", olhar=[0.2, 121.6, 6.0], ticks=24)
    e.cmd(f"tp {j} 0.5 121 -12 0 0")
    mede("3_longe", olhar=[0.2, 121.6, 6.0], ticks=24)
    e.cmd("time set 6000")
    e.cmd("kill @e[tag=chao]")
    e.cmd(f"tp {j} 0.5 121 0.5 0 0")
    mede("3_apagou", olhar=[0.2, 121.6, 6.0], ticks=30)
    h.fim()


def campeao_paga(e: Estudio) -> None:
    """O Campeão não morre, ele ajoelha: mesmo assim paga as moedas e a XP dele, uma vez só."""
    h = _Hud(e)
    j, mede = e.j, e.medir
    e.cmd("gamerule doMobLoot true")
    e.cmd(f"clear {j}")
    e.cmd(f"gamemode creative {j}")                              # ninguém corre atrás dele
    mede("0_janela", janela=[1920, 1080], camera="first_person", fechar=True, ticks=16)
    e.como("oldstories coins set 0")
    e.cmd("execute positioned 0.5 121 9.0 run oldstories spawn oldstories:fallen_champion")
    e.cmd("execute as @e[type=oldstories:geo_rpg_mob] run data merge entity @s {NoAI:1b}")
    e.cmd(f"execute as @e[type=oldstories:geo_rpg_mob] run damage @s 1 minecraft:player_attack by {j}")      # a derrota é dele
    e.cmd("kill @e[type=oldstories:geo_rpg_mob]")
    time.sleep(7.0)
    mede("1_de_joelhos", olhar=[0.5, 121.4, 9.0], ticks=14)
    moedas = h.numero("oldstories coins add 0")
    h.confere("o Campeão de joelhos paga as moedas dele", 80 <= moedas <= 140, moedas)
    caiu = e.cmd("execute as @e[type=item] run data get entity @s Item")
    h.confere("e não solta item nenhum", "oldstories:" not in caiu.replace("oldstories:geo", ""), caiu[:120])
    e.cmd(f"gamemode survival {j}")
    h.fim()


def ferraria(e: Estudio) -> None:
    """A oficina sem frases (docs/OFICIOS_FERRARIA.md 6.5): cada passo do ciclo, uma recusa e a espada pronta. As peças entram por comando, na
    temperatura que a foto pede e sem esfriar."""
    h = _Hud(e)
    j, mede = h.j, h.mede
    e.cmd(f"clear {j}")
    e.como("oldstories profession learn oldstories:smithing")
    e.como("oldstories profession setlevel oldstories:smithing 20")
    BRASEIRO, FOLE, BIGORNA, BARRIL, REBOLO, FORMA, BANCADA = "0 121 4", "2 121 4", "-2 121 3", "3 121 2", "-3 121 1", "-1 121 5", "3 121 0"
    MEIO = [0.5, 121.9, 4.5]

    def item(nome: str, temp: float = 0, **mais) -> str:
        partes = [f"oldstories:{k}={v}" for k, v in mais.items()]
        if temp:
            partes.append(f"oldstories:temperature={{value:{temp}f,time:0L,cool:0f}}")
        return f"oldstories:{nome}[{','.join(partes)}]"

    def nbt(nome: str, temp: float = 0, **mais) -> str:
        partes = [f'"oldstories:{k}":{v}' for k, v in mais.items()]
        if temp:
            partes.append(f'"oldstories:temperature":{{value:{temp}f,time:0L,cool:0f}}')
        return f'{{id:"oldstories:{nome}",count:1,components:{{{",".join(partes)}}}}}'

    def obra(passo: str, forma: float, fase: int) -> str:
        return (f'{{material:"oldstories:iron",recipe:"oldstories:short_sword",form:{forma}f,step:"{passo}",stage:{fase},'
                'execution:{strike_score:0.9f,strikes:21,quench_medium:"water",quench_score:0.8f,sharpen_score:0.95f}}')

    def tenaz(dentro: str | None) -> None:
        e.cmd(f"item replace entity {j} hotbar.0 with oldstories:smith_tongs" + (f"[oldstories:held_piece=[{{slot:0,item:{dentro}}}]]" if dentro else ""))

    def ninho(dentro: str | None) -> None:
        e.cmd(f"data modify block {BRASEIRO} nest set value {dentro or '{}'}")

    def fogo(calor: float, carvao: float) -> None:
        e.como(f"oldstories workshop heat {calor}")
        e.como(f"oldstories workshop coal {carvao}")

    def passo(nome: str, olhar=MEIO, **mais) -> dict:
        return mede(nome, ticks=mais.pop("ticks", 16), olhar=olhar, **mais)

    for c in ("time set 13500", f"tp {j} 0.5 121 1.0 0 0", f"setblock {BRASEIRO} oldstories:forge_hearth[facing=north]"):
        e.cmd(c)
    for n, i in enumerate(("oldstories:smith_tongs", "oldstories:smith_hammer", "oldstories:iron_ingot 3", "charcoal 12", "flint_and_steel",
                           "raw_iron 8", "leather 2", "water_bucket")):
        e.cmd(f"item replace entity {j} hotbar.{n} with {i}")
    time.sleep(6)
    m = passo("00_sem_oficina", ticks=30, janela=[1920, 1080], camera="first_person")
    h.confere("entrou na oficina", not m["combate"], m["combate"])
    for onde, bloco in ((FOLE, "forge_bellows[facing=north]"), (BIGORNA, "kingdom_anvil"), (BARRIL, "quench_barrel"), (REBOLO, "grindstone_wheel"),
                        (FORMA, "ingot_mold"), (BANCADA, "assembly_bench")):
        r = e.cmd(f"setblock {onde} oldstories:{bloco}")
        h.confere(f"{bloco} no lugar", "Changed" in r or "alter" in r.lower(), r.strip()[:80])
    fogo(0, 0)
    passo("01_carvao", ticks=50)
    fogo(0, 10)
    passo("02_acender")
    fogo(35, 9)
    passo("03_comecar")
    ninho(nbt("crucible", crucible='{items:{"minecraft:raw_iron":1}}'))
    passo("04_minerio")
    cheio = nbt("crucible", 40, crucible='{items:{"minecraft:raw_iron":2}}')
    ninho(cheio)
    fogo(45, 8)
    passo("05_fole")
    # a um grau do limite o passo não fica indo e voltando entre o fole e o braseiro (derrete a 70)
    for calor, gesto in ((72, "PUMP"), (76, "PUMP"), (85, "WAIT"), (74, "WAIT"), (71, "WAIT"), (68, "PUMP"), (72, "PUMP")):
        fogo(calor, 8)
        m = passo(f"05_folga_{calor}", ticks=14)
        h.confere(f"com o fogo em {calor}, {gesto}", m["passo"].startswith(gesto), m["passo"])
    fogo(95, 8)
    passo("06_derretendo", ticks=10)
    liquido = nbt("crucible", 82, crucible='{items:{},molten:1b,material:"oldstories:iron"}')
    ninho(liquido)
    passo("07_pegar")
    ninho(None)
    tenaz(liquido)
    passo("08_despejar")
    tenaz(None)
    ninho(nbt("iron_ingot", 25))
    fogo(90, 7)
    passo("09_esquentando", ticks=10)
    ninho(None)
    barra = nbt("workpiece", 72, workpiece=obra("cast", 55, 2))
    tenaz(barra)
    _sem_pulo(h, "10_rastro_troca", ticks=40, olhar=MEIO)        # o passo pulou do braseiro para a bigorna: a caixa desliza até lá
    passo("10_a_bigorna")
    tenaz(None)
    e.cmd(f"data modify block {BIGORNA} piece set value {barra}")
    passo("11_martelar")
    passo("11_martelar_de_perto", olhar=[-1.5, 121.9, 3.5])
    _sem_pulo(h, "11_rastro_parado", ticks=70, olhar=[-1.5, 121.9, 3.5])
    # andando e virando: o bloco sai da tela, passa pelas costas e volta
    for nome, mais in (("gira", {"virar": [120, 0], "ticks": 64}), ("gira_volta", {"virar": [-120, 8], "ticks": 64}),
                       ("anda", {"teclas": ["key.forward"], "ticks": 30}), ("de_lado", {"teclas": ["key.left"], "ticks": 30})):
        e.medir("11_solta", teclas=[], ticks=2)
        e.cmd(f"tp {j} 0.5 121 1.0 0 0")
        time.sleep(0.5)
        _sem_pulo(h, f"11_rastro_{nome}", olhar=[-1.5, 121.9, 3.5], **mais)
    e.medir("11_solta", teclas=[], ticks=2)
    e.cmd(f"tp {j} 0.5 121 1.0 0 0")
    time.sleep(0.4)
    for n in range(8):                                           # o gesto em oito instantes do laço
        e.foto(f"11_gesto_{n}", olhar=(-1.5, 121.9, 3.5), ticks=3)
    e.cmd(f"data modify block {BIGORNA} piece set value {nbt('workpiece', 20, workpiece=obra('cast', 55, 2))}")
    e.cmd(f"item replace entity {j} hotbar.1 with oldstories:smith_hammer")
    passo("12_fria")
    e.foto("12_recusa", clicar=["key.hotbar.2", "key.use"], olhar=(-1.5, 121.9, 3.5), ticks=5)
    e.cmd(f"data modify block {BIGORNA} piece set value {{}}")
    forjada = nbt("workpiece", 55, workpiece=obra("forged", 100, 3))
    tenaz(forjada)
    passo("13_barril_vazio")
    e.cmd(f"setblock {BARRIL} oldstories:quench_barrel[medium=water]")
    passo("14_mergulho", ticks=30, olhar=[2.0, 121.9, 3.5])
    tenaz(nbt("workpiece", workpiece=obra("quenched", 100, 3)))
    passo("15_amolar")
    pronta = nbt("workpiece", workpiece=obra("sharpened", 100, 3))
    tenaz(pronta)
    passo("16_a_bancada")
    e.foto("16_pousar", clicar=["key.hotbar.1", "key.use"], olhar=(3.5, 121.95, 0.5), ticks=14)
    passo("17_materiais", olhar=[3.0, 121.9, 1.0])
    e.foto("17_couro", clicar=["key.hotbar.7", "key.use"], olhar=(3.5, 121.95, 0.5), ticks=14)
    e.cmd(f"item replace entity {j} hotbar.6 with oak_planks 4")
    e.foto("18_tabua", clicar=["key.use"], olhar=(3.5, 121.95, 0.5), ticks=14)
    e.foto("19_pronta", clicar=["key.hotbar.2", "key.use"], olhar=(3.5, 121.95, 0.5), ticks=16)
    # a liga: agachado, e a que ele não conhece
    ninho(nbt("crucible", crucible='{items:{"minecraft:raw_iron":3,"minecraft:charcoal":1},alloy:1b}'))
    passo("20_liga_sem_esboco")
    e.como("oldstories smithing learn alloy oldstories:steel")
    e.como("oldstories profession setlevel oldstories:smithing 10")
    passo("21_liga_sem_nivel")
    e.como("oldstories profession setlevel oldstories:smithing 20")
    ninho(nbt("crucible", crucible='{items:{"minecraft:raw_iron":2},alloy:1b}'))
    passo("21_liga")
    ninho(None)
    # de costas para o próximo passo
    tenaz(barra)
    passo("22_de_costas", olhar=[0.5, 122.5, -9.0])
    # os mini-jogos, com a espada se enchendo ao lado
    tenaz(None)
    e.cmd(f"data modify block {BIGORNA} piece set value {barra}")
    passo("23_antes")
    e.foto("23_passada", ferraria="passada", olhar=(-1.5, 121.9, 3.5), ticks=33)
    e.foto("23_perfeita", clicar=["key.attack"], ticks=3)
    e.foto("23_errou", ticks=22)
    e.foto("23_fim", ferraria="fim")
    e.foto("24_mergulho", ferraria="mergulho", teclas=["key.use"], ticks=6)
    e.foto("24_fim", ferraria="fim", teclas=[])
    e.cmd("time set 6000")
    h.fim()


def tempera(e: Estudio) -> None:
    """A Têmpera de Corisco (docs/REFINO.md 4): a arma na bigorna da oficina, as três batidas do jogador, o nível que falta e de quem é a peça."""
    h = _Hud(e)
    j, K = e.j, _Hud.K
    m: dict = {}
    BRASEIRO, BIGORNA = "0 121 4", "-1 121 3"
    OLHAR = [-0.5, 121.9, 3.5]

    def mede(nome: str, **mais) -> dict:
        nonlocal m
        m = e.medir(nome, **{"ticks": 6, **mais})
        return m

    clica = lambda foto, nome, **mais: mede(foto, clique=[*m["caderno"][nome], 0], **mais)
    bigorna = lambda: e.cmd(f"data get block {BIGORNA}")
    tem = lambda item: int(r.split("Found ")[1].split()[0]) if "Found" in (r := e.cmd(f"clear {j} oldstories:{item} 0")) else 0
    peca = lambda item, n=0, resto="": f"oldstories:{item}[oldstories:equipment_state={{refine:{n}{resto}}}]"

    def nivel(n: int) -> None:
        e.como(f"oldstories profession setlevel oldstories:smithing {n}")

    def bate(sorteio: float, foto: str, erros: list[int], segura: bool = False) -> None:
        """Um refino com o sorteio decidido: no meio das batidas, com o ponteiro correndo, na notícia e depois."""
        e.cmd(f"lab refino {sorteio}")
        if segura:
            b = m["caderno"]["refinar"]
            mede(foto + "_segura", arrastar=[*b, *b], segurar=True, ticks=9)
            mede(foto + "_0", ticks=34, bater=erros)
        else:
            clica(foto + "_0", "refinar", ticks=24, bater=erros)
        mede(foto + "_1", ticks=14, bater=erros)
        mede(foto + "_2", ticks=12, bater=erros)
        mede(foto + "_3", ticks=10, bater=erros)
        mede(foto + "_4", ticks=10, bater=erros)
        mede(foto + "_5", ticks=12, bater=erros)
        mede(foto + "_calma", ticks=50)

    e.cmd(f"clear {j}")
    for c in ("setlevel 20", "class set oldstories:warrior", "attribute strength 13", "coins set 50", "profession learn oldstories:smithing"):
        e.como(f"oldstories {c}")
    nivel(4)
    for c in (f"tp {j} 0.5 121 1.6 0 0", f"setblock {BRASEIRO} oldstories:forge_hearth[facing=north]", f"setblock {BIGORNA} oldstories:kingdom_anvil",
              f"item replace entity {j} hotbar.0 with {peca('iron_mace', 3)}"):
        e.cmd(c)
    for item in (peca("iron_spear", 7), peca("gnarled_staff", 1), "oldstories:smith_tongs", "oldstories:smith_hammer", "oldstories:corisco 40",
                 "oldstories:empire_fragment 2"):
        e.cmd(f"give {j} {item}")
    time.sleep(1.0)
    mede("0_janela", janela=[1920, 1080], camera="first_person", fechar=True, ticks=20, olhar=OLHAR)
    onde = next((s["Slot"] for s in e_inventario(e) if s["id"].endswith("iron_mace")), 0)      # perto da oficina as ferramentas tomam a mão
    mede("1_casa", clicar=[f"key.hotbar.{onde + 1}"], olhar=OLHAR, ticks=6)
    mede("1_pousa", clicar=["key.use"], olhar=OLHAR, ticks=14)
    h.confere("a maça foi para a bigorna, com dono", "iron_mace" in bigorna() and "owner" in bigorna() and tem("iron_mace") == 0, bigorna()[-160:])

    def martelo() -> int:
        return next((int(s["Slot"]) for s in e_inventario(e) if s["id"].endswith("smith_hammer")), 0)

    def abre(foto: str) -> None:
        mede(foto + "_solta", fechar=True, ticks=4)
        mede(foto, clicar=[f"key.hotbar.{martelo() + 1}"], olhar=OLHAR, ticks=8)
        mede(foto, clicar=["key.use"], olhar=OLHAR, ticks=14)

    abre("2_sem_nivel")
    h.confere("o martelo abre a bancada", m["tela"] == "RefineScreen", m["tela"])
    c0 = tem("corisco")
    mede("2_recusa", clique=[*m["caderno"].get("falta", [0, 0]), 0], ticks=3)
    h.confere("no nível 4 o martelo não bate", "falta" in m["caderno"] and "refinar" not in m["caderno"] and tem("corisco") == c0, sorted(m["caderno"]))
    mede("2_fecha", fechar=True, ticks=8)
    h.confere("fechou: a maça voltou para ele", "iron_mace" not in bigorna() and tem("iron_mace") == 1, bigorna()[-80:])

    nivel(20)
    time.sleep(0.5)
    abre("3_vazia")                                              # bigorna vazia, com armas na mochila: escolhe na tela
    h.confere("com a bigorna vazia a bancada abre com a primeira arma já nela", m["tela"] == "RefineScreen" and "iron_mace" in bigorna(), bigorna()[-90:])
    acha = lambda item: next((int(s["Slot"]) for s in e_inventario(e) if s["id"].endswith(item)), -1)
    clica("3_troca", f"peca_{acha('gnarled_staff')}", ticks=14)
    h.confere("trocou pelo cajado, e a maça voltou", "gnarled_staff" in bigorna() and tem("iron_mace") == 1, bigorna()[-120:])
    clica("3_escolhe", f"peca_{acha('iron_mace')}", ticks=14)
    h.confere("a escolhida foi para a bigorna", "iron_mace" in bigorna(), bigorna()[-120:])
    passo = m["passo"]
    c0, m0 = tem("corisco"), h.numero("oldstories coins add 0")
    bate(86, "4_perfeita", [0, 0, 0])
    h.confere("três perfeitas somam 7 pontos: o sorteio 86 pega com 85%", "refine: 4" in bigorna(), bigorna()[-120:])
    h.confere("gastou um corisco e nenhuma moeda", tem("corisco") == c0 - 1 and h.numero("oldstories coins add 0") == m0, (tem("corisco"), m0))
    bate(77, "5_erradas", [999, 999, 999])
    h.confere("sem acertar nenhuma, o sorteio 77 não pega com 75%", "refine: 3" in bigorna(), bigorna()[-120:])
    bate(0, "6_mistas", [0, 100, 180])
    h.confere("batidas mistas, sorteio 0: sobe", "refine: 4" in bigorna(), bigorna()[-120:])

    clica("7_lanca", f"peca_{acha('iron_spear')}", ticks=14)
    h.confere("a lança entrou e a maça voltou", "iron_spear" in bigorna() and tem("iron_mace") == 1, bigorna()[-120:])
    h.confere("+8 passa do nível 20", "refinar" not in m["caderno"], sorted(k for k in m["caderno"] if not k.startswith("peca")))
    nivel(30)
    mede("7_nivel_30", ticks=14)
    bate(100, "8_quebra", [0, 0, 999], segura=True)
    h.confere("quebrou na bigorna", "broken: 1b" in bigorna(), bigorna()[-140:])
    mede("8_fecha", fechar=True, ticks=8)
    h.confere("a quebrada volta também", tem("iron_spear") == 1 and "iron_spear" not in bigorna(), bigorna()[-80:])

    # a arma de outro: fica quando a tela fecha, e quando o ferreiro a tira não vai para a mochila dele
    mede("9_hotbar", clicar=[f"key.hotbar.{martelo() + 1}"], olhar=OLHAR, ticks=8)
    e.cmd(f'data merge block {BIGORNA} {{piece:{{id:"oldstories:iron_war_axe",count:1,components:{{"oldstories:equipment_state":{{refine:2}}}}}},'
          "owner:[I;1,2,3,4],from:0}")
    mede("9_de_outro", olhar=OLHAR, ticks=20)
    h.confere("o próximo passo da oficina é o martelo nela", m["passo"].startswith("STRIKE"), m["passo"])
    abre("9_abre")
    bate(0, "9_refina", [0, 0, 0])
    mede("9_fecha", fechar=True, ticks=8)
    h.confere("fechou: a do outro continua ali, em +3", "iron_war_axe" in bigorna() and "refine: 3" in bigorna(), bigorna()[-160:])
    mede("9_tenaz", clicar=["key.hotbar.1"], olhar=OLHAR, ticks=8)
    mede("9_tira", clicar=["key.use"], olhar=OLHAR, ticks=10)
    h.confere("o ferreiro tira: a bigorna fica livre e a arma não é dele", "iron_war_axe" not in bigorna() and tem("iron_war_axe") == 0, bigorna()[-80:])
    print("   ", passo)
    h.fim()


def corisco(e: Estudio) -> None:
    """A drusa de corisco (docs/REFINO.md 2): de perto, a 8 e a 16 blocos, de noite, estalando na chuva, sem o ofício e colhida."""
    h = _Hud(e)
    j, mede = h.j, h.mede
    PONTO = "oldstories:corisco_druse"
    for c in ("weather clear", "fill -14 120 -14 14 120 20 grass_block", "fill -2 120 3 2 120 6 stone", f"clear {j}", "time set 6000",
              f"item replace entity {j} hotbar.0 with oldstories:harvest_pick",
              *(f"setblock {p} {PONTO}[facing={f}]" for p, f in (("0 121 4", "north"), ("-2 121 4", "east"), ("2 121 5", "south"), ("1 121 11", "west"),
                                                                ("-3 121 16", "north")))):
        e.cmd(c)
    time.sleep(5)
    mede("30_dia", ticks=20, olhar=[0, 121.2, 4.5], janela=[1920, 1080], camera="first_person")
    e.cmd(f"tp {j} 0.5 121 2.4 0 40")
    mede("31_perto", ticks=16, olhar=[0.5, 121.3, 4.5])
    e.cmd(f"tp {j} -1.5 121 2.4 0 40")
    mede("31_perto_b", ticks=16, olhar=[-1.5, 121.3, 4.5])
    e.cmd(f"tp {j} 0.5 121 0.5 0 0")
    e.cmd("time set 18000")
    mede("32_noite", ticks=20, olhar=[0.5, 121.4, 6.0])
    e.cmd("time set 9000")
    print("  bioma:", e.cmd("fillbiome -14 116 -14 14 140 20 minecraft:plains").strip()[:90], flush=True)   # o do laboratório não tem chuva
    e.cmd("weather rain")
    time.sleep(6)
    for n in range(10):                                          # o estalo é por sorteio: em dez fotos, alguma pega
        mede(f"33_chuva_{n}", ticks=22, olhar=[0.5, 121.3, 5.0])
    e.cmd("weather clear")
    e.cmd("time set 6000")
    e.cmd(f"tp {j} 0.5 121 2.4 0 40")
    e.como("oldstories profession forget oldstories:mining")
    time.sleep(4)
    e.foto("34_sem_oficio", clicar=["key.use"], olhar=(0.5, 121.3, 4.5), ticks=5)
    e.como("oldstories profession learn oldstories:mining")
    e.foto("35_colhendo", clicar=["key.use"], olhar=(0.5, 121.3, 4.5), ticks=25)
    e.foto("36_colheu", olhar=(0.5, 121.3, 4.5), ticks=24)
    time.sleep(2)
    fica = "passed" in e.cmd(f"execute if block 0 121 4 {PONTO}")
    h.confere("colheu e sumiu", not fica, fica)
    tem = e.cmd(f"clear {j} oldstories:corisco 0")
    print("  na mochila:", tem.strip()[:90], "(o rendimento pode dar nada)", flush=True)
    # nasce sozinha: um morro longe do jogador, e um raio
    # (o servidor do laboratório enxerga 6 chunks: o cume fica a 4, dentro do alcance e com a vizinhança carregada)
    for c in ("fill 48 120 0 79 120 31 stone", *(f"fill {48 + 2 * n} {121 + n} {2 * n} {79 - 2 * n} {121 + n} {31 - 2 * n} grass_block" for n in range(8))):
        e.cmd(c)
    time.sleep(3)
    h.confere("olha o mapa de novo", "nknown" not in (ordem := e.como("oldstories harvest resow")) and "ncorrect" not in ordem, ordem.strip()[:80])
    time.sleep(12)
    achou = e.como("oldstories harvest sky")
    h.confere("o cume tem drusa", any(48 <= int(x) <= 79 for x in re.findall(r"(-?\d+), 129, -?\d+", achou)), achou.strip()[:160])
    e.cmd(f"tp {j} 58.5 129 15.5 -90 20")
    mede("38_cume", ticks=30, olhar=[63.5, 129.3, 15.5])
    e.cmd(f"tp {j} 0.5 121 2.4 0 40")
    time.sleep(3)
    for n in range(4):
        e.como("oldstories harvest resow")
        e.cmd(f"summon lightning_bolt 0 121 {7 + n}")
        time.sleep(1.5)
        achou = e.como("oldstories harvest sky")
        if not achou.strip().startswith("0"):
            break
    h.confere("o raio deixou uma drusa", "121" in achou, achou.strip()[:120])
    mede("37_raio", ticks=20, olhar=[0.5, 121.3, 7.5])
    h.fim()


def refino(e: Estudio) -> None:
    """A bancada do refino, clicando de verdade: aberta pela conversa, cada resultado com o sorteio decidido, a quebra e o conserto."""
    h = _Hud(e)
    j, K = e.j, _Hud.K
    m: dict = {}

    def mede(nome: str, **mais) -> dict:
        nonlocal m
        m = e.medir(nome, **{"ticks": 6, **mais})
        return m

    ponto = lambda nome: m["caderno"][nome]
    clica = lambda foto, nome, **mais: mede(foto, clique=[*ponto(nome), 0], **mais)
    peca = lambda item, n=0, resto="": f"oldstories:{item}[oldstories:equipment_state={{refine:{n}{resto}}}]"
    tem = lambda item: int(e.cmd(f"clear {j} oldstories:{item} 0").split("Found ")[1].split()[0]) if "Found" in (e.cmd(f"clear {j} oldstories:{item} 0")) else 0
    moedas = lambda: int(h.numero("oldstories coins add 0"))

    def estado(slot: str) -> str:
        return e.cmd(f"data get entity {j} {slot}")

    na_mao = lambda: e.cmd(f"data get entity {j} SelectedItem")

    def bate(sorteio: int, foto: str, segura: bool = False) -> None:
        """Um refino com o resultado já decidido, fotografado no meio, na notícia e depois."""
        e.cmd(f"lab refino {sorteio}")
        if segura:
            mede(foto + "_segura", arrastar=[*ponto("refinar"), *ponto("refinar")], segurar=True, ticks=9)
            mede(foto + "_bate", ticks=18)
        else:
            clica(foto + "_bate", "refinar", ticks=9)
        mede(foto + "_noticia", ticks=9)
        mede(foto + "_depois", ticks=8)
        mede(foto + "_calma", ticks=50)

    e.cmd(f"clear {j}")
    for c in ("setlevel 20", "class set oldstories:warrior", "attribute strength 13", "coins set 2000"):
        e.como(f"oldstories {c}")
    for item in (peca("iron_mace"), peca("iron_spear", 6), peca("ford_shield", 3), peca("gnarled_staff", 9), peca("iron_mace", 2), peca("ford_sword"),
                 "oldstories:corisco 40", "oldstories:empire_fragment 2"):
        e.cmd(f"give {j} {item}")
    e.cmd(f"tp {j} 0.5 121 3.2 180 0")
    e.como("oldstories npc spawn oldstories:ferreiro")
    e.cmd(f"tp {j} 0.5 121 0.5 0 0")
    time.sleep(1.2)
    mede("0_janela", janela=[1920, 1080], camera="first_person", ticks=16)
    mede("0_conversa", clicar=[K + "use"], olhar=[0.5, 122.2, 3.2], ticks=80)
    opcoes = sorted(k for k in m["caderno"] if k.startswith("opcao_"))
    h.confere("a conversa abre com as opções de refino", m["tela"] == "DialogueScreen" and len(opcoes) >= 4, opcoes)
    for n in opcoes:                                             # a que abre a bancada, sem depender da ordem
        if m["tela"] == "RefineScreen":
            break
        if n == "opcao_3":
            clica("1_abre", n, ticks=14)
    h.confere("a conversa abre a bancada", m["tela"] == "RefineScreen", m["tela"])
    if m["tela"] != "RefineScreen":
        e.como("oldstories refine open")
        mede("1_abre", ticks=10)
    arma = na_mao()
    h.confere("a maça está na mão", "iron_mace" in arma, arma[:90])

    c0, m0 = tem("corisco"), moedas()
    bate(0, "2_pegou")
    h.confere("pegou: +1, um corisco e 5 moedas", "refine: 1" in na_mao() and tem("corisco") == c0 - 1 and moedas() == m0 - 5, (na_mao()[-60:], tem("corisco"), moedas()))
    bate(100, "3_nao_pegou")
    h.confere("não pegou: continua em +1", "refine: 1" in na_mao(), na_mao()[-60:])

    pecas = [k for k in m["caderno"] if k.startswith("peca_")]
    h.confere("seis peças na bancada", len(pecas) == 6, pecas)
    acha = lambda item, n: next((int(s["Slot"]) for s in e_inventario(e) if s["id"].endswith(item) and s["refine"] == n), -1)
    clica("4_lanca", f"peca_{acha('iron_spear', 6)}")
    bate(100, "4_desceu")
    h.confere("desceu: +6 vira +5", acha("iron_spear", 5) >= 0, [s for s in e_inventario(e) if "spear" in s["id"]])

    clica("5_escudo", f"peca_{acha('ford_shield', 3)}", ticks=20)
    clica("6_cajado", f"peca_{acha('gnarled_staff', 9)}", ticks=12)
    clica("6_protege", "guarda")
    bate(100, "6_segurou")
    h.confere("o Fragmento segurou: +9, e se gastou", acha("gnarled_staff", 9) >= 0 and tem("empire_fragment") == 1, tem("empire_fragment"))
    e.cmd(f"lab refino 100")
    clica("7_clique", "refinar", ticks=20)
    h.confere("sem proteção, um clique só não basta", acha("gnarled_staff", 9) >= 0, "")
    bate(100, "7_quebrou", segura=True)
    quebrado = [s for s in e_inventario(e) if "staff" in s["id"]]
    h.confere("quebrou: perde o refino e fica quebrado", quebrado and quebrado[0]["broken"], quebrado)

    # a da mão quebra: vai para a mochila, e conserta-se com a outra
    e.como("oldstories refine set 7")
    mede("8_mais_sete", ticks=8)
    clica("8_maca", f"peca_{0}") if "peca_0" in m["caderno"] else None
    bate(100, "8_quebrou", segura=True)
    maca = [s for s in e_inventario(e) if "mace" in s["id"]]
    h.confere("a maça da mão quebrou e saiu da mão", any(s["broken"] and s["Slot"] != 0 for s in maca), maca)
    h.confere("a tela segue a peça", "consertar" in m["caderno"], [k for k in m["caderno"] if not k.startswith("peca_")])
    if "consertar" in m["caderno"]:
        clica("9_conserta", "consertar", ticks=9)
        mede("9_noticia", ticks=14)
        mede("9_depois", ticks=50)
        maca = [s for s in e_inventario(e) if "mace" in s["id"]]
        h.confere("consertada: sobra uma, inteira e em +0", len(maca) == 1 and not maca[0]["broken"] and maca[0]["refine"] == 0, maca)
    # tudo batido, e sem ter com que pagar
    e.cmd(f"give {j} {peca('iron_war_axe', 10)}")
    e.cmd(f"clear {j} oldstories:corisco")
    e.cmd(f"clear {j} oldstories:empire_fragment")
    mede("9_chegou", ticks=8)
    clica("9_dez", f"peca_{acha('iron_war_axe', 10)}", ticks=12)
    h.confere("no +10 não há mais martelo", not {"refinar", "falta"} & set(m["caderno"]), sorted(m["caderno"]))
    clica("9_sem_minerio", f"peca_{acha('iron_spear', 5)}", ticks=12)
    h.confere("sem corisco o martelo não bate", "falta" in m["caderno"] and "refinar" not in m["caderno"], sorted(m["caderno"]))
    if "falta" in m["caderno"]:
        clica("9_falta", "falta", ticks=3)
    mede("9_sai", tecla_tela=256)
    h.confere("Esc fecha", m["tela"] == "", m["tela"])
    mede("9_mochila", clicar=[K + "backpack"], ticks=12)
    e.como("oldstories npc remove")
    print("tudo certo" if not h.falhas else f"FALHAS: {h.falhas}")


def e_inventario(e: Estudio) -> list[dict]:
    """O inventário lido do servidor: lugar, id, refino e quebrada."""
    texto = e.cmd(f"data get entity {e.j} Inventory")
    out = []
    for parte in re.split(r"(?=\{Slot: |(?<=, )\{count: |(?<=\[)\{count: )", texto):
        slot, ident = re.search(r"Slot: (-?\d+)b", parte), re.search(r'id: "([a-z_:0-9]+)"', parte)
        if slot and ident:
            refine = re.search(r"refine: (\d+)", parte)
            out.append({"Slot": int(slot[1]), "id": ident[1], "refine": int(refine[1]) if refine else 0, "broken": "broken: 1b" in parte})
    return out


def telas(e: Estudio) -> None:
    """As telas da T6: skills, diário, ofícios, conversa, loja, cartaz de perto, morte e os mini-jogos da ferraria."""
    h = _Hud(e)
    j, K = e.j, _Hud.K
    ESQ, DIR = 0, 1
    m: dict = {}

    def mede(nome: str, **mais) -> dict:
        nonlocal m
        m = e.medir(nome, **{"ticks": 6, **mais})
        return m

    ponto = lambda nome: m["caderno"][nome]
    clica = lambda foto, nome, botao=ESQ, **mais: mede(foto, clique=[*ponto(nome), botao], **mais)
    arrasta = lambda foto, de, para, **mais: mede(foto, arrastar=[*ponto(de), *ponto(para)], **{"ticks": 10, **mais})
    moedas = lambda: int(h.numero("oldstories coins add 0"))

    e.cmd(f"clear {j}")
    for c in ("setlevel 20", "class set oldstories:warrior", "skill reset", "skill points add 12"):
        e.como(f"oldstories {c}")
    for n in range(1, 11):
        e.como(f"oldstories skill bar {n}")
    e.cmd(f"effect give {j} minecraft:instant_health 1 12 true")

    # --- as skills
    mede("0_janela", janela=[1920, 1080], camera="first_person", ticks=16)
    mede("1_skills", clicar=[K + "skills"], ticks=12)
    h.confere("K abre a página das skills", m["tela"] == "SkillsScreen" and "tecla_8" in m["caderno"], m["tela"])
    mais = [k for k in m["caderno"] if k.startswith("mais_")]
    h.confere("há skill para aprender", bool(mais), mais)
    skill = "warrior_charge" if "mais_warrior_charge" in mais else mais[0][5:]
    antes = e.como("oldstories skill tree")
    clica("1_mais", f"mais_{skill}", ticks=10)
    h.confere("o + aprende", e.como("oldstories skill tree") != antes, skill)
    clica("1_sobe", "aprender", ticks=10) if "aprender" in m["caderno"] else None
    arrastaveis = [k for k in m["caderno"] if k.startswith("skill_")]
    e.foto("1_no_ar", arrastar=[*ponto(f"skill_{skill}"), *ponto("tecla_4")], segurar=True, ticks=4)
    arrasta("1_tecla", f"skill_{skill}", "tecla_4")
    h.confere("arrastar da árvore para a tecla", m["barra"][4] == skill, m["barra"])
    clica("1_tira", "tecla_4", DIR, ticks=8)
    h.confere("o direito tira", m["barra"][4] == "", m["barra"])
    mede("1_passiva", mouse=ponto(arrastaveis[0]))
    e.como("oldstories class set oldstories:mage")
    e.como("oldstories skill points add 60")
    for s, n in (("arcane_bolt", 5), ("fireball", 3), ("wind_blade", 5), ("whirlwind", 1), ("water_bubble", 2)):
        e.como(f"oldstories skill learn oldstories:{s} {n}")
    mede("1_mago", ticks=14)
    clica("1_mago_bola", "skill_fireball", ticks=8)
    mede("1_fecha", tecla_tela=75)
    h.confere("K de novo fecha", m["tela"] == "", m["tela"])

    # --- o diário e os contratos
    for q in ("primeira_caneca", "elemental_trial", "material_para_o_barril", "gargula_de_torre", "lobos_corrompidos", "wendigo"):
        print("   ", q, e.como(f"oldstories quest start oldstories:{q}").strip()[:80])
    mede("2_diario", clicar=[K + "quest_journal"], ticks=12)
    h.confere("J abre o diário", m["tela"] == "DiaryScreen", m["tela"])
    quests = [k for k in m["caderno"] if k.startswith("quest_")]
    h.confere("as quests estão na lista", len(quests) >= 2, quests)
    clica("2_quest", quests[-1])
    clica("2_contrato", "contrato_0", ticks=12)
    h.confere("o contrato abre na página da direita", "desistir" in m["caderno"] and m["tela"] == "DiaryScreen", m["tela"])
    tinha = sum(k.startswith("contrato_") for k in m["caderno"])
    clica("2_desiste", "desistir", ticks=12)
    h.confere("Desistir tira o cartaz", sum(k.startswith("contrato_") for k in m["caderno"]) == tinha - 1, tinha)
    clica("2_concluidas", "filtro_done")
    clica("2_faccoes", "filtro_factions")
    clica("2_abertas", "filtro_open")

    # --- os ofícios
    clica("3_nenhum", "fita_oficios", ticks=8)
    h.confere("a fita abre os ofícios", m["tela"] == "CraftsScreen", m["tela"])
    for c in ("profession learn oldstories:mining", "profession learn oldstories:smithing", "profession setlevel oldstories:mining 12",
              "profession setlevel oldstories:smithing 8", "profession xp oldstories:mining 300", "profession xp oldstories:smithing 200"):
        print("   ", c, e.como(f"oldstories {c}").strip()[:80])
    mede("3_oficios", ticks=10)
    mede("3_fecha", tecla_tela=79)
    h.confere("O fecha", m["tela"] == "", m["tela"])

    # --- a conversa, e a loja aberta por ela
    e.cmd(f"tp {j} 0.5 121 3.2 180 0")
    e.como("oldstories npc spawn oldstories:merchant")
    e.cmd(f"tp {j} 0.5 121 0.5 0 0")
    e.como("oldstories coins set 142")
    for item in ("leather 23", "coal 64", "coal 40", "iron_ingot 9", "oldstories:short_sword", "bone 12", "rotten_flesh 31", "string 5"):
        e.cmd(f"give {j} {item}")
    time.sleep(1.5)
    mede("4_conversa", clicar=[K + "use"], olhar=[0.5, 122.2, 3.2], ticks=80)       # a câmera chega e a fala sai
    h.confere("F no NPC abre a conversa", m["tela"] == "DialogueScreen" and "opcao_3" in m["caderno"], m["tela"])
    mede("4_mira", mouse=ponto("opcao_2"))
    mede("4_rumor", tecla_tela=50, ticks=80)
    h.confere("a tecla 2 escolhe a segunda", m["tela"] == "DialogueScreen" and "opcao_2" not in m["caderno"], m["tela"])
    clica("4_acaba", "opcao_1", ticks=12)
    h.confere("a última resposta encerra", m["tela"] == "", m["tela"])
    mede("4_de_novo", clicar=[K + "use"], olhar=[0.5, 122.2, 3.2], ticks=14)
    clica("5_loja", "opcao_1", ticks=14)
    h.confere("a conversa abre a loja", m["tela"] == "ShopScreen" and "comprar_0" in m["caderno"], m["tela"])
    clica("5_compra", "comprar_0")
    clica("5_compra2", "comprar_4")
    clica("5_numero", "numero_1")
    mede("5_digita", digitar="12", ticks=4)
    clica("5_vende", "vender_0")
    clica("5_maximo", "maximo_2")
    mede("5_ficha", mouse=[ponto("comprar_2")[0] - 80 * 1920 / 960 / (1920 / m["largura"]), ponto("comprar_2")[1]])
    m0 = moedas()
    clica("5_fecha_conta", "confirmar", ticks=14)
    h.confere("a conta fecha e zera", "numero_0" not in m["caderno"] and moedas() != m0, (m0, moedas()))
    clica("5_tudo", "vender_tudo", ticks=8)
    h.confere("vender tudo põe os pacotes, sem a espada", "numero_5" in m["caderno"], [k for k in m["caderno"] if k.startswith("numero_")])
    clica("5_limpa", "limpar")
    for _ in range(3):
        clica("5_caro", "comprar_2")
    h.confere("sem dinheiro não fecha", "confirmar" not in m["caderno"], moedas())
    mede("5_sai", tecla_tela=256)
    h.confere("Esc fecha a loja", m["tela"] == "", m["tela"])
    e.como("oldstories npc remove")

    # --- o cartaz da parede
    e.cmd("fill -2 121 4 3 124 4 stone_bricks")
    e.cmd("setblock 0 122 3 oldstories:quest_poster[facing=north]")
    e.cmd(f"tp {j} 0.5 121 1.0 0 0")
    alvo = [0.5, 122.5, 3.97]
    e.foto("6_mira", olhar=alvo, ticks=6)
    for q in ("gargula_de_torre", "gargulas_de_beiral", "lobos_corrompidos", "wendigo"):
        e.como(f"oldstories quest reset oldstories:{q}")
    print("   ", e.como("oldstories poster slot oldstories:guilda_campina 1").strip()[:90])     # contrato só se aceita na vaga de um quadro
    mede("6_cartaz", clicar=[K + "use"], olhar=alvo, ticks=16)
    h.confere("F no cartaz abre ele de perto", m["tela"] == "PosterScreen" and "aceitar" in m["caderno"], (m["tela"], list(m["caderno"])))
    if "aceitar" in m["caderno"]:
        clica("6_aceito", "aceitar", ticks=14)
        h.confere("aceitar carimba", m["tela"] == "PosterScreen" and "aceitar" not in m["caderno"], m["tela"])
    clica("6_volta", "voltar")
    h.confere("Voltar fecha", m["tela"] == "", m["tela"])

    # --- os mini-jogos da ferraria
    e.cmd("fill -2 121 3 3 124 4 air")
    e.cmd("setblock 0 121 3 anvil")
    mede("7_passada", ferraria="passada", olhar=[0.5, 121.8, 3.5], ticks=30)
    mede("7_batida", clicar=["key.attack"], ticks=3)
    mede("7_fim", ferraria="fim")
    mede("7_mergulho", ferraria="mergulho", teclas=["key.use"], ticks=6)
    mede("7_fim2", ferraria="fim", teclas=[])
    mede("7_amolar", ferraria="amolar", ticks=40)
    mede("7_fim3", ferraria="fim")

    # --- a morte
    e.cmd("setblock 0 121 3 air")
    e.cmd("gamerule showDeathMessages true")
    e.cmd("summon zombie 0.5 121 3.5 {NoAI:1b,Tags:[\"algoz\"]}")
    e.cmd(f"damage {j} 100000 minecraft:mob_attack by @e[tag=algoz,limit=1]")
    mede("8_caiu", ticks=10)
    h.confere("a morte abre a página arrancada", m["tela"] == "FallenScreen" and "levantar" not in m["caderno"], m["tela"])
    mede("8_pronto", ticks=24)
    h.confere("um segundo depois dá para levantar", "levantar" in m["caderno"] and "sair" in m["caderno"], list(m["caderno"]))
    clica("8_levanta", "levantar", ticks=30)
    h.confere("Levantar volta ao mundo", m["tela"] == "" and h.numero("data get entity @s Health") > 0, m["tela"])

    e.cmd("gamerule showDeathMessages false")
    e.cmd("kill @e[tag=algoz]")

    # --- a janela menor
    mede("9_janela", janela=[1280, 720], ticks=8)
    mede("9_skills", clicar=[K + "skills"], ticks=8)
    mede("9_fim", janela=[854, 480], ticks=6)
    mede("9_fecha", fechar=True)
    h.fim()


def conversa(e: Estudio) -> None:
    """A conversa (docs/CONVERSA.md) no mundo de ensaio: a câmera, o desfoque, os gestos, e tudo o que pode dar errado nela."""
    j, K = e.j, _Hud.K
    falhas: list[str] = []

    def confere(nome: str, certo: bool, conta) -> None:
        print(f"  {'ok   ' if certo else 'FALHA'} {nome}: {conta}", flush=True)
        if not certo:
            falhas.append(nome)

    def mede(nome: str, ticks: int = 6, **mais) -> dict:
        return e.medir(nome, ticks=ticks, **mais)

    def vai(npc: tuple, dz: float = 2.8) -> None:
        """Fecha o que estiver aberto e põe o jogador {dz} blocos ao sul do NPC, olhando para ele."""
        mede("x", 12, fechar=True, sem_foto=True)
        e.cmd(f"tp {j} {npc[0]} {npc[1]} {npc[2] + dz} 180 0")
        time.sleep(1.0)
        mede("x", 4, sem_foto=True, olhar=[npc[0], npc[1] + 1.4, npc[2]])

    def fala(nome: str, npc: tuple, ticks: int = 30, **mais) -> dict:
        return mede(nome, ticks, clicar=[K + "use"], olhar=[npc[0], npc[1] + 1.4, npc[2]], **mais)

    longe = lambda m, ponto: math.dist(m["camera"], ponto)
    tudo = lambda nome: mede(nome, 14, tecla_tela=32)                            # espaço: a fala inteira, e as respostas

    for c in ("gamerule doDaylightCycle false", "gamerule doMobSpawning false", "gamerule doWeatherCycle false", "weather clear",
              "gamerule announceAdvancements false", "time set 7000", f"gamemode survival {j}", f"effect clear {j}"):
        e.cmd(c)

    # --- na taverna: o caminho da câmera, as respostas, o plano perto, a loja
    ferreiro = (-361.5, 76, 136.5)
    e.cmd(f"tp {j} -361.5 76 139.3 180 0")
    mede("0_janela", 40, janela=[1920, 1080], camera="first_person")
    vai(ferreiro)
    fala("1_entra_a", ferreiro, 4)
    for k in "bcd":
        mede(f"1_entra_{k}", 3)
    m = mede("1_chegou", 20)
    confere("a conversa abre e a câmera sai dos olhos", m["tela"] == "DialogueScreen" and longe(m, m["olhos"]) > 0.2, m["camera"])
    m = tudo("1_respostas")
    confere("as respostas aparecem com a fala inteira", "opcao_4" in m["caderno"], list(m["caderno"]))
    antes = math.dist(m["camera"][::2], ferreiro[::2])
    mede("1_mouse", 4, mouse=m["caderno"]["opcao_1"])
    m = mede("1_perto", 60, tecla_tela=49)
    depois = math.dist(m["camera"][::2], ferreiro[::2])
    confere("a tecla 1 escolhe, e o plano perto aproxima", depois < antes - 0.3, (round(antes, 2), round(depois, 2)))
    m = mede("1_fecha", 14, tecla_tela=256)
    confere("Esc fecha e a câmera volta aos olhos", m["tela"] == "" and longe(m, m["olhos"]) < 0.05, longe(m, m["olhos"]))
    m = fala("1_de_novo", ferreiro, 14)
    confere("fala já lida sai inteira", "opcao_4" in m["caderno"], list(m["caderno"]))
    m = mede("1_loja", 20, clique=[*m["caderno"]["opcao_3"], 0])
    confere("a conversa abre a loja", m["tela"] == "ShopScreen", m["tela"])
    mede("x", 6, tecla_tela=256, sem_foto=True)

    # --- na rua, com gente passando atrás
    q = (-339.5, 77, 120.5)
    x, y, z = -340, 77, 120
    e.cmd(f"tp {j} {q[0]} {y} {q[2] + 2.8}")
    time.sleep(1.5)
    e.cmd(f"fill {x - 9} {y - 1} {z - 14} {x + 9} {y - 1} {z + 8} grass_block")
    e.cmd(f"fill {x - 9} {y} {z - 14} {x + 9} {y + 7} {z + 8} air")

    def poe(npc: str) -> None:
        mede("x", 14, fechar=True, sem_foto=True)
        e.cmd("tp @e[type=oldstories:npc,tag=cena] 0 -200 0")
        e.cmd(f"tp {j} {q[0]} {y} {q[2]} 0 0")
        time.sleep(0.5)
        e.como(f"oldstories npc spawn oldstories:{npc}")
        e.cmd(f"tag @e[type=oldstories:npc,x={q[0]},y={y},z={q[2]},distance=..1] add cena")
        vai(q)

    for k, (dx, dz) in enumerate(((1.5, -1.3), (3.0, -4.0), (-1.8, -5.0), (5.5, -9.0))):
        e.cmd(f"summon husk {q[0] + dx} {y} {q[2] + dz} {{NoAI:1b,Silent:1b,PersistenceRequired:1b,Tags:[\"gente\"],Rotation:[{40 * k}f,0f]}}")
    poe("merchant")
    fala("2_acena", q, 24)
    confere("os figurantes estão no mundo", e.cmd("execute if entity @e[tag=gente]").count("4") > 0, e.cmd("execute if entity @e[tag=gente]").strip())
    tudo("2_rua")
    e.cmd("time set 18000")
    mede("2_noite", 20)
    e.cmd("time set 7000")
    m = mede("2_ombros", 60, tecla_tela=50)
    poe("guard_captain")
    fala("2_bracos", q, 30)
    tudo("x")
    mede("2_duvida", 14, tecla_tela=49)
    tudo("x")
    mede("2_pensa", 24, tecla_tela=49)

    # --- apanhar encerra, e na hora
    vai(q)
    fala("x", q, 20, sem_foto=True)
    e.cmd(f"damage {j} 1 minecraft:generic")
    m = mede("3_apanhou", 6)
    confere("apanhar encerra, e a câmera volta depressa", m["tela"] == "" and longe(m, m["olhos"]) < 0.05, (m["tela"], longe(m, m["olhos"])))

    # --- a terceira pessoa
    mede("4_ombro", 10, camera="third_person_back")
    fala("4_terceira", q, 30)
    m = mede("4_volta", 20, tecla_tela=256)
    confere("na terceira pessoa a câmera volta para trás do jogador", m["tela"] == "" and longe(m, m["olhos"]) > 1, longe(m, m["olhos"]))
    mede("x", 4, camera="first_person", sem_foto=True)

    # --- lugar apertado: um corredor de 1 bloco, e depois sem espaço nenhum
    e.cmd("kill @e[tag=gente]")
    for dx in (-1, 1):
        e.cmd(f"fill {x + dx} {y} {z - 2} {x + dx} {y + 2} {z + 5} stone_bricks")
    e.cmd(f"fill {x} {y + 2} {z - 2} {x} {y + 2} {z + 5} stone_bricks")
    e.cmd(f"fill {x} {y} {z - 2} {x} {y + 1} {z - 2} stone_bricks")
    vai(q, 2.6)
    m = fala("5_corredor", q, 34)
    confere("no corredor a câmera não entra na parede", abs(m["camera"][0] - q[0]) < 0.45, m["camera"])
    e.cmd(f"fill {x} {y} {z + 2} {x} {y + 1} {z + 2} stone_bricks")
    vai(q, 1.2)
    m = fala("5_colado", q, 34)
    confere("colado e sem saída, ela fica nos olhos", m["tela"] == "DialogueScreen" and longe(m, m["olhos"]) < 0.1, longe(m, m["olhos"]))

    # --- quem fala some
    e.cmd("tp @e[type=oldstories:npc,tag=cena] 0 -200 0")
    m = mede("6_sumiu", 30)
    confere("quem fala some: a conversa acaba", m["tela"] == "", m["tela"])
    e.cmd(f"fill {x - 1} {y} {z - 2} {x + 1} {y + 2} {z + 5} air")

    # --- as outras janelas
    poe("arcane_master")
    fala("7_janela", q, 24, janela=[1366, 768])
    tudo("7_1366")
    for w, a in ((854, 480), (2560, 1080), (1920, 1080)):
        m = mede(f"7_{w}", 10, janela=[w, a])
        confere(f"em {w}x{a} as respostas cabem", all(0 < px < m["largura"] and 0 < py < m["altura"] for px, py in m["caderno"].values()), "")
    mede("7_fim", 14, fechar=True)
    print(f"  {'tudo certo' if not falhas else 'FALHAS: ' + ', '.join(falhas)}", flush=True)


def armadura(e: Estudio) -> None:
    """A armadura da forja no corpo (docs/REFINO.md 6.3): de todos os lados, andando, no golpe, com escudo, conjurando, na 1ª pessoa, na página do
    personagem, no chão e na bancada do refino; e o requisito, o número e o desgaste."""
    h = _Hud(e)
    j, K, PECA = e.j, h.K, "scout_vest"
    m: dict = {}

    def mede(nome: str, **mais) -> dict:
        nonlocal m
        m = e.medir(nome, **{"ticks": 6, **mais})
        return m

    PEITO = 102                                                                 # o lugar do peito no save; na tela é o 38
    em = lambda lugar: e.itens().get(lugar)

    # o manequim: de todos os lados, sem depender da câmera
    for n, yaw in enumerate((180, 135, 90, 0, -45, -90)):
        e.cmd(f"summon armor_stand {n * 1.7 - 3.75} 121 5.5 {{Tags:[\"manequim\"],ShowArms:1b,NoBasePlate:1b,Rotation:[{yaw}f,0f],"
              f'ArmorItems:[{{}},{{}},{{id:"oldstories:{PECA}",count:1}},{{}}]}}')
    e.cmd(f"clear {j}")
    mede("0_manequins", olhar=[0.5, 122.1, 5.5], camera="first_person", janela=[1920, 1080], fov=65, limpo=True, ticks=30)
    e.cmd("kill @e[tag=manequim]")
    # o requisito: basta um dos dois atributos
    for c in ("class set oldstories:warrior", "setlevel 6", "attribute agility 1", "attribute dexterity 1", "attribute strength 5"):
        e.como(f"oldstories {c}")
    e.cmd(f"give {j} oldstories:iron_mace")
    e.cmd(f"give {j} oldstories:{PECA}")
    time.sleep(0.5)
    casa = next(k for k, v in e.itens().items() if v == PECA)
    mede("1_mochila", clicar=[K + "backpack"], limpo=False, ticks=16)
    lugar = lambda n: m["caderno"][f"lugar_{n}"]
    mede("1_sem_requisito", mouse=lugar(casa), ticks=8)
    mede("1_recusa", arrastar=[*lugar(casa), *lugar(38)], ticks=8)
    h.confere("sem AGI nem DES, não veste", em(PEITO) is None and PECA in e.itens().values(), e.itens())
    e.como("oldstories attribute dexterity 6")
    time.sleep(0.5)
    casa = next(k for k, v in e.itens().items() if v == PECA)
    mede("2_com_destreza", mouse=lugar(casa), ticks=8)
    mede("2_vestido", clique=[*lugar(casa), 1], ticks=12)
    h.confere("com DES 6, o botão direito veste", em(PEITO) == PECA, e.itens())
    mede("2_tirou", clique=[*lugar(38), 1], ticks=10)
    h.confere("e tira", em(PEITO) is None, e.itens())
    casa = next(k for k, v in e.itens().items() if v == PECA)
    mede("2_arrastou", arrastar=[*lugar(casa), *lugar(38)], ticks=10)
    h.confere("arrastar veste", em(PEITO) == PECA, e.itens())
    mede("2_ficha", mouse=lugar(38), ticks=8)
    mede("2_fecha", fechar=True, ticks=3)
    # o corpo: parado, andando, correndo, agachado
    e.cmd("effect give @a minecraft:resistance infinite 255 true")
    longe = [0.5, 122.4, 12.0]
    cam = dict(olhar=[0.5, 121.0, 12.0], limpo=True, fov=60)
    volta = lambda: e.cmd(f"tp {j} 0.5 121 0.5 0 0")
    for lado, camera in (("costas", "third_person_back"), ("frente", "third_person_front")):
        volta()
        mede(f"3_{lado}", camera=camera, ticks=12, **cam)
        mede(f"3_{lado}_andando", teclas=["key.forward"], ticks=9, **cam)
        mede(f"3_{lado}_correndo", teclas=["key.forward", "key.sprint"], ticks=10, **cam)
        mede(f"3_{lado}_para", teclas=[], ticks=4, **cam)
        volta()
        mede(f"3_{lado}_agachado", teclas=["key.sneak"], ticks=8, **cam)
        mede(f"3_{lado}_solta", teclas=[], ticks=6, **cam)
        for n, t in enumerate((3, 7, 11)):                                  # um golpe por foto: o começo, o acerto e a volta
            mede(f"4_{lado}_golpe{n}", clicar=["key.attack"], ticks=t, **cam)
            time.sleep(1.3)
    # a 1ª pessoa: parada, no golpe, com a mão vazia e com o escudo
    volta()
    olho = dict(olhar=longe, limpo=False, fov=70)
    mede("5_1a", camera="first_person", ticks=12, **olho)
    for n, t in enumerate((3, 6, 9, 13)):
        mede(f"5_1a_golpe{n}", clicar=["key.attack"], ticks=t, **olho)
        time.sleep(1.3)
    e.cmd(f"item replace entity {j} weapon.offhand with oldstories:ford_shield")
    mede("5_1a_escudo", teclas=["key.use"], ticks=10, **olho)
    mede("5_3a_escudo", camera="third_person_front", ticks=6, **cam)
    mede("5_solta", teclas=[], camera="first_person", ticks=6, **olho)
    e.cmd(f"item replace entity {j} weapon.offhand with air")
    e.cmd(f"item replace entity {j} weapon.mainhand with air")
    mede("5_1a_mao_vazia", ticks=14, **olho)
    mede("5_1a_construindo", clicar=[K + "toggle_combat"], ticks=20, **olho)     # só fora da luta o jogo desenha a mão vazia
    mede("5_1a_soco", clicar=["key.attack"], ticks=3, **olho)
    mede("5_1a_luta", clicar=[K + "toggle_combat"], ticks=10, **olho)
    e.cmd("effect clear @a minecraft:resistance")
    # o desgaste e o chão
    def gasto() -> int:
        r = re.search(r"wear: (\d+)", e.cmd(f"data get entity {j} Inventory[{{Slot:102b}}]"))
        return int(r[1]) if r else 0
    antes = gasto()
    e.cmd("summon husk 0.5 121 2.0 {Tags:[\"alvo\"],NoAI:1b,Silent:1b}")
    e.cmd(f"damage {j} 2 minecraft:mob_attack by @e[tag=alvo,limit=1]")
    time.sleep(0.5)
    h.confere("um golpe recebido gasta a peça", gasto() == antes + 1, (antes, gasto()))
    e.cmd("kill @e[tag=alvo]")
    time.sleep(2)                                                               # a fumaça de quem morreu
    e.cmd(f'summon item 0.5 121.2 3.2 {{PickupDelay:32767,Tags:["chao"],Item:{{id:"oldstories:{PECA}",count:1}}}}')
    mede("6_chao", olhar=[0.5, 121.4, 3.2], ticks=20, limpo=True, fov=50)
    e.cmd("kill @e[tag=chao]")
    # a bancada do ferreiro: a peça do corpo também refina, e quebrada sai dele
    for c in ("coins set 2000",):
        e.como(f"oldstories {c}")
    e.cmd(f"give {j} oldstories:corisco 30")
    e.cmd(f"item replace entity {j} armor.chest with oldstories:{PECA}[oldstories:equipment_state={{refine:7}}]")
    time.sleep(0.4)
    e.como("oldstories refine open")
    mede("7_bancada", limpo=False, fov=70, ticks=20)
    if "peca_38" in m["caderno"]:
        mede("7_bancada_peca", clique=[*m["caderno"]["peca_38"], 0], ticks=10)
    h.confere("a peça vestida está na bancada", "peca_38" in m["caderno"], sorted(m["caderno"]))
    e.cmd("lab refino 99")
    fogo = m["caderno"]["refinar"]
    mede("7_segura", arrastar=[*fogo, *fogo], segurar=True, ticks=9)               # o risco de quebrar pede segurar até o pavio acabar
    mede("7_bate", ticks=27)
    mede("7_depois", ticks=70)
    mede("7_fecha", fechar=True, ticks=6)
    h.confere("quebrada, sai do corpo", em(PEITO) is None and PECA in e.itens().values(), e.itens())
    h.fim()


def conjuntos(e: Estudio) -> None:
    """Os seis conjuntos de armadura (docs/REFINO.md 6.3): em manequins, de frente e de costas; no corpo, andando, correndo e no golpe; na 1ª pessoa; e a
    ficha de cada peça."""
    from ..pixel.__main__ import all_names, load
    h = _Hud(e)
    j, K = e.j, h.K
    sets: dict[str, dict[str, str]] = {}
    for n in all_names():
        meta = load(n).META
        if meta.get("set"):
            sets.setdefault(meta["set"], {})[meta["slot"]] = n
    LUGAR = ("feet", "legs", "chest", "head")
    for virado, nome in ((180, "frente"), (0, "costas"), (135, "lado")):
        for i, pecas in enumerate(sets.values()):
            itens = ",".join(f'{{id:"oldstories:{pecas[s]}",count:1}}' for s in LUGAR)
            e.cmd(f'summon armor_stand {i * 1.5 - 3.25} 121 5.5 {{Tags:["manequim"],ShowArms:1b,NoBasePlate:1b,Rotation:[{virado}f,0f],ArmorItems:[{itens}]}}')
        e.medir(f"0_{nome}", olhar=[0.5, 122.1, 5.5], camera="first_person", janela=[1920, 1080], fov=65, limpo=True, ticks=30)
        e.cmd("kill @e[tag=manequim]")
    for c in ("class set oldstories:warrior", "setlevel 12", "coins set 0"):
        e.como(f"oldstories {c}")
    for a in ("strength", "agility", "dexterity", "intelligence"):
        e.como(f"oldstories attribute {a} 12")
    e.cmd("effect give @a minecraft:resistance infinite 255 true")
    cam = dict(olhar=[0.5, 121.0, 12.0], limpo=True, fov=50)
    volta = lambda: e.cmd(f"tp {j} 0.5 121 0.5 0 0")
    for nome, pecas in sets.items():
        e.cmd(f"clear {j}")
        e.cmd(f"give {j} oldstories:{'scorched_staff' if nome in ('aprendiz', 'estrada') else 'iron_mace'}")
        for s in LUGAR:
            e.cmd(f"item replace entity {j} armor.{s} with oldstories:{pecas[s]}")
        volta()
        e.medir(f"1_{nome}_costas", camera="third_person_back", ticks=14, **cam)
        e.medir(f"1_{nome}_correndo", teclas=["key.forward", "key.sprint"], ticks=9, **cam)
        e.medir(f"1_{nome}_para", teclas=[], ticks=4, **cam)
        volta()
        e.medir(f"1_{nome}_frente", camera="third_person_front", ticks=10, **cam)
        e.medir(f"1_{nome}_agachado", teclas=["key.sneak"], ticks=8, **cam)
        e.medir(f"1_{nome}_solta", teclas=[], ticks=5, camera="first_person", olhar=[0.5, 122.4, 12.0], fov=70)
        e.medir(f"1_{nome}_1a", clicar=["key.attack"], ticks=5, olhar=[0.5, 122.4, 12.0], fov=70)
        time.sleep(0.6)
        vestido = {k: v for k, v in e.itens().items() if k >= 100}
        h.confere(f"{nome}: as quatro peças ficam no corpo", sorted(vestido.values()) == sorted(pecas.values()), vestido)
        m = e.medir(f"2_{nome}_ficha", clicar=[K + "backpack"], limpo=False, ticks=14)
        e.medir(f"2_{nome}_ficha", mouse=m["caderno"]["lugar_38"], ticks=8)
        e.medir(f"2_{nome}_fecha", fechar=True, ticks=3)
    h.fim()


CENAS = {"campeao_fim": campeao_fim, "camera_ombro": camera_ombro, "teclas_luta": teclas_luta, "duas_skills": duas_skills, "lugares": lugares, "caderno": caderno, "pagina_teclas": pagina_teclas, "hud": hud,
         "hud_mago": hud_mago, "estados": estados, "cajados": cajados, "gestos": gestos, "telas": telas, "conversa": conversa, "refino": refino,
         "ferraria": ferraria, "corisco": corisco, "sorteio": sorteio, "campeao_paga": campeao_paga, "tempera": tempera,
         "armadura": armadura, "conjuntos": conjuntos}


# As cenas que pedem um mundo de verdade em volta: o save de run-server/ de que se faz uma cópia (o do usuário não é aberto).
MUNDOS = {"conversa": "ensaio"}


class ServidorMundo(ServidorLab):
    """O servidor de laboratório numa cópia de um save, com vista mais longa."""

    def __init__(self, save: str):
        super().__init__()
        self.save = save

    def preparar(self, mundo_novo: bool) -> None:
        super().preparar(False)
        destino = RUN_LAB / "copia"
        shutil.rmtree(destino, ignore_errors=True)
        origem = RAIZ / "run-server" / self.save
        destino.mkdir(parents=True)
        shutil.copy2(origem / "level.dat", destino / "level.dat")
        for sub in ("region", "entities", "poi", "datapacks", "serverconfig", "oldstories"):
            if (origem / sub).is_dir():
                shutil.copytree(origem / sub, destino / sub)
        _escreve_propriedades(RUN_LAB / "server.properties", {"level-name": "copia", "view-distance": "10"}, "=")
        _escreve_propriedades(RUN_CLIENTE / "options.txt", {"renderDistance": "10"}, ":")


def _shaders(ligar: bool, cliente: Path = RUN_CLIENTE) -> None:
    """Sodium, Iris e o pacote de shaders do run/ do usuário, emprestados ao `cliente` só nesta rodada."""
    mods, pacotes = cliente / "mods", cliente / "shaderpacks"
    mods.mkdir(exist_ok=True)
    for velho in (*mods.glob("iris-*.jar"), *mods.glob("sodium-*.jar")):
        velho.unlink()
    if not ligar:
        return
    for jar in (*(RAIZ / "run/mods").glob("iris-*.jar"), *(RAIZ / "run/mods").glob("sodium-*.jar")):
        shutil.copy2(jar, mods / jar.name)
    pacotes.mkdir(exist_ok=True)
    escolhido = re.search(r"^shaderPack=(.+)$", (RAIZ / "run/config/iris.properties").read_text(encoding="utf-8"), re.M).group(1).strip()
    shutil.copy2(RAIZ / "run/shaderpacks" / escolhido, pacotes / escolhido)
    (cliente / "config").mkdir(exist_ok=True)
    (cliente / "config/iris.properties").write_text(f"enableShaders=true\nshaderPack={escolhido}\n", encoding="utf-8")


@contextmanager
def aberto(nome: str, mundo: str | None = None, shaders: bool = False):
    """O servidor e o cliente de laboratório ligados, com o jogador dentro: devolve o `Estudio`."""
    PASTA.mkdir(parents=True, exist_ok=True)
    for a in (*PASTA.glob("*.png"), PASTA / "sair", PASTA / "pedir.json"):
        a.unlink(missing_ok=True)
    preparar_pastas()
    _shaders(shaders)
    s = ServidorMundo(mundo) if mundo else ServidorLab()
    s.ligar()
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
        yield Estudio(s, jogador)
    finally:
        (PASTA / "sair").write_text("", encoding="utf-8")
        if proc is not None:
            try:
                proc.wait(timeout=40)
            except subprocess.TimeoutExpired:
                matar_arvore(proc)
        s.desligar()
        _shaders(False)


def rodar(nome: str, shaders: bool = False) -> list[Path]:
    with aberto(nome, MUNDOS.get(nome), shaders) as e:
        for cena in nome.split(","):
            CENAS[cena](e)
        return [f for f in e.fotos if f.exists()]
