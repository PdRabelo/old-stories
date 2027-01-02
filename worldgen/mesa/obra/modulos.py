"""Módulos do kit: as peças com que as construções importantes são escritas.

Cada função escreve na obra e devolve o que a próxima peça precisa saber (a altura do telhado por coluna, por
exemplo). Nada aqui sabe de ferraria ou taverna: isso é do arquivo de cada construção e de `interior.py`.

Convenções: `lado` é a direção para onde a face olha (north/south/east/west). As peças conectadas da forja
(viga, pilar, parapeito, mesa, banco) são postas como `single` e ganham a parte certa no `acabar`.
"""

from __future__ import annotations

from osw.build import shapes

from .kit import ANTI, DIRS, HORARIO, OPOSTO, Obra, S, mistura, papel


# ================================================================== estrutura de madeira

TORA = "stripped_dark_oak_log"                                   # a estrutura é tora vanilla (MESA_INSPETOR 3.1)


def tora(eixo: str):
    """A tora estrutural com o veio no eixo dado (x, y ou z)."""
    return S(TORA, axis=eixo)


def pilar(o: Obra, x, z, y0, y1):
    """Pilar de tora vanilla: bloco cheio, encosta em tudo (a peça da forja tem aba e deixa fresta)."""
    for y in range(y0, y1 + 1):
        o.por(x, y, z, tora("y"))


def viga(o: Obra, eixo: str, a0, a1, y, fixo):
    """Viga de tora vanilla ao longo de x (fixo = z) ou de z (fixo = x), de a0 a a1."""
    for a in range(min(a0, a1), max(a0, a1) + 1):
        x, z = (a, fixo) if eixo == "x" else (fixo, a)
        o.por(x, y, z, tora(eixo))


def misulas(o: Obra, lado: str, pontos, y):
    """Mísulas (escora sob o andar em balanço): escada de cabeça para baixo encostada na parede."""
    for x, z in pontos:
        o.por(x, y, z, S("spruce_stairs", facing=OPOSTO[lado], half="top", shape="straight", waterlogged=False))


# ================================================================== paredes

def parede_caixa(o: Obra, x0, x1, z0, z1, y0, y1, material, cantos=None, lados=None):
    """As quatro paredes de uma caixa. material: State ou função (x, y, z) -> State. `lados` limita
    (ex.: {'north', 'west'}). `cantos`: State/função para os quatro cantos (pilares, pedra de canto)."""
    lados = lados or {"north", "south", "east", "west"}
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            for z in range(z0, z1 + 1):
                borda = {"north": z == z0, "south": z == z1, "west": x == x0, "east": x == x1}
                if not any(borda[l] for l in lados):
                    continue
                canto = (x in (x0, x1)) and (z in (z0, z1))
                m = cantos if (canto and cantos is not None) else material
                o.por(x, y, z, m(x, y, z) if callable(m) else m)


def piso(o: Obra, x0, x1, z0, z1, y, material):
    o.encher(x0, y, z0, x1, y, z1, material)


# ================================================================== aberturas

def porta(o: Obra, x, y, z, lado: str, madeira="spruce", dobradica="left"):
    """Porta de 2 de altura na parede em (x, z), abrindo para `lado`. y = o bloco de baixo."""
    f = OPOSTO[lado]
    for meia, dy in (("lower", 0), ("upper", 1)):
        o.por(x, y + dy, z, S(f"{madeira}_door", facing=f, half=meia, hinge=dobradica, open=False, powered=False))


