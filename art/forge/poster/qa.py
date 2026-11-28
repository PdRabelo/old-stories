"""QA dos cartazes: erro só para o que quebra (letra que a fonte não tem, nome que não cabe, imagem vazia ou
cortada demais); o resto é aviso para julgar nas prévias."""
from . import font, portraits
from .compose import wrap_name
from .icons import ICONES, icone
from .kinds import KINDS
from .paper import LAYOUT


def run():
    errors, warnings = [], []
    for ident, k in KINDS.items():
        if not font.supports(k["title"]):
            errors.append(f"tipo {ident}: a fonte não tem todas as letras de '{k['title']}'")
        elif font.width(k["title"]) > 82:
            errors.append(f"tipo {ident}: título '{k['title']}' passa do papel ({font.width(k['title'])} px)")
        if k["icon"] not in ICONES:
            errors.append(f"tipo {ident}: ícone '{k['icon']}' não existe")

    for ident in ICONES:
        box = icone(ident).getbbox()
        if box is None:
            errors.append(f"ícone {ident}: vazio")
        elif box[3] - box[1] > LAYOUT["small"]["image"][3] + 4:
            warnings.append(f"ícone {ident}: {box[3] - box[1]} px de altura; o 1x1 corta a sobra")

    for ident in portraits.mob_ids():
        name = portraits.mob_data(ident)["name"]
        if wrap_name(name) is None:
            errors.append(f"mob {ident}: o nome '{name}' não cabe em 2 linhas")
        if portraits.weak(ident):
            warnings.append(f"mob {ident}: retrato fraco ({portraits.weak(ident)}); usa o ícone")
            continue
        img = portraits.portrait(ident)
        filled = sum(1 for a in img.getchannel("A").getdata() if a) / (img.width * img.height)
        if filled == 0:
            errors.append(f"mob {ident}: retrato vazio")
        elif filled < 0.12:
            warnings.append(f"mob {ident}: retrato ocupa só {filled:.0%} da caixa")
    for ident in portraits.MOBS:
        if ident not in portraits.mob_ids():
            warnings.append(f"portraits.MOBS tem '{ident}', que não é um mob do mod")
    return errors, warnings
