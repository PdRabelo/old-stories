"""O linho de vela do Vau: a pintura que o Pano de Vela (bloco cheio) e o Pano Pendurado têm em comum.

Linho cru encerado, creme úmido. A costura é UMA por bloco, sempre no mesmo lugar: a beirada de um pano montada sobre a
do outro (um fio de luz na beirada, um de sombra embaixo dela) e o ponto de cordão grosso atravessando as duas.
"""
import numpy as np

# do vinco fundo à crista. Sombra que esfria um pouco, luz quente, sem branco
SAIL = [(134, 118, 96), (161, 143, 113), (187, 167, 132), (206, 186, 149), (221, 202, 164), (232, 215, 179),
        (240, 227, 195)]
# cordão do ponto: a corda do Vau, encerada (pouco mais escuro que o linho: de longe quase some)
STITCH = [(122, 101, 74), (146, 123, 91), (170, 148, 112)]
SEAM = 4                      # coluna (0..15) da beirada de cima da costura
# o ponto: (linha, começo em relação à beirada). O vão entre eles muda (3, 4, 3, 3, 3), como feito à mão
STITCHES = [(1, -1), (4, 0), (8, -1), (11, -1), (14, 0)]
