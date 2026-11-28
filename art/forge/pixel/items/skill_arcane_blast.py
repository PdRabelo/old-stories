from forge.pixel.core import Sprite

META = dict(name="Explosão Arcana", name_en="Arcane Blast", kind="skill", out="item/skill_arcane_blast.png", min_extent=14,
            desc="Ícone de skill (arcana, área): anel de Véu em volta de um núcleo de Lume.")


def build():
    s = Sprite("skill_arcane_blast")
    c = s.c
    s.part("badge", c.rect(1, 1, 14, 14), "0tv", profile="bevel", depth=1.0, cast=False,
           levels=[0.1, 0.75])
    # anel da explosão: a área do efeito (raio 3 no jogo) lê-se como uma coroa grande
    ring = c.ellipse((8.0, 8.0), 5.4) - c.ellipse((8.0, 8.0), 3.6)
    s.part("ring", ring, "tuv", depth=1.2, sep="ink", shine=("w", 1, (5.2, 4.4)))
    # núcleo de Lume no meio do anel
    s.part("core", c.ellipse((8.0, 8.0), 2.2), "uvw", depth=1.6, sep="ink")
    s.parts[-1].mark(c.ellipse((8.0, 8.0), 0.9), "w")
    return s
