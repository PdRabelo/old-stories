"""Para onde a água corre, sem abrir o jogo (docs/MESA_OBRA.md, "Água").

O plano diz onde estão as fontes; o resto é o jogo que decide, e uma mureta de laje basta para alagar um salão. Aqui a água corre pelas
regras do 1.21.1 até parar, e o que molhou fora do plano aparece antes de alguém entrar no mundo.

    molhado = correr(blocos)                {posição: State} com a água como ela fica no jogo
    fora = escapou(blocos, molhado)         as posições que o plano não tinha, em poças (a maior primeiro)

    cavar(o, nivel)                         o fio que escorre na rocha abre o próprio rego até o lago
    assentar(o)                             põe na obra a água já parada: o plano só precisa das fontes, e a prévia mostra a água do jogo
    no_piso(blocos, molhado)                as poças que escorrem por cima de chão firme: é o que o inspetor acusa

As regras que enganam quem constrói:
  - fonte ao lado de um vão corre para o vão, mesmo com água embaixo dela: coluna de queda é `level=8`, e fonte só no topo, entre paredes;
  - laje, escada e cerca ao lado de DUAS fontes, com chão firme embaixo, enchem de água e passam a ser fonte: mureta de tanque é bloco cheio;
  - peça sem colisão (capim, pétala, cesto) não segura água: ela arranca a peça e passa;
  - queda que bate em chão firme se espalha sete blocos; a que bate em fonte não espalha nada: o pé da queda é um tanque maior que ela.
"""

from __future__ import annotations

from functools import lru_cache

from osw.build.shapes import is_full
from osw.build.template import State

LADOS = ((1, 0), (-1, 0), (0, 1), (0, -1))
VIRADO = {"east": (1, 0), "west": (-1, 0), "south": (0, 1), "north": (0, -1)}
FONTE, CAINDO = 9, 8                        # 1 a 7: água correndo; 8: caindo; 9: fonte
# o que a água não leva nem atravessa, embora o corpo passe
SEGURA = ("_door", "_sign", "ladder", "sugar_cane", "bubble_column", "portal")
LEVA = ("air", "torch", "_carpet", "short_grass", "tall_grass", "fern", "flower", "petals", "_sapling", "button", "lever", "pressure_plate", "vine",
        "redstone_wire", "snow", "cobweb", "dead_bush", "_tulip", "poppy", "dandelion", "cornflower", "allium", "azure_bluet", "oxeye_daisy")


@lru_cache(None)
def _arranca() -> frozenset:
    """O que a água arranca e leva por não ter corpo: planta do jogo, e toda peça da forja sem colisão (o capim de brejo, a pétala, o cesto)."""
    from .inspetor import LAVOURA, PLANTAS, _da_forja, _sem_corpo
    return frozenset(PLANTAS | LAVOURA) - {"kelp", "kelp_plant", "seagrass", "tall_seagrass", "sea_pickle"} | _sem_corpo() - _da_forja("waterlog")


@lru_cache(None)
def _tipo(s: State) -> str:
    """leva (a água entra e toma o lugar), molha (peça que aceita água: só fonte entra), segura (nada entra)."""
    n = s.name.split(":")[1]
    if n in ("water", "air", "cave_air"):
        return "leva"
    if s.get("waterlogged") is not None:
        return "segura" if n.endswith("_slab") and s.get("type") == "double" else "molha"
    if any(n.endswith(k) or n == k for k in SEGURA):
        return "segura"
    if (n if s.name.startswith("minecraft:") else s.name) in _arranca():
        return "leva"
    return "leva" if any(k == n or n.endswith(k) for k in LEVA) and not is_full(s) else "segura"


@lru_cache(None)
def _faces(s: State) -> frozenset:
    """As faces que a peça fecha por inteiro: por elas a água não passa."""
    n = s.name.split(":")[1]
    if n == "water" or _tipo(s) == "leva":
        return frozenset()
    if is_full(s) or _tipo(s) == "segura":
        return frozenset([(1, 0, 0), (-1, 0, 0), (0, 0, 1), (0, 0, -1), (0, 1, 0), (0, -1, 0)])
    if n.endswith("_slab"):
        return frozenset([(0, -1 if s.get("type") == "bottom" else 1, 0)])
    if n.endswith("_stairs"):
        i, j = VIRADO[s.get("facing")]
        return frozenset([(0, 1 if s.get("half") == "top" else -1, 0), (i, 0, j)])
    if n.endswith("_trapdoor") and s.get("open") == "false":
        return frozenset([(0, 1 if s.get("half") == "top" else -1, 0)])
    return frozenset()


FUNDO = State("minecraft:stone")


