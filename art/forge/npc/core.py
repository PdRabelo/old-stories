"""Forja de NPCs: skins de jogador (64x64) descritas em código.

Um NPC é um arquivo Python em `npcs/`. Ele descreve as peças de roupa e o corpo por **parte e face**
(`body`, `front`...), em coordenadas locais da face, e o motor faz a luz: topo mais claro, barriga
degradê de cima para baixo, quina escura e sombra de encaixe embaixo de cada parte. Cada pixel sai
como chave da paleta, então a trava de paleta vem da construção.

O NPC é desenhado com o modelo de jogador do jogo (`TexturedHumanoidRenderer`), o mesmo da skin de um
jogador: por isso a camada de fora (chapéu, jaqueta, mangas, calça) existe e dá para ter detalhe
assimétrico (bolsa num ombro só).

Coordenadas de face: x para a direita **da face** e y para baixo, começando em 0 no canto de cima.
"""
from __future__ import annotations

import numpy as np
from PIL import Image

from forge.pixel.core import COLORS, EMPTY, RAMPS

from .layout import BOXES, BY_NAME, FACE_GROUPS, FACES, GROUPS

SIZE = 64


def _names(parts):
    if isinstance(parts, str):
        parts = GROUPS.get(parts, [parts])
    out = []
    for p in parts:
        out += GROUPS.get(p, [p]) if isinstance(p, str) else [p]
    return out


def _faces(faces):
    if isinstance(faces, str):
        return list(FACE_GROUPS.get(faces, (faces,)))
    return list(faces)