def janela(o: Obra, x, y, z, lado: str, altura=2, persianas=True, peitoril=True, flores=None,
           madeira="spruce", vidro="glass_pane"):
    """Janela na parede em (x, z), olhando para `lado`: vidraça, persianas abertas encostadas na parede, peitoril
    e, se pedir, um vaso no peitoril."""
    dx, dz = DIRS[lado]
    for dy in range(altura):
        o.por(x, y + dy, z, S(vidro))
    fx, fz = x + dx, z + dz                                       # a célula de fora, na frente da janela
    if persianas:
        ex, ez = DIRS[HORARIO[lado]]                              # o lado ao longo da parede
        for sx, sz in ((ex, ez), (-ex, -ez)):
            # a persiana não entra na frente de uma porta (a do vizinho) nem na frente de um vão que já é janela
            lado_ocupado = False
            for dy in range(altura):
                t = o.get(x + sx, y + dy, z + sz)
                if t is not None and ("_door" in t.name or "glass_pane" in t.name):
                    lado_ocupado = True
            if lado_ocupado:
                continue
            for dy in range(altura):
                o.por(fx + sx, y + dy, fz + sz,
                      S(f"{madeira}_trapdoor", facing=lado, half="bottom", open=True, powered=False,
                        waterlogged=False), so_vazio=True)
    if peitoril:
        o.por(fx, y - 1, fz, S(f"{madeira}_trapdoor", facing=lado, half="top", open=False, powered=False,
                               waterlogged=False), so_vazio=True)
    if flores:
        o.por(fx, y, fz, S(flores), so_vazio=True)


# ================================================================== telhados

def telhado_duas_aguas(o: Obra, x0, x1, z0, z1, y_beiral, telha, forro, cumeeira=None, eixo="z", troca=None):
    """Telhado de duas águas a 45°, de escadas sobre um forro de bloco cheio (dois de espessura).

    eixo: direção da cumeeira ("z" = a cumeeira corre de norte a sul e as empenas olham para norte e sul).
    x0..x1 / z0..z1: a projeção do telhado com os beirais. telha: nome-base das escadas e lajes (ex.: "brick",
    "deepslate_tile"); forro: State ou função do bloco por baixo. troca(x, y, z, State) -> State permite remendar
    telhas (desgaste). Devolve topo(c), a altura da escada na coluna c (c = x se eixo z, z se eixo x)."""
    a0, a1 = (x0, x1) if eixo == "z" else (z0, z1)                # o vão atravessado pelas águas
    b0, b1 = (z0, z1) if eixo == "z" else (x0, x1)                # o comprimento da cumeeira
    dmax = (a1 - a0) // 2
    impar = (a1 - a0) % 2 == 0
    sobe = ("east", "west") if eixo == "z" else ("south", "north")  # para onde sobe cada água

    def xyz(a, y, b):
        return (a, y, b) if eixo == "z" else (b, y, a)

    topo = {}
    for a in range(a0, a1 + 1):
        d = min(a - a0, a1 - a)
        centro = impar and d == dmax
        y = y_beiral + d - (1 if centro else 0)
        topo[a] = y
        for b in range(b0, b1 + 1):
            p = xyz(a, y, b)
            if centro:
                o.por(*p, _bloco_de(telha))
                laje = S(f"{telha}_slab", type="bottom", waterlogged=False)
                o.por(*xyz(a, y + 1, b), troca(*xyz(a, y + 1, b), laje) if troca else laje)
            else:
                f = sobe[0] if a - a0 < a1 - a else sobe[1]
                s = S(f"{telha}_stairs", facing=f, half="bottom", shape="straight", waterlogged=False)
                o.por(*p, troca(*p, s) if troca else s)
            if d >= 1 or centro:
                q = xyz(a, y - 1, b)
                o.por(*q, forro(*q) if callable(forro) else forro)
    return topo


def _bloco_de(telha: str):
    """O bloco cheio da família de uma telha (brick -> bricks, deepslate_tile -> deepslate_tiles)."""
    cheio = {"brick": "bricks", "deepslate_tile": "deepslate_tiles", "stone_brick": "stone_bricks",
             "mud_brick": "mud_bricks", "polished_granite": "polished_granite", "spruce": "spruce_planks",
             "dark_oak": "dark_oak_planks", "cobbled_deepslate": "cobbled_deepslate"}
    return S(cheio.get(telha, telha))


