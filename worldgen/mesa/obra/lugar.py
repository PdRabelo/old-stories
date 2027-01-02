"""A obra no lugar (E4, sessão 2): a construção aprovada no E2 roda de novo no chão de verdade da vitrine.

As construções são programas, não templates. No lugar:

1. **prova** (`preparar`): a obra roda como no E2, com o terreno de teste. Daí saem a pegada (as colunas que ela
   ocupa) e o chão do desenho (`o.chao_teste`), que é o chão para o qual ela foi pensada e aprovada.
2. **assento** (`assentar`, dentro do `terreno.montar`, depois da água): acha o y do piso que melhor casa o chão
   do desenho com o do lugar (a mediana da diferença; na palafita, o nível da água do rio) e acerta o relevo em
   volta: na pegada e até 2 blocos dela o chão vira o do desenho; daí até 10 blocos ele emenda no chão do lugar
   (rampa, aterro, corte). Coluna molhada não é mexida. Quanto o chão teve de mudar vira aviso.
3. **obra** (`construir_no_lugar`): o mesmo arquivo roda de novo com o `encaixe.LUGAR` ligado: o chão é o do
   jogo (o `chao.y` final), e fundação, patamar, escada de barranco e estacas se ajustam a ele.

Coordenadas: a obra tem x leste, z sul, porta para o sul na rotação 0; a rotação gira no sentido horário visto
de cima, (x, z) -> (-z, x) a cada 90 graus, como a página (`roda` em mesa.js) e o `Template.rotated`.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

from osw.build.template import rotate_state

from . import construir, template
from . import encaixe
from .kit import AR, S

ENCOSTA = 2          # até onde o chão vira o do desenho em volta da pegada (blocos)
EMENDA = 8           # e em quantos blocos depois disso ele emenda no chão do lugar
FOGE_AVISO = 3       # corte ou aterro maior que isto em 10% da pegada vira aviso (e a IA procura lugar melhor)
DECORA = ("minecraft:grass_block", "minecraft:dirt", "minecraft:stone", "minecraft:water")


def girar(x: int, z: int, rot: int) -> tuple[int, int]:
    for _ in range((rot // 90) % 4):
        x, z = -z, x
    return x, z


def girar_estado(s, rot: int):
    for _ in range((rot // 90) % 4):
        s = rotate_state(s)
    return s


@dataclass
class NoLugar:
    marca: str
    id: str
    arquivo: Path
    pos: tuple[int, int]                 # coordenada local da vitrine da origem da obra
    rot: int
    pegada: set = field(default_factory=set)         # colunas (x, z) da obra com bloco
    teste: dict = field(default_factory=dict)        # (x, z) da obra -> y do chão do desenho
    agua_teste: set = field(default_factory=set)     # colunas com água no desenho (palafita)
    nivel_agua: int | None = None                    # y local da superfície da água no desenho
    y0: int | None = None                            # y do mundo do y=0 da obra (o piso)
    avisos: list = field(default_factory=list)
    foge: tuple[float, float] = (0.0, 0.0)           # (média, percentil 90) do corte/aterro na pegada
    sugestao: dict | None = None                     # lugar melhor achado perto: {pos, rot, nota, motivo}
    blocos: dict = field(default_factory=dict)       # (x, y, z) local da vitrine, y do mundo -> State
    inspecao: list = field(default_factory=list)

    def na_vitrine(self, x: int, z: int) -> tuple[int, int]:
        rx, rz = girar(x, z, self.rot)
        return self.pos[0] + rx, self.pos[1] + rz

    def pegada_vitrine(self) -> set:
        return {self.na_vitrine(x, z) for x, z in self.pegada}


def preparar(arquivo: Path, marca: dict) -> NoLugar:
    """A prova: roda a obra com o terreno de teste e guarda a pegada e o chão do desenho."""
    o, _ = construir(arquivo)
    nl = NoLugar(marca=marca["id"], id=arquivo.stem, arquivo=arquivo,
                 pos=(int(marca["pontos"][0][0]), int(marca["pontos"][0][1])), rot=int(marca.get("rotacao", 0)))
    nl.pegada = {(x, z) for (x, y, z), s in o.b.items() if s.name != AR}
    teste = getattr(o, "chao_teste", None)
    if not teste:                                   # obra sem terreno de teste: o chão plano da bancada (-1)
        xs = [x for x, _ in nl.pegada]
        zs = [z for _, z in nl.pegada]
        teste = {(x, z): -1 for x in range(min(xs) - 12, max(xs) + 13) for z in range(min(zs) - 12, max(zs) + 13)}
    nl.teste = dict(teste)
    if getattr(o, "nivel_agua", None) is not None:
        nl.nivel_agua = int(o.nivel_agua)
        nl.agua_teste = set(getattr(o, "agua", set()))
    return nl


def _dist_pegada(nl: NoLugar, celulas: list) -> np.ndarray:
    """Distância (blocos) de cada célula da obra à pegada (força bruta em blocos de 4096: sem scipy)."""
    peg = np.array(sorted(nl.pegada), dtype=np.float64)
    cel = np.array(celulas, dtype=np.float64)
    out = np.empty(len(cel))
    for i in range(0, len(cel), 4096):
        c = cel[i:i + 4096]
        d = np.min((c[:, None, 0] - peg[None, :, 0]) ** 2 + (c[:, None, 1] - peg[None, :, 1]) ** 2, axis=1)
        out[i:i + 4096] = np.sqrt(d)
    return out


def _encaixe(nl: NoLugar, chao, topo_agua, pos, rot, cels, teste, agua_t):
    """Quanto a obra casa com o lugar em (pos, rot): (nota, y0, fração da água que cai na água, p90 do corte e
    aterro). Nota menor é melhor."""
    tz, tx = chao.shape
    xs, zs = cels[:, 0], cels[:, 1]
    for _ in range((rot // 90) % 4):
        xs, zs = -zs, xs
    vx, vz = xs + pos[0], zs + pos[1]
    ok = (vx >= 0) & (vx < tx) & (vz >= 0) & (vz < tz)
    if not ok.all():
        return 1e9, 0, 0.0, 0.0
    R = chao[vz, vx]
    W = topo_agua[vz, vx]
    molh = W > R
    frac = 1.0
    y0 = None
    if agua_t.any():
        cai = agua_t & molh
        frac = cai.sum() / agua_t.sum()
        if frac >= 0.3:
            y0 = int(round(float(np.median(W[cai])))) - nl.nivel_agua
    seca = ~molh & ~agua_t
    if not seca.any():
        return 1e8, 0, frac, 0.0
    if y0 is None:
        y0 = int(round(float(np.median(R[seca] - teste[seca]))))
    p90 = float(np.percentile(np.abs(R[seca] - teste[seca] - y0), 90))
    nota = p90 + (10.0 * (1.0 - frac) if agua_t.any() else 0.0) + 8.0 * float((molh & ~agua_t).mean())
    return nota, y0, float(frac), p90


def procurar(nl: NoLugar, chao, topo_agua, raio: int = 24, passo: int = 2) -> dict | None:
    """Um lugar melhor perto (deslocamento até `raio` blocos, as 4 rotações), se houver um bem melhor."""
    peg = sorted(c for c in nl.pegada if c in nl.teste)
    if not peg:
        return None
    cels = np.array(peg, dtype=np.int64)
    teste = np.array([nl.teste[c] for c in peg], dtype=np.float64)
    agua_t = np.array([c in nl.agua_teste for c in peg])
    atual = _encaixe(nl, chao, topo_agua, nl.pos, nl.rot, cels, teste, agua_t)
    melhor = (atual[0], nl.pos, nl.rot, atual)
    for rot in (0, 90, 180, 270):
        for dx in range(-raio, raio + 1, passo):
            for dz in range(-raio, raio + 1, passo):
                if dx * dx + dz * dz > raio * raio:
                    continue
                pos = (nl.pos[0] + dx, nl.pos[1] + dz)
                r = _encaixe(nl, chao, topo_agua, pos, rot, cels, teste, agua_t)
                # um pouco de preferência pelo lugar e pela rotação que o usuário escolheu
                nota = r[0] + 0.03 * np.hypot(dx, dz) + (0.4 if rot != nl.rot else 0.0)
                if nota < melhor[0]:
                    melhor = (nota, pos, rot, r)
    if melhor[1] == nl.pos and melhor[2] == nl.rot or melhor[0] > 0.7 * atual[0] - 0.5:
        return None
    _, pos, rot, r = melhor
    motivo = (f"corte/aterro p90 {atual[3]:.0f} -> {r[3]:.0f} blocos" +
              (f"; água {100 * atual[2]:.0f}% -> {100 * r[2]:.0f}%" if agua_t.any() else ""))
    return {"pos": [int(pos[0]), int(pos[1])], "rot": int(rot), "nota": round(float(r[0]), 2), "motivo": motivo}


def assentar(nl: NoLugar, h: np.ndarray, nivel: np.ndarray, nivel_do_mar: int) -> None:
    """Acha o y do piso e acerta o relevo (h = primeiro ar, [z, x], grade fina da vitrine) em volta da obra."""
    tz, tx = h.shape
    chao = np.ceil(h - 0.5) - 1
    topo_agua = np.maximum(nivel, nivel_do_mar - 1)
    celulas = sorted(nl.teste)
    vit = [nl.na_vitrine(x, z) for x, z in celulas]
    dentro = [(0 <= vx < tx and 0 <= vz < tz) for vx, vz in vit]
    if not all(dentro[i] for i, c in enumerate(celulas) if c in nl.pegada):
        nl.avisos.append("a obra sai da vitrine")
    R = {c: int(chao[vz, vx]) for c, (vx, vz), ok in zip(celulas, vit, dentro) if ok}
    W = {c: float(topo_agua[vz, vx]) for c, (vx, vz), ok in zip(celulas, vit, dentro) if ok}
    molhado = {c for c in R if W[c] > R[c]}

    y0 = None
    if nl.nivel_agua is not None and nl.agua_teste:
        cai = [c for c in nl.agua_teste if c in molhado]
        frac = len(cai) / max(len(nl.agua_teste), 1)
        if frac >= 0.3:
            y0 = int(round(float(np.median([W[c] for c in cai])))) - nl.nivel_agua
            if frac < 0.6:
                nl.avisos.append(f"só {100 * frac:.0f}% da água do desenho cai na água do lugar")
        else:
            nl.avisos.append(f"a obra pede água e cai em terra seca ({100 * frac:.0f}% da água do desenho no rio)")
    seca = [c for c in nl.pegada if c in R and c not in molhado and c not in nl.agua_teste]
    if y0 is None:
        if not seca:
            nl.avisos.append("a pegada inteira cai na água")
            seca = [c for c in nl.pegada if c in R]
        y0 = int(round(float(np.median([R[c] - nl.teste[c] for c in seca if c in nl.teste]))))
    nl.y0 = y0
    if seca:
        foge = np.array([abs(R[c] - (nl.teste[c] + y0)) for c in seca if c in nl.teste], dtype=np.float64)
        nl.foge = (float(foge.mean()), float(np.percentile(foge, 90)))
        if nl.foge[1] > FOGE_AVISO:
            nl.avisos.append(f"o chão sob a obra foge do desenho: 10% da pegada com corte ou aterro de "
                             f"{nl.foge[1]:.0f}+ blocos (média {nl.foge[0]:.1f}); o acerto em volta cobre, mas "
                             f"mover, girar ou nivelar fica melhor")
    molhado_peg = [c for c in nl.pegada if c in molhado and c not in nl.agua_teste]
    if len(molhado_peg) > 0.1 * max(len(nl.pegada), 1):
        nl.avisos.append(f"{len(molhado_peg)} coluna(s) da pegada caem na água do lugar")

    if nl.avisos:
        nl.sugestao = procurar(nl, chao, topo_agua)
    # o acerto do relevo: o chão do desenho na pegada e em volta, emendando no do lugar
    d = _dist_pegada(nl, celulas)
    for (c, (vx, vz), ok, dist) in zip(celulas, vit, dentro, d):
        if not ok or c in molhado or c in nl.agua_teste or dist > ENCOSTA + EMENDA:
            continue
        t = (dist - ENCOSTA) / EMENDA
        w = 1.0 if t <= 0 else 1.0 - t * t * (3 - 2 * t)
        alvo = nl.teste[c] + y0 + 1.0
        h[vz, vx] = h[vz, vx] + (alvo - h[vz, vx]) * w


class _Lugar:
    """O chão do lugar no y local da obra, para o encaixe.LUGAR."""

    def __init__(self, nl: NoLugar, chao_y: np.ndarray, topo_agua: np.ndarray):
        self.nl, self.y, self.a = nl, chao_y, topo_agua
        self.tz, self.tx = chao_y.shape

    def _v(self, x, z):
        vx, vz = self.nl.na_vitrine(x, z)
        return (vx, vz) if 0 <= vx < self.tx and 0 <= vz < self.tz else None

    def chao(self, x, z):
        v = self._v(x, z)
        return None if v is None else int(self.y[v[1], v[0]]) - self.nl.y0

    def molhado(self, x, z):
        v = self._v(x, z)
        return v is not None and self.a[v[1], v[0]] > self.y[v[1], v[0]]


def construir_no_lugar(nl: NoLugar, chao_y: np.ndarray, topo_agua: np.ndarray, inspecionar: bool = True) -> None:
    """A obra no chão do jogo (chao_y = y do bloco de cima, [z, x]; topo_agua = y da água de cima). Preenche
    nl.blocos (coordenada local da vitrine, y do mundo; o ar vai junto: ele corta o morro e limpa os cômodos)."""
    encaixe.LUGAR = _Lugar(nl, chao_y, topo_agua)
    try:
        o, _ = construir(nl.arquivo)
    finally:
        encaixe.LUGAR = None
    t = template(o)
    # o chão que a obra veste (areia da prainha, cascalho, terra batida do terreiro) vai junto; grama, terra,
    # pedra e água ficam as do lugar
    for (x, y, z), s in o.terreno.items():
        if s.name not in DECORA and o.chao.get((x, z)) == y and (x, y, z) not in t.blocks:
            t.blocks[(x, y, z)] = s
    nl.blocos = {}
    for (x, y, z), s in t.blocks.items():
        vx, vz = nl.na_vitrine(x, z)
        nl.blocos[(vx, y + nl.y0, vz)] = girar_estado(s, nl.rot)
    if inspecionar:
        try:
            from .inspetor import inspecionar as insp
            from mesa.olho.recursos import Recursos, SemRecurso
            try:
                rec = Recursos()
            except SemRecurso:
                rec = None
            from .perto import modo
            nl.inspecao = [f"{a.texto} ({a.chave})" for a in insp(o, rec, modo(nl.arquivo)).avisos]
        except Exception as e:              # noqa: BLE001 - o inspetor não pode derrubar a construção
            nl.inspecao = [f"inspetor falhou: {type(e).__name__}: {e}"]


# ================================================================== o lote (E4b): a obra escrita para o chão real

# Quem roda a obra no `mesa construir` põe aqui uma função id -> Sitio (o chão do jogo daquela montagem). Sem ela,
# `no_lugar` lê o lugar guardado (out/terreno/lugar/<vitrine>) e a posição do construcoes/<id>.yaml.
CONTEXTO = None
_GUARDADO = None            # (mtime, lugar guardado) para não reler a cada obra


class Sitio:
    """O chão real em volta de uma obra de lote, nas coordenadas locais dela (x leste, z sul, y=0 o piso).

    Ao contrário da obra pronta (que roda no terreno de teste e depois é assentada), a obra de lote lê o lugar
    desde o começo: o y do piso sai do chão de verdade, e fundação, patamar, escada de barranco e estacas leem
    `o.g(x, z)`, que é o chão do lugar. Nada do relevo em volta é mexido: só o que a obra põe (patamar, arrimo,
    corte) muda o chão.

    c: terreno.chao.Chao (ou qualquer objeto com y, agua [z, x]; paleta/topo/ingreme são opcionais);
    pos: a origem da obra na vitrine; rot: 0/90/180/270 (horário, porta para o sul na 0); y0: o y do mundo do
    piso (y=0 da obra). Sem y0: 1 acima do chão na origem (`assentar` acerta)."""

    def __init__(self, c, pos, rot=0, y0=None, arv=None, id="", vizinhos=()):
        self.c, self.pos, self.rot, self.arv, self.id = c, (int(pos[0]), int(pos[1])), int(rot) % 360, arv, id
        self.tz, self.tx = c.y.shape
        self.vizinhos = list(vizinhos)                   # [(id, (x, z) na vitrine, rot)] das outras obras do lote
        self.terreno0: dict = {}
        self.lido = [self.pos[0], self.pos[1], self.pos[0], self.pos[1]]     # a caixa da vitrine que a obra olhou (obra/guardada.py)
        self.mata = -1                                   # até que raio ela perguntou pelas árvores
        self.y0 = 0
        self.y0 = int(y0) if y0 is not None else int(self.chao_mundo(0, 0) or 63) + 1

    # ------------------------------------------------------------ coordenadas
    def vit(self, x, z) -> tuple[int, int]:
        """(x, z) da obra -> coluna da vitrine."""
        rx, rz = girar(int(x), int(z), self.rot)
        vx, vz = self.pos[0] + rx, self.pos[1] + rz
        c = self.lido
        if vx < c[0]:
            c[0] = vx
        elif vx > c[2]:
            c[2] = vx
        if vz < c[1]:
            c[1] = vz
        elif vz > c[3]:
            c[3] = vz
        return vx, vz

    def _ok(self, vx, vz) -> bool:
        return 0 <= vx < self.tx and 0 <= vz < self.tz

    def chao_mundo(self, x, z) -> int | None:
        vx, vz = self.vit(x, z)
        return int(self.c.y[vz, vx]) if self._ok(vx, vz) else None

    def chao(self, x, z) -> int | None:
        """O y (local da obra) do bloco de cima do chão na coluna; None fora da vitrine."""
        y = self.chao_mundo(x, z)
        return None if y is None else y - self.y0

    def molhado(self, x, z) -> bool:
        vx, vz = self.vit(x, z)
        return self._ok(vx, vz) and bool(self.c.agua[vz, vx] > self.c.y[vz, vx])

    def agua(self, x, z) -> int | None:
        """O y (local) da água de cima na coluna, ou None se é seco."""
        vx, vz = self.vit(x, z)
        if not self._ok(vx, vz) or self.c.agua[vz, vx] <= self.c.y[vz, vx]:
            return None
        return int(self.c.agua[vz, vx]) - self.y0

    def topo(self, x, z) -> str:
        """O bloco de cima do lugar na coluna (o que o jogo e o chão por área põem)."""
        vx, vz = self.vit(x, z)
        if not self._ok(vx, vz):
            return "minecraft:grass_block"
        if getattr(self.c, "ingreme", None) is not None and self.c.ingreme[vz, vx]:
            return "minecraft:stone"
        pal, tp = getattr(self.c, "paleta", None), getattr(self.c, "topo", None)
        return pal[int(tp[vz, vx])] if pal and tp is not None else "minecraft:grass_block"

    # ------------------------------------------------------------ assentar e vestir
    def assentar(self, x0, x1, z0, z1, como: str = "mediana", acima: int = 1) -> int:
        """Escolhe o y do piso pelo chão de verdade na caixa (inclusiva, coordenadas da obra): `como` = mediana,
        min, max, p25 ou p75; o piso fica `acima` blocos acima disso. Só a coluna seca conta. Devolve o y do
        mundo. Chame antes do `vestir` (o chão local é relativo ao piso)."""
        ys = [self.chao_mundo(x, z) for x in range(min(x0, x1), max(x0, x1) + 1)
              for z in range(min(z0, z1), max(z0, z1) + 1) if not self.molhado(x, z)]
        ys = [y for y in ys if y is not None]
        if not ys:
            raise ValueError(f"{self.id}: nenhuma coluna seca na caixa ({x0}..{x1}, {z0}..{z1})")
        f = {"mediana": np.median, "min": np.min, "max": np.max,
             "p25": lambda a: np.percentile(a, 25), "p75": lambda a: np.percentile(a, 75)}[como]
        self.y0 = int(round(float(f(np.array(ys))))) + acima
        return self.y0

    def vestir(self, o, x0, x1, z0, z1, fundo: int | None = None) -> None:
        """O chão real em volta da obra vira o.chao (y local por coluna) e o.terreno (os blocos de vista, com a
        água), na caixa (inclusiva). É o `terreno_de_teste` do lote: a folha e o inspetor veem o lugar de verdade.
        o.chao_teste fica igual (a obra não tem outro chão de desenho)."""
        from mesa.terreno.chao import SOB
        o.lugar = self
        o.agua_real = set()
        cols = {}
        for x in range(min(x0, x1), max(x0, x1) + 1):
            for z in range(min(z0, z1), max(z0, z1) + 1):
                g = self.chao(x, z)
                if g is not None:
                    cols[(x, z)] = g
        if not cols:
            raise ValueError(f"{self.id}: a caixa do chão cai fora da vitrine")
        if fundo is None:
            fundo = min(cols.values()) - 2
        for (x, z), g in cols.items():
            o.chao[(x, z)] = g
            top = self.topo(x, z)
            curto = top.split(":")[1]
            o.terreno[(x, g, z)] = S(curto, snowy=False) if curto in ("grass_block", "podzol") else S(curto)
            sob = SOB.get(top, top if curto in ("stone", "andesite") else "minecraft:dirt")
            for y in range(g - 1, max(fundo, g - 4) - 1, -1):
                o.terreno[(x, y, z)] = S(sob.split(":")[1])
            for y in range(g - 4, fundo - 1, -1):
                o.terreno[(x, y, z)] = S("stone")
            a = self.agua(x, z)
            if a is not None:
                o.agua_real.add((x, z))
                for y in range(g + 1, a + 1):
                    o.terreno[(x, y, z)] = S("water", level=0)
        o.chao_teste = dict(o.chao)
        self.terreno0 = dict(o.terreno)

    # ------------------------------------------------------------ vizinhança
    def arvores(self, raio: int = 32) -> list[dict]:
        """As árvores do lugar até `raio` blocos da origem, em coordenadas da obra (a obra decide se fica perto
        delas; no `construir`, árvore não nasce a 3 blocos da pegada)."""
        out = []
        self.mata = max(self.mata, raio)
        if self.arv is None:
            return out
        inv = (360 - self.rot) % 360
        for a in self.arv.plantadas:
            dx, dz = a.x - self.pos[0], a.z - self.pos[1]
            if dx * dx + dz * dz > raio * raio:
                continue
            x, z = girar(dx, dz, inv)
            out.append({"x": x, "z": z, "y": a.y - self.y0, "especie": a.especie})
        return out

    def resumo(self) -> str:
        return (f"{self.id or 'obra'} no lugar: origem {self.pos} (vitrine), rotação {self.rot}, piso no y "
                f"{self.y0} do mundo")


def _vitrine_do_yaml(arq) -> str:
    """O id da vitrine dona de construcoes/<id>.yaml (o vitrine.yaml duas pastas acima)."""
    import yaml
    pasta = Path(arq).parent.parent
    if (pasta / "distrito.yaml").exists():               # a obra mora num distrito da vitrine
        pasta = pasta.parent.parent
    cfg = yaml.safe_load((pasta / "vitrine.yaml").read_text(encoding="utf-8")) or {}
    return str(cfg.get("id") or pasta.name)


def _yaml_da_obra(oid: str):
    """O construcoes/<id>.yaml da obra que está rodando (pelo arquivo que o `construir` carregou)."""
    import yaml
    from . import ARQUIVO
    arqs = []
    if ARQUIVO is not None:
        arqs.append(Path(ARQUIVO).with_suffix(".yaml"))
    raiz = Path(__file__).resolve().parents[2] / "vitrines"
    arqs += sorted(raiz.glob(f"*/construcoes/{oid}.yaml")) + sorted(raiz.glob(f"*/distritos/*/construcoes/{oid}.yaml"))
    for a in arqs:
        if a.exists():
            return a, yaml.safe_load(a.read_text(encoding="utf-8")) or {}
    raise FileNotFoundError(f"{oid}: sem construcoes/{oid}.yaml (a obra de lote lê a posição dali)")


def _vizinhos(arq: Path, d: dict) -> list:
    import yaml
    out = []
    for p in sorted(arq.parent.glob("*.yaml")):
        if p == arq:
            continue
        e = yaml.safe_load(p.read_text(encoding="utf-8")) or {}
        if e.get("lugar") and e.get("lugar") == d.get("lugar") and e.get("posicao"):
            out.append((e.get("id"), (e["posicao"]["x"], e["posicao"]["z"]), e.get("rotacao", 0)))
    return out


def sitio_do_guardado(oid: str) -> Sitio:
    """O Sitio de uma obra de lote fora do `mesa construir`: posição do yaml, chão do lugar guardado."""
    global _GUARDADO
    from mesa.terreno import guardado
    arq, d = _yaml_da_obra(oid)
    pos = d.get("posicao")
    if not pos:
        raise ValueError(f"{oid}: o yaml não tem posicao (aceite a implantação e rode `mesa lote <id> posicoes`)")
    vit = _vitrine_do_yaml(arq)
    if not guardado.existe(vit):
        raise FileNotFoundError(f"sem o lugar guardado da vitrine {vit} (out/terreno/lugar/{vit}): rode "
                                f"'python -m mesa --vitrine {vit} terreno --sem-regiao' uma vez")
    mt = (vit, guardado.quando(vit))
    if _GUARDADO is None or _GUARDADO[0] != mt:
        _GUARDADO = (mt, guardado.carregar(vit))
    c, arv, _, _ = _GUARDADO[1]
    return Sitio(c, (pos["x"], pos["z"]), d.get("rotacao", 0), pos.get("y"), arv, oid, _vizinhos(arq, d))


def no_lugar(o, piso: int | None = None) -> Sitio:
    """O chão de verdade para a obra de lote: `L = no_lugar(o)`, depois `L.assentar(...)` e `L.vestir(o, ...)`.
    No `mesa construir` o chão é o da montagem; fora dele, o do lugar guardado. piso: o y do mundo do y=0."""
    s = CONTEXTO(o.id) if CONTEXTO is not None else sitio_do_guardado(o.id)
    if piso is not None:
        s.y0 = int(piso)
    o.lugar = s
    return s


@dataclass
class ObraDeLote:
    """Uma obra de lote no `mesa construir`: só vai com o lote aprovado (terreno/marcas.py)."""
    id: str
    arquivo: Path
    lote: str
    pos: tuple[int, int]
    rot: int
    y0: int | None = None
    pegada: set = field(default_factory=set)        # colunas da vitrine
    blocos: dict = field(default_factory=dict)      # (x, y, z) vitrine, y do mundo -> State (ar incluído)
    inspecao: list = field(default_factory=list)
    piso: int | None = None                         # o y do mundo do piso que a obra escolheu
    postos: list = field(default_factory=list)      # onde os moradores ficam, em coordenada da obra (mesa/postos.py)


def rodar_de_lote(ol: ObraDeLote, c, arv=None, inspecionar: bool = False):
    """Roda a obra de lote no chão `c` (y, agua [z, x]) e preenche a pegada e os blocos (coordenada da vitrine,
    y do mundo, estados girados). O que vai: o que a obra pôs (com o ar dos cortes) e o chão que ela mudou.
    Devolve a Obra (para a folha)."""
    global CONTEXTO
    antes = CONTEXTO
    sitios = {}

    def ctx(oid):
        s = Sitio(c, ol.pos, ol.rot, ol.y0, arv, oid)
        sitios[oid] = s
        return s
    CONTEXTO = ctx
    try:
        o, acabada = construir(ol.arquivo)
    finally:
        CONTEXTO = antes
    s = getattr(o, "lugar", None) or sitios.get(o.id)
    if s is None:
        raise ValueError(f"{ol.id}: a obra não chamou no_lugar(o): obra de lote precisa ler o chão real")
    t = template(o)
    for p, st in o.terreno.items():                 # o chão que a obra mudou (trilha, cascalho, terra batida)
        if p not in t.blocks and s.terreno0.get(p) != st and st.name != AR:
            t.blocks[p] = st
    ol.piso = s.y0
    ol.blocos, ol.pegada = {}, set()
    for (x, y, z), st in t.blocks.items():
        vx, vz = s.vit(x, z)
        ol.blocos[(vx, y + s.y0, vz)] = girar_estado(st, s.rot)
        if st.name != AR:
            ol.pegada.add((vx, vz))
    from ..postos import postos_locais
    ol.postos = postos_locais(o, acabada)
    o.lugar = s
    if inspecionar:
        ol.inspecao = avisos_de(o, ol.arquivo)
    return o


def avisos_de(o: Obra, arquivo) -> list[str]:
    """O inspetor na obra já rodada no lugar. Não derruba a construção: a falha dele vira aviso."""
    try:
        from mesa.olho.recursos import Recursos, SemRecurso
        from .inspetor import inspecionar as insp
        from .perto import modo
        try:
            rec = Recursos()
        except SemRecurso:
            rec = None
        return [f"{a.texto} ({a.chave})" for a in insp(o, rec, modo(arquivo)).avisos]
    except Exception as e:              # noqa: BLE001 - o inspetor não pode derrubar a construção
        return [f"inspetor falhou: {type(e).__name__}: {e}"]


def _avisos_guardados(caminho: str, arquivo) -> list[str]:
    import pickle
    with open(caminho, "rb") as f:
        return avisos_de(pickle.load(f), arquivo)


class _Area(frozenset):
    """A área que a obra deu por função, já respondida para cada coluna: a função não viaja de um processo para outro, a resposta sim."""

    def __call__(self, x, z) -> bool:
        return (x, z) in self


def _para_viagem(o: Obra) -> Obra:
    """A obra sem o chão da vitrine inteira atrás dela (`lugar`, centenas de MB que o inspetor não olha) e com as áreas respondidas."""
    from copy import copy
    from dataclasses import replace
    colunas = {(x, z) for x, _, z in o.b} | {(x, z) for x, _, z in o.terreno}
    area = lambda f: _Area(c for c in colunas if f(*c)) if callable(f) and not isinstance(f, _Area) else f
    q = copy(o)
    q.lugar = None
    q.vidas = [replace(v, area=area(v.area)) for v in o.vidas]
    q.de_ver = [(caixa, motivo, area(onde)) for caixa, motivo, onde in o.de_ver]
    return q


def inspecionar_todas(pares, processos: int = 5) -> None:
    """pares: [(ObraDeLote, Obra), ...]. O inspetor de cada uma num processo: nenhuma olha para a outra. A que não puder viajar passa aqui mesmo."""
    import pickle
    import tempfile
    from concurrent.futures import ProcessPoolExecutor
    from pathlib import Path
    with tempfile.TemporaryDirectory(prefix="mesa_insp_") as pasta:
        vao, aqui = [], []
        for i, (ol, o) in enumerate(pares):
            try:
                dados = pickle.dumps(_para_viagem(o), protocol=pickle.HIGHEST_PROTOCOL)
            except Exception:           # noqa: BLE001
                aqui.append((ol, o))
                continue
            p = Path(pasta) / f"{i}.pkl"
            p.write_bytes(dados)
            vao.append((ol, str(p), len(dados)))
        vao.sort(key=lambda t: -t[2])                         # a maior primeiro: ninguém espera por ela no fim
        if len(vao) > 2:
            with ProcessPoolExecutor(min(processos, len(vao))) as ex:
                fut = [(ol, ex.submit(_avisos_guardados, p, ol.arquivo)) for ol, p, _ in vao]
                for ol, o in aqui:
                    ol.inspecao = avisos_de(o, ol.arquivo)
                for ol, f in fut:
                    ol.inspecao = f.result()
        else:
            por = {id(ol): o for ol, o in pares}
            for ol in [t[0] for t in vao] + [t[0] for t in aqui]:
                ol.inspecao = avisos_de(por[id(ol)], ol.arquivo)
