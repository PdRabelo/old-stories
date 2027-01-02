"""As plantas do tamanho de casas da Várzea do Vau (docs/MUNDO_METODO.md, 2.1): o salgueiro gigante e o nenúfar.

As duas são feitas **sob medida para o lugar**: recebem a altura do chão (ou da água) em volta. É isso que deixa a
cortina de folhas acabar a dois palmos do chão em vez de boiar na descida e entrar na terra na subida.

Salgueiro (`gerador: salgueiro_gigante`, em `arvores.yaml`; só em `avulsas`):
  height, crown         altura do tronco até a copa e raio da copa
  trunk                 raio do tronco no pé
  log, log2, leaves     a madeira, a madeira dos veios e a folha (tingida pelo bioma, como a cortina)
  boughs                número de galhos mestres; cada um acaba num tufo com a sua própria cortina
  roots, root_length    raízes em arco: saem do tronco no alto e descem longe, com vão embaixo
  luz                   0 a 15: luzes invisíveis na copa. De dia não se vê; de noite a folha acende (a cortina e as
                        nepentes já brilham sozinhas)
  esporos               flores de esporo escondidas na copa (o pó que cai)
  pendurados, pendura   quantas coisas na ponta de uma corda e [bloco, ...] de onde sair (a árvore dos achados)
  nepentes              nepentes acesas penduradas em corda, à altura de lanterna de rua
  raizes, musgo         0 a 1: a chance de raiz pender debaixo das raízes em arco e de musgo pender dos galhos
  cogumelos             tufos de cogumelo-prateleira no pé do tronco
  veio: corrido         o veio escuro sobe pelos sulcos do tronco (padrão: em manchas)
  bracos                galhos desenhados à mão, para a árvore que é um marco (abaixo)
  flor                  {folhas: {bloco: peso}, para: [x, z], quanto: 0.5, de: -0.3, ate: 1.2}: a florada, em manchas. É um campo só,
                        da copa à ponta dos braços: nasce no lado `de` e cresce no rumo `para` até `quanto` das folhas em `ate`
                        (em raios da copa). Colorir só um braço faz ele parecer outra árvore
  tocos                 [[x, z], [x, z, achado]]: um toco com lanterna no chão e, com o terceiro número (0 a 7), um achado ao pé
Na avulsa: `livre: [[x0, z0, x1, z1, y]]` (local): nada da árvore, fora o tronco e os braços, desce abaixo de y ali.

Braço (`bracos: [{...}]`; x, z contados do tronco e y do 1º ar em cima do chão do tronco):
  linha: [[x, y, z], ...]       por onde ele passa, do tronco à ponta (curva suave pelos pontos)
  grosso: [3.2, 1.2]            raio no tronco e na ponta
  dentes: [[u, x, z, raio]]     raízes que descem do braço (na fração u da linha) até o leito em (x, z), abrindo em
                                raízes menores perto da água. É o que se atravessa por baixo
  tufos: [[u, sobe, raio, alto, lado]]  a copa do braço; `lado` (opcional) empurra o tufo para fora da linha
  cortina: 0.4                  0 a 1: quanto da cortina de folhas cai dele (padrão 1). Menos deixa ver entre os dentes
  nepentes: 4                   nepentes acesas penduradas ao longo dele
  cogumelos: 12                 tufos de cogumelo aceso na casca dos dentes, perto da água
  presos: [[a, b, coisa]]       o que ficou entre os dentes a e b (contados do 0): tronco, porta ou barris
  altar: {dente: 3, para: north, afasta: 3}   um bote em pé encostado no dente, virado para onde se passa: a lanterna no
                                banco, um achado no fundo
  varal: {de: [x, z], ate: [x, z], y: 10, itens: 6}   corda alta reta com achados, do poste no chão a uma corda do braço

Nenúfar (`nenufares:` em `arvores.yaml`):
  {id, em: [x, z], raio, corte: graus, flor: true}   a folha boia no bloco acima da água; pisa-se nela. As nervuras
  e o miolo da flor acendem sozinhos.
"""

from __future__ import annotations

import math

import numpy as np

from osw.build.template import State, Template
from osw.core.seeds import Rng

from . import plantas as forja

FUNDO = 4                                    # quanto tronco e raiz descem no chão


def _folha(nome):
    return State.of(nome, distance=1, persistent=True, waterlogged=False)


def _estado(txt: str) -> State:
    """'minecraft:lantern[hanging=true]' -> State."""
    nome, _, props = txt.partition("[")
    return State.of(nome, **dict(p.split("=") for p in props.rstrip("]").split(",") if p))


def _luz(nivel):
    return State.of("minecraft:light", level=int(nivel), waterlogged=False)


def _pende(nome):
    """Um bloco de uma peça em coluna; `forja.ligar_colunas` acerta a parte no fim."""
    return State.of(nome, part="single", **({"waterlogged": False} if nome in forja.MOLHAM else {}))


