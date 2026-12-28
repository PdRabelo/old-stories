"""As plantas do tamanho de casas da Várzea do Vau (docs/MUNDO_METODO.md, 2.1): o salgueiro gigante e o nenúfar.

As duas são feitas **sob medida para o lugar**: recebem a altura do chão (ou da água) em volta. É isso que deixa a
cortina de folhas acabar a dois palmos do chão em vez de boiar na descida e entrar na terra na subida.

Salgueiro (`gerador: salgueiro_gigante`, em `arvores.yaml`; só em `avulsas`):
  height, crown         altura do tronco até a copa e raio da copa
  trunk                 raio do tronco no pé
  log, log2, leaves     a madeira, a madeira dos veios e a folha (tingida pelo bioma, como o cipó da cortina)
  boughs                número de galhos mestres; cada um acaba num tufo com a sua própria cortina
  roots, root_length    raízes em arco: saem do tronco no alto e descem longe, com vão embaixo
  luz                   0 a 15: luzes invisíveis na copa e na cortina. De dia não se vê; de noite a folha acende
  esporos               flores de esporo escondidas na copa (o pó que cai)
  pendura               [bloco, ...]: o que fica pendurado em corrente (a árvore dos achados)
Na avulsa: `livre: [[x0, z0, x1, z1, y]]` (local): nada da árvore, fora o tronco, desce abaixo de y ali (casa, rua).

Nenúfar (`nenufares:` em `arvores.yaml`):
  {id, em: [x, z], raio, corte: graus, flor: true, luz}   a folha boia no bloco acima da água; pisa-se nela
"""

from __future__ import annotations

import math

from osw.build.template import State, Template
from osw.core.seeds import Rng

FUNDO = 4                                    # quanto tronco e raiz descem no chão


def _folha(nome):
    return State.of(nome, distance=1, persistent=True, waterlogged=False)


def _estado(txt: str) -> State:
    """'minecraft:lantern[hanging=true]' -> State."""
    nome, _, props = txt.partition("[")
    return State.of(nome, **dict(p.split("=") for p in props.rstrip("]").split(",") if p))


def _luz(nivel, molhada=False):
    return State.of("minecraft:light", level=int(nivel), waterlogged=molhada)


def _cipo(lados):
    return State.of("minecraft:vine", up=False, **{k: k in lados for k in ("north", "south", "east", "west")})


