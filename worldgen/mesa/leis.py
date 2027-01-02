"""As leis do lugar: o que tem de ser verdade em qualquer pedaço do mundo, sem ninguém declarar onde olhar.

O inspetor (obra/inspetor.py) confere a obra sozinha, na bancada. Aqui o que se confere é o **lugar montado**: chão,
rochas, árvores, folhas, cenas, obras e o que foi feito à mão, na ordem em que o jogo cola um por cima do outro.

- **posse**: uma célula tem um dono só. Quando uma peça (o que não é cubo cheio: folha de nenúfar, corda, lanterna, flor)
  apaga a célula de outra coisa, ou é apagada, uma das duas sai cortada;
- **inteireza**: o que é feito de várias peças (o lótus de nove blocos, a porta, o capim alto) está inteiro, todo bloco
  existe no jogo, e a peça posta dentro d'água não abre uma bolsa de ar em volta dela;
- **apoio**: tudo encosta em algo que encosta no chão. O encosto é o das formas de verdade, em pixels, e não o de blocos
  vizinhos: um vaso em cima de uma folha de 1,5 px está no ar;
- **vão**: entre dois pisos feitos por gente não há buraco em que se cai;
- **ponta, emenda, par, cerca, barranco e fogo**: as leis da junta (juntas.py), em que cada bloco está certo e o erro é o encontro.

Cada infração sai com quem, onde e o quê. A lei não tem número para afinar por lugar: o que vale para o Vau vale para a
capital. A exceção é de um objeto, com motivo, na ficha dele (`aceita: {lei: motivo}`), e aparece no relatório.
"""

from __future__ import annotations

import re
from collections import Counter, defaultdict, deque
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

import numpy as np

from osw.build.template import State

from .juntas import LEIS_DA_JUNTA, Juntas
from .obra.inspetor import LAVOURA, PLANTAS, Formas, curto, flutuantes, nao_piso, passavel
from .terreno import gigantes, plantas as forja

LEIS = ("posse", "inteireza", "apoio", "vao", *LEIS_DA_JUNTA)
AR = {"air", "cave_air", "void_air", "structure_void"}
CORTINA = {f"oldstories:{n}" for n in ("willow_curtain", "hanging_root", "hanging_pitcher", "hanging_moss")}        # o que a árvore deixa cair: cede para a casa
BOIA = {forja.FOLHA} | {n if ":" in n else f"minecraft:{n}" for n in flutuantes()}
SEMPRE_MOLHADAS = {"kelp", "kelp_plant", "seagrass", "tall_seagrass", "bubble_column"}      # a água vem com elas
FOLGA = 1.01                                    # px: o caminho de terra tem 15, e o jogo aceita a fresta de 1
MADEIRA = ("_planks", "_log", "_wood", "_slab", "_stairs", "barrel", "_boat")
LADOS6 = ((0, -1, 0), (0, 1, 0), (1, 0, 0), (-1, 0, 0), (0, 0, 1), (0, 0, -1))
LADOS26 = tuple((x, y, z) for x in (-1, 0, 1) for y in (-1, 0, 1) for z in (-1, 0, 1) if (x, y, z) != (0, 0, 0))


@dataclass
class Infracao:
    lei: str
    quem: str
    onde: tuple[int, int, int]                  # coordenada local da vitrine, um bloco do grupo
    texto: str
    com: str = ""
    blocos: int = 1
    motivo: str = ""                            # preenchido quando a ficha do objeto aceita

    def linha(self) -> str:
        return f"{self.lei}: {self.quem}{' × ' + self.com if self.com else ''}: {self.texto} em {self.onde}"


