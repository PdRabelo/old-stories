"""Achado do rio (`river_keepsake`, ficha art/forge/fichas/conjunto_vau.md): o que o rio traz e o povo do Vau pendura
no salgueiro, com etiqueta, à espera de quem se lembre. Um bloco só, oito desenhos à escolha (`looks`):

    0 bota      atravessou o vau a pé e voltou sozinha; a sola abriu na pedra
    1 sapato    um só, de criança; é o mais velho da árvore: já trocaram o cordão, e a tinta da etiqueta quase saiu
    2 relógio   parou na hora em que entrou na água
    3 gaiola    chegou de porta aberta; ficou uma pena
    4 remo      a pá de um barco que ninguém deu por falta, com a faixa de tinta do dono
    5 chave     abre uma porta que ninguém daqui conhece; alguém amarrou lã para não a confundir
    6 boneca    presa pela mão, como era levada; a água apagou o rosto
    7 chaleira  ainda com a marca do fogo embaixo do limo

Ponto focal: a silhueta do objeto (exagerada, para se reconhecer a 8 blocos de baixo) e, claro contra tudo, a etiqueta
de papel, que é o sinal comum dos oito. Materiais lavados e uma cor apagada por peça. Desenhos em `_keepsakes.py`,
cordão e etiqueta em `_vau.py`.
"""
from . import _keepsakes as K

META = dict(name="Achado do Rio", name_en="River Keepsake", kind="shape", faces=["ceiling"], hang="cord", k=2, sound="wood",
            outline="bounds", collision=False, quantize="lab",
            looks=["bota", "sapato de criança", "relógio de bolso", "gaiola", "remo quebrado", "chave",
                   "boneca de pano", "chaleira"],
            sway=dict(amplitude=6.0, period=60, pivot=16.0,
                      sound=dict(id="minecraft:block.wood.hit", volume=0.15, pitch=1.4, chance=0.04)),
            desc="Objeto que o rio trouxe, pendurado com etiqueta à espera de quem se lembre dele.")


def model(m, face, variant):
    K.ALL[variant](m)