def salgueiro(sp: dict, rng: Rng, chao, livre=()) -> Template:
    """chao(dx, dz) -> altura do primeiro ar (ou da água) naquela coluna, com 0 = o pé do tronco. y = 0 é o primeiro
    bloco acima do chão do tronco. livre: caixas (x0, z0, x1, z1, y) relativas ao tronco."""
    t = Template()
    H, R, T = int(sp.get("height", 30)), float(sp.get("crown", 20)), float(sp.get("trunk", 3))
    tora, veio, folha = sp["log"], sp.get("log2", sp["log"]), sp["leaves"]
    luz = int(sp.get("luz", 0))
    madeira: set = set()

    def piso_livre(x, z):
        return max((y for x0, z0, x1, z1, y in livre if x0 <= x <= x1 and z0 <= z <= z1), default=-99)

    def pau(x, y, z, eixo="y", forte=False):
        if not forte and y < piso_livre(x, z):
            return
        nome = veio if (x * 7 + z * 13 + (y // 3) * 5) % 11 < 3 else tora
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
                    pau(round(ox) + dx, y, round(oz) + dz, forte=True)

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
                for yy in range(int(chao(round(x), round(z))) - FUNDO, int(y) + 1):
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

    # a copa: a soma dos tufos, com a beirada comida e a barriga oca (de baixo se vê a madeira)
    baixo: dict = {}
    for cx, cy, cz, r, ry in tufos:
        k, ky = int(r) + 2, int(ry) + 2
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
                        t.set(x, y, z, _folha(folha))
                        if y < baixo.get((x, z), (999, 0))[0]:
                            baixo[(x, z)] = (y, q)

    # a cortina: fios de folha e depois de cipó, em cachos (com vãos entre eles por onde se vê o tronco). Os cachos de
    # fora descem até perto do chão; os de dentro, um pouco
    f1, f2 = rng.random() * 6.3, rng.random() * 6.3

    def cacho(x, z):
        """0 no vão, 1 no meio do cacho."""
        c = math.sin(x * 0.52 + f1 + 1.6 * math.sin(z * 0.29 + f2)) * math.cos(z * 0.47 + f2 + 1.4 * math.sin(x * 0.25 + f1))
        return min(max(0.5 + 0.85 * c, 0.0), 1.0)
    lados_todos = ("north", "south", "east", "west")
    for (x, z), (y, q) in sorted(baixo.items()):
        d = math.hypot(x - ox, z - oz) / R
        fora = q > 0.55
        c = cacho(x, z)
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
        densa = y - int((y - fim) * (0.30 + 0.35 * rng.random()))    # até aqui é folha; daí para baixo, cipó
        lados = [k for k in lados_todos if rng.chance(0.62)] or [lados_todos[rng.int_between(0, 3)]]
        for yy in range(y - 1, int(fim) - 1, -1):
            if (x, yy, z) in madeira:
                break
            t.set(x, yy, z, _folha(folha) if yy >= densa else _cipo(lados))
        if luz and rng.chance(0.34) and (x, int(fim) - 1, z) not in madeira and fim - 1 > chega:
            t.set(x, int(fim) - 1, z, _luz(luz))

    # a luz de dentro da copa, espalhada: troca uma folha por luz a cada tanto, sempre com folha em volta
    if luz:
        for (x, z), (y, q) in sorted(baixo.items()):
            if (x * 5 + z * 3) % 13 == 0 and (x, y - 1, z) not in t.blocks:
                t.set(x, y - 1, z, _luz(luz))
        topo: dict = {}
        for (x, y, z), s in t.blocks.items():
            if s.name == folha and y > topo.get((x, z), -99):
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

    _pendurar(t, sp, rng, baixo, chao, piso_livre, madeira, ox, oz, R)
    return t


def _pendurar(t, sp, rng, baixo, chao, piso_livre, madeira, ox, oz, R):
    """As flores de esporo e os achados: precisam de um bloco firme em cima, então o ponto da copa vira musgo."""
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
    coisas = sp.get("pendura") or []
    for n in range(int(sp.get("pendurados", 0)) if coisas else 0):
        if not (p := sorteia(2.2)):
            break
        x, z, y = p
        chega = max(chao(x, z), piso_livre(x, z))
        fim = max(chega + 3 + int(5 * rng.random()), y - 3 - int((y - chega) * 0.75 * rng.random()))
        t.set(x, y, z, State.of("minecraft:moss_block"))
        for yy in range(y - 1, fim, -1):
            t.set(x, yy, z, State.of("minecraft:chain", axis="y", waterlogged=False))
        t.set(x, fim, z, _estado(coisas[n % len(coisas)]))


def nenufar(it: dict, rng: Rng) -> Template:
    """A folha boia em y = 0 (o primeiro ar acima da água); a luz fica em y = -1, dentro da água."""
    t = Template()
    r = float(it.get("raio", 7))
    corte = math.radians(float(it.get("corte", 360 * rng.random())))
    luz = int(it.get("luz", 0))
    k = int(math.ceil(r)) + 1
    nervos = 9 + int(r / 2)
    for x in range(-k, k + 1):
        for z in range(-k, k + 1):
            d = math.hypot(x, z)
            a = math.atan2(z, x)
            da = abs((a - corte + math.pi) % (2 * math.pi) - math.pi)
            beira = r * (1 + 0.035 * math.sin(6 * a + corte) + 0.02 * math.sin(11 * a))
            if d > beira or (d > r * 0.18 and da * d < 0.35 + 0.17 * d):
                continue
            nervo = abs(((a - corte) * nervos / (2 * math.pi) + 0.5) % 1 - 0.5) * 2 * math.pi * d / nervos
            if d > beira - 1.1:
                bloco = "minecraft:green_carpet"
            elif d < 1.2 or (nervo < 0.55 and d > 1.5):
                bloco = "minecraft:green_carpet"
            else:
                bloco = "minecraft:moss_carpet"
            t.set(x, 0, z, State.of(bloco))
            if luz and (x % 4 == 0 and z % 4 == 0 and d < beira - 1.5):
                t.set(x, -1, z, _luz(luz, True))
    if it.get("flor"):
        a = corte + math.pi * (0.8 + 0.4 * rng.random())
        _flor(t, round(math.cos(a) * r * 0.45), round(math.sin(a) * r * 0.45), luz)
    return t


def _flor(t: Template, cx, cz, luz):
    """A flor do nenúfar, do tamanho de uma cabana: oito pétalas que abrem subindo, rosa escuro no pé e branco na ponta,
    e o miolo aceso."""
    p = lambda x, y, z, nome: t.set(cx + x, y, cz + z, State.of("minecraft:" + nome))
    for dx in range(-1, 2):
        for dz in range(-1, 2):
            p(dx, 0, dz, "magenta_terracotta" if dx or dz else "pearlescent_froglight" if luz else "pink_wool")
    t.set(cx, 0, cz, State.of("minecraft:ochre_froglight", axis="y") if luz else State.of("minecraft:yellow_wool"))
    t.set(cx, 1, cz, State.of("minecraft:ochre_froglight", axis="y") if luz else State.of("minecraft:yellow_wool"))
    for sx, sz in ((1, 0), (-1, 0), (0, 1), (0, -1)):              # as quatro de fora: compridas e baixas
        lx, lz = sz, sx
        p(2 * sx, 0, 2 * sz, "pink_concrete_powder")
        for k in (-1, 0, 1):
            p(3 * sx + k * lx, 1 if k == 0 else 0, 3 * sz + k * lz, "pink_wool" if k == 0 else "pink_concrete_powder")
        p(4 * sx, 1, 4 * sz, "cherry_planks")
        p(4 * sx, 2, 4 * sz, "white_wool")
    for sx in (-1, 1):                                              # as quatro de dentro: em pé
        for sz in (-1, 1):
            p(sx, 1, sz, "pink_concrete_powder")
            p(2 * sx, 1, 2 * sz, "pink_wool")
            p(2 * sx, 2, 2 * sz, "cherry_planks")
            p(2 * sx, 3, 2 * sz, "white_wool")
