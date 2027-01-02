"""Árvores da vitrine (E3, sessão 2): pincel por espécie, sem árvore vanilla.

Fonte: vegetacao/arvores.yaml. Cada espécie tem um gerador e gera `variantes` templates, cada um nas 4
rotações. O gerador de todas as espécies da Campina é `galhada`: o do carvalho gigante do osw (raízes, galhos,
tufos, copa achatada) em qualquer tamanho, com `flor` e `choro` por cima. Os geradores simples da sessão 2
(`carvalho`, `betula`, `macieira`, `salgueiro`) continuam aqui, mas o usuário achou as árvores deles sem graça. Onde elas nascem:

- `bosques`: contorno, espécies com peso, `espaco` (uma árvore por célula de `espaco` blocos), `densidade`;
- `pomares`: fileiras de uma espécie num retângulo girado (`centro`, `tamanho`, `angulo`, `espaco`);
- `espalhadas`: árvores soltas pelo campo aberto, só nos tipos de chão pedidos;
- `beira_agua`: ao longo das margens (salgueiros), entre `faixa: [min, max]` blocos da água, só nos tipos de
  margem de `margens` (se houver);
- `avulsas`: uma árvore num ponto marcado (a árvore-marco);
- `nenufares`: folhas do tamanho de praças, boiando na água, em que se pisa (gigantes.py).

Regras de todas: não nasce na água nem na encosta de pedra, nem a menos de `longe_da_agua` blocos da água
(salvo beira_agua), nem em praia; o tronco não fica a menos de `distancia` (da espécie) de outro tronco. As
árvores vão ao jogo como peças com `reserve: false`, como as gigantes do osw: o Java só cola o template.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np

from osw.build.template import State, Template
from osw.core.items import Piece
from osw.core.seeds import Rng, seed

from . import gigantes
from .campo import Grade, dentro

RAIZ = 3                 # o tronco desce 3 blocos no chão (encosta não deixa vão)
GERADORES = ("galhada", "gigante", "carvalho", "betula", "macieira", "salgueiro", "salgueiro_gigante", "torta")


def _folha(nome):
    return State.of(nome, distance=1, persistent=True, waterlogged=False)


def _tora(nome, eixo="y"):
    return State.of(nome, axis=eixo)


def _faixa(rng: Rng, v, inteiro=True):
    if isinstance(v, (int, float)):
        return v
    if inteiro:
        return rng.int_between(int(v[0]), int(v[1]))
    return v[0] + (v[1] - v[0]) * rng.random()


class _Arvore:
    """Ajudante de desenho: tronco e galho não são cobertos por folha."""

    def __init__(self, tora: str, folha: str):
        self.t = Template()
        self.tora, self.folha = tora, folha

    def eh_tora(self, x, y, z):
        s = self.t.get(x, y, z)
        return s is not None and s.name.endswith(("_log", "_wood"))

    def tora_em(self, x, y, z, eixo="y"):
        self.t.set(x, y, z, _tora(self.tora, eixo))

    def folha_em(self, x, y, z, nome=None):
        if not self.eh_tora(x, y, z):
            self.t.set(x, y, z, _folha(nome or self.folha))

    def bolha(self, rng: Rng, cx, cy, cz, r: float, ry: float, falha=0.35, nome=None):
        """Bolha de folha (elipsoide) com a beirada falhada."""
        R = int(math.ceil(r))
        RY = int(math.ceil(ry))
        for dx in range(-R, R + 1):
            for dz in range(-R, R + 1):
                for dy in range(-RY, RY + 1):
                    d = math.sqrt((dx / r) ** 2 + (dy / ry) ** 2 + (dz / r) ** 2)
                    if d > 1.0 or (d > 0.7 and rng.chance(falha)):
                        continue
                    self.folha_em(cx + dx, cy + dy, cz + dz, nome)

    def galho(self, x0, y0, z0, ang, comp, sobe):
        """Galho de toras saindo de (x0, y0, z0); devolve a ponta."""
        ca, sa = math.cos(ang), math.sin(ang)
        eixo = "x" if abs(ca) > abs(sa) else "z"
        ponta = (x0, y0, z0)
        for s in range(1, comp + 1):
            x = int(round(x0 + ca * s))
            z = int(round(z0 + sa * s))
            y = int(round(y0 + sobe * s))
            self.tora_em(x, y, z, eixo if sobe < 0.9 else "y")
            ponta = (x, y, z)
        return ponta

    def tronco(self, altura, x=0, z=0, inclina=(0.0, 0.0)):
        for y in range(-RAIZ, altura):
            ix = x + int(round(inclina[0] * max(y, 0)))
            iz = z + int(round(inclina[1] * max(y, 0)))
            self.tora_em(ix, y, iz)
        return (x + int(round(inclina[0] * altura)), z + int(round(inclina[1] * altura)))


def carvalho(sp: dict, rng: Rng) -> Template:
    a = _Arvore(sp["tronco"], sp["folha"])
    H = int(_faixa(rng, sp.get("altura", [6, 10])))
    R = float(_faixa(rng, sp.get("copa", [3.0, 4.5]), False))
    ang = rng.random() * 2 * math.pi
    lean = 0.12 * rng.random()
    tx, tz = a.tronco(H, inclina=(math.cos(ang) * lean, math.sin(ang) * lean))
    # 2 a 4 galhos em alturas diferentes, cada um com um tufo; copa principal no alto
    n = rng.int_between(2, 4)
    a0 = rng.random() * 2 * math.pi
    for i in range(n):
        g = a0 + 2 * math.pi * i / n + (rng.random() - 0.5) * 0.9
        y0 = int(H * (0.45 + 0.35 * rng.random()))
        ponta = a.galho(tx, y0, tz, g, rng.int_between(2, 3), 0.6)
        a.bolha(rng, *ponta, r=R * 0.7, ry=R * 0.5)
    a.bolha(rng, tx, H, tz, r=R, ry=R * 0.62)
    return a.t


def betula(sp: dict, rng: Rng) -> Template:
    a = _Arvore(sp["tronco"], sp["folha"])
    H = int(_faixa(rng, sp.get("altura", [7, 11])))
    R = float(_faixa(rng, sp.get("copa", [2.0, 2.8]), False))
    a.tronco(H)
    base = int(H * 0.45)
    for y in range(base, H + 2):
        f = (y - base) / max(H + 1 - base, 1)
        r = R * (0.75 + 0.45 * math.sin(math.pi * min(f * 1.15, 1.0)))
        if y >= H:
            r = 1.0 if y == H else 0.5
        ri = int(math.ceil(r))
        for dx in range(-ri, ri + 1):
            for dz in range(-ri, ri + 1):
                d = math.hypot(dx, dz) / max(r, 0.5)
                if d <= 1.0 and not (d > 0.75 and rng.chance(0.4)):
                    a.folha_em(dx, y, dz)
    return a.t


def macieira(sp: dict, rng: Rng) -> Template:
    a = _Arvore(sp["tronco"], sp["folha"])
    H = int(_faixa(rng, sp.get("altura", [3, 4])))
    R = float(_faixa(rng, sp.get("copa", [3.0, 3.8]), False))
    a.tronco(H)
    n = rng.int_between(2, 3)
    a0 = rng.random() * 2 * math.pi
    pontas = []
    for i in range(n):
        g = a0 + 2 * math.pi * i / n + (rng.random() - 0.5) * 0.6
        pontas.append(a.galho(0, H - 1, 0, g, 2, 0.8))
    a.bolha(rng, 0, H + 1, 0, r=R, ry=R * 0.5, falha=0.25)
    for p in pontas:
        a.bolha(rng, p[0], p[1] + 1, p[2], r=R * 0.55, ry=1.6, falha=0.3)
    # flor/fruto: uma parte das folhas de fora vira a folha florida
    flor = sp.get("flor")
    if flor:
        frac = float(sp.get("flor_fracao", 0.18))
        for (x, y, z), s in list(a.t.blocks.items()):
            if s.name == sp["folha"] and rng.chance(frac):
                expostas = sum(a.t.get(x + dx, y + dy, z + dz) is None
                               for dx, dy, dz in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, 0, 1), (0, 0, -1)))
                if expostas:
                    a.t.set(x, y, z, _folha(flor))
    return a.t


def salgueiro(sp: dict, rng: Rng) -> Template:
    a = _Arvore(sp["tronco"], sp["folha"])
    H = int(_faixa(rng, sp.get("altura", [5, 7])))
    R = float(_faixa(rng, sp.get("copa", [4.0, 5.0]), False))
    ang = rng.random() * 2 * math.pi
    tx, tz = a.tronco(H, inclina=(math.cos(ang) * 0.18, math.sin(ang) * 0.18))
    for i in range(3):
        g = ang + 2 * math.pi * i / 3 + (rng.random() - 0.5)
        ponta = a.galho(tx, H - 2, tz, g, 2, 0.5)
        a.bolha(rng, *ponta, r=R * 0.6, ry=R * 0.4)
    a.bolha(rng, tx, H, tz, r=R, ry=R * 0.45, falha=0.2)
    # cortina: das folhas de baixo da beirada, fios de folha caindo (o choro), com cipó na ponta
    baixo = {}
    for (x, y, z), s in a.t.blocks.items():
        if s.name == sp["folha"]:
            if (x, z) not in baixo or y < baixo[(x, z)]:
                baixo[(x, z)] = y
    for (x, z), y in baixo.items():
        if math.hypot(x - tx, z - tz) < R * 0.55 or not rng.chance(float(sp.get("choro", 0.55))):
            continue
        comp = rng.int_between(1, max(2, int(H * 0.6)))
        for k in range(1, comp + 1):
            if y - k <= 1:
                break
            a.folha_em(x, y - k, z)
        yv = y - comp - 1
        if yv > 1 and a.t.get(x, yv, z) is None and rng.chance(0.6):
            _cipo_na_ponta(a.t, x, y, z)
    return a.t


def _cipo_na_ponta(t: Template, x, y, z):
    """O cipó pende da última folha do fio que desce de y: o fio pode ter parado antes do comprimento sorteado."""
    while _eh_folha(t.get(x, y - 1, z)):
        y -= 1
    if y - 1 > 1 and t.get(x, y - 1, z) is None:
        t.set(x, y - 1, z, State.of("minecraft:vine", up=True, north=False, south=False, east=False, west=False))


def _eh_folha(s) -> bool:
    return s is not None and s.name.endswith("_leaves")


def gigante(sp: dict, rng: Rng) -> Template:
    from osw.flora import build_tree
    tt = build_tree(sp, rng)
    t = Template()
    ax, ay, az = tt.anchor
    # a âncora do osw é a camada do chão (o tronco nasce no bloco do chão); aqui y = 0 é o primeiro bloco
    # acima do chão, então a camada do chão vira y = -1 (as raízes ficam rentes, não flutuando)
    for (x, y, z), s in tt.template.blocks.items():
        t.blocks[(x - ax, y - ay - 1, z - az)] = s
    return t


def _florir(t: Template, folha: str, flor: str, frac: float, rng: Rng):
    """Uma fração das folhas de fora (com face livre) vira a folha florida."""
    for (x, y, z), st in list(t.blocks.items()):
        if st.name == folha and rng.chance(frac):
            if any(t.get(x + dx, y + dy, z + dz) is None
                   for dx, dy, dz in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, 0, 1), (0, 0, -1))):
                t.set(x, y, z, _folha(flor))


def _chorar(t: Template, folha: str, frac: float, rng: Rng):
    """A cortina do salgueiro: das folhas de baixo da copa, fios de folha caindo, com cipó na ponta."""
    baixo = {}
    for (x, y, z), st in t.blocks.items():
        if st.name == folha and ((x, z) not in baixo or y < baixo[(x, z)]):
            baixo[(x, z)] = y
    for (x, z), y in baixo.items():
        if not rng.chance(frac):
            continue
        comp = rng.int_between(1, max(2, y // 2))
        for k in range(1, comp + 1):
            if y - k <= 3 or t.get(x, y - k, z) is not None:
                break
            t.set(x, y - k, z, _folha(folha))
        yv = y - comp - 1
        if yv > 1 and t.get(x, yv, z) is None and rng.chance(0.6):
            _cipo_na_ponta(t, x, y, z)


def _cortina(t: Template, folha: str, frac: float, rng: Rng):
    """O choro em fio fino (`willow_curtain`), em cachos: de longe a copa é redonda, e por entre os cachos se vê o outro lado. Em folha cheia, o salgueiro
    de beira virava um cubo verde encostado nas casas (crítica cega de 2027-01-01)."""
    from . import plantas as forja
    baixo = {}
    for (x, y, z), st in t.blocks.items():
        if st.name == folha and ((x, z) not in baixo or y < baixo[(x, z)]):
            baixo[(x, z)] = y
    if not baixo:
        return
    cx, cz = (sum(c[k] for c in baixo) / len(baixo) for k in (0, 1))
    R = max(math.hypot(x - cx, z - cz) for x, z in baixo)
    f1, f2 = rng.random() * 6.28, rng.random() * 6.28
    for (x, z), y in sorted(baixo.items()):
        d, ang = math.hypot(x - cx, z - cz) / R, math.atan2(z - cz, x - cx)
        c = 0.5 + 0.5 * math.sin(3.1 * ang + f1) * math.cos(1.9 * ang + f2 + 3 * d)          # 0 entre os cachos, 1 no meio deles
        if not rng.chance(frac * (0.15 + 0.95 * c) if d > 0.5 else 0.06):
            continue
        fim = max(2, round(y - (y - 1) * (0.25 + 0.75 * c) * (0.55 + 0.45 * rng.random())))
        densa = y - int((y - fim) * 0.3 * rng.random())
        for yy in range(y - 1, fim - 1, -1):
            if t.get(x, yy, z) is not None:
                break
            t.set(x, yy, z, _folha(folha) if yy >= densa else State.of(forja.CORTINA, part="single"))
    forja.ligar_colunas(t.blocks)


def galhada(sp: dict, rng: Rng) -> Template:
    """O gerador do carvalho gigante do osw (raízes em aleta, base que alarga, galhos que sobem com tufo na
    ponta, copa achatada) em qualquer tamanho, mais o detalhe da espécie: `flor` (fração `flor_fracao`) e
    `choro` (a cortina do salgueiro)."""
    t = gigante(sp, rng)
    folha = sp["leaves"]
    if sp.get("flor"):
        _florir(t, folha, sp["flor"], float(sp.get("flor_fracao", 0.18)), rng)
    if sp.get("cortina"):
        _cortina(t, folha, float(sp["cortina"]), rng)
    if sp.get("choro"):
        _chorar(t, folha, float(sp["choro"]), rng)
    return t


def _gerar(sp: dict, rng: Rng) -> Template:
    if sp["gerador"] == "torta":
        from .tortas import torta
        return torta(sp, rng)
    return {"carvalho": carvalho, "betula": betula, "macieira": macieira, "salgueiro": salgueiro,
            "gigante": gigante, "galhada": galhada}[sp["gerador"]](sp, rng)


def _girar(t: Template, k: int) -> Template:
    """Gira em volta do tronco (0, *, 0), como Rotation.CLOCKWISE_90: (x, z) -> (-z, x). Não normaliza."""
    from osw.build.template import rotate_state
    for _ in range(k % 4):
        r = Template()
        for (x, y, z), s in t.blocks.items():
            r.blocks[(-z, y, x)] = rotate_state(s)
        t = r
    return t


# ------------------------------------------------------------------ espécies

def especies(veg: dict) -> dict:
    """Espécie -> spec completa (a gigante herda do design/flora do osw pelo campo `base`)."""
    cfg = (veg or {}).get("arvores") or {}
    out = {}
    for k, sp in (cfg.get("especies") or {}).items():
        sp = dict(sp)
        if sp.get("gerador") in ("gigante", "galhada") and sp.get("base"):
            from pathlib import Path
            from osw.flora import load
            base = load(Path(__file__).resolve().parents[2] / "design").get("trees", {}).get(sp["base"], {})
            sp = {**base, **sp}
        out[k] = sp
    return out


def checar(veg: dict) -> list[str]:
    erros = []
    cfg = (veg or {}).get("arvores") or {}
    sps = cfg.get("especies") or {}
    for k, sp in sps.items():
        if sp.get("gerador") not in GERADORES:
            erros.append(f"arvores.yaml: espécie '{k}' com gerador '{sp.get('gerador')}' "
                         f"(use {', '.join(GERADORES)})")
        elif sp["gerador"] == "torta":
            from .tortas import JEITOS
            if sp.get("jeito") not in JEITOS:
                erros.append(f"arvores.yaml: espécie '{k}' com jeito '{sp.get('jeito')}' (use {', '.join(JEITOS)})")
        elif sp["gerador"] in ("galhada", "gigante", "salgueiro_gigante"):
            if not sp.get("base") and not (sp.get("log") and sp.get("leaves")):
                erros.append(f"arvores.yaml: espécie '{k}' sem log/leaves (ou base)")
        elif not (sp.get("tronco") and sp.get("folha")):
            erros.append(f"arvores.yaml: espécie '{k}' sem tronco ou folha")
    for grupo in ("bosques", "pomares", "espalhadas", "beira_agua", "avulsas"):
        for g in cfg.get(grupo) or []:
            usadas = [g["especie"]] if g.get("especie") else [s for s, _ in g.get("especies") or []]
            if not usadas:
                erros.append(f"arvores.yaml: {grupo} '{g.get('id')}' sem espécie")
            for s in usadas:
                if s not in sps:
                    erros.append(f"arvores.yaml: {grupo} '{g.get('id')}' usa '{s}', que não está em especies")
                elif sps[s].get("gerador") == "salgueiro_gigante" and grupo != "avulsas":
                    erros.append(f"arvores.yaml: {grupo} '{g.get('id')}': '{s}' é feito sob medida, só em avulsas")
    for n in cfg.get("nenufares") or []:
        if not n.get("id") or len(n.get("em") or []) != 2:
            erros.append(f"arvores.yaml: nenufares '{n.get('id')}' precisa de id e em: [x, z]")
    return erros


# ------------------------------------------------------------------ plantio

SOBRA = 0.3             # quanto sobra do peso de uma silhueta para cada árvore dela que já passou da cota em volta


def silhueta(sp: dict) -> str:
    """O que faz duas árvores iguais de longe: o gerador, o jeito, a casca, a folha e se ela chora ou floresce. Carvalho e carvalho jovem são a mesma (largura e altura
    iguais, 1,1); a bétula (0,6, casca branca) e o salgueiro (1,5, com cortina) não, embora saiam do mesmo gerador."""
    return ":".join(str(sp.get(k, "")) for k in ("gerador", "jeito", "log", "leaves", "flor")) + (":chora" if sp.get("cortina") or sp.get("choro") else "")


@dataclass
class Plantada:
    x: int                  # local, coluna do tronco
    z: int
    y: int                  # bloco do chão embaixo do tronco
    especie: str
    variante: int           # índice em variantes[especie] (já com a rotação)
    grupo: str


@dataclass
class Arvores:
    plantadas: list = field(default_factory=list)
    variantes: dict = field(default_factory=dict)    # espécie -> [Template] (âncora no tronco, y=0 = 1º bloco acima do chão)
    notas: list = field(default_factory=list)


class _Plantio:
    def __init__(self, chao, sps: dict, semente: int):
        self.c = chao
        self.sps = sps
        self.sem = semente
        tz, tx = chao.y.shape
        self.tz, self.tx = tz, tx
        self.cel = 4
        self.troncos: dict[tuple[int, int], list[tuple[int, int, float]]] = {}
        self.maior = 0.0                 # a maior distância pedida por um tronco já plantado
        self.out = Arvores()
        self.var = {}
        self.pes: dict[tuple[str, int], list] = {}
        self.rente: dict[tuple[int, int, int], str] = {}      # o que as plantas sob medida já ocupam rente à água -> bloco
        praia = chao.tipos.index("praia") if "praia" in chao.tipos else -1
        self.proibido = chao.molhado | chao.ingreme | (chao.tipo == praia)
        if getattr(chao, "sem_arvore", None) is not None:
            self.proibido = self.proibido | chao.sem_arvore

    def variantes(self, sid):
        if sid not in self.var:
            sp = self.sps[sid]
            vs = []
            for i in range(int(sp.get("variantes", 8))):
                t = _gerar(sp, Rng(self.sem, "arvore", sid, i))
                for k in range(4):
                    vs.append(_girar(t, k))
            self.var[sid] = vs
            self.out.variantes[sid] = vs
        return self.var[sid]

    def livre(self, x, z, dist):
        cx, cz = x // self.cel, z // self.cel
        r = int(math.ceil(max(dist, self.maior) / self.cel)) + 1      # o vizinho pode pedir mais espaço do que esta
        for i in range(cx - r, cx + r + 1):
            for j in range(cz - r, cz + r + 1):
                for (ox, oz, od) in self.troncos.get((i, j), ()):
                    if math.hypot(ox - x, oz - z) < max(dist, od):
                        return False
        return True

    def superficie(self, x, z):
        """O primeiro ar da coluna: em cima do chão ou da água."""
        x, z = min(max(int(x), 0), self.tx - 1), min(max(int(z), 0), self.tz - 1)
        return int(max(self.c.y[z, x], self.c.agua[z, x])) + 1

    def leito(self, x, z):
        """O primeiro ar ou a primeira água da coluna: em cima do chão, mesmo que ele esteja no fundo do lago."""
        x, z = min(max(int(x), 0), self.tx - 1), min(max(int(z), 0), self.tz - 1)
        return int(self.c.y[z, x]) + 1

    def sob_medida(self, sid, grupo, x, z, y, t: Template, dist):
        """Uma planta feita para este ponto: um template só dela, sem rotação."""
        nome = f"{sid}_{grupo}"
        self.var[nome] = self.out.variantes[nome] = [t]
        self.out.plantadas.append(Plantada(x, z, y, nome, 0, grupo))
        self.troncos.setdefault((x // self.cel, z // self.cel), []).append((x, z, dist))
        self.maior = max(self.maior, dist)
        for (i, h, j), s in t.blocks.items():
            q = (x + i, y + 1 + h, z + j)
            if 0 <= q[0] < self.tx and 0 <= q[2] < self.tz and 0 <= q[1] - self.c.agua[q[2], q[0]] <= 3:
                self.rente[q] = s.name

    def vizinhas(self, x, z, raio: float, quantas: int) -> list:
        """As árvores já plantadas mais próximas, da mais perto à mais longe (nenúfar não conta)."""
        perto = [(math.hypot(a.x - x, a.z - z), i, a) for i, a in enumerate(self.out.plantadas) if abs(a.x - x) <= raio and abs(a.z - z) <= raio
                 and not a.especie.startswith("nenufar_")]
        return [a for d, _, a in sorted(perto)[:quantas] if d <= raio]

    def sortear(self, especies, x, z, rng: Rng) -> str:
        """Uma espécie pelo peso, sem deixar passar da conta a silhueta que já encheu o lugar: cada árvore a mais do que o peso dela pedia, entre as doze em volta, vale
        `SOBRA`. Sorteio sem memória junta dez iguais por azar, e a mata com seis espécies na ficha lia como uma só (90% num raio de 48, 2027-01-02)."""
        total = sum(float(w) for _, w in especies)
        em_volta = [silhueta(self.sps.get(a.especie) or {"gerador": a.especie}) for a in self.vizinhas(x, z, 48, 12)]          # a feita sob medida tem nome próprio
        cota: dict[str, float] = {}
        for s, w in especies:
            k = silhueta(self.sps[s])
            cota[k] = cota.get(k, 0.0) + float(w) / total * (len(em_volta) + 1)
        return rng.weighted([(s, float(w) * SOBRA ** max(0.0, em_volta.count(k) - cota[k])) for s, w in especies for k in [silhueta(self.sps[s])]])

    def no_ar(self, sid, v, x, z, y) -> int:
        """Quantos blocos de ar ficam debaixo do pé mais solto do molde: o tronco tombado que pousa longe da raiz cai num barranco e fica com a ponta no ar."""
        if (sid, v) not in self.pes:
            tora = {p for p, s in self.variantes(sid)[v].blocks.items() if s.name.endswith(("_log", "_wood"))}
            self.pes[sid, v] = [(i, h, j) for i, h, j in tora if h <= 0 and max(abs(i), abs(j)) > 2
                                and not any((i + a, h - 1, j + b) in tora for a in (-1, 0, 1) for b in (-1, 0, 1))]
        return max((y + h - int(self.c.y[z + j, x + i]) for i, h, j in self.pes[sid, v]), default=0)

    def plantar(self, x, z, sid, grupo, rng: Rng, longe_da_agua=3, faixa_agua=None, tipos_chao=None,
                declive=2):
        x, z = int(x), int(z)
        c = self.c
        if not (48 <= x < self.tx - 48 and 48 <= z < self.tz - 48):     # fora da borda que se mistura
            return False
        if self.proibido[z, x]:
            return False
        d = int(c.dist_agua[z, x])
        if faixa_agua is not None:
            if not (faixa_agua[0] <= d <= faixa_agua[1]):
                return False
        elif d < longe_da_agua:
            return False
        if tipos_chao is not None and c.tipos[int(c.tipo[z, x])] not in tipos_chao:
            return False
        sp = self.sps[sid]
        y0 = c.y[z - 1:z + 2, x - 1:x + 2]
        if int(y0.max() - y0.min()) > declive:
            return False
        dist = float(sp.get("distancia", 3))
        if not self.livre(x, z, dist):
            return False
        vs = self.variantes(sid)
        v = rng.int_between(0, len(vs) - 1)
        usadas = {a.variante for a in self.vizinhas(x, z, 30, 6) if a.especie == sid}
        while v in usadas and len(usadas) < len(vs):                    # o mesmo molde não aparece duas vezes no mesmo olhar
            v = (v + 1) % len(vs)
        y = int(y0.min())
        v = next((k for n in range(len(vs)) for k in [(v + n) % len(vs)] if self.no_ar(sid, k, x, z, y) <= 1), None)
        if v is None:                                                   # não há jeito de virar o molde que assente aqui
            return False
        self.out.plantadas.append(Plantada(x, z, y, sid, v, grupo))
        self.troncos.setdefault((x // self.cel, z // self.cel), []).append((x, z, dist))
        self.maior = max(self.maior, dist)
        return True


def _gigante(p, a, sp, rng):
    """Exatamente ali, com a cortina medida no chão em volta."""
    x, z = a["em"]
    y = int(p.c.y[z, x])
    livre = [(x0 - x, z0 - z, x1 - x, z1 - z, yl - y - 1) for x0, z0, x1, z1, yl in a.get("livre") or []]
    t = gigantes.salgueiro({**sp, **(a.get("ajuste") or {})}, rng, lambda dx, dz: p.superficie(x + dx, z + dz) - y - 1, livre,
                           lambda dx, dz: p.leito(x + dx, z + dz) - y - 1)
    p.sob_medida(a["especie"], a["id"], x, z, y, t, float(sp.get("distancia", 14)))


def _nenufar(p, n) -> bool:
    """A folha cresce onde há água livre: perto do ponto pedido, sem pisar em raiz, em pedra de obra nem em outra folha. Anda uns
    passos e, se for preciso, encolhe um pouco. `fixa: true` na ficha põe exatamente ali."""
    x, z = n["em"]
    if not p.c.tem_agua(x, z):
        p.out.notas.append(f"nenúfar {n['id']}: ({x}, {z}) não é água")
        return False
    if not n.get("fixa"):
        lugar = _agua_livre(p, n)
        if lugar is None:
            p.out.notas.append(f"nenúfar {n['id']}: não há água livre para um raio de {n.get('raio', 7)} perto de ({x}, {z}); ficou de fora")
            return False
        (x, z), raio = lugar
        if [x, z] != list(n["em"]) or raio != n.get("raio", 7):
            p.out.notas.append(f"nenúfar {n['id']}: de {tuple(n['em'])} para ({x}, {z}), raio {raio:g}, para não disputar lugar")
            n = {**n, "em": [x, z], "raio": raio}
    p.sob_medida("nenufar", n["id"], x, z, int(p.c.agua[z, x]), gigantes.nenufar(n, Rng(p.sem, "nenufar", n["id"])), 1.0)
    return True


def _agua_livre(p, n):
    """((x, z), raio) mais perto do que a ficha pede em que a folha inteira cabe, ou None."""
    x0, z0 = n["em"]
    r0 = float(n.get("raio", 7))
    y = int(p.c.agua[z0, x0]) + 1
    graus = n.get("corte")
    k = max(3, int(r0 * 0.7))
    opcoes = sorted((math.hypot(dx, dz) + 3 * e, e, dx, dz) for dx in range(-k, k + 1) for dz in range(-k, k + 1)
                    for e in np.arange(0, r0 * 0.25 + 0.01, 0.5) if math.hypot(dx, dz) <= k)
    formas = {}
    reserva = getattr(p, "obra_na_agua", None)
    if reserva is None and getattr(p.c, "sem_arvore", None) is not None:
        reserva = p.c.sem_arvore.copy()                     # a folga de árvore em volta da obra é de 3; a folha chega a 1 dela
        for eixo in (0, 1):
            reserva &= np.roll(p.c.sem_arvore, 2, eixo) & np.roll(p.c.sem_arvore, -2, eixo)
        p.obra_na_agua = reserva

    def livre(x, z):
        if not (0 <= x < p.tx and 0 <= z < p.tz) or not p.c.tem_agua(x, z) or int(p.c.agua[z, x]) + 1 != y or reserva is not None and reserva[z, x]:
            return False
        if (x, y, z) in p.rente or any(p.rente.get((x, y + h, z), "").endswith(("_log", "_wood", "_planks")) for h in (1, 2)):
            return False
        return not any(p.rente.get((x + i, y, z + j)) == gigantes.forja.FOLHA for i, j in ((1, 0), (-1, 0), (0, 1), (0, -1)))
    ok: dict = {}

    def cabe(q):
        if q not in ok:
            ok[q] = livre(*q)
        return ok[q]
    for _, e, dx, dz in opcoes:
        r = r0 - float(e)
        cel = formas.get(r)
        if cel is None:
            cel = formas[r] = sorted(gigantes.forja.folha_gigante(r, graus), key=lambda c: -(c[0] ** 2 + c[1] ** 2))     # a beirada decide logo
        if all(cabe((x0 + dx + i, z0 + dz + j)) for i, j in cel):
            return (x0 + dx, z0 + dz), r
    return None


def aparar_folhas(arv: Arvores, blocos) -> int:
    """A folha dá lugar à obra que foi escrita para ela: sai a célula onde a obra põe alguma coisa (o ar de um estrado no nível da
    água também) e as vizinhas ganham beirada onde ficou água. `blocos`: {(x, y, z): State} da obra. Devolve quantas células saíram."""
    sairam = 0
    for a in arv.plantadas:
        if not a.especie.startswith("nenufar_"):
            continue
        t = arv.variantes[a.especie][a.variante]
        folha = {(x, z) for (x, y, z), s in t.blocks.items() if y == 0 and s.name == gigantes.forja.FOLHA}
        fica = {(x, z) for x, z in folha if (a.x + x, a.y + 1, a.z + z) not in blocos}
        fica = {(x, z) for x, z in fica if any((x + dx, z + dz) in fica for _, dx, dz in gigantes.forja.VIZ)}
        if fica == folha:
            continue
        for x, z in folha - fica:
            del t.blocks[x, 0, z]
        gigantes.emendar(t, fica, {(x, z) for x, z in folha - fica if any(gigantes.firme(blocos.get((a.x + x, a.y + k, a.z + z))) for k in (1, 0))})          # a tábua rente à água fica um abaixo
        sairam += len(folha - fica)
    return sairam


def refazer_gigantes(chao, arv: Arvores, veg: dict, vitrine_id: str, caixa) -> Arvores:
    """A mesma plantação com os gigantes de dentro da caixa refeitos pela ficha de agora, no chão guardado (rascunho
    do Olho). As árvores sorteadas ficam onde estavam."""
    cfg = (veg or {}).get("arvores") or {}
    p = _Plantio(chao, especies(veg), seed("mesa", vitrine_id, "arvores") & 0x7FFFFFFF)
    x0, z0, x1, z1 = caixa
    perto = [i for i in (cfg.get("avulsas") or []) + (cfg.get("nenufares") or [])
             if x0 - 40 <= i["em"][0] < x1 + 40 and z0 - 40 <= i["em"][1] < z1 + 40]
    for i in perto:
        if "especie" not in i:
            _nenufar(p, i)
        elif p.sps[i["especie"]]["gerador"] == "salgueiro_gigante":
            _gigante(p, i, p.sps[i["especie"]], Rng(p.sem, "avulsa", i["id"]))
    # saem os refeitos e os que a ficha não tem mais
    sob = {n for n in arv.variantes if n.startswith("nenufar_")} | set(p.out.variantes)
    fica = [a for a in arv.plantadas if a.especie not in sob
            or not (x0 - 40 <= a.x < x1 + 40 and z0 - 40 <= a.z < z1 + 40)]
    return Arvores(fica + p.out.plantadas, {**arv.variantes, **p.out.variantes}, p.out.notas)


def plantar(chao, veg: dict, vitrine_id: str) -> Arvores:
    cfg = (veg or {}).get("arvores") or {}
    sps = especies(veg)
    p = _Plantio(chao, sps, seed("mesa", vitrine_id, "arvores") & 0x7FFFFFFF)
    if not sps:
        p.out.notas.append("sem vegetacao/arvores.yaml: nenhuma árvore")
        return p.out
    cont: dict[str, int] = {}

    def conta(g, ok):
        cont[g] = cont.get(g, 0) + int(ok)

    tz, tx = chao.y.shape
    g = Grade.blocos(0, 0, tx, tz)

    # avulsas primeiro (o marco tem prioridade), depois pomares, bosques, beira d'água e espalhadas
    for a in cfg.get("avulsas") or []:
        rng = Rng(p.sem, "avulsa", a["id"])
        x, z = a["em"]
        ok = False
        sp = sps[a["especie"]]
        if sp["gerador"] == "salgueiro_gigante":
            _gigante(p, a, sp, rng)
            conta(a["id"], True)
            continue
        for k in range(40):                     # procura um chão bom perto do ponto
            dx = 0 if k == 0 else rng.int_between(-8, 8)
            dz = 0 if k == 0 else rng.int_between(-8, 8)
            if p.plantar(x + dx, z + dz, a["especie"], a["id"], rng, declive=int(a.get("declive", 3))):
                ok = True
                break
        conta(a["id"], ok)
        if not ok:
            p.out.notas.append(f"avulsa {a['id']}: não achou chão em ({x}, {z})")

    for n in cfg.get("nenufares") or []:
        if _nenufar(p, n):
            conta("nenufares", True)

    for po in cfg.get("pomares") or []:
        rng = Rng(p.sem, "pomar", po["id"])
        cx, cz = po["centro"]
        w, d = po["tamanho"]
        e = float(po.get("espaco", 6))
        ang = math.radians(float(po.get("angulo", 0)))
        ca, sa = math.cos(ang), math.sin(ang)
        for i in range(int(w // e) + 1):
            for j in range(int(d // e) + 1):
                if rng.chance(float(po.get("falhas", 0.08))):
                    continue
                u, v = -w / 2 + i * e, -d / 2 + j * e
                x, z = cx + u * ca - v * sa, cz + u * sa + v * ca
                conta(po["id"], p.plantar(round(x), round(z), po["especie"], po["id"], rng, declive=2))

    def celulas(gr, x0, z0, x1, z1, e):
        """Um ponto por célula, sorteado pela semente do grupo e da célula."""
        for i in range(int(x0 // e), int(x1 // e) + 1):
            for j in range(int(z0 // e), int(z1 // e) + 1):
                rng = Rng(p.sem, gr, i, j)
                yield rng, (i + rng.random()) * e, (j + rng.random()) * e

    for b in cfg.get("bosques") or []:
        pts = np.asarray(b["pontos"], float)
        dentro_b = dentro(g, b["pontos"])
        e = float(b.get("espaco", 7))
        for rng, x, z in celulas("bosque/" + b["id"], *pts.min(0), *pts.max(0), e):
            xi, zi = int(x), int(z)
            if not (0 <= xi < tx and 0 <= zi < tz) or not dentro_b[zi, xi] or not rng.chance(b.get("densidade", 0.7)):
                continue
            sid = p.sortear(b["especies"], xi, zi, rng)
            conta(b["id"], p.plantar(xi, zi, sid, b["id"], rng, longe_da_agua=int(b.get("longe_da_agua", 3))))

    for b in cfg.get("beira_agua") or []:
        e = float(b.get("espaco", 22))
        faixa = tuple(b.get("faixa", [2, 6]))
        x0, z0, x1, z1 = b.get("caixa", [0, 0, tx, tz])
        for rng, x, z in celulas("beira/" + b["id"], x0, z0, x1, z1, e):
            if not rng.chance(b.get("densidade", 0.5)):
                continue
            sid = p.sortear(b["especies"], x, z, rng) if b.get("especies") else b["especie"]
            # anda até 6 vezes procurando a faixa da margem dentro da célula
            for _ in range(6):
                xi, zi = int(x), int(z)
                if 0 <= xi < tx and 0 <= zi < tz and faixa[0] <= chao.dist_agua[zi, xi] <= faixa[1] and                         (not b.get("margens") or chao.margens[int(chao.margem[zi, xi])] in b["margens"]):
                    conta(b["id"], p.plantar(xi, zi, sid, b["id"], rng, faixa_agua=faixa))
                    break
                x += (rng.random() - 0.5) * e
                z += (rng.random() - 0.5) * e

    for b in cfg.get("espalhadas") or []:
        e = float(b.get("espaco", 40))
        x0, z0, x1, z1 = b.get("caixa", [0, 0, tx, tz])
        tipos = b.get("tipos_chao")
        for rng, x, z in celulas("espalhadas/" + b["id"], x0, z0, x1, z1, e):
            if not rng.chance(b.get("densidade", 0.3)):
                continue
            sid = rng.weighted([tuple(s) for s in b["especies"]])
            conta(b["id"], p.plantar(int(x), int(z), sid, b["id"], rng, tipos_chao=tipos,
                                     longe_da_agua=int(b.get("longe_da_agua", 4))))

    por_especie: dict[str, int] = {}
    for a in p.out.plantadas:
        por_especie[a.especie] = por_especie.get(a.especie, 0) + 1
    p.out.notas.insert(0, f"árvores: {len(p.out.plantadas)} ("
                       + ", ".join(f"{n} {s}" for s, n in sorted(por_especie.items())) + "); por grupo: "
                       + ", ".join(f"{g} {n}" for g, n in cont.items()))
    return p.out


# ------------------------------------------------------------------ peças

def pecas(arv: Arvores, origem, vitrine_id: str, data_version: int):
    """Uma peça por árvore; o template é o da variante (repetido entre árvores iguais)."""
    pieces, templates = [], {}
    caminhos = {}
    ox, oz = origem
    for n, a in enumerate(arv.plantadas):
        t = arv.variantes[a.especie][a.variante]
        key = (a.especie, a.variante)
        if key not in caminhos:
            (x0, y0, z0), _ = t.bounds()
            nome = f"mesa/{vitrine_id}/arvores/{a.especie}/{t.content_hash()}"
            templates[nome] = t.to_nbt(data_version)
            caminhos[key] = (nome, (x0, y0, z0), t.size())
        nome, (x0, y0, z0), size = caminhos[key]
        pos = (ox + a.x + x0, a.y + 1 + y0, oz + a.z + z0)
        pieces.append(Piece(id=f"mesa/{vitrine_id}/arvore/{a.grupo}/{n}", template=nome, pos=pos, size=size,
                            reserve=False))
    return pieces, templates


def blocos_no_mundo(arv: Arvores):
    """Gera ((x, y, z) local, State) de todas as árvores (para o olho)."""
    for a in arv.plantadas:
        t = arv.variantes[a.especie][a.variante]
        for (x, y, z), s in t.blocks.items():
            yield (a.x + x, a.y + 1 + y, a.z + z), s
