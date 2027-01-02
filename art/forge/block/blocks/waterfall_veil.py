"""Véu da Queda: os fios brancos que correm por cima da água que cai (que, sozinha, é uma cortina azul lisa).

Ideia: a queda é feita de fios de larguras desiguais que DESCEM, e o que há entre eles é a água do jogo.

Vai no bloco de ar na frente da coluna de água, colado nela (face `wall`). Três planos: o de trás (0,5 px da água),
largo e na sombra; o da frente (1,75 px), claro e estreito; e dois fios soltos atravessados a 45 graus, que saem da
lâmina e não somem de quem olha de lado.

Como a pintura desce: cada fio é uma lista de riscos (começo, comprimento, coluna, largura, desvio) num anel de 16 px; o
quadro f lê o anel 2f px acima, então o desenho anda para baixo e fecha o ciclo em 8 quadros.

A emenda. `TRONCO` e `FUNDO` são os MESMOS em toda crista, corpo e franja, e não têm enfeite perto da borda: quaisquer
duas peças empilhadas continuam o mesmo fio. O que muda de um desenho para outro fica no miolo: os riscos a mais
(`EXTRA`), que nascem e morrem longe da borda, e o caminho torto dos fios (`curva`, que vale zero nas bordas).

Looks: 0 e 1 crista (a água dobra por cima da beira); 2, 3 e 4 corpo; 5 corpo ralo; 6 e 7 franja (os fios viram gotas
numa barra de espuma, com uma saia deitada na água).
"""
import numpy as np

from forge.block.blocks._espuma import L, M, S, VAZIO, bolhas, chapa, sorte

META = dict(name="Véu da Queda", name_en="Waterfall Veil", kind="shape", faces=["wall"], sound="wool",
            looks=["crista", "crista_larga", "corpo", "corpo_torto", "corpo_cheio", "corpo_ralo", "franja", "franja_baixa"],
            collision=False, outline="bounds", quantize="lab", max_colors=16, texture=128,
            animate=dict(frames=8, frametime=1, interpolate=False),
            desc="A água que cai, desfiada em espuma.")

FRENTE_Z, FUNDO_Z = 6.25, 7.5


def anel(fios):
    """Fios -> anel 16 x 16 [s, coluna] de tons. Cada fio é escrito de s = 0 a 15 (a ordem em que ele passa):
    (coluna, larguras, desvios, tons). Largura 0 é a falha; o desvio soma à coluna; L é o claro, m o que esfria."""
    g = np.full((16, 16), VAZIO)
    for x, larguras, desvios, tons in fios:
        assert len(larguras) == len(desvios) == len(tons) == 16, (x, larguras, desvios, tons)
        for s in range(16):
            w, ini = int(larguras[s]), x + int(desvios[s])
            for j in range(w):
                tom = L if tons[s] == "L" else M
                if w >= 3 and j == w - 1:
                    tom = M
                c = (ini + j) % 16
                g[s, c] = max(g[s, c], tom)
    return g


# ---------------------------------------------------------------------------- o que é igual em toda peça
#             coluna  largura             desvio              tom
TRONCO = anel([(2,  "3333333333222222", "0000000000001111", "LLLLLLLLLmmmmLLL"),      # o fio grosso, que nunca para
               (8,  "1111111000011111", "0000000000000000", "LLLLLmmmmmmmLLLL"),      # o do meio, fino e quebrado
               (12, "2222222111112222", "0000000000000000", "mmmLLLLLLLLmmmmm")])     # o terceiro
# a sombra encosta nos fios (um lado só), nunca enche o vão
FUNDO = anel([(5,  "0011111111000000", "0000000000000000", "mmmmmmmmmmmmmmmm"),
              (11, "1111100000001111", "0000000000000000", "mmmmmmmmmmmmmmmm"),
              (1,  "0000000000111111", "0000000000000000", "mmmmmmmmmmmmmmmm")])
FUNDO = np.where(FUNDO >= 0, S, VAZIO)