def empena(o: Obra, a0, a1, b, y0, topo: dict, material, eixo="z"):
    """Fecha o triângulo da empena na linha b (z se a cumeeira corre em z), de y0 até o forro."""
    for a in range(a0, a1 + 1):
        for y in range(y0, topo[a] - 1):
            p = (a, y, b) if eixo == "z" else (b, y, a)
            o.por(*p, material(*p) if callable(material) else material)


def trapeira(o: Obra, lado: str, frente, b0, b1, y_peitoril, telha, forro, parede, troca=None):
    """Trapeira de parede (lucarna) numa água de telhado com a cumeeira em z: a parede sobe pelo beiral e abre
    uma janela com o seu próprio telhado de duas águas, cumeeira em x. lado: para onde a janela olha ("west" ou
    "east"). frente: a coluna x da parede de baixo; b0..b1: o trecho em z (3 de largura: as bochechas e a janela
    no meio). y_peitoril: o primeiro bloco acima da parede. Abre o telhado principal atrás dela."""
    passo = 1 if lado == "west" else -1                           # de fora para dentro
    meio = (b0 + b1) // 2
    xa, xb = sorted((frente - passo, frente + passo * 2))
    o.esvaziar(xa, y_peitoril, b0, xb, y_peitoril + 2, b1)
    for z in range(b0, b1 + 1):
        for y in (y_peitoril, y_peitoril + 1):
            if z == meio:
                o.por(frente, y, z, S("glass_pane"))
            else:
                o.por(frente, y, z, parede)
                o.por(frente + passo, y, z, parede)
    o.por(frente - passo, y_peitoril - 1, meio, S("spruce_trapdoor", facing=lado, half="top", open=False,
                                                  powered=False, waterlogged=False))
    telhado_duas_aguas(o, xa, xb, b0 - 1, b1 + 1, y_peitoril + 2, telha, forro, eixo="x", troca=troca)


def cornija(o: Obra, lado: str, linha, a0, a1, y, madeira="spruce"):
    """Cornija sob o beiral: escadas de cabeça para baixo encostadas no alto da parede. linha: x (leste/oeste)
    ou z (norte/sul) da célula de fora; a0..a1: o trecho ao longo da parede."""
    for a in range(a0, a1 + 1):
        x, z = (linha, a) if lado in ("east", "west") else (a, linha)
        o.por(x, y, z, S(f"{madeira}_stairs", facing=OPOSTO[lado], half="top", shape="straight",
                         waterlogged=False), so_vazio=True)


def meia_agua(o: Obra, a_alto, a_baixo, b0, b1, meio_alto: int, material="spruce", eixo="x", varia=None):
    """Telhado de uma água em lajes, caindo meio bloco por bloco (a inclinação suave de um alpendre).

    eixo: o eixo em que o telhado cai ("x": de a_alto para a_baixo em x; as linhas correm em z de b0 a b1).
    meio_alto: a altura da superfície na linha mais alta, em meios blocos. Devolve {a: meios blocos}."""
    passo = 1 if a_baixo > a_alto else -1
    alturas = {}
    for i, a in enumerate(range(a_alto, a_baixo + passo, passo)):
        h = meio_alto - i
        alturas[a] = h
        if h % 2 == 0:
            y, tipo = h // 2 - 1, "top"
        else:
            y, tipo = (h - 1) // 2, "bottom"
        for b in range(b0, b1 + 1):
            p = (a, y, b) if eixo == "x" else (b, y, a)
            m = varia(*p) if varia else material
            o.por(*p, S(f"{m}_slab", type=tipo, waterlogged=False))
    return alturas


# ================================================================== chaminé

