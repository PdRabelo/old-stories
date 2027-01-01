"""Casas parecidas demais (docs/MUNDO_METODO.md, seção 5): compara as construções entre si, sem olho humano.

    python -m mesa repeticao               # todas as construções da vitrine
    python -m mesa repeticao vau           # só as de lugar:vau

Cada obra é rodada e vira três medidas: a planta (as colunas construídas), o relevo do telhado (a altura de cada coluna)
e os materiais. Duas obras são comparadas na orientação em que mais se parecem (girar ou espelhar não disfarça). Só
**avisa**: quem decide é o crítico, com a foto. O que se acha: duas casas de forma igual com o telhado trocado, duas do
mesmo programa com números diferentes, a rua em que todas olham para o mesmo lado, e o lugar em que nenhuma casa sai da caixa
(planta de retângulos e telhado nas quatro direções: `mesa/obra/detalhe.py`, `forma`).
"""

from __future__ import annotations

import math
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

LIMITE = 0.78               # de 0 a 1; acima disto o par é "parecido demais"
CUIDADO = 0.68
OUTRO_TAMANHO = 0.9          # quanto vale parecer só depois de esticar uma para o tamanho da outra
PERTO = 400                 # construções de lugares diferentes só contam se estiverem a menos disto (blocos)
MESMO_LADO = 0.6            # fração das casas de um lugar com a mesma rotação a partir da qual avisa
CAIXA = 0.55                # palpite: as casas aprovadas de caixa ficam entre 0,61 e 0,82 (telhado nas quatro direções); as livres, até 0,50
CASA = 40                   # colunas de telhado a partir das quais a leitura da forma vale (poço e portão não contam)
FORMAS = ("_stairs", "_slab", "_wall", "_fence_gate", "_fence", "_planks", "_trapdoor", "_door", "_button", "_log", "_wood")
SO_ENFEITE = ("vine", "leaves", "flower", "grass", "moss_carpet", "torch", "lantern", "chain", "candle", "potted", "button")


@dataclass
class Forma:
    id: str
    altura: np.ndarray                  # [z, x] blocos acima do piso; 0 = nada construído
    materiais: Counter
    fonte: list[str]
    lugar: str | None = None
    pos: tuple | None = None
    rot: int | None = 0                  # None: obra de lote, escrita para o chão dela
    traco: dict = field(default_factory=dict)      # detalhe.forma: area, cardeal, reta


@dataclass
class Par:
    a: str
    b: str
    nota: float
    planta: float
    telhado: float
    material: float
    codigo: float
    perto: str = ""

    @property
    def porque(self) -> str:
        t = [n for n, x in (("a mesma planta", self.planta), ("o mesmo telhado", self.telhado),
                            ("os mesmos materiais", self.material), ("quase o mesmo código", self.codigo)) if x >= 0.8]
        return ", ".join(t) or "o conjunto"


def _familia(nome: str) -> str:
    n = nome.split(":")[-1]
    for f in FORMAS:
        n = n.removesuffix(f)
    return n.removeprefix("stripped_").removeprefix("mossy_").removeprefix("cracked_").rstrip("s")


def forma_de(id: str, blocos: dict, fonte: str = "", **k) -> Forma:
    """blocos: {(x, y, z): State ou nome}, y = 0 é o piso."""
    alt: dict[tuple[int, int], int] = {}
    mat: Counter = Counter()
    for (x, y, z), s in blocos.items():
        nome = getattr(s, "name", s)
        if nome.endswith("air") or y < 0 or any(p in nome for p in SO_ENFEITE):
            continue
        alt[(x, z)] = max(alt.get((x, z), 0), y + 1)
        mat[_familia(nome)] += 1
    if not alt:
        raise ValueError(f"{id}: nenhum bloco acima do piso")
    xs, zs = [p[0] for p in alt], [p[1] for p in alt]
    h = np.zeros((max(zs) - min(zs) + 1, max(xs) - min(xs) + 1), dtype=np.float64)
    for (x, z), y in alt.items():
        h[z - min(zs), x - min(xs)] = y
    linhas = [ln.strip() for ln in fonte.splitlines()]
    return Forma(id, h, mat, [ln for ln in linhas if ln and not ln.startswith(("#", "import", "from"))], **k)


def _no_centro(h: np.ndarray, lado: int) -> np.ndarray:
    """A obra centrada pelo volume num quadro de `lado`."""
    z, x = np.nonzero(h > 1) if (h > 1).any() else np.nonzero(h)
    out = np.zeros((lado, lado))
    dz, dx = lado // 2 - int(round(z.mean())), lado // 2 - int(round(x.mean()))
    out[dz:dz + h.shape[0], dx:dx + h.shape[1]] = h
    return out


