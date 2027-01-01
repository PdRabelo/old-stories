"""Chão por área da vitrine (E3, sessão 2): o bloco de cima de cada coluna e as plantas baixas.

Fonte: vegetacao/chao.yaml da vitrine (tipos de chão e áreas pintadas). Ordem de aplicação, cada camada por
cima da anterior:

1. o tipo padrão (`padrao`) e o da serra (`serra`, onde o bioma é a serra);
2. as áreas, na ordem do arquivo (contorno com borda recortada por ruído, ou centro + raio);
3. a praia: areia na beira do mar, em resolução de bloco (o bioma da costa tem pixels de 16 blocos);
4. as margens da água: o tipo de margem de cada rio (`margens` em rios.yaml) e de cada lago (`margem`), com o que
   cresce na água rasa (`na_agua`) e no leito fundo (`no_fundo`: de, densidade, manchas, mistura);
5. as beiras: plantas em fila dos dois lados de uma linha (a rua do Vau, marcada por nepentes).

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
        return m if self.parede is None else m | (self.parede > 0)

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
    k, nomes = misturar(*sub, tp["topo"], semente, float(tp.get("manchas", 14)), float(tp.get("grao", 0.25)))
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
    seco = ~c.molhado & ~c.ingreme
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
    """reserva = (sem_arvore, sem_planta) das marcas da mesa (terreno/marcas.py), ou None."""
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
    for i, b in enumerate(cfg.get("beiras") or []):
        _beira(c, b, Xw, Zw, sem + 1200 + 13 * i)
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
