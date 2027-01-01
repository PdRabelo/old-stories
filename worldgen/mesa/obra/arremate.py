"""O arremate: o que uma conta conserta sozinha antes de alguém olhar (docs/MESA_PERTO.md).

Roda no fim da obra, depois de tudo posto: `arrematar(o, guarda="dark_oak_fence")`. Anda pela obra como o inspetor anda e conserta o que tem um conserto só:

  vidro    a vidraça que não fecha vira bloco de vidro inteiro, a janela toda
  apoio    a laje de cima de um esteio desce até ele
  espelho  a pisada solta ganha o degrau por baixo
  buraco   o vão pequeno no piso é tapado com o piso do lado; a beira de um vão grande, não: tapada, ela vira prateleira no ar
  fresta   a base que para um bloco acima da rocha desce até ela
  guarda   a beira alta ganha guarda-corpo, sem nunca fechar a passagem
  cume     o telhado da forja ganha a cumeeira dele (`<família>_ridge`) na linha mais alta
  quina    onde dois mourões só se tocam em diagonal entra um terceiro, e a cerca fecha
  luz      o canto escuro ganha a lanterna de parede do mod, no lugar que acende mais chão
  luz_alta o cômodo alto com a parede de cima no escuro ganha lampiões nela

O que pede gosto (o que há no cômodo, a parede lisa, o portão) ele não toca: isso é `mobilia` e `feicao`, com a história na mão.
"""

from __future__ import annotations

from collections import defaultdict

from .kit import DIRS, OPOSTO, Obra, S, papel
from .modulos import acabar
from .perto import VAO_DE_TAPAR
from .telhado import cheio

ANEL = ((1, 0), (1, 1), (0, 1), (-1, 1), (-1, 0), (-1, -1), (0, -1), (1, -1))


def _formas():
    from ..olho.recursos import ENSAIO, Recursos, SemRecurso
    from .inspetor import Formas
    try:
        return Formas(Recursos(extra=[ENSAIO]))
    except SemRecurso:
        return Formas(None)


def andar(o: Obra, formas=None, perto=True):
    """(inspetor que já andou pela obra, as regras de perto em cima dele). perto=False: só o passeio, que é o que a luz precisa."""
    from .inspetor import Inspetor
    from .perto import Perto
    acabar(o)
    i = Inspetor(o, formas or _formas())
    i.caminho()
    return i, Perto(i) if perto else None


def _por(o, x, y, z, s):
    """O arremate conserta dentro de qualquer cômodo: a peça é do dono do lugar."""
    o.por(x, y, z, s, comodo=o.comodo_em(x, y, z))


def _achados(i, p, regra) -> list:
    n = len(i.rel.avisos)
    getattr(p, regra)()
    novos, i.rel.avisos[n:] = i.rel.avisos[n:], []
    return novos


def laje_de(nome: str, formas) -> str | None:
    """A laje do mesmo material: dark_oak_planks -> dark_oak_slab, mud_bricks -> mud_brick_slab."""
    if nome.endswith("_slab"):
        return nome
    tentar = [nome + "_slab", nome.removesuffix("s") + "_slab"] + [nome.removesuffix(f) + "_slab" for f in ("_planks", "_block", "_log", "_wood") if nome.endswith(f)]
    tentar += [nome.replace("stripped_", "").removesuffix("_log") + "_slab"]
    for n in tentar:
        if formas.rec is not None and formas.existe(n):
            return n
    return None