def _escala(h: np.ndarray, forma, topo: float) -> np.ndarray:
    """A mesma obra esticada para outro tamanho (vizinho mais perto)."""
    z = (np.arange(forma[0]) + 0.5) * h.shape[0] // forma[0]
    x = (np.arange(forma[1]) + 0.5) * h.shape[1] // forma[1]
    return h[z.astype(int)][:, x.astype(int)] * topo / h.max()


def _casar(a: np.ndarray, b: np.ndarray, folga: int = 1) -> tuple[float, float]:
    """(planta, telhado) de 0 a 1, com `b` deslocada até `folga` blocos para casar melhor com `a`."""
    lado = 2 * max(*a.shape, *b.shape) + 8
    A, B0 = _no_centro(a, lado), _no_centro(b, lado)
    melhor = (-1.0, 0.0, 0.0)
    for dz in range(-folga, folga + 1):
        for dx in range(-folga, folga + 1):
            B = np.roll(B0, (dz, dx), (0, 1))
            ma, mb = A > 1, B > 1
            if not (ma | mb).any():
                ma, mb = A > 0, B > 0
            uniao = ma | mb
            planta = float((ma & mb).sum() / uniao.sum())
            tel = max(1 - float(np.abs(A - B)[uniao].mean() / max(A.max(), B.max()) * 2), 0.0)
            melhor = max(melhor, (planta + tel, planta, tel))
    return melhor[1:]


def comparar(a: Forma, b: Forma) -> Par:
    melhor = (0.0, 0.0)
    for espelho in (False, True):
        for q in range(4):
            h = np.rot90(b.altura, q)
            h = h[:, ::-1] if espelho else h
            melhor = max(melhor, _casar(a.altura, h), key=sum)
            razao = [x / y for x, y in zip(a.altura.shape, h.shape)]
            # a mesma casa, maior ou menor: as duas medidas crescem quase juntas
            if all(0.6 < r < 1.67 for r in razao) and max(razao) / min(razao) < 1.3:
                pl, te = _casar(a.altura, _escala(h, a.altura.shape, a.altura.max()), 0)
                melhor = max(melhor, (OUTRO_TAMANHO * pl, OUTRO_TAMANHO * te), key=sum)
    planta, tel = melhor
    ks = set(a.materiais) | set(b.materiais)
    pa, pb = (np.array([math.sqrt(f.materiais[k]) for k in ks]) for f in (a, b))
    mat = float((pa * pb).sum() / (np.linalg.norm(pa) * np.linalg.norm(pb)))
    return Par(a.id, b.id, 0.4 * planta + 0.4 * tel + 0.2 * mat, planta, tel, mat, _codigo(a.fonte, b.fonte))


def _codigo(a: list[str], b: list[str]) -> float:
    """Que parte do programa menor está, linha por linha, no maior."""
    if min(len(a), len(b)) < 8:
        return 0.0
    ca, cb = Counter(a), Counter(b)
    return sum((ca & cb).values()) / min(len(a), len(b))


@dataclass
class Relato:
    pares: list[Par] = field(default_factory=list)          # do mais parecido para o menos
    avisos: list[str] = field(default_factory=list)
    pulou: list[str] = field(default_factory=list)
    formas: list[Forma] = field(default_factory=list)

    @property
    def ruins(self) -> list[Par]:
        return [p for p in self.pares if p.nota >= LIMITE or p.codigo >= 0.8]


def formas(v, lugar: str | None = None) -> tuple[list[Forma], list[str]]:
    from . import distritos
    from .obra import construir
    from .obra.detalhe import forma as traco
    out, pulou = [], []
    postas = {m["alvo"].split(":", 1)[1]: m for m in v.marcas
              if m.get("tipo") == "posicao" and m.get("estado") in ("aceita", "feita")}
    for c in v.construcoes.values():
        lg = c.dados.get("lugar")
        arq = distritos.obra(v.pasta, c.id)
        if not arq.exists() or (lugar and lg not in (lugar, f"lugar:{lugar}")):
            continue
        m, p = postas.get(c.id), c.dados.get("posicao")
        pos = tuple(m["pontos"][0]) if m else (p["x"], p["z"]) if p else None
        rot = int((m or c.dados).get("rotacao", 0))
        if m is None and p and not rot:
            rot = None                               # obra de lote, escrita já virada para o chão dela: a rotação não diz nada
        try:
            _, blocos = construir(arq)
            out.append(forma_de(c.id, blocos, arq.read_text(encoding="utf-8"), lugar=lg, pos=pos, rot=rot, traco=traco(blocos)))
        except Exception as e:                       # noqa: BLE001 - uma obra quebrada não esconde as outras
            pulou.append(f"{c.id}: {type(e).__name__}: {str(e)[:120]}")
    return out, pulou