@dataclass
class Lugar:
    """O mundo montado, com o dono de cada célula e o que cada um perdeu."""
    chao: dict                                  # {(x, y, z): State} do terreno (só a casca), água e plantas do chão
    solo: object = None                         # (x, z) -> y do bloco de cima do terreno; None = o que a casca disser
    b: dict = field(default_factory=dict)
    dono: dict = field(default_factory=dict)
    perdas: list = field(default_factory=list)  # (quem perdeu, quem ficou, pos, estado perdido, estado que ficou)

    @classmethod
    def montar(cls, chao: dict, camadas, solo=None) -> "Lugar":
        lg = cls(chao=chao, b=dict(chao), solo=solo)
        for quem, celulas in camadas:
            for p, s in celulas.items():
                antes = lg.dono.get(p)
                if antes is not None and antes != quem and lg.b[p] != s:
                    lg.perdas.append((antes, quem, p, lg.b[p], s))
                lg.b[p] = s
                lg.dono[p] = quem
        return lg


def _roda_na_parede(s: State, d: tuple) -> bool:
    """A roda de carroça encosta pelo eixo, que fica a um dedo da parede: o que está atrás dela a segura."""
    p = dict(s.props)
    return s.name == "oldstories:cart_wheel" and p.get("face") == "wall" and d == {
        "north": (0, 0, 1), "south": (0, 0, -1), "east": (-1, 0, 0), "west": (1, 0, 0)}[p["facing"]]


CHAO_NU = {"grass_block", "dirt", "coarse_dirt", "podzol", "moss_block", "stone", "andesite", "tuff", "mossy_cobblestone", "gravel", "sand", "mud", "clay"}


