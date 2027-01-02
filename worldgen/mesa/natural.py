"""A natureza do lugar em números (docs/LUGAR_METODO.md, "Água", "A noite" e "O relevo de fantasia"): o que `mesa densidade` diz depois de medir os caminhos.

Cinco perguntas da vistoria de 2027-01-02, cada uma com a conta que separa o pedaço elogiado do reprovado:

- **FUNDO**    a água está vazia? Em janelas de 9 por 9 com três de fundura, a fração das colunas com alguma coisa que não é alga (`fundo.medir`). O barco elogiado: 25%.
               O resto do rio, reprovado: 0%. Vira aviso a parte do lugar em que mais de VAZIAS das janelas não têm nada.
- **CORTINA**  a queda é uma parede? A maior fila reta de colunas caindo da mesma boca (`cascata.medir_quedas`). A cortina reprovada tinha 40; a água de verdade se parte em
               braços de 2 a 7. Aviso acima de RETA.
- **IGUAL**    a mata é uma árvore só? Num raio de 48, a fração da silhueta mais comum (`tortas.mistura`); carvalho e carvalho jovem têm a mesma. A mata do norte reprovada: 86%.
- **BREU**     a estrada que devia ter luz ficou no escuro? O maior trecho abaixo de luz 3 de cada linha do `luzes.yaml`.
- **REPETE**   a mesma coisa em toda parte? De um ponto do caminho, dentro de VISTA blocos, quantas vezes aparece o mesmo assunto e que parte ele é de tudo que se vê.
               Um assunto são blocos iguais a menos de quatro blocos um do outro: uma moita conta uma vez, três lanternas espalhadas contam três.
"""

from __future__ import annotations

import math
from collections import Counter, defaultdict

import numpy as np

VAZIAS = 0.45               # a parte das janelas de água funda sem nada no leito que ainda passa
NADA = 0.03
RETA = 7
IGUAL = 0.70
ARVORES = 8                 # menos do que isto em volta não é mata
VISTA = 22
VEZES, PARTE = 7, 0.30      # o mesmo assunto sete vezes à vista E três em cada dez de tudo que há: repetição
MOIDO = ("marsh_tussock", "river_pebbles", "giant_fiddlehead", "azure_bluet", "poppy", "dandelion", "cornflower", "oxeye_daisy", "hanging_moss", "hanging_root", "cattail", "river_reed",
         "blue_orchid", "lily_of_the_valley", "allium", "pink_petals", "azalea", "flowering_azalea", "big_dripleaf", "small_dripleaf", "red_mushroom", "brown_mushroom", "glow_lichen",
         "waterfall_veil", "river_foam", "fall_mist", "cobblestone", "mossy_cobblestone", "calcite", "mangrove_roots", "muddy_mangrove_roots", "mud_bricks", "brown_mushroom_block",
         "mushroom_stem", "tall_meadow_grass", "stripped_oak_wood", "cobbled_deepslate", "deepslate")          # a matéria do lugar: é para estar em toda parte


def fundo_(c, b, caixa) -> dict:
    from .terreno import fundo
    molhado = c.molhado
    return fundo.medir(b, lambda x, z: (int(c.y[z, x]), int(c.agua[z, x])) if molhado[z, x] else None, caixa)


def quedas(c, b, caixa) -> list:
    """Cada braço de água que cai dentro da caixa, do relevo e das obras, numa conta só."""
    from .obra import cascata
    from .obra.kit import S
    from .terreno import queda
    cai = {p: s for p, s in b.items() if s.name == "minecraft:water" and int(s.get("level") or 0) >= 8}
    for (x, z), (y0, y1) in queda._quedas(c, *caixa).items():
        for y in range(y0, y1 + 1):
            if (x, y, z) not in b:
                cai[x, y, z] = S("water", level=8)
    return cascata.medir_quedas(cai)


