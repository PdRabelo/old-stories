"""Chão por área da vitrine (E3, sessão 2): o bloco de cima de cada coluna e as plantas baixas.

Fonte: vegetacao/chao.yaml da vitrine (tipos de chão e áreas pintadas). Ordem de aplicação, cada camada por
cima da anterior:

1. o tipo padrão (`padrao`) e o da serra (`serra`, onde o bioma é a serra);
2. as áreas, na ordem do arquivo (contorno com borda recortada por ruído, ou centro + raio);
3. a praia: areia na beira do mar, em resolução de bloco (o bioma da costa tem pixels de 16 blocos);
4. as margens da água: o tipo de margem de cada rio (`margens` em rios.yaml) e de cada lago (`margem`), com o que
   cresce na água rasa (`na_agua`) e no leito fundo (`no_fundo`: de, densidade, manchas, mistura);
5. as beiras: plantas em fila dos dois lados de uma linha (a rua do Vau, marcada por nepentes).

O que faz a trilha e a encosta parecerem andadas, e não geradas (2027-01-01):

- `ordem: true` num tipo ou numa quebra: a mistura do `topo` é uma escala (`em_ordem`), e cada mancha só encosta na vizinha de lista;
- `miolo` no tipo da estrada: a faixa do meio, onde o pé passa, num barro só (`quanto`, `borda`, `topo`, `manchas`, `grao`);
- `degrau` no tipo da estrada: as lajes do meio degrau, na largura toda, onde o leito sobe um bloco (`_degraus`); `livre`: nada alto encostado em quem anda;
- `quebras`: a quina do morro vestida de verde e pedra (`topo`), a saia, que é o que aparece debaixo da quina onde o morro cai de dois em dois (`saia`), o arrimo
  encostado no leito (`arrimo`) e o mato no pé (`pe`);
- `manso` na parede (parede.py): dentro da faixa, manchas deitadas em vez de sorteio bloco a bloco.

As misturas de plantas aceitam o vanilla e as plantas da forja de plantas.py (`ACEITAS`).

O jogo não muda: a coluna cujo bloco de cima difere do que a regra de superfície do bioma já põe, e toda
planta, vão em peças de chão (templates sem ar: só os blocos que mudam), uma por quadra de 64 x 64 blocos.
Encosta forte fica de fora: lá o jogo põe pedra (SlopeSurfaceFeature) e o chão não mexe.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

from osw.build.template import State, Template
from osw.core.items import Piece

from . import plantas as forja
from .campo import Grade, dist_linha, dist_poligono, fbm

QUADRA = 64
SEM_AGUA = -10_000
LONGE = 255          # dist_agua de quem está longe de qualquer água
ALCANCE_AGUA = 12    # até onde a distância à água é medida (blocos)

# O que o jogo põe sem o chão: topo por bioma (design/biomes) e o bloco de baixo (só para o olho).
SOB = {"minecraft:grass_block": "minecraft:dirt", "minecraft:sand": "minecraft:sandstone",
       "minecraft:coarse_dirt": "minecraft:dirt", "minecraft:mud": "minecraft:mud",
       "minecraft:podzol": "minecraft:dirt", "minecraft:rooted_dirt": "minecraft:dirt",
       "minecraft:moss_block": "minecraft:dirt", "minecraft:dirt_path": "minecraft:dirt",
       "minecraft:gravel": "minecraft:gravel", "minecraft:packed_mud": "minecraft:mud"}
SOLO_DE_PLANTA = ("minecraft:grass_block", "minecraft:coarse_dirt", "minecraft:podzol", "minecraft:rooted_dirt",
                  "minecraft:moss_block", "minecraft:mud", "minecraft:dirt")
DUPLAS = ("minecraft:tall_grass", "minecraft:large_fern", "minecraft:rose_bush", "minecraft:lilac",
          "minecraft:peony", "minecraft:sunflower")
CANA = "minecraft:sugar_cane"
VITORIA = "minecraft:lily_pad"
NA_AREIA = (CANA, "minecraft:dead_bush")      # plantas que aceitam areia
ALTAS = (*DUPLAS, CANA, forja.JUNCO, "oldstories:giant_fiddlehead", "oldstories:marsh_tussock")      # tapam a vista de quem passa encostado
ALGA, CAPIM_ALTO, PEPINO = "minecraft:kelp", "minecraft:tall_seagrass", "minecraft:sea_pickle"
DE_FUNDO = (ALGA, CAPIM_ALTO, PEPINO, "minecraft:seagrass")     # crescem no leito, inteiras debaixo d'água


# ------------------------------------------------------------------ ruído e sorteio por coluna

def branco(X, Z, semente: int):
    """Ruído branco estável por coluna em [0, 1): depende só de (x, z, semente)."""
    x = np.asarray(X, dtype=np.int64)
    z = np.asarray(Z, dtype=np.int64)
    h = (x * 73856093) ^ (z * 19349663) ^ (np.int64(semente & 0x7FFFFFFF) * 83492791)
    h &= 0xFFFFFFFF
    h = ((h ^ (h >> 16)) * 0x45D9F3B) & 0xFFFFFFFF
    h = ((h ^ (h >> 16)) * 0x45D9F3B) & 0xFFFFFFFF
    h ^= h >> 16
    return (h & 0xFFFFFF).astype(np.float64) / float(1 << 24)


def parcela(ruido, sigma: float = 0.37):
    """O fbm virado em fração de 0 a 1 com chance igual em todo valor: cortado nos pesos, cada um leva a parte dele."""
    t = np.clip(np.asarray(ruido, float) / sigma, -4, 4)
    return 1 / (1 + np.exp(-1.702 * t))


def em_ordem(X, Z, pesos: dict, semente: int, comprimento: float, grao: float):
    """Como `misturar`, mas os itens são uma escala, do primeiro ao último: um só ruído percorre a lista, e cada mancha só encosta na do vizinho de lista
    (capim, musgo, pedra com musgo, pedra). O sorteio livre põe terra ao lado de pedra clara ao lado de pedra escura, e a encosta lê como xadrez."""
    nomes = list(pesos)
    t = parcela(fbm(X, Z, semente + 7919, comprimento, 3)) + grao * (branco(X, Z, semente + 1) - 0.5)
    corte = np.cumsum([float(pesos[n]) for n in nomes]) / float(sum(pesos.values()))
    return np.minimum(np.searchsorted(corte, t), len(nomes) - 1), nomes


def misturar(X, Z, pesos: dict, semente: int, comprimento: float, grao: float):
    """Escolhe um item por coluna: manchas de ruído (do tamanho de `comprimento`) com proporção pelos pesos,
    mais `grao` de sorteio por coluna. Devolve o índice em list(pesos)."""
    nomes = list(pesos)
    if len(nomes) == 1:
        return np.zeros(np.shape(X), dtype=np.int64), nomes
    total = float(sum(pesos.values()))
    melhor = np.full(np.shape(X), -np.inf)
    idx = np.zeros(np.shape(X), dtype=np.int64)
    for k, n in enumerate(nomes):
        p = max(float(pesos[n]) / total, 1e-6)
        s = semente + 7919 * (k + 1)
        nota = np.log(p) + 1.6 * fbm(X, Z, s, comprimento, 3) + grao * 4.0 * (branco(X, Z, s + 1) - 0.5)
        m = nota > melhor
        melhor = np.where(m, nota, melhor)
        idx = np.where(m, k, idx)
    return idx, nomes


# ------------------------------------------------------------------ dados

@dataclass
class Chao:
    origem: tuple[int, int]
    y: np.ndarray            # [z, x] int: bloco sólido de cima
    agua: np.ndarray         # [z, x] int: bloco de água de cima (SEM_AGUA onde é seco)
    ingreme: np.ndarray      # [z, x] bool: encosta em que o jogo põe pedra
    bioma: np.ndarray        # [z, x] int: índice do bioma no jogo (com o deslocamento da borda)
    topo: np.ndarray         # [z, x] int: índice em `paleta` (o bloco de cima que fica)
    padrao: np.ndarray       # [z, x] int: índice em `paleta` do que o jogo põe sozinho
    planta: np.ndarray       # [z, x] int: índice em `plantas` (0 = nada)
    alto: np.ndarray         # [z, x] int: altura da planta em blocos (cana: 1-3; dupla: 2; junco: do leito para cima)
    tipo: np.ndarray         # [z, x] int: índice em `tipos`
    dist_agua: np.ndarray    # [z, x] int: 0 na água, 1.. na terra, LONGE além do alcance
    margem: np.ndarray = None   # [z, x] int: índice em `margens` da água mais próxima (0 = nenhuma)
    margens: list = field(default_factory=list)
    paleta: list = field(default_factory=list)
    plantas: list = field(default_factory=lambda: [""])
    tipos: list = field(default_factory=list)
    notas: list = field(default_factory=list)
    sem_arvore: np.ndarray = None   # [z, x] bool: onde a mesa não deixa árvore (obra, estrada, praça, lavoura)
    forca: np.ndarray = None        # [z, x] bool: encosta forte que a área pinta mesmo assim (`ingreme` da área)
    parede: np.ndarray = None       # [z, x] int: 1 + índice em `paredes` na beira de paredão pintada (0 = nada)
    paredes: list = field(default_factory=list)   # [{nome, ...spec}] (parede.py)
    leito: np.ndarray = None        # [z, x] int: 1 + índice em `tipos` no leito de quem tem `miolo` (a trilha gasta); 0 fora dele
    saia: np.ndarray = None         # [z, x] int: 1 + índice em `paleta` do que aparece debaixo do topo, onde o chão cai dois blocos ou mais e não há parede (0 = nada)
    hera: np.ndarray = None         # [z, x] int: 8 * blocos de hera + lado em que ela se prende (1 + índice em LADOS_DA_HERA), no pé da parede pintada (0 = nada)
    rumo: np.ndarray = None         # [z, x, 2] float: para onde a linha do leito vai em cada coluna (dx, dz), para o degrau ficar atravessado

    @property
    def molhado(self):
        """O mapa inteiro. Para uma coluna só, `tem_agua`: este refaz a conta de todas a cada leitura."""
        return self.agua > self.y

    def tem_agua(self, x: int, z: int) -> bool:
        return bool(self.agua[z, x] > self.y[z, x])

    @property
    def muda(self):
        """Colunas que vão para as peças de chão (o topo muda ou tem planta)."""
        livre = ~self.ingreme if self.forca is None else (~self.ingreme | self.forca)
        m = ((self.topo != self.padrao) & livre & ~self.molhado) | (self.planta > 0)
        for a in (self.parede, self.saia, self.hera):
            if a is not None:
                m = m | (a > 0)
        return m

    def idx(self, nome: str) -> int:
        if nome not in self.paleta:
            self.paleta.append(nome)
        return self.paleta.index(nome)

    def idx_planta(self, nome: str) -> int:
        if nome not in self.plantas:
            self.plantas.append(nome)
        return self.plantas.index(nome)


def checar(veg: dict) -> list[str]:
    erros = []
    c = (veg or {}).get("chao") or {}
    tipos = c.get("tipos") or {}
    for nome in ("padrao", "serra", "praia"):
        if c.get(nome) and c[nome] not in tipos:
            erros.append(f"chao.yaml: '{nome}: {c[nome]}' não é um tipo")
    for k, tp in tipos.items():
        if not (tp or {}).get("topo"):
            erros.append(f"chao.yaml: tipo '{k}' sem topo")
        mi = (tp or {}).get("miolo")
        if mi is not None and not (mi or {}).get("topo"):
            erros.append(f"chao.yaml: tipo '{k}': miolo sem topo")
        for n in (tp or {}).get("degrau") or {}:
            if not n.endswith("_slab"):
                erros.append(f"chao.yaml: tipo '{k}': degrau '{n}' não é laje (_slab)")
    for q in c.get("quebras") or []:
        if not q.get("topo") or not q.get("pontos") and not (q.get("centro") and q.get("raio")):
            erros.append(f"chao.yaml: quebra '{q.get('id')}' precisa de topo e de pontos (contorno) ou centro + raio")
    for l in c.get("limpos") or []:
        if len(l.get("linha") or []) < 2:
            erros.append("chao.yaml: cada item de limpos precisa de linha (2 pontos ou mais)")
    paredes = c.get("paredes") or {}
    from .parede import checar as checar_parede
    for k, sp in paredes.items():
        erros += checar_parede(k, sp or {})
    for a in c.get("areas") or []:
        if a.get("parede") is not None:
            if a["parede"] not in paredes:
                erros.append(f"chao.yaml: área '{a.get('id')}' com parede '{a['parede']}' que não existe")
            if a.get("tipo") is None:
                if not a.get("pontos") and not (a.get("centro") and a.get("raio")):
                    erros.append(f"chao.yaml: área '{a.get('id')}' precisa de pontos (contorno) ou centro + raio")
                continue
        if a.get("tipo") not in tipos:
            erros.append(f"chao.yaml: área '{a.get('id')}' com tipo '{a.get('tipo')}' que não existe")
        if not a.get("pontos") and not (a.get("centro") and a.get("raio")):
            erros.append(f"chao.yaml: área '{a.get('id')}' precisa de pontos (contorno) ou centro + raio")
    misturas = [(f"tipo '{k}'", ((tp or {}).get("plantas") or {}).get("mistura")) for k, tp in tipos.items()]
    misturas += [(f"margem '{k}'", (m.get("na_agua") or {}).get("mistura")) for k, m in (c.get("margens") or {}).items()]
    for k, m in (c.get("margens") or {}).items():
        for n in (m.get("no_fundo") or {}).get("mistura") or {}:
            if n not in DE_FUNDO:
                erros.append(f"chao.yaml: margem '{k}': '{n}' não cresce no fundo (use {', '.join(DE_FUNDO)})")
    misturas += [(f"quebra '{q.get('id')}'", (q.get("pe") or {}).get("mistura")) for q in c.get("quebras") or []]
    for b in c.get("beiras") or []:
        misturas.append((f"beira '{b.get('id')}'", b.get("mistura")))
        if not b.get("id") or len(b.get("linha") or []) < 2 or not b.get("mistura"):
            erros.append(f"chao.yaml: beira '{b.get('id')}' precisa de id, linha (2 pontos ou mais) e mistura")
    for onde, mist in misturas:
        for n in mist or {}:
            if n.startswith("oldstories:") and forja.nome_de(n) not in forja.ACEITAS:
                erros.append(f"chao.yaml: {onde}: o chão não sabe pôr '{n}' (use {', '.join(forja.ACEITAS)})")
    for k, m in (c.get("margens") or {}).items():
        if m.get("tipo") and m["tipo"] not in tipos:
            erros.append(f"chao.yaml: margem '{k}' com tipo '{m['tipo']}' que não existe")
    return erros


# ------------------------------------------------------------------ cálculo

def _final(t, world):
    """Altura final do jogo (patch com alfa, raster na borda), bioma com o deslocamento e inclinação."""
    from osw.core.heightmodel import biome_index
    ox, oz = t.origem
    tz, tx = t.h.shape
    xs = np.arange(ox - 1, ox + tx + 1)
    zs = np.arange(oz - 1, oz + tz + 1)
    Xw, Zw = np.meshgrid(xs, zs)
    H = world.height(Xw, Zw)
    incl = np.maximum(np.abs(H[1:-1, 2:] - H[1:-1, :-2]), np.abs(H[2:, 1:-1] - H[:-2, 1:-1])) / 2.0
    H = H[1:-1, 1:-1]
    y = (np.ceil(H - 0.5) - 1).astype(np.int64)            # sólido se y < h - 0.5
    bio = biome_index(world.cfg, world.rasters, Xw[1:-1, 1:-1], Zw[1:-1, 1:-1])
    return y, bio, incl


def _rotular_agua(t, g: Grade, molhado, veg):
    """Rótulo (nome da margem) de cada coluna de água: rio pelo trecho mais próximo, lago pelo `margem`, mar
    como 'praia'. Devolve (rótulos, nomes)."""
    nomes = ["", "praia"]
    rot = np.zeros(t.h.shape, dtype=np.int64)
    rot[molhado & t.mar_local] = 1
    for lg in t.agua.lagos:
        from .campo import dentro
        m = lg.get("margem", "grama")
        if m not in nomes:
            nomes.append(m)
        rot[molhado & dentro(g, lg["contorno"]) & (rot == 0)] = nomes.index(m)
    for r in t.agua.rios:
        meia = r.largura / 2.0 + 3.0
        d, s = dist_linha(g, r.centro, float(meia.max()))
        k = np.clip(np.round(s).astype(np.int64), 0, len(r.centro) - 1)
        perto = molhado & (d <= meia[k]) & (rot == 0)
        if not perto.any():
            continue
        marg = np.array(r.margem)
        for m in np.unique(marg):
            if m not in nomes:
                nomes.append(m)
        cod = np.array([nomes.index(m) for m in marg])
        rot[perto] = cod[k[perto]]
    # água sem dono (poça abaixo do mar, borda de rio): rótulo do vizinho
    for _ in range(6):
        falta = molhado & (rot == 0)
        if not falta.any():
            break
        for dz, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
            viz = np.roll(rot, (dz, dx), (0, 1))
            pega = falta & (viz > 0) & (rot == 0)
            rot[pega] = viz[pega]
    return rot, nomes


def _dist_agua(molhado, rot):
    """Distância (passos de 4-vizinhança, até ALCANCE_AGUA) à água e o rótulo da água mais próxima."""
    dist = np.where(molhado, 0, LONGE).astype(np.int64)
    lab = np.where(molhado, rot, 0)
    for passo in range(1, ALCANCE_AGUA + 1):
        fronteira = dist == passo - 1
        novo = np.zeros_like(fronteira)
        novo_lab = np.zeros_like(lab)
        for dz, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
            f = np.roll(fronteira, (dz, dx), (0, 1))
            lv = np.roll(lab, (dz, dx), (0, 1))
            pega = f & (dist == LONGE) & ~novo
            novo |= pega
            novo_lab = np.where(pega, lv, novo_lab)
        dist[novo] = passo
        lab[novo] = novo_lab[novo]
    return dist, lab


def _mascara_area(g: Grade, a: dict, semente: int, X, Z):
    """Colunas dentro da área (borda recortada por ruído). Só calcula na janela da área."""
    borda = float(a.get("borda", 10))
    if a.get("linha"):                           # faixa ao longo de uma linha (o leito da estrada)
        from .campo import dist_linha
        p = np.asarray(a["linha"], dtype=np.float64)
        r = float(a.get("largura", 3)) / 2.0
        folga = r + borda * 1.6 + 2
        out = np.zeros(g.forma, dtype=bool)
        sl = g.janela(p[:, 0].min() - folga, p[:, 1].min() - folga, p[:, 0].max() + folga, p[:, 1].max() + folga)
        if sl is None:
            return out
        gw = Grade(g.xs[sl[1]], g.zs[sl[0]])
        d, _ = dist_linha(gw, p, folga)
        d = r - d
        if borda > 0:
            d = d + borda * fbm(X[sl], Z[sl], semente, max(borda * 4, 6), 2)
        out[sl] = d > 0
        return out
    if a.get("pontos"):
        p = np.asarray(a["pontos"], dtype=np.float64)
        x0, z0 = p.min(axis=0)
        x1, z1 = p.max(axis=0)
    else:
        (cx, cz), r = a["centro"], float(a["raio"])
        x0, z0, x1, z1 = cx - r, cz - r, cx + r, cz + r
    folga = borda * 1.6 + 2
    out = np.zeros(g.forma, dtype=bool)
    sl = g.janela(x0 - folga, z0 - folga, x1 + folga, z1 + folga)
    if sl is None:
        return out
    gw = Grade(g.xs[sl[1]], g.zs[sl[0]])
    Xs, Zs = X[sl], Z[sl]
    if a.get("pontos"):
        d = dist_poligono(gw, a["pontos"], borda * 3 + 4)
    else:
        d = float(a["raio"]) - np.hypot(Xs - cx, Zs - cz)
    if borda > 0:
        d = d + borda * fbm(Xs, Zs, semente, max(borda * 2.5, 8), 3)
    out[sl] = d > 0
    return out


def _aplicar_tipo(c: Chao, onde, tp: dict, nome: str, Xw, Zw, semente: int):
    """Topo e plantas de um tipo nas colunas `onde` (as plantas daqui substituem as de antes)."""
    if not onde.any():
        return
    sub = (Xw[onde], Zw[onde])
    ti = c.tipos.index(nome)
    c.tipo[onde] = ti
    k, nomes = (em_ordem if tp.get("ordem") else misturar)(*sub, tp["topo"], semente, float(tp.get("manchas", 14)), float(tp.get("grao", 0.25)))
    c.topo[onde] = np.array([c.idx(n) for n in nomes])[k]
    c.planta[onde] = 0
    c.alto[onde] = 0
    pl = tp.get("plantas") or {}
    dens = float(pl.get("densidade", 0.0))
    if dens <= 0 or not pl.get("mistura"):
        return
    # manchas: a densidade varia em tufos (campo florido de verdade), a espécie em manchas maiores
    var = float(pl.get("variacao", 1.0))
    p = dens * np.clip(1.0 + var * 1.8 * fbm(*sub, semente + 11, float(pl.get("tufos", 12)), 2), 0.0, 3.0)
    sim = branco(*sub, semente + 12) < p
    if not sim.any():
        return
    ss = (sub[0][sim], sub[1][sim])
    k, nomes = misturar(*ss, pl["mistura"], semente + 13, float(pl.get("manchas", 28)), float(pl.get("grao", 0.4)))
    escolhida = np.array(nomes)[k]
    cod = np.array([c.idx_planta(n) for n in nomes])[k]
    alto = np.where(np.isin(escolhida, DUPLAS), 2, 1)
    alto = np.where(escolhida == CANA, 1 + (branco(*ss, semente + 14) * 3).astype(np.int64), alto)
    alto = np.where(escolhida == forja.JUNCO, 1 + (branco(*ss, semente + 14) * 2.3).astype(np.int64), alto)
    pv, av = c.planta[onde], c.alto[onde]
    pv[sim], av[sim] = cod, alto
    c.planta[onde], c.alto[onde] = pv, av


def _gastar(c: Chao, a: dict, tp: dict, g: Grade, X, Z, Xw, Zw, onde, semente: int):
    """O `miolo` do tipo: a faixa do meio da linha, onde o pé passa, num barro só, com manchas compridas. Sorteado bloco a bloco, o leito virava colcha de
    retalhos e a trilha sumia no meio do mato. Quem tem miolo também não é coberto pela margem da água."""
    mi = tp["miolo"]
    if c.leito is None:
        c.leito = np.zeros_like(c.tipo)
        c.rumo = np.zeros((*c.tipo.shape, 2), np.float32)
    c.leito[onde] = c.tipos.index(a["tipo"]) + 1
    p = np.asarray(a["linha"], dtype=np.float64)
    zs, xs = np.nonzero(onde)
    if len(zs):                                                 # o segmento mais perto de cada coluna diz o rumo
        q, melhor = np.stack([xs + 0.5, zs + 0.5], 1), np.full(len(zs), np.inf)
        for u, w in zip(p, p[1:]):
            v = w - u
            t = np.clip(((q - u) @ v) / max(v @ v, 1e-9), 0, 1)
            d = np.hypot(*(q - u - t[:, None] * v).T)
            m = d < melhor
            melhor[m] = d[m]
            c.rumo[zs[m], xs[m]] = v / max(np.hypot(*v), 1e-9)
    m = onde & _mascara_area(g, {"linha": a["linha"], "largura": float(a.get("largura", 3)) * float(mi.get("quanto", 0.5)), "borda": float(mi.get("borda", 0.5))},
                             semente + 5, X, Z)
    if m.any():
        k, nomes = misturar(Xw[m], Zw[m], mi["topo"], semente + 6, float(mi.get("manchas", 9)), float(mi.get("grao", 0.05)))
        c.topo[m] = np.array([c.idx(n) for n in nomes])[k]


def _viz(a, dz, dx):
    return np.roll(a, (dz, dx), (0, 1))


def _limpar_passagem(c: Chao, tipos: dict, g: Grade, cfg: dict):
    """Nada mais alto que um bloco encostado em quem anda: `livre` blocos dos dois lados do leito, e ao longo das linhas de `limpos` (onde se passa sem
    trilha, como a praia de onde se pula na primeira folha)."""
    perto = np.zeros(c.y.shape, bool)
    if c.leito is not None:
        for k, nome in enumerate(c.tipos):
            r = int((tipos.get(nome) or {}).get("livre", 0))
            m = c.leito == k + 1
            if m.any():
                for _ in range(r):
                    m = m | _viz(m, 0, 1) | _viz(m, 0, -1) | _viz(m, 1, 0) | _viz(m, -1, 0)
                perto |= m
    for l in cfg.get("limpos") or []:
        perto |= _mascara_area(g, {"linha": l["linha"], "largura": l.get("largura", 4), "borda": 0}, 0, None, None)
    if perto.any():
        altas = np.array([forja.nome_de(n) in ALTAS for n in c.plantas])
        tira = perto & altas[c.planta]
        c.planta[tira] = 0
        c.alto[tira] = 0


def _degraus(c: Chao, tipos: dict, Xw, Zw, semente: int, proibido=None):
    """O meio degrau: onde o leito sobe um bloco, a coluna de baixo ganha uma laje (`degrau` do tipo), na largura toda. Sobe-se andando, e o cubo de terra
    em pé no meio do caminho some."""
    if c.leito is None:
        return
    for k, nome in enumerate(c.tipos):
        lajes = (tipos.get(nome) or {}).get("degrau")
        m = (c.leito == k + 1) & ~c.molhado
        if not lajes or not m.any():
            continue
        sobe = np.zeros_like(m)
        for dz, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
            atravessa = np.abs(c.rumo[..., 0] * dx + c.rumo[..., 1] * dz) > 0.45      # o degrau do lado do barranco não é degrau de quem anda
            sobe |= m & atravessa & _viz(m, dz, dx) & (_viz(c.y, dz, dx) == c.y + 1)
        for dz, dx in ((1, 1), (1, -1), (-1, 1), (-1, -1)):                  # a quina de dentro, entre duas lajes
            sobe |= m & _viz(m, dz, dx) & (_viz(c.y, dz, dx) == c.y + 1) & _viz(sobe, dz, 0) & _viz(sobe, 0, dx)
        for _ in range(3):                                                    # o degrau fecha a largura: a falha ao lado da laje é o cubo em que se tropeça
            junto = np.zeros_like(m)
            barranco = np.zeros_like(m)
            for dz, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
                de_lado = np.abs(c.rumo[..., 0] * dx + c.rumo[..., 1] * dz) < 0.75          # só na largura: ao comprido, a laje subiria o barranco
                junto |= de_lado & _viz(sobe, dz, dx) & (_viz(c.y, dz, dx) == c.y)
                barranco |= _viz(m, dz, dx) & (_viz(c.y, dz, dx) == c.y + 1)
            sobe |= m & junto & barranco
        if proibido is not None:
            sobe &= ~proibido
        if sobe.any():
            e, nomes = misturar(Xw[sobe], Zw[sobe], lajes, semente, 11.0, 0.0)
            c.planta[sobe] = np.array([c.idx_planta(n) for n in nomes])[e]
            c.alto[sobe] = 1
            for i, n in enumerate(nomes):                                    # o bloco de trás da laje é da mesma pedra: o degrau é uma peça, não uma tábua
                desta = np.zeros_like(m)                                     # encostada num barranco de terra
                desta[sobe] = e == i
                for dz, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
                    de_cima = _viz(desta, dz, dx) & m & (c.y == _viz(c.y, dz, dx) + 1)
                    c.topo[de_cima] = c.idx(INTEIRO.get(n, n.replace("_slab", "")))


INTEIRO = {"minecraft:mud_brick_slab": "minecraft:mud_bricks", "minecraft:stone_brick_slab": "minecraft:stone_bricks",
           "minecraft:mossy_stone_brick_slab": "minecraft:mossy_stone_bricks", "minecraft:spruce_slab": "minecraft:spruce_planks"}


def _quebra(c: Chao, q: dict, g: Grade, X, Z, Xw, Zw, semente: int):
    """O degrau do morro: onde o chão cai um bloco, a fita de terra crua ao lado do capim é o que mais denuncia terreno gerado. A coluna da quina troca de
    topo (`topo`, que dá a cor do lado do bloco), a que encosta no leito vira arrimo (`arrimo`), e no pé da quebra nasce mato (`pe`)."""
    onde = _mascara_area(g, q, semente, X, Z) & ~c.molhado
    leito = c.leito > 0 if c.leito is not None else np.zeros_like(onde)
    pinta = onde & ~leito & (~c.ingreme | (c.forca if c.forca is not None else False))
    if c.parede is not None:
        pinta &= c.parede == 0
    cai, sobe, na_trilha, cai_dois = (np.zeros_like(onde) for _ in range(4))
    for dz, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
        v = _viz(c.y, dz, dx)
        cai |= v < c.y
        cai_dois |= v < c.y - 1
        sobe |= (v > c.y) & ~_viz(c.molhado, dz, dx)
        na_trilha |= (v < c.y) & _viz(leito, dz, dx)
    for m, mistura, sal in ((pinta & cai & ~na_trilha, q.get("topo"), 1), (pinta & na_trilha, q.get("arrimo") or q.get("topo"), 2)):
        if mistura and m.any():
            k, nomes = (em_ordem if q.get("ordem") else misturar)(Xw[m], Zw[m], mistura, semente + sal, float(q.get("manchas", 5)), float(q.get("grao", 0.25)))
            c.topo[m] = np.array([c.idx(n) for n in nomes])[k]
    m = onde & cai_dois & (c.parede == 0 if c.parede is not None else True)
    if q.get("saia") and m.any():
        k, nomes = (em_ordem if q.get("ordem") else misturar)(Xw[m], Zw[m], q["saia"], semente + 7, float(q.get("manchas", 5)), float(q.get("grao", 0.25)))
        c.saia = np.zeros_like(c.topo) if c.saia is None else c.saia
        c.saia[m] = 1 + np.array([c.idx(n) for n in nomes])[k]
    pe = q.get("pe") or {}
    if pe.get("mistura"):
        m = onde & ~leito & sobe & (c.planta == 0)
        cand = np.nonzero(m)
        p = float(pe.get("densidade", 0.4)) * np.clip(1 + 1.4 * fbm(X[cand], Z[cand], semente + 3, 9.0, 2), 0.1, 2)
        m[cand] = branco(Xw[cand], Zw[cand], semente + 4) < p
        if m.any():
            k, nomes = misturar(Xw[m], Zw[m], pe["mistura"], semente + 5, float(pe.get("manchas", 6)), 0.4)
            c.planta[m] = np.array([c.idx_planta(n) for n in nomes])[k]
            c.alto[m] = np.where(np.isin(np.array(nomes)[k], DUPLAS), 2, 1)


LADOS_DA_HERA = (("east", 1, 0), ("west", -1, 0), ("south", 0, 1), ("north", 0, -1))


def _hera(c: Chao, X, Z, Xw, Zw, semente: int):
    """A hera que desce a face: na coluna do pé, presa à parede pintada que tem `hera` ({bloco, quanto, manchas}). Cai da crista, em cortinas de comprimento
    diferente, e é o que tira da face reta a cara de muro. Para em cima da planta do pé e da água, e não entra na trilha."""
    if c.parede is None or not any(p.get("hera") for p in c.paredes):
        return
    quanto = np.array([0.0] + [float((p.get("hera") or {}).get("quanto", 0.0)) for p in c.paredes])
    manchas = next(float(p["hera"].get("manchas", 5)) for p in c.paredes if p.get("hera"))
    c.hera = np.zeros_like(c.topo)
    livre = (c.leito == 0) if c.leito is not None else np.ones_like(c.ingreme)
    pe = np.maximum(c.y + np.where((c.planta > 0) & ~c.molhado, np.maximum(c.alto, 1), 0), c.agua)
    n, sorte = fbm(X, Z, semente, manchas, 2), branco(Xw, Zw, semente + 1)
    for k, (_, dx, dz) in enumerate(LADOS_DA_HERA):
        alto = np.roll(c.y, (-dz, -dx), (0, 1)) - pe                       # quanto da face desse lado fica livre acima do pé
        p = quanto[np.roll(c.parede, (-dz, -dx), (0, 1))]
        m = livre & (c.hera == 0) & (alto >= 2) & (p > 0) & (0.5 + 0.9 * n < p)
        c.hera[m] = 8 * np.maximum(1, np.round(alto[m] * (0.3 + 0.7 * sorte[m]))).astype(np.int64) + 1 + k


def _beira(c: Chao, b: dict, Xw, Zw, semente: int):
    """Uma planta a cada `passo` blocos de linha, `afasta` blocos para o lado, trocando de lado; a posição treme um pouco."""
    p = np.asarray(b["linha"], dtype=np.float64)
    seg = np.hypot(*np.diff(p, axis=0).T)
    s = np.concatenate([[0], np.cumsum(seg)])
    passo, afasta = float(b.get("passo", 7)), float(b.get("afasta", 4))
    tz, tx = c.y.shape
    for k, d in enumerate(np.arange(passo / 2, s[-1], passo)):
        q = min(int(np.searchsorted(s, d, side="right")) - 1, len(seg) - 1)
        u = (p[q + 1] - p[q]) / seg[q]
        base = p[q] + u * (d - s[q])
        treme = float(branco(k, 0, semente))
        lado = (1 if k % 2 else -1) * (afasta + treme)
        x, z = round(base[0] - u[1] * lado), round(base[1] + u[0] * lado)
        if not (0 <= x < tx and 0 <= z < tz):
            continue
        esc, nomes = misturar(Xw[z:z + 1, x], Zw[z:z + 1, x], b["mistura"], semente + 1, 3.0, 1.0)
        c.planta[z, x], c.alto[z, x] = c.idx_planta(nomes[int(esc[0])]), 1


def _plantas_validas(c: Chao):
    """Tira planta onde ela não para em pé: fora de solo, na água, na encosta de pedra, cana longe da água,
    vitória-régia fora da água rasa."""
    if len(c.plantas) <= 1:
        return
    nomes = np.array(c.plantas, dtype=object)
    pn = nomes[c.planta]
    solo = np.array([n for n in c.paleta], dtype=object)[c.topo]
    ok_solo = np.isin(solo, SOLO_DE_PLANTA) | (np.isin(pn, NA_AREIA) & (solo == "minecraft:sand"))
    seco = ~c.molhado & (~c.ingreme if c.forca is None else ~c.ingreme | c.forca)        # a encosta que a área pintou tem terra, e nela cresce
    # cana: precisa de água encostada no bloco de baixo (vizinho de 4 com água no mesmo nível)
    agua_viz = np.zeros_like(seco)
    for dz, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
        a = np.roll(c.agua, (dz, dx), (0, 1))
        yv = np.roll(c.y, (dz, dx), (0, 1))
        agua_viz |= (a >= c.y) & (a > yv)
    # nenhuma água vizinha acima do chão da planta (se correr, arranca ou cobre a planta)
    agua_acima = np.zeros_like(seco)
    for dz, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
        agua_acima |= np.roll(c.agua, (dz, dx), (0, 1)) > c.y
    ok = ok_solo & seco & ~agua_acima
    ok &= (pn != CANA) | agua_viz
    raso = c.molhado & (c.agua - c.y <= 3)
    ok = np.where(np.isin([forja.nome_de(n) for n in c.plantas], forja.SOBRE_AGUA)[c.planta], raso, ok)
    ok |= (pn == forja.JUNCO) & raso                       # o junco nasce no leito e sai da água
    ok |= np.isin(pn, DE_FUNDO) & c.molhado & (c.agua - c.y > np.maximum(c.alto, 1))      # sempre com água por cima
    c.planta[(c.planta > 0) & ~ok] = 0
    c.alto[c.planta == 0] = 0


def calcular(t, world, veg: dict, reserva=None) -> Chao:
    """reserva = (sem_arvore, sem_planta) das marcas da mesa (terreno/marcas.py), ou None. O chão antes da reserva fica guardado (guarda.py):
    mudar uma obra de lugar só refaz o fim da conta."""
    from . import guarda
    cfg = (veg or {}).get("chao") or {}
    ag = t.agua
    chave = guarda.resumo(CODIGO_DO_CHAO(), cfg, t.origem, t.h, t.bioma, t.grosso, t.biomas, t.vitrine.id,
                          getattr(t.vitrine, "semente", None), ag.nivel, ag.dono, ag.leito, ag.pedras, ag.rocha, ag.donos, ag.lagos, ag.rios,
                          [b.spec for b in world.biomes.list])
    c = guarda.buscar(f"chao_{t.vitrine.id}", chave)
    if c is None:
        c = _sem_reserva(t, world, veg)
        guarda.guardar(f"chao_{t.vitrine.id}", chave, c)
    return _com_reserva(c, t, cfg, reserva)


def CODIGO_DO_CHAO() -> str:
    from . import guarda
    return guarda.codigo("mesa/terreno/*.py", "osw/**/*.py", "mesa/mundo.py", fora=("arvores.py", "gigantes.py", "guardado.py", "regiao.py", "mapa.py",
                                                                                    "marcas.py", "guarda.py"))


def _sem_reserva(t, world, veg: dict) -> Chao:
    cfg = (veg or {}).get("chao") or {}
    tipos = cfg.get("tipos") or {}
    ox, oz = t.origem
    tz, tx = t.h.shape
    g = Grade.blocos(0, 0, tx, tz)
    X, Z = g.malha()
    Xw = np.floor(X).astype(np.int64) + ox
    Zw = np.floor(Z).astype(np.int64) + oz
    y, bio, incl = _final(t, world)

    nivel = np.where(np.isfinite(t.agua.nivel), t.agua.nivel, -np.inf)
    agua_top = np.maximum(nivel, t.ctx.nivel_do_mar - 1)
    agua = np.where(agua_top > y, agua_top, SEM_AGUA).astype(np.int64)
    molhado = agua > y

    # o que o jogo põe sozinho (topo do bioma; encosta acima do limite vira pedra)
    tops, lims = [], []
    for b in world.biomes.list:
        sp = b.spec
        tops.append(sp.get("surface", {}).get("top", "minecraft:grass_block"))
        lims.append(float((sp.get("steep") or {}).get("slope", 9.0)))
    bio_c = np.clip(bio, 0, len(tops) - 1)
    ingreme = incl >= np.array(lims)[bio_c] * 0.85          # folga: a conta do jogo arredonda diferente

    c = Chao(origem=(ox, oz), y=y, agua=agua, ingreme=ingreme, bioma=bio_c,
             topo=np.zeros((tz, tx), np.int64), padrao=np.zeros((tz, tx), np.int64),
             planta=np.zeros((tz, tx), np.int64), alto=np.zeros((tz, tx), np.int64),
             tipo=np.zeros((tz, tx), np.int64), dist_agua=np.zeros((tz, tx), np.int64),
             tipos=list(tipos) or ["(nenhum)"])
    cod_top = np.array([c.idx(n) for n in tops])
    c.padrao = cod_top[bio_c]
    c.topo = c.padrao.copy()
    if not tipos:
        c.notas.append("sem vegetacao/chao.yaml: o chão fica o do bioma")
        return c

    from osw.core import seeds
    sem = seeds.seed("mesa", getattr(t.vitrine, "semente", None) or t.vitrine.id, "chao") & 0x7FFFFFFF
    from .montar import SERRA
    # 1. padrão e serra
    _aplicar_tipo(c, np.ones_like(molhado), tipos[cfg["padrao"]], cfg["padrao"], Xw, Zw, sem + 1)
    if cfg.get("serra"):
        _aplicar_tipo(c, bio_c == SERRA, tipos[cfg["serra"]], cfg["serra"], Xw, Zw, sem + 2)
    # 2. áreas
    for i, a in enumerate(cfg.get("areas") or []):
        s = sem + 100 + 17 * i
        m = _mascara_area(g, a, s, X, Z)
        if a.get("parede") is not None:            # a pele das faces dos paredões (parede.py)
            from .parede import FACE_MIN, mais_baixo
            nomes_p = [p["nome"] for p in c.paredes]
            if a["parede"] not in nomes_p:
                c.paredes.append({"nome": a["parede"], **(cfg.get("paredes") or {})[a["parede"]]})
                nomes_p.append(a["parede"])
            if c.parede is None:
                c.parede = np.zeros((tz, tx), np.int64)
            face = m & ~molhado & (y - mais_baixo(y) >= FACE_MIN)
            c.parede[face] = nomes_p.index(a["parede"]) + 1
            if a.get("tipo") is None:
                continue
        if "acima" in a or "abaixo" in a:
            from .previa import _filtro_altura
            m &= _filtro_altura(a, y, X, Z, 300 + i)
        modo = a.get("ingreme", False)       # False: o jogo põe a pedra na encosta; True: pinta também; "so": só nela
        if modo == "so":
            m &= ingreme
        elif not modo and c.forca is not None:
            m &= ~c.forca                    # não desfaz a encosta que uma área anterior pintou de propósito
        if modo:
            if c.forca is None:
                c.forca = np.zeros_like(ingreme)
            c.forca |= m & ingreme
        _aplicar_tipo(c, m, tipos[a["tipo"]], a["tipo"], Xw, Zw, s)
        if a.get("linha") and tipos[a["tipo"]].get("miolo"):
            _gastar(c, a, tipos[a["tipo"]], g, X, Z, Xw, Zw, m, s)
    # 3 e 4. praia e margens, pela distância à água rotulada
    rot, nomes = _rotular_agua(t, g, molhado, veg)
    dist, lab = _dist_agua(molhado, rot)
    c.dist_agua = dist
    c.margem, c.margens = lab, nomes
    margens = dict(cfg.get("margens") or {})
    if cfg.get("praia"):
        margens.setdefault("praia", {"tipo": cfg["praia"], "faixa": 6, "ate_acima": 3})
    for k, nome in enumerate(nomes):
        m = margens.get(nome)
        if not nome or not m:
            continue
        faixa = float(m.get("faixa", 3))
        borda = float(m.get("borda", 1.5))
        s = sem + 500 + 31 * k
        onde = (lab == k) & (dist >= 1) & (dist <= faixa + 1.6 * borda) & ~molhado
        if c.leito is not None:
            onde &= c.leito == 0
        cand = np.nonzero(onde)
        rec = faixa + borda * fbm(X[cand], Z[cand], s, 9.0, 2)
        onde[cand] = dist[cand] <= rec
        if m.get("ate_acima") is not None:      # praia: só perto do nível da água
            onde &= y <= t.ctx.nivel_do_mar - 1 + int(m["ate_acima"])
        if m.get("tipo"):
            _aplicar_tipo(c, onde, tipos[m["tipo"]], m["tipo"], Xw, Zw, s)
        n_agua = m.get("na_agua")
        if n_agua:                               # vitórias-régias e afins na água rasa da margem
            na = (lab == k) & molhado & (agua - y <= 3)
            perto = np.zeros_like(na)
            for dz, dx in ((0, 1), (0, -1), (1, 0), (-1, 0), (0, 2), (0, -2), (2, 0), (-2, 0)):
                perto |= np.roll(dist >= 1, (dz, dx), (0, 1))
            na &= perto
            cand = np.nonzero(na)
            p = float(n_agua.get("densidade", 0.05)) * np.clip(1 + 1.8 * fbm(X[cand], Z[cand], s + 3, 10.0, 2), 0, 3)
            sim = np.zeros_like(na)
            sim[cand] = branco(Xw[cand], Zw[cand], s + 4) < p
            if not sim.any():
                continue
            esc, nomes_a = misturar(Xw[sim], Zw[sim], n_agua.get("mistura") or {n_agua.get("planta", VITORIA): 1}, s + 5,
                                    float(n_agua.get("manchas", 9)), float(n_agua.get("grao", 0.4)))
            c.planta[sim] = np.array([c.idx_planta(n) for n in nomes_a])[esc]
            fora = 1 + (branco(Xw[sim], Zw[sim], s + 6) * 2.5).astype(np.int64)      # o quanto o junco sai da água
            c.alto[sim] = np.where(np.array(nomes_a)[esc] == forja.JUNCO, (agua - y)[sim] + fora, 1)
    for k, nome in enumerate(nomes):             # e o que cresce no leito, onde já é fundo: quem mergulha não acha um tanque vazio
        fundo = (margens.get(nome) or {}).get("no_fundo") if nome else None
        if not fundo:
            continue
        s = sem + 700 + 31 * k
        prof = agua - y
        cand = np.nonzero((rot == k) & molhado & (prof >= int(fundo.get("de", 3))) & (c.planta == 0))
        p = float(fundo.get("densidade", 0.2)) * np.clip(1 + 1.8 * fbm(X[cand], Z[cand], s + 3, 12.0, 2), 0, 3)
        sim = np.zeros_like(molhado)
        sim[cand] = branco(Xw[cand], Zw[cand], s + 4) < p
        if not sim.any():
            continue
        esc, nomes_a = misturar(Xw[sim], Zw[sim], fundo["mistura"], s + 5, float(fundo.get("manchas", 9)), float(fundo.get("grao", 0.4)))
        c.planta[sim] = np.array([c.idx_planta(n) for n in nomes_a])[esc]
        sorte = branco(Xw[sim], Zw[sim], s + 6)
        qual = np.array(nomes_a)[esc]
        alga = 2 + (sorte * np.maximum(prof[sim] - 3, 0)).astype(np.int64)
        c.alto[sim] = np.select([qual == ALGA, qual == CAPIM_ALTO, qual == PEPINO], [alga, 2, 1 + (sorte * 4).astype(np.int64)], 1)
    # prainhas dos lagos: areia na rampa que o lago abriu
    if "areia" in tipos:
        for lg in t.agua.lagos:
            for k, (px, pz) in enumerate(lg.get("prainhas") or []):
                s = sem + 900 + k
                onde = (np.hypot(X - px, Z - pz) < 20) & (dist <= 8) & ~molhado
                cand = np.nonzero(onde)
                onde[cand] = np.hypot(X[cand] - px, Z[cand] - pz) + 3.0 * fbm(X[cand], Z[cand], s, 8.0, 2) < 16
                _aplicar_tipo(c, onde, tipos["areia"], "areia", Xw, Zw, s)
    # o cenário das quedas (agua.py, moldar_queda): a face vira rocha com estratos e musgo; o pé e a beira da
    # boca viram pedra; os patamares planos continuam com a grama de antes, aqui e ali
    rocha = getattr(t.agua, "rocha", None)
    if rocha is not None and rocha.any():
        from .parede import FACE_MIN, mais_baixo
        degrau = y - mais_baixo(y)
        if "pedra_de_margem" in tipos:
            manchado = fbm(X, Z, sem + 971, 7.0, 2) > -0.25
            pedra = rocha & ~molhado & ((degrau >= 2) | ((dist <= 3) & manchado))
            _aplicar_tipo(c, pedra, tipos["pedra_de_margem"], "pedra_de_margem", Xw, Zw, sem + 970)
        pele_q = (cfg.get("paredes") or {}).get("rocha_da_queda")
        if pele_q:
            nomes_p = [p["nome"] for p in c.paredes]
            if "rocha_da_queda" not in nomes_p:
                c.paredes.append({"nome": "rocha_da_queda", **pele_q})
                nomes_p.append("rocha_da_queda")
            if c.parede is None:
                c.parede = np.zeros((tz, tx), np.int64)
            face = rocha & ~molhado & (degrau >= FACE_MIN) & (c.parede == 0)      # a pele já pintada manda
            c.parede[face] = nomes_p.index("rocha_da_queda") + 1
    # pedras de rio (agua.py): saem da água como rocha, não como calombo de grama
    pedras = getattr(t.agua, "pedras", None)
    if pedras is not None and "pedra_de_margem" in tipos:
        _aplicar_tipo(c, pedras & ~molhado, tipos["pedra_de_margem"], "pedra_de_margem", Xw, Zw, sem + 960)
    for i, q in enumerate(cfg.get("quebras") or []):
        _quebra(c, q, g, X, Z, Xw, Zw, sem + 1500 + 17 * i)
    for i, b in enumerate(cfg.get("beiras") or []):
        _beira(c, b, Xw, Zw, sem + 1200 + 13 * i)
    _limpar_passagem(c, tipos, g, cfg)
    return c


def _com_reserva(c: Chao, t, cfg: dict, reserva) -> Chao:
    """O fim da conta: a reserva das marcas, a pedra no ar, a hera e os degraus."""
    tipos = cfg.get("tipos") or {}
    if not tipos:
        return c
    from osw.core import seeds
    sem = seeds.seed("mesa", getattr(t.vitrine, "semente", None) or t.vitrine.id, "chao") & 0x7FFFFFFF
    ox, oz = t.origem
    tz, tx = t.h.shape
    X, Z = Grade.blocos(0, 0, tx, tz).malha()
    Xw = np.floor(X).astype(np.int64) + ox
    Zw = np.floor(Z).astype(np.int64) + oz
    sem_planta = None
    if reserva is not None:
        c.sem_arvore, sem_planta = reserva
        c.planta[sem_planta] = 0
        c.alto[sem_planta] = 0
    from . import rochas as _rochas                 # pedra no ar (R2): nada de árvore debaixo, nem planta no pé
    pr = _rochas.da_vitrine(t)
    if pr:
        sa, sp = _rochas.pegada(pr, (tz, tx), np.ceil(t.h - 0.5).astype(np.int64))
        c.sem_arvore = sa if c.sem_arvore is None else (c.sem_arvore | sa)
        c.planta[sp] = 0
        c.alto[sp] = 0
    _plantas_validas(c)
    _hera(c, X, Z, Xw, Zw, sem + 1800)
    if c.hera is not None and sem_planta is not None:
        c.hera[sem_planta] = 0
    _degraus(c, tipos, Xw, Zw, sem + 1900)            # também na reserva da obra: o que ela puser ali entra por cima, e o resto da estrada não fica com o cubo em pé
    n_muda = int(c.muda.sum())
    c.notas.append(f"chão: {n_muda} colunas mudam ({100.0 * n_muda / c.y.size:.1f}%), "
                   f"{int((c.planta > 0).sum())} plantas")
    return c


# ------------------------------------------------------------------ peças

def _coluna_de_fundo(nome: str, y: int, alto: int) -> list[tuple[int, State]]:
    """O que cresce no leito, inteiro debaixo d'água: (y, estado) de baixo para cima."""
    if nome == ALGA:
        return [(y + k, State.of("minecraft:kelp_plant")) for k in range(alto - 1)] + [(y + alto - 1, State.of(ALGA, age=25))]
    if nome == CAPIM_ALTO:
        return [(y, State.of(nome, half="lower")), (y + 1, State.of(nome, half="upper"))]
    if nome == PEPINO:
        return [(y, State.of(nome, pickles=min(alto, 4), waterlogged=True))]
    return [(y, State.of(nome))]


