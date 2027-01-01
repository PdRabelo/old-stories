"""Mobília: cantos prontos, cada um com uma coisa fora do lugar (docs/MESA_PERTO.md).

Um cômodo não se enche com peças soltas, e sim com cantos: a mesa posta com um banco puxado, a cama com a arca no pé, a pilha de barris com um cesto em
cima. Cada função põe um canto inteiro, só com peças que servem para aquilo no mod ou no jogo. O que o mod não tem vira `o.falta`, e o lugar fica vazio:
escada não é cadeira, tábua não é mesa.

Todo canto devolve uma célula sua que serve de `prova` para `o.vida`.

    c = Canto(o, x, y, z, "south")       encostado na parede do norte, olhando para o sul; (x, y, z) é o chão do canto esquerdo
    p = cama(c, cor="green")
    o.vida("o quarto do moleiro", x, y, z, "dormir", quem="o moleiro e o aprendiz", vestigio="a enxerga do aprendiz ao lado da cama", prova=p)
"""

from __future__ import annotations

import math

from .kit import DIRS, HORARIO, OPOSTO, Obra, S, papel


def pousar(o: Obra, x, y, z, s, so_vazio=True, comodo=None) -> tuple[int, int, int]:
    """Põe uma peça no chão. Se o piso dali é meia laje (a pista que sobe, o patamar), ela vira laje inteira embaixo da peça: nada flutua meio bloco.
    O piso pode estar até dois blocos abaixo de y (a beira do lombo)."""
    for _ in range(2):
        if not o.cheio(x, y - 1, z):
            y -= 1
    if not o.cheio(x, y - 1, z):                                                  # não há piso: a peça ficaria no ar
        return x, y, z
    piso = o.b.get((x, y - 1, z))
    if piso is not None and piso.name.endswith("_slab") and piso.get("type") == "bottom":
        o.b[x, y - 1, z] = piso.with_(type="double")
    if not (so_vazio and o.cheio(x, y, z)):
        o.por(x, y, z, s, comodo=comodo)
    return x, y, z


def livre_em_volta(o: Obra, x, y, z) -> bool:
    """Sobra um bloco dos oito lados: a roda deitada e a rede passam do bloco delas."""
    return not any(o.cheio(x + i, y, z + j) for i in (-1, 0, 1) for j in (-1, 0, 1) if i or j)


class Canto:
    """Um referencial encostado na parede. u corre para a direita de quem olha para a parede, v sobe do piso, n vem da parede para dentro do cômodo
    (n=0 é a célula rente a ela). Os lados das peças se dizem daqui: "frente" (para dentro do cômodo), "tras" (a parede), "esq", "dir"."""

    def __init__(self, o: Obra, x: int, y: int, z: int, olha: str):
        self.o, self.x, self.y, self.z, self.olha = o, x, y, z, olha
        self.n = DIRS[olha]
        self.lado = {"frente": olha, "tras": OPOSTO[olha], "dir": HORARIO[OPOSTO[olha]], "esq": OPOSTO[HORARIO[OPOSTO[olha]]]}
        self.u = DIRS[self.lado["dir"]]

    def em(self, u, v=0, n=0) -> tuple[int, int, int]:
        return self.x + u * self.u[0] + n * self.n[0], self.y + v, self.z + u * self.u[1] + n * self.n[1]

    def eixo(self, qual="u") -> str:
        return "x" if (self.u if qual == "u" else self.n)[0] else "z"

    def por(self, u, v, n, s, so_vazio=True, comodo=None) -> tuple[int, int, int]:
        p = self.em(u, v, n)
        if v == 0 and n >= 0:
            return pousar(self.o, *p, s, so_vazio, comodo)
        if not (so_vazio and self.o.cheio(*p)):                                  # o ar explícito do cômodo é vazio
            self.o.por(*p, s, comodo=comodo)
        return p

    def papel(self, u, v, n, nome, olha="frente", so_vazio=True, **props):
        """Uma peça da forja, virada para um dos lados do canto."""
        return self.por(u, v, n, papel(nome, facing=self.lado[olha], **props), so_vazio)

    def bloco(self, u, v, n, nome, olha=None, so_vazio=True, **props):
        if olha:
            props["facing"] = self.lado[olha]
        return self.por(u, v, n, S(nome, **props), so_vazio)

    def outro(self, u=0, v=0, n=0, olha="frente") -> "Canto":
        """Outro canto a partir de um ponto deste, virado para outro lado dele."""
        return Canto(self.o, *self.em(u, v, n), self.lado[olha])