class Juiz(Juntas):
    def __init__(self, lg: Lugar, formas: Formas | None = None):
        self.lg = lg
        self.f = formas or Formas(_recursos())
        self.toca = lru_cache(None)(self._toca)
        self.peca = lru_cache(None)(self._peca)
        self.corpo = lru_cache(None)(self._corpo)

    # ------------------------------------------------------------ formas

    def _peca(self, s: State) -> bool:
        """Tem forma própria: cortar um pedaço aparece. Cubo com cubo se funde; capim que some não faz falta."""
        c = curto(s)
        if c in AR or c == "light" or c in PLANTAS or c in LAVOURA or c.endswith("_carpet") or c in ("water", "vine"):
            return False
        cx = self.f.caixas(s)
        return bool(cx) and not any(all(v <= 0.01 for v in q[:3]) and all(v >= 15.99 for v in q[3:]) for q in cx)

    def _corpo(self, s: State) -> list:
        """As caixas que seguram e são seguradas. A folha sem espessura só conta em quem é todo assim (trepadeira, capim):
        a flor que roça a parede não segura o vaso."""
        cx = self.f.caixas(s)
        return [q for q in cx if min(q[k + 3] - q[k] for k in range(3)) > 0.4] or cx

    def _toca(self, a: State, b: State, d: tuple) -> bool:
        """As caixas de `a` encostam nas de `b`, que está no bloco vizinho d? Encosto de face, não de quina: só a árvore
        cresce na diagonal (galho com galho, folha com galho)."""
        if _planta_cubo(a) and _planta_cubo(b):
            return True
        if _roda_na_parede(a, d) or _roda_na_parede(b, tuple(-k for k in d)):
            return True
        m = [16 * k for k in d]
        for p in self.corpo(a):
            for q in self.corpo(b):
                folga = [min(p[k + 3], q[k + 3] + m[k]) - max(p[k], q[k] + m[k]) for k in range(3)]
                fina = [min(p[k + 3] - p[k], q[k + 3] - q[k]) <= 0.4 for k in range(3)]
                if min(folga) >= -FOLGA and sum(g > 0.4 or f for g, f in zip(folga, fina)) >= 2:
                    return True
        return False

    def _vizinhos(self, p):
        s = self.lg.b[p]
        for d in LADOS26 if self.f.info(s)["fora"] or _planta_cubo(s) else LADOS6:
            q = (p[0] + d[0], p[1] + d[1], p[2] + d[2])
            if q in self.lg.b:
                yield q, d

    # ------------------------------------------------------------ posse

    def posse(self) -> list[Infracao]:
        grupos = defaultdict(list)
        for perdeu, ficou, p, antes, agora in self.lg.perdas:
            if self.lg.b[p] != agora:
                continue                        # um terceiro ainda passou por cima: conta com ele
            if perdeu.startswith("arvore:") and curto(antes) in CORTINA:
                continue                        # o fio de folha que encosta no telhado para ali
            if perdeu.startswith("arvore:") and ficou.startswith("arvore:") and curto(agora) in CORTINA:
                continue                        # duas copas que se encostam: a folha de uma cede à cortina da outra
            if curto(agora) in AR and not perdeu.startswith(("arvore:", "folha:", "rocha:", "fundo_", "queda_")) and self.f.caixas(antes) and curto(antes) not in PLANTAS:
                grupos[perdeu, ficou].append((p, antes, agora))
                continue                        # o ar que uma obra abriu comeu o bloco de outra: o poste do varal, 2027-01-02
            if _emenda(antes) and (_emenda(agora) or not self.peca(agora)):
                continue                        # a cerca que encontra o muro, o muro que entra na parede
            if self.peca(antes) or (self.peca(agora) and curto(antes) not in AR and self.f.caixas(antes)
                                    and curto(antes) not in PLANTAS):
                grupos[perdeu, ficou].append((p, antes, agora))
        out = []
        for (perdeu, ficou), itens in sorted(grupos.items()):
            quais = Counter(f"{curto(a)} virou {curto(d)}" for _, a, d in itens).most_common(2)
            out.append(Infracao("posse", perdeu, min(i[0] for i in itens),
                                f"perdeu {len(itens)} célula(s) ({'; '.join(t for t, _ in quais)})", ficou, len(itens)))
        return out

    # ------------------------------------------------------------ inteireza

    def _firme_sob(self, q) -> bool:
        """A folha encosta ali sem beirada: um canteiro (chão firme por baixo) ou a tábua de uma obra."""
        x, y, z = q
        return any(gigantes.firme(self.lg.b.get(k)) for k in (q, (x, y - 1, z)))

    def inteireza(self) -> list[Infracao]:
        out = []
        for p, s in self.lg.b.items():
            if p not in self.lg.dono:
                continue                        # o capim alto do chão, a montagem só desenha a metade de baixo
            falta = [q for q, quer in _partes(p, s) if not _serve(self.lg.b.get(q), quer) and not (s.name == forja.FOLHA and self._firme_sob(q))]
            if falta:
                out.append(Infracao("inteireza", self.lg.dono.get(p, "chão"), p, f"{curto(s)} sem {len(falta)} das outras partes"))
        nao_ha, secos = defaultdict(list), defaultdict(list)
        for p, quem in self.lg.dono.items():
            s = self.lg.b[p]
            if not self.f.existe(s.name):
                nao_ha[quem, s.name].append(p)
            elif self._seco(p, s):
                secos[quem, curto(s)].append(p)
        for (quem, nome), ps in sorted(nao_ha.items()):
            out.append(Infracao("inteireza", quem, min(ps), f"o jogo não tem o bloco {nome} ({len(ps)} célula(s))", blocos=len(ps)))
        for (quem, nome), ps in sorted(secos.items()):
            out.append(Infracao("inteireza", quem, min(ps), f"{nome} abre bolsa de ar dentro d'água ({len(ps)} célula(s))", blocos=len(ps)))
        return out

    def _seco(self, p, s) -> bool:
        """Peça que não enche o bloco, sem água dentro, onde a água encosta: em volta dela aparece o buraco."""
        if curto(s) in SEMPRE_MOLHADAS or s.get("waterlogged") == "true" or s.name == "minecraft:water":
            return False
        cheio = any(all(v <= 0.01 for v in q[:3]) and all(v >= 15.99 for v in q[3:]) for q in self.f.caixas(s))
        if cheio or self.lg.chao.get(p) is None or self.lg.chao[p].name != "minecraft:water":
            return False
        cima = self.lg.b.get((p[0], p[1] + 1, p[2]))
        return cima is not None and cima.name == "minecraft:water" or any(
            (q := self.lg.b.get((p[0] + dx, p[1], p[2] + dz))) is not None and q.name == "minecraft:water"
            for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)))

    # ------------------------------------------------------------ apoio

    def apoio(self) -> list[Infracao]:
        b, chao, dono = self.lg.b, self.lg.chao, self.lg.dono
        presos, fila = set(), deque()
        corpo = {p for p in dono if curto(b[p]) not in AR and curto(b[p]) not in ("light", "oldstories:waterfall_veil") and self.f.caixas(b[p])}     # o véu se prende na água que cai
        agua = {p for p, s in b.items() if s.name == "minecraft:water"}
        for p in corpo:
            s = b[p]
            baixo = (p[0], p[1] - 1, p[2])
            if self.lg.solo is not None and p[1] <= self.lg.solo(p[0], p[2]):
                ok = True                       # enterrado
            elif p in chao and curto(chao[p]) not in AR and chao[p].name != "minecraft:water" and not passavel(curto(chao[p])):
                ok = True                       # está onde havia chão
            elif baixo in agua and (s.name in BOIA or any(m in s.name for m in MADEIRA)):
                ok = True                       # boia
            else:
                ok = any(q not in dono and q not in agua and self.toca(s, b[q], d) for q, d in self._vizinhos(p))
            if ok:
                presos.add(p)
                fila.append(p)
        while fila:
            p = fila.popleft()
            for d in LADOS26:
                q = (p[0] + d[0], p[1] + d[1], p[2] + d[2])
                if q in corpo and q not in presos and self.toca(b[p], b[q], d):
                    presos.add(q)
                    fila.append(q)
        out = []
        for g in _grupos(corpo - presos):
            nomes = Counter(curto(b[p]) for p in g).most_common(3)
            out.append(Infracao("apoio", dono[g[0]], min(g), f"{len(g)} bloco(s) no ar ({', '.join(n for n, _ in nomes)})", blocos=len(g)))
        return out

    # ------------------------------------------------------------ vão

    def vao(self) -> list[Infracao]:
        """O buraco no meio do caminho: até 2 blocos de largura, cercado do piso em que se anda, sem parapeito, sem degrau
        dentro. Telhado e alto de muro não são piso: só conta aonde se chega andando desde o chão."""
        return [Infracao("vao", quem, min(g), f"buraco de {len(g)} bloco(s) no piso (entre parede e barranco, `encaixe.rejunte` fecha)", blocos=len(g))
                for quem, g in self.buracos()]

    def buracos(self) -> list[tuple[str, list]]:
        """(de quem é o piso da beira, as células na altura dele) de cada buraco."""
        dono = self.lg.dono
        pisos = self._andaveis()
        natural = ("arvore:", "folha:", "rocha:", "fundo_", "queda_")
        de_quem = lambda p: dono.get(p, "")
        buracos = {}
        for (x, z), ys in pisos.items():
            for dx, dz in ((1, 0), (0, 1)):
                for n in (2, 3):
                    for y in ys:
                        do_outro = [k for k in pisos.get((x + n * dx, z + n * dz), ()) if abs(k - y) <= 1]
                        a, b = (x, y, z), do_outro and (x + n * dx, do_outro[0], z + n * dz)
                        if not b or any(self.lg.b[q].name in BOIA | {"minecraft:farmland"} for q in (a, b)):
                            continue            # de folha para tablado se passa por cima d'água; o rego da horta é a rega
                        feito = next((de_quem(q) for q in (a, b) if de_quem(q) and not de_quem(q).startswith(natural)), None)
                        meio = [(x + k * dx, z + k * dz) for k in range(1, n)]
                        alto = max(y, b[1])
                        if feito and all(self._cai(*q, alto) for q in meio):
                            for u, w in meio:
                                buracos[u, alto, w] = feito
        out = []
        for g in _grupos(set(buracos)):
            y = max(p[1] for p in g)
            colunas = {(p[0], p[2]) for p in g}
            cerca = {(x + dx, z + dz) for x, z in colunas for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1))} - colunas
            entra = sum(any(abs(k - y) <= 1 for k in pisos.get(q, ())) for q in cerca) / len(cerca)
            fecha = sum(not self._cai(*q, y) for q in cerca) / len(cerca)
            nicho = self._nicho(colunas, y, pisos)
            if all(q in nicho or self._rego(*q, y, pisos) for q in colunas):
                continue
            if entra >= 0.5 and fecha >= 0.75 and not any(self._desce(*q, y) for q in colunas):
                out.append((buracos[g[0]], g))
        return out

    def _rego(self, x, z, y, pisos) -> bool:
        """Ali não é buraco, é água: o riacho que a obra pôs para correr, ou a beira rasa do rio, em que se molha o pé e se sai."""
        for k in range(y, y - 4, -1):
            s = self.lg.b.get((x, k, z))
            if s is not None and s.name == "minecraft:water":
                if (x, k, z) in self.lg.dono:
                    return any((v := self.lg.b.get((x + i, k + h, z + j))) is not None and v.name == s.name for i, j in ((1, 0), (-1, 0), (0, 1), (0, -1)) for h in (0, -1))
                return not self._vazio((x, k - 1, z)) and any(h <= k for i, j in ((1, 0), (-1, 0), (0, 1), (0, -1)) for h in pisos.get((x + i, z + j), ()))      # a margem está no nível da água
        return False

    def _nicho(self, colunas, y, pisos) -> set:
        """As colunas que são recorte do próprio chão: o fundo é terra ou pedra, e dali se sai andando, um passo por vez, para fora do buraco. Duas colunas fundas lado a
        lado não servem de saída uma para a outra."""
        fundo = {}
        for x, z in colunas:
            f = next((k for k in range(y, y - 5, -1) if not self._vazio((x, k, z))), None)
            if f is not None and curto(self.lg.b[x, f, z]) in CHAO_NU:
                fundo[x, z] = f
        lados = ((1, 0), (-1, 0), (0, 1), (0, -1))
        sai = {(x, z) for (x, z), f in fundo.items()
               if any(k in (f, f + 1) for i, j in lados if (x + i, z + j) not in colunas for k in pisos.get((x + i, z + j), ()))}
        fila = list(sai)
        while fila:
            x, z = fila.pop()
            for i, j in lados:
                q = (x + i, z + j)
                if q in fundo and q not in sai and fundo[x, z] - fundo[q] in (0, 1):
                    sai.add(q)
                    fila.append(q)
        return sai

    def _andaveis(self) -> dict:
        """{(x, z): {y do piso}} aonde se chega do terreno subindo ou descendo um bloco por passo."""
        pisos = {}
        for p in self.lg.b:
            if self._pisa(p):
                pisos.setdefault((p[0], p[2]), set()).add(p[1])
        fila = deque((x, y, z) for (x, z), ys in pisos.items() for y in ys if (x, y, z) not in self.lg.dono)
        visto = set(fila)
        while fila:
            x, y, z = fila.popleft()
            for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                for k in pisos.get((x + dx, z + dz), ()):
                    q = (x + dx, k, z + dz)
                    if abs(k - y) <= 1 and q not in visto:
                        visto.add(q)
                        fila.append(q)
        out = defaultdict(set)
        for x, y, z in visto:
            out[x, z].add(y)
        return out

    def _desce(self, x, z, y) -> bool:
        """No fundo do buraco há degrau, escada de mão ou alçapão: é por onde se desce."""
        for k in range(y, y - 6, -1):
            s = self.lg.b.get((x, k, z))
            if s is not None and s.name.endswith(("_stairs", "ladder", "_trapdoor", "scaffolding")):
                return True
        return False

    def _pisa(self, p) -> bool:
        if not self._vazio((p[0], p[1] + 1, p[2])):
            return False                        # quase tudo cai aqui: o que está enterrado
        s = self.lg.b[p]
        c = curto(s)
        if c in AR or passavel(c) or nao_piso(c, s):
            return False
        if c.endswith("_trapdoor") and s.get("open") == "true":
            return False                        # alçapão aberto é uma lâmina em pé: não se anda na borda dele
        if all((q := self.lg.b.get((p[0], p[1] + k, p[2]))) is not None and q.name == "minecraft:water" for k in (1, 2)):
            return False                        # debaixo d'água não se anda
        return self._vazio((p[0], p[1] + 2, p[2]))

    def _vazio(self, p) -> bool:
        s = self.lg.b.get(p)
        return s is None or passavel(curto(s))

    def _cai(self, x, z, y) -> bool:
        """Quem pisa nesta coluna, à altura do piso y, cai mais de um degrau (ou na água)."""
        return all(self._vazio((x, y - k, z)) for k in range(-1, 2))

    def julgar(self, so=LEIS) -> list[Infracao]:
        out = []
        for lei in so:
            out += getattr(self, lei)()
        return out


