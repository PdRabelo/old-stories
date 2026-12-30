"""Rios e lagos da vitrine (agua/*.yaml): cavam o leito na altura fina e produzem a água do jogo.

A água é decidida **coluna por coluna** (cada coluna molhada tem um nível, um dono e um leito) e só no fim vira
polígonos: o contorno exato das colunas, por ladrilho, nível e leito. O que se calcula aqui é o que o jogo enche,
sem fresta entre dois patamares (a fresta virava barragem na boca da cachoeira, 2026-11-29). Vai ao pacote como
lagos do osw com depth 0 (só enchem, não cavam). Ver docs/MESA_TERRENO.md, seção 3.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

from osw.core.items import Lake

from .campo import Grade, dist_linha, dist_poligono, fbm, normais, reamostrar, suave, suavizar_linha
from .relevo import Contexto

TIPOS = ("normal", "vau", "fundo", "corredeira")
MARGENS = {
    # barranco (altura, largura em blocos), declive da várzea, bloco do leito
    "pedra": (2.0, 1.5, 0.22, "minecraft:gravel"),
    "areia": (0.6, 4.0, 0.12, "minecraft:sand"),
    "lama": (0.3, 6.0, 0.08, "minecraft:mud"),
    "junco": (0.4, 5.0, 0.10, "minecraft:mud"),
    "varzea": (0.3, 6.0, 0.08, "minecraft:mud"),       # o Vau: a forma da lama, com o junco e a flor da forja
}
VARZEA = 64.0      # blocos de cada lado em que o vale do rio desce até perto do nível
VALE_MAX = 12.0    # o quanto a várzea de um rio pode rebaixar o relevo (`vale` no item muda). Sem este teto ela
                   # comia o paredão de um salto inteiro (150 blocos) e deixava as lagoas em cima de torres
BEIRA_MAX = 7.0    # o mesmo para o rebaixo em volta de um lago
LEITOS = ["minecraft:gravel", "minecraft:sand", "minecraft:mud", "minecraft:clay", "minecraft:stone",
          "minecraft:cobblestone", "minecraft:mossy_cobblestone", "minecraft:dirt", "minecraft:coarse_dirt",
          "minecraft:andesite"]
LADRILHO = 64      # lado dos pedaços de polígono (o jogo testa cada polígono por coluna)


@dataclass
class Rio:
    id: str
    centro: np.ndarray          # [N, 2] a 1 bloco
    largura: np.ndarray         # [N]
    profundidade: np.ndarray    # [N]
    tipo: list                  # [N] str
    margem: list                # [N] str
    nivel: np.ndarray = None    # [N] int, bloco de água mais alto
    controle: np.ndarray = None  # índice da amostra mais próxima de cada ponto de controle
    quedas: list = field(default_factory=list)   # (índice, altura) onde o nível cai 3 ou mais
    meia_e: np.ndarray = None   # [N] meia largura de cada lado (as bordas não são paralelas)
    meia_d: np.ndarray = None
    feicao: np.ndarray = None   # [N] "", "poco", "raso" ou "garganta"
    natural: float = 1.0        # `variacao` do item: 0 = canal liso (os saltos)
    semente: int = 0
    vale: float = 12.0
    cenario: float = 1.0        # `cenario` do item: a força do circo de rocha em cada queda (0 = não molda)
    bancadas: float = 34.0      # `bancadas` do item: o máximo que as bancadas avançam (blocos)


@dataclass
class Agua:
    rios: list[Rio]
    lagos: list[dict]
    itens: list[Lake]           # a água para o pacote
    nivel: np.ndarray           # [z, x] nível da água por coluna (-inf onde não há rio nem lago)
    dono: np.ndarray = None     # [z, x] índice em `donos` (-1 = seco)
    amostra: np.ndarray = None  # [z, x] amostra do rio dono (-1 nos lagos)
    leito: np.ndarray = None    # [z, x] índice em LEITOS
    pedras: np.ndarray = None   # [z, x] bool: pedra de rio, fora da água
    donos: list = field(default_factory=list)    # ids: os lagos e depois os rios
    rocha: np.ndarray = None    # [z, x] bool: o cenário das quedas (o chão e a face viram rocha)


def _por_trecho(item, n_ctrl, controle, n):
    """Valores por amostra a partir dos trechos (cada um vale do ponto `de` em diante)."""
    trechos = sorted(item.get("trechos") or [{"de": 0}], key=lambda t: t.get("de", 0))
    larg = np.zeros(n)
    prof = np.zeros(n)
    tipo = [""] * n
    cur = {"largura": 10.0, "profundidade": 3.0, "tipo": "normal"}
    inicios = []
    for t in trechos:
        cur = {**cur, **{k: t[k] for k in ("largura", "profundidade", "tipo") if k in t}}
        de = int(t.get("de", 0))
        inicios.append((0 if de <= 0 else int(controle[min(de, n_ctrl - 1)]), dict(cur)))
    inicios.append((n, None))
    for (a, v), (b, _) in zip(inicios, inicios[1:]):
        larg[a:b] = v["largura"]
        prof[a:b] = v["profundidade"]
        tipo[a:b] = [v["tipo"]] * (b - a)
    # transição suave entre trechos (média móvel de 24 blocos)
    k = np.ones(25) / 25
    larg = np.convolve(np.pad(larg, 12, mode="edge"), k, "valid")
    prof = np.convolve(np.pad(prof, 12, mode="edge"), k, "valid")
    return larg, prof, tipo


def _margens(item, controle, n):
    m = item.get("margens") or {}
    pad = m.get("padrao", "pedra")
    out = [pad] * n
    for t in sorted(m.get("trechos") or [], key=lambda t: t.get("de", 0)):
        a = int(controle[min(int(t.get("de", 0)), len(controle) - 1)])
        b = int(controle[min(int(t["ate"]), len(controle) - 1)]) if "ate" in t else n
        out[a:b] = [t["tipo"]] * (b - a)
    return out


FATOR_TIPO = {"normal": 1.0, "vau": 0.8, "fundo": 1.0, "corredeira": 0.25}


def _ritmo(n, larg_base, semente, tipo):
    """O ritmo do rio: uma sequência de poços, rasos e gargantas, um a cada ~3 a 5 larguras. Devolve o fator de
    largura, o de profundidade e a feição de cada amostra (o nó vale em cheio e some na emenda com o vizinho)."""
    rng = np.random.default_rng(semente & 0x7FFFFFFF)
    nos, fw, fp, nomes = [0.0], [1.0], [1.0], [""]
    s, ultimo = 0.0, ""
    faixas = {"poco": ((1.45, 2.0), (1.5, 2.1), 3.0), "raso": ((1.3, 1.8), (0.45, 0.7), 3.0),
              "garganta": ((0.52, 0.7), (1.1, 1.5), 2.0), "": ((0.9, 1.1), (0.85, 1.15), 1.5)}
    while s < n:
        s += max(float(larg_base[min(int(s), n - 1)]), 7.0) * rng.uniform(2.6, 5.0)
        opcoes = [f for f in faixas if f != ultimo or not f]
        pesos = np.array([faixas[f][2] for f in opcoes])
        f = opcoes[int(rng.choice(len(opcoes), p=pesos / pesos.sum()))]
        nos.append(s)
        fw.append(rng.uniform(*faixas[f][0]))
        fp.append(rng.uniform(*faixas[f][1]))
        nomes.append(f)
        ultimo = f
    t = np.arange(n, dtype=np.float64)
    nos, fw, fp = np.array(nos), np.array(fw), np.array(fp)
    i = np.clip(np.searchsorted(nos, t, "right") - 1, 0, len(nos) - 2)
    u = suave((t - nos[i]) / np.maximum(nos[i + 1] - nos[i], 1e-9))
    larg = fw[i] * (1 - u) + fw[i + 1] * u
    prof = fp[i] * (1 - u) + fp[i + 1] * u
    feicao = np.array(nomes, dtype=object)[np.where(u < 0.5, i, i + 1)]
    parado = np.array([t_ in ("vau", "fundo") for t_ in tipo])       # o desenho do trecho manda
    larg[parado] = 1.0 + (larg[parado] - 1.0) * 0.3
    prof[parado] = 1.0 + (prof[parado] - 1.0) * 0.3
    feicao[parado] = ""
    return larg, prof, feicao


def montar_rio(item, ctx: Contexto) -> Rio:
    """Linha do rio: os pontos de controle suavizados, mais o meandro grande (curvas do tamanho de ~10 larguras,
    amplitude `sinuosidade` x 2,5 larguras; pouco na corredeira) e o meandro miúdo (`meandro`, em blocos).
    Largura e profundidade variam ao longo do rio (`variacao`), e a curva fica mais funda."""
    ctrl = np.asarray(item["pontos"], dtype=np.float64)
    linha = reamostrar(suavizar_linha(ctrl, 1.0), 1.0)
    n0 = len(linha)
    controle0 = np.array([int(np.argmin(np.hypot(*(linha - c).T))) for c in ctrl])
    larg0, _, tipo0 = _por_trecho(item, len(ctrl), controle0, n0)
    s = np.arange(n0, dtype=np.float64)
    zero = np.zeros_like(s)
    sem = ctx.semente(item, "meandro")
    off = np.zeros(n0)
    sin = float(item.get("sinuosidade", 1.0))
    if sin > 0:
        fator = np.convolve(np.pad(np.array([FATOR_TIPO.get(t, 1.0) for t in tipo0]), 30, mode="edge"),
                            np.ones(61) / 61, "valid")
        lw = np.convolve(np.pad(larg0, 40, mode="edge"), np.ones(81) / 81, "valid")
        # fase acumulada: o comprimento de onda acompanha a largura do rio
        fase = np.cumsum(1.0 / np.maximum(10.0 * lw, 60.0))
        onda = fbm(fase * 100.0, zero, sem + 7, 100.0, 2)
        off += sin * 2.5 * lw * np.clip(onda * 1.6, -1.2, 1.2) * fator
    meandro = float(item.get("meandro", 6.0))
    if meandro > 0:
        off += meandro * fbm(s, zero, sem, 110, 3)
    if np.any(off):
        rampa = np.clip(np.minimum(s, s[-1] - s) / 60.0, 0, 1)    # nascente e foz ficam no lugar
        off *= rampa
        linha = linha + normais(linha) * off[:, None]
        linha = reamostrar(linha, 1.0)
    n = len(linha)
    controle = np.array([int(np.argmin(np.hypot(*(linha - c).T))) for c in ctrl])
    larg, prof, tipo = _por_trecho(item, len(ctrl), controle, n)
    var = float(item.get("variacao", 1.0))
    feicao = np.array([""] * n, dtype=object)
    if var > 0:
        t = np.arange(n, dtype=np.float64)
        z = np.zeros(n)
        fw, fp, feicao = _ritmo(n, larg, sem + 21, tipo)
        peso = min(var, 1.0)
        larg = larg * (1.0 + (fw - 1.0) * peso) * np.clip(1.0 + var * 0.2 * fbm(t, z, sem + 11, 70, 3), 0.7, 1.3)
        prof = prof * (1.0 + (fp - 1.0) * peso) * np.clip(1.0 + var * 0.2 * fbm(t, z, sem + 12, 50, 2), 0.7, 1.3)
        larg = np.maximum(larg, 3.5)
    # curvatura (1/blocos, com sinal: + vira à esquerda); a curva cava mais
    tg = np.gradient(linha, axis=0)
    tg /= np.maximum(np.hypot(tg[:, 0], tg[:, 1]), 1e-9)[:, None]
    dt = np.gradient(tg, axis=0)
    kap = tg[:, 0] * dt[:, 1] - tg[:, 1] * dt[:, 0]
    kap = np.convolve(np.pad(kap, 12, mode="edge"), np.ones(25) / 25, "valid")
    curva = np.clip(kap * larg * 2.0, -1.0, 1.0)
    prof = prof * (1.0 + 0.45 * np.abs(curva))
    meias = []
    for sal in (31, 47):                              # cada margem com o seu recorte
        m = larg / 2.0
        if var > 0:
            t = np.arange(n, dtype=np.float64)
            z = np.zeros(n)
            peso = min(var, 1.0)
            m = m * (1.0 + peso * 0.3 * fbm(t, z, sem + sal, 26, 2)) + peso * 1.3 * fbm(t, z, sem + sal + 1, 8, 2)
        meias.append(np.maximum(m, 1.6))
    rio = Rio(id=item["id"], centro=linha, largura=meias[0] + meias[1], profundidade=prof, tipo=tipo,
              margem=_margens(item, controle, n), controle=controle)
    rio.curva = curva
    rio.meia_e, rio.meia_d = meias
    rio.feicao = feicao
    rio.natural = var
    rio.semente = sem
    rio.vale = float(item.get("vale", VALE_MAX))
    rio.cenario = float(item.get("cenario", 1.0))
    rio.bancadas = float(item.get("bancadas", 34.0))
    return rio


def _amostra(h, g: Grade, pts):
    """Altura na coluna de cada ponto (fora da grade: +inf)."""
    i = np.floor(pts[:, 0] - g.xs[0] + 0.5).astype(int)
    j = np.floor(pts[:, 1] - g.zs[0] + 0.5).astype(int)
    ok = (i >= 0) & (j >= 0) & (i < h.shape[1]) & (j < h.shape[0])
    out = np.full(len(pts), np.inf)
    out[ok] = h[j[ok], i[ok]]
    return out


CORTE_MAX = 3        # quantos blocos o estirão pode cortar abaixo do chão antes de virar degrau
ESTIRAO_MAX = 260    # comprimento máximo de um estirão (blocos)
SUBIDA_MAX = 80      # quanto do rio antes de uma água mais alta sobe até ela sem aviso (blocos)
PATAMAR_MIN = 24     # um patamar menor que isto não existe: os degraus se juntam numa queda só
CHEGADA = 16         # blocos planos, já no nível de quem recebe, antes de um rio entrar noutra água
QUEDA = 3            # degrau a partir do qual é cachoeira (poço no pé)
PONTA = 32           # sobra de rio depois de atravessar a água de quem recebe


def niveis(rio: Rio, h, g: Grade, nivel_do_mar: int, agua_antes=None):
    """Nível da água ao longo do rio, em estirões: trechos longos de nível constante, separados por degraus de
    até CORTE_MAX blocos (corredeira) ou por quedas de verdade (onde o chão despenca).

    O nível bruto é o chão mais baixo em volta do eixo, menos 1, em mínimo corrido da nascente para a foz (a
    água nunca sobe). Um estirão segura o nível enquanto o bruto não cai mais que CORTE_MAX abaixo dele, e fica
    no menor bruto do trecho (o leito é cavado até lá). Dentro de água de antes (lago, rio anterior) o nível é o
    dela, e o estirão que sai dela começa nesse nível: o rio sai do lago sem degrau."""
    n = len(rio.centro)
    minimo = np.full(n, np.inf)
    nrm = normais(rio.centro)
    sup = h if agua_antes is None else np.maximum(h, agua_antes + 2.0)
    for f in np.linspace(-0.5, 0.5, 5):
        pts = rio.centro + nrm * (rio.largura * f)[:, None]
        minimo = np.minimum(minimo, _amostra(sup, g, pts))
    chao = minimo - 1.0
    bruto = np.floor(chao) - 1
    ok = np.isfinite(bruto)
    if ok.any():
        # fora da vitrine não há chão para medir: o rio que entra pela borda chega no nível do primeiro chão de
        # dentro, e o que sai continua no do último (antes, entrar pela borda afundava o rio todo ao nível do mar)
        i = np.arange(n)
        perto = np.maximum.accumulate(np.where(ok, i, -1))
        bruto = bruto[np.where(perto >= 0, perto, np.argmax(ok))]
    else:
        bruto[:] = nivel_do_mar - 1
    bruto = np.maximum(np.minimum.accumulate(bruto), nivel_do_mar - 1).astype(int)
    # água de antes no eixo: o rio corre dentro dela (lago) e fica no nível dela
    dentro = np.zeros(n, dtype=bool)
    rio.avisos = []
    if agua_antes is not None:
        ac = _amostra(np.where(np.isfinite(agua_antes), agua_antes, -1e9), g, rio.centro)
        dentro = (ac > -1e8) & np.isfinite(ac)
        # dentro do lago o rio fica no nível do lago (a beira não puxa para baixo)
        bruto = np.where(dentro, np.round(np.where(dentro, ac, 0)), bruto).astype(int)
        # chegando noutra água (lago ou rio de antes): os últimos blocos antes da entrada ficam exatamente no
        # nível dela. Se o rio vem mais alto, a queda é antes; se vem mais baixo, o trecho sobe até ela.
        for e in np.nonzero(dentro[1:] & ~dentro[:-1])[0] + 1:
            L = bruto[e]
            j = e - 1
            while j >= 0 and not dentro[j] and (e - j <= CHEGADA or bruto[j] < L):
                bruto[j] = L
                j -= 1
            if e - j - 1 > SUBIDA_MAX:
                rio.avisos.append(f"{rio.id}: sobe {e - j - 1} blocos para chegar na água de nível {L}")
        # a água nunca sobe: o que vem depois não fica acima do que veio antes (dentro d'água vale a de lá)
        bruto = np.where(dentro, bruto, np.minimum.accumulate(bruto))
    lv = bruto.copy()
    a = 0
    while a < n:
        if dentro[a]:
            lv[a] = bruto[a]
            a += 1
            continue
        # saindo de um lago: o primeiro estirão fica no nível do lago (o dique segura as margens)
        saida = a > 0 and dentro[a - 1]
        ref = lv[a - 1] if saida else bruto[a]
        b = a
        while b + 1 < n and not dentro[b + 1] and b + 1 - a < ESTIRAO_MAX and ref - bruto[b + 1] <= CORTE_MAX:
            b += 1
        lv[a:b + 1] = ref if saida else bruto[b]
        a = b + 1
    lv = np.maximum(np.minimum.accumulate(lv), nivel_do_mar - 1).astype(int)
    lv = juntar_patamares(lv, dentro)
    # a ponta que atravessa a água de quem recebe e sai do outro lado continua no nível dela
    molhadas = np.nonzero(dentro)[0]
    if len(molhadas) and 0 < n - 1 - molhadas[-1] <= PONTA:
        lv[molhadas[-1] + 1:] = lv[molhadas[-1]]
    rio.nivel = lv
    rio.dentro = dentro
    rio.bruto = bruto
    d = -np.diff(lv)
    rio.quedas = [(int(i), int(d[i])) for i in np.nonzero(d >= QUEDA)[0]]
    return lv


def _corridas(lv, dentro):
    """[(a, b, nível, dentro)] dos trechos de mesmo nível (b exclusivo)."""
    out, a = [], 0
    for i in range(1, len(lv) + 1):
        if i == len(lv) or lv[i] != lv[a] or dentro[i] != dentro[a]:
            out.append((a, i, int(lv[a]), bool(dentro[a])))
            a = i
    return out


def juntar_patamares(lv, dentro):
    """Nenhum patamar curto no meio do caminho: a escada de pocinhas vira uma queda só. O patamar curto desce
    para o nível do seguinte (a queda anda para montante, num entalhe) até o poço juntado ter PATAMAR_MIN.
    A nascente fica; o que está dentro de outra água não se mexe."""
    lv = lv.copy()
    mudou = True
    while mudou:
        mudou = False
        cs = _corridas(lv, dentro)
        for q in range(1, len(cs) - 1):
            a, b, nivel, d_ = cs[q]
            _, _, prox, d2 = cs[q + 1]
            if not d_ and not d2 and b - a < PATAMAR_MIN and prox < nivel < cs[q - 1][2]:
                lv[a:b] = prox
                mudou = True
                break
    return lv


@dataclass
class Camadas:
    """A água coluna por coluna, enquanto é montada."""
    nivel: np.ndarray
    dono: np.ndarray
    amostra: np.ndarray
    leito: np.ndarray
    pedras: np.ndarray
    rocha: np.ndarray

    @classmethod
    def vazias(cls, forma):
        return cls(np.full(forma, -np.inf), np.full(forma, -1, np.int16), np.full(forma, -1, np.int32),
                   np.zeros(forma, np.int8), np.zeros(forma, bool), np.zeros(forma, bool))


def _mosaico(X, Z, semente, prof, rapido, margem):
    """O leito de cada coluna: areia no raso, cascalho no meio, argila no fundo; pedra onde a água corre; lama
    nas margens de lama e junco. Em manchas, nunca um bloco só."""
    a = fbm(X, Z, semente, 11, 2)
    b = fbm(X, Z, semente + 1, 5, 2)
    out = np.full(X.shape, LEITOS.index("minecraft:gravel"), np.int8)

    def pinta(m, nome):
        out[m] = LEITOS.index(nome)
    pinta((prof <= 1.6) & (a > -0.1), "minecraft:sand")
    pinta((prof <= 1.6) & (b > 0.55), "minecraft:coarse_dirt")
    pinta((prof > 3.0) & (a > 0.15), "minecraft:clay")
    pinta((prof > 3.0) & (b < -0.5), "minecraft:dirt")
    pinta((prof > 1.6) & (prof <= 3.0) & (a > 0.5), "minecraft:sand")
    pinta(rapido & (a > -0.25), "minecraft:stone")
    pinta(rapido & (b > 0.2), "minecraft:cobblestone")
    pinta(rapido & (b < -0.45), "minecraft:andesite")
    pinta((b > 0.62) & ~rapido, "minecraft:mossy_cobblestone")
    lama = np.isin(margem, ("lama", "junco", "varzea"))
    pinta(lama & (a > -0.3), "minecraft:mud")
    pinta(lama & (b > 0.4), "minecraft:clay")
    pinta((margem == "areia") & (b < 0.45), "minecraft:sand")
    return out


def _pocos(rio: Rio):
    """O poço redondo no pé de cada queda: (índice, cx, cz, raio, fundura, nível). Cobre a boca inteira."""
    out = []
    n = len(rio.centro)
    dentro = rio.dentro
    for iq, alt in rio.quedas:
        meia = max(rio.meia_e[iq], rio.meia_d[iq])
        raio = float(np.clip(meia * 1.5 + alt / 9.0, meia + 2.0, 20.0))
        if dentro[min(iq + 1, n - 1)]:
            continue                                      # cai direto noutra água: ela é o poço
        k = min(iq + 1 + int(round(raio * 0.75)), n - 1)
        out.append((iq, float(rio.centro[k, 0]), float(rio.centro[k, 1]), raio,
                    float(np.clip(2.5 + alt / 10.0, 3.0, 10.0)), int(rio.nivel[min(iq + 1, n - 1)])))
    return out


def _ate_a_queda(nivel):
    """Quantas amostras faltam, de cada uma, até a boca da próxima queda (99 = longe)."""
    n = len(nivel)
    out = np.full(n, 99)
    for i in range(n - 2, -1, -1):
        out[i] = 0 if nivel[i + 1] < nivel[i] else min(out[i + 1] + 1, 99)
    return out


def cavar_rio(h, g: Grade, rio: Rio, ctx: Contexto, cam: Camadas, eu: int):
    n = len(rio.centro)
    alcance = float(max(rio.meia_e.max(), rio.meia_d.max()) + VARZEA + 2)
    d, s = dist_linha(g, rio.centro, alcance)
    ok = np.isfinite(d)
    if not ok.any():
        return h
    jj, ii = np.nonzero(ok)
    dd = d[ok]
    k = np.clip(np.rint(s[ok] + (1.8 * fbm(g.xs[ii], g.zs[jj], ctx.semente({"id": rio.id}, "boca"), 7, 2)
                                  if rio.natural > 0 else 0.0)).astype(int), 0, n - 1)   # a boca é torta
    hv = h[ok]
    X = g.xs[ii]
    Z = g.zs[jj]
    L = rio.nivel[k].astype(np.float64)
    P = rio.profundidade[k].copy()
    tipos = np.array(rio.tipo)[k]
    marg = np.array(rio.margem)[k]
    feic = rio.feicao[k]
    bh, bw, decl = (np.array([MARGENS[m][q] for m in rio.margem], dtype=np.float64)[k] for q in (0, 1, 2))
    sem = ctx.semente({"id": rio.id}, "leito")
    # lado de cada coluna (+ esquerda da direção) e a curva no trecho: o fundo vai para o lado de fora da curva
    # (barranco fundo) e o lado de dentro fica raso (a prainha da curva)
    tg = np.gradient(rio.centro, axis=0)
    tg /= np.maximum(np.hypot(tg[:, 0], tg[:, 1]), 1e-9)[:, None]
    rel = np.c_[X - rio.centro[k, 0], Z - rio.centro[k, 1]]
    lado = np.sign(tg[k, 0] * rel[:, 1] - tg[k, 1] * rel[:, 0])
    w = np.where(lado >= 0, rio.meia_e[k], rio.meia_d[k])
    if rio.natural > 0:                                      # o recorte miúdo da beira
        w = np.maximum(w + 0.9 * fbm(X, Z, sem + 3, 6, 2), 1.4)
    # a boca alarga com a altura (queda alta não é um fio d'água), com a largura irregular
    junto = np.full(n, 0.0)
    for iq, alt in rio.quedas:
        peso = 1.0 - suave((np.abs(np.arange(n) - iq - 1.0) - 4.0) / 8.0)
        junto = np.maximum(junto, float(np.clip(2.6 + alt / 40.0, 2.6, 6.0)) * peso)
    w = np.maximum(w, junto[k] * (1.0 + 0.22 * fbm(X, Z, sem + 31, 4, 1)))
    curva = rio.curva[k]
    qs = np.clip(lado * dd / np.maximum(w, 0.5), -1, 1)          # -1..1 através do canal
    c0 = -0.45 * curva                                           # o fundo anda para fora da curva
    u = np.where(qs >= c0, (qs - c0) / np.maximum(1 - c0, 0.2), (qs - c0) / np.maximum(1 + c0, 0.2))
    q = np.clip(np.abs(u), 0, 1)
    forma = np.where(tipos == "vau", 1 - q ** 4, np.where(tipos == "fundo", 1 - q ** 1.5, 1 - q * q))
    rug = (0.5 + 0.35 * min(rio.natural, 1.0)) * fbm(X, Z, sem, 9, 2)
    # a soleira: antes de uma queda o fundo sobe e fica plano, com 1 bloco de água (é dela que a água
    # transborda; funda, sobraria um paredão de água parada na face)
    falta = _ate_a_queda(rio.nivel)[k]
    t = suave((falta - 2.0) / 6.0)
    P = 1.0 + (P - 1.0) * t
    forma = np.where((falta <= 3) & (np.abs(qs) < 0.92), 1.0, forma)
    rug = rug * t
    dentro_canal = dd < w
    leito = L - P * forma + 1.0 + rug
    # o poço no pé de cada queda: redondo, de borda irregular, só para jusante da boca
    no_poco = np.zeros(len(dd), bool)
    for iq, cx, cz, raio, fundura, lp in _pocos(rio):
        r = np.hypot(X - cx, Z - cz) / (raio * (1.0 + 0.18 * fbm(X, Z, sem + 5, 9, 2)))
        m = (r < 1.0) & (k > iq) & (rio.nivel[k] == lp)
        fundo = lp + 1.0 - (1.0 + (fundura - 1.0) * np.clip(1.0 - r * r, 0, 1))
        leito = np.where(m, np.where(dentro_canal, np.minimum(leito, fundo), fundo), leito)
        no_poco |= m
    dentro_canal = dentro_canal | no_poco
    db = np.maximum(dd - w, 0.0)
    # as margens variam: barranco alto do lado de fora da curva, prainha por dentro, e trechos quase rasos
    if rio.natural > 0:
        fora = np.clip(-lado * curva * 2.0, -1.0, 1.0)                              # + = lado de fora
        bh = bh * np.clip(1.0 + 1.3 * fbm(X, Z, sem + 9, 34, 2) + 1.1 * fora, 0.1, 3.2)
        decl = decl * np.clip(1.0 + 0.8 * fbm(X, Z, sem + 13, 52, 2) + 0.7 * fora, 0.35, 2.4)
        bw = bw * np.clip(1.0 - 0.5 * fora, 0.6, 2.0)
    # o vale não tem degrau: fora da borda que segura a água, ele segue o nível amaciado ao longo do rio, e a
    # amostra de cada coluna é torcida por ruído (senão cada queda vira um muro reto atravessando a várzea)
    macio = rio.nivel.astype(np.float64)
    for janela in (24, 24):
        macio = np.convolve(np.pad(macio, janela, mode="edge"), np.ones(2 * janela + 1) / (2 * janela + 1), "valid")
    torto = np.clip(s[ok] + fbm(X, Z, sem + 29, 22, 3) * np.minimum(db, 18.0), 0, n - 1)
    Lv = L + (np.interp(torto, np.arange(n), macio) - L) * suave((db - 1.0) / 5.0)
    # vale em calha: sobe devagar perto do rio e cada vez mais rápido, até encontrar o terreno sem vinco
    longe = np.maximum(db - bw, 0)
    margem_h = Lv + 1.0 + bh * suave(db / bw) + longe * decl + longe * longe / 110.0
    peso = 1.0 - suave((db - 0.7 * VARZEA) / (0.3 * VARZEA))
    teto = max(float(rio.vale), 0.1)
    baixa = (hv - np.minimum(hv, margem_h)) * peso
    corte = hv - teto * np.tanh(baixa / teto)             # o relevo desenhado manda; a várzea só assenta
    # a margem nunca fica abaixo da água nos primeiros blocos (a água não vaza)
    # (no nível do mar o próprio mar segura a água: sem dique)
    antes = cam.nivel[ok]
    ja = np.isfinite(antes)                       # água de antes: o dono dela continua mandando
    corte = np.where((db < 3.0) & (L >= ctx.nivel_do_mar), np.maximum(corte, L + 1.0), corte)
    # dentro do canal o fundo é o desenhado: cava o que sobra e enche o que falta (nada de placa de água
    # pendurada onde o chão despencava antes da boca)
    novo = np.where(dentro_canal, leito, corte)
    novo = np.where(ja, np.where(dentro_canal & (antes == L), np.minimum(hv, leito), hv), novo)
    h[ok] = novo
    # as colunas molhadas deste rio
    gy = np.ceil(novo - 0.5) - 1
    molha = dentro_canal & ~ja & (gy < L) & (L >= ctx.nivel_do_mar - 1)
    mj, mi = jj[molha], ii[molha]
    cam.nivel[mj, mi] = L[molha]
    cam.dono[mj, mi] = eu
    cam.amostra[mj, mi] = k[molha]
    rapido = (tipos == "corredeira") | (feic == "garganta") | (falta <= 6) | no_poco
    cam.leito[mj, mi] = _mosaico(X[molha], Z[molha], sem + 17, (L - gy)[molha], rapido[molha], marg[molha])
    # a faixa da margem que segura esta água (rios de depois não podem baixá-la)
    faixa = (db < 3.0) & ~dentro_canal & (L >= ctx.nivel_do_mar)
    rio.margem_faixa = (jj[faixa], ii[faixa], L[faixa] + 1.0)
    return h


def _gota(h, g: Grade, cam: Camadas, eu: int, cx, cz, rx, rz, ang, topo, nivel, semente, pedra):
    """Uma pedra ou ilha dentro da água do rio `eu`: uma elipse irregular que sai da água e desce em degrau por
    baixo dela. Só mexe em coluna molhada deste rio, no mesmo nível."""
    r = max(rx, rz) * 1.5 + 2
    sl = g.janela(cx - r, cz - r, cx + r, cz + r)
    if sl is None:
        return
    X, Z = Grade(g.xs[sl[1]], g.zs[sl[0]]).malha()
    ca, sa = np.cos(ang), np.sin(ang)
    a = (X - cx) * ca + (Z - cz) * sa
    b = -(X - cx) * sa + (Z - cz) * ca
    e = np.hypot(a / rx, b / rz) * (1.0 + 0.28 * fbm(X, Z, semente, max(rz, 3.0), 2))
    minha = (cam.dono[sl] == eu) & (cam.nivel[sl] == nivel)
    fora = minha & (e < 1.0)
    if not fora.any():
        return
    hs = h[sl].copy()
    alto = nivel + 1.0 + (topo - nivel) * np.clip(1.0 - e * e, 0, 1)      # o bloco de cima >= o da água
    hs[fora] = np.maximum(hs[fora], alto[fora])
    pe = minha & (e >= 1.0) & (e < 1.35)                                  # o pé submerso
    hs[pe] = np.maximum(hs[pe], np.minimum(nivel - 0.4, hs[pe] + 1.4))
    h[sl] = hs
    nv, dn, am, pd = (c[sl].copy() for c in (cam.nivel, cam.dono, cam.amostra, cam.pedras))
    nv[fora], dn[fora], am[fora] = -np.inf, -1, -1
    if pedra:
        pd[fora] = True
    cam.nivel[sl], cam.dono[sl], cam.amostra[sl], cam.pedras[sl] = nv, dn, am, pd


CENARIO_MIN = 6      # degrau a partir do qual a queda ganha cenário de rocha


def _filtro(a, op, r: int = 2):
    """Mínimo ou máximo móvel (2r+1) x (2r+1), em duas passadas, com a borda replicada."""
    for eixo in (0, 1):
        p = np.pad(a, [(r, r) if q == eixo else (0, 0) for q in (0, 1)], mode="edge")
        n = a.shape[eixo]
        a = op(np.stack([np.take(p, np.arange(k, k + n), axis=eixo) for k in range(2 * r + 1)]), axis=0)
    return a


def moldar_queda(h, g: Grade, rio: Rio, iq: int, alt: int, cam: Camadas):
    """O relevo que explica a cachoeira (2026-11-29, "o relevo que leva a queda tem que ser natural"): um circo de
    rocha em ferradura, com a boca no fundo da reentrância.

    - **ombros** dos dois lados sustentam a boca e avançam em contrafortes que descem em degraus quebrados;
    - **a ferradura**: à frente da linha do paredão (recuada no meio, adiantada nos lados) o chão é limpo até o pé,
      então a água nunca sai de um bico solto;
    - **o pé**: rampa de pedra caída subindo para a face e para os lados.

    Só mexe em coluna seca, torce tudo por ruído e some nas bordas da janela. A beira que segura a água fica."""
    if alt < CENARIO_MIN or rio.cenario <= 0:
        return
    n = len(rio.centro)
    boca = rio.centro[iq]
    d = rio.centro[min(iq + 7, n - 1)] - rio.centro[max(iq - 7, 0)]
    d = d / max(float(np.hypot(*d)), 1e-9)
    L = float(rio.nivel[iq])
    baixo = float(rio.nivel[min(iq + 1, n - 1)])
    meia = float(max(rio.meia_e[iq], rio.meia_d[iq]))
    forca = float(rio.cenario)
    W = float(np.clip(meia * 2.2 + alt * 0.10, 9.0, 26.0))          # meia largura do circo
    A = float(np.clip(alt * 0.19, 5.0, 17.0)) * forca              # quanto os lados avançam além da boca
    R = W * 1.9                                                     # até onde se mexe para os lados
    tras = float(np.clip(10.0 + alt * 0.2, 12.0, 30.0))
    frente = A + float(np.clip(alt * 0.55 + 14.0, 18.0, 52.0))
    alcance = float(np.hypot(R + 8, max(tras, frente) + 8))
    sl = g.janela(boca[0] - alcance, boca[1] - alcance, boca[0] + alcance, boca[1] + alcance)
    if sl is None:
        return
    X, Z = Grade(g.xs[sl[1]], g.zs[sl[0]]).malha()
    sem = (rio.semente + 7919 * (iq + 1)) & 0x7FFFFFFF
    u0 = (X - boca[0]) * d[0] + (Z - boca[1]) * d[1]               # + para jusante
    v0 = -(X - boca[0]) * d[1] + (Z - boca[1]) * d[0]
    u = u0 + 3.2 * fbm(X, Z, sem, 17, 2)
    va = np.abs(v0 + 3.5 * fbm(X, Z, sem + 2, 13, 3))
    # a linha do paredão: no meio passa na boca, nos lados avança (a ferradura), e ainda ondula
    face = A * np.clip((va - meia) / max(W - meia, 1.0), 0.0, 1.15) ** 1.4 + 2.4 * fbm(X, Z, sem + 3, 11, 2)
    face = np.where(va < meia + 1.5, np.minimum(face, 0.8), face)
    some = 1.0 - suave((va - W) / (R - W))
    some_tras = 1.0 - suave((-u - 0.45 * tras) / (0.55 * tras))
    hv = h[sl].copy()
    novo = hv.copy()
    lado_v = np.where(v0 >= 0, 1, -1)

    # os ombros: logo ao lado da boca a rocha sobe acima da água (ela sai de um entalhe, não da linha do céu),
    # com um lado mais alto que o outro
    rng = np.random.default_rng(sem)
    alto_lado = np.where(lado_v == rng.choice([-1, 1]), 1.0, 0.55)
    teto = (3.0 + alt * 0.075) * alto_lado
    ombro = np.clip((va - meia - 0.5) * 1.5, 0.0, teto) + 1.8 * fbm(X, Z, sem + 4, 13, 2) * suave((va - meia) / 4.0)
    topo = L + 1.0 + np.maximum(ombro, 0.0)
    lateral = suave((va - meia - 0.5) / 2.5)                        # sem muro encostado no fio d'água
    longe_lado = 1.0 - suave((va - meia - W * 0.55) / (W * 0.6))
    sobe = (u <= face) & (va > meia + 0.5)
    ergue = np.maximum(topo - hv, 0.0) * longe_lado * some_tras * lateral * min(forca, 1.0)
    novo = np.where(sobe, hv + ergue, novo)

    # as bancadas: o paredão dos lados desce em lances de rocha, cada um com a sua beira torta; a largura e a
    # altura dos patamares mudam ao longo da face. No vão da água não há bancada: a queda é livre
    nb = int(np.clip(round(alt / 11.0), 2, 6))
    S = float(min(np.clip(alt * 0.55 + 5.0, 8.0, 34.0), rio.bancadas))   # quanto as bancadas avançam
    e = u - face
    caiu = np.zeros(X.shape)
    for j in range(nb):
        beira_j = S * (j + 0.75) / nb + (S / nb) * 1.5 * fbm(X, Z, sem + 40 + j * 2, 8, 2) \
            + (S / nb) * 0.7 * fbm(X, Z, sem + 41 + j * 2, 4, 1)
        peso_j = np.clip(1.0 + 0.6 * fbm(X, Z, sem + 60 + j, 17, 2), 0.35, 1.7)
        caiu = caiu + np.where(e > beira_j, peso_j, 0.0)
    soma = np.zeros(X.shape)
    for j in range(nb):
        soma = soma + np.clip(1.0 + 0.6 * fbm(X, Z, sem + 60 + j, 17, 2), 0.35, 1.7)
    queda_frac = caiu / np.maximum(soma, 1e-9)
    lance = L + 1.0 + np.clip(ombro, 0.0, teto) * (1.0 - queda_frac) - (alt + 0.5) * queda_frac \
        + 1.1 * fbm(X, Z, sem + 8, 4, 2)

    # o pé: rampa de pedra caída subindo para a face e para os lados
    encosta = np.maximum(e - S * 0.5, 0.0)
    talus = min(alt * 0.2, 10.0) * (1.0 - suave(encosta / (5.0 + alt * 0.07))) * np.clip(va / W - 0.15, 0.0, 1.0)
    miudo = 1.8 * fbm(X, Z, sem + 6, 6, 2) + 1.1 * fbm(X, Z, sem + 7, 3, 1)
    piso = baixo + 1.0 + np.maximum(talus + miudo * suave((va - meia) / 3.0), 0.0)

    desce = u > face
    some_frente = 1.0 - suave((e - (S + 3.0)) / max(frente - A, 6.0))
    abre = meia + 1.0 + np.clip(e, 0.0, S) * 0.34                  # o vão abre em funil para a frente
    no_vao = 1.0 - suave((va - abre) / 3.0)                        # 1 no vão da água, 0 nas bancadas
    # nas bancadas o chão vai para o lance (cortando o que sobra e erguendo o que falta, para o lance existir
    # mesmo onde o paredão já era a prumo); no vão só se corta, até o pé
    alvo = np.maximum(lance, piso)
    w_banc = some * (1.0 - suave((e - S) / 4.0)) * min(forca, 1.0)
    bancada = hv + (alvo - hv) * w_banc
    bancada = bancada - np.maximum(bancada - np.maximum(alvo, baixo + 1.0), 0.0) * some * some_frente * (1.0 - w_banc)
    livre = hv - np.maximum(hv - piso, 0.0) * some * some_frente * suave(e / 1.6 + 0.35)
    novo = np.where(desce, bancada * (1.0 - no_vao) + livre * no_vao, novo)

    # nem agulha nem fenda de um ou dois blocos (num paredão alto, qualquer borda torta vira uma)
    liso = _filtro(_filtro(novo, np.min), np.max)                    # tira o que é fino e alto
    liso = _filtro(_filtro(liso, np.max), np.min)                    # fecha o que é fino e fundo
    novo = np.where(np.abs(novo - hv) > 0.5, liso, novo)

    # a água e a beira que a segura ficam como estão
    nv = cam.nivel[sl]
    molhado = np.isfinite(nv)
    beira = np.full(nv.shape, -np.inf)
    cheio = np.where(molhado, nv, -np.inf)
    for _ in range(2):
        for dz, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
            viz = np.roll(cheio, (dz, dx), (0, 1))
            beira = np.maximum(beira, viz)
        cheio = np.maximum(cheio, beira)
    novo = np.where(beira > -np.inf, np.maximum(novo, np.minimum(hv, beira + 1.4)), novo)
    novo = np.where(molhado, hv, novo)
    h[sl] = novo
    mexeu = (~molhado) & (np.abs(novo - hv) > 1.0)
    face_boca = (~molhado) & (va < W * 1.15) & (u > -4) & (u < frente * 0.8)
    rocha = cam.rocha[sl]
    cam.rocha[sl] = rocha | mexeu | face_boca


def dentes(h, g: Grade, rio: Rio, iq: int, alt: int, cam: Camadas, eu: int):
    """Pedras na própria boca de uma queda larga: dividem a lâmina em fios de larguras diferentes."""
    if alt < CENARIO_MIN or rio.cenario <= 0:
        return
    meia = float(min(rio.meia_e[iq], rio.meia_d[iq]))
    if meia < 2.7:
        return
    rng = np.random.default_rng((rio.semente + 104729 * (iq + 1)) & 0x7FFFFFFF)
    n = len(rio.centro)
    tg = rio.centro[min(iq + 5, n - 1)] - rio.centro[max(iq - 5, 0)]
    tg = tg / max(float(np.hypot(*tg)), 1e-9)
    nrm = np.array((tg[1], -tg[0]))
    quantos = 1 if meia < 4.2 else 2
    postos = [rng.uniform(-0.2, 0.45)] if quantos == 1 else [rng.uniform(-0.55, -0.25), rng.uniform(0.2, 0.5)]
    for desvio in postos:
        c = rio.centro[iq] + nrm * desvio * meia - tg * rng.uniform(0.0, 1.5)
        raio = rng.uniform(0.75, max(0.8, meia * 0.2))
        _gota(h, g, cam, eu, c[0], c[1], raio * 2.2, raio, float(np.arctan2(tg[1], tg[0])),
              rio.nivel[iq] + rng.uniform(1.0, 2.8), rio.nivel[iq], int(rng.integers(1 << 30)), True)


def feicoes(h, g: Grade, rio: Rio, cam: Camadas, eu: int):
    """O que quebra a canaleta: ilhas compridas nos rasos largos, pedras nas gargantas, nas corredeiras e no pé
    das quedas, e uma pedra solta de vez em quando. Sempre sobra passagem para a água."""
    if rio.natural <= 0:
        return
    n = len(rio.centro)
    rng = np.random.default_rng((rio.semente + 91) & 0x7FFFFFFF)
    tg = np.gradient(rio.centro, axis=0)
    tg /= np.maximum(np.hypot(tg[:, 0], tg[:, 1]), 1e-9)[:, None]
    nrm = normais(rio.centro)

    def livre(i, folga):
        """Longe de queda (com folga) e fora de outra água."""
        a, b = max(i - folga - 4, 0), min(i + folga + 5, n)
        return not rio.dentro[a:b].any() and rio.nivel[a] == rio.nivel[b - 1]

    def poe(i, desvio, rx, rz, alto, pedra):
        meia = min(rio.meia_e[i], rio.meia_d[i])
        c = rio.centro[i] + nrm[i] * desvio * meia
        _gota(h, g, cam, eu, c[0], c[1], rx, rz, float(np.arctan2(tg[i, 1], tg[i, 0])), rio.nivel[i] + alto,
              rio.nivel[i], int(rng.integers(1 << 30)), pedra)

    ultima_ilha = -999
    i = int(rng.integers(12, 40))
    while i < n - 8:
        meia = min(rio.meia_e[i], rio.meia_d[i])
        f, tipo = rio.feicao[i], rio.tipo[i]
        if f == "raso" and meia >= 4.0 and i - ultima_ilha > 80 and livre(i, int(meia * 1.8)):
            poe(i, rng.uniform(-0.2, 0.2), meia * rng.uniform(1.3, 2.4), meia * rng.uniform(0.28, 0.42),
                rng.uniform(1.0, 2.6), False)
            ultima_ilha = i
            i += int(meia * 4)
            continue
        if (f == "garganta" or tipo == "corredeira") and meia >= 2.2 and livre(i, 5):
            for _ in range(int(rng.integers(1, 4))):
                j = int(np.clip(i + rng.integers(-5, 6), 0, n - 1))
                raio = rng.uniform(0.8, max(0.9, min(meia * 0.34, 2.2)))
                poe(j, rng.choice([-1, 1]) * rng.uniform(0.3, 0.85), raio * rng.uniform(1.0, 1.5), raio,
                    rng.uniform(0.6, 2.0), True)
            i += int(rng.integers(7, 18))
            continue
        if meia >= 3.0 and rng.random() < 0.35 and livre(i, 4):
            raio = rng.uniform(0.9, max(1.0, min(meia * 0.3, 2.4)))
            poe(i, rng.choice([-1, 1]) * rng.uniform(0.4, 0.9), raio * 1.3, raio, rng.uniform(0.7, 1.8), True)
        i += int(rng.integers(14, 36))
    for iq, cx, cz, raio, _, lp in _pocos(rio):               # matacões na borda do poço, fora do eixo da boca
        eixo = float(np.arctan2(tg[iq, 1], tg[iq, 0]))
        quantos = int(rng.integers(3, 7)) + int(min(raio, 20.0) // 3)
        for _ in range(quantos):
            ang = eixo + rng.choice([-1, 1]) * rng.uniform(0.7, 2.1)
            r = rng.uniform(0.9, max(1.1, min(raio * 0.26, 3.6)))
            _gota(h, g, cam, eu, cx + np.cos(ang) * raio * 0.85, cz + np.sin(ang) * raio * 0.85, r * 1.2, r, ang,
                  lp + rng.uniform(0.8, 2.6), lp, int(rng.integers(1 << 30)), True)


def _lacos(m: np.ndarray) -> list:
    """Os contornos (fora e buracos) de uma máscara de colunas, pelos cantos dos blocos, sem pontos colineares."""
    p = np.pad(m, 1)
    saidas: dict = {}

    def aresta(a, b):
        saidas.setdefault(a, []).append(b)
    jj, ii = np.nonzero(m)
    for j, i in zip(jj.tolist(), ii.tolist()):
        if not p[j, i + 1]:
            aresta((i, j), (i + 1, j))
        if not p[j + 1, i + 2]:
            aresta((i + 1, j), (i + 1, j + 1))
        if not p[j + 2, i + 1]:
            aresta((i + 1, j + 1), (i, j + 1))
        if not p[j + 1, i]:
            aresta((i, j + 1), (i, j))
    lacos = []
    while saidas:
        ini = next(iter(saidas))
        cur, laco = ini, [ini]
        while True:
            lst = saidas[cur]
            prox = lst.pop()
            if not lst:
                del saidas[cur]
            if prox == ini:
                break
            laco.append(prox)
            cur = prox
        q = len(laco)
        lacos.append([laco[a] for a in range(q)
                      if not (laco[a - 1][0] == laco[a][0] == laco[(a + 1) % q][0]
                              or laco[a - 1][1] == laco[a][1] == laco[(a + 1) % q][1])])
    return lacos


def _poligono(lacos, x0, z0) -> list:
    """Os laços num polígono só: cada um ligado ao primeiro por uma ponte de ida e volta (não muda o par-ímpar)."""
    def pt(c):
        return (float(c[0] + x0), float(c[1] + z0))
    base = pt(lacos[0][0])
    out = [pt(c) for c in lacos[0]]
    if len(lacos) > 1:
        out.append(base)
        for laco in lacos[1:]:
            out += [pt(c) for c in laco] + [pt(laco[0]), base]
    return out


def poligonos(cam: Camadas, g: Grade, donos: list) -> list:
    """A água para o pacote: um polígono por ladrilho, nível e leito, com o contorno exato das colunas."""
    molhado = cam.dono >= 0
    if not molhado.any():
        return []
    ox, oz = int(round(g.xs[0] - 0.5)), int(round(g.zs[0] - 0.5))
    out = []
    nz, nx = cam.dono.shape
    for tz in range(0, nz, LADRILHO):
        for tx in range(0, nx, LADRILHO):
            sl = (slice(tz, tz + LADRILHO), slice(tx, tx + LADRILHO))
            m = molhado[sl]
            if not m.any():
                continue
            chave = np.full(m.shape, -1, np.int64)
            chave[m] = (cam.nivel[sl][m].astype(np.int64) + 1000) * 64 + cam.leito[sl][m]
            for c in np.unique(chave[m]).tolist():
                nivel, bloco = c // 64 - 1000, c % 64
                mc = chave == c
                dono = int(np.bincount(cam.dono[sl][mc]).argmax())
                out.append(Lake(id=f"{donos[dono]}_{len(out):05d}", level=int(nivel), depth=0,
                                polygon=_poligono(_lacos(mc), tx + ox, tz + oz), bed=LEITOS[bloco]))
    return out


def _borda_lago(lago: dict, ctx: Contexto, X, Z):
    """Distância com sinal à beira de verdade do lago (o contorno recortado pelo ruído), positiva dentro."""
    from osw.core.geom import point_in_polygon, polygon_edge_dist
    p = [tuple(x) for x in lago["contorno"]]
    s = ctx.semente(lago)
    X = np.asarray(X, dtype=np.float64)
    Z = np.asarray(Z, dtype=np.float64)
    e = polygon_edge_dist(X, Z, p)
    e = np.where(point_in_polygon(X, Z, p), e, -e)
    r = float(lago.get("recorte", 1.0))          # lago pequeno na beira de um paredão: recorte baixo
    return e + r * (14.0 * fbm(X, Z, s, 70, 3) + 4.0 * fbm(X, Z, s + 5, 20, 2))


def cavar_lago(h, g: Grade, lago: dict, ctx: Contexto):
    p = np.asarray(lago["contorno"], dtype=np.float64)
    N = int(lago["nivel"])
    D = float(lago.get("profundidade", 5))
    s = ctx.semente(lago)
    alcance = 48.0
    sl = g.janela(p[:, 0].min() - alcance, p[:, 1].min() - alcance, p[:, 0].max() + alcance, p[:, 1].max() + alcance)
    if sl is None:
        return h
    sub = Grade(g.xs[sl[1]], g.zs[sl[0]])
    X, Z = sub.malha()
    r = float(lago.get("recorte", 1.0))
    e = dist_poligono(sub, p, alcance) + r * (14.0 * fbm(X, Z, s, 70, 3) + 4.0 * fbm(X, Z, s + 5, 20, 2))
    hw = h[sl]
    # fundo: plataforma rasa (1-2 blocos) na beira, o declive, e o fundo com relevo (covas e lombas); a
    # largura da plataforma varia em volta do lago
    ee = np.maximum(e, 0)
    plat = 5.0 + 4.0 * fbm(X, Z, s + 6, 40, 2)
    prof = 1.2 + (D - 1.2) * suave((ee - plat) / 14.0)
    prof = prof + 1.8 * fbm(X, Z, s + 1, 26, 3) * suave(ee / 10.0)
    fundo = N - np.clip(prof, 0.8, D + 2.5) + 1.0
    # a beira: no nível + 1 nos primeiros blocos, depois sobe suave até a altura de fora
    beira = N + 1.0 + np.maximum(-e, 0) * 0.25
    peso = 1.0 - suave((-e - 6) / 24.0)
    fora = hw + (np.minimum(hw, beira) - hw) * peso
    fora = np.maximum(fora, hw - BEIRA_MAX)
    fora = np.where(-e < 12, np.maximum(fora, N + 1.0), fora)
    # onde o chão já caiu muito abaixo do fundo (a face de um paredão) não há lago: nem água pendurada, nem
    # pedra enchendo o vazio
    vazio = hw < N - D - 6
    novo = np.where(e > -1.0, np.where(vazio, hw, fundo), fora)
    for ilha in lago.get("ilhotas") or []:
        q = np.asarray(ilha, dtype=np.float64)
        ei = dist_poligono(sub, q, 40.0) + 6.0 * fbm(X, Z, s + 2, 22, 3)
        topo = N + 1.5 + np.clip(ei, 0, 12) * 0.35 + 0.6 * fbm(X, Z, s + 3, 12, 2)
        novo = np.where(ei > 0, np.maximum(novo, topo), novo)
        # a encosta submersa: a ilha desce em rampa até o fundo, com uma plataforma rasa em volta e pedras
        fora = np.maximum(-ei, 0)
        rampa = N - 0.2 - fora * (0.22 + 0.12 * (fbm(X, Z, s + 4, 18, 2) + 1)) + 0.8 * fbm(X, Z, s + 7, 9, 2)
        novo = np.where((ei <= 0) & (fora < 30), np.maximum(novo, rampa), novo)
    for pr in lago.get("prainhas") or []:
        t = np.hypot(X - pr[0], Z - pr[1]) / 16.0
        rampa = N + 1.0 + np.maximum(-e, 0) * 0.08
        novo = np.where((t < 1) & (e <= 0), novo + (np.minimum(novo, rampa) - novo) * (1 - t * t), novo)
    h[sl] = novo
    return h


def checar(agua: dict) -> list[str]:
    erros = []
    for r in agua.get("rios", []):
        if len(r.get("pontos") or []) < 2:
            erros.append(f"{r.get('id')}: rio pede 2+ pontos")
        for t in r.get("trechos") or []:
            if t.get("tipo", "normal") not in TIPOS:
                erros.append(f"{r.get('id')}: tipo de trecho '{t.get('tipo')}' (use {', '.join(TIPOS)})")
        m = r.get("margens") or {}
        for nome in [m.get("padrao", "pedra")] + [t.get("tipo") for t in m.get("trechos") or []]:
            if nome not in MARGENS:
                erros.append(f"{r.get('id')}: margem '{nome}' (use {', '.join(MARGENS)})")
    for lg in agua.get("lagos", []):
        if len(lg.get("contorno") or []) < 3 or "nivel" not in lg:
            erros.append(f"{lg.get('id')}: lago pede 'contorno' (3+ pontos) e 'nivel'")
    rios = {r.get("id") for r in agua.get("rios", [])}
    for c in agua.get("cachoeiras", []):
        if c.get("rio") not in rios:
            erros.append(f"{c.get('id')}: cachoeira aponta para rio '{c.get('rio')}' que não existe")
    return erros


DIQUE_FOLGA = 1.2     # h = topo da água + isto: o bloco sólido de cima fica no nível da água (com folga do arredondamento)


def dique(h, nivel, nivel_do_mar: int, passadas: int = 3):
    """Nenhuma água do pacote encosta em chão seco mais baixo que ela: no jogo, a água de um polígono que tem ar
    ao lado no nível dela corre e se espalha pela margem (e arranca as plantas). Cada coluna seca vizinha de uma
    coluna com água sobe até segurar a água. Água ao lado de água mais baixa (degrau de corredeira) fica."""
    top = np.where(np.isfinite(nivel), nivel, -1e9)
    for _ in range(passadas):
        gy = np.ceil(h - 0.5) - 1                                # bloco sólido de cima (a regra do jogo)
        molhado = top > gy
        seco = ~molhado & (gy >= nivel_do_mar - 1)               # abaixo do mar o próprio mar enche
        piso = np.full(h.shape, -1e9)
        for dz, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
            t = np.roll(np.where(molhado, top, -1e9), (dz, dx), (0, 1))
            piso = np.maximum(piso, t)
        sobe = seco & (h < piso + DIQUE_FOLGA)
        if not sobe.any():
            break
        h = np.where(sobe, piso + DIQUE_FOLGA, h)
    return h


FOZ_EMENDA = 30.0     # um traçado que para até aqui de outra água é emendado nela


def emendar_foz(item: dict, g: Grade, cam) -> dict:
    """Um rio desenhado à mão quase nunca acerta o ponto: se o último ponto está no seco e há água de antes por
    perto, o traçado continua até uns blocos para dentro dela."""
    x, z = item["pontos"][-1]
    sl = g.janela(x - FOZ_EMENDA, z - FOZ_EMENDA, x + FOZ_EMENDA, z + FOZ_EMENDA)
    if sl is None:
        return item
    X, Z = Grade(g.xs[sl[1]], g.zs[sl[0]]).malha()
    d = np.where(cam.dono[sl] >= 0, np.hypot(X - x, Z - z), np.inf)
    j, i = np.unravel_index(int(np.argmin(d)), d.shape)
    perto = d[j, i]
    if not 1.5 < perto <= FOZ_EMENDA:
        return item
    alem = (perto + 5.0) / perto
    return {**item, "pontos": list(item["pontos"]) + [[float(x + (X[j, i] - x) * alem),
                                                         float(z + (Z[j, i] - z) * alem)]]}


def aplicar(h, g: Grade, agua: dict, ctx: Contexto):
    """Cava lagos e rios em h (grade fina), nesta ordem, e devolve a água para o pacote e a água por coluna.
    Cada rio enxerga a água dos lagos e dos rios anteriores: a ordem do arquivo importa (o principal primeiro,
    depois os afluentes)."""
    rios = []
    cam = Camadas.vazias(h.shape)
    donos = []
    for lago in agua.get("lagos", []):
        antes = h.copy()
        h = cavar_lago(h, g, lago, ctx)
        h = np.where(cam.dono >= 0, antes, h)      # um lago não escava por baixo da água de outro
        _molhar_lago(h, g, lago, ctx, cam, len(donos))
        donos.append(lago["id"])
    for item in agua.get("rios", []):
        rio = montar_rio(emendar_foz(item, g, cam), ctx)
        niveis(rio, h, g, ctx.nivel_do_mar, cam.nivel)
        h = cavar_rio(h, g, rio, ctx, cam, len(donos))
        for iq, alt in rio.quedas:
            moldar_queda(h, g, rio, iq, alt, cam)
        for iq, alt in rio.quedas:
            dentes(h, g, rio, iq, alt, cam, len(donos))
        feicoes(h, g, rio, cam, len(donos))
        donos.append(rio.id)
        rios.append(rio)
    # as margens de cada rio voltam a segurar a água onde um rio de depois as baixou (fora de qualquer água)
    for rio in rios:
        jj, ii, piso = getattr(rio, "margem_faixa", ((), (), ()))
        if len(piso):
            seco = ~np.isfinite(cam.nivel[jj, ii])
            h[jj[seco], ii[seco]] = np.maximum(h[jj[seco], ii[seco]], piso[seco])
    h = dique(h, cam.nivel, ctx.nivel_do_mar)
    return Agua(rios=rios, lagos=list(agua.get("lagos", [])), itens=poligonos(cam, g, donos), nivel=cam.nivel,
                dono=cam.dono, amostra=cam.amostra, leito=cam.leito, pedras=cam.pedras, donos=donos,
                rocha=cam.rocha & ~np.isfinite(cam.nivel)), h


def _molhar_lago(h, g: Grade, lago: dict, ctx: Contexto, cam: Camadas, eu: int):
    """As colunas molhadas do lago: até 1,5 bloco para fora da beira de verdade, com o fundo abaixo do nível."""
    p = np.asarray(lago["contorno"], dtype=np.float64)
    sl = g.janela(p[:, 0].min() - 40, p[:, 1].min() - 40, p[:, 0].max() + 40, p[:, 1].max() + 40)
    if sl is None:
        return
    X, Z = Grade(g.xs[sl[1]], g.zs[sl[0]]).malha()
    N = int(lago["nivel"])
    e = _borda_lago(lago, ctx, X, Z)
    gy = np.ceil(h[sl] - 0.5) - 1
    nv, dn, lt = (c[sl].copy() for c in (cam.nivel, cam.dono, cam.leito))
    m = (e > -1.0) & (gy < N) & (gy >= N - float(lago.get("profundidade", 5)) - 9) & ~np.isfinite(nv)
    nv[m], dn[m] = N, eu
    cama = lago.get("leito")
    if cama:
        lt[m] = LEITOS.index(cama) if cama in LEITOS else 0
    else:
        marg = np.full(int(m.sum()), lago.get("margem", "grama"))
        lt[m] = _mosaico(X[m], Z[m], ctx.semente(lago) + 23, (N - gy)[m], np.zeros(int(m.sum()), bool), marg)
    cam.nivel[sl], cam.dono[sl], cam.leito[sl] = nv, dn, lt