def em_roda(o: Obra, cx, cz, r, n, y, giro=0.0, olha="dentro", pular=None, recua=0.0):
    """Cantos em volta de um eixo, para a nave, o claustro e a torre redonda: devolve (k, graus, Canto) em cada um dos n ângulos, virado para o eixo (ou de
    costas para ele). pular(graus, x, z) -> bool. Só onde há piso embaixo e ar em cima. recua: quanto pode vir para o eixo até achar lugar (negativo:
    para longe dele); com ele o r é o da parede, e a peça encosta nela em vez de ficar no meio da passagem."""
    for k in range(n):
        g = giro + 360 * k / n
        x = z = None
        for passo in range(int(abs(recua) / 0.5) + 1):
            rr = r - math.copysign(passo / 2, recua)
            x, z = round(cx + rr * math.cos(math.radians(g))), round(cz + rr * math.sin(math.radians(g)))
            if not (pular and pular(g, x, z)) and o.cheio(x, y - 1, z) and not o.cheio(x, y, z) and not o.cheio(x, y + 1, z):
                break
        else:
            continue
        dx, dz = x - cx, z - cz
        centro = ("west" if dx > 0 else "east") if abs(dx) >= abs(dz) else ("north" if dz > 0 else "south")
        yield k, g % 360, Canto(o, x, y, z, centro if olha == "dentro" else OPOSTO[centro])


def vela(c: Canto, u, v, n, quantas=2, cor=""):
    return c.bloco(u, v, n, f"{cor + '_' if cor else ''}candle", candles=quantas, lit=True, waterlogged=False)