# ---------------------------------------------------------------- partes

def _partes(p, s):
    """O que tem de haver em volta de uma peça para o conjunto estar inteiro: [(posição, propriedades)]."""
    x, y, z = p
    if s.name == forja.LOTUS:
        return forja.lotus_em_volta(p, s)
    if s.name == forja.FOLHA:                   # onde ela continua tem de haver folha: senão a borda sai cortada, sem beirada
        return [((x + dx, y, z + dz), {"name": forja.FOLHA}) for n, dx, dz in forja.VIZ if s.get(n) == "true"]
    if s.get("half") in ("lower", "upper") and "_stairs" not in s.name:
        cima = s.get("half") == "lower"
        return [((x, y + (1 if cima else -1), z), {"name": s.name, "half": "upper" if cima else "lower"})]
    return []


@lru_cache(None)
def _planta_cubo(s) -> bool:
    return s.name.endswith(("_log", "_wood", "_leaves")) or curto(s) in ("moss_block", "mangrove_roots")


@lru_cache(None)
def _emenda(s) -> bool:
    return s.name.endswith(("_wall", "_fence", "_pane", "iron_bars"))


def _serve(s, quer) -> bool:
    return s is not None and all((s.name if k == "name" else s.get(k)) == v for k, v in quer.items())


def _grupos(ps: set) -> list[list]:
    ps, out = set(ps), []
    while ps:
        fila = [ps.pop()]
        for p in fila:
            for d in LADOS26:
                q = (p[0] + d[0], p[1] + d[1], p[2] + d[2])
                if q in ps:
                    ps.remove(q)
                    fila.append(q)
        out.append(fila)
    return out