def _estado_planta(nome: str, metade: str | None = None) -> State:
    if nome in DUPLAS:
        return State.of(nome, half=metade or "lower")
    if nome == CANA:
        return State.of(nome, age=0)
    return State(nome)


def blocos_da_coluna(c: Chao, i: int, j: int) -> list[tuple[int, State]]:
    """(y, estado) que a peça de chão põe na coluna [i=z, j=x]."""
    out = []
    y = int(c.y[i, j])
    seco = c.agua[i, j] <= y
    livre = not c.ingreme[i, j] or (c.forca is not None and c.forca[i, j])
    if seco and livre and c.topo[i, j] != c.padrao[i, j]:
        out.append((y, State(c.paleta[c.topo[i, j]])))
    if seco and c.parede is not None and c.parede[i, j] > 0:      # a face do paredão (parede.py)
        from .parede import deslocamento, escolher, estado, nomes
        tz, tx = c.y.shape
        viz = [int(c.y[a, b]) for a, b in ((i - 1, j), (i + 1, j), (i, j - 1), (i, j + 1)) if 0 <= a < tz and 0 <= b < tx]
        baixo = min(viz) if viz else y
        ate = y if c.ingreme[i, j] else y - 1               # na borda de cima, o topo que já está fica
        if ate > baixo:
            sp = c.paredes[int(c.parede[i, j]) - 1]
            ys = np.arange(baixo + 1, ate + 1)
            k = escolher(sp, j, ys, i, deslocamento(sp, j, i))
            lista = nomes(sp)
            out += [(int(yy), estado(lista[int(q)])) for yy, q in zip(ys, k)]
    elif seco and c.saia is not None and c.saia[i, j] > 0:       # a saia da quina: o que o jogo encheria de terra crua
        tz, tx = c.y.shape
        baixo = min(int(c.y[a, b]) for a, b in ((i - 1, j), (i + 1, j), (i, j - 1), (i, j + 1)) if 0 <= a < tz and 0 <= b < tx)
        out += [(yy, State(c.paleta[c.saia[i, j] - 1])) for yy in range(baixo + 1, y)]
    if c.hera is not None and c.hera[i, j] > 0:
        quanto, lado = int(c.hera[i, j]) // 8, LADOS_DA_HERA[int(c.hera[i, j]) % 8 - 1]
        crista = int(c.y[i + lado[2], j + lado[1]])
        preso = {n: n == lado[0] for n, _, _ in LADOS_DA_HERA}
        out += [(yy, State.of("oldstories:ivy", up=False, **preso))
                for yy in range(crista, max(crista - quanto, y), -1)]
    p = int(c.planta[i, j])
    if p:
        nome = c.plantas[p]
        xw, zw = j + c.origem[0], i + c.origem[1]
        if nome in DE_FUNDO:
            out += _coluna_de_fundo(nome, y + 1, max(int(c.alto[i, j]), 1))
        elif nome == VITORIA:
            out.append((int(c.agua[i, j]) + 1, State(nome)))
        elif nome == forja.JUNCO:
            out += forja.coluna(nome, y + 1, max(int(c.alto[i, j]), 1), None if seco else int(c.agua[i, j]))
        elif forja.nome_de(nome) in forja.NO_CHAO:
            boia = forja.nome_de(nome) in forja.SOBRE_AGUA
            out.append(((int(c.agua[i, j]) if boia else y) + 1, forja.no_chao(nome, xw, zw)))
        elif nome.endswith("_slab"):                                         # o meio degrau da trilha (`_degraus`)
            out.append((y + 1, State.of(nome, type="bottom", waterlogged=False)))
        elif nome in DUPLAS:
            out += [(y + 1, _estado_planta(nome, "lower")), (y + 2, _estado_planta(nome, "upper"))]
        else:
            for k in range(max(int(c.alto[i, j]), 1)):
                out.append((y + 1 + k, _estado_planta(nome)))
    return out


def pecas(c: Chao, vitrine_id: str, data_version: int):
    """Uma peça por quadra de QUADRA x QUADRA com as colunas que mudam. Devolve (peças, templates)."""
    pieces, templates = [], {}
    ox, oz = c.origem
    tz, tx = c.y.shape
    muda = c.muda
    for i0 in range(0, tz, QUADRA):
        for j0 in range(0, tx, QUADRA):
            sub = muda[i0:i0 + QUADRA, j0:j0 + QUADRA]
            if not sub.any():
                continue
            t = Template()
            for di, dj in zip(*np.nonzero(sub)):
                i, j = i0 + di, j0 + dj
                for y, st in blocos_da_coluna(c, i, j):
                    t.set(int(j), y, int(i), st)
            if not t.blocks:
                continue
            (x0, y0, z0), _ = t.bounds()
            nome = f"mesa/{vitrine_id}/chao/{(ox + j0) // QUADRA}_{(oz + i0) // QUADRA}"
            templates[nome] = t.to_nbt(data_version)
            pieces.append(Piece(id=nome, template=nome, pos=(ox + x0, y0, oz + z0), size=t.size(), reserve=False))
    return pieces, templates