# ---------------------------------------------------------------------------- o que muda (só no miolo da peça)
EXTRA = {                                                                         # cada um engorda um lugar diferente
    "a": anel([(7,  "3333344444333222", "1111100000000111", "LLLLmmmmLLLLLmmm"),     # um lençol no meio
               (0,  "1111100000000111", "0000000000000000", "mmmmmmmmmmLLLLmm")]),
    "b": anel([(10, "3334444443333333", "0000000111111100", "LLLLLLmmmmmLLLmm"),     # um lençol à direita
               (6,  "0011100000000000", "0000000000000000", "mmmmmmmmmmmmmmmm")]),
    "c": anel([(0,  "3333334444333333", "1111100000001111", "LLLLmmmLLLLLmmmm"),     # um lençol largo à esquerda
               (14, "1110000000001111", "0000000000000000", "LLLmmmmmLLLLmmmm")]),
}
EXTRA_FUNDO = {
    "a": anel([(15, "1111111100001111", "0000000000000000", "mmmmmmmmmmmmmmmm")]),
    "b": anel([(6,  "1111111111100011", "0000000000000000", "mmmmmmmmmmmmmmmm")]),
    "c": anel([(6,  "1111111100111111", "0000000000000000", "mmmmmmmmmmmmmmmm"),
               (0,  "0011111110000000", "0000000000000000", "mmmmmmmmmmmmmmmm")]),
}

# look: (risco a mais, caminho torto em px no meio da peça [frente, fundo])
CORPOS = {2: ("a", (1, 0)), 3: ("b", (-1, 0)), 4: ("c", (0, -1)), 5: (None, (0, 0))}


def anda(fase):
    return int(round(fase * 8)) % 8 * 2


def colunas(X, Y, amp, lado=1):
    """(coluna no anel, coluna na tela) com o caminho torto: zero nas bordas da peça, `amp` no meio."""
    x = np.floor(X + 8).astype(int)
    barriga = np.sin(np.pi * np.clip((Y - 1.5) / 13.0, 0, 1) ** lado)
    return (x - np.round(amp * barriga).astype(int)) % 16, x % 16


def miolo(Y, x, semente, borda=1.0, vao=3.5):
    """Onde os riscos a mais existem: longe das bordas, com a ponta em altura diferente em cada coluna."""
    return (Y > borda + vao * sorte(x, semente)) & (Y < 16 - borda - vao * sorte(x, semente + 1))


def lamina(extra, curva, camada, semente):
    """A pintura de um plano do corpo: camada 0 = frente, 1 = fundo."""
    base, mais = (TRONCO, EXTRA) if camada == 0 else (FUNDO, EXTRA_FUNDO)

    def fn(X, Y, Z, fase):
        c, x = colunas(X, Y, curva[camada], 1 if camada == 0 else 0.8)
        s = (np.floor(Y).astype(int) + anda(fase)) % 16
        v = base[np.where(miolo(Y, x, semente + 3, 1.0, 3.0), (s + semente % 13) % 16, s), c]
        if extra is not None:
            v = np.where(miolo(Y, x, semente + camada * 7), np.maximum(v, mais[extra][s, c]), v)
        else:                                                   # o ralo: no miolo os fios emagrecem e a sombra some
            fino = base[s, (c + 1) % 16] < 0
            some = fino & (base[s, (c - 1) % 16] >= 0) if camada == 0 else True
            v = np.where(miolo(Y, x, semente + camada * 7, 1.0, 2.0) & some, VAZIO, v)
        return v
    return fn


# ---------------------------------------------------------------------------- a crista
def _lencol(semente):
    """O lençol do alto: fios grossos colados, cada um claro com a beira que esfria, e uma fresta aqui e ali."""
    r = np.random.default_rng(semente)
    g = np.full((16, 16), VAZIO)
    x = 0
    while x < 16:
        w = min(int(r.integers(2, 5)), 16 - x)
        s0 = int(r.integers(0, 16))
        for i in range(16):
            s = (s0 + i) % 16
            tom = L if i < 11 else M
            g[s, x:x + w] = tom
            g[s, x + w - 1] = M if i < 4 else VAZIO            # a fresta entre um fio e o outro
        x += w
    return g


