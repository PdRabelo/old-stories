"""Pedra grande de fantasia: esporão furado, arcada, agulha, patamar em degraus (docs/LUGAR_METODO.md, "O relevo de fantasia").

O relevo é uma altura por coluna, e com ele só sai morro. Aqui a pedra é um corpo no espaço: junta formas por fora (`monte`, `mesa`, `tubo`, `arco`), tira por dentro
(`fura`), e só no fim ganha as camadas da rocha, o áspero e a pele.

    m = Massa(o, (x0, x1), (y0, y1), (z0, z1))
    m.mesa(pontos, y0, y1, talude)          contorno em planta puxado para cima, com a parede inclinada; é o patamar e o paredão
    m.monte(c, raios, torto)                coluna de raio variável por altura: agulha, pilar, cogumelo
    m.arco(a, b, alto, grosso, largo)       ponte de pedra entre dois pés
    m.tubo(pontos, raios)                   costela, raiz de pedra, a crista que liga dois corpos
    m.fura(pontos, raios)                   túnel, olho, gruta, a onda comida por baixo
    m.camadas(forca, passo)                 as prateleiras: cada camada da rocha entra ou sai um pouco
    m.aspero(amplitude, comprimento)        o ruído que tira a cara de sólido geométrico
    m.assentar(pele, topo)                  escreve na obra; devolve {(x, z): y de cima}

Regras que se pagaram caro (1 a 4 vieram das fotos do Wynncraft e do esboço do usuário, 2027-01-02):
  1. **forma grande primeiro**: três ou quatro corpos com silhueta que se lê a 150 blocos; o ruído vem depois e é pequeno (até 2 blocos);
  2. **vazio é forma**: o que faz fantasia é o buraco por onde se vê o outro lado. Pelo menos um vão de 10 blocos ou mais por formação;
  3. **altura desigual**: a mais alta passa da segunda em um terço, e nunca fica no meio;
  4. **duas cores e um acento**: a pedra é a do lugar (`pele`), escura embaixo e clara em cima, com verde só onde a terra segura.
"""

from __future__ import annotations

import math

import numpy as np

from osw.core.noise import fbm3

from .kit import DIRS, Obra, S

LONGE = 99.0


def _junta(a, b, k):
    """União lisa de dois campos: o encontro vira curva, e não vinco."""
    if k <= 0:
        return np.minimum(a, b)
    h = np.clip(0.5 + 0.5 * (b - a) / k, 0, 1)
    return b + (a - b) * h - k * h * (1 - h)