@lru_cache(None)
def _recursos():
    from .olho.recursos import Recursos, SemRecurso
    try:
        return Recursos()
    except SemRecurso:
        return None


# ---------------------------------------------------------------- o mundo inteiro

def aceites(v) -> dict[str, dict]:
    """{regex do nome da camada: {lei: motivo}} do que as fichas dos objetos aceitam."""
    from .cenas import biblioteca
    arv = (v.vegetacao or {}).get("arvores") or {}
    out = {f"{tipo}:{it['id']}$": it.get("aceita") for lista, tipo in (("avulsas", "arvore"), ("nenufares", "folha"))
           for it in arv.get(lista) or []}
    out |= {f"obra_{vs}_": c.get("aceita") for c in biblioteca().values() for vs in c["versoes"]}
    out |= {rf"(obra_{k}_|lote_\w+_{k}$)": c.dados.get("aceita") for k, c in v.construcoes.items()}
    out = {k: a for k, a in out.items() if a}
    for k, a in out.items():
        if not isinstance(a, dict) or set(a) - set(LEIS) or not all(isinstance(m, str) and m.strip() for m in a.values()):
            raise ValueError(f"aceita de {k}: use {{lei: motivo}} com {', '.join(LEIS)}")
    return out


def _borda(i: Infracao, caixa) -> bool:
    """Encostado no corte do recorte: o que segura pode estar do lado de fora."""
    x, z, X, Z = caixa
    return not (x + 2 <= i.onde[0] < X - 2 and z + 2 <= i.onde[2] < Z - 2)