def crista(look):
    semente = 31 + look * 11
    lencol = _lencol(semente)
    r = np.random.default_rng(semente + 5)
    # até onde o lençol desce em cada coluna: aos bocados de 1 a 3 colunas, para abrir em línguas
    corte = np.zeros(16)
    x = 0
    while x < 16:
        w = int(r.integers(1, 4))
        baixo = len(set(corte[:x])) % 2                         # uma língua funda, uma curta
        faixa = ((4.0, 7.5), (10.0, 13.0)) if look == 0 else ((6.0, 10.0), (12.0, 14.0))
        corte[x:x + w] = r.uniform(*faixa[1 - baixo])
        x += w
    corte[[2, 3, 12]] -= 2.0                                    # por cima dos troncos as línguas vão mais fundo
    extra = "a" if look == 0 else "c"
    curva = (0, 0)
    corpo = lamina(extra, curva, 0, semente)

    def frente(X, Y, Z, fase):
        x = np.floor(X + 8).astype(int) % 16
        s = (np.floor(Y).astype(int) + anda(fase)) % 16
        v = corpo(X, Y, Z, fase)
        v = np.where(Y > corte[x], np.maximum(v, lencol[s, x]), v)
        alto = np.where(lencol[s, x] >= M, L, M)
        alto = np.where(sorte(x, semente + 9) > 0.72, np.where((s % 8) < 5, VAZIO, M), alto)     # as frestas
        return np.where(Y > 12.0 + 2.2 * sorte(x, semente), alto, v)

    atras = lamina(extra, curva, 1, semente)

    def fundo(X, Y, Z, fase):
        x = np.floor(X + 8).astype(int) % 16
        s = (np.floor(Y).astype(int) + anda(fase)) % 16
        v = atras(X, Y, Z, fase)
        return np.where(Y > corte[x] - 1.5, np.maximum(v, np.where(lencol[(s + 5) % 16, x] >= 0, S, VAZIO)), v)

    def beico(X, Y, Z, fase):
        """A água dobrando: corre de trás (em cima da beira) para a frente."""
        x = np.floor(X + 8).astype(int) % 16
        s = (np.floor(Z + 8).astype(int) + anda(fase)) % 16
        v = np.maximum(lencol[s, x], TRONCO[s, x])
        v = np.where(v < 0, np.where(sorte(x, semente + 3) > 0.45, M, VAZIO), v)
        # para trás a espuma some aos poucos na água mansa de cima da beira
        return np.where(Z > 8 + 3.5 * sorte(x, semente + 2), VAZIO, v)
    return frente, fundo, beico


