"""Como a partitura é escrita: notas em texto (`A4 G4 F4 | E4:2 D4`), acordes por nome (`Gm6/Bb`), desenhos de ostinato por grau e batidas em
grade. Uma `Peca` só guarda eventos (quem, quando, quanto, altura, força); som é com `instrumentos` e `mistura`.

- Nota: `A4` (1 tempo), `A4:2`, `A4:.5`, `-:2` pausa, `*` no fim = acento, `[D3 A3]:3` = juntas, `|` confere a barra do compasso.
- Tempos em tiques inteiros do jogo (20 por segundo): a troca de fase e as vinhetas caem no compasso sem conta quebrada."""
from __future__ import annotations

import itertools
import re
from dataclasses import dataclass, field

import numpy as np

CLASSE = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}
QUALIDADE = {"": (0, 4, 7), "m": (0, 3, 7), "5": (0, 7), "7": (0, 4, 7, 10), "m7": (0, 3, 7, 10), "maj7": (0, 4, 7, 11), "dim": (0, 3, 6),
             "dim7": (0, 3, 6, 9), "m7b5": (0, 3, 6, 10), "m6": (0, 3, 7, 9), "6": (0, 4, 7, 9), "sus4": (0, 5, 7), "7sus4": (0, 5, 7, 10),
             "7b9": (0, 4, 7, 10, 1), "aug": (0, 4, 8), "add9": (0, 4, 7, 2), "madd9": (0, 3, 7, 2), "sus2": (0, 2, 7)}


def altura(nome):
    m = re.fullmatch(r"([A-G])([#b]*)(-?\d)", nome)
    if not m:
        raise ValueError(f"nota '{nome}'")
    return CLASSE[m[1]] + m[2].count("#") - m[2].count("b") + 12 * (int(m[3]) + 1)


@dataclass(frozen=True)
class Acorde:
    nome: str
    raiz: int                                              # classe 0..11
    classes: tuple
    baixo: int

    @staticmethod
    def de(nome):
        m = re.fullmatch(r"([A-G][#b]?)([a-z0-9]*)(?:/([A-G][#b]?))?", nome)
        if not m or m[2] not in QUALIDADE:
            raise ValueError(f"acorde '{nome}'")
        c = lambda s: (CLASSE[s[0]] + s.count("#") - s.count("b")) % 12
        r = c(m[1])
        return Acorde(nome, r, tuple((r + i) % 12 for i in QUALIDADE[m[2]]), c(m[3]) if m[3] else r)

    def grau(self, q):
        """Classe do terceiro ('t') ou do quinto ('q') grau do acorde."""
        alvo = {"t": (3, 4, 5, 2), "q": (7, 6, 8)}[q]
        for a in alvo:
            if (self.raiz + a) % 12 in self.classes:
                return (self.raiz + a) % 12
        return self.raiz


@dataclass
class Evento:
    quem: str
    t: float                                               # em tempos
    dur: float
    midi: float | None
    v: tuple
    camada: str = "base"
    ligada: bool = False
    vindo: int | None = None
    curta: float | None = None
    vozes: int | None = None


def _tempo(s):
    a, _, b = s.partition("/")
    return float(a) / float(b) if b else float(a)


def progressao(texto, tempos=3):
    """'Dm | A/C# | Gm:2 A7' -> [(início, duração, Acorde)]"""
    out, t = [], 0.0
    for barra in texto.split("|"):
        nomes = barra.split()
        fixos = [n.partition(":") for n in nomes]
        livre = [f for f in fixos if not f[2]]
        resto = tempos - sum(float(f[2]) for f in fixos if f[2])
        for nome, _, d in fixos:
            d = float(d) if d else resto / len(livre)
            out.append((t, d, Acorde.de(nome)))
            t += d
    return out


