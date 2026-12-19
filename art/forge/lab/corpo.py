"""Os roteiros da suíte de conformidade do corpo (docs/LAB_COMBATE.md 4.8).

Cada roteiro é uma arena (blocos relativos à origem), um ponto de partida, a sequência de teclas (um quadro por tick)
e eventos externos. Aqui eles são escritos em segmentos ("anda 25 ticks com W"); `escrever()` expande para um quadro
por tick em art/forge/out/lab/corpo/roteiros/<id>.json, que o servidor e o cliente de laboratório leem.

Convenções do motor: yaw 0 olha para +z, yaw -90 para +x, yaw 90 para -x, yaw 180 para -z. O chão padrão é a
camada y = -1 (o pé fica em y = 0).
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

PASTA = Path(__file__).resolve().parents[1] / "out" / "lab" / "corpo"

TECLAS = {"w": "up", "s": "down", "a": "left", "d": "right", "j": "jump", "c": "sneak", "r": "sprint"}


def quadros(n: int, teclas: str = "", **extra) -> list[dict]:
    """n quadros iguais: `teclas` em letras (w s a d, j pulo, c agachar, r correr) e o resto como chave."""
    q = {TECLAS[c]: True for c in teclas}
    q.update(extra)
    return [dict(q) for _ in range(n)]


def um(teclas: str = "", **extra) -> list[dict]:
    return quadros(1, teclas, **extra)


def chao(x1: int = -24, z1: int = -24, x2: int = 24, z2: int = 24, y: int = -1,
         bloco: str = "minecraft:grass_block") -> list:
    return [x1, y, z1, x2, y, z2, bloco]


def caixa(x1, y1, z1, x2, y2, z2, bloco="minecraft:stone") -> list:
    return [x1, y1, z1, x2, y2, z2, bloco]


@dataclass
class Roteiro:
    id: str
    descricao: str
    quadros: list[dict]
    blocos: list[list] = field(default_factory=lambda: [chao()])
    inicio: tuple[float, float, float] = (0.5, 0.0, 0.5)
    yaw: float = 0.0
    eventos: list[dict] = field(default_factory=list)
    assentar: int = 20
    cauda: int = 30
    classe: str = "oldstories:mage"
    nivel: int = 1
    tags: tuple[str, ...] = ()

    def json(self) -> dict:
        return {
            "id": self.id,
            "descricao": self.descricao,
            "arena": {"blocos": self.blocos},
            "inicio": {"x": self.inicio[0], "y": self.inicio[1], "z": self.inicio[2], "yaw": self.yaw},
            "personagem": {"classe": self.classe, "nivel": self.nivel},
            "quadros": self.quadros,
            "eventos": self.eventos,
            "assentar": self.assentar,
            "cauda": self.cauda,
            "tags": list(self.tags),
        }


def golpe(t: int, de: tuple[float, float], knockback: float, lift: float = 0.0, push: str = "out",
          dano: float = 1.0) -> dict:
    """Um impacto de mob da forja no tick t: dano pelo hurt() real (com o 0,4 do motor) e o applyPush do mod, vindo
    de um atacante na posição relativa `de` (dx, dz) ao jogador naquele tick."""
    return {"t": t, "tipo": "golpe", "de": list(de), "knockback": knockback, "lift": lift, "push": push,
            "dano": dano}


# --- a suíte --------------------------------------------------------------------------------------------------------
def suite() -> list[Roteiro]:
    r: list[Roteiro] = []

    # andar ------------------------------------------------------------------------------------------------------
    q: list[dict] = []
    for d in ("w", "s", "a", "d", "wa", "wd", "sa", "sd"):
        q += quadros(25, d) + quadros(12)
    r.append(Roteiro("andar_8_direcoes", "anda 25 ticks em cada uma das 8 direções, parando 12 entre elas", q,
                     tags=("movimento",)))
    q = quadros(40, "w", yaw=37.5) + quadros(10, yaw=37.5) + quadros(40, "w", yaw=-120.0) + quadros(10, yaw=-120.0)
    q += [dict(up=True, yaw=-120.0 + 3.0 * i) for i in range(40)]           # vira andando
    r.append(Roteiro("andar_yaw_qualquer", "anda olhando para ângulos fora dos eixos e girando", q,
                     tags=("movimento",)))
    q = um("j") + quadros(25) + quadros(40, "j") + quadros(10)
    r.append(Roteiro("pulo_parado", "um pulo e depois pulo segurado (pulos seguidos)", q, tags=("movimento",)))

    # correr -----------------------------------------------------------------------------------------------------
    r.append(Roteiro("correr", "corre 60 ticks e solta", quadros(60, "wr") + quadros(20),
                     inicio=(0.5, 0.0, -16.5), blocos=[chao(-6, -20, 6, 24)], tags=("movimento",)))
    r.append(Roteiro("correr_pulando", "corre segurando o pulo", quadros(60, "wrj") + quadros(20),
                     inicio=(0.5, 0.0, -16.5), blocos=[chao(-6, -20, 6, 26)], tags=("movimento",)))
    r.append(Roteiro("correr_bate_parede", "corre contra uma parede: a corrida tem de parar na batida",
                     quadros(45, "wr") + quadros(15), blocos=[chao(-6, -10, 6, 12), caixa(-6, 0, 8, 6, 2, 8)],
                     inicio=(0.5, 0.0, -2.5), tags=("movimento", "colisao")))
    r.append(Roteiro("correr_raspando_parede", "corre 5° contra uma parede comprida: a batida é leve e a corrida "
                     "continua (regra do cliente)", quadros(50, "wr", yaw=-5.0) + quadros(10, yaw=-5.0),
                     blocos=[chao(-6, -14, 6, 24), caixa(2, 0, -14, 2, 2, 24)], inicio=(0.5, 0.0, -12.5),
                     yaw=-5.0, tags=("movimento", "colisao")))
    r.append(Roteiro("agachar_andando", "anda agachado e para na borda de um degrau (não cai agachado)",
                     quadros(10, "c") + quadros(50, "wc") + quadros(10), inicio=(0.5, 0.0, 2.5),
                     blocos=[chao(-6, -6, 6, 4), chao(-6, 5, 6, 12, y=-3)], tags=("movimento", "borda")))

    # relevo -----------------------------------------------------------------------------------------------------
    r.append(Roteiro("degrau_1", "anda contra um degrau de 1 bloco (não sobe), depois pula e sobe",
                     quadros(20, "w") + quadros(15, "wj") + quadros(15, "w") + quadros(5),
                     blocos=[chao(), caixa(-6, 0, 4, 6, 0, 12, "minecraft:stone")], tags=("relevo",)))
    escada = [chao()]
    for i in range(4):
        escada.append(caixa(-3, i, 3 + i, 3, i, 3 + i, "minecraft:oak_stairs[facing=south,half=bottom]"))
        if i > 0:
            escada.append(caixa(-3, 0, 3 + i, 3, i - 1, 3 + i, "minecraft:stone"))
    escada.append(caixa(-3, 0, 7, 3, 3, 12, "minecraft:stone"))
    r.append(Roteiro("escada", "sobe 4 degraus de escada andando", quadros(40, "w") + quadros(10),
                     blocos=escada, tags=("relevo",)))
    r.append(Roteiro("laje", "sobe uma laje e depois um bloco inteiro (dois meio-degraus)",
                     quadros(30, "w") + quadros(10),
                     blocos=[chao(), caixa(-3, 0, 3, 3, 0, 3, "minecraft:stone_slab[type=bottom]"),
                             caixa(-3, 0, 4, 3, 0, 10, "minecraft:stone")], tags=("relevo",)))
    for altura in (3, 5):
        r.append(Roteiro(f"queda_{altura}", f"sai andando de uma borda de {altura} blocos",
                         quadros(25, "w") + quadros(25),
                         blocos=[chao(-6, -6, 6, 2), chao(-6, 3, 6, 14, y=-1 - altura)],
                         tags=("relevo", "queda")))

    # esquiva ----------------------------------------------------------------------------------------------------
    q = []
    for d in ("w", "s", "a", "d", "wa", "wd", "sa", "sd", ""):
        q += quadros(4, d) + um(d, dodge=True) + quadros(6, d) + quadros(30)
    r.append(Roteiro("esquiva_chao_8", "esquiva no chão nas 8 direções e parado (para trás)", q,
                     tags=("esquiva",)))
    q = []
    for _ in range(3):
        q += um("wj") + quadros(5, "w") + um("w", dodge=True) + quadros(6, "w") + quadros(30)
    r.append(Roteiro("esquiva_ar", "pula andando e esquiva no ar (mantém o v.y)", q, tags=("esquiva",)))
    q = quadros(4, "w")
    for _ in range(8):
        q += um("w", dodge=True) + quadros(12, "w")
    q += quadros(30)
    r.append(Roteiro("esquiva_cadeia", "esquivas coladas na recarga: fadiga e stamina acabando (a visão do cliente "
                     "decide o impulso)", q, inicio=(0.5, 0.0, -20.5), blocos=[chao(-6, -24, 6, 40)],
                     tags=("esquiva", "stamina")))

    # empurrões --------------------------------------------------------------------------------------------------
    r.append(Roteiro("empurrao_parado", "parado, leva um golpe de 0,8 com lift 0,2 vindo de +x",
                     quadros(60), eventos=[golpe(10, (1.5, 0.0), 0.8, 0.2)], tags=("empurrao",)))
    r.append(Roteiro("empurrao_fraco", "parado, golpe de 0,35 sem lift (o chute do Ceifador)",
                     quadros(50), eventos=[golpe(10, (1.5, 0.0), 0.35)], tags=("empurrao",)))
    r.append(Roteiro("empurrao_andando_contra", "andando para +x, leva o golpe de frente e continua apertando W",
                     quadros(70, "w"), yaw=-90.0, inicio=(-6.5, 0.0, 0.5),
                     eventos=[golpe(20, (1.5, 0.0), 0.8, 0.2)], tags=("empurrao",)))
    r.append(Roteiro("empurrao_correndo", "correndo para +x, leva o golpe de frente", quadros(70, "wr"), yaw=-90.0,
                     inicio=(-14.5, 0.0, 0.5), eventos=[golpe(20, (1.5, 0.0), 0.8, 0.2)], tags=("empurrao",)))
    r.append(Roteiro("empurrao_ar", "pula e leva o golpe no ar", um("j") + quadros(59),
                     eventos=[golpe(5, (1.5, 0.0), 0.8, 0.2)], tags=("empurrao",)))
    r.append(Roteiro("empurrao_duplo", "dois golpes dentro da invulnerabilidade do motor e um depois dela",
                     quadros(80), eventos=[golpe(10, (1.5, 0.0), 0.5, 0.1), golpe(16, (1.5, 0.0), 0.5, 0.1),
                                           golpe(40, (1.5, 0.0), 0.5, 0.1)], tags=("empurrao", "invulneravel")))
    rampa = [chao()]
    for i in range(5):
        rampa.append(caixa(-3 - i, i, -3, -3 - i, i, 3, "minecraft:oak_stairs[facing=west,half=bottom]"))
        if i > 0:
            rampa.append(caixa(-3 - i, 0, -3, -3 - i, i - 1, 3, "minecraft:stone"))
    r.append(Roteiro("empurrao_rampa", "empurrado escada acima (para -x)", quadros(60), blocos=rampa,
                     eventos=[golpe(10, (1.5, 0.0), 0.9, 0.2)], tags=("empurrao", "relevo")))
    r.append(Roteiro("empurrao_esquiva", "esquiva para trás 2 ticks antes do golpe: a janela tem de engolir o "
                     "golpe", quadros(8) + um(dodge=True) + quadros(51), yaw=-90.0,
                     eventos=[golpe(10, (1.5, 0.0), 0.8, 0.2)], tags=("empurrao", "esquiva")))

    # combate do mago --------------------------------------------------------------------------------------------
    r.append(Roteiro("conjurar_andando", "anda e conjura a Explosão Arcana (10 ticks de conjuração): a lentidão",
                     um(combat=True) + quadros(19, "w") + um("w", skill=1) + quadros(40, "w") + quadros(10),
                     inicio=(0.5, 0.0, -14.5), tags=("skill",)))
    q = um(combat=True) + quadros(9)
    for yaw, pitch in ((0.0, 0.0), (45.0, -20.0), (-135.0, 30.0), (90.0, 60.0), (-60.0, -45.0)):
        q += quadros(10, yaw=yaw, pitch=pitch) + um(yaw=yaw, pitch=pitch, skill=0) + quadros(14, yaw=yaw, pitch=pitch)
    r.append(Roteiro("mira_skill", "mira para 5 ângulos e solta o Raio Arcano: a direção que o servidor vê", q,
                     tags=("skill", "mira")))
    q = um(combat=True) + quadros(9)
    for i in range(30):
        q += um(yaw=6.0 * i, pitch=-5.0, **({"skill": 0} if i == 10 else {}))
    q += quadros(20, yaw=180.0, pitch=-5.0)
    r.append(Roteiro("mira_girando", "solta o Raio Arcano girando 6° por tick: a mira que o servidor vê é a do "
                     "tick anterior?", q, tags=("skill", "mira")))

    # água -------------------------------------------------------------------------------------------------------
    r.append(Roteiro("agua_rasa", "anda por uma poça de 1 bloco", quadros(50, "w") + quadros(10),
                     blocos=[chao(), caixa(-4, -1, 4, 4, -1, 10, "minecraft:water"), chao(-4, 4, 4, 10, y=-2)],
                     tags=("agua",)))
    r.append(Roteiro("agua_funda", "entra numa água de 3 blocos, nada segurando o pulo e depois corre nadando",
                     quadros(30, "w") + quadros(30, "wj") + quadros(30, "wr") + quadros(10),
                     blocos=[chao(), caixa(-5, -3, 4, 5, -1, 20, "minecraft:water"), chao(-5, 4, 5, 20, y=-4)],
                     tags=("agua",)))

    # mob --------------------------------------------------------------------------------------------------------
    r.append(Roteiro("encontrao_mob", "anda contra um Lobo parado (sem IA): o empurrão de contato",
                     quadros(10) + quadros(40, "w") + quadros(20),
                     eventos=[{"t": 0, "tipo": "mob", "mob": "oldstories:wolf", "pos": [0.5, 0.0, 4.5],
                               "yaw": 180.0}], tags=("mob",)))
    return r


def escrever(pasta: Path = PASTA, so: list[str] | None = None) -> list[Roteiro]:
    """Escreve os roteiros expandidos (um quadro por tick). Devolve os escritos."""
    destino = pasta / "roteiros"
    destino.mkdir(parents=True, exist_ok=True)
    feitos = []
    for rot in suite():
        if so and rot.id not in so:
            continue
        (destino / f"{rot.id}.json").write_text(json.dumps(rot.json(), ensure_ascii=False), encoding="utf-8")
        feitos.append(rot)
    return feitos