def do_recorte(v, montagem, caixa, so=LEIS) -> list[Infracao]:
    from .externa import camadas
    from .lote.folha import cena_terreno
    c = montagem[0]
    lg = Lugar.montar(cena_terreno(c, *caixa), camadas(v, montagem, caixa), solo=lambda x, z: int(c.y[z, x]))
    ok = aceites(v)
    out = [i for i in Juiz(lg).julgar(so) if not _borda(i, caixa)]
    for i in out:
        i.motivo = next((a[i.lei] for k, a in ok.items() if i.lei in a and (re.match(k, i.quem) or re.match(k, i.com))), "")
    return out


def recortes(v, montagem, margem=6, vao=24) -> list[tuple]:
    """As caixas em volta do que alguém pôs no mapa, juntas quando se tocam. Mato sorteado sozinho fica de fora: a
    espécie dele se confere uma vez (`das_especies`)."""
    from . import manual
    c, arv, pecas = montagem
    caixas = []
    def poe(ps):
        xs, zs = [p[0] for p in ps], [p[2] for p in ps]
        caixas.append([min(xs) - margem, min(zs) - margem, max(xs) + margem + 1, max(zs) + margem + 1])
    for a in arv.plantadas:
        if a.especie.endswith(a.grupo):
            t = arv.variantes[a.especie][a.variante].blocks
            poe([(a.x + i, 0, a.z + j) for i, _, j in t])
    for _, parte in pecas:
        if parte:
            poe(parte)
    ox, oz = (v.config["origem_mundo"][k] for k in "xz")
    for u in manual.unidades(v.pasta):
        poe([(p[0] - ox, 0, p[2] - oz) for p in u.blocos])
    mudou = True
    while mudou:
        mudou = False
        for i in range(len(caixas)):
            for j in range(i + 1, len(caixas)):
                a, b = caixas[i], caixas[j]
                if a[0] < b[2] + vao and b[0] < a[2] + vao and a[1] < b[3] + vao and b[1] < a[3] + vao:
                    caixas[i] = [min(a[0], b[0]), min(a[1], b[1]), max(a[2], b[2]), max(a[3], b[3])]
                    del caixas[j]
                    mudou = True
                    break
            if mudou:
                break
    tz, tx = c.y.shape
    return [(max(0, a), max(0, b), min(tx, d), min(tz, e)) for a, b, d, e in caixas]


