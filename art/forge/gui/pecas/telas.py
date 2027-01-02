"""As telas montadas com o pacote, para o usuário aprovar. O que é do jogo (itens, skills, o corpo 3D) entra como entra lá."""
from __future__ import annotations

import numpy as np
from PIL import Image, ImageDraw

from forge.gui import rascunho_caderno as R
from forge.gui.boss_bar import BRASS
from forge.poster import font as letreiro
from forge.poster.ink import CREAM, INK, RED

from . import corpo
from .layout import CD, CE, D0, D1, E0, E1
from .pacote import PACK, layout, peca, poe, simbolo
from .papel import ponta
from .pintura import FERRUGEM, OCRE, PAPEL, VERDE, mul

CLARO, NOITE = (244, 240, 230), (18, 14, 20)
T = corpo.draw


def titulo(im, s, x, y=None, esc=2):
    letreiro.draw(im, 0, y or layout()["caderno"]["titulo_y"], s, INK[0], esc, center=x)


def item(im, nome, x, y, w, h=None):
    """O ícone de 32 no meio do lugar."""
    im.alpha_composite(R.icone(nome), (x + (w - 32) // 2, y + ((h or w) - 32) // 2))


def lugar(im, x, y, tam=40, nome=None, vazio=None, n=None, estado=""):
    poe(im, "caderno/lugar" + estado, x, y, tam, tam)
    if nome:
        item(im, nome, x, y, tam)
    elif vazio:
        simbolo(im, f"lugar_{vazio}", x + tam / 2, y + tam / 2, mul(PAPEL[3], 0.70))
    if n:
        R.conta(im, x + tam - 4, y + tam - 4, n)


def tecla(im, x, y, s, luta=False):
    """A chapinha com a letra, centrada em x."""
    w = max(15, letreiro.width(s) + 8)
    poe(im, "luta/tecla" if luta else "caderno/tecla", x - w // 2, y, w, 15 if luta else 14)
    letreiro.draw(im, 0, y + (3 if luta else 2), s, BRASS[4] if luta else CREAM, center=x)


def regua(im, x0, x1, y, s=None):
    vao = (letreiro.width(s) if s else 11) // 2 + 8
    c = (x0 + x1) // 2
    poe(im, "caderno/regua", x0, y, c - vao - x0, 3)
    poe(im, "caderno/regua", c + vao, y, x1 - c - vao, 3)
    if s:
        letreiro.draw(im, 0, y - 3, s, INK[0], center=c)
    else:
        poe(im, "caderno/regua_ponta", c - 5, y - 4)


def botao(im, x, y, w, h, s, tinta=False, estado="", sim=None):
    poe(im, f"caderno/botao{'_tinta' if tinta else ''}{estado}", x, y, w, h)
    cor = INK[2] if estado == "_apagado" else INK[1] if tinta else CREAM
    T(im, x + w // 2 + (8 if sim else 0), y + (h - 9) // 2, s, cor, ancora="m")
    if sim:
        simbolo(im, sim, x + w // 2 - corpo.width(s) // 2 - 4, y + h // 2, cor)


def caderno(aba, avisos=()):
    im = R.fundo()
    L = layout()["caderno"]
    f = L["fitas"]
    for i, nome in enumerate(f["ordem"][:f["prontas"]]):
        y, aberta = f["y"] + i * f["passo"], nome == aba
        poe(im, "caderno/fita_aberta" if aberta else "caderno/fita", f["x"], y)
        cx = f["x"] + (31 if aberta else 27)
        simbolo(im, f"fita_{nome}", cx + 1, y + 22, (60, 12, 10))
        simbolo(im, f"fita_{nome}", cx, y + 21, CREAM if aberta else mul(CREAM, 0.80))
        if nome in avisos:
            poe(im, "caderno/aviso", f["x"] + (47 if aberta else 37), y + 3)
    im.alpha_composite(Image.open(PACK / "textures/gui/caderno.png").convert("RGBA"), tuple(L["livro"][:2]))
    return im


def _personagem(im, conjunto):
    P, C = layout()["personagem"], layout()["caderno"]
    _, arma, esquerda, duas = R.CONJUNTOS[conjunto]
    titulo(im, "O TOCADO", CE)
    T(im, CE, C["subtitulo_y"], "Guerreiro, nível 32", INK[1], ancora="m")
    regua(im, E0, E1, C["regua_y"])
    nomes = {"cabeca": "Cabeça", "peito": "Peito", "pernas": "Pernas", "pes": "Pés", "amuleto": "Amuleto", "anel_1": "Anel", "anel_2": "Anel"}
    for k, (x, y) in P["corpo"].items():
        lugar(im, x, y, vazio=k.split("_")[0])
        T(im, x + 20, y + P["rotulo_dy"], nomes[k], INK[1], ancora="m")
    for k, (x, y, w, _) in P["maos"].items():
        direita = k == "mao_direita"
        lugar(im, x, y, w, arma if direita else esquerda, vazio=None if duas else k, estado="_mouse" if direita else "")
        if duas and not direita:                                                # a mesma arma, apagada: ela ocupa os dois lugares
            f = R.icone(arma)
            f.putalpha(f.getchannel("A").point(lambda v: v * 90 // 255))
            im.alpha_composite(f, (x + 7, y + 7))
        T(im, x + w // 2, y + w + 4, "Mão direita" if direita else "Duas mãos" if duas else "Mão esquerda", INK[1], ancora="m")
    regua(im, E0, E1, P["regua_y"])
    x, y, passo = P["numeros"]
    for i, (a, b) in enumerate((("Vida", "312"), ("Ataque", "29"), ("Defesa", "12"), ("Crítico", "8%"))):
        letreiro.draw(im, 0, y, b, INK[0], 2, center=x + i * passo)
        T(im, x + i * passo, y + 22, a, INK[1], ancora="m")
    x, y, w = P["nivel"]
    T(im, x, y - 2, "Experiência 2021 / 3261", INK[1])
    poe(im, "caderno/medidor", x, y + 11, w, 9)
    poe(im, "caderno/medidor_cheio", x + 2, y + 13, int((w - 4) * 0.62), 5)


def _ficha_item(im):
    x, y, w, h = layout()["mochila"]["ficha"]
    poe(im, "caderno/ficha", x, y, w, h)
    lugar(im, x + 16, y + 18, 76)
    im.alpha_composite(R.icone("iron_war_axe", 64), (x + 22, y + 24))
    tx = x + 108
    letreiro.draw(im, tx, y + 18, "MACHADO DE FERRO", INK[0])
    T(im, tx, y + 33, "Machado de uma mão, tier 1", INK[1])
    T(im, tx, y + 53, "Ataque físico 4", INK[0])
    simbolo(im, "miudo_baixo", tx + 104, y + 58, RED)
    T(im, tx + 114, y + 53, "1", RED)
    T(im, tx, y + 70, "Faz sangrar, e o sangue acumula.", INK[0])
    simbolo(im, "miudo_visto", tx + 5, y + 92, VERDE)
    T(im, tx + 16, y + 88, "Força 3", VERDE)
    T(im, tx + 78, y + 88, "Durabilidade 212 de 250", INK[1])
    simbolo(im, "mouse_direito", x + w - 72, y + h - 21, INK[1])
    T(im, x + w - 60, y + h - 26, "Equipar", INK[1])


def personagem(conjunto="escudo"):
    M, C = layout()["mochila"], layout()["caderno"]
    im = caderno("personagem", ("skills",))
    _personagem(im, conjunto)
    botao(im, *layout()["personagem"]["atributos"], "Atributos")
    poe(im, "caderno/aviso", layout()["personagem"]["atributos"][0] + 130, layout()["personagem"]["atributos"][1] - 5)
    titulo(im, "MOCHILA", CD)
    x, y, w, h, passo = M["filtros"]
    for i, s in enumerate(("Tudo", "Equipamento", "Consumíveis", "Materiais")):
        if i == 0:
            poe(im, "caderno/botao", x + i * passo, y - 2, w, h)
        T(im, x + i * passo + w // 2, y + 4, s, CREAM if i == 0 else INK[1], ancora="m")
    regua(im, D0, D1, C["regua_y"])
    itens = [("potion_life", 6), ("travel_bread", 12), ("iron_ingot", 34), ("veil_dust", 18), ("iron_war_axe", None), ("ford_dagger", None),
             ("steel_ingot", 9), ("metal_scrap", 41), ("salt", 7), ("quench_oil", 3), ("scorched_staff", None), ("veil_druse_fragment", 5)]
    x, y, passo = M["lugares"]
    for k in range(M["colunas"] * M["linhas"]):
        nome, n = itens[k] if k < len(itens) else (None, None)
        lugar(im, x + k % 9 * passo, y + k // 9 * passo, nome=nome, n=n, estado="_mouse" if k == 4 else "")
    regua(im, D0, D1, M["cinto_y"], "CINTO")
    x, y, passo = M["rapidos"]
    for i, (it, n, t) in enumerate((("potion_life", 4, "Z"), ("travel_bread", 5, "X"), (None, None, "4"), (None, None, "5"))):
        lugar(im, x + i * passo, y, nome=it, n=n)
        tecla(im, x + 20 + i * passo, y + M["tecla_dy"], t)
    x, y, passo = M["ferramentas"]
    for i, (it, v) in enumerate((("harvest_pick", None), (None, "foice"), ("smith_hammer", None), (None, "vara"))):
        lugar(im, x + i * passo, y, nome=it, vazio=v)
    T(im, x + 2 * passo - 2, y + M["tecla_dy"] + 2, "Ferramentas", INK[1], ancora="m")
    _ficha_item(im)
    x, y = M["moedas"]
    im.alpha_composite(Image.open(R.TEX / "gui/coin.png").convert("RGBA").resize((16, 16), Image.NEAREST), (x, y))
    letreiro.draw(im, x + 22, y + 4, "1284", INK[0])
    x, y = M["ocupados"]
    T(im, x, y, "12 / 27", INK[1], ancora="d")
    simbolo(im, "miudo_arrumar", x - 52, y + 5, INK[1])
    return im


def _recheio(im, cx, cy, raio, fracoes):
    """O recheio do hexágono, ponto a ponto como o jogo pinta: tinta vermelha rala, contorno e um pingo em cada ponta."""
    pts = [ponta(cx, cy, k, max(4, raio * f)) for k, f in enumerate(fracoes)]
    m = Image.new("L", im.size)
    ImageDraw.Draw(m).polygon(pts, fill=104)
    im.alpha_composite(Image.merge("RGBA", (*Image.new("RGB", im.size, RED).split(), m)))
    d = ImageDraw.Draw(im)
    d.polygon(pts, outline=(*RED, 255))
    for x, y in pts:
        d.polygon([(x - 2, y), (x, y - 2), (x + 2, y), (x, y + 2)], fill=(*RED, 255))


def atributos(conjunto="espadao", escolhido="strength"):
    """A página direita virada: a teia dos seis atributos e onde se gastam os pontos."""
    A, C = layout()["atributos"], layout()["caderno"]
    im = caderno("personagem", ("skills",))
    _personagem(im, conjunto)
    botao(im, *layout()["personagem"]["atributos"], "Mochila")
    titulo(im, "ATRIBUTOS", CD)
    T(im, CD, C["subtitulo_y"], "3 pontos", RED, ancora="m")
    regua(im, D0, D1, C["regua_y"])
    dados = {"strength": ("Força", 38), "agility": ("Agilidade", 21), "intelligence": ("Inteligência", 5), "vitality": ("Vitalidade", 27),
             "dexterity": ("Destreza", 14), "luck": ("Sorte", 6)}
    cx, cy = A["centro"]
    teia = peca("caderno/hexagono").im
    im.alpha_composite(teia, (cx - teia.width // 2, cy - teia.height // 2))
    cheio = max(A["anel_minimo"], -(-max(v for _, v in dados.values()) // 10) * 10)
    _recheio(im, cx, cy, A["raio"], [dados[k][1] / cheio for k in A["ordem"]])
    bw, bh = A["mais"]
    for k, chave in enumerate(A["ordem"]):
        nome, v = dados[chave]
        largo = letreiro.width(str(v)) * 2
        if k in (0, 3):                                                         # em cima e embaixo: tudo numa linha
            y = A["nome_topo" if k == 0 else "nome_pe"]
            w = corpo.width(nome, True) + 10 + largo + 10 + bw
            x = cx - w // 2
            T(im, x, y + 8, nome, INK[0], True)
            x += corpo.width(nome, True) + 10
        else:                                                                   # dos lados: o nome em cima do número
            y = ponta(cx, cy, k, A["raio"])[1] - 5
            meio = cx + (A["nome_dx"] if k < 3 else -A["nome_dx"])
            T(im, meio, y - 16, nome, INK[0], True, "m")
            x = meio - (largo + 10 + bw) // 2
        letreiro.draw(im, x, y + 3, str(v), RED if chave == escolhido else INK[0], 2)
        poe(im, "caderno/botao_mouse" if chave == escolhido else "caderno/botao", x + largo + 10, y, bw, bh)
        simbolo(im, "miudo_mais", x + largo + 10 + bw // 2, y + bh // 2, CREAM)
    x, y, w, h = A["ficha"]
    poe(im, "caderno/ficha", x, y, w, h)
    letreiro.draw(im, x + 18, y + 15, "FORÇA", INK[0])
    T(im, x + 18, y + 31, "Teto do dano físico. Requisito das armas físicas.", INK[1])
    for i, (a, b, c) in enumerate((("Dano físico", "29", "29,3"),)):
        yy = y + 52 + i * 17
        T(im, x + 18, yy, a, INK[1])
        T(im, x + 190, yy, b, INK[0])
        T(im, x + 226, yy, "→", INK[2])
        T(im, x + 246, yy, c, VERDE)
    return im


FOGO, VENTO, BOLHA, TREMOR = "skill_fireball", "skill_whirlwind", "skill_water_bubble", "skill_tremor"


def teclas():
    K, C = layout()["teclas"], layout()["caderno"]
    im = caderno("teclas")
    titulo(im, "TECLAS", CE)
    T(im, CE, C["subtitulo_y"], "Mago", INK[1], ancora="m")
    regua(im, E0, E1, C["regua_y"])
    postas = {"1": ("skill_arcane_bolt", "skill_ley_line"), "2": ("skill_arcane_barrier", None), "3": (None, None), "Q": (BOLHA, TREMOR), "E": (FOGO, VENTO),
              "R": ("skill_arcane_blast", None), "C": ("skill_stone_lance", None), "V": ("skill_rune_swarm", None), "Z": ("potion_life", None), "X": ("travel_bread", None)}
    t, passo, (x0, y0) = K["tecla"], K["passo"], K["inicio"]
    for j, (ls, dx) in enumerate(zip(("12345", "QWER", "ASDF", "ZXCV"), K["recuos"])):
        for i, c in enumerate(ls):
            x, y = x0 + dx + i * passo, y0 + j * passo
            anda = c in "WASD"
            poe(im, "caderno/tecla_grande" + ("_andar" if anda else "_escolhida" if c == "E" else ""), x, y)
            if anda:
                letreiro.draw(im, 0, y + 11, c, CREAM, 2, center=x + t // 2)
                continue
            a, b = postas.get(c, (None, None))
            if a:
                im.alpha_composite(R.icone(a), (x + 7, y + 4))
            if b:
                poe(im, "caderno/lugar_mouse", x + t - 20, y + t - 21, 21, 21)
                im.alpha_composite(R.icone(b).resize((16, 16), Image.LANCZOS), (x + t - 18, y + t - 19))
            if c == "F":
                simbolo(im, "luta_usar", x + 25, y + 21, INK[1])
            tecla(im, x + 6, y - 3, c)
    x, y = x0, K["polegar_y"]
    for s, w, r in (("ALT", 74, "Piscar"), ("ESPAÇO", 168, "Pular")):
        poe(im, "caderno/tecla_grande", x, y, w, 36)
        if s == "ALT":
            im.alpha_composite(R.icone("skill_arcane_blink"), (x + w // 2 - 10, y - 1))
        else:
            T(im, x + w // 2, y + 12, r, INK[0], ancora="m")
        tecla(im, x + letreiro.width(s) // 2 + 2, y - 3, s)
        x += w + 6
    mx, my, mw, mh = K["mouse"]                                                 # o mouse grande: tinta sobre a folha
    d = ImageDraw.Draw(im)
    poe(im, "caderno/rato", mx, my)
    simbolo(im, "luta_golpe", mx + 19, my + 30, INK[0])
    im.alpha_composite(R.icone("skill_wind_blade").resize((24, 24), Image.LANCZOS), (mx + mw - 30, my + 18))
    for i, s in enumerate(("3", "2")):
        poe(im, "caderno/rato_lado", mx - 7, my + 58 + i * 24)
        letreiro.draw(im, 0, my + 64 + i * 24, s, CREAM, center=mx - 2)
    regua(im, E0, E1, K["dedos_y"])
    poe(im, "caderno/caixa_marcada", E0 + 5, K["dedos_y"] + 22)
    T(im, E0 + 26, K["dedos_y"] + 24, "Botões laterais do mouse", INK[0])
    botao(im, E0 + 2, K["botoes_y"], 184, 24, "Trocar a tecla E")
    botao(im, E1 - 186, K["botoes_y"], 184, 24, "Restaurar", tinta=True)

    titulo(im, "SKILLS", CD)
    regua(im, D0, D1, C["regua_y"])
    x, y, px, py = K["skills"]
    todas = (("skill_arcane_bolt", "1"), (FOGO, "E"), (VENTO, "E"), ("skill_wind_blade", None), (BOLHA, "Q"), (TREMOR, "Q"), ("skill_arcane_blast", "R"),
             ("skill_ley_line", "1"), ("skill_rune_swarm", "V"), ("skill_stone_lance", "C"), ("skill_arcane_barrier", "2"), ("skill_arcane_blink", "ALT"))
    for k, (s, t_) in enumerate(todas):
        xx, yy = x + k % 6 * px, y + k // 6 * py
        lugar(im, xx, yy, K["skills_lugar"], s, estado="_escolhido" if s == FOGO else "_combina" if s in (VENTO, "skill_wind_blade") else "")
        if t_:
            tecla(im, xx + 22, yy + 45, t_)
        else:
            simbolo(im, "mouse_direito", xx + 22, yy + 54, INK[0])
    regua(im, D0, D1, K["par_y"], "A TECLA E")
    for (xx, yy, w, _), s, n, sub in ((K["primeira"], FOGO, "Bola de Fogo", "primeira"), (K["segunda"], VENTO, "Redemoinho", "segunda")):
        lugar(im, xx, yy, w, s, estado="_escolhido" if s == FOGO else "_combina")
        T(im, xx + w // 2, yy + w + 6, n, INK[0], True, "m")
        T(im, xx + w // 2, yy + w + 20, sub, INK[1], ancora="m")
    meio, yy = CD, K["primeira"][1] + 28
    for a, b in ((meio - 44, meio - 20), (meio + 20, meio + 36)):
        d.line([a, yy, b, yy], fill=(*INK[0], 255), width=2)
    simbolo(im, "miudo_direita", meio + 40, yy, INK[0])
    im.alpha_composite(Image.open(R.TEX / "mob_effect/burning.png").convert("RGBA").resize((24, 24), Image.LANCZOS), (meio - 12, yy - 13))
    T(im, meio, yy + 18, "Incêndio", OCRE, True, "m")
    x, y, w, h = D0, 362, 386, 112
    poe(im, "caderno/ficha", x, y, w, h)
    letreiro.draw(im, x + 18, y + 17, "BOLA DE FOGO", INK[0])
    T(im, x + 18, y + 34, "22 de mana, recarga 8 s", INK[1])
    for i, s in enumerate(corpo.quebra("Uma bola que explode onde a mira toca o chão e deixa todos em Incêndio.", 350)):
        T(im, x + 18, y + 54 + i * 17, s, INK[0])
    return im


# --- luta -----------------------------------------------------------------------------------------------------------

def casa(im, x, y, s=None, tecla_=None, recarga=0.0, seg=None, acesa=None, outra=None, outra_recarga=0.0, estado=None, tam=44, n=None):
    """Um lugar da barra. `acesa`: o estado do alvo que a skill aproveita."""
    F = layout()["luta"]
    poe(im, "luta/casa" if s else "luta/casa_vazia", x, y, tam, tam)
    if s:
        item(im, s, x, y, tam)
    if estado:
        poe(im, f"luta/{estado}", x + 3, y + 3, tam - 6, tam - 6)
    if recarga:
        h = int((tam - 6) * recarga)
        im.alpha_composite(Image.new("RGBA", (tam - 6, h), (10, 9, 14, 190)), (x + 3, y + tam - 3 - h))
    if seg:
        for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1), (2, 2)):
            letreiro.draw(im, 0, y + 10 + dy, seg, NOITE, 2, center=x + tam // 2 + dx)
        letreiro.draw(im, 0, y + 10, seg, CLARO, 2, center=x + tam // 2)
    if acesa:
        poe(im, "luta/acesa", x - 8, y - 8, tam + 16, tam + 16)
    if n:
        R.conta(im, x + tam - 4, y + 14, n, CLARO, NOITE)
    if tecla_ in ("DIREITO",):
        w = 17
        poe(im, "luta/tecla", x + tam // 2 - w // 2, y + F["rato_dy"], w, 21)
        simbolo(im, "mouse_direito", x + tam // 2 + 1, y + F["rato_dy"] + 11, BRASS[4])
    elif tecla_:
        tecla(im, x + tam // 2, y + tam - 8, tecla_, True)
    if outra:
        dx, dy = F["orelha"]
        poe(im, "luta/orelha", x + dx, y + dy)
        im.alpha_composite(R.icone(outra).resize((16, 16), Image.LANCZOS), (x + dx + 2, y + dy + 2))
        if outra_recarga:
            h = round(18 * outra_recarga)
            im.alpha_composite(Image.new("RGBA", (18, h), (10, 9, 14, 190)), (x + dx + 1, y + dy + 19 - h))
    if acesa:
        dx, dy = F["estado"]
        poe(im, "luta/estado", x + dx, y + dy)
        im.alpha_composite(Image.open(R.TEX / f"mob_effect/{acesa}.png").convert("RGBA").resize((16, 16), Image.LANCZOS), (x + dx + 2, y + dy + 2))


def barra(im, x, y, w, h, cheio, cor, s=None, vira=False, rastro=0.0):
    poe(im, "luta/barra", x, y, w, h)
    k = int((w - 6) * cheio)
    r = int((w - 6) * rastro)
    a = x + w - 3 - k if vira else x + 3
    if r:
        poe(im, "luta/barra_rastro", a - r if vira else a + k, y + 3, r, 14)
    poe(im, f"luta/barra_{cor}", a, y + 3, k, 14)
    poe(im, "luta/barra_ponta", x + w - 4 if vira else x - 6, y - 3)
    if s:
        for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            letreiro.draw(im, 0, y + 6 + dy, s, NOITE, center=x + w // 2 + dx)
        letreiro.draw(im, 0, y + 6, s, CLARO, center=x + w // 2)


def arco(im, x, y, cheio, nome="arco_cheio"):
    poe(im, "luta/arco", x, y)
    f = peca(f"luta/{nome}").im
    a = np.asarray(f).copy()
    yy, xx = np.mgrid[0:f.height, 0:f.width]
    ang = np.degrees(np.arctan2(yy + 9.0, xx - 31.5))                            # o mesmo centro do desenho
    a[ang < 147.5 - 115 * cheio] = 0
    im.alpha_composite(Image.fromarray(a, "RGBA"), (x, y))


def placa(n):
    """Onde a barra de `n` casas cai: x e largura da placa, e o x de cada casa. O jogo faz a mesma conta (SkillBarHud)."""
    F = layout()["luta"]
    grupos, xs, x = list(F["grupos"]), [], F["placa"][2]
    grupos[-1] += n - sum(grupos)
    for g in grupos:
        xs += [x + i * F["passo"] for i in range(g)]
        x += g * F["passo"] + F["vao"]
    w = xs[-1] + F["casa"] + F["placa"][2]
    x0 = R.W // 2 - w // 2
    return x0, w, [x0 + a for a in xs]


def _cena():
    """O salão do Campeão do esboço, sem nada da interface."""
    im = R.fundo(True)
    c = R.W // 2
    v = ImageDraw.Draw(im)
    bx, by, e = c - 40, 132, 5
    for r in ((4, 0, 11, 7), (4, 8, 11, 19), (0, 8, 3, 19), (12, 8, 15, 19), (4, 20, 7, 31), (8, 20, 11, 31), (-2, 12, -1, 38), (3, 8, 12, 27)):
        v.rectangle([bx + r[0] * e, by + r[1] * e, bx + (r[2] + 1) * e - 1, by + (r[3] + 1) * e - 1], fill=(20, 16, 24, 255))
    for k in (5, 9):
        v.rectangle([bx + k * e, by + 4 * e, bx + (k + 1) * e, by + 4 * e + 3], fill=(233, 190, 250, 255))
    f = Image.open(R.TEX / "gui/boss_bar.png").convert("RGBA")
    im.alpha_composite(f.crop((0, 0, 240, 15)).resize((480, 30), Image.NEAREST), (c - 240, 30))
    im.alpha_composite(f.crop((0, 16, 34 + 130, 31)).resize((328, 30), Image.NEAREST), (c - 240, 30))
    letreiro.draw(im, 0, 14, "O CAMPEÃO CAÍDO", (232, 224, 208), center=c + 20)
    return im


def luta():
    F = layout()["luta"]
    im, c = _cena(), R.W // 2
    d = ImageDraw.Draw(im)
    my = 288
    for a, b in (((c - 8, my), (c - 3, my)), ((c + 3, my), (c + 8, my)), ((c, my - 8), (c, my - 3)), ((c, my + 3), (c, my + 8))):
        d.line([a, b], fill=(240, 240, 236, 255), width=2)
    arco(im, *F["arco"], 0.55)
    x0, w, xs = placa(9)
    poe(im, "luta/placa", x0, F["placa"][0], w, F["placa"][1])
    y = F["casas_y"]
    lista = [dict(s="skill_war_cry", tecla_="1"), dict(s="skill_hungry_blade", tecla_="2", recarga=0.55, seg="11"), dict(s="skill_last_breath", tecla_="3"),
             dict(s="skill_hurl", tecla_="Q", outra="skill_crushing_leap"),
             dict(s="skill_crushing_blow", tecla_="E", outra="skill_warrior_charge", outra_recarga=0.85, acesa="unbalanced"),
             dict(s="skill_blood_strike", tecla_="R", outra="skill_plow", outra_recarga=0.4, acesa="unbalanced"),
             dict(s="skill_unshakable", tecla_="C"), dict(tecla_="V"), dict(s="ford_shield", tecla_="DIREITO")]
    for l, x in zip(lista, xs):
        l["x"] = x
    for l in sorted(lista, key=lambda l: "acesa" in l):                          # as acesas por cima das vizinhas
        casa(im, l.pop("x"), y, **l)
    bx, by = F["barras"]
    poe(im, "luta/vitais", bx, by)
    letreiro.draw(im, 0, by + 23, "17", BRASS[4], center=bx + 23)
    for dy, cor, n, valor in ((6, "vida", 101, "275 / 443"), (24, "mana", 130, "164 / 205")):
        poe(im, "luta/barra_" + cor, bx + 46, by + dy, n, 14)
        if cor == "vida":
            poe(im, "luta/barra_rastro", bx + 46 + n, by + dy, 15, 14)
        for dx, off in ((-1, 0), (1, 0), (0, -1), (0, 1), (0, 0)):
            letreiro.draw(im, 0, by + dy + 3 + off, valor, NOITE if dx or off else CLARO, center=bx + 127 + dx)
    poe(im, "luta/experiencia", bx + 46, by + 42, 93, 5)
    for i, (s, ruim, cheio) in enumerate((("last_breath", False, 0.7), ("forgetting", True, 0.4))):
        x, y = bx + i * F["estados"][1], F["estados"][0]
        poe(im, "luta/estado_ruim" if ruim else "luta/orelha", x, y)
        im.alpha_composite(Image.open(R.TEX / f"mob_effect/{s}.png").convert("RGBA").resize((16, 16), Image.LANCZOS), (x + 2, y + 2))
        d.rectangle([x, y + 21, x + round(20 * cheio) - 1, y + 22], fill=BRASS[4])
    depois, y, _, passo = F["cinto"]
    x = x0 + w + depois
    for i, (s, t, n) in enumerate((("potion_life", "Z", 4), ("travel_bread", "X", 5), (None, "4", None), (None, "5", None))):
        casa(im, x + i * passo, y, s, t, tam=40, n=n)
    return im


# --- folhas de peças ------------------------------------------------------------------------------------------------

def folha_letra():
    im = Image.new("RGBA", (R.W, 400), (*PAPEL[3], 255))
    d = ImageDraw.Draw(im)
    d.rectangle([0, 292, R.W, 400], fill=(24, 23, 30, 255))
    titulo(im, "A LETRA", 69, 18)
    T(im, 176, 27, "O letreiro dos cartazes fica nos títulos. O texto ganha uma letra própria, com minúscula e acento.", INK[1])
    for i, s in enumerate(("abcdefghijklmnopqrstuvwxyz  áàâã éê í óôõ úü ç ñ", "ABCDEFGHIJKLMNOPQRSTUVWXYZ  ÁÀÂÃ ÉÊ Í ÓÔÕ Ú Ç",
                           "0123456789  ! ? . , : ; … ( ) [ ] / % + - = × < > & @ # $ ° º ª → ←  « » “ ” ’")):
        T(im, 24, 56 + i * 20, s, INK[0])
    par = ("Você acordou na margem do rio, sem nome e sem lembrança. Alguém escreveu nestas páginas antes de você, e a letra é a sua. "
           "A Guilda paga por orelha de lobo; ninguém paga por resposta.")
    for i, l in enumerate(corpo.quebra(par, 430)):
        T(im, 24, 130 + i * corpo.LINHA, l, INK[0])
    eng = "You woke up on the riverbank with no name and no memory. Someone wrote on these pages before you, and the handwriting is yours."
    for i, l in enumerate(corpo.quebra(eng, 430)):
        T(im, 24, 210 + i * corpo.LINHA, l, INK[1])
    x = 500
    letreiro.draw(im, x, 130, "MACHADO DE FERRO", INK[0])
    T(im, x + 130, 130, "na mesma linha do letreiro", INK[1])
    T(im, x, 152, "Golpe Esmagador", INK[0], True)
    T(im, x + 130, 152, "em negrito, para nome de skill", INK[1])
    T(im, x, 174, "1 a menos que o da mão", RED)
    T(im, x + 160, 174, "Força 3", VERDE)
    T(im, x + 230, 174, "Incêndio", OCRE)
    regua(im, x, x + 420, 206, "SEÇÃO")
    regua(im, x, x + 420, 232)
    T(im, 24, 306, "Em cima do metal: Investida, Golpe Esmagador, 275 de 443, recarga 11 s.", CLARO)
    T(im, 24, 326, "Você ganhou 3 pontos de skill.", BRASS[4])
    T(im, 24, 346, "Mana insuficiente", (236, 112, 92))
    letreiro.draw(im, 500, 306, "O CAMPEÃO CAÍDO", (232, 224, 208), 2)
    return im


def _rotulo(im, x, y, s, cor=INK[1]):
    T(im, x, y, s, cor, ancora="m")


def folha_papel():
    im = Image.new("RGBA", (R.W, 500), (*PAPEL[3], 255))
    titulo(im, "PAPEL", 70, 16)
    for i, (n, s) in enumerate((("", "normal"), ("_mouse", "mouse em cima"), ("_escolhido", "escolhido"), ("_combina", "combina"), ("_fechado", "não cabe aqui"),
                                ("_solta", "solta aqui"))):
        lugar(im, 40 + i * 104, 60, nome=None if i > 3 else FOGO, estado=n)
        _rotulo(im, 60 + i * 104, 106, s)
    for i, v in enumerate(("cabeca", "peito", "pernas", "pes", "amuleto", "anel", "mao_direita", "mao_esquerda", "picareta", "foice", "martelo", "vara")):
        lugar(im, 40 + i * 50, 134, vazio=v)
    _rotulo(im, 336, 180, "Lugar vazio: a silhueta do que cabe nele, sem arma nem classe")
    for i, (n, s) in enumerate((("", "Aprender"), ("_mouse", "Aprender"), ("_aperto", "Aprender"), ("_apagado", "Aprender"))):
        botao(im, 40 + i * 116, 208, 104, 26, s, estado=n)
        botao(im, 40 + i * 116, 242, 104, 26, "Cancelar", True, n)
        _rotulo(im, 92 + i * 116, 274, ("normal", "mouse em cima", "apertado", "não dá")[i])
    for i, (n, s) in enumerate((("", "normal"), ("_mouse", "mouse"), ("_escolhida", "escolhida"), ("_andar", "anda"))):
        poe(im, "caderno/tecla_grande" + n, 520 + i * 60, 208)
        _rotulo(im, 543 + i * 60, 260, s)
    for i, (n, s) in enumerate((("fita", "fechada"), ("fita_mouse", "mouse"), ("fita_aberta", "aberta"))):
        poe(im, "caderno/" + n, 700 + i * 78, 60)
        simbolo(im, "fita_diario", 700 + i * 78 + (31 if i == 2 else 27), 81, CREAM if i else mul(CREAM, 0.8))
        _rotulo(im, 728 + i * 78, 106, s)
    poe(im, "caderno/aviso", 700 + 37, 63)
    T(im, 700, 128, "O pingo de cera avisa que há", INK[1])
    T(im, 700, 144, "ponto para gastar.", INK[1])
    poe(im, "caderno/ficha", 40, 304, 300, 120)
    letreiro.draw(im, 60, 322, "FICHA", INK[0])
    for i, l in enumerate(corpo.quebra("O bilhete serve de ficha do item, de dica do mouse e de recado. Estica para qualquer tamanho.", 258)):
        T(im, 60, 340 + i * 17, l, INK[1])
    poe(im, "caderno/lacre", 298, 384)
    x = 380
    T(im, x, 312, "Experiência", INK[1])
    poe(im, "caderno/medidor", x + 84, 312, 180, 9)
    poe(im, "caderno/medidor_cheio", x + 86, 314, 110, 5)
    for i, n in enumerate(("caixa", "caixa_marcada")):
        poe(im, f"caderno/{n}", x, 334 + i * 20)
        T(im, x + 20, 336 + i * 20, ("desligado", "ligado")[i], INK[1])
    for i, s in enumerate(("E", "ALT", "ESPAÇO", "7")):
        tecla(im, x + 130 + (0, 32, 80, 122)[i], 334, s)
    for i, n in enumerate(("esquerdo", "direito", "roda", "lado1", "lado2")):
        simbolo(im, f"mouse_{n}", x + 130 + i * 24, 364, INK[0])
    regua(im, x, x + 264, 396, "SEÇÃO")
    regua(im, x, x + 264, 416)
    poe(im, "caderno/rolagem", 690, 304, 9, 120)
    poe(im, "caderno/rolagem_pino", 690, 322, 9, 34)
    T(im, 710, 332, "rolagem", INK[1])
    for i, n in enumerate(("personagem", "skills", "teclas", "diario", "oficios", "mapa")):
        simbolo(im, f"fita_{n}", 56 + i * 44, 456, INK[0])
    for i, n in enumerate(("guarda", "aberto", "golpe", "esquiva", "usar", "pular")):
        simbolo(im, f"luta_{n}", 334 + i * 36, 456, INK[0])
    for i, n in enumerate(("fechar", "esquerda", "direita", "cima", "baixo", "mais", "menos", "cadeado", "arrumar", "girar", "busca", "visto", "alvo")):
        simbolo(im, f"miudo_{n}", 562 + i * 28, 456, INK[0])
    return im


def folha_metal():
    im = Image.new("RGBA", (R.W, 330), (58, 54, 62, 255))
    letreiro.draw(im, 24, 16, "METAL", BRASS[4], 2)
    poe(im, "luta/placa", 24, 50, 912, 104)
    casos = ((dict(s=FOGO, tecla_="E"), "pronta"), (dict(s=FOGO, tecla_="E", outra=VENTO), "com segunda"), (dict(s=VENTO, tecla_="E", outra=FOGO, outra_recarga=0.7, acesa="burning"), "combina"),
             (dict(s=TREMOR, tecla_="Q", outra=BOLHA, acesa="airborne"), "combina"), (dict(s=BOLHA, tecla_="Q", recarga=0.6, seg="7"), "recarga"), (dict(s=FOGO, tecla_="E", estado="sem_mana"), "sem mana"),
             (dict(s=FOGO, tecla_="E", estado="aperto"), "apertada"), (dict(tecla_="V"), "vazia"), (dict(s="skill_rune_swarm", tecla_="V", acesa="stunned"), "atordoado"), (dict(s="skill_wind_blade", tecla_="DIREITO"), "mouse"))
    for i, (k, s) in enumerate(casos):
        casa(im, 54 + i * 88, 76, **k)
        _rotulo(im, 76 + i * 88, 134, s, CLARO)
    for q in range(4):                                                          # o brilho de quando volta da recarga
        poe(im, "luta/casa", 40 + q * 52, 176)
        item(im, FOGO, 40 + q * 52, 176, 44)
        im.alpha_composite(peca("luta/brilho").im.crop((q * 38, 0, q * 38 + 38, 38)), (43 + q * 52, 179))
    _rotulo(im, 142, 226, "o brilho de quando volta", CLARO)
    barra(im, 290, 176, 240, 20, 0.62, "vida", "275 / 443", rastro=0.1)
    barra(im, 290, 206, 240, 20, 0.80, "mana", "164 / 205")
    barra(im, 560, 176, 240, 20, 0.55, "folego", "68 / 124", True)
    barra(im, 560, 206, 240, 20, 0.35, "escudo", "ESCUDO 90", True)
    arco(im, 836, 168, 1.0)
    arco(im, 836, 198, 0.55)
    arco(im, 836, 228, 0.18, "arco_pouco")
    _rotulo(im, 868, 262, "fôlego, na mira", CLARO)
    barra(im, 290, 240, 240, 20, 0.7, "conjuro", "BOLA DE FOGO")
    for i, n in enumerate(("guarda", "aberto", "golpe", "esquiva", "usar", "pular")):
        simbolo(im, f"luta_{n}", 60 + i * 34, 262, BRASS[4])
    T(im, 24, 300, "Dourado aceso só quer dizer uma coisa: esta skill aproveita o que o alvo tem agora.", CLARO)
    return im


def refino():
    """A bancada do refino, no passo que pode quebrar. A peça na bigorna é o 3D do jogo: aqui, só o ícone dela ampliado."""
    P, im = layout()["refino"], R.fundo()
    im.alpha_composite(Image.open(PACK / "textures/gui/livro_ferreiro.png").convert("RGBA"), tuple(layout()["caderno"]["livro"][:2]))
    icone = lambda nome, x, y, t: im.alpha_composite(R.icone(nome).resize((t, t), Image.NEAREST), (int(x), int(y)))
    poe(im, "caderno/bigorna", *P["bigorna"])
    im.alpha_composite(R.icone("iron_mace").resize((96, 96), Image.NEAREST).rotate(-45, Image.NEAREST), (P["peca"][0] - 48, P["peca"][1] - 48))
    poe(im, "caderno/correia", *P["correia"])
    x0, passo = P["rebite"]
    for k in range(10):
        x, y = x0 + k * passo, P["correia"][1]
        falha = "" if k < 4 else "desce" if k < 7 else "quebra"
        if falha:
            poe(im, "caderno/trecho_" + falha + (f"_{k % 3}" if k > 6 else ""), x - 18, y + 3)
        poe(im, "caderno/" + ("rebite" if k < 7 else "furo_quebra"), x - 9, y + 7)
    lx, ly, lp = P["lugares"]
    for k in range(27):
        lugar(im, lx + k % 9 * lp, ly + k // 9 * lp, 40, ("iron_mace", "ford_shield", "gnarled_staff", "broken/iron_spear")[k] if k < 4 else None, estado="_escolhido" if k == 0 else "")
    titulo(im, "MAÇA DE ALETAS", CD)
    cx, cy, t, vao = P["custos"]
    for k, nome in enumerate(("corisco", None)):
        x = cx - (t * 2 + 60 + vao * 2) // 2 + k * (t + vao)
        poe(im, "caderno/lugar", x, cy, t, t)
        if nome:
            icone(nome, x + 10, cy + 10, 32)
    ex = cx + (t * 2 + 60 + vao * 2) // 2 - 60
    poe(im, "caderno/escudo", ex, cy - 7)
    fx, fy, fw, fh = P["faixa"]
    corte = int(fw * 0.45)
    poe(im, "caderno/faixa_certa", fx + 3, fy + 3, corte - 3, fh - 6)
    poe(im, "caderno/faixa_quebra", fx + corte, fy + 3, fw - corte - 3, fh - 6)
    poe(im, "caderno/faixa_moldura", fx, fy, fw, fh)
    poe(im, "caderno/ponteiro", fx + 120, fy - 10)
    y, lado = P["cartas"]
    for nome, meio, ic in (("certa", corte // 2, "iron_mace"), ("quebra", (corte + fw) // 2, "broken/iron_mace")):
        poe(im, "caderno/carta_" + nome, fx + meio - lado // 2, y, lado, lado)
        icone(ic, fx + meio - 24, y + 8, 48)
    bx, by, bw, bh = P["botao"]
    poe(im, "caderno/pavio", bx - 6, by - 6, bw + 12, bh + 12)
    poe(im, "caderno/botao", bx, by, bw, bh)
    icone("smith_hammer", bx + bw // 2 - 16, by + 7, 32)
    return im


def folha_livros():
    """As peças da T6: o livro-caixa, a página arrancada, o quadro de quem fala e os alvos da ferraria."""
    im = R.fundo()
    im.alpha_composite(Image.open(PACK / "textures/gui/livro_caixa.png").convert("RGBA"), tuple(layout()["caderno"]["livro"][:2]))
    titulo(im, "BANCA DA LYSA", CE)
    titulo(im, "CONTA", CD)
    poe(im, "caderno/realce", E0, 142, 190, 34)
    for i, (n, s, v) in enumerate((("potion_life", "Poção de Cura", 15), ("travel_bread", "Pão", 2), ("iron_ingot", "Lingote de ferro", 9))):
        x, y = E0 + i % 2 * 198, 108 + i // 2 * 34
        im.alpha_composite(R.icone(n), (x + 2, y + 1))
        T(im, x + 40, y + 12, s, INK[0])
        letreiro.draw(im, x + 160, y + 13, str(v), INK[0])
    poe(im, "caderno/folha_solta", 520, 120, 300, 220)
    poe(im, "caderno/retrato", 540, 140)
    for i, n in enumerate(("", "_mouse", "_escolhida", "_fechada")):
        poe(im, "caderno/passiva" + {"_escolhida": "_escolhido", "_fechada": "_fechado"}.get(n, n), 520 + i * 50, 360, 40, 40)
    item(im, FOGO, 520, 360, 40)
    poe(im, "caderno/alfinete", 740, 370)
    poe(im, "luta/placa", 520, 410, 330, 76)
    for i, n in enumerate(("alvo_plano", "alvo_borda", "ponteiro")):
        poe(im, "luta/" + n, 544 + i * 40, 436)
    poe(im, "luta/poco", 690, 420, 24, 60)
    poe(im, "luta/faixa", 694, 440, 16, 18)
    poe(im, "luta/ponteiro", 682, 444)
    return im