class Massa:
    def __init__(self, o: Obra, xs, ys, zs):
        self.o = o
        self.x0, self.y0, self.z0 = xs[0], ys[0], zs[0]
        self.X, self.Y, self.Z = np.meshgrid(np.arange(xs[0], xs[1] + 1, dtype=float), np.arange(ys[0], ys[1] + 1, dtype=float), np.arange(zs[0], zs[1] + 1, dtype=float), indexing="ij")
        self.d = np.full(self.X.shape, LONGE)
        self.oco = np.full(self.X.shape, LONGE)
        self.sem = o.semente & 0x7FFFFFFF

    # ------------------------------------------------------------ formas

    def _mais(self, d, k):
        self.d = _junta(self.d, d, k)
        return self

    def _contorno(self, pontos):
        """Distância com sinal (negativa dentro) ao polígono em planta."""
        P = np.asarray(pontos, float)
        X, Z = self.X[:, 0, :], self.Z[:, 0, :]
        d, dentro = np.full(X.shape, LONGE), np.zeros(X.shape, bool)
        for (ax, az), (bx, bz) in zip(P, np.roll(P, -1, 0)):
            vx, vz = bx - ax, bz - az
            t = np.clip(((X - ax) * vx + (Z - az) * vz) / max(vx * vx + vz * vz, 1e-9), 0, 1)
            d = np.minimum(d, np.hypot(X - ax - t * vx, Z - az - t * vz))
            cruza = (az > Z) != (bz > Z)
            dentro ^= cruza & (X < (bx - ax) * (Z - az) / (bz - az + 1e-12) + ax)
        return np.where(dentro, -d, d)[:, None, :]

    def mesa(self, pontos, y0, y1, talude: float = 0.2, k: float = 2.0, barriga: float = 0.0):
        """`talude`: quanto a parede abre por bloco que desce. `barriga`: quanto o meio da altura avança (positivo) ou é comido (negativo)."""
        c = self._contorno(pontos)
        u = np.clip((self.Y - y0) / max(y1 - y0, 1), 0, 1)
        lado = c - talude * (y1 - self.Y) - barriga * np.sin(np.pi * u)
        return self._mais(np.maximum(lado * 0.9, np.maximum(self.Y - y1, y0 - self.Y)), k)

    def monte(self, centro, raios, torto=(0.0, 0.0), achata: float = 1.0, k: float = 2.0):
        """centro (x, z); raios [(y, r), ...] de baixo para cima; torto: quanto o topo sai do pé, em x e z; achata: z mais estreito que x."""
        ys, rs = zip(*raios)
        u = np.clip((self.Y - ys[0]) / max(ys[-1] - ys[0], 1), 0, 1) ** 1.3
        r = np.interp(self.Y, ys, rs)
        d = np.hypot(self.X - centro[0] - torto[0] * u, (self.Z - centro[1] - torto[1] * u) / achata) - r
        return self._mais(np.maximum(d * 0.9, np.maximum(self.Y - ys[-1], ys[0] - self.Y)), k)

    def _tubo(self, pontos, raios, alto: float = 1.0):
        d = np.full(self.X.shape, LONGE)
        for (a, b), (ra, rb) in zip(zip(pontos, pontos[1:]), zip(raios, raios[1:])):
            a, b = np.asarray(a, float), np.asarray(b, float)
            v = b - a
            t = np.clip(((self.X - a[0]) * v[0] + (self.Y - a[1]) * v[1] + (self.Z - a[2]) * v[2]) / max(float(v @ v), 1e-9), 0, 1)
            dx, dy, dz = self.X - a[0] - t * v[0], (self.Y - a[1] - t * v[1]) / alto, self.Z - a[2] - t * v[2]
            d = np.minimum(d, np.sqrt(dx * dx + dy * dy + dz * dz) - (ra + (rb - ra) * t))
        return d

    def tubo(self, pontos, raios, alto: float = 1.0, k: float = 2.0):
        return self._mais(self._tubo(pontos, raios, alto), k)

    def arco(self, a, b, alto: float, grosso: float, largo: float = 1.0, pe: float = 1.7, curva: float = 0.55, k: float = 2.5, n: int = 14):
        """Ponte de pedra de `a` a `b` (x, y, z), com o alto a `alto` blocos da linha dos pés; engrossa `pe` vezes nas pontas. curva: 0,5 cheia, 1 em ogiva."""
        pts, rs = [], []
        for m in range(n + 1):
            t = m / n
            sobe = (1 - abs(2 * t - 1) ** (1 / max(curva, 0.1))) ** max(curva, 0.1)
            pts.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t + alto * sobe, a[2] + (b[2] - a[2]) * t))
            rs.append(grosso * (1 + (pe - 1) * abs(2 * t - 1) ** 2.2))
        return self._mais(self._tubo(pts, rs, largo), k)

    def fura(self, pontos, raios, alto: float = 1.0, k: float = 1.5):
        self.oco = _junta(self.oco, self._tubo(pontos, raios, alto), k)
        return self

    def corta(self, pontos, acima):
        """Tira o que passar de `acima` dentro do contorno: o chão plano de um patamar."""
        self.oco = np.minimum(self.oco, np.maximum(self._contorno(pontos), acima + 0.5 - self.Y))
        return self

    # ------------------------------------------------------------ acabamento

    def camadas(self, forca: float = 1.1, passo=(2, 5), inclina: float = 0.05):
        """As prateleiras da rocha: cada camada, de 2 a 5 de espessura, entra ou sai um tanto, e a camada inteira sobe devagar para um lado."""
        alto = int(self.Y.max() - self.y0) + 24
        tab, y, n = np.zeros(alto), 0, 0
        while y < alto:
            e = passo[0] + int(self.o.acaso("camada", n) * (passo[1] - passo[0] + 1))
            tab[y:y + e] = (1 if n % 2 else -1) * (0.45 + 0.55 * self.o.acaso("sai", n))         # uma sai, a outra entra: sorteado puro, a face inteira podia sair lisa
            y, n = y + e, n + 1
        q = self.Y - self.y0 + inclina * (self.X - self.x0) + 1.6 * fbm3(self.X, self.Y * 0, self.Z, self.sem + 5, 22.0, 2)
        onde = np.clip(0.55 + 1.5 * fbm3(self.X, self.Y, self.Z, self.sem + 9, 16.0, 2), 0.1, 1.3)        # a prateleira some e volta ao longo da face
        self.d = self.d - forca * tab[np.clip(q.astype(int), 0, alto - 1)] * onde
        return self

    def aspero(self, amplitude: float = 1.8, comprimento: float = 11.0):
        perto = np.abs(self.d) < 8
        r = fbm3(self.X[perto], self.Y[perto] * 0.8, self.Z[perto], self.sem + 17, comprimento, 3)
        self.d[perto] += 2.2 * amplitude * r
        self.d[perto] += 0.9 * amplitude * fbm3(self.X[perto], self.Y[perto] * 1.3, self.Z[perto], self.sem + 31, max(3.5, comprimento * 0.36), 2)      # o miúdo: sem ele a face canela de cima a baixo
        perto = np.abs(self.oco) < 6
        self.oco[perto] += amplitude * fbm3(self.X[perto], self.Y[perto], self.Z[perto], self.sem + 23, comprimento * 0.7, 2)
        return self

    def cheio(self) -> np.ndarray:
        m = (self.d < 0) & ~(self.oco < 0)
        # nem casca de um bloco nem pedra solta: o que tem menos de dois vizinhos sai, o que tem cinco fecha
        for _ in range(2):
            p = np.pad(m, 1)
            viz = sum(np.roll(p, s, e)[1:-1, 1:-1, 1:-1].astype(int) for e in (0, 1, 2) for s in (1, -1))
            m = np.where(m, viz >= 2, viz >= 5)
        return m & ~(self.oco < -1.0)

    def assentar(self, pele, topo=None, raiz: int = 3, minimo: int = 40, agua: int | None = None) -> dict:
        """Escreve a pedra. pele(x, y, z) -> State da face e do miolo; topo(x, y, z) -> State de onde fica de cara para o céu (None = pele); só é chamado
        onde a planta cabe: a quina do degrau continua pedra, senão a terra da grama aparece de lado. Pedaço solto com menos
        de `minimo` blocos some. Abaixo do chão desce só `raiz` blocos. agua: o y da superfície do rio ou lago em que ela fica; o que se fura abaixo dele enche."""
        o, m = self.o, self.cheio()
        g = np.array([[o.g(int(x), int(z)) for z in self.Z[0, 0]] for x in self.X[:, 0, 0]])
        pe = self.Y <= g[:, None, :]
        m = _ligado(m, pe | (self.Y <= self.y0 + 1), minimo)
        alto = {}
        cima = np.zeros_like(m)
        cima[:, :-1] = m[:, :-1] & ~m[:, 1:]
        cima[:, -1] = m[:, -1]
        pc = np.pad(m, ((1, 1), (0, 0), (1, 1)))
        plano = sum(pc[1 + a:pc.shape[0] - 1 + a, :, 1 + b:pc.shape[2] - 1 + b].astype(int) for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1)))
        oco = self.oco < 0
        px = np.pad(m, 1)
        miolo = px[2:, 1:-1, 1:-1] & px[:-2, 1:-1, 1:-1] & px[1:-1, 2:, 1:-1] & px[1:-1, :-2, 1:-1] & px[1:-1, 1:-1, 2:] & px[1:-1, 1:-1, :-2]
        cru = S("stone")                                                                     # o que não se vê não se sorteia
        for i, k, j in np.argwhere(m & (self.Y > (g - raiz)[:, None, :])).tolist():
            x, y, z = i + self.x0, k + self.y0, j + self.z0
            if y <= g[i, j] and not (k + 1 < m.shape[1] and m[i, k + 1, j]):
                continue
            s = topo(x, y, z) if topo is not None and cima[i, k, j] and plano[i, k, j] == 4 else None
            o.por(x, y, z, s if s is not None else cru if miolo[i, k, j] else pele(x, y, z))
            o.rochedo.add((x, y, z))
            alto[x, z] = max(alto.get((x, z), -999), y)
        for i, k, j in np.argwhere(oco & pe).tolist():                                       # onde o vão passa por dentro do morro que já estava ali
            p = (i + self.x0, k + self.y0, j + self.z0)
            if agua is not None and p[1] <= agua:
                o.por(*p, S("water", level=0))
            else:
                o.ar(*p)
        for i, k, j in np.argwhere(oco & pe).tolist():                                       # e a parede da gruta é pedra: cortada, a terra do morro aparecia em camadas
            x, y, z = i + self.x0, k + self.y0, j + self.z0
            for a, b, c in ((1, 0, 0), (-1, 0, 0), (0, 0, 1), (0, 0, -1), (0, 1, 0), (0, -1, 0)):
                q = (x + a, y + b, z + c)
                if q not in o.b and q[1] <= o.g(q[0], q[2]) and not (q[1] == o.g(q[0], q[2]) and b == 0):
                    o.por(*q, pele(*q))
                    o.rochedo.add(q)
        self.alto = alto
        self.m = m
        return alto

    def chao_de_cima(self):
        """Depois de `assentar`: as colunas passam a ter o topo da pedra como chão (`o.g`), e planta, árvore e trilha assentam nela. Debaixo de arco e beiral o chão
        continua o de baixo."""
        for (x, z), y in self.alto.items():
            b = y
            while self.o.cheio(x, b - 1, z):
                b -= 1
            if b - 1 <= max(self.o.g(x, z), self.y0 + 1):
                self.o.chao[x, z] = max(y, self.o.g(x, z))
        return self


