"""`mesa percorrer <obra>`: fotografa a obra por dentro, na altura dos olhos, sem abrir o jogo (docs/MESA_PERTO.md).

Quem constrói vê a obra de longe; quem joga vê de dentro. Aqui a câmera vai aonde o jogador vai: duas vistas de cada cômodo (da quina para o meio, e de
volta), a escada de lance em lance, a passarela de ponta a ponta, e cada defeito que as regras de perto acharam. Sai uma folha de contato por dez quadros,
em out/percurso/<obra>/, com o nome que a obra deu ao lugar. Cômodo sem nome aparece como "SEM NOME".
"""

from __future__ import annotations

import math
import os
import pickle
import shutil
from collections import deque
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass
from pathlib import Path

OLHO = 1.62
ALCANCE = 52.0                              # o que se desenha em volta de quem olha: o salão inteiro, e a parede do outro lado dele
TAMANHO = (560, 350)


@dataclass
class Quadro:
    titulo: str
    nota: str
    olho: tuple
    alvo: tuple


def _olhos(p) -> tuple:
    return p[0] + 0.5, p[1] / 2 + OLHO, p[2] + 0.5


def _ve(insp, a, b) -> bool:
    """Nada cheio entre dois pontos."""
    n = max(2, int(4 * math.dist(a, b)))
    for k in range(1, n):
        q = tuple(math.floor(a[i] + (b[i] - a[i]) * k / n) for i in range(3))
        s = insp.b.get(q)
        if s is not None and insp.f.info(s)["opaco"]:
            return False
    return True


def tapadas(insp, vistas: dict) -> list[str]:
    """As câmeras escritas à mão que nascem dentro da obra, ou de cara para a parede: a foto sai preta ou de tábua, e ninguém vê o lugar."""
    ruins = []
    for nome, q in (vistas or {}).items():
        a, b = tuple(map(float, q["olho"])), tuple(map(float, q["alvo"]))
        d = max(1e-6, math.dist(a, b))
        perto = tuple(a[i] + (b[i] - a[i]) * min(1.0, 2.5 / d) for i in range(3))
        cel = tuple(math.floor(c) for c in a)
        s = insp.b.get(cel)
        if s is not None and insp.f.info(s)["volume"] > 0.1 or not _ve(insp, a, perto):
            ruins.append(nome)
    return ruins