def arrematar(o: Obra, guarda=None, mourao=None, luz=True, voltas=2) -> dict:
    """guarda: a cerca ou o muro do guarda-corpo ("dark_oak_fence"), ou f(x, y, z) -> State; sem ela a beira fica como está (e o inspetor acusa). mourao:
    o que vai nos cantos e a cada cinco do guarda-corpo (State ou nome). Devolve quantos consertos fez de cada tipo."""
    formas, feitos = _formas(), defaultdict(int)
    for n in range(voltas):
        antes = sum(feitos.values())
        i, p = andar(o, formas)
        if n == 0:
            _pingos(o, i, feitos)
            _cumes(o, i, feitos)
        _vidros(o, i, p, feitos)
        _apoios(o, i, p, feitos)
        _espelhos(o, i, p, feitos)
        _buracos(o, i, p, formas, feitos)
        _frestas(o, i, p, feitos)
        if guarda is not None:
            i, p = andar(o, formas)                                              # o que acabou de ser tapado já não é beira
            _conferir(o, i, _guardas(o, i, p, guarda, mourao, feitos), formas, feitos)
        if sum(feitos.values()) == antes:
            break
    if guarda is not None:
        _quinas(o, *andar(o, formas), guarda, feitos)
    if luz:
        for alcance in (8, 5, 3):                                                # a parede no meio do caminho come luz: o que sobrou escuro pede uma mais perto
            i, _ = andar(o, formas, perto=False)
            n = iluminar(o, i, alcance=alcance)
            feitos["luz"] += n
            if not n:
                break
        for _ in range(2):
            n = acender_alto(o, *andar(o, formas))
            feitos["luz_alta"] += n
            if not n:
                break
    o.nota("arremate: " + ", ".join(f"{k} {v}" for k, v in feitos.items() if v))
    return dict(feitos)


def _vidros(o, i, p, feitos):
    for a in _achados(i, p, "vidro"):
        fila = [q for q in a.onde if q in o.b]
        vis = set(fila)
        while fila:
            x, y, z = fila.pop()
            s = o.b[x, y, z]
            for q in ((x + 1, y, z), (x - 1, y, z), (x, y + 1, z), (x, y - 1, z), (x, y, z + 1), (x, y, z - 1)):
                if q not in vis and q in o.b and o.b[q].name == s.name:
                    vis.add(q)
                    fila.append(q)
            if s.name.endswith("_pane"):
                o.b[x, y, z] = papel("vidro") if s.name == "minecraft:glass_pane" else S(s.name.removesuffix("_pane"))
                feitos["vidro"] += 1


def _apoios(o, i, p, feitos):
    for a in _achados(i, p, "apoio"):
        for x, y, z in a.onde:
            for q in ((x, y + 1, z), (x, y - 1, z)):
                s = o.b.get(q)
                if s is not None and s.name.endswith("_slab") and s.get("type") == ("top" if q[1] > y else "bottom"):
                    o.b[q] = s.with_(type="double")
                    feitos["apoio"] += 1


def _na_cabeca(i, x, h0, z) -> bool:
    """Alguém passa por aqui com a cabeça: a peça que começa na meia altura h0 fecharia o caminho de baixo (a volta da escada de caracol).
    Quem sobe um degrau levanta meio bloco ainda no degrau de trás: conta essa folga."""
    return any((x, k, z) in i.ok for k in range(h0 - 4, h0 + 1))


def _espelhos(o, i, p, feitos):
    for a in _achados(i, p, "espelho"):
        for x, y, z in a.onde:
            s = o.b.get((x, y, z))
            if s is None or _na_cabeca(i, x, 2 * y - 1, z):
                continue
            if s.name.endswith("_slab") and s.get("type") == "top":
                o.b[x, y, z] = s.with_(type="double")
            elif s.name.endswith("_slab") and (x, y - 1, z) not in i.b:
                o.b[x, y - 1, z] = s.with_(type="top")
            elif not s.name.endswith("_slab") and (x, y - 1, z) not in i.b:
                o.b[x, y - 1, z] = s
            else:
                continue
            feitos["espelho"] += 1