# ---------------------------------------------------------------------------- a franja
def franja(look):
    semente = 71 + look * 13
    r = np.random.default_rng(semente)
    alto = 11.0 if look == 6 else 8.5                           # onde os fios começam a se desfazer
    corte = alto + r.uniform(-3.0, 3.0, 16)
    extra = "b" if look == 6 else "a"
    curva = (0, 0)
    corpos = [lamina(extra, curva, i, semente) for i in (0, 1)]
    gotas = np.full((16, 16), VAZIO)
    for x in range(16):                                         # uma ou duas gotas por coluna, cada uma na sua altura
        for _ in range(int(r.integers(1, 3))):
            s0, n = int(r.integers(0, 16)), int(r.integers(1, 3))
            if r.random() < (0.85 if x in (2, 3, 4, 8, 12, 13) else 0.45):
                gotas[(s0 + np.arange(n)) % 16, x] = (L, M)[int(r.integers(0, 2))]

    def fios(camada):
        def fn(X, Y, Z, fase):
            x = np.floor(X + 8).astype(int) % 16
            s = (np.floor(Y).astype(int) + anda(fase)) % 16
            v = corpos[camada](X, Y, Z, fase)
            abaixo = Y < corte[x] - camada * 1.5
            g = gotas[(s + camada * 6) % 16, (x + camada * 5) % 16]
            g = np.where((g >= 0) & (camada == 1), S, g)
            rabo = (v >= 0) & (Y > corte[x] - 5) & (x % 3 == 2)                  # um ou outro fio chega mais fundo
            return np.where(abaixo, np.where(rabo, v, np.where(Y > 0, g, VAZIO)), v)
        return fn

    # a barra de espuma: montes arredondados de larguras diferentes, que sobem e descem fora de passo
    montes = []
    x, alta = -1.0, look == 6
    while x < 16:
        w = r.uniform(5.0, 7.5) if alta else r.uniform(3.0, 5.0)
        h = (r.uniform(6.0, 8.0) if look == 6 else r.uniform(3.5, 5.0)) if alta else r.uniform(0.0, 0.8)
        montes.append((x + w / 2, w / 2 + 0.4, h, r.random()))
        x, alta = x + w * 0.9, not alta

    def barra(camada):
        def fn(X, Y, Z, fase):
            x = np.floor(X + 8).astype(int) % 16
            yy = np.floor(Y).astype(int)
            quadro = anda(fase) // 2
            topo, lado = np.full(X.shape, -9.0), np.zeros(X.shape)
            for cx, raio, h, f0 in montes:
                cx = cx + camada * 3.5
                d = x + 0.5 - cx
                d = d - 16 * np.round(d / 16)
                pulo = np.round(np.sin(2 * np.pi * (fase + f0 + camada * 0.4)))
                alto = np.where(np.abs(d) < raio, h * np.clip(1 - (d / raio) ** 2, 0, 1) ** 0.8 + pulo, -9.0)
                lado = np.where(alto > topo, d / raio, lado)
                topo = np.maximum(topo, alto)
            topo = np.maximum(topo * (0.65 if camada else 1.0), -0.5)   # nunca abre até o rio
            funda = topo - Y
            claro = (funda < 2.0) | ((lado < 0.1) & (funda < 3.5))
            v = np.where(claro, L, M)                                   # claro no alto e à esquerda do monte
            bolha = sorte((x + quadro // 2) // 2, yy // 2, camada + semente) > 0.86
            v = np.where(bolha & (funda >= 2.0), np.where(v == M, L, VAZIO), v)
            v = np.where(camada == 1, np.where(v >= 0, S, v), v)
            salto = (yy > topo + 0.8) & (yy < topo + 5.0) & (sorte(x, yy + quadro * 2, camada + semente + 5) > 0.91)
            return np.where(Y < topo, v, np.where(salto, L if camada == 0 else M, VAZIO))
        return fn
    return fios(0), fios(1), barra(0), barra(1)


def saia(look):
    """A espuma deitada ao pé: cheia junto da queda, em anéis cada vez mais soltos até a outra beira do bloco. É o que
    liga a franja à bruma e à espuma do bloco da frente."""
    r = np.random.default_rng(131 + look)
    lista = [(x + r.uniform(-0.7, 0.7), r.uniform(4.5, 7.0), r.uniform(1.8, 2.8), True) for x in np.arange(-7.0, 8.0, 3.2)]
    for z, n, raio in ((3.0, 5, 2.2), (-0.5, 4, 2.0), (-4.0, 2, 1.7), (-6.0, 2, 0.7)):
        for i in range(n):
            lista.append((-8 + 16 * (i + r.uniform(0.15, 0.85)) / n, z + r.uniform(-1.2, 1.2), raio * r.uniform(0.8, 1.2),
                          raio < 1))

    def fn(X, Y, Z, fase):
        return bolhas(X, Z, fase, lista, None, 0.8, 0.55)
    return fn


# ---------------------------------------------------------------------------- a peça
def solto(m, nome, x, z, giro, y0, y1, semente, curva=0):
    """Fio que sai da lâmina: chapa estreita a 45 graus, com riscos curtos que atravessam de um lado a outro."""
    r = np.random.default_rng(semente)
    g = np.full((16, 3), VAZIO)
    for s0 in (int(r.integers(0, 4)), int(r.integers(8, 12))):
        n, c = int(r.integers(4, 7)), int(r.integers(0, 2))
        for i in range(n):
            g[(s0 + i) % 16, c + (1 if i > n // 2 else 0)] = L if i < n * 0.65 else M

    def fn(X, Y, Z, fase):
        c = np.clip(np.floor(X - (x - 1.5)).astype(int), 0, 2)
        s = (np.floor(Y).astype(int) + anda(fase)) % 16
        vivo = (Y > y0 + 2 * sorte(c, semente)) & (Y < y1 - 2 * sorte(c, semente + 4))
        return np.where(vivo, g[s, c], VAZIO)
    chapa(m, nome, (x - 1.5, y0, z), (x + 1.5, y1, z), fn, pivot=(x, 8, z), rot=(0, giro, 0))


def apoio(m, y0, y1, semente):
    """A chapa atravessada que liga os planos à água (o hospedeiro): quase toda vazia, com dois respingos."""
    def fn(X, Y, Z, fase):
        yy = np.floor(Y).astype(int)
        s = (yy + anda(fase)) % 16
        return np.where((sorte(s, np.floor(Z).astype(int), semente) > 0.94) & (Y > 2) & (Y < 14), M, VAZIO)
    x = -5.5 if semente % 2 else 5.5
    chapa(m, "apoio", (x, y0, 6.0), (x, y1, 8.0), fn)


def model(m, face, look):
    if look in CORPOS:
        extra, curva = CORPOS[look]
        chapa(m, "fundo", (-8, 0, FUNDO_Z), (8, 16, FUNDO_Z), lamina(extra, curva, 1, look * 17))
        chapa(m, "frente", (-8, 0, FRENTE_Z), (8, 16, FRENTE_Z), lamina(extra, curva, 0, look * 17))
        if look != 5:
            onde = {2: (-2.5, 4.5), 3: (3.5, -4.0), 4: (-5.0, 1.0)}[look]
            solto(m, "solto0", onde[0], 6.6, 45, 2, 14, look * 5 + 1)
            solto(m, "solto1", onde[1], 6.6, -45, 1, 12, look * 5 + 2)
        apoio(m, 0, 16, look)
    elif look < 2:
        frente, fundo, beico = crista(look)
        chapa(m, "fundo", (-8, 0, FUNDO_Z), (8, 15, FUNDO_Z), fundo)
        chapa(m, "frente", (-8, 0, FRENTE_Z), (8, 14, FRENTE_Z), frente)
        # a dobra: um plano a 45 graus e o lençol deitado que entra por cima da beira
        chapa(m, "dobra", (-8, 13.75, FRENTE_Z), (8, 13.75, FRENTE_Z + 2), lambda X, Y, Z, f: beico(X, Y, Z - 0.5, f),
              pivot=(0, 13.75, FRENTE_Z), rot=(-45, 0, 0))
        chapa(m, "beico", (-8, 15.2, 7.5), (8, 15.2, 12.5), beico)
        solto(m, "solto0", -3.5 if look == 0 else 2.5, 6.6, 45 if look == 0 else -45, 3, 13, 40 + look)
        apoio(m, 0, 15, look)
    else:
        frente, fundo, barra, barra_atras = franja(look)
        chapa(m, "fundo", (-8, -2, FUNDO_Z), (8, 16, FUNDO_Z), fundo)
        chapa(m, "frente", (-8, -2, FRENTE_Z), (8, 16, FRENTE_Z), frente)
        chapa(m, "barra_atras", (-8, -2, 7.0), (8, 7, 7.0), barra_atras)
        chapa(m, "barra", (-8, -2, 6.0), (8, 6, 6.0), barra)
        chapa(m, "saia", (-8, -1.7, -8), (8, -1.7, 8), saia(look))
        apoio(m, -2, 16, look)