class _Mundo:
    def __init__(self, blocos: dict, terreno: dict):
        self.b, self.t = blocos, terreno
        self.pe: dict[tuple[int, int], int] = {}             # até onde se conhece o chão de cada coluna: dali para baixo, e fora do recorte, é mundo, não buraco
        for x, y, z in terreno:
            if y < self.pe.get((x, z), 10 ** 6):
                self.pe[x, z] = y
        self.a: dict[tuple[int, int, int], int] = {}
        for fonte in (terreno, blocos):
            for p, s in fonte.items():
                v = self._planejada(s)
                if v:
                    self.a[p] = v
                else:
                    self.a.pop(p, None)
        self.plano = set(self.a)

    @staticmethod
    def _planejada(s: State) -> int:
        if s.name == "minecraft:water":
            n = int(s.get("level") or 0)
            return FONTE if n == 0 else CAINDO if n >= 8 else 8 - n
        return FONTE if s.get("waterlogged") == "true" else 0

    def s(self, p):
        q = self.b.get(p)
        if q is None:
            q = self.t.get(p)
            if q is None and self.pe and p[1] < self.pe.get((p[0], p[2]), 10 ** 6):
                return FUNDO
        return q

    def tipo(self, p) -> str:
        s = self.s(p)
        return "leva" if s is None else _tipo(s)

    def passa(self, p, d) -> bool:
        """A água sai de p pela face d?"""
        a, b = self.s(p), self.s((p[0] + d[0], p[1] + d[1], p[2] + d[2]))
        if a is not None and d in _faces(a):
            return False
        return b is None or (-d[0], -d[1], -d[2]) not in _faces(b)

    def firme(self, p) -> bool:
        return self.tipo(p) != "leva"

    def nova(self, p) -> int:
        """A água que os vizinhos dão a p (getNewLiquid)."""
        x, y, z = p
        maior = fontes = 0
        for i, j in LADOS:
            q = (x + i, y, z + j)
            v = self.a.get(q, 0)
            if v and self.passa(p, (i, 0, j)):
                fontes += v == FONTE
                maior = max(maior, 8 if v >= 8 else v)
        baixo = (x, y - 1, z)
        if fontes >= 2 and (self.firme(baixo) or self.a.get(baixo) == FONTE):
            return FONTE
        if self.a.get((x, y + 1, z)) and self.passa(p, (0, 1, 0)):
            return CAINDO
        return max(0, maior - 1)

    def cabe(self, p, v) -> bool:
        t = self.tipo(p)
        return t == "leva" or t == "molha" and v == FONTE

    def buraco(self, p) -> bool:
        """isWaterHole: a água de p desce?"""
        baixo = (p[0], p[1] - 1, p[2])
        return self.passa(p, (0, -1, 0)) and (baixo in self.a or self.tipo(baixo) == "leva")

    def queda_perto(self, p, veio, passo=1) -> int:
        menor = 1000
        for i, j in LADOS:
            if (i, j) == (-veio[0], -veio[1]):
                continue
            q = (p[0] + i, p[1], p[2] + j)
            if not self.passa(p, (i, 0, j)) or self.tipo(q) != "leva" or self.a.get(q) == FONTE:
                continue
            if self.buraco(q):
                return passo
            if passo < 4:
                menor = min(menor, self.queda_perto(q, (i, j), passo + 1))
        return menor

    def espalha(self, p) -> dict:
        """Para onde a água de p vai: {posição: força}."""
        v = self.a[p]
        x, y, z = p
        baixo = (x, y - 1, z)
        if self.passa(p, (0, -1, 0)) and baixo not in self.a and self.cabe(baixo, CAINDO):
            sai = {baixo: CAINDO}
            if sum(self.a.get((x + i, y, z + j)) == FONTE for i, j in LADOS) < 3:
                return sai
        else:
            sai = {}
            if v != FONTE and self.buraco(p):
                return sai
        if (7 if v >= 8 else v - 1) <= 0:
            return sai
        perto, rumo = 1000, {}
        for i, j in LADOS:
            q = (x + i, y, z + j)
            if not self.passa(p, (i, 0, j)) or self.a.get(q) == FONTE or self.tipo(q) == "segura":
                continue
            n = self.nova(q)
            if not self.cabe(q, n):
                continue
            k = 0 if self.buraco(q) else self.queda_perto(q, (i, j)) if self.tipo(q) == "leva" else 1000
            if k < perto:
                rumo = {}
            if k <= perto:
                rumo[q], perto = n, k
        sai.update({q: n for q, n in rumo.items() if n and q not in self.a})
        return sai