def salgueiro(sp: dict, rng: Rng, chao, livre=(), leito=None) -> Template:
    """chao(dx, dz) -> altura do primeiro ar (ou da água) naquela coluna, com 0 = o pé do tronco. y = 0 é o primeiro
    bloco acima do chão do tronco. livre: caixas (x0, z0, x1, z1, y) relativas ao tronco. leito(dx, dz): o mesmo, mas o fundo
    da água; é até lá que raiz e dente descem."""
    leito = leito or chao
    t = Template()
    H, R, T = int(sp.get("height", 30)), float(sp.get("crown", 20)), float(sp.get("trunk", 3))
    tora, veio, folha = sp["log"], sp.get("log2", sp["log"]), sp["leaves"]
    luz = int(sp.get("luz", 0))
    madeira: set = set()

    def piso_livre(x, z):
        return max((y for x0, z0, x1, z1, y in livre if x0 <= x <= x1 and z0 <= z <= z1), default=-99)

    corrido = sp.get("veio") == "corrido"
    flor = sp.get("flor")

    def folha_em(x, y, z):
        if not flor:
            return folha
        px, pz = flor["para"]
        rumo = (x * px + z * pz) / math.hypot(px, pz) / R
        de, ate = flor.get("de", -0.3), flor.get("ate", 1.2)
        quanto = float(flor.get("quanto", 0.5)) * min(max((rumo - de) / (ate - de), 0), 1)
        onda = (math.sin(x * 0.61 + y * 0.35) + math.sin(z * 0.53 - y * 0.41) + math.sin((x + z) * 0.37)) / 6 + 0.5
        if 0.75 * onda + 0.25 * rng.random() >= quanto:               # manchas de uns 4 blocos, de beirada esfarelada
            return folha
        q = rng.random() * sum(flor["folhas"].values())
        for nome, peso in flor["folhas"].items():
            q -= peso
            if q < 0:
                break
        return nome

    def pau(x, y, z, eixo="y", forte=False, no_veio=None):
        if not forte and y < piso_livre(x, z):
            return
        if no_veio is None:
            no_veio = not corrido and (x * 7 + z * 13 + (y // 3) * 5) % 11 < 3
        nome = veio if no_veio else tora
        t.set(x, y, z, State.of(nome, axis=eixo))
        madeira.add((x, y, z))

    def bola(cx, cy, cz, r, eixo="y", forte=False):
        k = int(math.ceil(r))
        for dx in range(-k, k + 1):
            for dy in range(-k, k + 1):
                for dz in range(-k, k + 1):
                    if dx * dx + dy * dy + dz * dz <= r * r + 0.3:
                        pau(round(cx) + dx, round(cy) + dy, round(cz) + dz, eixo, forte)

    # o tronco: torto, em S, com sulcos; afina para cima
    a0 = rng.random() * 2 * math.pi
    entorta = float(sp.get("lean", 0.10)) * H
    fork = int(H * 0.52)

    def eixo_do_tronco(y):
        u = max(y, 0) / H
        return (math.cos(a0) * entorta * math.sin(u * 2.6), math.sin(a0) * entorta * math.sin(u * 2.6 + 0.5) - math.sin(a0) * entorta * 0.479)
    for y in range(-FUNDO, fork + 3):
        ox, oz = eixo_do_tronco(y)
        r = T * (0.62 + 0.38 * math.exp(-max(y, 0) / 4.0)) * (1 - 0.18 * max(y, 0) / H)
        k = int(math.ceil(r)) + 1
        for dx in range(-k, k + 1):
            for dz in range(-k, k + 1):
                ang = math.atan2(dz, dx)
                sulco = 1 + 0.14 * math.sin(5 * ang + y * 0.16 + a0)
                if math.hypot(dx, dz) <= r * sulco + 0.15:
                    pau(round(ox) + dx, y, round(oz) + dz, forte=True, no_veio=(sulco < 0.93) if corrido else None)

    # as raízes: arcos que saem do tronco no alto, passam por cima do vão e entram no chão longe
    nr = int(sp.get("roots", 8))
    comp = sp.get("root_length", [9, 14])
    for i in range(nr):
        a = a0 + 2 * math.pi * i / nr + (rng.random() - 0.5) * 0.5
        L = comp[0] + (comp[1] - comp[0]) * rng.random()
        alto = 3.0 + 3.5 * rng.random()
        torce = (rng.random() - 0.5) * 0.9
        passos = int(L * 2)
        for s in range(passos + 1):
            u = s / passos
            d = T * 0.5 + L * u
            aa = a + torce * u * u
            x, z = math.cos(aa) * d, math.sin(aa) * d
            y = alto * (1 - u ** 1.7) + (chao(round(x), round(z)) - 0.6) * u
            bola(x, y, z, 1.35 - 0.75 * u, "x" if abs(math.cos(aa)) > abs(math.sin(aa)) else "z")
            if u > 0.82:                                   # a ponta enterra
                for yy in range(int(leito(round(x), round(z))) - FUNDO, int(y) + 1):
                    pau(round(x), yy, round(z))

    # os galhos mestres: sobem, arqueiam e acabam num tufo; mais tufos no caminho
    tufos = []
    nb = int(sp.get("boughs", 7))
    for i in range(nb):
        a = a0 + 2 * math.pi * (i + 0.5) / nb + (rng.random() - 0.5) * 0.45
        longe = i % 2                                       # um galho comprido e baixo, um curto e alto: a copa em degraus
        L = R * ((0.66 if longe else 0.40) + 0.16 * rng.random())
        y0 = fork - int((0.5 + rng.random()) * H * (0.13 if longe else 0.05))
        sobe = H * ((0.13 if longe else 0.33) + 0.13 * rng.random())
        torce = (rng.random() - 0.5) * 0.6
        ox, oz = eixo_do_tronco(y0)
        passos = int(L * 2)
        for s in range(passos + 1):
            u = s / passos
            aa = a + torce * u
            x, z = ox + math.cos(aa) * L * u, oz + math.sin(aa) * L * u
            y = y0 + sobe * math.sin(u * 2.1) / math.sin(1.57)
            bola(x, y, z, max(T * 0.52 * (1 - u) ** 0.8, 0.5), "x" if abs(math.cos(aa)) > abs(math.sin(aa)) else "z")
            if s == int(passos * 0.55):
                tufos.append((x, y + 2.0, z, R * 0.26, R * 0.13))
        r = R * ((0.27 if longe else 0.34) + 0.09 * rng.random())
        tufos.append((x, y + 1.0, z, r, r * (0.62 if longe else 0.5)))
    ox, oz = eixo_do_tronco(fork + 2)
    for y in range(fork + 2, H - 1):                         # o miolo que segura o alto
        bola(ox, y, oz, max(T * 0.42 * (1 - (y - fork) / (H - fork)), 0.5))
    tufos.append((ox, H - 1, oz, R * 0.46, R * 0.23))
    for _ in range(3):
        a = rng.random() * 2 * math.pi
        tufos.append((ox + math.cos(a) * R * 0.3, H - 3 - 2 * rng.random(), oz + math.sin(a) * R * 0.3, R * 0.33, R * 0.17))

    bracos = [_Braco(b, t, madeira, tora, veio, chao, Rng(rng.int_between(0, 2 ** 30), "braco", k), luz, leito)
              for k, b in enumerate(sp.get("bracos") or [])]
    for b in bracos:
        b.madeira()
        tufos.extend(b.tufos)

    # a copa: a soma dos tufos, com a beirada comida e a barriga oca (de baixo se vê a madeira)
    baixo: dict = {}
    do_braco: dict = {}
    for cx, cy, cz, r, ry, *dono in tufos:
        k = int(r) + 2
        for dx in range(-k, k + 1):
            for dz in range(-k, k + 1):
                x, z = round(cx) + dx, round(cz) + dz
                onda = 1 + 0.13 * math.sin(x * 0.9 + cy) * math.cos(z * 0.8 + cx)
                q = (dx / (r * onda)) ** 2 + (dz / (r * onda)) ** 2
                if q > 1:
                    continue
                teto = ry * math.sqrt(1 - q)
                piso = -ry * (0.25 + 0.75 * q)               # a beirada desce mais que o meio: guarda-chuva
                for y in range(round(cy + piso), round(cy + teto) + 1):
                    if q > 0.75 and rng.chance(0.28):
                        continue
                    if (x, y, z) not in madeira and y >= piso_livre(x, z):
                        t.set(x, y, z, _folha(folha_em(x, y, z)))
                        if y < baixo.get((x, z), (999, 0))[0]:
                            baixo[(x, z)] = (y, q)
                            do_braco[(x, z)] = dono[0] if dono else None

    # a cortina: fios de folha e depois a cortina da forja, em cachos (com vãos entre eles por onde se vê o tronco). Os cachos de
    # fora descem até perto do chão; os de dentro, um pouco
    f1, f2 = rng.random() * 6.3, rng.random() * 6.3

    def cacho(x, z):
        """0 no vão, 1 no meio do cacho."""
        c = math.sin(x * 0.52 + f1 + 1.6 * math.sin(z * 0.29 + f2)) * math.cos(z * 0.47 + f2 + 1.4 * math.sin(x * 0.25 + f1))
        return min(max(0.5 + 0.85 * c, 0.0), 1.0)
    for (x, z), (y, q) in sorted(baixo.items()):
        d = math.hypot(x - ox, z - oz) / R
        fora = q > 0.55
        braco = do_braco[(x, z)]
        c = cacho(x, z) * (float(braco.d.get("cortina", 1)) if braco else 1)
        if not rng.chance((0.12 + 0.66 * c) if fora and d > 0.55 else 0.42 * c if fora else 0.07):
            continue
        chega = max(chao(x, z), piso_livre(x, z))
        solto = y - chega
        if solto < 3:
            continue
        if fora and d > 0.55:
            fim = chega + 1 + int(solto * (1 - c) ** 0.8 * (0.45 + 0.4 * rng.random())) + int(3 * rng.random())
        else:
            fim = y - 2 - int(min(solto * 0.45, 9) * rng.random())
        fim = max(fim, chega + 1)
        densa = y - int((y - fim) * (0.12 + 0.28 * rng.random()))    # até aqui é folha; daí para baixo, a cortina
        for yy in range(y - 1, int(fim) - 1, -1):
            if (x, yy, z) in madeira:
                break
            t.set(x, yy, z, _folha(folha) if yy >= densa else _pende(forja.CORTINA))

    # a luz de dentro da copa, espalhada: troca uma folha por luz a cada tanto, sempre com folha em volta
    if luz:
        for (x, z), (y, q) in sorted(baixo.items()):
            if (x * 5 + z * 3) % 13 == 0 and (x, y - 1, z) not in t.blocks:
                t.set(x, y - 1, z, _luz(luz))
        topo: dict = {}
        folhagem = {folha, *(flor["folhas"] if flor else ())}
        for (x, y, z), s in t.blocks.items():
            if s.name in folhagem and y > topo.get((x, z), -99):
                topo[(x, z)] = y
        for (x, z), y in sorted(topo.items()):
            if (x * 7 + z * 11) % 29 == 0 and (x, y + 1, z) not in t.blocks:
                t.set(x, y + 1, z, _luz(max(luz - 2, 1)))

        for k in range(10):
            a = a0 + 2 * math.pi * k / 10
            x, z = round(math.cos(a) * (T + 4)), round(math.sin(a) * (T + 4))
            for y in (chao(x, z) + 5, chao(x, z) + 11):
                if (x, y, z) not in t.blocks and y >= piso_livre(x, z):
                    t.set(x, y, z, _luz(max(luz - 4, 1)))

    for b in bracos:
        b.enfeitar()
    for x, z, *achado in sp.get("tocos") or []:
        _toco(t, x, z, chao, *achado)
    _pendurar(t, sp, rng, baixo, chao, piso_livre)
    _vestir(t, sp, rng, madeira, chao, piso_livre, T, bracos)
    forja.ligar_colunas(t.blocks)
    return t


class _Braco:
    """Um galho desenhado à mão (`bracos`): a madeira com veio corrido, os dentes, a copa e o que se pendurou nele."""

    def __init__(self, d, t, paus, tora, veio, chao, rng, luz=0, leito=None):
        self.luz = luz
        self.leito = leito or chao
        self.d, self.t, self.paus, self.chao, self.rng = d, t, paus, chao, rng
        self.tora, self.veio = tora, veio
        self.linha = _curva(np.asarray(d["linha"], float))
        self.pes = []
        self.tufos = [(*(self.em(u) + self._de_lado(u, *lado) + (0, sobe, 0)), r, alto, self)
                      for u, sobe, r, alto, *lado in d.get("tufos") or []]

    def em(self, u):
        i = min(max(u, 0), 1) * (len(self.linha) - 1)
        a = min(int(i), len(self.linha) - 2)
        return self.linha[a] + (self.linha[a + 1] - self.linha[a]) * (i - a)

    def _de_lado(self, u, quanto=0):
        dx, _, dz = self.em(min(u + 0.02, 1)) - self.em(max(u - 0.02, 0))
        n = math.hypot(dx, dz) or 1.0
        return np.array([-dz / n, 0, dx / n]) * quanto

    def _pau(self, pontos, raio):
        """Um tubo pela linha de pontos. O veio escuro corre ao longo dele, em vez de manchar em blocos."""
        giro = self.rng.random() * 6.3
        antes = None
        for i, c in enumerate(pontos):
            v = pontos[min(i + 1, len(pontos) - 1)] - pontos[max(i - 1, 0)]
            eixo = "xyz"[int(np.argmax(np.abs(v)))]
            r = raio(i / (len(pontos) - 1))
            k = int(math.ceil(r))
            m = np.round(c).astype(int)
            if antes is not None and r < 1.5:                      # fino e na diagonal só se tocaria pela quina
                passo = antes.copy()
                for e in np.argsort(-np.abs(v)):
                    passo[e] = m[e]
                    self.t.set(*map(int, passo), State.of(self.tora, axis=eixo))
                    self.paus.add(tuple(map(int, passo)))
            antes = m
            a, b = [e for e in range(3) if "xyz"[e] != eixo]
            for dx in range(-k, k + 1):
                for dy in range(-k, k + 1):
                    for dz in range(-k, k + 1):
                        o = (dx, dy, dz)
                        if dx * dx + dy * dy + dz * dz > r * r + 0.3:
                            continue
                        sulco = r > 0.9 and math.sin(3 * math.atan2(o[a], o[b]) + giro + i * 0.05) > 0.62
                        q = (int(m[0]) + dx, int(m[1]) + dy, int(m[2]) + dz)
                        self.t.set(*q, State.of(self.veio if sulco else self.tora, axis=eixo))
                        self.paus.add(q)

    def madeira(self):
        r0, r1 = self.d.get("grosso", [3.0, 1.2])
        self._pau(self.linha, lambda u: r0 + (r1 - r0) * u ** 0.8)
        for u, x, z, r in self.d.get("dentes") or []:
            alto = self.em(u)
            leito = self.chao(round(x), round(z))
            pe = np.array([x, leito, z], float)
            fora = pe - alto
            fora[1] = 0
            joelho = alto + fora * 0.62 + (0, 0.8, 0)              # sai de lado, faz o ombro e só então desce
            meio = pe + (0, 0.45 * (alto[1] - leito), 0) - fora * 0.08
            fio = _curva(np.array([alto, joelho, meio, pe + (0, 1, 0) + fora * 0.05, pe - (0, FUNDO + 2 + leito - self.leito(round(x), round(z)), 0) + fora * 0.1]))
            i = np.arange(len(fio))[:, None]                       # o fio balança: raiz nenhuma desce a prumo
            fio = fio + np.sin(i * 0.17 + self.rng.random() * 6.3) * np.sin(np.pi * i / len(fio)) * (0.9, 0, -0.7)
            self._pau(fio, lambda q, r=r: r * (1 - 0.95 * q + 0.8 * q * q))
            # perto da água a raiz se abre em escoras, como as do mangue: saem em curva e se afastam até o leito
            a0 = math.atan2(fora[2], fora[0]) + (self.rng.random() - 0.5)
            voltas = 2 + (r > 1.2) + (r > 1.6)
            for k in range(voltas):
                ang = a0 + 6.283 * (k + 0.5 * self.rng.random()) / voltas
                sobe = 4.5 + 4 * self.rng.random()
                sai = min(fio, key=lambda q: abs(q[1] - leito - sobe) + (q[1] > leito + 10) * 99)
                longe = 2.8 + 2.4 * self.rng.random()
                pts = [sai] + [np.array([sai[0] + math.cos(ang) * longe * a, leito + sobe * b, sai[2] + math.sin(ang) * longe * a])
                               for a, b in ((0.5, 0.9), (0.92, 0.55), (1.0, 0.2))]
                pts.append(pts[-1] - (0, FUNDO + 1 + leito - self.leito(round(pts[-1][0]), round(pts[-1][2])), 0))         # entra a prumo na água, sem deitar em cima da folha
                self._pau(_curva(np.array(pts)), lambda q: max(0.95 - 0.5 * q, 0.5))
            self.pes.append((round(x), leito, round(z)))

    # ------------------------------------------------------------ o que fica nele
    def enfeitar(self):
        for a, b, coisa in self.d.get("presos") or []:
            _PRESOS[coisa](self, self.pes[a], self.pes[b])
        if self.d.get("altar"):
            self._altar(**self.d["altar"])
        if self.d.get("varal"):
            self._varal(**self.d["varal"])
        for x, y, z in self.pes:                                  # a mesma luz invisível que o tronco tem no pé
            for alto in (4, 11):
                livres = [(x + dx, y + alto, z + dz) for dx, dz in ((3, 0), (-3, 0), (0, 3), (0, -3), (4, 3), (-4, -3))
                          if (x + dx, y + alto, z + dz) not in self.t.blocks]
                if self.luz and livres:
                    self.t.set(*livres[0], _luz(max(self.luz - 3, 1)))
        n = int(self.d.get("nepentes", 0))
        for k in range(n):
            p = self.em(0.2 + 0.72 * (k + 0.5) / n)
            x, z = round(p[0]), round(p[2])
            y = min(h for a, h, c in self.paus if (a, c) == (x, z) and h > self.chao(x, z) + 8)
            fim = max(self.chao(x, z) + 5, y - 4 - k % 3 * 2)
            if any((x, h, z) in self.t.blocks for h in range(fim, y)):
                continue
            for h in range(fim + 1, y):
                self.t.set(x, h, z, _pende(forja.CORDA))
            self.t.set(x, fim, z, State.of(forja.NEPENTE, face="ceiling", facing="north", look=k % 4))

    def _varal(self, de, ate, y, itens):
        """A corda alta e reta: de um poste no chão até um nó na corda que desce do braço."""
        (x0, z0), (x1, z1) = de, ate
        eixo = "x" if z0 == z1 else "z"
        vao = abs(x1 - x0) + abs(z1 - z0)
        dx, dz = (x1 - x0) // vao, (z1 - z0) // vao
        poste = State.of("minecraft:spruce_log", axis="y")
        for h in range(self.chao(x0, z0) - 3, y + 2):
            self.t.set(x0, h, z0, poste)
        self.t.set(x0, y + 2, z0, State.of("minecraft:lantern", hanging=False, waterlogged=False))
        teto = min((h for a, h, c in self.paus if (a, c) == (x1, z1) and h > y), default=y + 1)
        for h in range(y + 1, teto):
            self.t.set(x1, h, z1, _pende(forja.CORDA))
        self.t.set(x1, y, z1, State.of("minecraft:spruce_fence", waterlogged=False,
                                       **{f: f == {(1, 0): "west", (-1, 0): "east", (0, 1): "north", (0, -1): "south"}[dx, dz]
                                          for f in ("north", "south", "east", "west")}))
        nos = {1 + round((k + 0.5 + 0.5 * (self.rng.random() - 0.5)) * (vao - 2) / itens) for k in range(itens)}
        for k in range(1, vao):
            x, z = x0 + dx * k, z0 + dz * k
            if k not in nos:
                parte = "end_a" if k == 1 else "middle"
                self.t.set(x, y, z, State.of("oldstories:willow_rope_line", axis=eixo, part=parte))
                continue
            self.t.set(x, y, z, State.of("minecraft:spruce_fence", waterlogged=False,
                                         **{f: (f in ("north", "south")) == (eixo == "z") for f in ("north", "south", "east", "west")}))
            fim = max(y - 3 - (k * 5) % 3, self.chao(x, z) + 3)
            for h in range(fim + 1, y):
                self.t.set(x, h, z, _pende(forja.CORDA))
            peca = State.of(forja.ACHADO, face="ceiling", facing="west" if eixo == "z" else "north", look=k % 8)
            if sorted(nos).index(k) % 3 == 1:                      # de noite o fio também mostra o caminho
                peca = State.of("minecraft:lantern", hanging=True, waterlogged=False)
            self.t.set(x, fim, z, peca)

    def _altar(self, dente, para, afasta=3):
        """O casco em pé: 3 de largura, 2 de fundo e 7 de altura, com a proa em cima e a boca virada para `para`."""
        fx, fz = {"north": (0, -1), "south": (0, 1), "west": (-1, 0), "east": (1, 0)}[para]
        lado = {"north": ("west", "east"), "south": ("east", "west"), "west": ("south", "north"), "east": ("north", "south")}[para]
        px, y, pz = self.pes[dente]
        px, pz = px + fx * afasta, pz + fz * afasta

        def por(w, h, d, nome, **p):                               # w: para a direita de quem olha; d: para quem olha
            self.t.set(px - fz * w + fx * d, y + h, pz + fx * w + fz * d, State.of(nome, **p))
        costado = "minecraft:mangrove_planks"
        for d, larga in ((-1, 1), (0, 2), (1, 2), (2, 1)):         # a jangada em que ele está: tábua inteira, sem canto solto
            for w in range(-larga, larga + 1):
                por(w, 0, d, "minecraft:spruce_planks" if (w + d) % 3 else "minecraft:dark_oak_planks")
        for w in (-1, 0, 1):
            for h in range(1, 6):
                por(w, h, 0, "minecraft:dark_oak_planks")
        for h in range(1, 5):
            for w in (-1, 1):
                por(w, h, 1, costado)
        for w, vira in ((-1, lado[1]), (1, lado[0])):              # a proa fecha em dois degraus
            por(w, 5, 1, "minecraft:mangrove_stairs", facing=vira, half="bottom", shape="straight", waterlogged=False)
            por(w, 6, 0, "minecraft:dark_oak_stairs", facing=vira, half="bottom", shape="straight", waterlogged=False)
        por(0, 6, 0, "minecraft:dark_oak_planks")
        por(0, 6, 1, costado)
        por(0, 7, 0, "minecraft:dark_oak_slab", type="bottom", waterlogged=False)
        por(0, 5, 1, "minecraft:air")
        por(0, 4, 1, "minecraft:spruce_slab", type="bottom", waterlogged=False)   # o banco do bote: a lanterna encosta nele
        por(0, 3, 1, "minecraft:lantern", hanging=True, waterlogged=False)
        por(0, 2, 1, "minecraft:air")
        por(0, 1, 1, forja.ACHADO, face="floor", facing=para, look=2)
        por(-1, 1, 2, "minecraft:potted_blue_orchid")
        por(1, 1, 2, "minecraft:candle", candles=3, lit=True, waterlogged=False)

    def _boia(self, x, y, z, s, teima=False):
        if teima or (x, y, z) not in self.t.blocks:
            self.t.set(x, y, z, s)


def _curva(pts, passo=0.4):
    """Catmull-Rom pelos pontos, com um ponto a cada `passo` blocos."""
    p = np.vstack([2 * pts[0] - pts[1], pts, 2 * pts[-1] - pts[-2]])
    out = []
    for a, b, c, d in zip(p, p[1:], p[2:], p[3:]):
        u = np.linspace(0, 1, max(int(np.linalg.norm(c - b) / passo), 1), endpoint=False)[:, None]
        out.append(0.5 * (2 * b + (c - a) * u + (2 * a - 5 * b + 4 * c - d) * u ** 2 + (3 * b - a - 3 * c + d) * u ** 3))
    return np.vstack([*out, pts[-1:]])


def _toco(t, x, z, chao, achado=None):
    """Um toco com a lanterna em cima: a luz baixa que diz onde chegar. O achado fica no chão, ao lado."""
    y = chao(x, z)
    if (x, y, z) in t.blocks or (x, y + 1, z) in t.blocks:
        raise ValueError(f"toco em ({x}, {z}) cai em cima da árvore")
    t.set(x, y, z, State.of("minecraft:spruce_log", axis="y"))
    t.set(x, y + 1, z, State.of("minecraft:lantern", hanging=False, waterlogged=False))
    if achado is not None:
        for dx, dz, lado in ((0, 1, "south"), (-1, 0, "west"), (0, -1, "north"), (1, 0, "east")):
            if chao(x + dx, z + dz) == y and (x + dx, y, z + dz) not in t.blocks:
                t.set(x + dx, y, z + dz, State.of(forja.ACHADO, face="floor", facing=lado, look=int(achado)))
                break


def _entre(a, b):
    """As colunas de a até b (sem as pontas), o rumo principal ('x' ou 'z') e o nível da água entre elas."""
    n = max(abs(b[0] - a[0]), abs(b[2] - a[2]))
    cols = [(round(a[0] + (b[0] - a[0]) * k / n), round(a[2] + (b[2] - a[2]) * k / n)) for k in range(n + 1)]
    return cols, "x" if abs(b[0] - a[0]) >= abs(b[2] - a[2]) else "z", min(a[1], b[1])


def _tronco_preso(br, a, b):
    """Um tronco de cheia atravessado, meio afundado, com musgo por cima e um galho quebrado."""
    cols, eixo, y = _entre(a, b)
    for k, (x, z) in enumerate(cols):
        h = y - 1 + round(2.2 * k / len(cols))
        for dy in (0, 1):
            br._boia(x, h + dy, z, State.of("minecraft:spruce_wood" if (k + dy) % 7 == 3 else "minecraft:oak_wood", axis=eixo))
        if k % 3:
            br._boia(x, h + 2, z, State.of("minecraft:moss_carpet"))
    x, z = cols[len(cols) // 2]
    for dy in range(2, 5):
        br._boia(x, y + dy, z, State.of("minecraft:spruce_fence", north=False, south=False, east=False, west=False, waterlogged=False),
                 teima=True)


def _porta_presa(br, a, b):
    """Uma porta inteira, em pé, presa no meio do entulho."""
    cols, eixo, y = _entre(a, b)
    _tronco_preso(br, a, b)
    x, z = cols[len(cols) * 2 // 3]
    chao = max((h for (i, h, j) in br.t.blocks if (i, j) == (x, z) and h <= y + 3), default=y)
    if br.t.blocks[(x, chao, z)].name == "minecraft:moss_carpet":
        br.t.set(x, chao, z, State.of("minecraft:oak_planks"))
    for dy, metade in ((1, "lower"), (2, "upper")):
        br._boia(x, chao + dy, z, State.of("minecraft:spruce_door", half=metade, facing="south" if eixo == "x" else "west", hinge="left",
                                           open=False, powered=False), teima=True)


def _barris_presos(br, a, b):
    cols, eixo, y = _entre(a, b)
    lx, lz = (0, 1) if eixo == "x" else (1, 0)
    outro = "x" if eixo == "z" else "z"
    for k, (x, z) in enumerate(cols):
        br._boia(x, y - 1, z, State.of("minecraft:spruce_wood", axis=eixo))
        if k % 2:
            br._boia(x + lx, y - 1, z + lz, State.of("minecraft:oak_wood", axis=outro))
    x, z = cols[len(cols) // 2]
    vira = "east" if eixo == "x" else "south"
    br._boia(x, y, z, State.of("minecraft:barrel", facing=vira, open=False), teima=True)
    x, z = cols[len(cols) // 2 - 2]
    br._boia(x, y, z, State.of("minecraft:barrel", facing="up", open=True), teima=True)


_PRESOS = {"tronco": _tronco_preso, "porta": _porta_presa, "barris": _barris_presos}


def _vestir(t, sp, rng, madeira, chao, piso_livre, T, bracos=()):
    """O que cresce na madeira: raiz pendendo dos arcos, musgo dos galhos e cogumelo no pé do tronco."""
    raizes, musgo = float(sp.get("raizes", 0)), float(sp.get("musgo", 0))
    for x, y, z in sorted(madeira):
        if (x, y - 1, z) in t.blocks:
            continue
        vao = y - 1 - max(chao(x, z), piso_livre(x, z))              # blocos de ar embaixo, tirando o de cima do chão
        arco = y <= chao(x, z) + 7
        if vao < 2 or not rng.chance(raizes if arco else musgo):
            continue
        for k in range(min(rng.int_between(1, 3), vao)):
            if (x, y - 1 - k, z) in t.blocks:
                break
            t.set(x, y - 1 - k, z, _pende(forja.RAIZ if arco else forja.MUSGO))
    lados = {"east": (1, 0), "west": (-1, 0), "south": (0, 1), "north": (0, -1)}
    pes = [(int(sp.get("cogumelos", 0)), [(0, 0)], T + 2.5)]
    pes += [(int(b.d.get("cogumelos", 0)), [(x, z) for x, _, z in b.pes], 3.5) for b in bracos]
    for quantos, centros, raio in pes:
        casca = [(x + dx, y, z + dz, f) for x, y, z in sorted(madeira) for f, (dx, dz) in lados.items()
                 if chao(x, z) + 1 <= y <= chao(x, z) + 7 and any(math.hypot(x - a, z - b) <= raio for a, b in centros)
                 and (x + dx, y, z + dz) not in t.blocks and y > chao(x + dx, z + dz)
                 and t.blocks[x, y, z].name.endswith(("_wood", "_log"))]      # a madeira que virou corda não segura nada
        for _ in range(quantos if casca else 0):
            cx, cy, cz, cf = casca[rng.int_between(0, len(casca) - 1)]
            for x, y, z, f in casca:                                 # o tufo: uns poucos, em degraus, do mesmo lado
                if f == cf and abs(x - cx) + abs(z - cz) <= 1 and abs(y - cy) <= 1 and (x + y + z - cx - cy - cz) % 2 == 0 \
                        and (x, y, z) not in t.blocks:
                    t.set(x, y, z, State.of(forja.COGUMELO, face="wall", facing=f, look=rng.int_between(0, 3)))


def _pendurar(t, sp, rng, baixo, chao, piso_livre):
    """As flores de esporo, os achados e as nepentes: precisam de um bloco firme em cima, então o ponto da copa vira musgo."""
    pontos = [(x, z, y) for (x, z), (y, q) in sorted(baixo.items())
              if (x, y - 1, z) not in t.blocks and y - max(chao(x, z), piso_livre(x, z)) >= 7]
    if not pontos:
        return
    usados: list = []

    def sorteia(folga):
        for _ in range(60):
            x, z, y = pontos[rng.int_between(0, len(pontos) - 1)]
            if all(math.hypot(x - a, z - b) >= folga for a, b in usados):
                usados.append((x, z))
                return x, z, y
        return None
    for _ in range(int(sp.get("esporos", 0))):
        if (p := sorteia(5)):
            x, z, y = p
            t.set(x, y, z, State.of("minecraft:moss_block"))
            t.set(x, y - 1, z, State.of("minecraft:spore_blossom"))

    def na_corda(folga, coisa, altura):
        """Pendura `coisa` numa corda; altura(chega, y) diz em que bloco ela fica."""
        if not (p := sorteia(folga)):
            return
        x, z, y = p
        fim = min(altura(max(chao(x, z), piso_livre(x, z)), y), y - 3)
        t.set(x, y, z, State.of("minecraft:moss_block"))
        for yy in range(y - 1, fim, -1):
            t.set(x, yy, z, _pende(forja.CORDA))
        t.set(x, fim, z, coisa)
    lado = lambda: forja.LADOS[rng.int_between(0, 3)]
    for n in range(int(sp.get("nepentes", 0))):
        na_corda(5, State.of(forja.NEPENTE, face="ceiling", facing=lado(), look=n % 3), lambda chega, y: chega + rng.int_between(4, 8))
    coisas = sp.get("pendura") or [f"{forja.ACHADO}[look={k}]" for k in range(8)]
    for n in range(int(sp.get("pendurados", 0))):
        s = _estado(coisas[n % len(coisas)])
        if s.name in (forja.ACHADO, forja.NEPENTE):
            s = s.with_(face="ceiling", facing=lado())
        na_corda(2.2, s, lambda chega, y: max(chega + 3 + int(5 * rng.random()), y - 3 - int((y - chega) * 0.75 * rng.random())))


def nenufar(it: dict, rng: Rng) -> Template:
    """A folha boia em y = 0 (o primeiro ar acima da água)."""
    t = Template()
    r = float(it.get("raio", 7))
    graus = float(it.get("corte", 360 * rng.random()))
    corte = math.radians(graus)
    for (x, z), s in forja.folha_gigante(r, graus).items():
        t.set(x, 0, z, s)
    if it.get("flor"):
        a = corte + math.pi * (0.8 + 0.4 * rng.random())
        _flor(t, round(math.cos(a) * r * 0.45), round(math.sin(a) * r * 0.45))
    if it.get("vida"):
        _vida_da_folha(t, it, r, rng)
    return t


# o que nasce no lodo que a folha junta: peso de cada coisa
CANTEIRO = {"oldstories:marsh_tussock": 5, "minecraft:fern": 5, "minecraft:moss_carpet": 4, "oldstories:giant_fiddlehead": 2, "minecraft:pink_petals": 2,
            "minecraft:short_grass": 2, "minecraft:azalea": 1, "minecraft:lily_of_the_valley": 1}


def _vida_da_folha(t: Template, it: dict, r: float, rng: Rng):
    """Folha velha não é chão liso: bicho rói, lodo se junta e vira canteiro, tronco encalha. Cada mancha tira células da folha, e a beirada
    enrola em volta dela.

    vida: {canteiros: n, ilhotas: n, rombos: n, troncos: n}     quantas manchas de cada uma
        canteiro  lodo e musgo no nível da folha, com samambaia e capim de brejo: pisa-se nele
        ilhota    o mesmo com um arbusto de raiz à mostra no meio, até 3 blocos de altura: é o que dá silhueta
        rombo     o que o bicho roeu, quase sempre na beirada: água à vista, com junco, flor d'água e pétala
        tronco    um pau que a cheia trouxe e ficou por cima, com musgo e cogumelo
    passo: [[x, z], ...]     a linha por onde se anda (coordenada da vitrine): nada a menos de 2 blocos dela, e rombo a menos de 3
    """
    cx, cz = it["em"]
    linha = [(x - cx, z - cz) for x, z in it.get("passo") or []]

    def da_linha(x, z):
        d = 99.0
        for (ax, az), (bx, bz) in zip(linha, linha[1:]):
            dx, dz = bx - ax, bz - az
            k = max(0.0, min(1.0, ((x - ax) * dx + (z - az) * dz) / ((dx * dx + dz * dz) or 1)))
            d = min(d, math.hypot(x - ax - k * dx, z - az - k * dz))
        return d
    flor = {(x, z) for (x, y, z) in t.blocks if y == 1}
    folha = {(x, z) for (x, y, z), s in t.blocks.items() if y == 0 and s.name == forja.FOLHA}
    livre = {c for c in folha if not any((c[0] + i, c[1] + j) in flor for i in (-1, 0, 1) for j in (-1, 0, 1))}
    centros: list[tuple[int, int]] = []

    def mancha(longe, tam, onde, folga=4.2):
        """Uma mancha que cresce para o lado que der, longe do passo e das outras."""
        pode = [c for c in sorted(livre) if da_linha(*c) >= longe + 0.6 and onde(math.hypot(*c) / r) and all(math.dist(c, o) >= folga for o in centros)]
        if not pode:
            return []
        c = pode[rng.int_between(0, len(pode) - 1)]
        centros.append(c)
        cel, beira = [c], [c]
        while len(cel) < tam and beira:
            x, z = beira[rng.int_between(0, len(beira) - 1)]
            viz = [q for q in ((x + 1, z), (x - 1, z), (x, z + 1), (x, z - 1)) if q in livre and q not in cel and da_linha(*q) >= longe]
            if not viz:
                beira.remove((x, z))
                continue
            q = viz[rng.int_between(0, len(viz) - 1)]
            cel.append(q)
            beira.append(q)
        livre.difference_update(cel)
        folha.difference_update(cel)
        return cel
    lado = lambda: forja.LADOS[rng.int_between(0, 3)]

    def planta(x, z):
        k = rng.random() * sum(CANTEIRO.values())
        for nome, peso in CANTEIRO.items():
            k -= peso
            if k <= 0:
                break
        props = {"face": "floor", "facing": lado()} if nome.startswith("oldstories:") else {}
        if nome.endswith("giant_fiddlehead"):
            props["look"] = rng.int_between(0, 1)
        if nome.endswith("pink_petals"):
            props = {"facing": lado(), "flower_amount": rng.int_between(2, 4)}
        t.set(x, 0, z, State.of(nome, **props))

    def lodo(cel):
        for x, z in cel:
            t.set(x, -1, z, State.of("minecraft:moss_block" if rng.random() < 0.72 else "minecraft:mud"))
            planta(x, z)
    v = it["vida"]
    for _ in range(int(v.get("ilhotas", 0))):
        cel = mancha(2.0, rng.int_between(6, 10), lambda u: 0.3 < u < 0.9)
        lodo(cel)
        if cel:                                                     # o arbusto: a raiz em pé, e a copa torta para um lado
            x, z = cel[0]
            di, dj = ((1, 0), (-1, 0), (0, 1), (0, -1))[rng.int_between(0, 3)]
            alto = rng.int_between(1, 2)
            for y in range(alto):
                t.set(x, y, z, State.of("minecraft:mangrove_roots", waterlogged=False))
            copa = [(0, 0, 0), (di, 0, dj), (dj, 0, di), (-dj, 0, -di), (0, 1, 0), (2 * di, 0, 2 * dj)]
            for i, y, j in copa[:rng.int_between(4, 6)]:
                folhagem = "minecraft:flowering_azalea_leaves" if rng.random() < 0.35 else "minecraft:azalea_leaves"
                t.set(x + i, alto + y, z + j, State.of(folhagem, distance=1, persistent=True, waterlogged=False))
    for _ in range(int(v.get("canteiros", 0))):
        lodo(mancha(2.0, rng.int_between(3, 7), lambda u: 0.25 < u < 1.1))
    for _ in range(int(v.get("rombos", 0))):
        cel = mancha(3.0, rng.int_between(3, 8), lambda u: u > 0.55)
        for k, (x, z) in enumerate(cel):
            del t.blocks[x, 0, z]
            if k and rng.random() < 0.55:
                t.set(x, 0, z, State.of("oldstories:floating_petals" if rng.random() < 0.6 else forja.FLOR_DAGUA, face="floor", facing=lado(), look=rng.int_between(0, 2)))
    for _ in range(int(v.get("troncos", 0))):
        pode = [(x, z, i, j) for x, z in sorted(livre) for i, j in ((1, 0), (0, 1)) if all((x + i * k, z + j * k) in livre and da_linha(x + i * k, z + j * k) >= 2.0
                                                                                             for k in range(4)) and all(math.dist((x, z), o) >= 3.5 for o in centros)]
        if pode:
            x, z, i, j = pode[rng.int_between(0, len(pode) - 1)]
            centros.append((x + i, z + j))
            n = rng.int_between(3, 4)
            for k in range(n):
                q = (x + i * k, z + j * k)
                livre.discard(q)
                folha.discard(q)
                t.set(q[0], -1, q[1], State.of("minecraft:moss_block"))
                t.set(q[0], 0, q[1], State.of("minecraft:stripped_oak_log" if k == n - 1 else "minecraft:oak_log", axis="x" if i else "z"))
                if rng.random() < 0.6:
                    t.set(q[0], 1, q[1], State.of("minecraft:moss_carpet") if rng.random() < 0.7 else State.of("minecraft:brown_mushroom"))
    emendar(t, folha)


def firme(s) -> bool:
    """Chega à borda do bloco de cima a baixo, e por isso a folha encosta nele sem beirada."""
    return s is not None and s.name.endswith(("_planks", "_plank", "_log", "_wood", ":moss_block", ":mud", ":packed_mud", "cobblestone", "_bricks"))


def emendar(t: Template, folha: set, obra=()) -> None:
    """A beirada sobe onde a folha acaba na água. Contra o que é firme (canteiro, tronco, o estrado da `obra`) o tampo só encosta: com mureta em volta de
    cada coisa posta nela, a praça leu pista de minigolfe."""
    chao = folha | set(obra) | {(x, z) for (x, y, z), s in t.blocks.items() if y == -1 and firme(s)}
    for x, z in folha:
        t.blocks[x, 0, z] = t.blocks[x, 0, z].with_(**{n: (x + dx, z + dz) in chao for n, dx, dz in forja.VIZ})


def _flor(t: Template, cx, cz):
    """Nove peças sobre a folha: miolo, pétalas externas e pétalas diagonais."""
    pecas = forja.LOTUS_PARTES
    centros = [(x, z) for x, y, z in t.blocks if y == 0
               and all((x + dx, 0, z + dz) in t.blocks for dx, dz, _, _ in pecas)]
    if centros:
        x, z = min(centros, key=lambda pos: ((pos[0] - cx) ** 2 + (pos[1] - cz) ** 2, pos))
        for dx, dz, facing, look in pecas:
            t.set(x + dx, 1, z + dz, State.of(forja.LOTUS, face="floor", facing=facing, look=look))