def chamine(o: Obra, x0, x1, z0, z1, y0, y_topo, material, estreita=None, fumaca=True):
    """Chaminé de alvenaria. estreita=(x0, x1, z0, z1, y): a partir de y a seção vira a caixa menor, com ombros de
    escada na mudança. No topo, um chapéu da forja por boca (`chimney_pot`) solta a fumaça: a fogueira escondida aparecia de perto."""
    m = material
    for y in range(y0, y_topo + 1):
        cx0, cx1, cz0, cz1 = (x0, x1, z0, z1)
        if estreita and y >= estreita[4]:
            cx0, cx1, cz0, cz1 = estreita[:4]
        o.encher(cx0, y, cz0, cx1, y, cz1, m)
    if estreita:
        ex0, ex1, ez0, ez1, ey = estreita
        for x in range(x0, x1 + 1):
            for z in range(z0, z1 + 1):
                if ex0 <= x <= ex1 and ez0 <= z <= ez1:
                    continue
                f = "east" if x < ex0 else "west" if x > ex1 else "south" if z < ez0 else "north"
                o.por(x, ey, z, S("stone_brick_stairs", facing=f, half="bottom", shape="straight", waterlogged=False))
    cx0, cx1, cz0, cz1 = estreita[:4] if estreita else (x0, x1, z0, z1)
    # coroa: um anel de pedra em volta das duas últimas fiadas, com mísula de escada embaixo: é o remate que a chaminé tem de longe.
    for x in range(cx0 - 1, cx1 + 2):
        for z in range(cz0 - 1, cz1 + 2):
            if cx0 <= x <= cx1 and cz0 <= z <= cz1:
                continue
            canto = x in (cx0 - 1, cx1 + 1) and z in (cz0 - 1, cz1 + 1)
            if canto:
                o.por(x, y_topo - 1, z, S("stone_brick_slab", type="top", waterlogged=False))
            else:
                f = "east" if x < cx0 else "west" if x > cx1 else "south" if z < cz0 else "north"
                o.por(x, y_topo - 1, z, S("stone_brick_stairs", facing=f, half="top", shape="straight",
                                          waterlogged=False))
            o.por(x, y_topo, z, m(x, y_topo, z) if callable(m) else m)
    # a borda ganha um anel de laje, e cada boca o seu chapéu, um diferente do outro
    for x in range(cx0 - 1, cx1 + 2):
        for z in range(cz0 - 1, cz1 + 2):
            if fumaca and cx0 <= x <= cx1 and cz0 <= z <= cz1 and (x + z - cx0 - cz0) % 2 == 0:
                o.por(x, y_topo + 1, z, m(x, y_topo + 1, z) if callable(m) else m)          # um bloco acima do anel: o chapéu é mais largo que a boca
                o.por(x, y_topo + 2, z, chapeu_de_chamine(o, x, y_topo, z))
                continue
            borda = not (cx0 <= x <= cx1 and cz0 <= z <= cz1)
            o.por(x, y_topo + 1, z, S("stone_brick_slab", type="bottom", waterlogged=False) if borda
                  else S("stone_brick_wall"))


def chapeu_de_chamine(o: Obra, x, y, z, look=None):
    """O remate de uma boca de chaminé, sorteado pela obra; duas bocas vizinhas nunca saem iguais."""
    k = int(o.acaso("chapeu", 0, y, 0) * 5) if look is None else look
    return papel("chapeu_chamine", face="floor", facing=("north", "east", "south", "west")[int(o.acaso("vira", x, y, z) * 4)], look=k if look is not None else (k + x + z) % 5)


def cano(o: Obra, x, z, y0, y_topo, material="cobblestone_wall", look=None):
    """Chaminé fina, de casa pequena: um cano de um bloco, a pedra que fecha a boca e o chapéu em cima. Já foi fogueira entre quatro alçapões, e de perto se via a
    fogueira (vistoria de 2027-01-02)."""
    for y in range(y0, y_topo):
        o.por(x, y, z, S(material))
    o.por(x, y_topo, z, S(material.replace("_wall", "")))
    o.por(x, y_topo + 1, z, chapeu_de_chamine(o, x, y_topo, z, look))


# ================================================================== escada interna

