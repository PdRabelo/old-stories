"""As arenas sintéticas da F3 (docs/LAB_COMBATE.md 5.3).

Cada arena é um terreno de 49 × 49 (de -24 a 24 em x e z, relativo à origem da vaga) cercado por uma parede de 14 de
altura, para o empurrão não jogar ninguém para fora. O chão padrão é a camada y = -1 (o pé fica em y = 0). Cada uma
testa uma coisa do mob: subir degrau, achar caminho em volta, passar em vão baixo, água, linha de visão.

`escrever()` grava out/lab/arenas/<id>.json, que o servidor de laboratório lê (com.oldstories.lab.luta.Arena).
Pontos: `bot` (onde o bot começa), `mobs` (o principal e o bando), `pontos` (o percurso do andarilho), `centro`.
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

PASTA = Path(__file__).resolve().parents[1] / "out" / "lab" / "arenas"
R = 24                      # meio lado do terreno
PAREDE = 14                 # altura da parede (com 7, o Vigia passava voando por cima e a luta parava)
GRAMA = "minecraft:grass_block"
PEDRA = "minecraft:stone"
TIJOLO = "minecraft:stone_bricks"
AGUA = "minecraft:water"
TERRA = "minecraft:dirt"


def caixa(x1, y1, z1, x2, y2, z2, bloco=PEDRA) -> list:
    return [x1, y1, z1, x2, y2, z2, bloco]


def paredes() -> list[list]:
    a = R + 1
    return [caixa(-a, 0, -a, a, PAREDE - 1, -a, TIJOLO), caixa(-a, 0, a, a, PAREDE - 1, a, TIJOLO),
            caixa(-a, 0, -a, -a, PAREDE - 1, a, TIJOLO), caixa(a, 0, -a, a, PAREDE - 1, a, TIJOLO),
            caixa(-a, -5, -a, a, -2, a, TERRA)]          # chão maciço embaixo de tudo (buracos e piscinas cavam)


def chao(y: int = -1, bloco: str = GRAMA) -> list:
    return caixa(-R, y, -R, R, y, R, bloco)


@dataclass
class Arena:
    id: str
    descricao: str
    testa: str
    blocos: list[list]
    bot: tuple[float, float, float] = (0.5, 0.0, -7.5)
    mobs: list[tuple[float, float, float]] = field(default_factory=lambda: [(0.5, 0.0, 6.5), (3.5, 0.0, 7.5),
                                                                            (-2.5, 0.0, 7.5), (0.5, 0.0, 9.5)])
    pontos: list[tuple[float, float, float]] = field(default_factory=lambda: [
        (-12.5, 0, -12.5), (12.5, 0, -12.5), (12.5, 0, 12.5), (-12.5, 0, 12.5)])
    centro: tuple[float, float, float] = (0.5, 0.0, 0.5)
    raio: int = R                                          # meio lado do chão em que se luta (o salão é menor que a vaga)

    def json(self) -> dict:
        return {"id": self.id, "descricao": self.descricao, "testa": self.testa,
                "blocos": paredes() + self.blocos, "bot": list(self.bot), "mobs": [list(m) for m in self.mobs],
                "pontos": [list(p) for p in self.pontos], "centro": list(self.centro), "raio": self.raio}


def _mobs_em(y: float) -> list[tuple[float, float, float]]:
    return [(0.5, y, 6.5), (3.5, y, 7.5), (-2.5, y, 7.5), (0.5, y, 9.5)]


def todas() -> list[Arena]:
    a: list[Arena] = []
    a.append(Arena("plano", "chão plano de grama", "a luta sem terreno: a referência das outras", [chao()]))

    # degrau de 1 bloco atravessando a arena: o lado do mob fica 1 acima
    a.append(Arena("degrau1", "degrau de 1 bloco atravessando a arena (o mob em cima)",
                   "subir e descer degrau de 1 perseguindo",
                   [chao(), caixa(-R, 0, 2, R, 0, R, GRAMA)], mobs=_mobs_em(1.0),
                   pontos=[(-12.5, 0, -10.5), (12.5, 0, -10.5), (12.5, 1, 12.5), (-12.5, 1, 12.5)]))

    # degrau de 2: só se sobe pela escada de 1 em 1 na ponta leste (x 19..24)
    d2 = [chao(), caixa(-R, 0, 2, 18, 1, R, GRAMA), caixa(19, 0, -1, R, 0, 1, GRAMA), caixa(19, 0, 2, R, 1, R, GRAMA)]
    a.append(Arena("degrau2", "degrau de 2 blocos atravessando a arena; a subida é um degrau de 1 na ponta leste",
                   "não sobe degrau de 2; acha o caminho pela subida da ponta", d2, mobs=_mobs_em(2.0),
                   pontos=[(-12.5, 0, -10.5), (21.5, 0, -10.5), (21.5, 2, 12.5), (-12.5, 2, 12.5), (21.5, 2, 12.5),
                           (21.5, 0, -10.5)]))

    # rampa: o chão sobe 1 bloco a cada 3, de z = -3 até z = 6 (4 degraus), e fica alto até a parede
    rampa = [chao()]
    for i in range(4):
        z1 = -3 + 3 * i
        rampa.append(caixa(-R, 0, z1, R, i, R, GRAMA))
    a.append(Arena("rampa", "encosta em degraus de 1 bloco a cada 3 (sobe 4 até o fundo)",
                   "perseguir subindo e descendo encosta; golpes em desnível", rampa,
                   mobs=[(0.5, 4.0, 12.5), (3.5, 4.0, 13.5), (-2.5, 4.0, 13.5), (0.5, 4.0, 15.5)],
                   pontos=[(-12.5, 0, -12.5), (12.5, 0, -12.5), (12.5, 4, 15.5), (-12.5, 4, 15.5)]))

    # borda: platô de 3 de altura na metade de trás; o mob nasce na beira; descida em escada na ponta oeste
    borda = [chao(), caixa(-R, 0, -R, R, 2, 3, GRAMA)]
    for i in range(2):
        borda.append(caixa(-R, 0, 4 + i, -20, 1 - i, 4 + i, GRAMA))
    a.append(Arena("borda", "platô de 3 blocos na metade de trás; bot e mob em cima, o mob perto da beira; escada "
                   "na ponta oeste", "queda involuntária (mob ou bot empurrado da beira); voltar pelo caminho",
                   borda, bot=(0.5, 3.0, -9.5), mobs=[(0.5, 3.0, 0.5), (3.5, 3.0, 1.5), (-2.5, 3.0, 1.5),
                                                       (0.5, 3.0, -1.5)],
                   pontos=[(-12.5, 3, -12.5), (12.5, 3, -12.5), (12.5, 3, 1.5), (-21.5, 3, 1.5), (-21.5, 0, 9.5),
                           (12.5, 0, 12.5), (-21.5, 0, 9.5), (-21.5, 3, 1.5)]))

    # buraco: um poço de 7 × 7 e 3 de fundo entre os dois
    buraco = [chao(), caixa(-3, -3, -3, 3, -1, 3, "minecraft:air")]
    a.append(Arena("buraco", "poço de 7 × 7 e 3 de fundo no meio, entre o bot e o mob",
                   "contornar o buraco; cair nele e sair", buraco,
                   pontos=[(-8.5, 0, -8.5), (8.5, 0, -8.5), (8.5, 0, 8.5), (-8.5, 0, 8.5)]))

    # pilares 2 × 2 de 4 de altura numa grade de 6
    pil = [chao()]
    for x in range(-18, 19, 6):
        for z in range(-18, 19, 6):
            if (x, z) in ((0, -6), (0, 6), (0, 0)):
                continue     # deixa a reta bot-mob livre no começo
            pil.append(caixa(x - 1, 0, z - 1, x, 3, z, PEDRA))
    a.append(Arena("pilares", "pilares de 2 × 2 e 4 de altura numa grade de 6 blocos",
                   "linha de visão e caminho entre obstáculos; perder o alvo atrás de pilar", pil,
                   pontos=[(-15.5, 0, -15.5), (15.5, 0, -3.5), (-15.5, 0, 3.5), (15.5, 0, 15.5)]))

    # corredor: 3 de largura ao longo de z, paredes de 4
    cor = [chao(), caixa(-R, 0, -R, -2, 3, R, PEDRA), caixa(2, 0, -R, R, 3, R, PEDRA)]
    a.append(Arena("corredor", "corredor de 3 blocos de largura ao longo da arena",
                   "mob largo em lugar estreito; golpe de arco largo contra parede; sem espaço para fugir de lado",
                   cor, bot=(0.5, 0.0, -9.5), mobs=[(0.5, 0.0, 6.5), (0.5, 0.0, 9.5), (0.5, 0.0, 12.5),
                                                    (0.5, 0.0, 15.5)],
                   pontos=[(0.5, 0, -20.5), (0.5, 0, 20.5)], centro=(0.5, 0.0, 0.5)))

    # teto baixo: uma faixa de teto a 2 de altura atravessando a arena, com passagem alta nas pontas (x 19..24)
    teto = [chao(), caixa(-18, 2, -3, 18, 2, 3, PEDRA)]
    a.append(Arena("teto_baixo", "faixa de teto a 2 blocos do chão atravessando o meio (passagem livre nas pontas)",
                   "mob alto contra vão de 2; dar a volta pelas pontas", teto,
                   pontos=[(-12.5, 0, -12.5), (0.5, 0, -0.5), (12.5, 0, 12.5), (0.5, 0, -0.5)]))

    # água rasa: piscina de 1 de fundo no meio
    rasa = [chao(), caixa(-8, -1, -4, 8, -1, 4, AGUA)]
    a.append(Arena("agua_rasa", "piscina de 1 bloco de fundo (17 × 9) entre o bot e o mob",
                   "andar e golpear na água rasa", rasa,
                   pontos=[(-12.5, 0, -8.5), (0.5, 0, -0.5), (12.5, 0, 8.5), (0.5, 0, -0.5)]))

    # água funda: piscina de 3 de fundo no meio
    funda = [chao(), caixa(-8, -3, -4, 8, -1, 4, AGUA)]
    a.append(Arena("agua_funda", "piscina de 3 blocos de fundo (17 × 9) entre o bot e o mob",
                   "nadar, perder o alvo na água, sair dela", funda,
                   pontos=[(-12.5, 0, -8.5), (0.5, -1, -0.5), (12.5, 0, 8.5), (0.5, -1, -0.5)]))

    # árvores: troncos de 5 com copa de 5 × 5 em duas camadas (vão de 2 a 3 embaixo da copa)
    arv = [chao()]
    for (x, z) in [(-10, -12), (8, -10), (-14, 4), (12, 2), (-4, 14), (6, 16), (-18, -20), (18, 18), (4, -2)]:
        arv.append(caixa(x, 0, z, x, 4, z, "minecraft:oak_log"))
        arv.append(caixa(x - 2, 2, z - 2, x + 2, 3, z + 2, "minecraft:oak_leaves[persistent=true]"))
        arv.append(caixa(x - 1, 4, z - 1, x + 1, 5, z + 1, "minecraft:oak_leaves[persistent=true]"))
        arv.append(caixa(x, 2, z, x, 4, z, "minecraft:oak_log"))
    a.append(Arena("arvores", "bosque: troncos com copa baixa (2 blocos de vão sob as folhas)",
                   "caminho entre troncos; mob alto sob copa; perder o alvo atrás de árvore", arv,
                   pontos=[(-12.5, 0, -12.5), (12.5, 0, -12.5), (12.5, 0, 12.5), (-12.5, 0, 12.5)]))
    # vau: água de 1 de fundo na arena toda, com poços de 3 (o bocudo só briga com quem está na água)
    vau = [caixa(-R, -2, -R, R, -2, R, GRAMA), caixa(-R, -1, -R, R, -1, R, AGUA)]
    for (x, z) in [(-12, -10), (10, -8), (-9, 9), (12, 11), (0, 14)]:
        vau.append(caixa(x - 3, -4, z - 3, x + 3, -2, z + 3, AGUA))
    a.append(Arena("vau", "travessia de água rasa (1 bloco) com poços de 3 de fundo", "o cardume no raso", vau,
                   bot=(0.5, -1.0, -7.5), mobs=[(0.5, -1.0, 6.5), (3.5, -1.0, 7.5), (-2.5, -1.0, 7.5), (0.5, -1.0, 9.5)],
                   pontos=[(-12.5, -1, -12.5), (12.5, -1, -12.5), (12.5, -1, 12.5), (-12.5, -1, 12.5)],
                   centro=(0.5, -1.0, 0.5)))
    a.append(Arena("salao_campeao", "o salão do Campeão: 25 × 25, pé-direito 8, quatro pilares até o teto, degrau de 1, degrau "
                   "de 2 e o patamar do fundo", "a luta do Campeão Caído no lugar dela (R9); a mesma obra que "
                   "`python -m forge lab salao` põe no jogo", [chao()] + salao(), bot=(0.5, 0.0, -9.5),
                   mobs=[(0.5, 1.0, 10.5), (3.5, 0.0, 6.5), (-2.5, 0.0, 6.5), (0.5, 0.0, 4.5)],
                   pontos=[(-7.5, 0, -7.5), (7.5, 0, -7.5), (7.5, 0, 6.5), (-7.5, 0, 6.5)], raio=SALAO))
    return a


# --- o salão do Campeão (docs/CAMPEAO_REFORMA.md R9) -------------------------------------------------------------
SALAO = 12                  # meio lado de dentro: 25 × 25
SALAO_ALTO = 8              # pé-direito livre


def salao() -> list[list]:
    """O salão, relativo ao centro do chão dele (o pé em y = 0). O fundo, onde o Campeão espera, é +z.

    Cada peça testa uma coisa: os pilares vão até o teto (ele tem de subir neles sem topo livre), o degrau de 1 a oeste
    e o de 2 a leste (quem sobe não pode ficar a salvo), o patamar do fundo (a estátua espera em cima)."""
    n, t = SALAO, SALAO_ALTO
    m = n + 1
    casco = "minecraft:deepslate_bricks"
    return [
        caixa(-m, -1, -m, m, -1, m, "minecraft:stone_bricks"),
        caixa(-1, -1, -n, 1, -1, n, "minecraft:polished_andesite"),          # a passadeira, da porta ao patamar
        caixa(-m, 0, -m, m, t, -m, casco), caixa(-m, 0, m, m, t, m, casco),
        caixa(-m, 0, -m, -m, t, m, casco), caixa(m, 0, -m, m, t, m, casco),
        caixa(-m, t, -m, m, t, m, "minecraft:dark_oak_planks"),
        *[caixa(x, 0, z, x + 1, t - 1, z + 1, "minecraft:polished_deepslate") for x in (-7, 6) for z in (-6, 4)],
        caixa(-n, 0, -7, -n + 2, 0, 2, "minecraft:stone_bricks"),            # oeste: degrau de 1
        caixa(n - 2, 0, -7, n, 1, 2, "minecraft:stone_bricks"),              # leste: degrau de 2
        caixa(n - 2, 0, 3, n, 0, 3, "minecraft:stone_bricks"),               # e a subida dele
        caixa(-4, 0, n - 3, 4, 0, n, "minecraft:polished_andesite"),         # o patamar
        *[caixa(x, t - 1, z, x, t - 1, z, "minecraft:light[level=13]") for x in (-9, -3, 3, 9) for z in (-9, -3, 3, 9)],
    ]


FUNCOES = Path(__file__).resolve().parents[3] / "src/main/resources/data/oldstories/function/teste"
CHEFE = "@e[type=oldstories:geo_rpg_mob,distance=..60]"


def funcoes() -> dict[str, list[str]]:
    """O salão e os atalhos da luta como funções do jogo (`/function oldstories:teste/<nome>`)."""
    mob = json.loads((FUNCOES.parents[1] / "oldstories/mob/fallen_champion.json").read_text(encoding="utf-8"))
    vida = mob["health"]
    fases = [f["health_fraction"] for f in mob["model"]["boss"]["phases"]]
    n, t = SALAO + 1, SALAO_ALTO
    rel = lambda v: f"~{v}" if v else "~"
    fill = lambda c: "fill " + " ".join(rel(v) for v in c[:6]) + f" {c[6]}"
    diga = lambda txt: "tellraw @s " + json.dumps({"text": txt, "color": "gray"}, ensure_ascii=False)
    aqui = "# Gerado por `python -m forge lab salao` (art/forge/lab/arenas.py). Não edite à mão."
    vidas = lambda x: [f"execute as {CHEFE} run data merge entity @s {{Health:{x}f}}"]
    return {
        "salao_campeao": [aqui, "# Ergue o salão em volta de quem chama, com o chão embaixo dos pés: chame no ar, longe de tudo.",
                          f"fill ~-{n} ~-1 ~-{n} ~{n} ~{t} ~{n} minecraft:air", *[fill(c) for c in salao()],
                          "tp @s ~ ~ ~-9 0 0",
                          diga("Salão pronto. Suba no patamar do fundo, /oldstories spawn oldstories:fallen_champion, e volte à porta.")],
        "salao_campeao_apagar": [aqui, "# Chame do centro do salão (o mesmo ponto em que ele foi erguido).",
                                 f"fill ~-{n} ~-1 ~-{n} ~{n} ~{t} ~{n} minecraft:air"],
        "campeao_fase2": [aqui, "# Deixa o Campeão logo abaixo da vida da fase 2 (a sombra e os soldados voltam à vida cheia).",
                          *vidas(int(vida * fases[0]) - 1)],
        "campeao_fase3": [aqui, "# Logo abaixo da vida da fase 3. Da fase 1, ele passa pela 2 antes.", *vidas(int(vida * fases[1]) - 1)],
        "campeao_fim": [aqui, "# Um de vida: o próximo golpe que passar pela guarda leva ao fim ajoelhado.", *vidas(1)],
    }


def escrever_funcoes() -> list[Path]:
    FUNCOES.mkdir(parents=True, exist_ok=True)
    out = []
    for nome, linhas in funcoes().items():
        arq = FUNCOES / f"{nome}.mcfunction"
        arq.write_text("\n".join(linhas) + "\n", encoding="utf-8", newline="\n")
        out.append(arq)
    return out


def escrever() -> list[Arena]:
    PASTA.mkdir(parents=True, exist_ok=True)
    feitas = todas()
    for ar in feitas:
        (PASTA / f"{ar.id}.json").write_text(json.dumps(ar.json(), ensure_ascii=False, indent=1), encoding="utf-8")
    return feitas


def ids() -> list[str]:
    return [a.id for a in todas()]
