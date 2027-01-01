"""O que se vê de perto, andando pela obra (docs/MESA_PERTO.md). O inspetor pergunta se dá para andar; aqui a pergunta é se o que se encontra
andando está bem encaixado, tem conteúdo e tem feição.

Nasceu da caminhada do usuário pelas obras grandes (2027-01-01): a Abadia da Gota era "linda por fora, perfeita", e de perto tinha 16 defeitos que
nenhuma regra via. Cada um virou uma regra daqui, e cada regra foi conferida contra a foto que a pediu.

**Encaixe** (a peça que não fecha com a vizinha)
  vidro     vidraça que fica em pé sozinha, ou que dobra a esquina sem tapar o vão
  espelho   degrau alto com um buraco por baixo da pisada
  buraco    vão no piso, ou beira alta sem guarda-corpo, ao lado de onde se anda
  apoio     esteio que para meio bloco antes do que devia segurar
  quina     guarda-corpo que só se toca em diagonal: 0,75 de vão, e o jogador tem 0,6
  rasteiro  fresta larga e baixa entre o chão e a obra
  terra     chão de terra, pedra ou capim dentro de um cômodo
  partido   passeio cortado por um degrau que não se sobe
  crua      passagem de um por dois, sem porta nem moldura, mais funda que um bloco
  nua       passarela, cais ou ponte de tábua com um trecho sem nada em pé na beira
  lampada   cubo de luz solto no ar ou na água, sem suporte que o explique

**Vazio**
  vazio     cômodo com pouca coisa, ou com um pedaço grande sem nada
  historia  cômodo que ninguém disse para que serve (`o.vida`), ou que promete o que não tem

**Liso**
  liso      pano de parede, piso ou teto sem relevo, moldura nem peça, ao alcance de quem passa
  monotono  chão grande de um bloco só, em qualquer formato
  muro      parede de uma textura só que segue pelas quinas e pelas caneluras, sem janela, lampião nem peça por perto
  breu      cômodo alto com luz no chão e a parede de cima no escuro
  apagado   telhado que não se desenha: a telha e o beiral dela têm quase a mesma cor
  porta     porta de gente em fachada de gigante; duas portas separadas por um esteio

**Bloco do mod**
  improviso escada, laje ou cerca fazendo papel de móvel
  trocar    bloco do jogo onde o mod tem o seu
  sem_mod   obra com cômodo que quase não usa o catálogo do mod (`mesa blocos`)

Um cômodo aqui não depende de declaração: é todo piso coberto e cercado de paredes da obra (sete de oito direções batem em parede), separado do
vizinho pelo estreitamento da passagem.
"""

from __future__ import annotations

import math
from collections import Counter, defaultdict, deque
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

from .kit import DIRS, HORARIO, OPOSTO

LADOS8 = ((1, 0), (1, 1), (0, 1), (-1, 1), (-1, 0), (-1, -1), (0, -1), (1, -1))
ALCANCE = 24                                # até onde uma parede ainda cerca (a nave da abadia tem 20 do eixo à parede)
CERCADO = 7                                 # de oito direções; com 6 a galeria de colunas conta como cômodo
NATURAL = {"grass_block", "dirt", "coarse_dirt", "podzol", "rooted_dirt", "mud", "moss_block", "mycelium", "dirt_path", "sand", "red_sand", "gravel", "clay"}
LUZ = ("lantern", "torch", "candle", "campfire", "sea_lantern", "glowstone", "shroomlight", "light", "end_rod", "nepente", "pitcher")
# o que enche um cômodo sem ser alvenaria: peça que alguém usa, guarda ou pendura
USO = ("_bed", "log_pile", "chest", "barrel", "bookshelf", "crafting_table", "anvil", "furnace", "smoker", "cauldron", "lectern", "loom", "grindstone", "stonecutter",
       "cartography_table", "fletching_table", "smithing_table", "enchanting_table", "brewing_stand", "composter", "hay_block", "bell", "decorated_pot",
       "flower_pot", "potted_", "_carpet", "_banner", "_sign", "painting", "item_frame", "candle", "cake", "jukebox", "note_block", "_wool", "campfire",
       "melon", "pumpkin", "skull", "_head", "scaffolding", "beehive", "bee_nest", "armor_stand", "cobweb", "chain", "ladder")
ALVENARIA_MOD = ("plaster", "half_timber", "brick", "column", "pillar", "beam", "roof", "thatch", "shingle", "plank", "glass", "sand", "rock", "sail_cloth",
                 "railing", "ivy", "moss", "root", "curtain", "reed", "tussock", "lily", "lotus", "petals", "waterweed", "druse", "herb", "fungus", "vein")


def _curto(s) -> str:
    return s.name[10:] if s.name.startswith("minecraft:") else s.name


def _tem(c, partes) -> bool:
    return any(p in c for p in partes)


def e_luz(c: str) -> bool:
    return _tem(c.replace("light_gray", "gray").replace("light_blue", "blue"), LUZ)          # a cama cinza-clara não é lâmpada


def e_movel(c: str) -> bool:
    """Peça que alguém usa: as da lista do jogo, e as do mod que não são alvenaria nem planta."""
    if c.startswith("oldstories:"):
        return not _tem(c, ALVENARIA_MOD) and not e_luz(c)
    return _tem(c, USO) and not e_luz(c) or c == "campfire"                                 # o fogo de chão é o fogão de quem não tem outro


# quanto um lugar pede, medido nas construções que o usuário aprovou (ferraria, taverna, granja, palafita, sítio): de 1,6 a 5,8 peças por 10 blocos de
# chão, e o maior pedaço vazio entre 2 e 5. As reprovadas: 0 a 1,2, com quadrados de 7
CONTEUDO = {"dentro": 1.5, "varanda": 0.6}
VAZIO = {"dentro": 4, "varanda": 5}
CUBO_DE_LUZ = {"sea_lantern", "glowstone", "shroomlight", "ochre_froglight", "verdant_froglight", "pearlescent_froglight", "redstone_lamp"}
SEIS = ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1))
TIPOS_DO_MOD = 6
SALAO = 150                                 # acima disto a exigência por bloco cai devagar
SALTO = 8                                   # entre dois pedaços de chão do mesmo salão (o furo no meio, a roda de bancos)
VAO_DE_TAPAR = 6                            # o vão até este tamanho é buraco, e se tapa; maior que isto é beira, e pede guarda-corpo
PEQUENO = {"dentro": 16, "varanda": 24}     # abaixo disto é patamar ou canto
LISO = {"parede": 24, "piso": 64, "teto": 64}
MURO, MURO_ALTO = 60, 4.0                    # parede de uma cara só, seguida pelas quinas: blocos, e quantos de altura em média (abaixo disto é friso)
BREU, BREU_LUZ = 0.25, 4                    # a parte das paredes altas de um cômodo que pode ficar com luz abaixo disto
MONOTONO = 150                              # o maior chão aprovado de um bloco só cabe nisto
TROCAS = {"barrel": "barril", "anvil": "bigorna", "grindstone": "amolar", "chiseled_bookshelf": "prateleira"}


@dataclass(frozen=True)
class Uso:
    """O que um cômodo precisa ter para servir ao que diz. pede: (como se chama, pedaços de nome de bloco, quantos)."""
    pede: tuple
    fator: float = 1.0                      # o lugar de passar ou de olhar pede menos coisa no chão (e continua pedindo parede e teto com feição)


SENTAR, MESA, GUARDA = ("tavern_bench", "bar_stool"), ("tavern_table", "bar_counter"), ("chest", "barrel", "basket", "ale_")
USOS = {
    "dormir": Uso((("cama", ("_bed", "patched_bedroll"), 2), ("onde guardar", GUARDA, 1))),
    "comer": Uso((("mesa", MESA, 2), ("banco", SENTAR, 2))),
    "cozinhar": Uso((("fogo", ("smoker", "furnace", "campfire", "forge_hearth"), 1), ("despensa", GUARDA, 2), ("mesa", MESA, 1))),
    "trabalhar": Uso((("bancada do ofício", ("crafting", "smithing", "loom", "cartography", "fletching", "stonecutter", "grindstone", "anvil", "forge_", "mold_table", "furnace", "cauldron",
                                             "composter", "quench", "assembly_bench", "brewing"), 2), ("matéria ou ferramenta", (*GUARDA, "rack", "pile", "heap", "hay_block", "_wool", "net_", "driftwood"), 2))),
    "contas": Uso((("onde se escreve", (*MESA, "lectern"), 3), ("livro", ("bookshelf", "lectern"), 2), ("onde guardar", ("chest",), 1))),
    "guardar": Uso((("volume guardado", (*GUARDA, "hay_block", "pile", "heap", "_wool", "net_heap"), 6),)),
    "ler": Uso((("estante", ("bookshelf", "bottle_shelf"), 6), ("lugar de ler", ("lectern", *MESA), 1), ("banco", SENTAR, 1))),
    "rezar": Uso((("lugar do rito", ("candle", "lectern", "bell", "decorated_pot", "keepsake"), 4), ("banco", SENTAR, 4)), 0.7),
    "receber": Uso((("banco", SENTAR, 2), ("pano ou tapete", ("_carpet", "_banner", "sail_drape"), 2))),
    "vigiar": Uso((("banco", SENTAR, 1), ("guarda", (*GUARDA, "rack"), 2))),
    "vender": Uso((("balcão", MESA, 2), ("mercadoria", (*GUARDA, "potted_", "_shelf", "hay_block"), 4))),
    "criar": Uso((("forragem", ("hay_block", "composter", "cauldron"), 2),)),
    "passar": Uso((), 0.4),                 # corredor, pórtico, patamar: o que o segura é a parede, o piso e o teto
    "olhar": Uso((("onde parar", SENTAR, 1),), 0.5),
}