def mesa_posta(c: Canto, larg=3, n=1, bancos=("tras", "frente"), puxado=True, posta=("vela", "pote")):
    """Mesa comprida, com banco dos dois lados e um deles puxado. n: a que distância da parede fica a fileira da mesa."""
    for u in range(larg):
        c.papel(u, 0, n, "mesa", part="single")
    for lado in bancos:
        fora, olha = (n - 1, "frente") if lado == "tras" else (n + 1, "tras")
        falta_um = puxado and lado == "frente" and larg > 2
        for u in range(larg - 1 if falta_um else larg):
            c.papel(u, 0, fora, "banco", olha, part="single")
        if falta_um:                                                              # quem levantou largou a banqueta no meio do caminho
            c.papel(larg, 0, fora + 1, "banqueta", "esq")
    prova = c.em(0, 1, n)
    if "vela" in posta:
        prova = vela(c, larg // 2, 1, n, 3)
    if "pote" in posta and larg > 1:
        c.bloco(0, 1, n, "flower_pot")
    return prova


def cama(c: Canto, cor="green", arca=True, tapete=None, luz=True):
    """A cama de cabeceira na parede, a arca no pé e uma luz ao lado. Ocupa u 0 e 1, n 0 a 2."""
    for n, parte in ((0, "head"), (1, "foot")):
        c.bloco(0, 0, n, f"{cor}_bed", "tras", part=parte, occupied=False)
    if arca:
        c.bloco(0, 0, 2, "chest", "frente", type="single", waterlogged=False)
    if luz:
        c.papel(1, 0, 0, "mesa", part="single")                                  # a banqueta tem 12 px: a vela em cima dela cai
        vela(c, 1, 1, 0, 1)
    if tapete:
        c.bloco(1, 0, 1, f"{tapete}_carpet")
    return c.em(0, 0, 0)


def enxergas(c: Canto, quantas=3, passo=2, rolo=True):
    """O dormitório de quem não tem cama: enxergas lado a lado, a última já enrolada."""
    for k in range(quantas):
        ultimo = rolo and k == quantas - 1
        c.papel(k * passo, 0, 0 if ultimo else 1, "enxerga", "frente", face="floor", look=1 if ultimo else 2 * (k % 2))
        if k % 2 == 0:
            c.papel(k * passo + 1, 0, 0, "cesto", face="floor", look=k % 6)
    return c.em((quantas - 1) * passo, 0, 0)


def deposito(c: Canto, larg=4, fundo=2, alto=2):
    """A pilha que desce da quina para o meio: fardo embaixo, barril e cesto em cima dele, e barril no chão em volta. O barril da forja tem 14 px: nada
    assenta em cima dele, só do fardo."""
    prova = None
    for u in range(larg):
        for n in range(fundo):
            x, _, z = c.em(u, 0, n)
            topo = alto - (u + n) * alto / (larg + fundo - 1) + 0.9 * c.o.acaso("pilha", x, z)
            if topo < 0.75 or (u, n) == (larg - 1, fundo - 1) and fundo > 1:
                continue
            if topo > 1.3 and alto > 1:
                c.bloco(u, 0, n, "hay_block", axis="xyz"[int(3 * c.o.acaso("fardo", x, z))])
                prova = c.papel(u, 1, n, "barril" if topo > 1.9 else "cesto", face="floor", look=int(6 * c.o.acaso("cesto", x, z)))
            elif c.o.acaso("solto", x, z) < 0.3:
                c.papel(u, 0, n, "cesto", face="floor", look=int(6 * c.o.acaso("cesto", x, z)))
            else:
                deitado = c.o.acaso("deitado", x, z) < 0.3
                c.papel(u, 0, n, "barril", "frente" if deitado else "esq", face="lying" if deitado else "floor")
    return prova or c.em(0, 0, 0)


def mercadoria(c: Canto, larg=3):
    """O fundo de uma venda: barril, cesto e fardo no chão, garrafa na prateleira em cima."""
    for u in range(larg):
        c.papel(u, 0, 0, "barril" if u % 2 == 0 else "cesto", face="floor", look=(u * 2) % 6)
        c.papel(u, 2, 0, "prateleira_garrafas", part="single")
    return c.em(0, 0, 0)


def estante(c: Canto, larg=4, alto=3, madeira="dark_oak", falhas=0.18):
    """Estante de livro com montante e cimalha, e falhas onde está um pote, uma vela ou nada."""
    for u in (-1, larg):
        for v in range(alto):
            c.bloco(u, v, 0, f"stripped_{madeira}_log", axis="y")
    for u in range(-1, larg + 1):
        c.bloco(u, alto, 0, f"{madeira}_slab", type="bottom", waterlogged=False)
    prova = None
    for u in range(larg):
        for v in range(alto):
            k = c.o.acaso("estante", *c.em(u, v))
            if k < falhas and 0 < v < alto and prova is None:
                prova = c.bloco(u, v, 0, "decorated_pot", "frente", cracked=False, waterlogged=False)
            elif k > 1 - falhas and v:
                c.papel(u, v, 0, "prateleira_garrafas", part="single")
            else:
                c.bloco(u, v, 0, "bookshelf")
    return prova or c.em(0, alto - 1, 0)


def leitura(c: Canto):
    """A estante de leitura aberta, a mesa com a vela gasta e a banqueta de quem copia. Ocupa u 0 a 2, n 0 a 1."""
    c.bloco(0, 0, 0, "lectern", "frente", has_book=True, powered=False)
    c.papel(1, 0, 0, "mesa", part="single")
    c.papel(2, 0, 0, "mesa", part="single")
    c.papel(2, 0, 1, "banqueta", "tras")
    return vela(c, 1, 1, 0, 4)


def bancada(c: Canto, pecas, larg=None):
    """A bancada do ofício: peças do jogo ou papéis da forja em fila, com a ferramenta pendurada em cima. pecas: nomes de papel ou de bloco."""
    for u, k in enumerate(pecas):
        if k is None:
            continue
        if k in ("crafting_table", "smithing_table", "fletching_table", "cartography_table", "composter", "hay_block", "bookshelf"):
            c.bloco(u, 0, 0, k, **({"axis": "y"} if k == "hay_block" else {"level": 3} if k == "composter" else {}))
        elif k in ("loom", "furnace", "smoker", "stonecutter", "chest"):
            c.bloco(u, 0, 0, k, "frente", **({"lit": False} if k in ("furnace", "smoker") else {"type": "single", "waterlogged": False} if k == "chest" else {}))
        else:
            c.papel(u, 0, 0, k, **({"face": "floor"} if k in ("barril", "cesto") else {}), **({"part": "single"} if k in ("mesa", "banco") else {}))
    return c.em(0, 0, 0)


def lareira(c: Canto, pedra="stone_brick", alto=4):
    """A lareira: nicho de três, fogo no meio, a verga que avança e a coifa que sobe até `alto`. u 0 a 2; a boca é u=1."""
    cheio_ = pedra + "s" if pedra.endswith("brick") else pedra
    for u in (0, 2):
        for v in range(3):
            c.bloco(u, v, 0, cheio_, so_vazio=False)
        c.bloco(u, 2, 1, f"{pedra}_stairs", "tras", half="top", shape="straight", waterlogged=False)
    c.bloco(1, 2, 0, cheio_, so_vazio=False)
    c.bloco(1, 2, 1, f"{pedra}_slab", type="top", waterlogged=False)
    c.bloco(1, 0, 0, "campfire", "frente", so_vazio=False, lit=True, signal_fire=False, waterlogged=False)
    for v in range(3, alto):
        c.bloco(1, v, 0, cheio_, so_vazio=False)
    return c.bloco(0, 3, 0, "decorated_pot", "frente", cracked=False, waterlogged=False)


def tapete(o: Obra, x0, z0, x1, z1, y, cor="red", beira=None):
    """A passadeira no chão livre, com a beira de outra cor. Só onde há piso embaixo e nada em cima."""
    for x in range(min(x0, x1), max(x0, x1) + 1):
        for z in range(min(z0, z1), max(z0, z1) + 1):
            if o.cheio(x, y - 1, z) and not o.b[x, y - 1, z].name.endswith(("_slab", "_stairs", "water")):
                na_beira = x in (x0, x1) or z in (z0, z1)
                o.por(x, y, z, S(f"{beira if beira and na_beira else cor}_carpet"), so_vazio=True)


def estandarte(c: Canto, u, v, cor="blue"):
    return c.bloco(u, v, 0, f"{cor}_wall_banner", "frente")


def roda(c: Canto, u, n=0, em_pe=False, look=0):
    """A roda de carroça: deitada pede um bloco livre em volta; em pé encosta na parede e pede um livre de cada lado."""
    x, y, z = c.em(u, 0, n)
    lados = [c.em(u - 1, 0, n), c.em(u + 1, 0, n)]
    if (any(c.o.cheio(*q) for q in lados) if em_pe else not livre_em_volta(c.o, x, y, z)):
        return None
    return c.papel(u, 0, n, "roda", face="wall" if em_pe else "lying", look=look)


def lustre(o: Obra, x, y, z, braco=1, fio=None):
    """Um lustre de corrente, com a lanterna em pé na ponta de cada braço: y é a altura dos braços; o fio sobe até o teto que achar. braco=0: uma
    lanterna só, pendurada."""
    topo = y + 1
    while topo < y + (fio or 24) and not o.cheio(x, topo, z):
        topo += 1
    if not o.cheio(x, topo, z):
        return None
    vazio = lambda *p: not o.cheio(*p)
    for yy in range(y + 1, topo):
        o.por(x, yy, z, S("chain", axis="y", waterlogged=False))
    if braco == 0:
        o.por(x, y, z, S("lantern", hanging=True, waterlogged=False))
        return x, y, z
    o.por(x, y, z, S("dark_oak_fence", waterlogged=False))
    for dx, dz in DIRS.values():
        if all(vazio(x + k * dx, y, z + k * dz) for k in range(1, braco + 1)) and vazio(x + braco * dx, y + 1, z + braco * dz):
            for k in range(1, braco + 1):
                o.por(x + k * dx, y, z + k * dz, S("dark_oak_fence", waterlogged=False))
            o.por(x + braco * dx, y + 1, z + braco * dz, S("lantern", hanging=False, waterlogged=False))
    return x, y, z


__all__ = ["Canto", "em_roda", "pousar", "livre_em_volta", "roda", "vela", "mesa_posta", "cama", "enxergas", "deposito", "mercadoria", "estante", "leitura", "bancada", "lareira", "tapete", "estandarte", "lustre"]
