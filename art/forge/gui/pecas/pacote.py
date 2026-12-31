"""O pacote: tudo que vai para `assets/oldstories/`, escrito em `out/gui/pecas/pack/`. A prévia lê daqui, e só daqui."""
from __future__ import annotations

import json
import shutil
from functools import lru_cache

from forge.gui.boss_bar import ART

from . import corpo, metal, papel, simbolos
from .layout import LAYOUT
from .pintura import Peca

SAIDA = ART / "forge" / "out" / "gui" / "pecas"
PACK = SAIDA / "pack"
SPRITES = PACK / "textures/gui/sprites"


def escrever():
    shutil.rmtree(PACK, ignore_errors=True)
    n = 0
    for pasta, pecas in (("caderno", papel.pecas()), ("luta", metal.pecas()), ("simbolo", simbolos.pecas())):
        d = SPRITES / pasta
        d.mkdir(parents=True)
        for nome, p in pecas.items():
            if pasta == "simbolo":                                              # sem margem: o jogo centra pelo tamanho
                p.im = p.im.crop(p.im.getbbox())
            p.im.save(d / f"{nome}.png")
            if p.mcmeta():
                (d / f"{nome}.png.mcmeta").write_text(json.dumps(p.mcmeta(), indent=2), encoding="utf-8")
            n += 1
    papel.caderno().im.save(PACK / "textures/gui/caderno.png")
    papel.livro_caixa().im.save(PACK / "textures/gui/livro_caixa.png")
    papel.livro_ferreiro().im.save(PACK / "textures/gui/livro_ferreiro.png")
    for d in ("font", "textures/font", "interface"):
        (PACK / d).mkdir(parents=True)
    corpo.atlas()[0].save(PACK / "textures/font/corpo.png")
    (PACK / "font/corpo.json").write_text(json.dumps(corpo.provider(), indent=2, ensure_ascii=False), encoding="utf-8")
    (PACK / "interface/layout.json").write_text(json.dumps(LAYOUT, indent=2), encoding="utf-8")
    return n


def instalar():
    """Leva o pacote para o mod, no lugar do que a forja pôs lá antes."""
    mod = ART.parent / "src/main/resources/assets/oldstories"
    for pasta in ("caderno", "luta", "simbolo"):
        shutil.rmtree(mod / "textures/gui/sprites" / pasta, ignore_errors=True)
    shutil.copytree(PACK, mod, dirs_exist_ok=True)
    return mod


@lru_cache(None)
def peca(nome) -> Peca:
    return Peca.ler(SPRITES / f"{nome}.png")


@lru_cache(None)
def layout():
    return json.loads((PACK / "interface/layout.json").read_text(encoding="utf-8"))


def poe(im, nome, x, y, w=None, h=None):
    im.alpha_composite(peca(nome).em(w, h), (int(x), int(y)))


def simbolo(im, nome, x, y, cor, alfa=255):
    """Centrado em (x, y)."""
    s = simbolos.tinge(peca(f"simbolo/{nome}").im, cor, alfa)
    c = s.getbbox()
    s = s.crop(c)
    im.alpha_composite(s, (int(x - s.width // 2), int(y - s.height // 2)))