@dataclass
class Comodo:
    """Um pedaço de chão que se lê como um lugar só."""
    id: int
    classe: str                             # dentro | varanda
    y: int                                  # a altura dos pés
    chao: set = field(default_factory=set)              # colunas livres onde se pisa
    moveis: dict = field(default_factory=dict)          # coluna -> nome da peça que está no chão
    parede: dict = field(default_factory=dict)          # célula -> peça pendurada na parede ou no teto baixo
    improviso: dict = field(default_factory=dict)
    vazio: int = 0                                      # lado do maior quadrado de chão sem nada
    centro: tuple = (0, 0)
    sobe: int = 0                                       # quanto o piso varia, em meios blocos: a rampa larga não é varanda
    nome: str = ""

    @property
    def area(self) -> int:
        return len(self.chao) + len(self.moveis)

    @property
    def conteudo(self) -> float:
        """Peças por 10 colunas de chão: a do chão vale 1, a pendurada vale meia."""
        return 10 * (len(self.moveis) + 0.5 * len(self.parede)) / max(1, self.area)

    @property
    def tipos(self) -> int:
        return len(set(self.moveis.values()) | set(self.parede.values()))

    def caixa(self) -> str:
        xs, zs = zip(*(self.chao | set(self.moveis)))
        return f"x {min(xs)}..{max(xs)}, y {self.y}, z {min(zs)}..{max(zs)}"