class Skin:
    def __init__(self, name):
        self.name = name
        self.ramps: list[str] = []
        self.rampid = np.full((SIZE, SIZE), -1, int)
        self.val = np.zeros((SIZE, SIZE), float)
        self.forced = np.full((SIZE, SIZE), "", dtype="<U1")
        self.shaded = False
        self.keys = None
        # mapa fixo: para cada pixel, qual parte e qual face, e a posição dentro da face
        self.part_of = np.full((SIZE, SIZE), "", dtype=object)
        self.face_of = np.full((SIZE, SIZE), "", dtype=object)
        self.lx = np.zeros((SIZE, SIZE), int)
        self.ly = np.zeros((SIZE, SIZE), int)
        self.fw = np.ones((SIZE, SIZE), int)
        self.fh = np.ones((SIZE, SIZE), int)
        for box in BOXES:
            for face, (x, y, w, h) in box.rects().items():
                for j in range(h):
                    for i in range(w):
                        self.part_of[y + j, x + i] = box.name
                        self.face_of[y + j, x + i] = face
                        self.lx[y + j, x + i] = i
                        self.ly[y + j, x + i] = j
                        self.fw[y + j, x + i] = w
                        self.fh[y + j, x + i] = h

    # ------------------------------------------------------------------ interno
    def _ramp(self, ramp):
        keys = RAMPS.get(ramp, ramp) if isinstance(ramp, str) else ramp
        for k in keys:
            assert k in COLORS, f"{self.name}: chave fora da paleta: {k!r}"
        if keys not in self.ramps:
            self.ramps.append(keys)
        return self.ramps.index(keys), keys

    def _region(self, part, face, box=None):
        """(x, y, w, h) da face na textura."""
        b = BY_NAME[part]
        return b.rects()[face]

    def _mask(self, parts, faces, box=None):
        m = np.zeros((SIZE, SIZE), bool)
        for part in _names(parts):
            rects = BY_NAME[part].rects()
            for face in _faces(faces):
                x, y, w, h = rects[face]
                x0, y0, x1, y1 = x, y, x + w, y + h
                if box is not None:
                    bx0, by0, bx1, by1 = box
                    # a caixa é dada em coordenadas locais da face (inclusiva)
                    x0, y0 = x + max(bx0, 0), y + max(by0, 0)
                    x1, y1 = x + min(bx1 + 1, w), y + min(by1 + 1, h)
                if x1 > x0 and y1 > y0:
                    m[y0:y1, x0:x1] = True
        return m

    # ------------------------------------------------------------------ pintura
    def paint(self, parts, faces, ramp, level=0.5, box=None):
        """Pinta partes e faces inteiras (ou a caixa local `box=(x0, y0, x1, y1)`, inclusiva)."""
        rid, keys = self._ramp(ramp)
        m = self._mask(parts, faces, box)
        self.rampid[m] = rid
        self.val[m] = level * (len(keys) - 1)
        return self

    def band(self, parts, y0, y1, ramp, level=0.5, faces="sides"):
        """Faixa horizontal que dá a volta na parte (cinto, barra, cano da bota)."""
        return self.paint(parts, faces, ramp, level, box=(0, y0, 99, y1))

    def px(self, part, face, points, key):
        """Pixels soltos numa face (olho, fivela, botão)."""
        x, y, w, h = self._region(part, face)
        for i, j in points:
            if 0 <= i < w and 0 <= j < h:
                self.forced[y + j, x + i] = key
        return self

    def stencil(self, part, face, text, origin=(0, 0), keys=None):
        """Desenho em grade de caracteres numa face: cada letra é uma chave da paleta,
        espaço e '_' não mexem no pixel. `keys` troca letras por chaves (ex.: {'o': 'h'})."""
        x, y, w, h = self._region(part, face)
        keys = keys or {}
        for j, line in enumerate(text.strip("\n").splitlines()):
            for i, ch in enumerate(line):
                if ch in " _":
                    continue
                k = keys.get(ch, ch)
                px, py = origin[0] + i, origin[1] + j
                if 0 <= px < w and 0 <= py < h:
                    self.forced[y + py, x + px] = k
        return self

    def mark(self, parts, faces, delta, box=None):
        """Clareia (+) ou escurece (-) uma região já pintada, em passos de rampa."""
        m = self._mask(parts, faces, box) & (self.rampid >= 0)
        self.val[m] += delta
        return self

    def noise(self, parts, faces, amount=0.5, seed=1, box=None):
        """Textura: ruído por pixel em passos de rampa (tecido, pelo, pedra)."""
        m = self._mask(parts, faces, box) & (self.rampid >= 0)
        rng = np.random.default_rng(seed)
        self.val[m] += (rng.random(int(m.sum())) - 0.5) * 2 * amount
        return self

    # ------------------------------------------------------------------ atalhos
    def body_shape(self, ramp, level=0.5, parts="all", faces="all"):
        """Pinta o corpo inteiro de uma vez (ponto de partida de quase todo NPC)."""
        return self.paint(parts, faces, ramp, level)

    def face_features(self, eyes="h", white="g", brow=None, mouth=None, blush=None):
        """Olhos, sobrancelha e boca nas linhas padrão da skin de jogador (face 8x8)."""
        self.px("head", "front", [(2, 4), (6, 4)], white)
        self.px("head", "front", [(3, 4), (5, 4)], eyes)
        if brow:
            self.px("head", "front", [(2, 3), (3, 3), (5, 3), (6, 3)], brow)
        if mouth:
            self.px("head", "front", [(3, 6), (4, 6)], mouth)
        if blush:
            self.px("head", "front", [(1, 5), (7, 5)], blush)
        return self

    def hair(self, ramp, level=0.6, fringe=3, back=8, sides=4, nape=True):
        """Cabelo: topo inteiro, franja na frente, laterais e nuca."""
        self.paint("head", "top", ramp, level)
        self.paint("head", "back", ramp, level, box=(0, 0, 7, back - 1))
        self.paint("head", "front", ramp, level, box=(0, 0, 7, fringe - 1))
        for face in ("right", "left"):
            self.paint("head", face, ramp, level, box=(0, 0, 7, sides - 1))
        if nape:
            self.paint("head", "back", ramp, level * 0.8)
        return self

    def cloak(self, ramp, level=0.5, parts=("jacket",), hem=None):
        """Capa/jaqueta na camada de fora, com barra mais escura."""
        self.paint(parts, "all", ramp, level)
        if hem is not None:
            self.band(parts, hem, 99, ramp, level * 0.6)
        return self

    # ------------------------------------------------------------------ luz
    def shade(self, strength=1.0):
        """Luz padrão: topo claro, degradê de cima para baixo, quina escura e sombra no encaixe.
        Chamada pelo build automaticamente; não é para ser chamada duas vezes."""
        if self.shaded:
            return self
        self.shaded = True
        painted = self.rampid >= 0
        ys, xs = np.nonzero(painted)
        for y, x in zip(ys, xs):
            face = self.face_of[y, x]
            h = max(int(self.fh[y, x]) - 1, 1)
            w = max(int(self.fw[y, x]) - 1, 1)
            ly, lx = int(self.ly[y, x]), int(self.lx[y, x])
            d = 0.0
            if face == "top":
                d += 0.8
            elif face == "bottom":
                d -= 1.1
            else:
                d += 0.45 - 0.95 * (ly / h)          # degradê de cima para baixo
                if ly == h:
                    d -= 0.35                         # sombra do encaixe
                if lx in (0, w):
                    d -= 0.3                          # quina
            self.val[y, x] += d * strength
        return self

    # ------------------------------------------------------------------ saída
    def bake(self):
        keys = np.full((SIZE, SIZE), EMPTY, dtype="<U1")
        self.shade()
        idx = np.clip(np.rint(self.val), 0, None).astype(int)
        for rid, ramp in enumerate(self.ramps):
            m = self.rampid == rid
            if not m.any():
                continue
            take = np.minimum(idx, len(ramp) - 1)
            for y, x in np.argwhere(m):
                keys[y, x] = ramp[take[y, x]]
        forced = self.forced != ""
        keys[forced] = self.forced[forced]
        self.keys = keys
        return keys

    def image(self):
        keys = self.keys if self.keys is not None else self.bake()
        img = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
        px = img.load()
        for y in range(SIZE):
            for x in range(SIZE):
                k = keys[y, x]
                if k != EMPTY:
                    px[x, y] = (*COLORS[k], 255)
        return img

    def grid_text(self):
        keys = self.keys if self.keys is not None else self.bake()
        return "\n".join("".join(row) for row in keys)