def correr(blocos: dict, terreno: dict | None = None, voltas=4000, teto=400000) -> dict:
    """A água depois que para: {posição: State}. `blocos` e `terreno` são os da obra ({posição: State}); o que falta é ar."""
    m = _Mundo(blocos, terreno or {})
    fila = set(m.a)
    for _ in range(voltas):
        if not fila:
            break
        prox, mudou = set(), []
        for p in sorted(fila, key=lambda q: (-q[1], q[0], q[2])):
            v = m.a.get(p)
            if not v:
                continue
            if v != FONTE:                                                           # a água corrente se recalcula; sem quem a alimente, seca
                n = m.nova(p)
                if n != v:
                    if n:
                        m.a[p] = n
                    else:
                        del m.a[p]
                    mudou.append(p)
                    if not n:
                        continue
            for q, n in m.espalha(p).items():
                m.a[q] = n
                mudou.append(q)
        for x, y, z in mudou:
            for q in ((x, y, z), (x + 1, y, z), (x - 1, y, z), (x, y, z + 1), (x, y, z - 1), (x, y + 1, z), (x, y - 1, z)):
                if q in m.a:
                    prox.add(q)
        fila = prox
        if len(m.a) > teto:
            raise ValueError("a água não para de correr: falta beira em algum lugar")
    sai = {}
    for p, v in m.a.items():
        s = m.s(p)
        if s is not None and s.get("waterlogged") is not None:
            sai[p] = s.with_(waterlogged=True)
        else:
            sai[p] = State("minecraft:water", (("level", "0" if v == FONTE else "8" if v == CAINDO else str(8 - v)),))
    return sai


def escapou(blocos: dict, molhado: dict, terreno: dict | None = None) -> list[list]:
    """A água que o plano não tinha, junta em poças, a maior primeiro."""
    plano = _Mundo(blocos, terreno or {}).plano
    return _poca({p for p in molhado if p not in plano})


def assentar(o) -> int:
    """Corre a água da obra e deixa nela o resultado. Chame no fim, com tudo no lugar."""
    molhado = correr(o.b, o.terreno)
    o.agua_nova = getattr(o, "agua_nova", set()) | {p for poca in escapou(o.b, molhado, o.terreno) for p in poca}
    n = 0
    for p, s in molhado.items():
        tem = o.b.get(p) or o.terreno.get(p)
        if tem != s:
            o.por(*p, s)
            n += 1
    return n


CAVA = {"stone", "andesite", "tuff", "granite", "diorite", "cobblestone", "mossy_cobblestone", "gravel", "sand", "clay", "mud", "dirt", "coarse_dirt", "rooted_dirt", "grass_block",
        "moss_block", "podzol"}


def cavar(o, nivel: int, voltas=12) -> int:
    """O fio que escorre por cima da rocha cava o próprio rego até `nivel` (a água do lago), em vez de se abrir raso na margem. Só entra em pedra e terra
    do lugar. Chame antes de `assentar`."""
    total = 0
    for _ in range(voltas):
        n = 0
        for poca in no_piso(o.b, correr(o.b, o.terreno), o.terreno):
            for x, y, z in poca:
                s = o.b.get((x, y - 1, z)) or o.terreno.get((x, y - 1, z))
                if y <= nivel or s is None or s.name.split(":")[1] not in CAVA:
                    continue
                if y - 1 == nivel:
                    o.por(x, nivel, z, State("minecraft:water", (("level", "0"),)))
                else:
                    o.ar(x, y - 1, z)
                o.chao[x, z] = y - 2
                n += 1
        total += n
        if not n:
            break
    return total


def no_piso(blocos: dict, molhado: dict, terreno: dict | None = None, novas=()) -> list[list]:
    """A água que ninguém planejou com chão firme embaixo, junta em poças: canal raso de propósito ou piso alagado. novas: a que `assentar` já
    pôs na obra; sem ela, a fonte que nasceu de duas fontes vizinhas passaria por planejada."""
    m = _Mundo(blocos, terreno or {})
    novas = set(novas) | {p for p in molhado if p not in m.plano}
    return _poca({p for p, s in molhado.items() if s.name == "minecraft:water" and m.firme((p[0], p[1] - 1, p[2]))
                  and (0 < int(s.get("level") or 0) < 8 or p in novas and s.get("level") == "0")})


def _poca(falta: set) -> list[list]:
    pocas = []
    while falta:
        pilha, poca = [falta.pop()], []
        while pilha:
            p = pilha.pop()
            poca.append(p)
            for i in (-1, 0, 1):
                for j in (-1, 0, 1):
                    for k in (-1, 0, 1):
                        q = (p[0] + i, p[1] + j, p[2] + k)
                        if q in falta:
                            falta.discard(q)
                            pilha.append(q)
        pocas.append(sorted(poca, key=lambda q: -q[1]))
    return sorted(pocas, key=len, reverse=True)