def das_especies(arv, so=("inteireza", "apoio")) -> list[Infracao]:
    """Cada variante do mato sorteado, sozinha num chão plano: o defeito do molde se repete no mapa inteiro."""
    from collections import Counter as Conta
    usadas = Conta((a.especie, a.variante) for a in arv.plantadas if not a.especie.endswith(a.grupo))
    grama, juiz, out = State("minecraft:grass_block"), None, []
    for (especie, n), vezes in sorted(usadas.items()):
        t = {p: s for p, s in arv.variantes[especie][n].blocks.items()}
        xs, zs = [p[0] for p in t], [p[2] for p in t]
        chao = {(x, -1, z): grama for x in range(min(xs) - 1, max(xs) + 2) for z in range(min(zs) - 1, max(zs) + 2)}
        lg = Lugar.montar(chao, [(f"especie:{especie}/{n}", t)], solo=lambda x, z: -1)
        juiz = Juiz(lg, juiz and juiz.f)
        achados = juiz.julgar(so)
        for i in achados[:2]:
            i.texto += f", no molde plantado {vezes} vez(es)"
        out += achados[:2]
    return out


_NO_PROCESSO: dict = {}                         # a montagem que este processo já leu do disco


def _parte(pasta: str, quando: float, caixa, lei: str) -> list[Infracao]:
    """Uma lei de um recorte, noutro processo, na montagem guardada. caixa None: os moldes do mato."""
    from .dados import carregar
    from .terreno import guardado
    if _NO_PROCESSO.get("quando") != (pasta, quando):
        v = carregar(Path(pasta))
        _NO_PROCESSO.update(quando=(pasta, quando), v=v, montagem=guardado.carregar(v.id)[:3])
    v, montagem = _NO_PROCESSO["v"], _NO_PROCESSO["montagem"]
    return das_especies(montagem[1]) if caixa is None else do_recorte(v, montagem, caixa, (lei,))