def _buracos(o, i, p, formas, feitos):
    for a in _achados(i, p, "buraco"):
        if len(p.vazio_em([(x, 2 * y, z) for x, y, z in a.onde])) > VAO_DE_TAPAR:
            continue
        for x, y, z in a.onde:
            lados = [(x + dx, h, z + dz) for dx, dz in DIRS.values() for h in (2 * y, 2 * y + 1) if (x + dx, h, z + dz) in i.ok]
            for q in lados:
                s = i.apoio(*q)
                n = laje_de(s.name, formas) if s is not None else None
                if n and not _na_cabeca(i, x, q[1] - 1, z):
                    h = q[1]
                    _por(o, x, (h - 1) // 2, z, S(n, type="bottom" if h % 2 else "top", waterlogged=False))
                    feitos["buraco"] += 1
                    break


def _frestas(o, i, p, feitos):
    """A base desce até o chão, com a pedra dela. Debaixo d'água não há fresta que se veja."""
    for a in _achados(i, p, "rasteiro"):
        for x, y, z in a.onde:
            topo = next((yy for yy in range(y, y + 3) if o.cheio(x, yy, z)), None)
            if topo is None or (x, y, z) in i.b and "water" in i.b[x, y, z].name:
                continue
            s = o.b.get((x, topo, z))
            if s is None:
                continue
            if s.name.endswith("_slab"):
                s = s.with_(type="double", waterlogged=False)
                if o.b[x, topo, z].get("type") == "top":
                    o.b[x, topo, z] = s
            elif not i.f.info(s)["opaco"]:
                continue
            for yy in range(y, topo):
                _por(o, x, yy, z, s)
                feitos["fresta"] += 1


def _pingos(o, i, feitos):
    """A meia laje sozinha no ar, que só encosta no beiral pela quina (sobra de telhado redondo), e o punhado de folha que não chega ao galho."""
    for a in _achados(i, i, "soltos"):
        nomes = [o.b[q].name for q in a.onde if q in o.b]
        if nomes and (len(nomes) == 1 and nomes[0].endswith("_slab") or len(nomes) <= 6 and all(n.endswith("_leaves") for n in nomes)):
            for q in a.onde:
                o.tirar(*q)
                feitos["pingo"] += 1


def _cumes(o, i, feitos, menor=3):
    """A linha mais alta de um telhado da forja, de um ou dois blocos de largura, com água descendo dos dois lados: a cumeeira troca a laje que houver
    ali, ou assenta em cima do bloco cheio. Onde a obra já pôs outra coisa (a quilha de outra madeira, a ponta levantada) ela não entra."""
    from .kit import instalado
    familia = lambda nome: nome.split(":")[1].removesuffix("_slab").removesuffix("_stairs")
    tem = {n: instalado(n + "_ridge") for n in {familia(s.name) for s in o.b.values() if s.name.startswith("oldstories:")}}

    def da(q):
        s = o.b.get(q)
        return n if s is not None and tem.get(n := familia(s.name)) else None
    fila: dict = {}
    for (x, y, z) in list(o.b):
        n = da((x, y, z))
        if not n or o.cheio(x, y + 1, z):
            continue
        for eixo, (a, b) in (("x", (0, 1)), ("z", (1, 0))):                       # (a, b): de lado para a cumeeira
            lados = []
            for s in (1, -1):
                k = 1
                while k < 3 and da((x + s * k * a, y, z + s * k * b)) == n and not o.cheio(x + s * k * a, y + 1, z + s * k * b):
                    k += 1
                desce = not o.cheio(x + s * k * a, y, z + s * k * b) and any(da((x + s * k * a, y - d, z + s * k * b)) for d in (1, 2, 3))
                lados.append(k - 1 if desce else 9)
            if sum(lados) <= 1:
                fila.setdefault((eixo, y, n), set()).add((x, z))
    for (eixo, y, n), cel in sorted(fila.items()):
        i_, j_ = (1, 0) if eixo == "x" else (0, 1)
        for x, z in sorted(cel):
            corrida = 1 + sum(next(k for k in range(1, 64) if (x + s * k * i_, z + s * k * j_) not in cel) - 1 for s in (1, -1))
            if corrida < menor or o.b[x, y, z].name.endswith("_ridge"):
                continue
            s = o.b[x, y, z]
            laje = s.name.endswith("_slab") and s.get("type") == "bottom"
            if s.name.endswith("_stairs"):
                continue
            o.por(x, y if laje else y + 1, z, S(f"oldstories:{n}_ridge", axis=eixo, part="single"))
            feitos["cume"] += 1


def _guardas(o, i, p, guarda, mourao, feitos):
    """Ponto simples: a célula da beira vira guarda-corpo só se as vizinhas dela continuam ligadas umas às outras sem ela. Na escada, onde a pisada não
    sobra, e no passeio estreito demais para perder uma célula, o guarda-corpo vai do lado de fora, em cima de uma longarina presa na beira do piso."""
    cheias: set = set()

    def anda(x, h, z):
        return any((x, hh, z) in i.ok and (x, hh, z) not in cheias for hh in (h - 1, h, h + 1))
    for a in _achados(i, p, "buraco"):
        vao = {(x, z) for x, _, z in a.onde}
        beira = sorted({(x + dx, h, z + dz) for x, y, z in a.onde for dx, dz in DIRS.values() for h in (2 * y, 2 * y + 1, 2 * y - 1) if (x + dx, h, z + dz) in i.ok and h % 2 == 0})
        for k, (x, h, z) in enumerate(beira):
            y = h // 2
            s = i.apoio(x, h, z)
            if (x, h, z) in p.rampa:
                continue
            if (x, y, z) in o.b and o.b[x, y, z].name != "minecraft:air" or s is None or s.name.endswith(("_stairs", "_slab")) and s.get("type") != "double" and s.get("type") != "top":
                continue
            anel = [anda(x + dx, h, z + dz) for dx, dz in ANEL]
            if _pedacos(anel) != 1:
                continue
            cheias.add((x, h, z))
            canto = sum((x + dx, z + dz) in vao for dx, dz in DIRS.values()) >= 2
            peca = mourao if mourao is not None and (canto or k % 5 == 0) else guarda
            _por(o, x, y, z, peca(x, y, z) if callable(peca) else S(peca) if isinstance(peca, str) else peca)
            feitos["guarda"] += 1
        for x, y, z in a.onde:
            _longarina(o, i, p, x, y, z, guarda, feitos, cheias)
    return cheias


def _quinas(o, i, p, guarda, feitos):
    """O terceiro mourão vai na célula vazia entre os dois, com uma longarina do material de baixo do vizinho."""
    for a in _achados(i, p, "quina"):
        for x, y, z in a.onde:
            base = next((o.b[q] for dx, dz in DIRS.values() for yy in (y - 1, y - 2) if (q := (x + dx, yy, z + dz)) in o.b and i.f.info(o.b[q])["opaco"]), None)
            if any((x, k, z) in i.pos for k in range(2 * y - 3, 2 * y + 2)):
                continue
            if base is not None and (x, 2 * y - 4, z) not in i.pos and (x, 2 * y - 5, z) not in i.pos:      # com gente passando logo embaixo, só a cerca, presa nas vizinhas
                _por(o, x, y - 1, z, base)
            _por(o, x, y, z, guarda(x, y, z) if callable(guarda) else S(guarda) if isinstance(guarda, str) else guarda)
            feitos["quina"] += 1


def _pedacos(anel) -> int:
    """Em quantos pedaços o passeio em volta de uma célula fica sem ela. Só se anda de lado: o que toca apenas pela quina já era de outro caminho."""
    if all(anel):
        return 1
    n0 = anel.index(False)
    n, conta = 0, False
    for k in range(1, 9):
        q = (n0 + k) % 8
        if anel[q]:
            conta = conta or q % 2 == 0
        else:
            n, conta = n + conta, False
    return n


def _longarina(o, i, p, x, y, z, guarda, feitos, cheias):
    """A coluna vazia ao lado de uma beira que ficou aberta: um bloco do material do piso na altura dele, e a cerca em cima. Não entra onde alguém passa
    por baixo."""
    hs = [(hh, x + dx, z + dz) for dx, dz in DIRS.values() for hh in range(2 * y - 1, 2 * y + 3) if (x + dx, hh, z + dz) in i.ok and (x + dx, hh, z + dz) not in cheias]
    if not hs:
        return
    h, a, b = max(hs)
    yy = (h + 1) // 2 - 1
    if any(o.cheio(x, yy + n, z) for n in (0, 1, 2)) or any((x, k, z) in i.pos for k in range(2 * yy - 3, 2 * yy + 4)):
        return
    s = i.apoio(a, h, b)
    if s is None:
        return
    nome = s.name.removesuffix("_slab").removesuffix("_stairs")
    _por(o, x, yy, z, S(cheio(nome.removeprefix("minecraft:"))) if nome != s.name else s)
    _por(o, x, yy + 1, z, guarda(x, yy + 1, z) if callable(guarda) else S(guarda) if isinstance(guarda, str) else guarda)
    feitos["guarda"] += 1


def _conferir(o, antes, cheias, formas, feitos):
    """O guarda-corpo não pode fechar caminho: anda de novo, e tira as peças que separam o que se alcançava do que deixou de se alcançar."""
    for _ in range(4):
        if not cheias:
            return
        i, _p = andar(o, formas, perto=False)
        perdido = {q for q in antes.ok - i.ok if q not in cheias}
        if len(perdido) < 3:
            return
        perto_de = lambda x, h, z, grupo: sum((x + dx, hh, z + dz) in grupo for dx, dz in ANEL for hh in range(h - 2, h + 3))
        fecham = set()
        while perdido:                                                            # um vão de dois blocos por pedaço perdido, no meio de onde os dois lados mais se tocam
            fila = [perdido.pop()]
            pedaco = set(fila)
            while fila:
                x, h, z = fila.pop()
                for q in [(x + dx, hh, z + dz) for dx, dz in ANEL for hh in range(h - 2, h + 3)]:
                    if q in perdido:
                        perdido.discard(q)
                        pedaco.add(q)
                        fila.append(q)
            if len(pedaco) < 3:
                continue
            notas = {q: min(perto_de(*q, pedaco), perto_de(*q, i.ok)) for q in cheias}
            q = max(sorted(notas), key=notas.get)
            if notas[q] == 0:
                notas = {q: perto_de(*q, pedaco) for q in cheias}
                q = max(sorted(notas), key=notas.get)
            if notas[q]:
                fecham |= {r for r in cheias if abs(r[1] - q[1]) <= 1 and abs(r[0] - q[0]) + abs(r[2] - q[2]) <= 1}
        if not fecham:
            return
        for x, h, z in fecham:
            o.tirar(x, h // 2, z)
            feitos["guarda"] -= 1
        cheias -= fecham


def iluminar(o: Obra, i, minimo=7, alcance=8) -> int:
    """Lanternas de parede onde o chão alcançável está escuro: cada uma no lugar que acende mais chão. Longe de parede, pende do teto."""
    de_bloco, do_ceu = i.campo_de_luz()
    escuro = {p for p in i.piso_dentro if i.apoio(*p) is not None and max(de_bloco(p), do_ceu(p)) < minimo}
    if not escuro:
        return 0
    lugares: dict = {}
    for x, h, z in escuro:
        y = (h + 1) // 2 + 2
        achou = False
        for y in (y, y + 1):                                                     # à altura da mão; se ali a parede é chanfro, um bloco acima
            for d, (dx, dz) in DIRS.items():
                for n in range(0, 6):
                    q, r = (x + dx * n, y, z + dz * n), (x + dx * (n + 1), y, z + dz * (n + 1))
                    if q in i.b:
                        break
                    s = i.b.get(r)
                    if s is not None:
                        if i.f.info(s)["opaco"] and r not in i.terreno and (q[0], y - 1, q[2]) not in i.b:
                            lugares[q] = papel("lanterna_parede", face="wall", facing=OPOSTO[d])
                            achou = True
                        break
            if achou:
                break
        if not achou:                                                            # sem parede por perto: em cima da cerca do corrimão
            y = (h + 1) // 2
            for a in range(x - 2, x + 3):
                for b in range(z - 2, z + 3):
                    for yy in (y, y + 1):
                        s = o.b.get((a, yy, b))
                        if s is not None and s.name.endswith(("_fence", "_wall")) and not any((a, yy + k, b) in i.b for k in (1, 2)):
                            lugares[a, yy + 1, b] = S("lantern", hanging=False, waterlogged=False)
                            achou = True
        if not achou and sum(any((x + dx, hh, z + dz) in i.ok for hh in (h - 1, h, h + 1)) for dx, dz in DIRS.values()) <= 1 and h % 2 == 0:
            lugares[x, h // 2, z] = S("lantern", hanging=False, waterlogged=False)       # o canto sem saída: no chão mesmo
            achou = True
        if not achou:
            y = (h + 1) // 2 + 2
            topo = next((yy for yy in range(y, y + 16) if (x, yy, z) in i.b), None)
            if topo is not None and topo > y and i.f.info(i.b[x, topo, z])["opaco"]:
                lugares[x, max(y, min(topo - 1, y + 2)), z] = topo
    n = 0
    while escuro and lugares:
        def acende(q):
            return sum(1 for a, h, b in escuro if abs(a - q[0]) + abs(h / 2 - q[1]) + abs(b - q[2]) <= alcance)
        q = max(sorted(lugares), key=acende)
        if acende(q) == 0:
            break
        s = lugares.pop(q)
        if isinstance(s, int):
            for yy in range(q[1] + 1, s):
                _por(o, q[0], yy, q[2], S("chain", axis="y", waterlogged=False))
            _por(o, *q, S("lantern", hanging=True, waterlogged=False))
        else:
            _por(o, *q, s)
        escuro = {p for p in escuro if abs(p[0] - q[0]) + abs(p[1] / 2 - q[1]) + abs(p[2] - q[2]) > alcance}
        n += 1
    return n


def acender_alto(o: Obra, i, p, alcance=9) -> int:
    """Lampiões na parede de cima do cômodo alto que some no escuro (regra `breu`): poucos, cada um onde clareia mais parede."""
    from .perto import BREU, BREU_LUZ
    n = 0
    for _, faces, _ in p.breus():
        escuras = [q for q, _, v in faces if v < BREU_LUZ]
        lugares = {}
        for q, d, _ in faces:
            r = (q[0] + d[0], q[1], q[2] + d[2])
            if d[1] == 0 and q not in i.b and (q[0], q[1] - 1, q[2]) not in i.b and (q[0], q[1] + 1, q[2]) not in i.b and i.f.info(i.b[r])["opaco"] and r not in i.terreno:
                lugares[q] = next(OPOSTO[nome] for nome, v in DIRS.items() if v == (d[0], d[2]))
        folga = BREU * 0.5 * len(faces)
        while len(escuras) > folga and lugares:
            perto = lambda q: sum(1 for e in escuras if abs(e[0] - q[0]) + abs(e[1] - q[1]) + abs(e[2] - q[2]) <= alcance)
            q = max(sorted(lugares), key=perto)
            if perto(q) < 12:                                                    # o canto que resta não paga um lampião
                break
            _por(o, *q, papel("lanterna_parede", face="wall", facing=lugares.pop(q)))
            escuras = [e for e in escuras if abs(e[0] - q[0]) + abs(e[1] - q[1]) + abs(e[2] - q[2]) > alcance]
            n += 1
    return n


__all__ = ["arrematar", "andar", "iluminar", "acender_alto", "laje_de"]