def conferir(fs: list[Forma]) -> Relato:
    r = Relato(formas=fs)
    for i, a in enumerate(fs):
        for b in fs[i + 1:]:
            dist = math.dist(a.pos, b.pos) if a.pos and b.pos else None
            if a.lugar != b.lugar and (dist is None or dist > PERTO):
                continue
            p = comparar(a, b)
            p.perto = f"a {dist:.0f} blocos" if dist is not None else "mesmo lugar"
            r.pares.append(p)
    r.pares.sort(key=lambda p: -max(p.nota, p.codigo if p.codigo >= 0.8 else 0))
    por = {}
    for f in fs:
        if f.lugar:
            por.setdefault(f.lugar, []).append(f)
    for lg, xs in por.items():
        rot, n = Counter(f.rot for f in xs).most_common(1)[0]
        if rot is not None and len(xs) >= 5 and n / len(xs) > MESMO_LADO:
            r.avisos.append(f"{lg}: {n} de {len(xs)} construções com a mesma rotação ({rot}): a rua fica em fila")
        casas = [f for f in xs if f.traco.get("area", 0) >= CASA]
        if len(casas) >= 4 and min(f.traco["cardeal"] for f in casas) > CAIXA:
            r.avisos.append(f"{lg}: nenhuma das {len(casas)} casas sai da caixa (planta de retângulos, telhado nas quatro direções); ao menos uma pede "
                            "outra forma (mesa/obra/forma.py)")
        mats = Counter(f.materiais.most_common(1)[0][0] for f in xs)
        m, n = mats.most_common(1)[0]
        if len(xs) >= 5 and n == len(xs):
            r.avisos.append(f"{lg}: todas as {n} têm '{m}' como material principal")
    return r


def folha(r: Relato, destino: Path, quantos: int = 6) -> Path | None:
    """Os pares mais parecidos lado a lado, vistos de cima (mais claro = mais alto)."""
    from PIL import Image, ImageDraw
    from .terreno.mapa import _fonte
    por = {f.id: f for f in r.formas}
    ps = r.pares[:quantos]
    if not ps:
        return None
    im = Image.new("RGB", (620, 270 * len(ps)), (30, 33, 38))
    d = ImageDraw.Draw(im)
    for i, p in enumerate(ps):
        cor = (240, 110, 90) if p in r.ruins else (235, 200, 110) if p.nota >= CUIDADO else (150, 200, 150)
        d.text((10, 270 * i + 6), f"{p.a} x {p.b}: {p.nota:.2f} ({p.porque})", fill=cor, font=_fonte(14))
        for j, q in enumerate((p.a, p.b)):
            h = por[q].altura
            g = np.where(h > 0, 60 + 190 * h / max(h.max(), 1), 30).astype(np.uint8)
            k = max(1, int(230 / max(h.shape)))
            im.paste(Image.fromarray(g).resize((h.shape[1] * k, h.shape[0] * k), Image.NEAREST).convert("RGB"),
                     (10 + 305 * j, 270 * i + 30))
    destino.parent.mkdir(parents=True, exist_ok=True)
    im.save(destino)
    return destino


def rodar(v, lugar: str | None = None) -> int:
    fs, pulou = formas(v, lugar)
    r = conferir(fs)
    for p in pulou:
        print(f"  pulou {p}")
    print(f"{len(fs)} construção(ões), {len(r.pares)} par(es) comparados")
    for p in r.pares[:8]:
        marca = "PARECIDAS" if p in r.ruins else "cuidado" if p.nota >= CUIDADO else "ok"
        print(f"  {marca:9} {p.nota:.2f}  {p.a} x {p.b} ({p.perto}): planta {p.planta:.2f}, telhado {p.telhado:.2f}, "
              f"material {p.material:.2f}, código {p.codigo:.2f}")
    for g in sorted((g for g in fs if g.traco.get("area", 0) >= CASA), key=lambda g: g.traco["cardeal"]):
        print(f"  forma     {g.id}: {g.traco['cardeal']:.0%} do telhado nas quatro direções, {g.traco['reta']:.0%} do contorno em reta")
    for a in r.avisos:
        print(f"  aviso: {a}")
    f = folha(r, Path(__file__).resolve().parent.parent / "out" / "repeticao" / v.id / f"{lugar or 'todas'}.png")
    if f:
        print(f"  {f}")
    return 1 if r.ruins else 0