def _lado_a_lado(v, montagem, so, processos: int = 6):
    """{None ou caixa: [infrações]}. As leis não se falam: cada uma corre no seu processo. Só vale para a montagem que está guardada no disco."""
    from concurrent.futures import ProcessPoolExecutor
    from .terreno import guardado
    quando = guardado.quando(v.id)
    tarefas = [(caixa, lei) for caixa in recortes(v, montagem) for lei in so]
    area = lambda t: (t[0][2] - t[0][0]) * (t[0][3] - t[0][1])
    with ProcessPoolExecutor(processos) as ex:
        fut = [(t[0], ex.submit(_parte, str(v.pasta), quando, *t)) for t in sorted(tarefas, key=area, reverse=True)]
        moldes = ex.submit(_parte, str(v.pasta), quando, None, "")
        out = {None: moldes.result()}
        for caixa, f in fut:
            out.setdefault(caixa, []).extend(f.result())
    return out


def conferir(v, montagem, so=LEIS, guardada: bool = False) -> list[Infracao]:
    """O mundo montado inteiro: em volta de tudo o que alguém pôs, e uma vez cada molde do mato sorteado. `guardada`: a montagem é a que está no
    disco, e as leis podem correr lado a lado."""
    prontas = _lado_a_lado(v, montagem, so) if guardada and montagem[1] is not None else None
    out = prontas[None] if prontas is not None else das_especies(montagem[1]) if montagem[1] is not None else []
    moldes = {i.quem.split(":")[1].split("/")[0] for i in out}
    for caixa in recortes(v, montagem):
        for i in prontas[caixa] if prontas is not None else do_recorte(v, montagem, caixa, so):
            quem = i.quem.split(":")[-1].split("/")
            if i.lei in ("apoio", "inteireza") and len(quem) == 2 and moldes and _molde(montagem[1], quem[1]) in moldes:
                continue                        # já saiu uma vez, no molde
            out.append(i)
    return sorted(out, key=lambda i: (bool(i.motivo), LEIS.index(i.lei), -i.blocos))


def _molde(arv, n: str) -> str:
    return arv.plantadas[int(n)].especie if n.isdigit() else ""


def imprimir(infracoes: list[Infracao], limite: int = 40) -> int:
    """Escreve o que há e devolve quantas travam."""
    travam = [i for i in infracoes if not i.motivo]
    contas = Counter(i.lei for i in travam)
    print("Leis do lugar: " + (", ".join(f"{contas[k]} de {k}" for k in LEIS if contas[k]) or "nenhuma infração"))
    for i in travam[:limite]:
        print("  INFRAÇÃO", i.linha())
    if len(travam) > limite:
        print(f"  ... e mais {len(travam) - limite}")
    for i in infracoes:
        if i.motivo:
            print(f"  aceita   {i.linha()} ({i.motivo})")
    return len(travam)


def rodar(v, a) -> int:
    from .terreno import guardado
    if not guardado.existe(v.id):
        print("ERRO: sem montagem guardada da vitrine, rode mesa terreno")
        return 1
    *montagem, meta = guardado.carregar(v.id)
    print(f"montagem de {meta['quando']}")
    r = conferir(v, montagem, guardada=True) if not a.caixa else do_recorte(v, montagem, tuple(a.caixa))
    return 2 if imprimir(r, a.limite) else 0