def _mirante(insp, ps, outro):
    """A célula de onde mais chão do lugar se vê; a segunda câmera fica longe da primeira e de frente para ela."""
    amostra = ps[::max(1, len(ps) // 60)]
    diag = max(1.0, math.dist((min(p[0] for p in ps), min(p[2] for p in ps)), (max(p[0] for p in ps), max(p[2] for p in ps))))
    melhor, nota = ps[0], -1.0
    for p in ps[::max(1, len(ps) // 70)]:
        o = _olhos(p)
        ve = [q for q in amostra if 2 < math.dist(p, q) and _ve(insp, o, (q[0] + 0.5, q[1] / 2 + 0.5, q[2] + 0.5))]
        longe = sum(math.dist((p[0], p[2]), (q[0], q[2])) for q in ve) / (len(amostra) * diag)        # muito chão, e chão longe: é a quina
        if outro is not None:
            longe *= 0.3 + math.dist((p[0], p[2]), (outro[0], outro[2])) / diag
        if longe > nota:
            melhor, nota = p, longe
    return melhor


def cameras(insp, perto) -> list[Quadro]:
    out = []
    ok = sorted(insp.ok)
    por_lugar: dict = {}
    for p in ok:
        if p in perto.dono:
            por_lugar.setdefault(perto.dono[p], []).append(p)
    for k in sorted(perto.comodos, key=lambda k: (k.classe, -k.area)):
        ps = por_lugar.get(k.id, [])
        if not ps or k.area < (12 if k.classe == "dentro" else 20):
            continue
        v = perto._vida(k)
        cx, cz = sum(p[0] for p in ps) / len(ps) + 0.5, sum(p[2] for p in ps) / len(ps) + 0.5
        a = _mirante(insp, ps, None)
        b = _mirante(insp, ps, a)
        nota = f"{k.area} de chão · {k.conteudo:.1f} peças/10 · {k.tipos} tipos · vazio {k.vazio}"
        for n, p in enumerate((a, b) if k.area >= 20 else (a,)):
            o = _olhos(p)
            ve = [q for q in ps if _ve(insp, o, (q[0] + 0.5, q[1] / 2 + 0.5, q[2] + 0.5))] or ps                    # mira no meio do que se vê dali
            mx, mz = sum(q[0] for q in ve) / len(ve) + 0.5, sum(q[2] for q in ve) / len(ve) + 0.5
            meio = (mx, k.y + 1.0, mz) if math.hypot(mx - o[0], mz - o[2]) > 1 else (mx + 2, k.y + 1.0, mz)
            d = math.hypot(meio[0] - o[0], meio[2] - o[2])
            recuo = min(0.35, d / 4)                                                 # a câmera um pouco para trás, na quina
            o = (o[0] - (meio[0] - o[0]) / d * recuo, o[1], o[2] - (meio[2] - o[2]) / d * recuo)
            out.append(Quadro(f"{v.nome if v else 'SEM NOME'}{' (volta)' if n else ''}", f"y {k.y} · {nota}", o, meio))
    resto = {p for p in ok if p in perto.rampa}                                       # as escadas: de quatro em quatro blocos de altura
    while resto:
        p = resto.pop()
        g, fila = [p], deque([p])
        while fila:
            x, h, z = fila.popleft()
            for q in [(x + dx, h + dh, z + dz) for dx in (-1, 0, 1) for dz in (-1, 0, 1) for dh in (-2, -1, 0, 1, 2)]:
                if q in resto:
                    resto.discard(q)
                    g.append(q)
                    fila.append(q)
        g.sort(key=lambda q: q[1])
        if g[-1][1] - g[0][1] < 5:
            continue
        for h in range(g[0][1], g[-1][1], 9):
            p = min(g, key=lambda q: abs(q[1] - h))
            acima = [q for q in g if 4 <= q[1] - p[1] <= 7 and math.dist((q[0], q[2]), (p[0], p[2])) <= 7]
            if acima:
                q = max(acima, key=lambda q: (_ve(insp, _olhos(p), _olhos(q)), q))
                out.append(Quadro("escada", f"y {p[1] / 2:g}", _olhos(p), (q[0] + 0.5, q[1] / 2 + 0.4, q[2] + 0.5)))
    from .obra.inspetor import DE_PERTO
    vistos: dict = {}
    for a in insp.rel.avisos:                                                         # cada defeito, visto de onde um jogador o vê
        regra = a.chave.split(":")[0]
        if a.grupo not in DE_PERTO or regra in ("vazio", "sem_dono") or not a.onde or vistos.get(regra, 0) >= 4:
            continue
        x, y, z = a.onde[len(a.onde) // 2]
        alvo = (x + 0.5, y + 0.5, z + 0.5)
        perto_ = [p for p in ok if 2.2 <= math.dist(_olhos(p), alvo) <= 9]
        perto_.sort(key=lambda p: (not _ve(insp, _olhos(p), (alvo[0], alvo[1] + 0.6, alvo[2])), abs(math.dist(_olhos(p), alvo) - 4.5), p))
        if perto_:
            vistos[regra] = vistos.get(regra, 0) + 1
            out.append(Quadro(f"DEFEITO {regra}", a.texto[:86], _olhos(perto_[0]), alvo))
    return out


_B = None


def _abrir(arquivo):
    global _B
    with open(arquivo, "rb") as f:
        _B = pickle.load(f)


def _desenhar(q: Quadro):
    from PIL import Image
    from .olho.geometria import Montador
    from .olho.raster import Persp, desenhar
    from .olho.recursos import ENSAIO, Recursos
    global _MONT
    try:
        mont = _MONT
    except NameError:
        mont = _MONT = Montador(Recursos(extra=[ENSAIO]))
    f = [q.alvo[i] - q.olho[i] for i in range(3)]
    n = math.sqrt(sum(v * v for v in f))
    b = {}
    for p, s in _B.items():
        d = [p[i] + 0.5 - q.olho[i] for i in range(3)]
        r = math.sqrt(d[0] ** 2 + d[1] ** 2 + d[2] ** 2)
        if r <= ALCANCE and (r < 3 or sum(d[i] * f[i] for i in range(3)) / (r * n) > 0.25):
            b[p] = s
    img = desenhar(mont.montar(b), Persp(q.olho, q.alvo, 80, TAMANHO), ssaa=1)
    return Image.frombytes("RGB", TAMANHO, img.convert("RGB").tobytes())


def rodar(arquivo: Path, paleta: str | None, pasta: Path, so: str | None = None) -> list[Path]:
    """Constrói, anda, fotografa. so: só os quadros com este texto no título."""
    from .obra import construir
    from .obra.inspetor import Formas, Inspetor
    from .obra.perto import Perto
    from .olho import folha
    from .olho.recursos import ENSAIO, Recursos
    o, _ = construir(arquivo, paleta)
    insp = Inspetor(o, Formas(Recursos(extra=[ENSAIO])))
    insp.caminho()
    perto = Perto(insp)
    perto.rodar()
    qs = [q for q in cameras(insp, perto) if not so or so.lower() in q.titulo.lower()]
    if not qs:
        return []
    cheios = {p for p, s in insp.b.items() if insp.f.info(s)["opaco"]}
    visiveis = {p: s for p, s in insp.b.items() if not all((p[0] + i, p[1] + j, p[2] + k) in cheios for i, j, k in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)))}
    if pasta.exists():
        shutil.rmtree(pasta)
    pasta.mkdir(parents=True)
    guarda = pasta / "blocos.pkl"
    with open(guarda, "wb") as f:
        pickle.dump(visiveis, f)
    with ProcessPoolExecutor(max_workers=min(8, max(1, (os.cpu_count() or 4) - 3)), initializer=_abrir, initargs=(str(guarda),)) as ex:
        imgs = list(ex.map(_desenhar, qs))
    guarda.unlink()
    saidas = []
    for n in range(0, len(qs), 9):
        tira = [folha.rotulo(im, f"{n + k + 1}. {q.titulo}", q.nota) for k, (q, im) in enumerate(zip(qs[n:n + 9], imgs[n:n + 9]))]
        linhas = [folha.lado_a_lado(tira[i:i + 3]) for i in range(0, len(tira), 3)]
        p = pasta / f"percurso_{n // 9 + 1:02d}.png"
        folha.empilha(linhas).save(p)
        saidas.append(p)
    return saidas
