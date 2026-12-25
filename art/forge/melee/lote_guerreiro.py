"""A página única de aprovação do lote do Guerreiro: junta as páginas de cada skill (out/melee/<id>/index.html), os ícones e
os sons num só lugar.

    python -m forge.melee.lote_guerreiro        -> art/forge/out/melee/guerreiro_lote.html
"""
import html
import re

from .cena import ESTILO
from .previa import OUT

RAMOS = {
    "Escudo": ("shield_bash", "bulwark_advance", "riposte"),
    "Sacrifício": ("blood_strike", "hungry_blade", "last_breath"),
    "Ímpeto": ("hurl", "plow", "crushing_leap", "unshakable"),
}


def corpo(skill):
    """O miolo da página da skill, com os arquivos apontando para a pasta dela."""
    pag = OUT / skill / "index.html"
    if not pag.exists():
        return f"<h2 id='{skill}'>{skill}</h2><p>Ainda sem prévia.</p>"
    t = pag.read_text(encoding="utf-8").split("</style>", 1)[1].replace("</html>", "").replace("</body>", "")
    t = re.sub(r'src="(?!http|/|data:)([^"]+)"', rf'src="{skill}/\1"', t)
    t = t.replace("preload=\"auto\"", "preload=\"none\"").replace("preload=\"metadata\"", "preload=\"none\"")
    titulo = re.search(r"<h1.*?</h1>", t, re.S)
    resto = t.replace(titulo.group(0), "", 1) if titulo else t
    nome = titulo.group(0).replace("<h1", "<h2").replace("</h1>", "</h2>") if titulo else skill
    resto = re.sub(r"<(/?)h2", r"<\1h3", resto)
    # aberta só quando clicada: são mais de cem vídeos e câmeras lentas
    return f"<details id='{skill}'><summary>{nome}</summary>{resto}</details>"


def main():
    partes = []
    for ramo, skills in RAMOS.items():
        partes.append(f"<h1>{html.escape(ramo)}</h1>" + "".join(corpo(s) for s in skills))
    (OUT / "guerreiro_lote.html").write_text(f"""<!doctype html><html lang="pt-br"><meta charset="utf-8">
<meta name="viewport" content="width=device-width"><title>Guerreiro: as skills que faltavam</title><style>{ESTILO}
summary{{cursor:pointer}}summary h2{{display:inline-block;margin:.4rem 0}}summary img{{width:64px;image-rendering:pixelated;vertical-align:middle}}
details{{border-bottom:1px solid #8884;padding:.3rem 0}}</style>
<h1>Guerreiro: as skills que faltavam</h1>
<p>Clique numa skill para abrir. Cada arma tem o vídeo com som e a câmera lenta. Tremor, luz do mundo e o bloco de verdade só no jogo.</p>
<h2>Ícones</h2><img src="../pixel/guerreiro_lote_icones.png" alt="Os 12 ícones novos e os 5 antigos">
{''.join(partes)}</html>""", encoding="utf-8")
    print(OUT / "guerreiro_lote.html")


if __name__ == "__main__":
    main()
