"""Folhas de prévia dos cartazes. Simulação 2D de frente: sem luz do jogo, perspectiva nem filtragem."""
from PIL import Image, ImageDraw, ImageFont

from . import font, portraits
from .compose import poster, wrap_name
from .icons import ICONES, icone
from .kinds import KINDS

try:
    _F = ImageFont.truetype("arial.ttf", 17)
    _FB = ImageFont.truetype("arialbd.ttf", 21)
except OSError:
    _F = _FB = ImageFont.load_default()


def _up(img, k):
    return img.resize((img.width * k, img.height * k), Image.NEAREST)


def wall(blocks_w, blocks_h, name="spruce_planks", floor=None):
    def tile(n):
        return portraits.vanilla_png(f"textures/block/{n}.png").crop((0, 0, 16, 16)).resize((96, 96), Image.NEAREST)
    img = Image.new("RGBA", (blocks_w * 96, blocks_h * 96))
    base, low = tile(name), tile(floor) if floor else None
    for y in range(blocks_h):
        for x in range(blocks_w):
            img.paste(low if low is not None and y == blocks_h - 1 else base, (x * 96, y * 96))
    return img


def hang(target, sheet_img, x, y):
    shadow = Image.new("RGBA", sheet_img.size, (0, 0, 0, 0))
    shadow.paste((0, 0, 0, 95), (0, 0), sheet_img.getchannel("A"))
    target.alpha_composite(shadow, (x + 3, y + 3))
    target.alpha_composite(sheet_img, (x, y))