def escada_reta(o: Obra, x, y, z, sobe: str, degraus: int | None = None, material="spruce", vao=True,
                andar: int | None = None, comodo: str | None = None):
    """Escada reta que sobe para `sobe` começando em (x, y, z); abre o vão do piso de cima se `vao`.

    `andar`: o y do bloco do piso de cima. O último degrau fica no plano desse piso (a parte alta dele iguala a
    superfície do piso) e o número de degraus sai daí: sem isso o último degrau fica 1 bloco abaixo e só se sobe
    pulando. `degraus` explícito vale quando não há andar. A escada é do `comodo` (ou do cômodo do `with o.em`)."""
    if andar is not None:
        degraus = andar - y + 1
    assert degraus, "escada_reta: dê degraus ou andar"
    dx, dz = DIRS[sobe]
    com = comodo or o._atual
    for i in range(degraus):
        px, py, pz = x + dx * i, y + i, z + dz * i
        o.por(px, py, pz, S(f"{material}_stairs", facing=sobe, half="bottom", shape="straight", waterlogged=False),
              comodo=com)
        for h in (1, 2, 3):                                        # cabeça livre
            q = (px, py + h, pz)
            if vao or h < 3:
                o.ar(*q)
    return x + dx * degraus, y + degraus, z + dz * degraus


# ================================================================== acabamento

CONECTADOS_FACING = ("wooden_railing", "tavern_table", "tavern_bench", "weapon_rack",
                     "bottle_shelf", "forge_hearth", "fishing_net")


def acabar(o: Obra) -> dict:
    """As partes das peças conectadas (como o Connecting.refresh do mod) e as formas vanilla (escadas, cercas,
    vidraças, muros). Devolve os blocos sem o ar."""
    from ..juntas import parte_de, tipos
    b = o.b
    novos, feitio = {}, tipos()
    for (x, y, z), s in b.items():
        curto = s.name.split(":")[1]
        if not s.name.startswith("oldstories:"):
            continue
        if curto == "bar_counter":
            continue                                          # dobra em L: _balcoes, depois do laço
        if curto in CONECTADOS_FACING:
            f = s.get("facing")
            px, pz = DIRS[HORARIO[f]]
            pos = _igual(b, (x + px, y, z + pz), s, ("facing",))
            neg = _igual(b, (x - px, y, z - pz), s, ("facing",))
            novos[(x, y, z)] = s.with_(part="middle" if pos and neg else "left" if pos else "right" if neg
                                       else "single")
        elif curto in ("dark_log_beam", "rounded_log_beam", "willow_rope_line", "willow_rope_line_red") or curto.endswith("_ridge"):
            ax = s.get("axis")
            d = (1, 0, 0) if ax == "x" else (0, 0, 1)
            pos = _igual(b, (x + d[0], y, z + d[2]), s, ("axis",))
            neg = _igual(b, (x - d[0], y, z - d[2]), s, ("axis",))
            novos[(x, y, z)] = s.with_(part="middle" if pos and neg else "end_a" if pos else "end_b" if neg
                                       else "single")
        elif curto in ("dark_log_pillar", "rounded_log_pillar", "willow_rope", "willow_curtain",
                       "river_reed", "hanging_root", "hanging_moss"):
            cima = _igual(b, (x, y + 1, z), s, ())
            baixo = _igual(b, (x, y - 1, z), s, ())
            n = b.get((x, y - 1, z))
            preso = curto == "willow_rope" and n is not None and n.get("face") == "ceiling"      # a corda de um bloco só vai até o que pende
            novos[(x, y, z)] = s.with_(part="middle" if cima and baixo else "base" if cima or preso and not baixo
                                       else "top" if baixo else "single")
        elif s.get("part") is not None and feitio.get(s.name) == "pillar":           # as outras colunas da forja: vara, estaca, alga, coluna imperial
            novos[(x, y, z)] = s.with_(part=parte_de(_igual(b, (x, y - 1, z), s, ()), _igual(b, (x, y + 1, z), s, ()), "pillar"))
        elif s.get("part") is not None and feitio.get(s.name) == "beam":
            d = (1, 0) if s.get("axis") == "x" else (0, 1)
            novos[(x, y, z)] = s.with_(part=parte_de(_igual(b, (x - d[0], y, z - d[1]), s, ("axis",)),
                                                     _igual(b, (x + d[0], y, z + d[1]), s, ("axis",)), "beam"))
    b.update(novos)
    _portas(b)
    _balcoes(b)
    sem_ar = {p: s for p, s in b.items() if s.name != "minecraft:air"}
    shapes.solve(sem_ar)
    for p, s in sem_ar.items():
        b[p] = s
    return sem_ar