def _ligado(m: np.ndarray, pe: np.ndarray, minimo: int) -> np.ndarray:
    """Só o que chega ao chão; ilha no ar com menos de `minimo` blocos some, e a maior também (pedra não voa aqui)."""
    from collections import deque
    visto = np.zeros_like(m)
    fila = deque(map(tuple, np.argwhere(m & pe).tolist()))
    for p in fila:
        visto[p] = True
    nx, ny, nz = m.shape
    while fila:
        i, k, j = fila.popleft()
        for a, b, c in ((i + 1, k, j), (i - 1, k, j), (i, k + 1, j), (i, k - 1, j), (i, k, j + 1), (i, k, j - 1)):
            if 0 <= a < nx and 0 <= b < ny and 0 <= c < nz and m[a, b, c] and not visto[a, b, c]:
                visto[a, b, c] = True
                fila.append((a, b, c))
    return visto


def pele_de(o: Obra, nome: str, y_mundo: int = 62, distrito: str = "varzea", sem=("calcite", "diorite")):
    """`sem`: o que não entra; o veio claro, que num paredão liso é um risco, numa face quebrada vira bloco branco solto. A rocha do lugar, pelo nome da parede em vegetacao/chao.yaml: as mesmas faixas, na mesma altura do mundo que os paredões e arcos em volta. -> pele(x, y, z)"""
    import yaml
    from pathlib import Path
    raiz = Path(__file__).resolve().parents[2] / "vitrines"
    for arq in [*raiz.glob(f"*/distritos/{distrito}/vegetacao/chao.yaml"), *raiz.glob("*/vegetacao/chao.yaml")]:
        spec = ((yaml.safe_load(arq.read_text(encoding="utf-8")) or {}).get("paredes") or {}).get(nome)
        if spec:
            break
    else:
        raise KeyError(f"parede '{nome}' não existe em vegetacao/chao.yaml")
    faixas = [([(S(b.split(":")[1]), p) for b, p in f["blocos"].items() if b.split(":")[1] not in sem], int(f.get("altura", 4))) for f in spec["faixas"]]
    faixas = [(itens, a) for itens, a in faixas if itens]
    volta = sum(a for _, a in faixas)
    manchas = [(S(b.split(":")[1]), p) for b, p in (spec.get("manchas") or {}).items()]
    frac, ondula, inclina = float(spec.get("manchas_frac", 0.1)), float(spec.get("ondula", 3)), float(spec.get("inclina", 0.0))

    def sorte(itens, k):
        k *= sum(p for _, p in itens)
        for s, p in itens:
            k -= p
            if k <= 0:
                return s
        return itens[-1][0]

    def pele(x, y, z):
        if manchas and o.ruido("mancha", x + 0.9 * y, z - 1.1 * y, 3.0) < frac * 1.6:
            return sorte(manchas, o.acaso("mancha", x // 2, y // 2, z // 2))
        q = (y + y_mundo + ondula * 2 * (o.ruido("faixa", x, z, 24.0) - 0.5) + inclina * x) % volta
        for itens, a in faixas:
            if q < a:
                break
            q -= a
        return sorte(itens, 0.7 * o.ruido("veio", x + 2.3 * y, z + 1.7 * y, 3.4) + 0.3 * o.acaso("veio", x, y, z))
    return pele


def quebrar_face(o: Obra, pele, minimo: int = 6, chave: str = "banca") -> int:
    """Depois da água. A beira dos tanques desce a prumo, e prumo em contorno torto vira cano de órgão: aqui a parede de `minimo` blocos ou mais ganha bancadas curtas,
    de um bloco, em alturas que mudam ao longo dela, e a terra que ficou emparedada vira pedra. Não encosta em água. Devolve quantos blocos pôs."""
    agua = {p for p, s in o.b.items() if s.name == "minecraft:water"}
    vivo = lambda p: o.cheio(*p)
    for p, s in list(o.b.items()):
        if p in o.rochedo and s.name in ("minecraft:grass_block", "minecraft:dirt") and vivo((p[0], p[1] + 1, p[2])):
            o.b[p] = pele(*p)
    novos = {}
    for (x, y, z) in list(o.rochedo):
        for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            f = (x + a, y, z + b)
            if vivo(f) or f in novos or y <= o.g(f[0], f[2]) + 1 or not vivo((x, y, z)):
                continue
            corre = 0
            for d in (1, -1):
                k = y + d
                while corre < minimo and (x, k, z) in o.rochedo and vivo((x, k, z)) and not vivo((x + a, k, z + b)):
                    corre, k = corre + 1, k + d
            if corre < minimo - 1:
                continue
            passo = 4 + int(3 * o.ruido(chave + "passo", x, z, 9.0))
            sobe = int(passo * 2 * o.ruido(chave + "sobe", x, z, 4.5))
            if (y + sobe) % passo > (1 if o.ruido(chave + "grossa", x, z, 3.0) > 0.6 else 0) or o.ruido(chave, x + 1.7 * y, z - 1.3 * y, 3.2) < 0.42:
                continue
            volta = [(f[0] + i, f[1] + j, f[2] + k) for i in (-1, 0, 1) for j in (-1, 0, 1) for k in (-1, 0, 1)]
            if any(q in agua for q in volta) or any((f[0], f[1] + j, f[2]) in agua for j in range(2, 40)):
                continue
            novos[f] = pele(*f)
    for p, s in novos.items():
        if o.b.get(p) is None or o.b[p].name == "minecraft:air":
            o.por(*p, s)
            o.rochedo.add(p)
    return len(novos)


def sem_terra_nua(o: Obra, pele) -> int:
    """No fim de tudo, depois do `rejunte`: a terra que o corte deixou em pé ou servindo de alicerce vira a pedra do lugar. Terra com grama em cima e um lado só é talude, e
    fica. Devolve quantos blocos."""
    from .inspetor import passavel
    TERRA = ("dirt", "grass_block", "coarse_dirt", "rooted_dirt", "podzol", "mud")
    b = {**o.terreno, **o.b}
    curto = lambda p: (s := b.get(p)) is not None and s.name.split(":")[-1] or ""
    vago = lambda p: p[1] > o.g(p[0], p[2]) and (curto(p) in ("", "air") or curto(p) != "water" and passavel(curto(p)))
    muda = []
    for p in list(o.b):
        x, y, z = p
        if curto(p) not in TERRA:
            continue
        nus = [(i, j) for i, j in DIRS.values() if vago((x + i, y, z + j))]
        cima, lados = curto((x, y + 1, z)), [curto((x + i, y, z + j)) for i, j in DIRS.values()]
        pesa = cima not in ("", "air") and cima not in TERRA and not passavel(cima)
        sozinho = len(nus) >= 2 and not any(k in TERRA or k in ("water", "moss_block") for k in lados)
        if nus and (pesa or sozinho or curto((x, y - 1, z)) in TERRA and any(vago((x + i, y - 1, z + j)) for i, j in nus)):
            muda.append(p)
            if curto((x, y - 1, z)) in TERRA and (x, y - 1, z) in o.b:
                muda.append((x, y - 1, z))
    for p in muda:
        cima = curto((p[0], p[1] + 1, p[2]))
        o.por(*p, S("moss_block") if cima in ("", "air") or passavel(cima) else pele(*p))
    return len(set(muda))


def enverdecer(o: Obra, m: Massa, quanto: float = 0.5, chave: str = "verde", raiz: float = 0.5, flor: float = 0.25) -> dict:
    """A vida que se agarra na pedra: moita na quina da prateleira, trepadeira que escorre dela, raiz e musgo no teto do beiral, mato no que é plano. Tudo em manchas
    (ruído largo), com trecho nu entre elas: verde salpicado por igual lê como papel de parede. Rode depois da água e das trilhas."""
    from .kit import papel
    from .natureza import TERRA, mato
    conta = {"moita": 0, "trepadeira": 0, "raiz": 0}
    livre = lambda p: not o.cheio(*p) and p not in o.b and p[1] > o.terreno_y(p[0], p[2]) if hasattr(o, "terreno_y") else not o.cheio(*p) and p not in o.b and (p not in o.terreno or o.terreno[p].name.endswith("air"))
    M = np.pad(m.m, 1)
    dentro = M[1:-1, 1:-1, 1:-1]
    cima, baixo = dentro & ~M[1:-1, 2:, 1:-1], dentro & ~M[1:-1, :-2, 1:-1]
    def onde(i, k, j):
        return i + m.x0, k + m.y0, j + m.z0
    lados = ((1, 0, "west"), (-1, 0, "east"), (0, 1, "north"), (0, -1, "south"))
    for i, k, j in np.argwhere(cima).tolist():
        x, y, z = onde(i, k, j)
        if (x, y, z) not in o.rochedo or not livre((x, y + 1, z)) or y < 2:
            continue
        fora = [(a, b, f) for a, b, f in lados if livre((x + a, y, z + b)) and livre((x + a, y - 1, z + b))]
        n = o.ruido(chave, x + 0.6 * y, z - 0.6 * y, 5.0)
        if not fora or n > quanto:
            continue
        if o.acaso(chave, "moita", x, y, z) < 0.34:
            folha = S("flowering_azalea_leaves" if o.ruido(chave + "flor", x, z, 6.0) < flor else "azalea_leaves" if n < quanto * 0.6 else "oak_leaves", distance=1, persistent=True, waterlogged=False)
            o.por(x, y + 1, z, folha)
            conta["moita"] += 1
            a, b, _ = fora[0]
            if o.acaso(chave, "pende", x, y, z) < 0.5:
                o.por(x + a, y + 1, z + b, folha)
                o.por(x + a, y, z + b, folha) if o.acaso(chave, "mais", x, y, z) < 0.6 else None
        for a, b, f in fora:
            if o.acaso(chave, "vinha", x, y, z, f) < 0.5:
                for q in range(0, 2 + int(5 * o.acaso(chave, "fio", x, z, f))):
                    p = (x + a, y - q, z + b)
                    if not livre(p) or not o.cheio(x, y - q, z) and q and o.b.get((x + a, y - q + 1, z + b)) is None:
                        break
                    o.por(*p, S("vine", **{d: d == f for d in ("north", "south", "east", "west")}, up=False))
                    conta["trepadeira"] += 1
    for i, k, j in np.argwhere(baixo).tolist():
        x, y, z = onde(i, k, j)
        if (x, y, z) not in o.rochedo or not all(livre((x, y - q, z)) for q in (1, 2, 3, 4)):
            continue
        n = o.ruido(chave + "raiz", x + 0.4 * y, z, 3.4)
        if n > raiz or o.acaso(chave, "r", x, y, z) > 0.42:
            continue
        quem = "raiz" if o.ruido(chave + "qual", x, z, 7.0) < 0.5 else "musgo_pendente"
        for q in range(1, 2 + int((1 - n / max(raiz, 0.01)) * 5 * (0.4 + o.acaso(chave, "c", x, z)))):
            if not livre((x, y - q, z)) or not livre((x, y - q - 2, z)):
                break
            o.por(x, y - q, z, papel(quem, part="single", waterlogged=False))
            conta["raiz"] += 1
    conta["mato"] = mato(o, sorted(m.alto), 0.3, chave + "mato")
    return conta


def subida(o: Obra, pontos, largura: float = 2.4, piso=None, pele=None, chave: str = "subida") -> set:
    """A trilha de quem sobe na pedra: `pontos` [(x, y, z), ...], um bloco de altura por vez. Corta o que está por cima, calça por baixo com pedra onde falta."""
    piso = piso or (lambda x, y, z: S(("coarse_dirt", "moss_block", "coarse_dirt", "gravel", "packed_mud")[int(o.ruido(chave, x, z, 2.2) * 4.99)]))
    pele = pele or (lambda x, y, z: S("stone"))
    cel = {}
    for a, b in zip(pontos, pontos[1:]):
        n = max(2, int(math.dist(a, b) * 4))
        for k in range(n + 1):
            t = k / n
            px, py, pz = (a[c] + (b[c] - a[c]) * t for c in range(3))
            r = largura / 2 + 0.5 * (o.ruido(chave + "l", px, pz, 3.0) - 0.5)
            for x in range(math.floor(px - r), math.ceil(px + r) + 1):
                for z in range(math.floor(pz - r), math.ceil(pz + r) + 1):
                    d = math.hypot(x - px, z - pz)
                    if d <= r and d < cel.get((x, z), (99, 0))[0]:
                        cel[x, z] = (d, round(py))
    for (x, z), (_, y) in cel.items():
        for q in range(y + 1, y + 5):
            if o.cheio(x, q, z):
                o.ar(x, q, z)
        for q in range(y - 1, y - 4, -1):
            if o.cheio(x, q, z):
                break
            o.por(x, q, z, pele(x, q, z))
            o.rochedo.add((x, q, z))
        o.por(x, y, z, piso(x, y, z))
        o.rochedo.add((x, y, z))
        o.chao[x, z] = y
    return set(cel)