def mounted(sheet_img, blocks_h, zoom=3, wall_name="spruce_planks"):
    w = wall(1, blocks_h, wall_name)
    hang(w, sheet_img, (96 - sheet_img.width) // 2, (w.height - sheet_img.height) // 2)
    return _up(w, zoom)


def sheet(heading, cells, path, sub="", cols=None):
    pad = 24
    cols = cols or len(cells)
    rows = [cells[i:i + cols] for i in range(0, len(cells), cols)]
    cw = [max([max(i.width, int(_F.getlength(lab))) for lab, i in rows_i] or [0]) for rows_i in zip(*rows[:1])]
    cell_w = max(max(i.width, int(_F.getlength(lab))) for lab, i in cells)
    total_w = max(cell_w * cols + pad * (cols + 1), int(_FB.getlength(heading)) + 2 * pad,
                  int(_F.getlength(sub)) + 2 * pad)
    total_h = 70 + sum(max(i.height for _, i in r) + 40 for r in rows)
    out = Image.new("RGB", (total_w, total_h), (30, 28, 26))
    d = ImageDraw.Draw(out)
    d.text((pad, 10), heading, font=_FB, fill=(240, 230, 205))
    d.text((pad, 40), sub, font=_F, fill=(170, 160, 140))
    y = 70
    for row in rows:
        for c, (label, img) in enumerate(row):
            x = pad + c * (cell_w + pad)
            d.text((x, y), label, font=_F, fill=(225, 210, 180))
            out.paste(img.convert("RGB"), (x, y + 26))
        y += max(i.height for _, i in row) + 40
    out.save(path)


def _swatch(img, paper_rgb=(216, 188, 136), zoom=4):
    bg = Image.new("RGBA", (76, 68), (*paper_rgb, 255))
    bg.alpha_composite(img, ((76 - img.width) // 2, (68 - img.height) // 2))
    return _up(bg, zoom)


def icons(path):
    cells = [(label, _swatch(icone(ident))) for ident, (label, _) in ICONES.items()]
    items = (("item: couro", "leather"), ("item: trigo", "wheat"), ("item: osso", "bone"),
             ("item: barra de ferro", "iron_ingot"))
    from .icons import icone_de_item
    cells += [(label, _swatch(icone_de_item(portraits.vanilla_png(f"textures/item/{n}.png")))) for label, n in items]
    sheet("Ícones (tinta sépia)", cells, path, "Os quatro últimos são a textura do próprio item (tipo Coleta).", cols=4)


def portraits_sheet(path):
    cells = []
    for ident in portraits.mob_ids():
        reason = portraits.weak(ident)
        name = portraits.mob_data(ident)["name"]
        label = f"{name} (usa ícone)" if reason else name
        img = _swatch(portraits.portrait(ident))
        if reason:
            ImageDraw.Draw(img).rectangle([0, 0, img.width - 1, img.height - 1], outline=(150, 40, 30), width=6)
        cells.append((label, img))
    sheet("Retratos de todos os mobs", cells, path,
          "Moldura vermelha: retrato fraco, o cartaz usa o ícone do tipo.", cols=5)


def kinds_small(path):
    cells = [(k["title"].capitalize(), mounted(poster(ident, "small", quest=ident), 1))
             for ident, k in KINDS.items()]
    sheet("Cartazes 1x1: um por tipo", cells, path, "Título, imagem e uma linha de rabisco.", cols=4)


def _examples():
    leather = portraits.vanilla_png("textures/item/leather.png")
    return [
        ("Procurado: retrato", dict(kind="procurado", mob="tower_gargoyle", name="Gárgula de Torre",
                                    reward="80 moedas")),
        ("Procurado: wendigo", dict(kind="procurado", mob="wendigo", name="Wendigo", reward="150 moedas")),
        ("Extermínio: retrato + quantidade", dict(kind="exterminio", mob="eave_gargoyle", count=5,
                                                  name="Gárgula de Beiral", reward="60 moedas")),
        ("Retrato fraco: cai no ícone", dict(kind="exterminio", mob="corrupted_wolf", count=4, name="Lobo Corrompido",
                                             reward="80 moedas")),
        ("Covil", dict(kind="covil", name="Toca dos Lobos", reward="90 moedas")),
        ("Entrega", dict(kind="entrega", name="Para Lysa", reward="20 moedas")),
        ("Colheita", dict(kind="colheita", count=8, name="Ervas do Campo", reward="15 moedas")),
        ("Mineração", dict(kind="mineracao", count=12, name="Minério de Ferro", reward="30 moedas")),
        ("Coleta: o próprio item", dict(kind="coleta", item=leather, count=3, name="Couro",
                                        reward="A combinar")),
        ("Exploração", dict(kind="exploracao", name="Torre Velha", reward="25 moedas")),
        ("Mensagem", dict(kind="mensagem", name="Falar com Aldric", reward="10 moedas")),
        ("Rumor", dict(kind="rumor", name="Luzes na Mina", reward="A combinar")),
    ]


def large(path):
    cells = [(label, mounted(poster(size="large", quest=label, **args), 2)) for label, args in _examples()]
    sheet("Cartazes 1x2", cells, path, "Nomes, quantidades e recompensas são exemplos.", cols=4)


def small(path):
    cells = []
    for label, args in _examples()[:4] + _examples()[8:9]:
        args = {k: v for k, v in args.items() if k not in ("name", "reward")}
        cells.append((label, mounted(poster(size="small", quest=label, **args), 1)))
    sheet("Cartazes 1x1 com retrato e quantidade", cells, path, cols=3)


def alphabet(path):
    img = Image.new("RGBA", (230, 112), (216, 188, 136, 255))
    for i, line in enumerate(("ABCDEFGHIJKLMNOPQ", "RSTUVWXYZ ×4 %", "0123456789 .,:;!?",
                              "ÁÀÂÃÉÊÍÓÔÕÚÇ", "'(MISSÃO)' +10 -5/2", "AÇÃO À NOITE, JÁ!")):
        font.draw(img, 6, 6 + i * 18, line, (43, 28, 20))
    sheet("Fonte de letreiro", [("alfabeto completo", _up(img, 5))], path)


def distances(path):
    """na parede, no tamanho de tela de 1080p com FOV 70 (de frente), de dia e escurecida."""
    ex = dict(_examples())
    scene = wall(7, 3, "spruce_planks", floor="stripped_spruce_log")
    hang(scene, poster("procurado", "small", mob="wendigo", quest="a"), 3, 52)
    hang(scene, poster("colheita", "small", count=8, quest="b"), 99, 58)
    hang(scene, poster(size="large", quest="c", **ex["Procurado: retrato"]), 2 * 96 + 3, 2)
    hang(scene, poster("entrega", "small", quest="d"), 3 * 96 + 3, 48)
    hang(scene, poster(size="large", quest="e", **ex["Extermínio: retrato + quantidade"]), 4 * 96 + 3, 2)
    hang(scene, poster("exterminio", "small", count=4, quest="f"), 5 * 96 + 3, 54)
    hang(scene, poster(size="large", quest="g", **ex["Mineração"]), 6 * 96 + 3, 2)
    night = Image.blend(scene, Image.new("RGBA", scene.size, (6, 8, 20, 255)), 0.55)
    cells = []
    for label, blocks, img in (("a 2 blocos", 2, scene), ("a 4 blocos", 4, scene), ("a 6 blocos", 6, scene),
                               ("a 8 blocos", 8, scene), ("a 6 blocos, escurecido", 6, night)):
        ppb = round(771 / blocks)
        view = img.resize((img.width * ppb // 96, img.height * ppb // 96), Image.NEAREST)
        if view.width > 1560:
            view = view.crop((ppb, 0, ppb + 1560, view.height))
        cells.append((f"{label} ({ppb} px de tela por bloco)", view))
    sheet("Na parede, no tamanho de tela (veja em 100%)", cells, path, "1080p, FOV 70, de frente.", cols=1)


SHEETS = {"1_fonte": alphabet, "2_icones": icons, "3_retratos": portraits_sheet, "4_tipos_1x1": kinds_small,
          "5_exemplos_1x1": small, "6_exemplos_1x2": large, "7_distancias": distances}
__all__ = ["SHEETS", "wrap_name"]