def mata(v, arv, caixa, passo: int = 32) -> list:
    """[((x, z), quantas árvores, fração da silhueta mais comum, quantas silhuetas)] numa grade de pontos com árvore bastante em volta."""
    from .terreno import arvores, tortas
    sps = arvores.especies(v.vegetacao)
    jeito = {k: arvores.silhueta(sp) for k, sp in sps.items()}
    ps = [a for a in arv.plantadas if not a.especie.startswith("nenufar_")]
    x0, z0, x1, z1 = caixa
    out = []
    for z in range(z0 + passo // 2, z1, passo):
        for x in range(x0 + passo // 2, x1, passo):
            n, parte, quantas = tortas.mistura(ps, (x, z), 48, lambda a: jeito.get(a.especie, a.especie))
            if n >= ARVORES:
                out.append(((x, z), n, parte, quantas))
    return out


def noite(v, c, camadas) -> list:
    """[(trecho, blocos da linha, o maior breu, onde, o limite)] das linhas de `luzes.yaml`."""
    from .terreno import luzes
    trechos = ((v.vegetacao or {}).get("luzes") or {}).get("trechos") or []
    linhas = [(t, luzes.linha_de(v, t)) for t in trechos]
    linhas = [(t, q) for t, q in linhas if len(q)]
    if not linhas:
        return []
    tudo = np.concatenate([q for _, q in linhas])
    caixa = (int(tudo[:, 0].min()), int(tudo[:, 1].min()), int(tudo[:, 0].max()) + 1, int(tudo[:, 1].max()) + 1)
    acesas = luzes.acesas(c, camadas((caixa[0] - 20, caixa[1] - 20, caixa[2] + 20, caixa[3] + 20)), caixa)
    out = []
    for t, q in linhas:
        n, onde = luzes.breu(luzes.clareza(q, lambda x, z: int(c.y[z, x]), acesas))
        out.append((t["id"], len(q), n, tuple(int(k) for k in q[onde]), int(t.get("escuro", 10))))
    return out


def assuntos(c, b, dono=None) -> dict:
    """{nome: [(x, z) de cada assunto]}: os blocos iguais a menos de quatro blocos viram um ponto."""
    from .densidade import comum
    onde = defaultdict(set)
    for (x, y, z), s in b.items():
        n = s.name.split(":")[-1]
        if comum(s.name) or n in MOIDO or n.endswith(("_wood", "_log", "_planks", "_slab", "_stairs", "_wall", "_bricks", "_plaster", "_shingle", "_thatch", "_roof", "_fence", "_railing", "_wool", "_leaves")):
            continue
        if 0 <= z < c.y.shape[0] and 0 <= x < c.y.shape[1] and -2 <= y - max(int(c.y[z, x]), int(c.agua[z, x])) <= 9:
            onde[n].add((x, z))
    out = {}
    for n, cs in onde.items():
        pontos, resta = [], set(cs)
        while resta:
            g, fila = [], [resta.pop()]
            while fila:
                x, z = fila.pop()
                g.append((x, z))
                for i in range(-3, 4):
                    for j in range(-3, 4):
                        q = (x + i, z + j)
                        if q in resta:
                            resta.discard(q)
                            fila.append(q)
            pontos.append((sum(q[0] for q in g) / len(g), sum(q[1] for q in g) / len(g)))
        out[n] = pontos
    return out


def repete(c, b, linhas: dict, passo: int = 4) -> dict:
    """{nome: (vezes à vista, parte do que se vê, onde)}: o pior ponto de cada assunto, ao longo dos caminhos."""
    a = {n: np.asarray(p, float) for n, p in assuntos(c, b).items()}
    pior = {}
    for ps in linhas.values():
        for x, z in ps[::passo]:
            conta = Counter({n: int((np.hypot(p[:, 0] - x, p[:, 1] - z) <= VISTA).sum()) for n, p in a.items()})
            total = sum(conta.values())
            for n, k in conta.items():
                if total and k >= VEZES - 2 and (n not in pior or (k, k / total) > pior[n][:2]):
                    pior[n] = (k, k / total, (round(x), round(z)))
    return pior


def medir(v, montagem, caixa, linhas) -> dict:
    from . import externa
    c, arv, _ = montagem
    b = externa.blocos(v, montagem, caixa)
    camadas = lambda cx: [bl for _, bl in externa.camadas(v, montagem, cx)]
    return dict(fundo=fundo_(c, b, caixa), quedas=quedas(c, b, caixa), mata=mata(v, arv, caixa), noite=noite(v, c, camadas), repete=repete(c, b, linhas), caixa=caixa)


def avisos(r) -> list[str]:
    out = []
    f = r["fundo"]
    vazias = [q for q, (a, _) in f.items() if a < NADA]
    if f and len(vazias) / len(f) > VAZIAS:
        m = np.mean(vazias, axis=0)
        out.append(f"FUNDO   {len(vazias)} de {len(f)} janelas de água funda sem nada no leito; o meio delas fica em ({m[0]:.0f}, {m[1]:.0f}). `vegetacao/fundo.yaml` põe os canteiros")
    for q in r["quedas"]:
        if q["parede"] > RETA:
            out.append(f"CORTINA a água cai numa parede reta de {q['parede']} blocos em {tuple(q['em'])} ({q['largura']} de largo por {q['altura']} de alto): parta em braços")
    for p, n, parte, quantas in r["mata"]:
        if parte > IGUAL:
            out.append(f"IGUAL   {parte:.0%} das {n} árvores em volta de {p} têm a mesma silhueta ({quantas} no total)")
    for nome, _, n, onde, limite in r["noite"]:
        if n > limite + 3:
            out.append(f"BREU    {nome}: {n} blocos seguidos no escuro a partir de {onde} (a ficha pede {limite})")
    for n, (k, parte, onde) in sorted(r["repete"].items(), key=lambda t: -t[1][1]):
        if k >= VEZES and parte >= PARTE:
            out.append(f"REPETE  {n}: {k} à vista de {onde}, {parte:.0%} de tudo que há ali")
    return out


def imprimir(r) -> None:
    f = r["fundo"]
    print("A natureza do lugar:")
    if f:
        cob, tipos = [a for a, _ in f.values()], [t for _, t in f.values()]
        print(f"  fundo    {len(f)} janelas de água funda: metade tem {np.median(cob):.0%} ou mais do leito ocupado, {np.median(tipos):.0f} tipos; {np.mean([a < NADA for a in cob]):.0%} vazias")
    if r["quedas"]:
        q = r["quedas"]
        print(f"  quedas   {len(q)} braços, de {min(k['altura'] for k in q)} a {max(k['altura'] for k in q)} de alto; a fila reta mais larga tem {max(k['parede'] for k in q)}")
    if r["mata"]:
        print(f"  mata     {len(r['mata'])} pontos: a silhueta mais comum é {np.median([m[2] for m in r['mata']]):.0%} (pior {max(m[2] for m in r['mata']):.0%}), com {np.median([m[3] for m in r['mata']]):.0f} silhuetas à vista")
    for nome, blocos, n, onde, limite in r["noite"]:
        print(f"  noite    {nome}: {blocos} blocos, o maior breu {n} (pede {limite})")
    if r["repete"]:
        print("  repete   " + "; ".join(f"{n} {k}x ({p:.0%})" for n, (k, p, _) in sorted(r["repete"].items(), key=lambda t: -t[1][1])[:6]))
    for a in avisos(r) or ["nenhum aviso"]:
        print("  " + a)


__all__ = ["medir", "avisos", "imprimir"]
