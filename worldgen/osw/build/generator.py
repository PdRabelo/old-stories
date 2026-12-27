"""Gerador de construções: estilo (visual, por cultura) + arquétipo (função), em 9 passos sobre a grade 3D.

Coordenadas locais antes de girar: x = largura (frente), z = profundidade, frente (porta) no lado norte
(z = 0), a rua fica em z < 0. A camada y = 0 é o piso, no y do chão do lote; a fundação fica abaixo.

Passos:
  1. footprint dentro do lote          6. chaminé, varanda, anexo, forja aberta
  2. fundação e piso                   7. interior: props do arquétipo encostados nas paredes
  3. paredes, estrutura e andares      8. desgaste e detalhe (variantes, floreiras, lanternas)
  4. aberturas (porta, janelas)        9. solver de formas (escadas, cercas, vidraças, muros)
  5. telhado (duas águas, quatro águas ou meia-água)

Tudo vem do estilo e do arquétipo (YAML). A variação vem dos parâmetros sorteados com a seed do lote.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from ..core.seeds import Rng
from .shapes import solve
from .template import AIR, State, Template

FOUNDATION_DEPTH = 3
ROTATION_FOR_FACING = {"north": 0, "east": 1, "south": 2, "west": 3}


@dataclass
class BuildResult:
    template: Template
    floor_offset: int                       # camada do template (normalizado) que fica no chão do lote
    anchors: dict = field(default_factory=dict)   # nome -> (x, y, z) local, y relativo ao piso
    params: dict = field(default_factory=dict)


class Palette:
    """Papéis do estilo -> blocos. Um papel pode ser um id, ou uma lista [[id, peso], ...]."""

    def __init__(self, style: dict, rng: Rng):
        self.roles = style["roles"]
        self.rng = rng

    def has(self, role):
        return role in self.roles

    def __call__(self, role, fallback=None) -> str:
        v = self.roles.get(role, self.roles.get(fallback) if fallback else None)
        if v is None:
            raise KeyError(f"o estilo não tem o papel '{role}'")
        if isinstance(v, list):
            return self.rng.weighted([(n, w) for n, w in v])
        return v

    def fixed(self, role, fallback=None) -> str:
        """Mesmo bloco em toda a construção (o primeiro da lista)."""
        v = self.roles.get(role, self.roles.get(fallback) if fallback else None)
        if v is None:
            raise KeyError(f"o estilo não tem o papel '{role}'")
        return v[0][0] if isinstance(v, list) else v


def _pick_range(rng, r):
    if isinstance(r, (int, float)):
        return int(r)
    return rng.int_between(int(r[0]), int(r[1]))


def _stairs(name, facing, half="bottom"):
    return State.of(name, facing=facing, half=half, shape="straight", waterlogged=False)


def _slab(name, kind="bottom"):
    return State.of(name, type=kind, waterlogged=False)


PILLAR_HINTS = ("_log", "_wood", "_stem", "_hyphae", "pillar", "basalt", "hay_block", "bone_block", "bamboo_block")


def _pillar(name, axis="y"):
    """Bloco de estrutura: só tronco e pilar têm eixo (arenito, tijolo e prancha não)."""
    if any(h in name for h in PILLAR_HINTS):
        return State.of(name, axis=axis)
    return State(name)


ROOF_SHAPES = ("gable", "hip", "shed", "flat", "dome")


class Builder:
    def __init__(self, style: dict, arch: dict, rng: Rng, max_w: int, max_d: int):
        self.style, self.arch, self.rng = style, arch, rng
        self.p = Palette(style, rng)
        self.t = Template()
        self.anchors = {}
        self.max_w, self.max_d = max_w, max_d
        self.reserved_cells = set()     # (x, z) do térreo que o interior não pode ocupar
        self.rects = []                 # (x0, z0, w, d) de cada piso (casa, anexo): onde vão as estacas
        self.H = 0                      # altura das palafitas (0 = casa no chão)

    # ---------------------------------------------------------------- utilidades
    def set(self, x, y, z, s):
        self.t.set(x, y, z, s)

    def get(self, x, y, z):
        return self.t.get(x, y, z)

    def is_empty(self, x, y, z):
        s = self.get(x, y, z)
        return s is None or s.name == AIR

    # ---------------------------------------------------------------- 1. footprint
    def footprint(self):
        a, rng = self.arch, self.rng
        fw, fd = a["footprint"]["width"], a["footprint"]["depth"]
        over = int(self.style.get("roof", {}).get("overhang", 1))
        annex = a.get("annex")
        self.annex = None
        reserve_side = 0
        if annex and rng.chance(float(annex.get("chance", 1.0))):
            aw = _pick_range(rng, annex["width"])
            reserve_side = aw
            self.annex = {"w": aw, "d": _pick_range(rng, annex["depth"]),
                          "side": rng.pick(annex.get("side", ["left", "right"])), "kind": annex.get("kind", "room")}
        porch = a.get("porch")
        self.porch = bool(porch) and rng.chance(float(porch.get("chance", 1.0)))
        # palafitas (estilo): a casa sobe `stilts.height` blocos, com escada na frente e sem varanda
        st = self.style.get("stilts")
        self.H = 0
        if st and not a.get("no_stilts") and rng.chance(float(st.get("chance", 1.0))):
            self.H = _pick_range(rng, st.get("height", [2, 3]))
            self.porch = False
        front = 1 + (2 if self.porch else 0)    # degrau / varanda na frente
        wmax = min(fw[1], self.max_w - 2 * over - reserve_side)
        dmax = min(fd[1], self.max_d - over - front - 1)
        if wmax < fw[0] or dmax < fd[0]:
            if self.annex:      # tenta sem o anexo
                self.annex = None
                wmax = min(fw[1], self.max_w - 2 * over)
            if self.porch and dmax < fd[0]:
                self.porch = False
                dmax = min(fd[1], self.max_d - over - 2)
        if wmax < fw[0] or dmax < fd[0]:
            raise ValueError(f"lote pequeno demais para {a['id']}: cabe {self.max_w}x{self.max_d}")
        self.W = rng.int_between(fw[0], wmax)
        self.D = rng.int_between(fd[0], dmax)
        self.S = int(rng.pick(self.style.get("storey_height", [4])))
        self.N = _pick_range(rng, a.get("storeys", [1, 1]))
        self.over = over

    # ---------------------------------------------------------------- 2. fundação e piso
    def foundation(self, x0, z0, w, d, floor_role="floor"):
        """Com palafitas não há fundação embaixo do piso: as estacas vêm no fim (`stilt_posts`)."""
        F = 0 if self.H else FOUNDATION_DEPTH
        rim = "rim" if self.H and self.p.has("rim") else "foundation"
        self.rects.append((x0, z0, w, d))
        for x in range(x0, x0 + w):
            for z in range(z0, z0 + d):
                for y in range(-F, 0):
                    self.set(x, y, z, self.p("foundation"))
                edge = x in (x0, x0 + w - 1) or z in (z0, z0 + d - 1)
                self.set(x, 0, z, self.p(rim) if edge else self.p(floor_role))

    # ---------------------------------------------------------------- 3. paredes e andares
    def walls(self):
        W, D, S, N = self.W, self.D, self.S, self.N
        frame = self.p.fixed("frame")
        framing = self.style.get("framing", False)
        upper_role = "wall_upper" if self.p.has("wall_upper") else "wall"
        for k in range(N):
            yb = k * (S + 1)
            role = "wall" if k == 0 else upper_role
            for y in range(yb + 1, yb + S + 1):
                for x in range(W):
                    for z in range(D):
                        corner = x in (0, W - 1) and z in (0, D - 1)
                        edge = x in (0, W - 1) or z in (0, D - 1)
                        if corner:
                            self.set(x, y, z, _pillar(frame, "y"))
                        elif edge:
                            post = framing and k > 0 and ((z in (0, D - 1) and x % 3 == 0) or (x in (0, W - 1) and z % 3 == 0))
                            self.set(x, y, z, _pillar(frame, "y") if post else self.p(role))
                        else:
                            self.set(x, y, z, AIR)
            # viga no topo do andar (é o piso do próximo)
            yt = yb + S + 1
            for x in range(W):
                for z in range(D):
                    corner = x in (0, W - 1) and z in (0, D - 1)
                    if corner:
                        self.set(x, yt, z, _pillar(frame, "y"))
                    elif z in (0, D - 1):
                        self.set(x, yt, z, _pillar(frame, "x"))
                    elif x in (0, W - 1):
                        self.set(x, yt, z, _pillar(frame, "z"))
                    else:
                        self.set(x, yt, z, self.p("floor") if k < N - 1 else AIR)
        self.top = N * (S + 1)
        # escada de mão entre andares, no canto de trás à direita
        if N > 1:
            lx, lz = W - 2, D - 2
            self.reserved_cells.add((lx, lz))
            for y in range(1, (N - 1) * (S + 1) + 1):
                self.set(lx, y, lz, State.of("minecraft:ladder", facing="west", waterlogged=False))
            self.anchors["upstairs"] = (lx - 1, (N - 1) * (S + 1) + 1, lz)

    # ---------------------------------------------------------------- 4. aberturas
    def openings(self):
        W, D, S, N = self.W, self.D, self.S, self.N
        rng = self.rng
        door = self.p.fixed("door")
        self.door_x = W // 2 if rng.chance(0.6) or W < 7 else rng.pick([2, W - 3])
        dx = self.door_x
        self.set(dx, 1, 0, State.of(door, facing="south", half="lower", hinge="left", open=False, powered=False))
        self.set(dx, 2, 0, State.of(door, facing="south", half="upper", hinge="left", open=False, powered=False))
        if S >= 4 and rng.chance(0.5):
            self.set(dx, 3, 0, self.p("window"))   # bandeira em cima da porta
        self.reserved_cells |= {(dx, 1), (dx, 2), (dx - 1, 1), (dx + 1, 1)}
        self.anchors["door_out"] = (dx, 1, -1)
        self.anchors["door_in"] = (dx, 1, 1)
        win = self.p.fixed("window")
        style = rng.pick(self.style.get("window", ["single"]))
        step = 2 if style == "single" else 3
        boxes = self.style.get("flower_boxes", 0.0)
        flower_box = rng.chance(boxes)
        self.windows = []
        for k in range(N):
            yb = k * (S + 1)
            rows = [yb + 2] if S <= 3 else [yb + 2, yb + 3]
            sides = []
            for x in range(2, W - 2, step):
                if k == 0 and abs(x - dx) <= 1:
                    continue
                sides.append((x, 0, "north"))
                sides.append((x, D - 1, "south"))
            for z in range(2, D - 2, step):
                sides.append((0, z, "west"))
                sides.append((W - 1, z, "east"))
            for (x, z, face) in sides:
                if (x, z) == (W - 2, D - 2) or (x, z) == (W - 1, D - 2):
                    continue
                cells = [(x, z)]
                if style == "double":
                    cells.append((x + 1, z) if face in ("north", "south") else (x, z + 1))
                for (cx, cz) in cells:
                    if not (0 < cx < W - 1 or 0 < cz < D - 1):
                        continue
                    cur = self.get(cx, rows[0], cz)
                    if cur is None or "log" in cur.name:
                        continue
                    for y in rows:
                        self.set(cx, y, cz, win)
                    self.windows.append((cx, rows[0], cz, face))
                    if flower_box and k == 0:
                        ox, oz = {"north": (0, -1), "south": (0, 1), "west": (-1, 0), "east": (1, 0)}[face]
                        tr = self.p.fixed("trapdoor", "shutter") if self.p.has("trapdoor") or self.p.has("shutter") else None
                        if tr:
                            self.set(cx + ox, rows[0] - 1, cz + oz,
                                     State.of(tr, facing=face, half="top", open=False, powered=False, waterlogged=False))
                            self.set(cx + ox, rows[0], cz + oz, rng.pick(["minecraft:potted_poppy", "minecraft:potted_dandelion",
                                                                          "minecraft:potted_blue_orchid", "minecraft:potted_azure_bluet"]))

    # ---------------------------------------------------------------- 5. telhado
    def roof(self, x0=None, z0=None, w=None, d=None, base=None, shape=None):
        x0 = 0 if x0 is None else x0
        z0 = 0 if z0 is None else z0
        w = self.W if w is None else w
        d = self.D if d is None else d
        base = self.top + 1 if base is None else base
        rs = self.style.get("roof", {})
        if shape is None:
            shape = self.rng.weighted([(s, wt) for s, wt in self.roof_shapes()])
        stairs = self.p.fixed("roof_stairs")
        slab = self.p.fixed("roof_slab") if self.p.has("roof_slab") else None
        block = self.p.fixed("roof_block", "roof_ridge") if self.p.has("roof_block") or self.p.has("roof_ridge") else stairs
        gable_wall = "wall_upper" if self.p.has("wall_upper") else "wall"
        o = self.over
        self.roof_shape = shape
        if shape == "hip":
            return self._roof_hip(x0, z0, w, d, base, stairs, slab, block, o)
        if shape == "shed":
            return self._roof_shed(x0, z0, w, d, base, stairs, block, o, gable_wall)
        if shape == "flat":
            return self._roof_flat(x0, z0, w, d, base, block, o, gable_wall)
        if shape == "dome":
            self._roof_flat(x0, z0, w, d, base, block, o, gable_wall)
            return self._roof_dome(x0, z0, w, d, base)
        along_x = w > d if self.rng.chance(0.85) else w <= d
        return self._roof_gable(x0, z0, w, d, base, stairs, slab, block, o, along_x, gable_wall,
                                int(rs.get("pitch", 1)))

    def roof_shapes(self):
        """Formas de telhado sorteáveis: o estilo manda (uma cultura sem telhado inclinado não ganha um
        porque o arquétipo prefere quatro águas). Ordem: `roof.archetypes[<arquétipo>]` do estilo; senão as
        preferidas do arquétipo que o estilo aceita; senão as do estilo."""
        rs = self.style.get("roof", {})
        style_shapes = rs.get("shapes", [["gable", 1]])
        per_arch = (rs.get("archetypes") or {}).get(self.arch.get("id"))
        if per_arch:
            return per_arch
        allowed = {s for s, _ in style_shapes}
        pref = [[s, wt] for s, wt in (self.arch.get("roof_shapes") or []) if s in allowed]
        return pref or style_shapes

    def _roof_gable(self, x0, z0, w, d, base, stairs, slab, block, o, along_x, gable_wall, pitch=1):
        """Cumeeira ao longo de x (along_x) ou de z. Empenas fecham as pontas. pitch = blocos que o telhado
        sobe por bloco para dentro (2 = telhado íngreme: bloco inteiro embaixo, escada em cima)."""
        span = d if along_x else w
        p = max(1, pitch)
        k = 0
        while True:
            lo, hi = -1 + k, span - k          # posições das escadas no eixo transversal
            y = base + p * k + p - 1           # fileira de cima deste passo (com p = 1, a única)
            if lo > hi:
                break
            for a in range(-o, (w if along_x else d) + o):
                for yy in range(base + p * k, y):          # fileiras de baixo (só com p > 1)
                    self._put_t(x0, z0, along_x, a, lo, yy, State(block))
                    self._put_t(x0, z0, along_x, a, hi, yy, State(block))
                if lo == hi:
                    s = State(block) if not slab else _slab(slab, "bottom")
                    self._put_t(x0, z0, along_x, a, lo, y, s)
                else:
                    f_lo, f_hi = ("south", "north") if along_x else ("east", "west")
                    self._put_t(x0, z0, along_x, a, lo, y, _stairs(stairs, f_lo))
                    self._put_t(x0, z0, along_x, a, hi, y, _stairs(stairs, f_hi))
            # empena e sótão
            for yy in range(base + p * k, y + 1):
                for b in range(lo + 1, hi):
                    for a in range(0, w if along_x else d):
                        end = a in (0, (w if along_x else d) - 1)
                        self._put_t(x0, z0, along_x, a, b, yy, self.p(gable_wall) if end else AIR)
            if lo + 1 >= hi:
                if lo + 1 == hi and slab:
                    # largura par: cumeeira de lajes por cima das duas águas
                    for a in range(-o, (w if along_x else d) + o):
                        self._put_t(x0, z0, along_x, a, lo, y + 1, _slab(slab, "bottom"))
                        self._put_t(x0, z0, along_x, a, hi, y + 1, _slab(slab, "bottom"))
                break
            k += 1
        self.roof_top = base + p * k + p

    def _roof_flat(self, x0, z0, w, d, base, block, o, gable_wall):
        """Terraço: laje de `roof_flat` (ou `roof_block`) e platibanda de `parapet` (ou parede) em volta,
        com um bloco a mais nos cantos."""
        flat = self.p.fixed("roof_flat", "roof_block") if self.p.has("roof_flat") or self.p.has("roof_block") else block
        par_role = "parapet" if self.p.has("parapet") else gable_wall
        for x in range(x0 - o, x0 + w + o):
            for z in range(z0 - o, z0 + d + o):
                self.set(x, base, z, State(flat))
        xa, xb, za, zb = x0 - o, x0 + w - 1 + o, z0 - o, z0 + d - 1 + o
        for x in range(xa, xb + 1):
            for z in range(za, zb + 1):
                if x in (xa, xb) or z in (za, zb):
                    self.set(x, base + 1, z, self.p(par_role))
                    if x in (xa, xb) and z in (za, zb):
                        self.set(x, base + 2, z, self.p(par_role))
        self.roof_top = base + 3

    def _roof_dome(self, x0, z0, w, d, base):
        """Cúpula em cima do terraço, por dentro da platibanda: casca de 1 bloco de `dome` (ou
        `roof_block`), com `dome_top` (opcional) no alto."""
        role = "dome" if self.p.has("dome") else "roof_block"
        cx, cz = x0 + (w - 1) / 2, z0 + (d - 1) / 2
        r = (min(w, d) - 2) / 2
        if r < 1.5:
            return
        top = base
        for y in range(base + 1, base + 2 + int(r)):
            dy = y - base - 0.5
            for x in range(x0 + 1, x0 + w - 1):
                for z in range(z0 + 1, z0 + d - 1):
                    dist = ((x - cx) ** 2 + dy ** 2 + (z - cz) ** 2) ** 0.5
                    if r - 1.15 <= dist <= r:
                        self.set(x, y, z, self.p(role))
                        top = max(top, y)
        if self.p.has("dome_top"):
            self.set(int(round(cx)), top + 1, int(round(cz)), _pillar(self.p.fixed("dome_top")))
            top += 1
        self.roof_top = max(self.roof_top, top + 1)

    def _put_t(self, x0, z0, along_x, a, b, y, s):
        """a = coordenada ao longo da cumeeira, b = transversal."""
        if along_x:
            self.set(x0 + a, y, z0 + b, s)
        else:
            self.set(x0 + b, y, z0 + a, s)

    def _roof_hip(self, x0, z0, w, d, base, stairs, slab, block, o):
        k = 0
        while True:
            xa, xb = x0 - o + k, x0 + w - 1 + o - k
            za, zb = z0 - o + k, z0 + d - 1 + o - k
            y = base + k
            if xa > xb or za > zb:
                break
            if xa == xb or za == zb:
                for x in range(xa, xb + 1):
                    for z in range(za, zb + 1):
                        self.set(x, y, z, _slab(slab, "bottom") if slab else State(block))
                break
            for x in range(xa, xb + 1):
                self.set(x, y, za, _stairs(stairs, "south"))
                self.set(x, y, zb, _stairs(stairs, "north"))
            for z in range(za + 1, zb):
                self.set(xa, y, z, _stairs(stairs, "east"))
                self.set(xb, y, z, _stairs(stairs, "west"))
            for x in range(xa + 1, xb):
                for z in range(za + 1, zb):
                    if x0 <= x < x0 + w and z0 <= z < z0 + d:
                        self.set(x, y, z, AIR)
            if xa + 1 >= xb or za + 1 >= zb:
                # cumeeira de lajes por cima
                if slab:
                    for x in range(xa, xb + 1):
                        for z in range(za, zb + 1):
                            if (xa + 1 >= xb and za < z < zb) or (za + 1 >= zb and xa < x < xb):
                                self.set(x, y + 1, z, _slab(slab, "bottom"))
                break
            k += 1
        self.roof_top = base + k + 1

    def _roof_shed(self, x0, z0, w, d, base, stairs, block, o, gable_wall):
        """Meia-água: sobe da frente (z0) para os fundos. Para anexos e varandas."""
        rise = 0
        for z in range(z0 - o, z0 + d + o):
            y = base + max(0, (z - z0) // 2)
            rise = y
            for x in range(x0 - o, x0 + w + o):
                self.set(x, y, z, _stairs(stairs, "south"))
            if z0 <= z < z0 + d:
                for yy in range(base, y):
                    for x in (x0, x0 + w - 1):
                        self.set(x, yy, z, self.p(gable_wall))
        self.roof_top = rise + 1

    # ---------------------------------------------------------------- 6. extras
    def chimney(self):
        if not self.rng.chance(float(self.arch.get("chimney_chance", 0.0))) and "chimney" not in self.arch.get("props", []):
            return
        cx, cz = 1, self.D - 2
        if (cx, cz) in self.reserved_cells:
            cx = self.W - 2
        top = getattr(self, "roof_top", self.top + 4) + 1
        for y in range(1, top + 1):
            self.set(cx, y, cz, self.p("chimney", "foundation"))
        if self.p.has("chimney_top"):
            self.set(cx, top + 1, cz, State.of(self.p.fixed("chimney_top")))
        self.set(cx, 1, cz, State.of("minecraft:campfire", lit=False, facing="south", signal_fire=False, waterlogged=False))
        self.reserved_cells.add((cx, cz))

    def porch_build(self):
        if not self.porch:
            return
        fence = self.p.fixed("fence")
        slab = self.p.fixed("roof_slab") if self.p.has("roof_slab") else None
        x0, x1 = 0, self.W - 1
        for x in range(x0, x1 + 1):
            for z in (-2, -1):
                for y in range(-FOUNDATION_DEPTH, 0):
                    self.set(x, y, z, self.p("foundation"))
                self.set(x, 0, z, self.p("floor"))
        for x in (x0, x1):
            for y in range(1, self.S + 1):
                self.set(x, y, -2, State.of(fence))
        if slab:
            for x in range(x0, x1 + 1):
                for z in (-3, -2, -1):
                    self.set(x, self.S + 1, z, _slab(slab, "bottom"))
        self.anchors["door_out"] = (self.door_x, 1, -3)

    def annex_build(self):
        if not self.annex:
            return
        a = self.annex
        aw, ad = a["w"], min(a["d"], self.D)
        x0 = -aw if a["side"] == "left" else self.W
        z0 = self.D - ad
        S = self.S
        open_side = a["kind"] == "forge"
        self.foundation(x0, z0, aw, ad, "floor")
        frame = self.p.fixed("frame")
        fence = self.p.fixed("fence") if self.p.has("fence") else frame
        outer_x = x0 if a["side"] == "left" else x0 + aw - 1
        for y in range(1, S + 1):
            for x in range(x0, x0 + aw):
                for z in range(z0, z0 + ad):
                    corner = x == outer_x and z in (z0, z0 + ad - 1)
                    edge = x == outer_x or z in (z0, z0 + ad - 1)
                    if open_side:
                        if corner:
                            self.set(x, y, z, State.of(fence))
                        elif z == z0 + ad - 1:
                            self.set(x, y, z, self.p("wall"))
                        else:
                            self.set(x, y, z, AIR)
                    else:
                        if corner:
                            self.set(x, y, z, _pillar(frame, "y"))
                        elif edge:
                            self.set(x, y, z, self.p("wall"))
                        else:
                            self.set(x, y, z, AIR)
        # passagem do anexo para a casa
        side_x = self.W - 1 if a["side"] == "right" else 0
        pz = z0 + ad // 2
        if 0 < pz < self.D - 1 and not open_side:
            self.set(side_x, 1, pz, AIR)
            self.set(side_x, 2, pz, AIR)
        self.roof(x0, z0, aw, ad, S + 1, self.style.get("roof", {}).get("annex", "shed"))
        inner = [(x, z) for x in range(x0, x0 + aw) for z in range(z0, z0 + ad)
                 if x != outer_x and z not in (z0 + ad - 1,)] if open_side else \
                [(x, z) for x in range(x0 + 1, x0 + aw - 1) for z in range(z0 + 1, z0 + ad - 1)]
        self.annex_cells = inner
        if open_side:
            self.forge(x0, z0, aw, ad, outer_x)

    def forge(self, x0, z0, aw, ad, outer_x):
        """Forja aberta: fornalha com chaminé, bigorna, esmeril, caldeirão."""
        back = z0 + ad - 2
        inner_x = x0 + aw - 1 if outer_x == x0 else x0
        cells = [(inner_x, back), (inner_x, back - 1), (inner_x, back - 2)]
        props = [State.of("minecraft:blast_furnace", facing="north" if outer_x != x0 else "north", lit=False),
                 State.of("minecraft:anvil", facing="east"),
                 State.of("minecraft:grindstone", face="floor", facing="north")]
        for (x, z), s in zip(cells, props):
            if z >= z0:
                self.set(x, 1, z, s)
        self.anchors["forge"] = (cells[1][0] + (1 if outer_x == x0 else -1), 1, cells[1][1])

    # ---------------------------------------------------------------- 7. interior
    PROPS = {
        "crafting_table": lambda f: State("minecraft:crafting_table"),
        "furnace": lambda f: State.of("minecraft:furnace", facing=f, lit=False),
        "blast_furnace": lambda f: State.of("minecraft:blast_furnace", facing=f, lit=False),
        "smoker": lambda f: State.of("minecraft:smoker", facing=f, lit=False),
        "anvil": lambda f: State.of("minecraft:anvil", facing={"north": "east", "south": "west", "east": "south", "west": "north"}[f]),
        "smithing_table": lambda f: State("minecraft:smithing_table"),
        "grindstone": lambda f: State.of("minecraft:grindstone", face="floor", facing=f),
        "barrel": lambda f: State.of("minecraft:barrel", facing="up", open=False),
        "chest": lambda f: State.of("minecraft:chest", facing=f, type="single", waterlogged=False),
        "bookshelf": lambda f: State("minecraft:bookshelf"),
        "lectern": lambda f: State.of("minecraft:lectern", facing=f, has_book=False, powered=False),
        "cauldron": lambda f: State("minecraft:cauldron"),
        "brewing_stand": lambda f: State.of("minecraft:brewing_stand", has_bottle_0=False, has_bottle_1=False, has_bottle_2=False),
        "loom": lambda f: State.of("minecraft:loom", facing=f),
        "cartography_table": lambda f: State("minecraft:cartography_table"),
        "fletching_table": lambda f: State("minecraft:fletching_table"),
        "composter": lambda f: State.of("minecraft:composter", level=0),
        "banner": lambda f: State.of("minecraft:blue_banner", rotation=0),
    }

    def interior(self):
        W, D = self.W, self.D
        props = list(self.arch.get("props", []))
        # células junto às paredes do térreo, dos fundos para a frente
        slots = []
        for x in range(1, W - 1):
            slots.append((x, D - 2, "north"))
        for z in range(D - 3, 1, -1):
            slots.append((1, z, "east"))
            slots.append((W - 2, z, "west"))
        for x in range(1, W - 1):
            slots.append((x, 1, "south"))
        used = set(self.reserved_cells)
        free = [s for s in slots if (s[0], s[1]) not in used]

        def take(pred=lambda s: True):
            for i, s in enumerate(free):
                if pred(s) and (s[0], s[1]) not in used:
                    free.pop(i)
                    used.add((s[0], s[1]))
                    return s
            return None

        if "bed" in props:
            props.remove("bed")
            n_beds = int(self.arch.get("beds", 1))
            floors = [(self.N - 1) * (self.S + 1)] if self.N > 1 else [0]
            placed = 0
            for x in range(1, W - 1):
                if placed >= n_beds:
                    break
                if floors[0] == 0 and ((x, D - 2) in used or (x, D - 3) in used):
                    continue
                if (x, D - 2) == (W - 2, D - 2) and self.N > 1:
                    continue
                yb = floors[0] + 1
                color = self.style.get("bed_color", "minecraft:red_bed")
                self.set(x, yb, D - 3, State.of(color, facing="south", part="foot", occupied=False))
                self.set(x, yb, D - 2, State.of(color, facing="south", part="head", occupied=False))
                if floors[0] == 0:
                    used |= {(x, D - 2), (x, D - 3)}
                placed += 1
                self.anchors.setdefault("bed", (x, yb, D - 4))
                x += 1
        if "table" in props:
            props.remove("table")
            fence = self.p.fixed("fence") if self.p.has("fence") else "minecraft:oak_fence"
            plate = self.style.get("table_top", "minecraft:oak_pressure_plate")
            chair = self.p.fixed("chair") if self.p.has("chair") else self.p.fixed("roof_stairs")
            n_tables = int(self.arch.get("tables", 1))
            done = 0
            for tz in range(2, D - 3, 3):
                for tx in range(2, W - 3, 3):
                    if done >= n_tables:
                        break
                    if any((tx + dx, tz + dz) in used for dx in (-1, 0, 1) for dz in (-1, 0, 1)):
                        continue
                    self.set(tx, 1, tz, State.of(fence))
                    self.set(tx, 2, tz, State.of(plate, powered=False))
                    self.set(tx - 1, 1, tz, _stairs(chair, "west"))
                    self.set(tx + 1, 1, tz, _stairs(chair, "east"))
                    used |= {(tx, tz), (tx - 1, tz), (tx + 1, tz)}
                    self.anchors.setdefault("table", (tx, 1, tz + 1))
                    done += 1
        if "counter" in props:
            props.remove("counter")
            slab = self.p.fixed("counter", "roof_slab") if self.p.has("counter") or self.p.has("roof_slab") else None
            cz = 2
            for x in range(2, min(W - 2, 2 + max(3, W // 2))):
                if (x, cz) in used:
                    continue
                self.set(x, 1, cz, State.of("minecraft:barrel", facing="up", open=False))
                if slab:
                    self.set(x, 2, cz, _slab(slab, "bottom"))
                used.add((x, cz))
            self.anchors["counter"] = (W // 2, 1, cz + 1)
        for name in props:
            if name in ("lantern", "chimney"):
                continue
            if name not in self.PROPS:
                continue
            slot = take()
            if slot is None:
                break
            x, z, face = slot
            self.set(x, 1, z, self.PROPS[name](face))
            self.anchors.setdefault(name, (x + {"north": 0, "south": 0, "east": 1, "west": -1}[face], 1,
                                           z + {"north": -1, "south": 1, "east": 0, "west": 0}[face]))
        # luz: lanterna pendurada no teto de cada andar
        for k in range(self.N):
            yc = k * (self.S + 1) + self.S
            for (lx, lz) in ((W // 2, D // 2),) + (((W // 2, 2),) if D > 8 else ()):
                if self.is_empty(lx, yc, lz):
                    self.set(lx, yc, lz, State.of("minecraft:lantern", hanging=True, waterlogged=False))
        if self.N > 1:
            # carpete no andar de cima
            carpet = self.style.get("carpet")
            if carpet:
                yb = (self.N - 1) * (self.S + 1) + 1
                for x in range(2, W - 2):
                    for z in range(2, D - 3):
                        if self.is_empty(x, yb, z):
                            self.set(x, yb, z, carpet)
        self.anchors.setdefault("inside", (self.door_x, 1, min(3, D - 2)))

    # ---------------------------------------------------------------- 8. desgaste e detalhe
    def weathering(self):
        rate = float(self.style.get("weathering", 0.0))
        variants = self.style.get("variants", {})
        if rate > 0 and variants:
            for pos, s in list(self.t.blocks.items()):
                v = variants.get(s.name)
                if v and self.rng.chance(rate):
                    alt = self.rng.pick(v) if isinstance(v, list) else v
                    self.t.blocks[pos] = State(alt, s.props)
        # tocha de parede ao lado da porta (presa na parede da frente)
        lamp = self.style.get("door_lamp")
        if lamp and not self.porch and self.rng.chance(0.7):
            x = self.door_x + 1
            wall = self.get(x, 2, 0)
            if wall is not None and wall.name != AIR and self.is_empty(x, 2, -1):
                self.set(x, 2, -1, State.of(lamp, facing="north"))

    def awning(self):
        """Toldo listrado de 3 x 2 em cima da porta (`awning` do estilo: chance e blocos)."""
        aw = self.style.get("awning")
        if not aw or self.porch or self.H or not self.rng.chance(float(aw.get("chance", 1.0))):
            return
        blocks = list(aw.get("blocks", []))
        if not blocks:
            return
        a = self.rng.pick(blocks)
        b = self.rng.pick(blocks)
        y = 3
        for i, x in enumerate(range(self.door_x - 1, self.door_x + 2)):
            for z in (-1, -2):
                if self.is_empty(x, y, z):
                    self.set(x, y, z, a if i % 2 == 0 else b)

    NOT_WALL = ("glass", "door", "pane", "fence", "torch", "lantern", "stairs", "slab", "bars", "vine", "bed",
                "potted", "air", "chain", "campfire", "carpet", "sign", "banner", "plate")

    def vines(self):
        """Trepadeira pendendo das paredes de fora (`vines` do estilo = chance por coluna de parede)."""
        rate = float(self.style.get("vines", 0.0))
        if rate <= 0:
            return
        W, D, top = self.W, self.D, self.top
        faces = [(x, 0, 0, -1, "south") for x in range(1, W - 1)] + \
                [(x, D - 1, 0, 1, "north") for x in range(1, W - 1)] + \
                [(0, z, -1, 0, "east") for z in range(1, D - 1)] + \
                [(W - 1, z, 1, 0, "west") for z in range(1, D - 1)]
        for (wx, wz, ox, oz, side) in faces:
            if not self.rng.chance(rate):
                continue
            length = self.rng.int_between(2, max(2, top - 1))
            for y in range(top, top - length, -1):
                if y < 1:
                    break
                wall = self.get(wx, y, wz)
                if wall is None or any(k in wall.name for k in self.NOT_WALL):
                    break
                if not self.is_empty(wx + ox, y, wz + oz):
                    break
                props = {s: (s == side) for s in ("north", "south", "east", "west")}
                self.set(wx + ox, y, wz + oz, State.of("minecraft:vine", up=False, **props))

    def stilt_posts(self):
        """Palafitas: sobe tudo `H` blocos, põe estacas nos cantos (e no meio dos lados longos) de cada
        piso, do chão (enterradas 2) até embaixo do piso, e uma escada lateral até o patamar da porta."""
        H = self.H
        self.t.blocks = {(x, y + H, z): s for (x, y, z), s in self.t.blocks.items()}
        self.anchors = {k: (v[0], v[1] + H, v[2]) for k, v in self.anchors.items()}
        post = self.p.fixed("stilt", "frame")

        def column(x, z):
            for y in range(-2, H):
                if self.get(x, y, z) is None:
                    self.set(x, y, z, _pillar(post, "y"))

        for (x0, z0, w, d) in self.rects:
            xs = {x0, x0 + w - 1} | ({x0 + w // 2} if w >= 7 else set())
            zs = {z0, z0 + d - 1} | ({z0 + d // 2} if d >= 7 else set())
            for x in xs:
                for z in zs:
                    if x in (x0, x0 + w - 1) or z in (z0, z0 + d - 1):
                        column(x, z)
        dx = self.door_x
        self.set(dx, H, -1, self.p("floor"))
        column(dx, -1)
        step = self.p.fixed("chair") if self.p.has("chair") else self.p.fixed("roof_stairs")
        for k in range(1, H):
            self.set(dx + k, H - k, -1, _stairs(step, "west"))
        self.anchors["door_out"] = (dx + H, 1, -1) if H > 1 else (dx + 1, 1, -1)

    def build(self) -> BuildResult:
        self.footprint()
        self.foundation(0, 0, self.W, self.D)
        self.walls()
        self.openings()
        self.roof()
        main_roof = self.roof_shape
        self.porch_build()
        self.annex_build()
        self.chimney()
        self.interior()
        self.weathering()
        self.awning()
        self.vines()
        # degrau na frente da porta, sobre a fundação
        if self.H:
            self.stilt_posts()
        elif not self.porch:
            self.set(self.door_x, 0, -1, self.p("foundation"))
            for y in range(-FOUNDATION_DEPTH, 0):
                self.set(self.door_x, y, -1, self.p("foundation"))
        solve(self.t.blocks)
        params = {"w": self.W, "d": self.D, "storeys": self.N, "storey_height": self.S,
                  "roof": main_roof, "annex": bool(self.annex), "porch": self.porch, "stilts": self.H}
        # normaliza: devolve âncoras no sistema do template normalizado
        (x0, y0, z0), _ = self.t.bounds()
        t = self.t.normalized()
        anchors = {k: (v[0] - x0, v[1] - y0, v[2] - z0) for k, v in self.anchors.items()}
        return BuildResult(template=t, floor_offset=-y0, anchors=anchors, params=params)


def build_building(style: dict, archetype: dict, rng: Rng, max_w: int, max_d: int) -> BuildResult:
    """max_w = largura do lote ao longo da rua, max_d = profundidade (local, antes de girar)."""
    return Builder(style, archetype, rng, max_w, max_d).build()


def rotate_result(res: BuildResult, steps: int) -> tuple[Template, dict]:
    """Gira template e âncoras juntos (mesma conta de Template.rotated)."""
    t = res.template
    pts = dict(res.anchors)
    for _ in range(steps % 4):
        r = Template()
        from .template import rotate_state
        for (x, y, z), s in t.blocks.items():
            r.blocks[(-z, y, x)] = rotate_state(s)
        pts = {k: (-v[2], v[1], v[0]) for k, v in pts.items()}
        (x0, y0, z0), _ = r.bounds()
        t = r.normalized()
        pts = {k: (v[0] - x0, v[1] - y0, v[2] - z0) for k, v in pts.items()}
    return t, pts