def _maior_quadrado(livres: set) -> tuple[int, tuple]:
    """Lado do maior quadrado inteiro de colunas livres, e o meio dele."""
    if not livres:
        return 0, (0, 0)
    melhor, onde, t = 0, (0, 0), {}
    for x, z in sorted(livres):
        v = 1 + min(t.get((x - 1, z), 0), t.get((x, z - 1), 0), t.get((x - 1, z - 1), 0))
        t[x, z] = v
        if v > melhor:
            melhor, onde = v, (x - v // 2, z - v // 2)
    return melhor, onde


def _maior_retangulo(m: np.ndarray) -> tuple[int, int, int, int, int]:
    """(área, i0, j0, altura, largura) do maior retângulo de verdadeiros."""
    alt, melhor = np.zeros(m.shape[1], int), (0, 0, 0, 0, 0)
    for i in range(m.shape[0]):
        alt = np.where(m[i], alt + 1, 0)
        if int(alt.sum()) <= melhor[0]:
            continue
        pilha = []
        for j in range(len(alt) + 1):
            h = int(alt[j]) if j < len(alt) else 0
            ini = j
            while pilha and pilha[-1][1] >= h:
                ini, hh = pilha.pop()
                if hh * (j - ini) > melhor[0]:
                    melhor = (hh * (j - ini), i - hh + 1, ini, hh, j - ini)
            if h:
                pilha.append((ini, h))
    return melhor


class Perto:
    """As regras de perto, em cima de um `Inspetor` que já fez o caminho."""

    def __init__(self, insp):
        self.i, self.o, self.f, self.b = insp, insp.o, insp.f, insp.b
        self.ok, self.pos = insp.ok, insp.pos
        self.da_obra = lambda p: p in self.b and p not in insp.terreno
        self.lugar = insp.terreno.keys() | set(self.o.rochedo) if isinstance(insp.terreno, dict) else set(insp.terreno) | set(self.o.rochedo)
        self._grade()
        self.comodos = self._comodos()

    # ------------------------------------------------------------------ a grade e o que é dentro
    def _grade(self):
        lo, hi = self.i.lo, self.i.hi
        self.lo = lo
        forma = tuple(hi[i] - lo[i] + 3 for i in range(3))
        self.tapa = np.zeros(forma, bool)                # parede da obra (vidro e porta também cercam); o morro não cerca
        teto = np.zeros(forma, bool)
        for p, s in self.i.na_area.items():
            if p in self.i.terreno or p in self.o.rochedo:
                continue
            i = self.f.info(s)
            c = i["curto"]
            q = p[0] - lo[0], p[1] - lo[1], p[2] - lo[2]
            if c.endswith("_door") or "pane" in c or "glass" in c or i["volume"] > 0.4:
                self.tapa[q] = True
            if i["volume"] > 0.3:
                teto[q] = True
        self.teto = np.logical_or.accumulate(teto[:, ::-1], axis=1)[:, ::-1]
        self.cerca = np.zeros(forma, np.int8)
        for dx, dz in LADOS8:
            self.cerca += self._raio(dx, dz)

    def _raio(self, dx, dz) -> np.ndarray:
        """Em cada célula, se andando nessa direção se bate em parede em até ALCANCE blocos."""
        nx, _, nz = self.tapa.shape
        d = np.full(self.tapa.shape, 99, np.int16)
        xs = range(nx) if dx <= 0 else range(nx - 1, -1, -1)
        if dx:
            for x in xs:
                a = x + dx
                if 0 <= a < nx:
                    v = np.full(self.tapa.shape[1:], 99, np.int16)
                    viz, t = d[a], self.tapa[a]
                    if dz == 0:
                        v = np.where(t, 1, viz + 1)
                    elif dz > 0:
                        v[:, :-1] = np.where(t[:, 1:], 1, viz[:, 1:] + 1)
                    else:
                        v[:, 1:] = np.where(t[:, :-1], 1, viz[:, :-1] + 1)
                    d[x] = np.minimum(v, 99)
        else:
            for z in (range(nz) if dz < 0 else range(nz - 1, -1, -1)):
                a = z + dz
                if 0 <= a < nz:
                    d[:, :, z] = np.minimum(np.where(self.tapa[:, :, a], 1, d[:, :, a] + 1), 99)
        return (d <= ALCANCE).astype(np.int8)

    def lados(self, x, y, z) -> int:
        q = x - self.lo[0], y - self.lo[1], z - self.lo[2]
        return int(self.cerca[q]) if all(0 <= q[i] < self.cerca.shape[i] for i in range(3)) else 0

    def coberto(self, x, y, z) -> bool:
        q = x - self.lo[0], y - self.lo[1], z - self.lo[2]
        return bool(self.teto[q]) if all(0 <= q[i] < self.teto.shape[i] for i in range(3)) else False

    def dentro(self, x, h, z) -> bool:
        """Dentro de casa, pela geometria: telhado em cima e parede em volta na altura dos olhos, qualquer que seja o chão."""
        y = (h + 1) // 2 + 1
        return self.coberto(x, y + 1, z) and self.lados(x, y, z) >= CERCADO

    def _classe(self, p) -> str | None:
        x, h, z = p
        y = (h + 1) // 2
        if any((s := self.b.get((x, yy, z))) is not None and _curto(s) == "water" for yy in (y, (h - 1) // 2)):
            return None                                   # o tanque e o rego não são piso, nem quem boia neles
        if self.dentro(*p):
            return "dentro"
        if (x, y, z) in self.o.passeio or (x, h // 2, z) in self.o.passeio or self.coberto(x, y + 2, z) and self.lados(x, y + 1, z) >= 3 and self._feito(p):
            return "varanda"
        return None

    def _feito(self, p) -> bool:
        s = self.i.apoio(*p)
        return s is not None and _curto(s) not in NATURAL and (p[0], (p[1] - 1) // 2, p[2]) not in self.o.rochedo

    def _peca(self, q) -> str:
        """O nome da peça; a tora deitada no chão, ou em cima de outra, é lenha empilhada."""
        s = self.b[q]
        c = _curto(s)
        if c.endswith(("_log", "_wood")) and s.get("axis") in ("x", "z") and not any((q[0], q[1] + k, q[2]) in self.b for k in (3, 4)):
            baixo = self.b.get((q[0], q[1] - 1, q[2]))
            if baixo is not None and (not _curto(baixo).endswith(("_planks", "_log", "_wood")) or baixo.get("axis") in ("x", "z")):
                return "log_pile"
        return c

    def _livre(self, x, y, z) -> bool:
        return not any((x, k, z) in self.i.bloq for k in (2 * y, 2 * y + 1))

    # ------------------------------------------------------------------ os cômodos
    def _comodos(self) -> list[Comodo]:
        classe = {p: k for p in self.pos if (k := self._classe(p))}
        por_col = defaultdict(list)
        for x, h, z in classe:
            por_col[x, z].append(h)

        vizinhos = {}
        for p, k in classe.items():
            x, h, z = p
            vizinhos[p] = [q for dx, dz in DIRS.values() for hh in por_col.get((x + dx, z + dz), ()) if -1 <= hh - h <= 1 and classe[q := (x + dx, hh, z + dz)] == k]
        viz = vizinhos.__getitem__
        # a escada não é cômodo: a poucos passos dali já se está acima e abaixo, ou se pisa em degrau
        rampa = set()
        for p in classe:
            s = self.i.apoio(*p)
            if s is not None and s.name.endswith("_stairs"):
                rampa.add(p)
                continue
            if not any(hh != p[1] for dx, dz in DIRS.values() for dd in (1, 2, 3) for hh in por_col.get((p[0] + dx * dd, p[2] + dz * dd), ()) if abs(hh - p[1]) <= 2):
                continue
            vis, beira = {p}, [p]
            for _ in range(4):
                beira = [r for q in beira for r in vizinhos[q] if r not in vis and not vis.add(r)]
            hs = [q[1] for q in vis]
            sobe, desce = max(hs) - p[1], p[1] - min(hs)
            if sobe and desce and sobe + desce >= 3:
                rampa.add(p)
        self.rampa = rampa
        nos = {p for p in classe if p not in rampa}
        # o móvel também é chão do cômodo: a coluna ao lado, tapada até a altura do peito ou da estante
        movel = {}
        for x, h, z in nos:
            y = (h + 1) // 2
            for dx, dz in DIRS.values():
                q = (x + dx, y, z + dz)
                if q in movel:
                    movel[q][1].append((x, h, z))                 # o balcão é dos dois lados dele
                    continue
                if (q[0], h, q[2]) in nos or not self.da_obra(q):
                    continue
                c = self._peca(q)
                alto = next((k for k in range(5) if (q[0], y + k, q[2]) not in self.b or self._livre(q[0], y + k, q[2])), 5)
                if e_movel(c) or 0 < alto <= 2 and c not in ("air",) and not _tem(c, ("glass", "_door")) and self.lados(q[0], y + 2, q[2]) >= (CERCADO if classe[x, h, z] == "dentro" else 3) \
                        and self._livre(q[0], y + 2, q[2]):
                    movel[q] = (c, [(x, h, z)])
        # o miolo: quem tem os oito vizinhos. A porta e a passagem estreita não têm, e é ali que um cômodo acaba
        chao = {(x, (h + 1) // 2, z) for x, h, z in nos} | set(movel)
        miolo = {p for p in nos if all(any((p[0] + i, (p[1] + 1) // 2 + k, p[2] + j) in chao for k in (-1, 0, 1)) for i in (-1, 0, 1) for j in (-1, 0, 1) if i or j)}
        dono, out = {}, []
        for p in sorted(miolo):
            if p in dono:
                continue
            n = len(out)
            out.append(Comodo(n, classe[p], (p[1] + 1) // 2))
            dono[p], fila = n, deque([p])
            while fila:
                q = fila.popleft()
                for r in viz(q):
                    if r in miolo and r not in dono:
                        dono[r] = n
                        fila.append(r)
        fila = deque(sorted(dono))                       # o resto do chão vai para o miolo mais perto
        while fila:
            q = fila.popleft()
            for r in viz(q):
                if r in nos and r not in dono:
                    dono[r] = dono[q]
                    fila.append(r)
        ponte = Counter()
        for (x, y, z), (c, ps) in movel.items():
            if e_movel(c) and self._livre(x, y + 2, z):
                ds = sorted({dono[p] for p in ps if p in dono})
                ponte.update((a, b) for i, a in enumerate(ds) for b in ds[i + 1:] if out[a].classe == out[b].classe)
        dono = self._juntar(dono, out, viz, ponte)
        self.solto = nos - set(dono)                     # corredor e canto de um bloco de largura
        self.dono = dono
        alturas = defaultdict(list)
        for (x, h, z), n in dono.items():
            out[n].chao.add((x, z))
            alturas[n].append(h)
        for n, hs in alturas.items():
            out[n].sobe = max(hs) - min(hs)
        for (x, y, z), (c, ps) in movel.items():
            for k in {dono[p]: out[dono[p]] for p in ps if p in dono}.values():
                if (x, z) in k.chao:
                    continue
                if e_movel(c):
                    k.moveis[x, z] = c
                elif not e_luz(c):
                    k.improviso[x, z] = c
        for (x, h, z), n in dono.items():                # o que está no chão sem corpo (tapete, rede) e o que pende da parede ao alcance do olho
            y = (h + 1) // 2
            k = out[n]
            for (a, c_), alturas in {(x, z): (0, 1, 2, 3, 4), **{(x + dx, z + dz): (1, 2, 3, 4) for dx, dz in DIRS.values()}}.items():
                for dy in alturas:
                    s = self.b.get((a, y + dy, c_))
                    if s is None or (a, y + dy, c_) in self.i.terreno:
                        continue
                    c = self._peca((a, y + dy, c_))
                    if e_movel(c) and c not in ("chain",):
                        if dy == 0:
                            k.moveis[a, c_] = c
                            k.chao.discard((a, c_))
                        elif (a, c_) not in k.moveis:
                            k.parede[a, y + dy, c_] = c
        self._areas(out)
        for k in out:
            k.vazio, k.centro = _maior_quadrado(k.chao)
        return [k for k in out if k.area >= 9]



    def _areas(self, out):
        """O salão aberto com vários usos: cada `o.vida` com `area` leva o seu pedaço de chão, e é medida sozinha."""
        self.da_area = {}
        for v in self.o.vidas:
            if v.area is None:
                continue
            tem = (lambda c, a=v.area: a(c[0], c[-1])) if callable(v.area) else (lambda c, a=v.area: a[0] <= c[0] <= a[2] and a[1] <= c[-1] <= a[3])
            novo = Comodo(len(out), "dentro", v.onde[1])
            livres = [k for k in out if abs(k.y - novo.y) <= 1 and k.id not in self.da_area and any(tem(c) for c in k.chao)]      # o pedaço já entregue é de quem pediu primeiro
            perto = min((abs(k.y - novo.y) for k in livres), default=0)          # o piso do lado, um bloco acima, é de outro lugar
            partes = [k for k in livres if abs(k.y - novo.y) == perto]
            if callable(v.area):                                                  # "a leste daqui" vale para a casa de `onde`, não para a do vizinho: de pedaço em pedaço, a até SALTO blocos
                meus = {k.id: np.array([c for c in (*k.chao, *k.moveis) if tem(c)]) for k in partes if any(tem(c) for c in k.chao)}
                perto_de = lambda cs, alvo, d: len(cs) and np.abs(cs[:, None] - alvo[None]).max(axis=2).min() <= d
                fila = [n for n, cs in meus.items() if perto_de(cs, np.array([[v.onde[0], v.onde[2]]]), 2 * SALTO)]
                casa = set(fila)
                while fila:
                    daqui_ = meus[fila.pop()]
                    for n, cs in meus.items():
                        if n not in casa and perto_de(cs, daqui_, SALTO):
                            casa.add(n)
                            fila.append(n)
                partes = [k for k in partes if k.id in casa]
                em_volta = {(a + i, b + j) for n in casa for a, b in meus[n].tolist() for i in (-1, 0, 1) for j in (-1, 0, 1)}
                tem = lambda c, a=v.area, perto_=em_volta: (c[0], c[-1]) in perto_ and a(c[0], c[-1])
            daqui = {k.id for k in partes}
            classes = Counter()
            for k in partes:
                meu = {c for c in k.chao if tem(c)}
                classes[k.classe] += len(meu)
                novo.chao |= meu
                k.chao -= meu
                for de, para in ((k.moveis, novo.moveis), (k.parede, novo.parede), (k.improviso, novo.improviso)):
                    for c in [c for c in de if tem(c)]:
                        para[c] = de.pop(c)
            for p in [p for p in self.solto if tem(p) and abs((p[1] + 1) // 2 - novo.y) <= perto]:
                novo.chao.add((p[0], p[2]))
                self.solto.discard(p)
                self.dono[p] = novo.id
            for p, n in self.dono.items():
                if n in daqui and tem(p):
                    self.dono[p] = novo.id
            if classes:
                novo.classe = classes.most_common(1)[0][0]
            out.append(novo)
            self.da_area[novo.id] = v

    @staticmethod
    def _juntar(dono, out, viz, ponte) -> dict:
        """Pedaços que se encostam por uma frente larga são o mesmo lugar: a coluna no meio do terraço não faz dois terraços. E por cima de dois blocos de
        móvel baixo também: o balcão tem os dois lados no mesmo cômodo."""
        area, frente = Counter(dono.values()), Counter()
        for q, n in dono.items():
            for r in viz(q):
                m = dono.get(r)
                if m is not None and m > n:
                    frente[n, m] += 1
        pai = {k.id: k.id for k in out}

        def raiz(n):
            while pai[n] != n:
                n = pai[n]
            return n
        for (a, b), lado in sorted(frente.items(), key=lambda t: (-t[1], t[0])):
            a, b = raiz(a), raiz(b)
            if a != b and abs(out[a].y - out[b].y) <= 1 and lado >= max(4, 0.7 * math.sqrt(min(area[a], area[b]))):
                a, b = (a, b) if area[a] >= area[b] else (b, a)
                pai[b] = a
                area[a] += area[b]
        for (a, b), lado in sorted(ponte.items(), key=lambda t: (-t[1], t[0])):
            a, b = raiz(a), raiz(b)
            if a != b and abs(out[a].y - out[b].y) <= 1 and lado >= 2:
                a, b = (a, b) if area[a] >= area[b] else (b, a)
                pai[b] = a
                area[a] += area[b]
        return {q: raiz(n) for q, n in dono.items()}

    # ------------------------------------------------------------------ encaixe
    def _abre_braco(self, q, d) -> bool:
        """A vidraça (ou a grade) se liga ao vizinho q, que fica do lado d dela? A regra do jogo."""
        t = self.b.get(q)
        if t is None:
            return False
        c = _curto(t)
        if "_pane" in c or c == "iron_bars" or c.endswith("_wall"):
            return True
        if _tem(c, ("leaves", "pumpkin", "melon", "shulker", "barrier")):
            return False
        return sum((r[2] - r[0]) * (r[3] - r[1]) for r in self.f.info(t)["faces"][OPOSTO[d]]) >= 250

    def vidro(self):
        """Vidraça que não fecha: em pé sozinha, com um braço só, ou na quina de duas paredes sem separar os dois lados."""
        ruins = []
        for p, s in self.o.b.items():
            c = _curto(s)
            if "_pane" not in c and c != "iron_bars":
                continue
            x, y, z = p
            bracos = {d for d, (dx, dz) in DIRS.items() if self._abre_braco((x + dx, y, z + dz), d)}
            if {"north", "south"} <= bracos or {"east", "west"} <= bracos:
                continue
            if len(bracos) == 2:
                if any((t := self.b.get((x + DIRS[d][0], y, z + DIRS[d][1]))) is not None and ("_pane" in t.name or "bars" in t.name) for d in bracos):
                    continue                              # a vidraça que dobra a esquina com outra vidraça
                if self._mesmo_lado(p, [d for d in DIRS if d not in bracos]):
                    continue
            ruins.append(p)
        for g in self._grupos(ruins, 1):
            n = sorted({_curto(self.b[q]) for q in g})
            self.aviso("encaixe", "vidro", g, f"{', '.join(n)} que não fecha o vão: {len(g)} peça(s). Bloco de vidro inteiro, ou o vão alinhado com a parede")

    def _mesmo_lado(self, p, abertos) -> bool:
        """Os dois lados abertos da peça se falam por perto sem passar por ela (então ela não separa nada, e não vaza)."""
        x, y, z = p
        a, b = [(x + DIRS[d][0], z + DIRS[d][1]) for d in abertos]
        vis, fila = {a, (x, z)}, deque([a])
        while fila:
            q = fila.popleft()
            if q == b:
                return True
            for dx, dz in DIRS.values():
                r = (q[0] + dx, q[1] + dz)
                if r in vis or max(abs(r[0] - x), abs(r[1] - z)) > 4:
                    continue
                t = self.b.get((r[0], y, r[1]))
                if t is not None and ("pane" in t.name or "glass" in t.name or "bars" in t.name or self.f.info(t)["volume"] > 0.4):
                    continue
                vis.add(r)
                fila.append(r)
        return False

    def espelho(self):
        """Degrau alto com a pisada solta: dá para ver por baixo dela."""
        ruins = set()
        col = defaultdict(list)
        for x, h, z in self.pos:
            col[x, z].append(h)
        for x, h, z in self.ok:
            if not self.coberto(x, (h + 1) // 2 + 1, z) and (x, (h + 1) // 2, z) not in self.o.passeio:
                continue
            if self.i.apoio(x, h, z) is None:
                continue                                  # quem nada não sobe degrau
            for dx, dz in DIRS.values():
                for h2 in col.get((x + dx, z + dz), ()):
                    if (a := self.b.get((x + dx, (h2 - 3) // 2, z + dz))) is not None and _curto(a) == "water":
                        continue                          # por baixo passa água, e não fresta
                    if h + 2 <= h2 <= h + 4 and self.i.livre(x + dx, h2 - 2, z + dz) and not any(self.i.livre(x + dx, k, z + dz) is False for k in range(h, h2 - 1)):
                        s = self.i.apoio(x + dx, h2, z + dz)
                        if s is not None and not s.name.endswith(("_stairs", "_trapdoor")):      # a tampa na soleira é degrau de verdade
                            ruins.add((x + dx, (h2 - 1) // 2, z + dz))
        for g in self._grupos(ruins, 2):
            self.aviso("encaixe", "espelho", g, f"degrau vazado: {len(g)} pisada(s) de {', '.join(sorted({_curto(self.b[q]) for q in g if q in self.b})[:3])} com buraco por baixo")

    def buraco(self):
        """Onde se anda, a coluna do lado não tem chão: o vão esquecido junto da escada, a beira sem guarda-corpo."""
        vaos: dict = {}
        for p in self.ok:
            x, h, z = p
            if self._classe(p) is None:
                continue
            for dx, dz in DIRS.values():
                a, c = x + dx, z + dz
                y = (h + 1) // 2
                if (a, h, c) in vaos or not all(self.i.livre(a, k, c) for k in range(h - 1, h + 3)) or self._guardado(p, dx, dz):
                    continue
                if any((t := self.b.get((a, yy, c))) is not None and ("pane" in t.name or t.name.endswith("_door") or "glass" in t.name or "bars" in t.name) for yy in (y, y + 1)):
                    continue
                k, molha = h - 1, False
                while k > h - 40 and self.i.livre(a, k, c) and not molha:
                    t = self.b.get((a, k // 2, c))
                    molha = t is not None and (t.name == "minecraft:water" or _tem(t.name, ("ladder", "vine", "scaffolding")))
                    k -= 1
                if h - 1 - k >= 5 and not (molha and h - 1 - k <= 12):
                    vaos[a, h, c] = (h - 1 - k) / 2
        for g in self._grupos(vaos, 2):
            fundo = max(vaos[q] for q in g)
            cel = [(x, h // 2, z) for x, h, z in g]
            # o buraco é estreito: não se acha nele um quadrado de 2 x 2; a beira dá para o vazio
            vao = self.vazio_em(g)
            if len(vao) <= VAO_DE_TAPAR or _maior_quadrado(vao)[0] <= 1:
                self.aviso("encaixe", "buraco", cel, f"buraco no piso: {len(g)} coluna(s), queda de {fundo:g}")
            else:
                self.aviso("encaixe", "beira", cel, f"beira sem guarda-corpo: {len(g)} coluna(s), queda de {fundo:g}")

    def quina(self):
        """Dois mourões que só se tocam pela quina deixam 0,75 de vão, e o jogador tem 0,6: o guarda-corpo redondo que não fecha por lado."""
        cerca = {p for p, s in self.b.items() if s.name.endswith(("_fence", "_wall", "_railing")) and p not in self.i.terreno}
        ruins = set()
        for x, y, z in cerca:
            for dz in (1, -1):
                for dy in (-1, 0, 1):
                    if (x + 1, y + dy, z + dz) not in cerca or any((a, y + k, c) in cerca for a, c in ((x + 1, z), (x, z + dz)) for k in (0, dy)):
                        continue
                    lados = []
                    for a, c in ((x + 1, z), (x, z + dz)):
                        anda = any((a, h, c) in self.ok for h in range(2 * min(y, y + dy) - 1, 2 * max(y, y + dy) + 2))
                        cai = not anda and all(self.i.livre(a, h, c) for h in range(2 * min(y, y + dy) - 5, 2 * max(y, y + dy) + 3))
                        lados.append((anda, cai, a, c))
                    for (anda, _, _, _), (_, cai, a, c) in (lados, lados[::-1]):
                        if anda and cai:
                            ruins.add((a, max(y, y + dy), c))
        for g in self._grupos(ruins, 2):
            self.aviso("encaixe", "quina", g, f"guarda-corpo aberto na quina: {len(g)} lugar(es) por onde se cai entre dois mourões em diagonal")

    def _guardado(self, p, dx, dz) -> bool:
        """Um parapeito fino atravessado entre quem anda e o vão, na própria célula ou na do lado: não tira o lugar de ninguém e segura a queda. O do mod
        corre pelo meio do bloco, e quem olha por cima dele fica na mesma célula. Degrau e laje não seguram ninguém de lado."""
        x, h, z = p
        for y in {h // 2, (h + 1) // 2}:
            for q in ((x, y, z), (x + dx, y, z + dz)):
                t = self.b.get(q)
                if t is None or t.name.endswith(("_stairs", "_slab")):
                    continue
                if sum(c[3] - c[0] if dz else c[5] - c[2] for c in self.f.info(t)["caixas"] if c[4] >= 10 and (c[5] - c[2] if dz else c[3] - c[0]) <= 6) >= 10:
                    return True
        return False

    def vazio_em(self, g) -> set:
        """O vão inteiro em planta, a partir das colunas que tocam no piso."""
        vis = {(x, z) for x, _, z in g}
        h = {(x, z): h for x, h, z in g}
        fila = deque(vis)
        while fila and len(vis) < 400:
            x, z = fila.popleft()
            for dx, dz in DIRS.values():
                q = (x + dx, z + dz)
                if q not in vis and all(self.i.livre(q[0], k, q[1]) for k in range(h[x, z] - 3, h[x, z] + 2)):
                    vis.add(q)
                    h[q] = h[x, z]
                    fila.append(q)
        return vis

    def apoio(self):
        """O esteio que para antes: a estaca do píer que não encosta na tábua, a coluna com fresta debaixo da viga."""
        ruins = []
        for p, s in self.o.b.items():
            c = _curto(s)
            if s.get("axis") not in (None, "y") or not (c.endswith(("_log", "_wood", "_fence", "_wall", "_stem")) or _tem(c, ("pillar", "column", "mooring_post", "thin_pole", "basalt"))):
                continue
            x, y, z = p
            if sum(self._cobre((x + dx, y, z + dz)) for dx, dz in DIRS.values()) > 1:
                continue                                  # no meio da parede a fresta não se vê
            for dy in (1, -1):
                q = (x, y + dy, z)
                t = self.b.get(q)
                if t is None or self.b.get((x, y - dy, z), s).name != s.name and dy == 1:
                    continue
                i = self.f.info(t)
                if not i["caixas"] or i["escala"] or _tem(i["curto"], ("lantern", "torch", "candle", "chain", "vine", "ivy", "pot", "carpet", "door", "snow", "head", "rod", "water")) or self.i._contato(p, s, "up" if dy == 1 else "down") > 0:
                    continue
                perto = [b for b in i["caixas"] if b[0] < 11 and b[3] > 5 and b[2] < 11 and b[5] > 5]
                if not perto:
                    continue
                vao = min(b[1] for b in perto) if dy == 1 else 16 - max(b[4] for b in perto)
                if 1 < vao < 16:
                    ruins.append((p, i["curto"], "em cima" if dy == 1 else "no pé"))
        por = defaultdict(list)
        for p, outro, lado in ruins:
            por[_curto(self.o.b[p]), outro, lado].append(p)
        for (c, outro, lado), ps in sorted(por.items()):
            self.aviso("encaixe", "apoio", ps, f"{c} não encosta em {outro} {lado}: {len(ps)} esteio(s) com fresta")

    def _cobre(self, q) -> bool:
        t = self.b.get(q)
        return t is not None and self.f.info(t)["volume"] > 0.9

    def rasteiro(self):
        """Uma fresta comprida e baixa entre o chão e a obra, à vista de quem passa: a base que não assenta."""
        pisos = defaultdict(set)
        for x, h, z in self.ok:
            pisos[x, z].add(h)
        ruins = {}
        for p, s in self.o.b.items():
            if p in self.o.rochedo or self.f.info(s)["volume"] < 0.45 or not self.f.info(s)["faces"]["down"] and not _curto(s).endswith("_slab"):
                continue
            x, y, z = p
            if (x, y - 1, z) in self.b and (not self._livre(x, y - 1, z) or "water" in self.b[x, y - 1, z].name):
                continue
            teto = 2 * y + (1 if s.name.endswith("_slab") and s.get("type") == "top" else 0)
            k = teto - 1
            while k > teto - 5 and self.i.livre(x, k, z):
                k -= 1
            alto = teto - 1 - k
            if not 1 <= alto <= 3:
                continue
            base = self.i.bloq.get((x, k, z))
            if base is None or self.f.info(base)["volume"] < 0.45 or self.f.info(base)["nao_piso"]:
                continue
            ruins[x, (k + 1) // 2, z] = alto / 2
        for g in self._grupos(ruins, 1):
            if len(g) < 5 or _maior_quadrado({(x, z) for x, _, z in g})[0] < 2:
                continue
            # a boca da fresta: por onde o ar de fora entra, a poucos passos de quem anda
            junto = {(x, z): y for x, y, z in g}
            boca = [(x + dx, y, z + dz) for x, y, z in g for dx, dz in DIRS.values() if (x + dx, z + dz) not in junto and self._livre(x + dx, y, z + dz)]
            if sum(any(abs(h - 2 * y) <= 6 for dx in range(-3, 4) for dz in range(-3, 4) for h in pisos.get((x + dx, z + dz), ())) for x, y, z in boca) >= 2:
                self.aviso("encaixe", "rasteiro", g, f"fresta entre o chão e a obra: {len(g)} coluna(s) com {min(ruins[q] for q in g):g} a {max(ruins[q] for q in g):g} de altura")

    def terra(self):
        """Terra, capim ou a rocha do lugar dentro de casa. O caminho tomava isso por lado de fora, e calava."""
        ruins = []
        for p in self.pos:
            x, h, z = p
            q = (x, (h - 1) // 2, z)
            s = self.b.get(q)
            if s is None or _tem(_curto(s), ("ladder", "vine", "ivy", "water")) or q not in self.lugar and _curto(s) != "grass_block":
                continue
            if (a := self.b.get((x, q[1] + 1, z))) is not None and _curto(a) == "water":
                continue                                  # o leito do canal não é chão
            if self.dentro(*p) and not self._na_rocha(x, (h + 1) // 2, z):
                ruins.append(q)
        for g in self._grupos(ruins, 1):
            if len(g) >= 3 and any((x, h, z) in self.ok for x, y, z in g for h in (2 * y + 1, 2 * y + 2)):       # o bolsão fechado na rocha ninguém vê
                n = Counter(_curto(self.b[q]) for q in g if q in self.b)
                self.aviso("encaixe", "terra", g, f"chão do lugar dentro do cômodo: {len(g)} coluna(s) ({', '.join(c for c, _ in n.most_common(3))})")

    def _na_rocha(self, x, y, z) -> bool:
        """Uma gruta: a parede em volta é do terreno, não da obra."""
        return sum(any((q := (x + dx * k, y + 1, z + dz * k)) in self.b and q in self.lugar for k in range(1, 9)) for dx, dz in DIRS.values()) >= 3

    def partido(self):
        """O passeio declarado é um só: se está em pedaços, há um degrau que ninguém sobe."""
        if not self.o.passeio:
            return
        cel = {p for p in self.pos if (p[0], (p[1] + 1) // 2, p[2]) in self.o.passeio or (p[0], p[1] // 2, p[2]) in self.o.passeio}
        viz = {p: [q for q in self.i.passos(p) if q in cel] for p in cel}
        volta = defaultdict(list)
        for p, qs in viz.items():
            for q in qs:
                volta[q].append(p)
        resto, partes = set(cel), []
        while resto:
            p = resto.pop()
            g, fila = {p}, deque([p])
            while fila:
                q = fila.popleft()
                for r in viz[q]:
                    if r in resto and q in viz[r]:
                        resto.discard(r)
                        g.add(r)
                        fila.append(r)
            partes.append(g)
        partes = sorted((g for g in partes if len(g) >= 12), key=len, reverse=True)
        for g in partes[1:]:
            maior = partes[0]
            corte = [(q, r) for q in g for dx, dz in DIRS.values() for dh in range(-5, 6) if (r := (q[0] + dx, q[1] + dh, q[2] + dz)) in maior]
            if not corte:
                continue
            alto = Counter(abs(q[1] - r[1]) / 2 for q, r in corte).most_common(1)[0][0]
            self.aviso("encaixe", "partido", [(q[0], (q[1] + 1) // 2, q[2]) for q, _ in corte], f"o passeio está cortado por um degrau de {alto:g}: {len(g)} posições de um lado, {len(maior)} do outro")
        fora = [(x, (h + 1) // 2, z) for x, h, z in cel - self.ok]
        for g in self._grupos(fora, 1):
            if len(g) >= 8:
                self.aviso("encaixe", "sem_caminho", g, f"passeio aonde não se chega a pé: {len(g)} posições")

    def crua(self):
        """Buraco de um por dois na parede, sem porta nem moldura, mais fundo que um bloco."""
        ruins = {}
        for p in self.solto | self.dono.keys():           # a passagem entre dois cômodos é chão de um deles; a que dá numa escada não é de ninguém
            x, h, z = p
            if p not in self.ok or self._classe(p) != "dentro" or self.i.livre(x, h + 4, z):
                continue
            y = (h + 1) // 2
            for (i, j), paredes in (((0, 1), ("east", "west")), ((1, 0), ("north", "south"))):        # (i, j): para onde se passa
                if all(not self.i.livre(x + DIRS[d][0], h + 2, z + DIRS[d][1]) for d in paredes) and not any((t := self.b.get((x + dx, y + dy, z + dz))) is not None and t.name.endswith("_door") for dx in (-1, 0, 1) for dz in (-1, 0, 1) for dy in (0, 1)):
                    ruins[x, y, z] = i, j
        for g in self._grupos(ruins, 1):
            if any((x + i, y + k, z + j) in ruins for x, y, z in g for i, j in (ruins[x, y, z],) for k in (-1, 0, 1)):        # dois seguidos na direção da passagem
                self.aviso("encaixe", "crua", g, f"passagem crua: um de largura, dois de altura, {len(g)} de fundo, sem porta nem moldura")

    def nua(self):
        """O tabuado sobre a água ou sobre o vão: sem poste, corda, lampião nem desnível é um retângulo de tábua."""
        # por bloco, e não por onde se anda: a céu aberto e longe do chão o inspetor não pisa (seria telhado), e foi assim que o passadiço da abadia
        # passou sem ninguém olhar
        cel = {}
        for (x, y, z), s in self.o.b.items():
            i = self.f.info(s)
            if i["volume"] < 0.45 or i["nao_piso"] or _tem(i["curto"], ("_stairs", "glass", "leaves", "water")) or (x, y, z) in self.lugar:
                continue
            h = 2 * y + (1 if s.name.endswith("_slab") and s.get("type") == "bottom" else 2)
            if not self.i.de_pe(x, h, z) or self.i.coberto(x, h, z) or self.i.de_longe(x, h // 2, z):
                continue
            k = y - 1
            while k > y - 14 and ((x, k, z) not in self.b):
                k -= 1
            t = self.b.get((x, k, z))
            if k < y - 1 or t is not None and _curto(t) == "water":
                if t is not None and ((x, k, z) in self.lugar or _curto(t) in ("water", "glowing_waterweed")):
                    cel[x, z] = h
        cel = {c: h for c, h in cel.items() if (c in self._miolo(cel) or any((c[0] + i, c[1] + j) in self._miolo(cel) for i in (-1, 0, 1) for j in (-1, 0, 1)))}
        em_pe = {c for x, z in cel for c in ((x + dx, z + dz) for dx in (-1, 0, 1) for dz in (-1, 0, 1))
                 if any((q := (c[0], (cel[x, z] + 1) // 2 + k, c[1])) in self.b and q not in self.lugar and _curto(self.b[q]) != "water" for k in (0, 1))}
        perto = {(x + i, z + j) for x, z in em_pe for i in range(-3, 4) for j in range(-3, 4)}
        for g in self._grupos([(x, 0, z) for x, z in cel if (x, z) not in perto], 0):      # o trecho, e não a passarela toda: um poste na ponta não veste o meio
            if len(g) >= 15:
                self.aviso("encaixe", "nua", [(x, cel[x, z] // 2, z) for x, _, z in g], f"passarela nua: {len(g)} tábuas seguidas sem poste, corda, lampião nem coisa nenhuma por perto")

    def lampada(self):
        """Lanterna-do-mar e pedra luminosa são cubos brancos: embutidas somem, soltas no ar ou na água são a gambiarra à vista. A luz que não se quer
        ver é o bloco `light`."""
        ruins = [p for p, s in self.o.b.items() if _curto(s) in CUBO_DE_LUZ and sum(self._cobre((p[0] + i, p[1] + k, p[2] + j)) for i, k, j in SEIS) <= 1]
        if ruins:
            self.aviso("encaixe", "lampada", ruins, f"cubo de luz solto: {len(ruins)} de {', '.join(sorted({_curto(self.o.b[p]) for p in ruins}))}. Embuta na obra, ou use o bloco `light`, que não se vê")

    def _miolo(self, cel) -> set:
        """As colunas cercadas dos quatro lados: com menos de três de largura é beiral, não passarela."""
        if getattr(self, "_miolo_de", None) is not cel:
            self._miolo_de, self._miolo_set = cel, {c for c in cel if all((c[0] + dx, c[1] + dz) in cel for dx, dz in DIRS.values())}
        return self._miolo_set

    # ------------------------------------------------------------------ vazio e história
    def vazio(self):
        for k in self.comodos:
            dono = self._vida(k)
            if dono is None and (k.area < PEQUENO[k.classe] or k.classe == "varanda" and self._caminho(k)):
                continue                                  # patamar, canto de escada, guarita de um passo; e a rampa larga, que é caminho
            uso = USOS.get(dono.uso) if dono else None
            k.nome = dono.nome if dono else ""
            quem = f"'{k.nome}'" if k.nome else "sem nome"
            pede = CONTEUDO[k.classe] * (uso.fator if uso else 1.0) * min(1.0, (SALAO / k.area) ** 0.35)      # o salão pede menos por bloco, nunca nada
            folga = max(VAZIO[k.classe], round(math.sqrt(k.area) * 0.42)) + (2 if uso and uso.fator < 1 else 0)
            faltas = []
            if round(k.conteudo, 1) < round(pede, 1):
                faltas.append(f"{k.conteudo:.1f} peças por 10 blocos de chão (mínimo {pede:.1f})".replace(".", ","))
            if k.vazio > folga:
                faltas.append(f"um quadrado de {k.vazio} x {k.vazio} sem nada, perto de {k.centro[0]},{k.y},{k.centro[1]} (máximo {folga})")
            tipos = max(2, round(min(5, 2 + k.area // 30) * (uso.fator if uso else 1.0))) if k.classe == "dentro" else 2
            if k.tipos < tipos:
                faltas.append(f"só {k.tipos} tipo(s) de peça (mínimo {tipos})")
            if faltas:
                self.aviso("vazio", "vazio", [(x, k.y, z) for x, z in k.chao], f"{'cômodo' if k.classe == 'dentro' else 'varanda'} {quem} de {k.area} blocos de chão: " + "; ".join(faltas), caixa=k.caixa())

    def _caminho(self, k: Comodo) -> bool:
        """A rampa larga e o tabuado de até três de largura são caminho, não varanda: deles cuida `nua`."""
        if k.sobe >= 3 or _maior_quadrado(k.chao | set(k.moveis))[0] <= 3:
            return True
        passeio = sum(any((x, y, z) in self.o.passeio for y in (k.y - 1, k.y, k.y + 1)) for x, z in k.chao)
        return k.classe == "varanda" and 2 * passeio > len(k.chao)

    def _vida(self, k: Comodo):
        if k.id in self.da_area:
            return self.da_area[k.id]
        for v in self.o.vidas:
            x, y, z = v.onde
            if v.area is None and abs(y - k.y) <= 1 and ((x, z) in k.chao or (x, z) in k.moveis):
                return v
        return None

    def historia(self):
        donos = {}
        for k in self.comodos:
            v = self._vida(k)
            if v is not None:
                donos.setdefault(v.nome, []).append(k)
            elif k.area >= (PEQUENO["dentro"] if k.classe == "dentro" else 40) and not (k.classe == "varanda" and self._caminho(k)):
                self.aviso("historia", "sem_dono", [(x, k.y, z) for x, z in k.chao], f"{'cômodo' if k.classe == 'dentro' else 'varanda'} de {k.area} blocos de chão que ninguém disse para que serve (`o.vida`)", caixa=k.caixa())
        for v in self.o.vidas:
            ks = donos.get(v.nome)
            if not ks:
                self.aviso("historia", "perdida", [v.onde], f"'{v.nome}' aponta para {v.onde}, que não é chão de cômodo nenhum")
                continue
            tem = Counter(c for k in ks for c in (*k.moveis.values(), *k.parede.values(), *k.improviso.values()))
            uso = USOS.get(v.uso)
            if uso is None:
                self.aviso("historia", "uso", [v.onde], f"'{v.nome}': uso '{v.uso}' não existe (há: {', '.join(sorted(USOS))})")
                continue
            for nome, partes, quantos in uso.pede:
                n = sum(q * (2 if c.endswith("patched_bedroll") else 1) for c, q in tem.items() if _tem(c, partes))   # a enxerga é um bloco só e cobre dois, como a cama
                if n < quantos:
                    self.aviso("historia", f"falta_{nome.replace(' ', '_')}", [v.onde], f"'{v.nome}' é para {v.uso} e não tem {nome} ({n} de {quantos})")
            if not v.quem.strip() or len(v.vestigio) < 12:
                self.aviso("historia", "muda", [v.onde], f"'{v.nome}' não conta nada: falta quem usa ou o vestígio dele")
            elif v.prova is None or self.b.get(v.prova) is None or v.prova in self.i.terreno:
                self.aviso("historia", "sem_prova", [v.onde], f"'{v.nome}': o vestígio (\"{v.vestigio}\") não está na obra; `prova` é a célula dele")

    # ------------------------------------------------------------------ liso
    def panos(self) -> list[tuple]:
        """Os maiores retângulos lisos ao alcance de quem passa: (tipo, área, largura, altura, bloco, canto)."""
        lo, forma = self.lo, self.tapa.shape
        cheio, ids, blocos = np.zeros(forma, bool), {}, {}
        nomes = {f: np.zeros(forma, np.int32) for f in ("up", "down", "lado")}      # pela textura que aparece, não pelo nome do bloco
        ocupa = np.zeros(forma, bool)
        for p, s in self.i.na_area.items():
            q = p[0] - lo[0], p[1] - lo[1], p[2] - lo[2]
            c = _curto(s)
            if c not in ("light", "structure_void"):
                ocupa[q] = True
            if p not in self.i.terreno and p not in self.o.rochedo and self.f.info(s)["volume"] >= 0.99:
                cheio[q] = True
                for f, t in nomes.items():
                    k = self.f.cara(s, f)
                    t[q] = ids.setdefault(k, len(ids) + 1)
                    blocos.setdefault(k, c)
        quem = {v: blocos[k] for k, v in ids.items()}
        ar, piso = np.zeros(forma, bool), np.zeros(forma, bool)
        for p in self.ok:
            if self._classe(p) is None:
                continue
            x, h, z = p[0] - lo[0], (p[1] + 1) // 2 - lo[1], p[2] - lo[2]
            if p[1] % 2 == 0:
                piso[x, h - 1, z] = True
            for k in range(7):
                if h + k >= forma[1] or ocupa[x, h + k, z] and k > 1:
                    break
                ar[x, h + k, z] = not ocupa[x, h + k, z]
        out = []

        def varre(mascara, eixo, tipo, minimo):
            for n in np.nonzero(mascara.any(axis=tuple(a for a in range(3) if a != eixo)))[0]:
                m, nm = np.take(mascara, n, axis=eixo), np.take(nomes[{"piso": "up", "teto": "down"}.get(tipo, "lado")], n, axis=eixo)
                for v, q in zip(*np.unique(nm[m], return_counts=True)):
                    if q < minimo:
                        continue
                    area, i, j, a, l = _maior_retangulo(m & (nm == v))
                    if area >= minimo and min(a, l) >= 3:
                        canto = {0: (n, i, j), 1: (i, n, j), 2: (i, j, n)}[eixo]
                        out.append((tipo, area, l if eixo == 0 else a, a if eixo == 0 else l, quem[int(v)], tuple(int(canto[e]) + lo[e] for e in range(3))))
        for eixo, passo in ((0, 1), (0, -1), (2, 1), (2, -1)):
            varre(cheio & np.roll(ar, -passo, axis=eixo), eixo, "parede", 15)
        varre(cheio & piso, 1, "piso", 25)
        teto = np.zeros(forma, bool)
        teto[:, 1:] = ar[:, :-1] & cheio[:, 1:]
        varre(teto, 1, "teto", 25)
        return sorted(out, key=lambda t: -t[1])

    def liso(self):
        for tipo, area, l, a, bloco, canto in self.panos():
            if area >= LISO[tipo]:
                self.aviso("liso", tipo, [canto], f"{tipo} lisa: {l} x {a} só de {bloco}, a partir de {canto[0]},{canto[1]},{canto[2]}" if tipo == "parede" else
                           f"{tipo} liso: {l} x {a} só de {bloco}, a partir de {canto[0]},{canto[1]},{canto[2]}")

    def muro(self):
        """O poço da escada, o tambor, a parede que dobra: o retângulo de `panos` para em cada quina, e quem passa não. Peça, janela ou porta a dois
        blocos veste o trecho."""
        alcance, peca = {}, set()
        for p in self.ok:
            if self._classe(p) is None:
                continue
            x, h, z = p
            y = (h + 1) // 2
            for k in range(6):
                s = self.b.get((x, y + k, z))
                if s is not None and k > 1 and _curto(s) != "light":
                    break
                for dx, dz in DIRS.values():
                    w = (x + dx, y + k, z + dz)
                    t = self.b.get(w)
                    if t is None or w in self.i.terreno or w in self.o.rochedo:
                        continue
                    if self.f.info(t)["volume"] >= 0.99:
                        alcance.setdefault(w, self.f.cara(t, "lado"))
                    elif k >= 1 and _curto(t) not in ("light", "water"):
                        peca.add(w)
        vestida = {(x + i, y + k, z + j) for x, y, z in peca for i in range(-2, 3) for j in range(-2, 3) for k in (-1, 0, 1)}
        nua = {p: c for p, c in alcance.items() if p not in vestida}
        vis = set()
        for p in sorted(nua):
            if p in vis:
                continue
            vis.add(p)
            g, fila = [p], deque([p])
            while fila:
                x, y, z = fila.popleft()
                for i in (-1, 0, 1):
                    for j in (-1, 0, 1):
                        for k in (-1, 0, 1):
                            q = (x + i, y + k, z + j)
                            if q not in vis and nua.get(q) == nua[p]:
                                vis.add(q)
                                g.append(q)
                                fila.append(q)
            if len(g) >= MURO and len(g) / len({(x, z) for x, _, z in g}) >= MURO_ALTO:
                self.aviso("liso", "muro", g, f"parede igual: {len(g)} blocos seguidos de {_curto(self.b[p])}, virando as quinas, sem janela, lampião nem peça por perto: pede uma pilastra, uma fiada de outro tom ou o que pendurar")

    def altos(self, comodo) -> list[tuple]:
        """As paredes e o teto de um cômodo acima da cabeça de quem entra: (célula de ar na frente, lado da parede, luz nela)."""
        de_bloco, do_ceu = self.i.campo_de_luz()
        cheio = lambda q: (t := self.b.get(q)) is not None and self.f.info(t)["volume"] >= 0.99
        out = []
        for x, z in sorted(comodo.chao):
            y = comodo.y
            while y < comodo.y + 45 and not cheio((x, y, z)):
                if y >= comodo.y + 4:
                    for d in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, 0, 1), (0, 0, -1)):
                        if cheio((x + d[0], y + d[1], z + d[2])):
                            out.append(((x, y, z), d, max(de_bloco((x, 2 * y, z)), do_ceu((x, 2 * y, z)))))
                y += 1
        return out

    def breus(self) -> list[tuple]:
        """(cômodo, as paredes altas dele, a parte no escuro) de cada cômodo alto que some do chão para cima."""
        out = []
        for k in self.comodos:
            if k.classe == "dentro" and k.area >= 60 and len(a := self.altos(k)) >= 60:
                parte = sum(1 for _, _, v in a if v < BREU_LUZ) / len(a)
                if parte >= BREU:
                    out.append((k, a, parte))
        return out

    def breu(self):
        """O piso claro não basta: num cômodo alto, a parede e a abóbada que ninguém acendeu são metade da foto, e preta."""
        for k, a, parte in self.breus():
            dono = self._vida(k)
            self.aviso("liso", "breu", [(x, k.y, z) for x, z in k.chao], f"{dono.nome if dono else 'cômodo'}: {round(100 * parte)}% da parede alta e do teto no escuro (luz abaixo de {BREU_LUZ}; máximo {round(100 * BREU)}%): "
                       "lampião na parede de cima, ou lustre", caixa=k.caixa())

    def monotono(self):
        """Um chão grande de um bloco só, em qualquer formato: o retângulo de `liso` não vê o anel da galeria nem a volta do pé."""
        piso = {}
        for x, h, z in self.ok:
            q = (x, h // 2 - 1, z)
            s = self.b.get(q)
            if h % 2 == 0 and s is not None and self.f.info(s)["opaco"] and _curto(s) != "water" and q not in self.i.terreno and q not in self.o.rochedo and _curto(s) not in NATURAL:
                piso[q] = self.f.cara(s, "up")
        vis = set()
        for p in sorted(piso):
            if p in vis:
                continue
            vis.add(p)
            g, fila = [p], deque([p])
            while fila:
                x, y, z = fila.popleft()
                for dx, dz in DIRS.values():
                    for q in ((x + dx, y, z + dz), (x + dx, y + 1, z + dz), (x + dx, y - 1, z + dz)):
                        if q not in vis and piso.get(q) == piso[p]:
                            vis.add(q)
                            g.append(q)
                            fila.append(q)
            if len(g) >= MONOTONO:
                n = Counter(_curto(self.b[q]) for q in g)
                self.aviso("liso", "monotono", g, f"{len(g)} blocos de chão seguidos com a mesma cara ({', '.join(c for c, _ in n.most_common(3))}): pede placas de outro tom, uma faixa ou um desenho")

    def apagado(self):
        """A textura da telha só aparece de perto; de longe quem desenha o telhado é a linha do beiral e da costela, e ela precisa de outra cor."""
        from .paleta import APAGADO, contraste_do_alto
        c = contraste_do_alto({p: s for p, s in self.o.b.items() if p not in self.lugar}, min(getattr(self.o, "pisos", None) or [1]) + 2)
        if c["costuras"] >= 60 and c["contraste"] < APAGADO:
            a, b, d = c["pares"][0]
            self.aviso("liso", "apagado", [tuple(self.i.lo)], f"telhado apagado: {a.split(':')[1]} e {b.split(':')[1]} estão a {d} de cor um do outro (contraste médio {c['contraste']:g}, mínimo {APAGADO:g}): "
                       f"troque a guarnição (`mesa paleta {a.split(':')[1]}` diz o que risca sobre ela)")

    def porta(self):
        baixas = [(p, s) for p, s in self.o.b.items() if s.name.endswith("_door") and s.get("half") == "lower"]
        onde = {p for p, _ in baixas}
        for (x, y, z), s in sorted(baixas, key=lambda t: t[0]):
            f = s.get("facing", "north")
            muro = 0
            while (x, y + 2 + muro, z) in self.b and muro < 60:
                muro += 1
            altos, saltos = [], 0
            for lado in (f, OPOSTO[f]):
                dx, dz = DIRS[lado]
                k = 0
                while k < 60 and (x + 2 * dx, y + k, z + 2 * dz) not in self.b:
                    k += 1
                altos.append(k)
                # a moldura: o que salta da parede em volta da porta (ombreira, verga, alpendre)
                saltos = max(saltos, sum((x + dx + u * dz, y + v, z + dz + u * dx) in self.o.b for u in range(-3, 4) for v in range(0, 7) if u or v > 1))
            if muro >= 16 and min(altos) >= 7:
                self.aviso("liso", "porta", [(x, y, z)], f"porta de gente em {x},{y},{z}, entre dois espaços altos numa fachada de {muro + 2}: pede um portão (`feicao.portao`)")
            elif muro >= 16 and saltos < 6:
                self.aviso("liso", "porta", [(x, y, z)], f"porta de gente em {x},{y},{z} numa parede de {muro + 2} sem moldura nenhuma em volta")
            for lado in (HORARIO[f],):
                dx, dz = DIRS[lado]
                for d in (1, -1):
                    if (x + 2 * d * dx, y, z + 2 * d * dz) in onde and (x + d * dx, y, z + d * dz) not in onde and (d == 1):
                        self.aviso("liso", "porta_partida", [(x, y, z)], f"duas portas separadas por um esteio em {x},{y},{z}: junte as folhas")

    # ------------------------------------------------------------------ bloco do mod
    def improviso(self):
        """Escada, laje e tábua não são móvel. O mod tem banco e mesa; o que ele não tem se pede com `o.falta`."""
        por = defaultdict(list)
        for k in self.comodos:
            for x, z in {*k.improviso, *k.chao}:
                p = (x, k.y, z)
                s = self.o.b.get(p)
                if s is None:
                    continue
                c, nome = _curto(s), ""
                if c.endswith("_stairs") and not self._pe_de_pilastra(p) and (s.get("half") == "top" or not self._degrau_de_verdade(p, s)):
                    nome = "banco"
                elif c.endswith("_slab") and s.get("type") == "top" or c.endswith("_trapdoor") and s.get("open") != "true":
                    nome = "mesa"
                elif c.endswith("_planks") and (x, k.y + 1, z) not in self.o.b | self._tampo(p):
                    nome = "mesa"
                elif c.endswith("_planks") and self._tampo(p):
                    nome = "mesa"
                if nome:
                    por[c, nome, k.id].append(p)
        for (c, nome, _), ps in sorted(por.items()):
            self.aviso("mod", "improviso", ps, f"{c} fazendo de {nome}: {len(ps)} peça(s). Há o papel '{nome}' no mod; se não serve, `o.falta`")

    def _pe_de_pilastra(self, p) -> bool:
        """A base de uma pilastra tem o capitel em cima, na mesma coluna: a escada de cabeça para baixo que faz par com ela."""
        for y in range(p[1] + 1, p[1] + 12):
            t = self.b.get((p[0], y, p[2]))
            if t is not None and _curto(t).split("_")[0] == _curto(self.b[p]).split("_")[0] and not t.name.endswith(("_stairs", "_slab")):
                dx, dz = DIRS[OPOSTO[self.b[p].get("facing", "north")]]
                return not self._cobre((p[0] + dx, y, p[2] + dz))      # a costela ou o arco desce em cima dela; o teto reto, não
            if t is not None and not e_luz(_curto(t)):
                return t.name.endswith("_stairs") and t.get("half") == "top"
        return False

    def _tampo(self, p) -> dict:
        """O que está pousado em cima: lanterna, vaso, vela. Então aquilo é uma mesa."""
        t = self.o.b.get((p[0], p[1] + 1, p[2]))
        return {(p[0], p[1] + 1, p[2]): t} if t is not None and (e_luz(_curto(t)) or _tem(_curto(t), ("pot", "candle", "cake", "head", "carpet"))) else {}

    def _degrau_de_verdade(self, p, s) -> bool:
        """Leva a algum lugar mais alto, ela ou a vizinha de fileira. O alto da escada do lado não conta: três escadas encostadas na parede são um banco."""
        dx, dz = DIRS[s.get("facing", "north")]
        frente = self.b.get((p[0] - dx, p[1], p[2] - dz))
        if frente is not None and _curto(frente).endswith(("_log", "_wood")):
            return True                                   # ninguém senta de cara para uma tora: é o costado de um barco, o lado de um cocho
        vis, fila = {p}, deque([p])
        while fila:
            x, y, z = fila.popleft()
            t = self.b.get((x + dx, y + 1, z + dz))
            if t is not None and t.name.endswith("_stairs") or any((x + dx, h, z + dz) in self.pos for h in (2 * y + 2, 2 * y + 3)) \
                    or any((u := self.b.get((x + i, y - 1, z + j))) is not None and u.name.endswith("_stairs") for i, j in DIRS.values()):
                return True
            for i, j in ((dz, dx), (-dz, -dx)):
                q = (x + i, y, z + j)
                if q not in vis and (u := self.b.get(q)) is not None and u.name.endswith("_stairs") and u.get("half") != "top":
                    vis.add(q)
                    fila.append(q)
        return False

    def trocar(self):
        from .kit import PAPEIS, instalado
        por = defaultdict(list)
        for p, s in self.o.b.items():
            papel_ = TROCAS.get(_curto(s))
            x, y, z = p
            if any((t := self.b.get(q)) is not None and t.name == "minecraft:water" for q in ((x + 1, y, z), (x - 1, y, z), (x, y, z + 1), (x, y, z - 1), (x, y + 1, z))):
                continue                                  # no fundo do rio a peça fina da forja deixaria uma bolha de ar em volta
            if papel_ and instalado(PAPEIS[papel_][0]):
                por[_curto(s), papel_].append(p)
        for (c, papel_), ps in sorted(por.items()):
            self.aviso("mod", "trocar", ps, f"{c} do jogo: {len(ps)}. O mod tem o seu: papel '{papel_}'")

    def sem_mod(self):
        """Uma casa do mundo do mod se reconhece por dentro e por fora. As aprovadas usam de 6 a 15 tipos de peça da forja."""
        tipos = {_curto(s) for s in self.o.b.values() if s.name.startswith("oldstories:")}
        if self.comodos and len(tipos) < TIPOS_DO_MOD:
            self.aviso("mod", "sem_mod", [tuple(self.i.lo)], f"só {len(tipos)} tipo(s) de bloco do mod na obra (mínimo {TIPOS_DO_MOD}): veja `mesa blocos`")

    # ------------------------------------------------------------------ rodar
    def _grupos(self, ps, passo=1) -> list[list]:
        """Junta células vizinhas (também na diagonal) a até `passo` de altura."""
        resto, out = set(ps), []
        for p in sorted(resto):
            if p not in resto:
                continue
            resto.discard(p)
            g, fila = [p], deque([p])
            while fila:
                x, y, z = fila.popleft()
                for dx in (-1, 0, 1):
                    for dz in (-1, 0, 1):
                        for dy in range(-passo, passo + 1):
                            q = (x + dx, y + dy, z + dz)
                            if q in resto:
                                resto.discard(q)
                                g.append(q)
                                fila.append(q)
            out.append(sorted(g))
        return sorted(out, key=lambda g: (-len(g), g[0]))

    def aviso(self, grupo, regra, ps, texto, caixa=None):
        x, y, z = min(ps)
        self.i.aviso(grupo, f"{regra}:{x},{y},{z}", texto + (f" em {caixa}" if caixa else f" em {self._onde(ps)}" if len(ps) > 1 else ""), onde=list(ps))

    @staticmethod
    def _onde(ps) -> str:
        r = lambda v: f"{min(v)}" if min(v) == max(v) else f"{min(v)}..{max(v)}"
        xs, ys, zs = zip(*ps)
        return f"x {r(xs)}, y {r(ys)}, z {r(zs)}"

    def rodar(self):
        for regra in (self.vidro, self.espelho, self.buraco, self.quina, self.apoio, self.rasteiro, self.terra, self.partido, self.crua, self.nua, self.lampada, self.vazio, self.historia, self.liso, self.muro, self.breu, self.monotono, self.apagado, self.porta, self.improviso,
                      self.trocar, self.sem_mod):
            regra()


def modo(arquivo) -> bool | str:
    """Como cobrar uma obra: toda obra nova responde a estas regras; a aprovada antes delas ("aprovada" ou "no_jogo" na ficha) só é contada, até alguém
    mexer nela de novo e pôr `perto: sim`."""
    ficha = Path(arquivo).with_suffix(".yaml")
    linhas = ficha.read_text(encoding="utf-8").splitlines() if ficha.exists() else []
    d = {k.strip(): v.split("#")[0].strip() for k, _, v in (li.partition(":") for li in linhas if li[:1].isalpha())}
    return "heranca" if d.get("estado") in ("aprovada", "no_jogo") and d.get("perto") != "sim" else True


def medir(insp) -> list[Comodo]:
    return Perto(insp).comodos


__all__ = ["Perto", "Comodo", "medir", "e_movel", "e_luz"]