def _portas(b):
    """Porta dupla: a dobradiça vai nos batentes, e as folhas abrem do meio para fora, como o jogo faz quando alguém põe a segunda ao lado da primeira."""
    for (x, y, z), s in list(b.items()):
        if not s.name.endswith("_door"):
            continue
        dx, dz = DIRS[HORARIO[s.get("facing")]]                # a da direita de quem entra
        q, antes = (x + dx, y, z + dz), b.get((x - dx, y, z - dz))
        v = b.get(q)
        if v is not None and v.name == s.name and v.get("facing") == s.get("facing") and (antes is None or antes.name != s.name):
            b[x, y, z], b[q] = s.with_(hinge="left"), v.with_(hinge="right")


_OPOSTA = {"north": "south", "south": "north", "east": "west", "west": "east"}


def _balcoes(b) -> None:
    """As partes do balcão em L, com a mesma regra do CounterBlock do mod. Os cantos saem só da facing dos
    vizinhos; a fileira vem depois, porque olha os braços dos cantos já decididos."""
    anti = {v: k for k, v in HORARIO.items()}
    balcoes = {p: s for p, s in b.items() if s.name == "oldstories:bar_counter"}

    def vizinho(p, d):
        return balcoes.get((p[0] + DIRS[d][0], p[1], p[2] + DIRS[d][1]))

    def igual(p, d, f):
        n = vizinho(p, d)
        return n is not None and n.get("facing") == f

    def de_lado(p, d, f):
        n = vizinho(p, d)
        g = n.get("facing") if n is not None else None
        return g if g in (HORARIO[f], anti[f]) else None

    partes = {}
    for p, s in balcoes.items():
        f = s.get("facing")
        atras = de_lado(p, _OPOSTA[f], f)
        frente = de_lado(p, f, f)
        if atras and not igual(p, atras, f):
            partes[p] = "corner_out_left" if atras == anti[f] else "corner_out_right"
        elif frente and not igual(p, _OPOSTA[frente], f):
            partes[p] = "corner_in_left" if frente == HORARIO[f] else "corner_in_right"

    def bracos(p):
        """{(lado do bloco, frente desse braço)}."""
        f = balcoes[p].get("facing")
        cw, ccw, parte = HORARIO[f], anti[f], partes.get(p)
        return {"corner_out_left": {(cw, f), (_OPOSTA[f], ccw)},
                "corner_out_right": {(ccw, f), (_OPOSTA[f], cw)},
                "corner_in_left": {(cw, f), (f, cw)},
                "corner_in_right": {(ccw, f), (f, ccw)}}.get(parte, {(cw, f), (ccw, f)})

    def alcanca(p, d, f):
        n = (p[0] + DIRS[d][0], p[1], p[2] + DIRS[d][1])
        return n in balcoes and (_OPOSTA[d], f) in bracos(n)

    for p, s in balcoes.items():
        parte = partes.get(p)
        if parte is None:
            f = s.get("facing")
            pos, neg = alcanca(p, HORARIO[f], f), alcanca(p, anti[f], f)
            parte = "middle" if pos and neg else "left" if pos else "right" if neg else "single"
        b[p] = s.with_(part=parte)


def _igual(b, p, s, chaves) -> bool:
    n = b.get(p)
    return n is not None and n.name == s.name and all(n.get(k) == s.get(k) for k in chaves)


__all__ = ["pilar", "viga", "misulas", "parede_caixa", "piso", "porta", "janela", "telhado_duas_aguas", "empena",
           "meia_agua", "chamine", "cano", "escada_reta", "acabar", "mistura", "ANTI"]
