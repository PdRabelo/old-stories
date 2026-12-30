"""Onde fica cada coisa. Vira o `layout.json` do pacote: a prévia e o jogo leem os mesmos números.

A tela é desenhada em 960x540 e ampliada pelo maior inteiro que couber na janela (2 em 1920x1080 e em 2560x1440, 1 em 1366x768).
Retângulo = [x, y, largura, altura]; ponto = [x, y]."""
from .papel import FITA_H, FITA_PASSO, FITA_W, FITA_Y, LIVRO, RAIO

E0, E1, D0, D1 = 70, 456, 488, 874                                               # as margens das duas páginas
CE, CD = (E0 + E1) // 2, (D0 + D1) // 2

LAYOUT = {
    "tela": [960, 540],
    "caderno": {
        "livro": list(LIVRO), "esquerda": [E0, 40, E1 - E0, 456], "direita": [D0, 40, D1 - D0, 456],
        "titulo_y": 48, "subtitulo_y": 78, "regua_y": 98,
        "fitas": {"x": 892, "y": FITA_Y, "passo": FITA_PASSO, "aberta": [FITA_W, FITA_H], "fechada": [FITA_W - 12, FITA_H], "simbolo": 26,
                  "ordem": ["personagem", "skills", "teclas", "diario", "oficios"], "prontas": 4},
    },
    "personagem": {
        "lugar": 40, "passo": 56, "rotulo_dy": 43,
        "corpo": {"cabeca": [E0 + 2, 112], "peito": [E0 + 2, 168], "pernas": [E0 + 2, 224], "pes": [E0 + 2, 280],
                  "amuleto": [E1 - 46, 112], "anel_1": [E1 - 46, 168], "anel_2": [E1 - 46, 224]},
        "maos": {"mao_direita": [CE - 142, 352, 46, 46], "mao_esquerda": [CE + 96, 352, 46, 46]},
        "modelo": {"caixa": [56, 60, 414, 312], "pes": [263, 332], "bloco": 104, "inclina": 13},
        "regua_y": 418, "numeros": [E0 + 48, 427, 97], "nivel": [E0 + 4, 474, 200], "atributos": [E1 - 140, 471, 138, 24],
    },
    "mochila": {
        "filtros": [D0 + 4, 75, 90, 20, 96], "lugares": [D0 + 4, 108, 42], "colunas": 9, "linhas": 3,
        "cinto_y": 246, "rapidos": [D0 + 4, 262, 44], "ferramentas": [D1 - 176, 262, 44], "tecla_dy": 43,
        "ficha": [D0, 330, 386, 132], "moedas": [D0 + 6, 471], "ocupados": [D1 - 4, 475],
    },
    "atributos": {
        "ordem": ["strength", "dexterity", "agility", "luck", "intelligence", "vitality"],                       # as pontas, pelo relógio
        "centro": [CD, 239], "raio": RAIO, "anel_minimo": 20, "nome_dx": 137, "nome_topo": 112, "nome_pe": 347, "mais": [26, 24],
        "ficha": [D0, 384, 386, 112],
    },
    "teclas": {
        "tecla": 46, "passo": 50, "inicio": [E0 + 26, 112], "recuos": [0, 24, 36, 60], "polegar_y": 312,
        "fileiras": ["12345", "QWER", "ASDF", "ZXCV"], "polegar": [312, 74, 168],                                          # y, largura do Alt e do espaço
        "mouse": [E1 - 92, 178, 76, 122], "dedos_y": 364, "caixa": [E0 + 5, 382], "fora": [E0 + 14, 412], "botoes_y": 471,
        "ficha": [D0, 362, 386, 112],
        "skills": [D0 + 16, 108, 62, 64], "skills_lugar": 44, "par_y": 248, "primeira": [D0 + 62, 264, 56, 56], "segunda": [D1 - 118, 264, 56, 56],
    },
    # A folha da luta é presa à janela: o que fica embaixo da mira ao meio, o chefe ao alto, o resto ao pé. A placa cresce com o número
    # de casas (9 ou 10), sempre no meio; as barras e o cinto acompanham.
    "luta": {
        "placa": [464, 66, 16], "casa": 44, "passo": 48, "grupos": [3, 3, 2, 1], "vao": 8, "casas_y": 472,           # y, altura, margem de dentro
        "tecla_dy": 36, "rato_dy": 34, "orelha": [25, -11], "estado": [-1, -11],
        "barras": [434, 20, 8, 16], "ar": [418, 12], "estados": [406, 23],                         # y, altura, recuo, vão; y, altura; y, passo
        "cinto": [20, 474, 40, 46], "aviso": [28, 512],                                            # vão até a placa, y, lado, passo; vão, y
        "arco": [448, 296], "conjuro": [420, 326, 120, 12], "usar_y": 346,
        "chefe": [14, 31, 65], "missao": [12, 118, 13], "aluguel": [10, 10], "alvo": [470, 100],                           # nome, espada, fase
        "oficina": [16, 434, 196, 96], "passo_y": 392, "recado_y": 376,
    },
}