def _precisa(ac, n, sem_baixo):
    """As classes que não podem faltar em `n` vozes: primeiro sai a quinta, depois a nota que o baixo já toca."""
    precisa = set(ac.classes[:4])
    if n < len(precisa) and len(ac.classes) > 3:
        precisa -= {ac.grau("q")}
    if sem_baixo and n < len(precisa):
        precisa -= {ac.baixo}
    return precisa


def _abertura(ac, n, lo, hi, sem_baixo):
    """Todas as disposições de `n` vozes do acorde dentro da faixa."""
    notas = [m for m in range(lo, hi + 1) if m % 12 in ac.classes]
    precisa = _precisa(ac, n, sem_baixo)
    for c in itertools.combinations(notas, n):
        saltos = np.diff(c)
        if len(saltos) and (saltos.max() > 12 or (saltos.min() < 3 and c[0] < 60) or saltos.min() < 2):
            continue
        if len(precisa - {x % 12 for x in c}) > max(0, len(precisa) - n) + 1:
            continue
        yield c


def conduz(acordes, n, lo, hi, antes=None, sem_baixo=True):
    """Condução de vozes: o caminho mais curto entre os acordes, sem quintas nem oitavas paralelas, por programação dinâmica."""
    meio = (lo + hi) / 2
    camadas = [list(_abertura(a, n, lo, hi, sem_baixo)) for a in acordes]
    for a, c in zip(acordes, camadas):
        if not c:
            raise ValueError(f"{a.nome} não cabe em {n} vozes entre {lo} e {hi}")

    def fixo(a, c):
        dobra = len(c) - len({x % 12 for x in c})
        terca = sum(1 for x in c if x % 12 == a.grau("t"))
        falta = len(_precisa(a, n, sem_baixo) - {x % 12 for x in c})
        return 0.35 * abs(np.mean(c) - meio) + 1.2 * dobra + 2.5 * max(0, terca - 1) + 6.0 * falta

    def passo(p, q):
        s = sum(abs(a - b) for a, b in zip(p, q)) + 0.6 * max(abs(a - b) for a, b in zip(p, q))
        for i in range(n):
            for j in range(i + 1, n):
                if p[i] != q[i] and (p[j] - p[i]) % 12 in (0, 7) and (q[j] - q[i]) % 12 == (p[j] - p[i]) % 12 and (q[i] - p[i]) * (q[j] - p[j]) > 0:
                    s += 9
        return s

    custo = [fixo(acordes[0], c) + (passo(antes, c) if antes else 0) for c in camadas[0]]
    volta = []
    for k in range(1, len(acordes)):
        novo, de = [], []
        for c in camadas[k]:
            v = [custo[i] + passo(p, c) for i, p in enumerate(camadas[k - 1])]
            i = int(np.argmin(v))
            novo.append(v[i] + fixo(acordes[k], c))
            de.append(i)
        custo, volta = novo, volta + [de]
    i = int(np.argmin(custo))
    saida = [camadas[-1][i]]
    for k in range(len(volta) - 1, -1, -1):
        i = volta[k][i]
        saida.append(camadas[k][i])
    return saida[::-1]


