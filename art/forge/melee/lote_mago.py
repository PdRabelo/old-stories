"""A página única de aprovação do lote do Mago: junta as páginas de cada skill (out/melee/<id>/index.html) e os ícones.

    python -m forge.melee.lote_mago             -> art/forge/out/melee/mago_lote.html
    python -m forge.melee.lote_mago <id> ...    -> mago_lote_mudancas.html, só com essas
"""
import html
import sys

from .cena import ESTILO
from .lote_guerreiro import corpo
from .previa import OUT

RAMOS = {
    "Arcano": ("arcane_barrier", "arcane_blink"),
    "Terra": ("stone_lance", "tremor", "crush"),
    "Água": ("water_bubble",),
    "Ar": ("whirlwind",),
    "Fogo": ("burning",),
}


def main(so=()):
    if so:
        partes, saida = [corpo(s) for s in so], "mago_lote_mudancas.html"
    else:
        partes, saida = [f"<h1>{html.escape(r)}</h1>" + "".join(corpo(s) for s in skills) for r, skills in RAMOS.items()], "mago_lote.html"
    titulo = "Mago: o que mudou" if so else "Mago: as skills que faltavam"
    icones = "" if so else """ Fluxo de Mana e Concentração são passivas: só têm ícone.</p>
<h2>Ícones</h2><img src="../pixel/mago_lote_icones.png" alt="Os ícones dos 12 nós da árvore, dos estados e do Esmagar"><p>"""
    (OUT / saida).write_text(f"""<!doctype html><html lang="pt-br"><meta charset="utf-8">
<meta name="viewport" content="width=device-width"><title>{titulo}</title><style>{ESTILO}
summary{{cursor:pointer}}summary h2{{display:inline-block;margin:.4rem 0}}summary img{{width:64px;image-rendering:pixelated;vertical-align:middle}}
details{{border-bottom:1px solid #8884;padding:.3rem 0}}</style>
<h1>{titulo}</h1>
<p>Clique numa skill para abrir. Cada uma tem os vídeos com som, a câmera lenta e os sons sozinhos. Tremor de tela, luz do mundo, brilho e
o bloco de verdade só no jogo.{icones}</p>
{''.join(partes)}</html>""", encoding="utf-8")
    print(OUT / saida)


if __name__ == "__main__":
    main(sys.argv[1:])
