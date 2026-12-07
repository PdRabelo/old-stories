"""Espada curta de aço, "Gládio revenido" (O8-6 de docs/OFICIOS_FERRARIA.md, ficha fichas/item_steel_short_sword.md).
O Gládio de forja de short_sword.py (forma aprovada) em aço temperado em óleo: lâmina fria e mais clara que a de
ferro, fio polido quase branco e, no lugar da carepa escura da base, uma faixa de revenido (azul junto da guarda,
púrpura, bronze, palha junto do aço limpo) que segue a mesma borda irregular da carepa. A marca do ferreiro vira um
talho escuro sobre o revenido. Guarda, cabo e pomo iguais. É a assinatura do lingote de aço (fio polido + revenido).
Ícone e 3D com as mesmas rampas, k=2."""
from forge.core import Model
from forge.pixel.core import Sprite
from forge.pixel.items import short_sword as base

META = dict(base.META, name="Espada curta de aço", name_en="Steel Short Sword",
            out="item/steel_short_sword.png", compare=["iron_sword", "short_sword"], focus=(14, 17),
            desc="Aço temperado em óleo. Mais dura e mais fiel que a de ferro, com a marca de quem a forjou.")

#                 0         1         2         3         4         5         6         7
STEEL = base.cols("1e2632", "2e3a4a", "445468", "5e7086", "7e92a8", "a4b6c8", "cad8e2", "f0f6f8")
SCALE = base.cols("161a22", "222934", "323b48", "48525e")     # contorno da base (o tom de fora)
# revenido (a rampa do steel_ingot), luz e sombra de cada cor; índice 0 = junto do aço limpo
REVENIDO = [base.cols("dec076", "b89854"),       # palha
            base.cols("b8804e", "925e3a"),       # bronze
            base.cols("845882", "644068"),       # púrpura
            base.cols("5474b6", "3a548c")]       # azul
TALHO = base.cols("2a2430")[0]


def band(depth):
    """Ícone (faixa de 6 a 9 texels): 0 palha, 1-2 bronze, o resto azul. Sem púrpura: em tão pouco espaço, quatro
    cores viraram confete."""
    return 0 if depth <= 0 else 1 if depth <= 2 else 3


def band3d(depth):
    """3D (fileiras de 0,5 px, até 12): palha, bronze, púrpura numa fileira só e azul só junto da guarda."""
    return 0 if depth <= 1 else 1 if depth <= 5 else 2 if depth == 6 else 3


# ---------------------------------------------------------------- ícone
def icon_pixels():
    px = base.icon_pixels(STEEL, SCALE)
    ox, oy = base.ORIGIN
    for (x, y) in list(px):
        a, b = (x - ox) - (y - oy), (x + 0 - ox) + (y - oy)
        w = base.ICON_HALF.get(a)
        if w is None or abs(b) > w:
            continue
        top = base.ICON_SCALE.get(b, 7)
        if w - abs(b) >= 1 and a <= top:                         # a região que era carepa
            lit = b < 0
            px[(x, y)] = tuple(int(v) for v in REVENIDO[band(top - a)][0 if lit else 1])
            if (a, b) in base.ICON_MARK:
                px[(x, y)] = tuple(int(v) for v in TALHO)
    return px


def build():
    s = Sprite("steel_short_sword", size=32, color="free", focus=META["focus"], max_colors=32)
    return base.draw_icon(s, icon_pixels())


# ---------------------------------------------------------------- 3D
def blade_rgb(X, Y):
    i, j, s = base.texel(X, Y)
    d = base.HALF[j] - 1 - i
    if d >= 1:
        top = base.SCALE_H[s][min(d - 1, 2)]
        if j < top:
            if (j, i if s > 0 else -1 - i) in base.MARK:
                return TALHO
            return REVENIDO[band3d(top - 1 - j)][0 if s > 0 else 1]
    return base.blade_rgb(X, Y, STEEL, SCALE)


def model3d():
    m = Model("steel_short_sword", texture=128, k=2, color="free")
    m.bone("root")
    base.sym(m, "sheet", 2.5, (0, base.LEN), 0.25, base.layer(blade_rgb, 0))
    base.sym(m, "body", 2.0, (0, base.LEN - 1.5), 0.5, base.layer(blade_rgb, 1))
    base.sym(m, "spine", 0.5, (4.0, base.LEN - 3.0), 0.75, base.layer(blade_rgb, 1, jmin=8, jmax=base.N - 6, maxcol=1))
    base.hilt_boxes(m)
    return dict(model=m, hold="blade", grip=(0, -4.0, 0), display=None)