@dataclass
class Peca:
    nome: str
    tique: float                                           # tiques por tempo
    compassos: float
    tempos: int = 3
    laco: bool = True
    cauda: float = 0.0                                     # segundos a mais (só sem laço)
    secoes: tuple = ()                                     # (nome, compasso inicial)
    lufs: float = -13.0
    eventos: list = field(default_factory=list)
    harmonia: list = field(default_factory=list)           # (t, dur, Acorde): a partitura que o medidor confere

    @property
    def beat(self):
        return self.tique / 20.0

    @property
    def segundos(self):
        return self.compassos * self.tempos * self.beat + (0 if self.laco else self.cauda)

    def _forca(self, v, p):
        """Força no ponto `p` (0 a 1) do trecho: `v` é um número ou uma lista de pontos igualmente espaçados."""
        v = np.atleast_1d(np.asarray(v, float))
        return float(np.interp(p, np.linspace(0, 1, len(v)), v)) if len(v) > 1 else float(v[0])

    def _poe(self, quem, t, d, m, v, **k):
        self.eventos.append(Evento(quem, t, d, m, v if isinstance(v, tuple) else (v,), **k))

    def toca(self, quem, compasso, texto, v=0.6, camada="base", cada=1.0, oitava=0, ligada=True, incha=0.05, passo=1.0, curta=None,
             vozes=None):
        """Uma linha. `compasso` começa em 1; `passo` estica as durações (2 = aumentação); `quem` pode ser uma lista (dobram)."""
        t0 = (compasso - 1) * self.tempos
        lidas, t = [], 0.0
        for tok in re.findall(r"\[[^\]]+\]\S*|\S+", texto):
            if tok == "|":
                if abs((t / self.tempos) - round(t / self.tempos)) > 1e-6:
                    raise ValueError(f"{self.nome} c.{compasso}: barra fora do lugar em '{texto[:50]}' (tempo {t})")
                continue
            ac = tok.endswith("*")
            corpo, _, d = tok.rstrip("*").rpartition(":") if ":" in tok else (tok.rstrip("*"), "", "")
            d = (_tempo(d) if d else cada) * passo
            if corpo != "-":
                lidas.append((t, d, [altura(x) + 12 * oitava for x in corpo.strip("[]").split()], ac))
            t += d
        total = t
        for nome in ([quem] if isinstance(quem, str) else quem):
            ant = None
            for i, (a, d, ms, ac) in enumerate(lidas):
                f0, f1 = self._forca(v, a / total), self._forca(v, min(1, (a + d) / total))
                metro = 0.02 if a % self.tempos < 1e-6 else (-0.02 if a % 1 > 1e-6 else 0)
                e = 0.08 if ac else 0.0
                emenda = ligada and i > 0 and abs(lidas[i - 1][0] + lidas[i - 1][1] - a) < 1e-6
                forma = (f0 + metro + e, f1 + metro + e) if d < 2 * self.tempos / 3 else (f0 + metro + e - incha, (f0 + f1) / 2 + incha * 0.6 + e, f1 - incha)
                for m in ms:
                    self._poe(nome, t0 + a, d, m, tuple(round(float(np.clip(x, 0.05, 1.0)), 3) for x in forma), camada=camada,
                              ligada=emenda, vindo=ant if emenda else None, curta=curta, vozes=vozes)
                ant = ms[-1]
        return total

    def anota(self, compasso, texto):
        """Escreve a harmonia do trecho na partitura (o medidor confere as notas longas contra ela) e a devolve."""
        t0 = (compasso - 1) * self.tempos
        pr = [(t0 + t, d, a) for t, d, a in progressao(texto, self.tempos)]
        self.harmonia += pr
        return pr

    def coral(self, quem, prog, vozes=4, faixa=(50, 69), v=0.45, camada="base", junta=True, incha=0.05, divisi=None, antes=None):
        """Acordes sustentados com condução de vozes. Nota comum entre acordes vizinhos fica presa (`junta`)."""
        disp = conduz([a for _, _, a in prog], vozes, *faixa, antes=antes)
        t0, total = prog[0][0], prog[-1][0] + prog[-1][1] - prog[0][0]
        for k in range(vozes):
            i = 0
            while i < len(prog):
                j = i
                while junta and j + 1 < len(prog) and disp[j + 1][k] == disp[i][k] and prog[j + 1][0] + prog[j + 1][1] - prog[i][0] <= 2 * self.tempos + 1e-6:
                    j += 1
                a, b = prog[i][0], prog[j][0] + prog[j][1]
                f0, f1 = self._forca(v, (a - t0) / total), self._forca(v, (b - t0) / total)
                self._poe(quem if isinstance(quem, str) else quem[k % len(quem)], a, b - a, disp[i][k],
                          (max(0.05, f0 - incha), (f0 + f1) / 2 + incha * 0.6, max(0.05, f1 - incha)), camada=camada, ligada=i > 0, vozes=divisi)
                i = j + 1
        return disp

    def baixo(self, quem, prog, centro=38, v=0.5, camada="base", dura=1.0, ligada=True, oitava=0):
        """A nota do baixo de cada acorde, na oitava mais perto da anterior."""
        ant, t0, total = centro, prog[0][0], prog[-1][0] + prog[-1][1] - prog[0][0]
        for i, (t, d, a) in enumerate(prog):
            m = min((a.baixo + 12 * o for o in range(1, 8)), key=lambda x: abs(x - ant) + 0.8 * abs(x - centro))
            f0, f1 = self._forca(v, (t - t0) / total), self._forca(v, (t + d - t0) / total)
            for nome in ([quem] if isinstance(quem, str) else quem):
                self._poe(nome, t, d * dura, m + 12 * oitava, (f0, f1), camada=camada, ligada=ligada and i > 0)
            ant = m

    def ostinato(self, quem, prog, desenho, passo=0.5, centro=48, v=0.55, camada="base", curta=None, vozes=None, usa_baixo=False):
        """Desenho por grau do acorde que estiver soando. `r` raiz, `t` terça, `q` quinta, `o` oitava, `d` segunda maior, `n` segunda menor,
        `s` sensível, `.` pausa; maiúscula = acento; vírgula = oitava abaixo; apóstrofo = oitava acima."""
        graus = desenho.split()
        t0, fim = prog[0][0], prog[-1][0] + prog[-1][1]
        k, t = 0, t0
        while t < fim - 1e-6:
            g = graus[k % len(graus)]
            if g != ".":
                a = next(ac for (x, d, ac) in reversed(prog) if x <= t + 1e-6)
                raiz_pc = a.baixo if usa_baixo else a.raiz
                raiz = min((raiz_pc + 12 * o for o in range(1, 8)), key=lambda x: abs(x - centro))
                l = g[0].lower()
                if l in "tq":
                    pc = a.grau(l)
                    m = raiz + (pc - raiz) % 12
                else:
                    m = raiz + {"r": 0, "o": 12, "d": 2, "n": 1, "s": -1}[l]
                m += 12 * (g.count("'") - g.count(","))
                f = self._forca(v, (t - t0) / (fim - t0)) + (0.13 if g[0].isupper() else 0.0)
                for nome in ([quem] if isinstance(quem, str) else quem):
                    self._poe(nome, t, passo, m, float(np.clip(f, 0.05, 1)), camada=camada, curta=curta, vozes=vozes)
            k, t = k + 1, t + passo

    def bate(self, quem, compasso, grade, passo=0.5, v=0.6, vezes=1, camada="base", nota=None, curta=None):
        """Percussão em grade: `X` acento, `x` normal, `o` fraco, `.` nada. `nota`: altura (tímpano) ou semitons (tambor)."""
        grade = grade.replace(" ", "").replace("|", "") * vezes
        t0, n = (compasso - 1) * self.tempos, len(grade)
        for i, c in enumerate(grade):
            if c != ".":
                f = self._forca(v, i / n) + {"X": 0.12, "x": 0.0, "o": -0.16}[c]
                self._poe(quem, t0 + i * passo, passo, altura(nota) if isinstance(nota, str) else nota, float(np.clip(f, 0.05, 1)),
                          camada=camada, curta=curta)

    def rufo(self, quem, compasso, tempos, v=(0.2, 0.8), nota=None, passo=0.125, inicio=0.0, camada="base"):
        """Rufo de golpes gravados, um a um, com o crescendo na força de cada golpe."""
        t0, n = (compasso - 1) * self.tempos + inicio, int(round(tempos / passo))
        for i in range(n):
            self._poe(quem, t0 + i * passo, passo, altura(nota) if isinstance(nota, str) else nota,
                      float(np.clip(self._forca(v, i / max(1, n - 1)) - (0.05 if i % 2 else 0), 0.05, 1)), camada=camada)
