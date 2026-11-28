from forge.pixel.core import Sprite

META = dict(name="Espada da Guilda", kind="handheld", grip="handle", out="item/guild_sword.png",
            desc="Ferro comum, guarda de latão, cabo de couro. A arma de quem está começando.")


def build():
    s = Sprite("guild_sword")
    c = s.c
    # eixo da lâmina: diagonal x + y = 15, ponta em cima à direita
    blade = c.capsule((13, 2), (6, 9), 0.75) | c.at((14, 1))
    s.part("blade", blade, "hijk", depth=1.4, shine=("z", 1, (12, 2)))
    # fio central (sulco) mais escuro perto da guarda
    s.parts[-1].mark(c.capsule((10, 5), (7, 8), 0.2), -1)
    # guarda: faixa de 2 px perpendicular à lâmina
    guard = c.capsule((3, 7.5), (7.5, 12), 0.75)
    s.part("guard", guard, "lmno", depth=1.4)
    handle = c.capsule((4, 11.5), (2.5, 13), 0.75) - guard
    s.part("handle", handle, "abc", z=0.5, depth=1.0).mark(c.at((3, 12), (2, 13)), -1)
    s.part("pommel", c.ellipse((1.6, 13.6), 1.05), "mno", depth=1.2)
    return s
