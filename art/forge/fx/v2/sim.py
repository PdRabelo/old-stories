"""Simulação offline de um efeito V2: a mesma conta de `FxParticleLayer`, `FxParticle`, `FxShape`,
`FxSoundLayer`, `FxDecalLayer`, `FxMeshLayer`, `FxDebrisLayer`, `FxBoltLayer`, `FxGroundWaveLayer` e `FxRibbonLayer` (Java), com o mesmo gerador
(`rng.py`). Se mexer num lado, mexa no outro. Luz, tela e tremor (`FxLightLayer`, `FxScreenLayer`, `FxShakeLayer`)
não têm sorteio além do piscar da luz; a prévia os desenha a partir do tick.

Diferenças assumidas (só da prévia):
- colisão (`collide`) só com o chão plano em y = 0 (o jogo colide com os blocos de verdade);
- sem luz do mundo (partícula não `bright` aparece como se fosse dia pleno);
- sem o teto de 6000 partículas (o QA avisa bem antes, em 2000);
- decalque em chão plano (sem degraus nem face que escorre); a borda é a mesma conta (`DecalLayer.wobble`);
- passos: um andarilho de mentira (`PREVIEW["walker"]`) faz o papel de quem anda dentro do efeito, com a mesma
  regra de passada do `FxInstance.trackSteps`;
- chão: uma cor só (`PREVIEW["ground"]`, padrão terra) para `ground_tint` e para os destroços (que no jogo pegam o
  bloco de cada ponto); planta vem de `PREVIEW["plants"]` (sem ela, nenhum destroço é planta);
- malha: a prévia amostra a mesma superfície mais fina que o jogo (o jogo liga os anéis em reta);
- raio: as pontas no chão pousam no chão plano (y = 0,02); as camadas `bolt` tocam antes das partículas no mesmo
  tick (no jogo vale a ordem da lista, e o QA avisa se uma partícula `strikes` vier antes do raio);
- tela e tremor: a câmera da prévia conta como "perto" (sem a queda pela distância);
- instância que anda (projétil): `PREVIEW["motion"]` {"start", "velocity", "ticks"} faz o papel da entidade seguida
  (anda em linha reta `ticks` ticks e some ali, como o projétil que acerta); sem ele, a origem fica parada em 0.

Coordenadas locais: x = frente, y = cima, z = lado; a prévia usa frente = +x, então local = mundo.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

from .api import SHAPE_DEFAULTS, Fx
from .curves import ColorCurve, Curve
from .rng import FxRandom, fnv, mix, noise, u64

LUT = 128


def _range(v, default):
    if v is None:
        return [float(default), float(default)]
    if isinstance(v, (int, float)):
        return [float(v), float(v)]
    lo = float(v[0])
    hi = float(v[1]) if len(v) > 1 else lo
    return [min(lo, hi), max(lo, hi)]


def _vec(v):
    return (0.0, 0.0, 0.0) if v is None else (float(v[0]), float(v[1]), float(v[2]))


# ---------------------------------------------------------------------------------------------- forma


def sample_shape(s, index, count, rnd: FxRandom, scale, srcs):
    """`FxShape.sample`: (pos, dir) locais da partícula `index` de `count`."""
    kind = s.get("kind", "point")
    g = lambda k: float(s.get(k, SHAPE_DEFAULTS[k]))
    radius, inner, height, arc = g("radius"), g("inner"), g("height"), g("arc")
    angle, length, turns, yaw = g("angle"), g("length"), g("turns"), g("yaw")
    t = (index + 0.5) / max(1, count)
    full = arc >= 359.999
    a = math.radians(arc)
    ang = a * t if full else -a / 2 + a * t
    ca, sa = math.cos(ang), math.sin(ang)
    rad, inn, hgt, ln = radius * scale, inner * scale, height * scale, length * scale
    if kind == "ring":
        h = hgt * rnd.next_double() if hgt > 0 else 0.0
        pos, d = (ca * rad, h, sa * rad), (ca, 0.0, sa)
    elif kind == "disc":
        r = math.sqrt(inn * inn + (rad * rad - inn * inn) * rnd.next_double())
        pos, d = (ca * r, 0.0, sa * r), (ca, 0.0, sa)
    elif kind == "column":
        r = inn + (rad - inn) * math.sqrt(rnd.next_double())
        pos, d = (ca * r, hgt * rnd.next_double(), sa * r), (ca, 0.0, sa)
    elif kind == "sphere":
        u = rnd.next_double() * 2 - 1
        v = rnd.next_double() * math.pi * 2
        sq = math.sqrt(max(0.0, 1 - u * u))
        d = (sq * math.cos(v), u, sq * math.sin(v))
        r = inn + (rad - inn) * math.cbrt(rnd.next_double()) if inn > 0 else rad
        pos = (d[0] * r, d[1] * r, d[2] * r)
    elif kind == "cone":
        op = math.radians(angle) * math.sqrt(rnd.next_double())
        roll = rnd.next_double() * math.pi * 2
        d = (math.cos(op), math.sin(op) * math.sin(roll), math.sin(op) * math.cos(roll))
        k = ln * rnd.next_double()
        pos = (d[0] * k, d[1] * k, d[2] * k)
    elif kind == "line":
        pos, d = (ln * (t - 0.5), 0.0, 0.0), (1.0, 0.0, 0.0)
    elif kind == "spiral":
        ph = (math.pi * 2 if full else a) * turns * t
        pos, d = (math.cos(ph) * rad, hgt * t, math.sin(ph) * rad), (math.cos(ph), 0.0, math.sin(ph))
    elif kind in ("steps", "strikes"):
        v = rnd.next_double() * math.pi * 2
        r = rad * math.sqrt(rnd.next_double())
        d = (math.cos(v), 0.0, math.sin(v))
        if not srcs:
            pos = (0.0, 0.0, 0.0)
        else:
            b = srcs[index % len(srcs)]
            pos = (b[0] + d[0] * r, b[1], b[2] + d[2] * r)
    elif kind == "body":
        pos, d = (0.0, 0.0, 0.0), (0.0, 1.0, 0.0)            # o ponto sai de `Instance.body_point`
    elif kind == "sources":
        if not srcs:
            pos = (0.0, 0.0, 0.0)
        else:
            b = srcs[rnd.next_int(len(srcs))]
            r = rad * math.sqrt(rnd.next_double())
            v = rnd.next_double() * math.pi * 2
            pos = (b[0] + math.cos(v) * r, b[1], b[2] + math.sin(v) * r)
        d = (0.0, 1.0, 0.0)
    else:
        pos, d = (0.0, 0.0, 0.0), (0.0, 1.0, 0.0)
    if yaw != 0 and kind not in ("sources", "steps", "strikes"):
        pos, d = _spin(pos, yaw), _spin(d, yaw)
    return pos, d


def _spin(v, deg):
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    return (v[0] * c - v[2] * s, v[1], v[0] * s + v[2] * c)


# ---------------------------------------------------------------------------------------------- camadas


class ParticleLayer:
    """`FxParticleLayer`, com os mesmos padrões."""

    def __init__(self, d: dict, frames: list[str]):
        self.d = d
        self.name = d["name"]
        self.hash = fnv(self.name)
        self.frm = max(0, int(d.get("from", 0)))
        self.to = max(self.frm, int(d.get("to", self.frm)))
        self.essential = bool(d.get("essential", False))
        self.frames = frames
        self.frame_mode = d.get("frames", "life")
        self.frame_ticks = max(0.1, float(d.get("frame_ticks", 2)))
        self.additive = d.get("blend", "translucent") == "additive"
        self.bright = bool(d.get("bright", self.additive))
        self.rate = Curve(d.get("rate"), 0.0)
        self.burst = max(0, int(d.get("burst", 0)))
        self.shape = d.get("shape") or {"kind": "point"}
        self.offset = _vec(d.get("offset"))
        self.lift = float(d.get("lift", 0))          # altura em blocos, que não cresce com o raio (Linha de Ley)
        self.life = _range(d.get("life"), 20)
        self.life[0] = max(1.0, self.life[0])
        self.life[1] = max(self.life[0], self.life[1])
        self.speed = _range(d.get("speed"), 0)
        self.dir = d.get("dir", "none")
        self.spread = float(d.get("spread", 0))
        self.gravity = float(d.get("gravity", 0))
        self.drag = max(0.0, min(1.0, float(d.get("drag", 1))))
        self.collide = bool(d.get("collide", False))
        vo = d.get("vortex") or {}
        self.v_spin, self.v_pull, self.v_lift = (float(vo.get(k, 0)) for k in ("spin", "pull", "lift"))
        at = d.get("attract") or {}
        self.a_point, self.a_strength = _vec(at.get("point")), float(at.get("strength", 0))
        tu = d.get("turbulence")
        self.turb = float(tu.get("strength", 0)) if tu else 0.0
        self.turb_scale = max(0.05, float(tu.get("scale", 1.5))) if tu else 1.0
        self.turb_speed = float(tu.get("speed", 0.05)) if tu else 0.0
        self.size = Curve(d.get("size"), 0.1)
        self.size_var = max(0.0, min(1.0, float(d.get("size_var", 0))))
        self.color = ColorCurve(d.get("color")).lut(LUT)
        self.alpha = Curve(d.get("alpha"), 1.0)
        self.spin = _range(d.get("spin"), 0)
        self.roll = bool(d.get("roll", True))
        self.ground_tint = max(0.0, min(1.0, float(d.get("ground_tint", 0))))
        self.along_path = bool(d.get("along_path", False))
        self.inherit = float(d.get("inherit", 0))
        self.scale = 1.0

    def progress(self, tick):
        return (tick - self.frm) / (self.to - self.frm) if self.to > self.frm else 0.0

    def active(self, tick):
        return self.frm <= tick <= self.to

    @property
    def uses_steps(self):
        return self.shape.get("kind") == "steps"

    @property
    def uses_strikes(self):
        return self.shape.get("kind") == "strikes"

    def count(self, seed, tick, n_steps=0, n_strikes=0):
        r = max(0.0, self.rate.at(self.progress(tick)))
        n = int(r)
        if FxRandom.of(seed, self.hash, tick).next_double() < r - n:
            n += 1
        if tick == self.frm:
            n += self.burst
        if self.uses_strikes:
            return n * n_strikes
        return n * n_steps if self.uses_steps else n

    def spawn(self, inst: "Instance", tick):
        if not self.active(tick):
            return []
        self.scale = inst.scale
        n = self.count(inst.tick_seed, tick, len(inst.steps), len(inst.strikes))
        srcs = inst.strikes if self.uses_strikes else [s[0] for s in inst.steps] if self.uses_steps else inst.sources
        out = []
        for i in range(n):
            rnd = FxRandom.of(inst.tick_seed, self.hash, tick, i)
            keep_u = rnd.next_double()           # o sorteio de "fica" (qualidade): sempre o primeiro
            pos, d = sample_shape(self.shape, i, n, rnd, inst.scale, srcs)
            on_body = self.shape.get("kind") == "body"
            if on_body:
                q = inst.body_point(rnd, float(self.shape.get("height", 0)))
                if q is None:
                    continue
                q, d = q
            vel = self._velocity(d, rnd)
            if self.spread > 0:
                vel = (vel[0] + rnd.next_gaussian() * self.spread, vel[1] + rnd.next_gaussian() * self.spread,
                       vel[2] + rnd.next_gaussian() * self.spread)
            o, c = self.offset, inst.origin
            p = (c[0] + pos[0] + o[0] * inst.scale, c[1] + pos[1] + o[1] * inst.scale + self.lift,
                 c[2] + pos[2] + o[2] * inst.scale)
            if on_body:
                b = inst.body_scale
                p = tuple(c[j] + q[j] + o[j] * b for j in range(3))
                vel = tuple(v * b for v in vel)
            if self.along_path:
                f = 1 - (i + 0.5) / n
                p = tuple(p[j] - inst.moved[j] * f for j in range(3))
            if self.inherit != 0:
                vel = tuple(vel[j] + inst.moved[j] * self.inherit for j in range(3))
            tint = None
            if self.ground_tint > 0:
                k = self.ground_tint
                tint = tuple(1 + (g - 1) * k for g in inst.ground)
            out.append(Particle(self, rnd, p, vel, keep_u, self.essential, tint))
            if on_body:
                out[-1].size_scale *= inst.body_scale
                out[-1].look()
        return out

    def _velocity(self, d, rnd):
        s = self.speed[0] + (self.speed[1] - self.speed[0]) * rnd.next_double()
        if s == 0:
            return (0.0, 0.0, 0.0)
        v = {"out": (d[0], 0.0, d[2]), "in": (-d[0], 0.0, -d[2]), "up": (0.0, 1.0, 0.0),
             "down": (0.0, -1.0, 0.0), "forward": (1.0, 0.0, 0.0), "back": (-1.0, 0.0, 0.0),
             "away": d}.get(self.dir, (0.0, 0.0, 0.0))
        n = math.sqrt(v[0] ** 2 + v[1] ** 2 + v[2] ** 2)
        return (0.0, 0.0, 0.0) if n < 1e-9 else (v[0] * s / n, v[1] * s / n, v[2] * s / n)


class Particle:
    """`FxParticle`: mesma ordem de sorteios no construtor, mesma física no tick."""

    __slots__ = ("layer", "life", "size_scale", "spin_speed", "rand_frame", "noise_seed", "roll", "x", "y",
                 "z", "xd", "yd", "zd", "age", "size", "rgb", "alpha", "frame", "keep_u", "essential", "dead",
                 "on_ground", "tint")

    def __init__(self, layer: ParticleLayer, rnd: FxRandom, pos, vel, keep_u, essential, tint=None):
        self.layer = layer
        self.tint = tint
        self.life = rnd.range(layer.life[0], layer.life[1] + 1.0e-3)
        self.size_scale = 1 + layer.size_var * (rnd.next_double() * 2 - 1)
        self.spin_speed = rnd.range(layer.spin[0], layer.spin[1])
        self.rand_frame = rnd.next_int(len(layer.frames))
        self.noise_seed = rnd.next_long()
        self.roll = rnd.next_double() * math.pi * 2 if layer.roll else 0.0
        self.x, self.y, self.z = pos
        self.xd, self.yd, self.zd = vel
        self.age = 0.0
        self.keep_u, self.essential = keep_u, essential
        self.dead = False
        self.on_ground = False
        self.look()

    def tick(self, origin=(0.0, 0.0, 0.0)):
        L = self.layer
        self.age += 1
        if self.age >= self.life:
            self.dead = True
            return
        self.yd -= L.gravity
        if L.a_strength != 0:
            k0 = L.scale
            tx, ty, tz = (L.a_point[0] * k0 - self.x, L.a_point[1] * k0 - self.y, L.a_point[2] * k0 - self.z)
            n = math.sqrt(tx * tx + ty * ty + tz * tz)
            if n > 1e-4:
                k = L.a_strength / n
                self.xd += tx * k
                self.yd += ty * k
                self.zd += tz * k
        if L.turb != 0:
            s = 1.0 / L.turb_scale
            w = self.age * L.turb_speed
            k = L.turb
            x, y, z = self.x * s, self.y * s, self.z * s
            self.xd += noise(self.noise_seed, x + w, y, z) * k
            self.yd += noise(u64(self.noise_seed + 1), x, y + w, z) * k
            self.zd += noise(u64(self.noise_seed + 2), x, y, z + w) * k
        self.xd *= L.drag
        self.yd *= L.drag
        self.zd *= L.drag
        mx, my, mz = self.xd, self.yd, self.zd
        if L.v_spin or L.v_pull or L.v_lift:
            rx, rz = self.x - origin[0], self.z - origin[2]
            r = math.sqrt(rx * rx + rz * rz)
            if r > 1e-4:
                c, s = math.cos(L.v_spin), math.sin(L.v_spin)
                nx, nz = rx * c - rz * s, rx * s + rz * c
                pull = min(r, L.v_pull)
                nx -= nx / r * pull
                nz -= nz / r * pull
                mx += nx - rx
                mz += nz - rz
            my += L.v_lift
        self.x += mx
        self.z += mz
        if L.collide and self.y + my < 0:
            self.y = 0.0
            self.yd = 0.0
            self.on_ground = True
        else:
            self.y += my
        if self.on_ground and L.collide:
            self.xd *= 0.7
            self.zd *= 0.7
        self.roll += self.spin_speed
        self.look()

    def look(self):
        L = self.layer
        t = min(1.0, self.age / self.life)
        self.size = max(0.0, L.size.at(t) * self.size_scale)
        self.rgb = L.color[min(LUT - 1, int(t * (LUT - 1) + 0.5))]
        if self.tint is not None:
            self.rgb = tuple(c * k for c, k in zip(self.rgb, self.tint))
        self.alpha = max(0.0, min(1.0, L.alpha.at(t)))
        n = len(L.frames)
        if L.frame_mode == "loop":
            self.frame = int(self.age / L.frame_ticks) % n
        elif L.frame_mode == "random":
            self.frame = self.rand_frame
        else:
            self.frame = min(n - 1, int(t * n))


@dataclass
class SoundHit:
    tick: int
    layer: str
    sound: str
    volume: float
    pitch: float
    until: int | None = None     # laço: tick absoluto em que termina de sumir (FxSoundLayer, "loop")


@dataclass
class Instance:
    seed: int = 7
    scale: float = 1.0
    sources: list = field(default_factory=list)
    tick_seed: int = 7           # `FxInstance.tickSeed`: a semente misturada com a volta da sustentação
    steps: list = field(default_factory=list)    # passos deste tick: (pos local, yaw, esquerdo?)
    ground: tuple = (0.592, 0.427, 0.302)        # cor do chão (`FxInstance.groundColor`; padrão: terra)
    plants: tuple | None = None                  # cor das plantas da prévia (None: nenhum destroço é planta)
    strikes: list = field(default_factory=list)  # onde os raios tocaram neste tick (local; `FxInstance.localStrikes`)
    roots: list = field(default_factory=list)    # de onde saíram (`FxInstance.localRoots`)
    origin: tuple = (0.0, 0.0, 0.0)              # posição da instância (anda com `PREVIEW["motion"]`)
    moved: tuple = (0.0, 0.0, 0.0)               # quanto andou no último tick (`FxInstance.moved`)
    attached: bool = False                       # segue uma entidade viva (o projétil da prévia)
    skin: list = field(default_factory=list)     # (ponto, normal) da pele (forma `body`); vazio: a caixa de um jogador
    body_scale: float = 1.0                      # `BodySkin.scale`: 1 = jogador
    body_height: float = 1.8                     # altura da hitbox

    def body_point(self, rnd, top=0.0):
        """(ponto, normal), ou None se não há pele até `top` da altura."""
        a, b, c = rnd.next_double(), rnd.next_double(), rnd.next_double()
        n = len(self.skin)
        for i in range(n):
            q = self.skin[(min(n - 1, int(a * n)) + i) % n]
            if top <= 0 or q[0][1] <= top * self.body_height:
                return q
        return None if n else body_box(0.6, 1.8, a, b, c, top)


def body_box(width, height, a, b, c, top=0.0):
    """`BodySkin.box`: (ponto, normal) nos lados da caixa do corpo."""
    upright = height > width * 2.2
    x, z = width * (0.68 if upright else 0.5) + 0.03, width * (0.24 if upright else 0.5) + 0.03
    y, s = height * (top * (0.2 + 0.8 * c) if top > 0 else 0.12 + 0.8 * c), b * 2 - 1
    sign = -1.0 if (a * 1024) % 1 < 0.5 else 1.0
    return ((s * x, y, sign * z), (0.0, 0.0, sign)) if a * (x + z) < x else ((sign * x, y, s * z), (sign, 0.0, 0.0))


def body_scale(width, height):
    """`BodySkin.scale`."""
    return min(1.6, max(0.45, (width * width * height / 0.648) ** (1 / 3)))


@dataclass
class Result:
    frames: list            # por tick absoluto: lista de Particle vivas (cópias leves: tuplas)
    born: list              # por tick: quantas nasceram
    sounds: list            # SoundHit (tick absoluto)
    clock: int              # ticks absolutos tocados (com as voltas da sustentação)
    total: int
    decals: list = field(default_factory=list)   # por tick: [(DecalLayer, t da camada, [(x, z, yaw, idade)])]
    walker: list = field(default_factory=list)   # por tick: (x, z) do andarilho ou None
    scale: float = 1.0
    meshes: list = field(default_factory=list)   # por tick: [(MeshLayer, t da camada)]
    seed: int = 7
    ground: tuple = (0.592, 0.427, 0.302)
    #  por tick: [(BoltLayer, t da camada, [Bolt])], [(LightLayer, t, intensidade, [pontos])], [(ScreenLayer, t)],
    #  graus de tremor somados
    bolts: list = field(default_factory=list)
    lights: list = field(default_factory=list)
    screens: list = field(default_factory=list)
    shake: list = field(default_factory=list)
    ticks: list = field(default_factory=list)    # por tick absoluto: o tick do efeito (-1 = acabou)
    ribbons: list = field(default_factory=list)  # por tick: [(RibbonLayer, [(x, y, z, s)], comprimento, relógio)]
    blades: list = field(default_factory=list)   # por tick: [(BladeLayer, [(punho, ponta, idade 0..1)])]


# ---------------------------------------------------------------------------------------------- decalque


class DecalLayer:
    """`FxDecalLayer`: a borda (máscara) e as pegadas; a malha da prévia é chão plano."""

    def __init__(self, d: dict):
        self.d = d
        self.name = d["name"]
        self.hash = fnv(self.name)
        self.frm = max(0, int(d.get("from", 0)))
        self.to = max(self.frm, int(d.get("to", self.frm)))
        self.radius = Curve(d.get("radius"), 1.0)
        e = d.get("edge") or {}
        self.noise = max(0.0, float(e.get("noise", 0.2)))
        self.noise_scale = max(0.1, float(e.get("scale", 1.3)))
        self.soft = max(0.02, float(e.get("soft", 0.3)))
        r = d.get("rim") or {}
        self.rim_width = max(0.01, float(r.get("width", 0.4)))
        self.rim_color = ColorCurve(r.get("color", "#ffffff")).at(0)
        self.subdiv = max(1, min(8, int(d.get("subdiv", 4))))
        self.lift = float(d.get("lift", 0.015))
        self.passes = []
        for p in d.get("passes", []):
            sc = p.get("scroll") or (0, 0)
            self.passes.append({"texture": p.get("texture", ""), "tile": max(0.05, float(p.get("tile", 2))),
                                "scroll": (float(sc[0]), float(sc[1])), "color": ColorCurve(p.get("color")),
                                "alpha": Curve(p.get("alpha"), 1.0), "rim": p.get("rim", "none"),
                                "additive": p.get("blend", "translucent") == "additive",
                                "local": p.get("map", "world") in ("local", "forward"), "spin": float(p.get("spin", 0)),
                                "flicker": min(1.0, max(0.0, float(p.get("flicker", 0))))})
        pr = d.get("prints")
        self.prints = None if not pr else {
            "texture": pr.get("texture", ""), "size": max(0.05, float(pr.get("size", 0.3))),
            "life": max(1, int(pr.get("life", 80))), "color": ColorCurve(pr.get("color")),
            "alpha": Curve(pr.get("alpha"), 1.0)}

    def active(self, tick):
        return self.frm <= tick <= self.to

    def progress(self, tick):
        return min(1.0, max(0.0, (tick - self.frm) / (self.to - self.frm))) if self.to > self.frm else 0.0

    def pass_alpha(self, i, t, seed, tick):
        """Alfa do passe `i` no tempo `t` com o piscar (`flicker`) sorteado como no Java (tick inteiro)."""
        ps = self.passes[i]
        a = ps["alpha"].at(t)
        if ps["flicker"] > 0:
            a *= 1 - ps["flicker"] * FxRandom.of(seed, self.hash, i, int(math.floor(tick))).next_double()
        return a

    def wobble(self, seed, lx, lz):
        """`FxDecalLayer.wobble`: duas oitavas de ruído em [-1, 1]."""
        a = u64(seed ^ self.hash)
        s = 1.0 / self.noise_scale
        return 0.65 * noise(a, lx * s, 0.0, lz * s) + 0.35 * noise(mix(a), lx * s * 2.3, 0.0, lz * s * 2.3)

    def mask(self, dist, wob, r):
        """Máscara (numpy): 0 fora, 1 dentro, smoothstep na faixa `soft`."""
        import numpy as np
        if r <= 1e-4:
            return np.zeros_like(dist)
        m = np.clip((r * (1 + self.noise * wob) - dist) / self.soft, 0, 1)
        return m * m * (3 - 2 * m)

    def rim(self, dist, wob, r):
        import numpy as np
        return 1 - np.clip((r * (1 + self.noise * wob) - dist) / self.rim_width, 0, 1)

# ---------------------------------------------------------------------------------------------- malha


def mesh_phase(seed):
    """`FxMeshLayer.phase`: fase do balanço e da ondulação pela semente da instância."""
    return (mix(u64(seed ^ 0x5157A7)) >> 11) * 2.0 ** -53 * math.pi * 2


def sway(amp, freq, speed, phase, h, clock):
    """`FxMeshLayer.sway` (numpy ou número): deslocamento lateral do eixo na altura relativa h."""
    import numpy as np
    if amp == 0:
        return 0.0 * h, 0.0 * h
    k = amp * np.power(np.maximum(0, h), 1.5)
    a = math.pi * 2 * freq * h - speed * clock + phase
    return k * np.sin(a), k * np.cos(a * 0.83 + 1.7)


def _pair(v, a, b):
    return (float(a), float(b)) if v is None else (float(v[0]), float(v[1]))


class MeshLayer:
    """`FxMeshLayer`: a mesma superfície (perfil, giro, torção, balanço, ondulação, UV e alfa por vértice)."""

    TUBES = ("funnel", "cylinder", "cone")

    def __init__(self, d: dict):
        self.d = d
        self.name = d["name"]
        self.hash = fnv(self.name)
        self.frm = max(0, int(d.get("from", 0)))
        self.to = max(self.frm, int(d.get("to", self.frm)))
        self.essential = bool(d.get("essential", False))
        self.form = d.get("form", "funnel")
        self.segments = min(128, max(3, int(d.get("segments", 24))))
        self.rings = min(64, max(1, int(d.get("rings", 8))))
        self.radius = Curve(d.get("radius"), 1.0)
        self.height = Curve(d.get("height"), 0.0 if self.form == "sphere" else 2.0)
        self.profile = Curve(d.get("profile"), [[0, 1], [1, 0]] if self.form == "cone" else 1.0)
        self.inner = min(0.99, max(0.0, float(d.get("inner", 0.6 if self.form == "ring" else 0.0))))
        self.offset = _vec(d.get("offset"))
        self.spin = float(d.get("spin", 0))
        self.twist = float(d.get("twist", 0))
        self.lean = _pair(d.get("lean"), 0, 0)
        sw = d.get("sway") or {}
        self.sway = (float(sw.get("amp", 0)), float(sw.get("freq", 0.5)), float(sw.get("speed", 0.05)))
        rp = d.get("ripple") or {}
        self.ripple = (float(rp.get("amp", 0)), max(1, int(rp.get("lobes", 3))), float(rp.get("speed", 0.1)))
        self.texture = d.get("texture", "")
        self.repeat = _pair(d.get("repeat"), 1, 1)
        self.scroll = _pair(d.get("scroll"), 0, 0)
        self.blend = d.get("blend", "translucent")
        self.ground_tint = min(1.0, max(0.0, float(d.get("ground_tint", 0))))
        self.color = ColorCurve(d.get("color"))
        self.alpha = Curve(d.get("alpha"), 1.0)
        f = _pair(d.get("fade"), 0, 0)
        self.fade = (min(1.0, max(0.0, f[0])), min(1.0, max(0.0, f[1])))
        self.origins = {}           # tick absoluto -> origem da instância que anda (`renderOrigin` no Java)
        #  o eixo da malha (a altura) deitado: `axis` fixo na base do efeito, ou `aim`, a direção 3D viva dele
        self.aim = bool(d.get("aim", False))
        self.axis = _vec(d["axis"]) if d.get("axis") is not None else None
        self.along = Curve(d["along"]) if d.get("along") is not None else None     # desliza no próprio eixo (blocos)
        mv = d.get("move") or {}
        self.move = [Curve(mv.get(k, 0.0)) for k in "xyz"] if mv else None         # soma ao `offset`, no tempo da camada
        self.aims = {}              # tick absoluto -> direção 3D do efeito (`FxInstance.aim` no Java)
        rm = d.get("rim")
        self.rim = ColorCurve(rm.get("color")) if rm else None
        self.rim_strength = min(1.0, max(0.0, float(rm.get("strength", 1)))) if rm else 0.0
        self.rim_power = max(0.2, float(rm.get("power", 2))) if rm else 2.0
        self.soft = min(1.0, max(0.0, float(d.get("soft", 0))))
        self.shaded = (self.rim is not None or self.soft > 0) and self.form in (*self.TUBES, "sphere")
        self.tether = bool(d.get("tether", False))
        self.sag = Curve(d.get("sag"), 0.0)
        self.splay, self.snap = float(d.get("splay", 0)), float(d.get("snap", 0))
        self.tether_at = float(d.get("tether_at", 0.62))
        self.ropes = {}             # tick absoluto -> vetor da origem até o peito do alvo (`FxInstance.tether`)
        self.squash = _pair(d.get("squash"), 1, 1)      # achata a seção; `roll` (rad) a gira
        self.roll = float(d.get("roll", 0))
        self.clear = _pair(d.get("clear"), 0, 0)         # [some, inteira]: apaga com a câmera perto da origem

    def _tilt(self, pos, nrm, t, clock, scale):
        """`FxMeshLayer.tilt`: a altura vira a direção `a`; com `a` para cima nada muda. Vale antes do `offset`."""
        import numpy as np
        if self.along is not None:
            pos = pos + np.array([0.0, self.along.at(t) * scale, 0.0])
        a = self.aims.get(clock, (1.0, 0.0, 0.0)) if self.aim else self.axis
        if a is None:
            return pos, nrm
        a = np.asarray(a, float)
        a = a / (np.linalg.norm(a) + 1e-9)
        flat = math.hypot(a[0], a[2])
        hx, hz = (a[0] / flat, a[2] / flat) if flat > 1e-4 else (1.0, 0.0)
        e1 = np.array([hx * a[1], -flat, hz * a[1]])                   # para onde vai o +x da malha
        M = np.stack([e1, a, np.array([-hz, 0.0, hx])])                # linhas: x, y, z da malha
        return pos @ M, nrm @ M

    def rope(self, clock, seed):
        """O vetor da corda (com o `splay` da semente) ou None: sem alvo não há corda. (`FxMeshLayer.ropeEnd`)"""
        r = self.ropes.get(clock)
        if r is None:
            return None
        q = mesh_phase(u64(seed ^ self.hash))
        return (r[0] + self.splay * math.cos(q), r[1] + self.splay * 0.7 * math.sin(q * 2.3), r[2] + self.splay * math.sin(q))

    def rope_alpha(self, clock):
        r = self.ropes.get(clock)
        if not self.tether:
            return 1.0
        if r is None:
            return 0.0
        return min(1.0, max(0.0, (self.snap - math.sqrt(sum(x * x for x in r))) / 0.5 + 1)) if self.snap > 0 else 1.0

    def shade(self, pos, rgb, alpha, eye, t):
        """`FxMeshLayer.shade`: normal da própria grade (rings+1, seg+1, 3) e o olho no mesmo referencial.
        -> (cor por ponto, alfa por ponto, olha para a câmera?)."""
        import numpy as np
        P = np.asarray(pos, float)
        u = np.roll(P[:, :-1], -1, 1) - np.roll(P[:, :-1], 1, 1)
        u = np.concatenate([u, u[:, :1]], 1)
        w = np.concatenate([P[1:2] - P[:1], P[2:] - P[:-2], P[-1:] - P[-2:-1]], 0) if len(P) > 2 else np.broadcast_to(P[-1:] - P[:1], P.shape)
        n = np.cross(w, u)
        v = np.asarray(eye, float) - P
        d = np.linalg.norm(n, axis=-1) * np.linalg.norm(v, axis=-1)
        f = np.where(d < 1e-12, 1.0, (n * v).sum(-1) / np.maximum(d, 1e-12))
        g = np.clip(f, 0, 1)
        if self.soft > 0:
            q = np.minimum(1, g / self.soft)
            alpha = alpha * q * q * (3 - 2 * q)
        rgb = np.broadcast_to(np.asarray(rgb, float), (*g.shape, 3))
        if self.rim is not None:
            m = (self.rim_strength * (1 - g) ** self.rim_power)[..., None]
            rgb = rgb + (np.asarray(self.rim.at(t), float) - rgb) * m
        return rgb, alpha, f > 0

    def progress(self, tick):
        return min(1.0, max(0.0, (tick - self.frm) / (self.to - self.frm))) if self.to > self.frm else 0.0

    def visible(self, tick):
        return self.frm <= tick <= self.to + 1

    def _fade(self, h):
        import numpy as np
        f = np.ones_like(h)
        fb, ft = self.fade
        if fb > 0:
            f = f * np.where(h < fb, h / fb, 1.0)
        if ft > 0:
            f = f * np.where(h > 1 - ft, (1 - h) / ft, 1.0)
        return f * f * (3 - 2 * f)

    def surface(self, t, clock, seed, R0, scale, seg=None, rings=None):
        """Vértices na grade (rings+1)x(seg+1): pos (..., 3), normal (..., 3), u, v, alfa. `seg`/`rings` mais finos
        que os do jogo dão a mesma superfície amostrada com mais pontos (prévia)."""
        import numpy as np
        seg = seg or self.segments
        rings = rings or self.rings
        a = max(0.0, min(1.0, self.alpha.at(t)))
        R = R0 * scale * self.radius.at(t)
        H = self.height.at(t) * scale
        ph = mesh_phase(u64(seed ^ self.hash) if self.tether else seed)     # cada corda do efeito balança e chega no seu lugar
        rope = self.rope(clock, seed) if self.tether else None
        if self.tether:
            a *= self.rope_alpha(clock)
            rope = np.asarray(rope if rope is not None else (1e-6, 0, 0), float)
            H = self.height.at(t) * np.linalg.norm(rope)
        h = np.arange(rings + 1) / rings
        base = np.arange(seg + 1) / seg * math.pi * 2
        Hh, B = np.meshgrid(h, base, indexing="ij")
        if self.form in self.TUBES:
            prof = np.array([self.profile.at(float(x)) for x in h])[:, None]
            ringR = R * prof + 0 * B
            y = H * Hh
            sx, sz = sway(*self.sway, ph, Hh, clock)
        elif self.form == "sphere":
            lat = -math.pi / 2 + math.pi * Hh
            prof = np.array([self.profile.at(float(x)) for x in h])[:, None]
            ringR = R * np.cos(lat) * prof
            y = R * (np.sin(lat) + 1) + H * Hh
            sx, sz = sway(*self.sway, ph, Hh, clock)
        else:
            ringR = R * (self.inner + (1 - self.inner) * Hh)
            y = 0 * Hh
            sx, sz = 0 * Hh, 0 * Hh
        if rope is not None and self.sway[0]:                 # preso nas duas pontas: balança só no meio
            k = self.sway[0] * 4 * Hh * (1 - Hh)
            q = math.pi * 2 * self.sway[1] * Hh - self.sway[2] * clock + ph
            sx, sz = k * np.sin(q), k * np.cos(q * 0.83 + 1.7)
        if any(self.lean) and self.form not in ("disc", "ring"):
            k15 = np.power(Hh, 1.5) * scale
            sx, sz = sx + self.lean[0] * k15, sz + self.lean[1] * k15
        ringA = a * self._fade(Hh)
        rot = self.roll + self.spin * clock + self.twist * y
        amp, lobes, rspeed = self.ripple
        r = ringR * (1 + amp * np.sin(lobes * B + rspeed * clock + ph + Hh * math.pi)) if amp else ringR
        c, s_ = np.cos(B), np.sin(B)
        if self.form in self.TUBES and seg > self.segments and self.segments <= 6:      # o jogo desenha as faces retas
            e = B / (math.pi * 2) * self.segments
            i = np.minimum(np.floor(e), self.segments - 1)
            A0, A1 = ((i + j) * math.pi * 2 / self.segments for j in (0, 1))
            c, s_ = (g(A0) * (1 - e + i) + g(A1) * (e - i) for g in (np.cos, np.sin))
        c, s_ = c * self.squash[0], s_ * self.squash[1]
        c, s_ = c * np.cos(rot) - s_ * np.sin(rot), c * np.sin(rot) + s_ * np.cos(rot)
        o = self.offset
        pos = np.stack([c * r + sx + o[0] * scale, y + o[1] * scale, s_ * r + sz + o[2] * scale], -1)
        if clock in self.origins:
            pos = pos + np.asarray(self.origins[clock], float)
        if self.form in self.TUBES or self.form == "sphere":
            nrm = np.stack([c, 0 * c, s_], -1)
        else:
            nrm = np.stack([0 * c, 1 + 0 * c, 0 * c], -1)
        if rope is not None:
            shift = np.asarray(o, float) * scale + np.asarray(self.origins.get(clock, (0, 0, 0)), float)
            keep, self.axis = self.axis, tuple(rope)
            pos, nrm = self._tilt(pos - shift, nrm, t, clock, scale)
            self.axis = keep
            pos = pos + shift - np.stack([0 * Hh, self.sag.at(t) * 4 * Hh * (1 - Hh), 0 * Hh], -1)
        elif self.aim or self.axis is not None or self.along is not None or self.move:
            shift = np.asarray(o, float) * scale + np.asarray(self.origins.get(clock, (0, 0, 0)), float)
            pos, nrm = self._tilt(pos - shift, nrm, t, clock, scale)
            pos = pos + shift
            if self.move:
                pos = pos + np.array([m.at(t) * scale for m in self.move])
        u = B / (math.pi * 2) * self.repeat[0] + (self.scroll[0] * clock) % 1.0
        v = -(Hh * self.repeat[1] + (self.scroll[1] * clock) % 1.0)
        return pos, nrm, u, v, ringA


class SheetLayer(MeshLayer):
    """`sheet`: uma folha fina esticada de ponta a ponta da linha do efeito (a frente dele), a Linha de Ley. A origem é o meio da
    linha e o raio do efeito é meio comprimento: `radius` maior estica a folha e não a engrossa (largura e altura em blocos).

    `plane`: `stand` (em pé), `lay` (deitada no chão) ou `face` (gira em volta da linha para olhar a câmera: não some de ponta).
    `width` (curva no tempo, blocos) x `taper` (curva ao longo da linha); `pivot` 0..1: de onde ela afina (0 = base, 0,5 = meio);
    `lift`, `side`, `along` (curvas no tempo, blocos). `span` {from, to, soft}: o trecho aceso, em fração da linha (o corte que
    corre de A a B). Textura: x ao longo da linha (esticada uma vez, ou a cada `tile` blocos), y do alto para a base.

    `path` na instância (pontos locais em blocos): a folha segue esse caminho em vez da reta, sempre `face`; o raio não conta, a fração
    da linha é por comprimento andado e `off` (curva no tempo, blocos) afasta a folha para o lado do risco, como a câmera o vê."""

    def __init__(self, d: dict):
        super().__init__(dict(d, form="ring", radius=d.get("radius", 1.0), height=0.0))
        self.form = "sheet"
        self.d = d
        self.plane = d.get("plane", "stand")
        self.width = Curve(d.get("width"), 1.0)
        self.taper = Curve(d.get("taper"), 1.0)
        self.pivot = float(d.get("pivot", 0.5))
        self.lift, self.side, self.slide = (Curve(d.get(k), 0.0) for k in ("lift", "side", "along"))
        self.off = Curve(d.get("off"), 0.0)
        self.path = None                  # [(x, y, z)]: o risco livre
        self.along = None
        sp = d.get("span") or {}
        self.s_from, self.s_to = Curve(sp.get("from"), 0.0), Curve(sp.get("to"), 1.0)
        self.s_soft = max(1e-3, float(sp.get("soft", 0.02)))
        self.tile = max(0.0, float(d.get("tile", 0)))
        self.look = None                  # (vetor até a câmera) ou {"eye": ponto}, na base do efeito; a prévia preenche

    def surface(self, t, clock, seed, R0, scale, seg=None, rings=None):
        import numpy as np
        seg, rings = seg or 48, rings or 1
        R = R0 * scale * self.radius.at(t)
        w = self.width.at(t)
        U, V = np.meshgrid(np.arange(seg + 1) / seg, np.arange(rings + 1) / rings, indexing="xy")     # V: 0 base, 1 alto
        tap = np.interp(U[0], np.linspace(0, 1, 65), [self.taper.at(i / 64) for i in range(65)])[None, :]
        across = w * (self.pivot + (V - self.pivot) * tap)
        o = np.asarray(self.offset, float) + np.asarray(self.origins.get(clock, (0, 0, 0)), float)
        if self.path is not None:
            return self._follow(t, clock, U, V, across - w / 2, o)
        base = np.stack([R * (2 * U - 1) + self.slide.at(t), 0 * U + self.lift.at(t), 0 * U + self.side.at(t)], -1) + o
        if self.plane == "stand":
            d = np.array([0.0, 1.0, 0.0])
        elif self.plane == "lay":
            d, across = np.array([0.0, 0.0, 1.0]), across - w / 2
        else:
            v = self.look if self.look is not None else (0.0, 0.0, 1.0)
            v = np.asarray(v["eye"], float) - base if isinstance(v, dict) else np.broadcast_to(np.asarray(v, float), base.shape)
            d = np.stack([0 * v[..., 0], v[..., 2], -v[..., 1]], -1)         # eixo x (a linha) x vista
            d = d / np.maximum(np.linalg.norm(d, axis=-1, keepdims=True), 1e-6)
            d = np.where(d[..., 1:2] < 0, -d, d)
            across = across - w / 2
        pos = base + d * across[..., None]
        return self._skin(t, clock, U, V, pos, 2 * R)

    def _follow(self, t, clock, U, V, across, o):
        import numpy as np
        P = np.asarray(self.path, float)
        S = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
        L = max(S[-1], 1e-6)
        s = np.clip(U[0] * L + self.slide.at(t), -1.0, L + 1.0)
        c = np.stack([np.interp(s, S, P[:, j]) for j in range(3)], -1)
        tan = np.gradient(c, axis=0) if len(c) > 1 else np.array([[1.0, 0, 0]])
        n = max(1, len(c) // 24)                                            # tangente alisada: o risco da mão treme
        pad = np.pad(tan, ((n, n), (0, 0)), mode="edge")
        tan = np.stack([np.convolve(pad[:, j], np.ones(2 * n + 1) / (2 * n + 1), "valid") for j in range(3)], -1)
        eye = self.look["eye"] if isinstance(self.look, dict) else (0.0, 0.0, 10.0)
        d = np.cross(tan, np.asarray(eye, float) - c)
        d /= np.maximum(np.linalg.norm(d, axis=-1, keepdims=True), 1e-9)
        c = c + o + np.array([0.0, self.lift.at(t), 0.0]) + d * self.off.at(t)
        return self._skin(t, clock, U, V, c[None] + d[None] * across[..., None], L)

    def _skin(self, t, clock, U, V, pos, length):
        import numpy as np
        a, b, k = self.s_from.at(t), self.s_to.at(t), self.s_soft
        al = max(0.0, min(1.0, self.alpha.at(t))) * np.clip((U - a) / k + 1, 0, 1) * np.clip((b - U) / k + 1, 0, 1)
        u = U * (length / self.tile if self.tile else 1 - 1e-6) + (self.scroll[0] * clock) % 1.0
        v = (1 - V) * (1 - 2e-6) + 1e-6 + (self.scroll[1] * clock) % 1.0
        return pos, np.broadcast_to(np.array([0.0, 1.0, 0.0]), pos.shape), u, v, al



# ---------------------------------------------------------------------------------------------- raio


def _v_add(a, b):
    return (a[0] + b[0], a[1] + b[1], a[2] + b[2])


def _v_sub(a, b):
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def _v_scale(a, k):
    return (a[0] * k, a[1] * k, a[2] * k)


def _v_dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def _jround(x):
    """`Math.round(float)` do Java (meio para cima, não o arredondamento de banqueiro do Python)."""
    return int(math.floor(x + 0.5))


@dataclass
class Bolt:
    lines: list          # [[(x, y, z), ...], ...]: a linha principal e os ramos (local)
    widths: list         # multiplicador de largura de cada linha
    intensity: float


class BoltLayer:
    """`FxBoltLayer`: os mesmos sorteios, na mesma ordem (lugar por geração, forma por `refresh`, ramos)."""

    def __init__(self, d: dict):
        self.d = d
        self.name = d["name"]
        self.hash = fnv(self.name)
        self.frm = max(0, int(d.get("from", 0)))
        self.to = max(self.frm, int(d.get("to", self.frm)))
        self.essential = bool(d.get("essential", False))
        self.mode = d.get("mode", "strike")
        self.count = Curve(d.get("count"), 1.0)
        self.slots = max(1, math.ceil(self.count.max()))
        self.life = max(1, int(d.get("life", 8)))
        self.refresh = max(1, int(d.get("refresh", 2)))
        self.pulse = Curve(d.get("pulse"), 1.0)
        self.reach = max(0.0, float(d.get("reach", 1.0 if self.mode == "ring" else 0.9)))
        self.inner = min(self.reach, max(0.0, float(d.get("inner", 0))))
        top = d.get("top") or {}
        self.top_height = float(top.get("height", 9))
        self.top_spread = max(0.0, float(top.get("spread", 0.4)))
        self.length = _range(d.get("length"), 45 if self.mode == "ring" else 2)
        self.bow = float(d.get("bow", 0.0 if self.mode == "strike" else 0.15 if self.mode == "ring" else 0.6))
        self.segments = min(7, max(1, int(d.get("segments", 5))))
        self.jitter = max(0.0, float(d.get("jitter", 0.28)))
        br = d.get("branch") or {}
        self.branch = (max(0.0, float(br.get("count", 0))), max(0.0, float(br.get("length", 0.35))),
                       max(0.0, float(br.get("spread", 0.7))), max(0.0, float(br.get("width", 0.6))))
        w = d.get("width", 0.06)
        if isinstance(w, (list, tuple)):
            self.core_w = max(0.0, float(w[0]))
            self.glow_w = max(0.0, float(w[1])) if len(w) > 1 else self.core_w * 6
        else:
            self.core_w, self.glow_w = max(0.0, float(w)), max(0.0, float(w)) * 6
        self.color = ColorCurve(d.get("color", "#8fb8ff"))
        self.core = ColorCurve(d.get("core", "#ffffff")).at(0)
        self.alpha = Curve(d.get("alpha"), 1.0)
        self.flicker = min(1.0, max(0.0, float(d.get("flicker", 0.3))))
        self.strikes = bool(d.get("strikes", self.mode == "strike"))
        self.offset = _vec(d.get("offset"))
        self.current = []

    def progress(self, tick):
        return (tick - self.frm) / (self.to - self.frm) if self.to > self.frm else 0.0

    def active(self, tick):
        return self.frm <= tick <= self.to

    def visible(self, tick):
        return self.frm <= tick <= self.to + 1

    def n(self, tick):
        return max(0, min(self.slots, _jround(self.count.at(self.progress(tick)))))

    def base_points(self, p: FxRandom, R, scale):
        if self.mode == "strike":
            a = p.next_double() * math.pi * 2
            r = R * math.sqrt(self.inner ** 2 + (self.reach ** 2 - self.inner ** 2) * p.next_double())
            b = p.next_double() * math.pi * 2
            rs = R * self.top_spread * math.sqrt(p.next_double())
            return [(math.cos(b) * rs, self.top_height * scale, math.sin(b) * rs), (math.cos(a) * r, 0.0, math.sin(a) * r)]
        if self.mode == "arc":
            a = p.next_double() * math.pi * 2
            r = R * math.sqrt(self.inner ** 2 + (self.reach ** 2 - self.inner ** 2) * p.next_double())
            d = p.next_double() * math.pi * 2
            ln = (self.length[0] + (self.length[1] - self.length[0]) * p.next_double()) * scale
            a0 = (math.cos(a) * r, 0.0, math.sin(a) * r)
            a1 = (a0[0] + math.cos(d) * ln, 0.0, a0[2] + math.sin(d) * ln)
            return [a0, _v_scale(_v_add(a0, a1), 0.5), a1]
        a0 = p.next_double() * math.pi * 2
        span = math.radians(self.length[0] + (self.length[1] - self.length[0]) * p.next_double())
        r = R * self.reach
        return [(math.cos(a0 + span * k / 4) * r, 0.0, math.sin(a0 + span * k / 4) * r) for k in range(5)]

    def control(self, p, R, scale):
        """Pontos de controle pousados no chão plano (y = 0,02, como o Java no chão de um bloco cheio)."""
        pts = self.base_points(p, R, scale)
        last = len(pts) - 1
        for k, q in enumerate(pts):
            grounded = k == last if self.mode == "strike" else k != 1 if self.mode == "arc" else True
            if grounded:
                pts[k] = (q[0], 0.02, q[2])
        if self.mode == "arc":
            pts[1] = (pts[1][0], (pts[0][1] + pts[2][1]) / 2 + self.bow * scale, pts[1][2])
        elif self.mode == "ring":
            pts = [(q[0], q[1] + self.bow * scale * math.sin(math.pi * k / last), q[2]) for k, q in enumerate(pts)]
        return pts

    def displace(self, pts, depth, rnd):
        for _ in range(depth):
            nxt = [pts[0]]
            for k in range(len(pts) - 1):
                a, b = pts[k], pts[k + 1]
                seg = _v_sub(b, a)
                len2 = _v_dot(seg, seg)
                amp = self.jitter * math.sqrt(len2)
                off = ((rnd.next_double() * 2 - 1) * amp, (rnd.next_double() * 2 - 1) * amp,
                       (rnd.next_double() * 2 - 1) * amp)
                if len2 > 1.0e-9:
                    off = _v_sub(off, _v_scale(seg, _v_dot(off, seg) / len2))
                nxt += [_v_add(_v_scale(_v_add(a, b), 0.5), off), b]
            pts = nxt
        return pts

    def branches(self, main, rnd, lines, widths):
        count, length, spread, width = self.branch
        if count <= 0 or len(main) < 3:
            return
        nb = int(count)
        if rnd.next_double() < count - nb:
            nb += 1
        total = sum(math.sqrt(_v_dot(_v_sub(main[k + 1], main[k]), _v_sub(main[k + 1], main[k])))
                    for k in range(len(main) - 1))
        last = len(main) - 1
        for _ in range(nb):
            k = int(last * (0.15 + 0.6 * rnd.next_double()))
            base = main[k]
            dv = _v_sub(main[min(last, k + 2)], base)
            dl = math.sqrt(_v_dot(dv, dv))
            dv = (0.0, -1.0, 0.0) if dl < 1e-9 else _v_scale(dv, 1 / dl)
            bend = _v_add(dv, ((rnd.next_double() * 2 - 1) * spread, (rnd.next_double() * 2 - 1) * spread,
                               (rnd.next_double() * 2 - 1) * spread))
            bl = math.sqrt(_v_dot(bend, bend))
            bend = dv if bl < 1e-9 else _v_scale(bend, 1 / bl)
            ln = total * length * (0.5 + 0.5 * rnd.next_double())
            lines.append(self.displace([base, _v_add(base, _v_scale(bend, ln))], max(1, self.segments - 2), rnd))
            widths.append(width)

    def tick(self, inst, tick, R, flicker_scale=1.0):
        """`FxBoltLayer.tick`: os raios deste tick (guardados em `current`) e os pontos de toque em `inst.strikes`."""
        if not self.active(tick):
            if tick > self.to:
                self.current = []
            return
        out = []
        for i in range(self.n(tick)):
            stagger = i * self.life // self.slots
            g = (tick + stagger) // self.life
            age = tick + stagger - g * self.life
            intensity = self.pulse.at(age / self.life)
            shape = FxRandom.of(inst.tick_seed, self.hash, i, g, tick // self.refresh)
            flick = 1 - self.flicker * flicker_scale * shape.next_double()
            if intensity * flick <= 0.003:
                continue
            control = self.control(FxRandom.of(inst.tick_seed, self.hash, i, g), R, inst.scale)
            main = self.displace(control, self.segments, shape)
            lines, widths = [main], [1.0]
            self.branches(main, shape, lines, widths)
            out.append(Bolt(lines, widths, intensity * flick))
            if self.strikes:
                o = self.offset
                inst.strikes.append(_v_add(main[-1], (o[0] * inst.scale, o[1] * inst.scale, o[2] * inst.scale)))
                inst.roots.append(_v_add(main[0], (o[0] * inst.scale, o[1] * inst.scale, o[2] * inst.scale)))
        self.current = out


class LightLayer:
    """`FxLightLayer`: piscar sorteado por tick; intensidade com o teto de "reduzir clarões"."""

    def __init__(self, d: dict):
        self.d = d
        self.name = d["name"]
        self.hash = fnv(self.name)
        self.frm = max(0, int(d.get("from", 0)))
        self.to = max(self.frm, int(d.get("to", self.frm)))
        self.texture = d.get("texture", "oldstories:light_glow")
        self.size = Curve(d.get("size"), 4.0)
        self.color = ColorCurve(d.get("color"))
        self.alpha = Curve(d.get("alpha"), 1.0)
        self.flicker = min(1.0, max(0.0, float(d.get("flicker", 0))))
        self.offset = _vec(d.get("offset"))
        self.at_strikes = d.get("anchor", "origin") in ("strikes", "roots")
        self.at_roots = d.get("anchor", "origin") == "roots"
        self.spin = float(d.get("spin", 0))           # radianos por tick, no plano da tela (a runa do Projétil)
        self.flick = 1.0

    def progress(self, tick):
        return min(1.0, max(0.0, (tick - self.frm) / (self.to - self.frm))) if self.to > self.frm else 0.0

    def tick(self, inst, tick, flicker_scale=1.0):
        if self.frm <= tick <= self.to:
            self.flick = 1 - self.flicker * flicker_scale * FxRandom.of(inst.tick_seed, self.hash, tick).next_double()

    def intensity(self, tick, cap=1.0):
        if not self.frm <= tick <= self.to + 1:
            return 0.0
        return min(max(0.0, self.alpha.at(self.progress(tick))) * self.flick, cap)


class ScreenLayer:
    """`FxScreenLayer` (a câmera da prévia está "perto")."""

    def __init__(self, d: dict):
        self.d = d
        self.name = d["name"]
        self.frm = max(0, int(d.get("from", 0)))
        self.to = max(self.frm, int(d.get("to", self.frm)))
        self.color = ColorCurve(d.get("color"))
        self.alpha = Curve(d.get("alpha"), 1.0)
        self.vignette = min(1.0, max(0.0, float(d.get("vignette", 0))))
        self.texture = d.get("texture") or None
        self.flash = bool(d.get("flash", False))
        self.from_side = bool(d.get("from_side", False))
        self.band = min(1.0, max(0.05, float(d.get("band", 0.3))))
        r = d.get("range") or (8, 22)
        self.near, self.far = float(r[0]), max(float(r[0]) + 0.01, float(r[1]))

    def fall(self, dist, scale=1.0):
        """Quanto resta com a câmera a `dist` blocos da origem (`FxScreenLayer.alpha`); None = a câmera está perto."""
        return 1.0 if dist is None or self.d.get("own_only") else min(1.0, max(0.0, (self.far * scale - dist) / ((self.far - self.near) * scale)))

    @staticmethod
    def sides(turn):
        """`FxScreenLayer.sides`: quanto entra por cada borda (esquerda, direita, embaixo) com a origem a `turn` graus da mira."""
        c = lambda v: min(1.0, max(0.0, v))                                      # noqa: E731
        off = abs(turn)
        out, back = c((off - 38) / 20), c((off - 125) / 40)
        near, far = out * (1 - 0.25 * back), out * back * 0.75
        return (near, far, back * out) if turn < 0 else (far, near, back * out)

    def progress(self, tick):
        return min(1.0, max(0.0, (tick - self.frm) / (self.to - self.frm))) if self.to > self.frm else 0.0

    def visible(self, tick):
        return self.frm <= tick <= self.to + 1


class HueKeepLayer:
    """`FxHueKeepLayer` e o shader dele (`shaders/program/hue_keep.fsh`)."""

    def __init__(self, d: dict):
        self.d = d
        self.name = d["name"]
        self.frm = max(0, int(d.get("from", 0)))
        self.to = max(self.frm, int(d.get("to", self.frm)))
        self.strength = Curve(d.get("strength"), 1.0)
        a, b = (float(v) for v in d["hue"])
        self.half = min((b - a) if b >= a else b - a + 360.0, 360.0) / 2
        self.center = (a + self.half) % 360.0
        self.soft = max(0.001, float(d.get("soft", 15)))
        self.min_sat = min(1.0, max(0.0, float(d.get("min_sat", 0))))

    progress = ScreenLayer.progress
    visible = ScreenLayer.visible

    def apply(self, img, t):
        """O quadro (0..1, altura × largura × 3) sem as cores de fora da faixa."""
        import numpy as np
        s = min(1.0, max(0.0, self.strength.at(t)))
        if s <= 0.003:
            return img
        c = np.clip(img[..., :3], 0, 1)
        r, g, b = c[..., 0], c[..., 1], c[..., 2]
        high, low = c.max(-1), c.min(-1)
        chroma = high - low
        d = np.maximum(chroma, 1e-4)
        hue = np.where(high == r, (g - b) / d, np.where(high == g, (b - r) / d + 2, (r - g) / d + 4)) * 60.0
        hue = np.where(chroma > 1e-4, hue, 0.0)

        def step(lo, hi, v):
            k = np.clip((v - lo) / (hi - lo), 0, 1)
            return k * k * (3 - 2 * k)
        away = np.abs((hue - self.center + 540.0) % 360.0 - 180.0)
        keep = 1 - step(self.half, self.half + self.soft, away)
        if self.min_sat > 0:
            keep = keep * step(self.min_sat * 0.5, self.min_sat, chroma / np.maximum(high, 1e-4))
        gray = (c @ np.array([0.299, 0.587, 0.114], c.dtype))[..., None]
        keep = keep[..., None]
        out = c * (1 - s) + (gray * (1 - keep) + c * keep) * s
        return out.astype(img.dtype)


class ShakeLayer:
    """`FxShakeLayer.amount` sem a queda pela distância."""

    def __init__(self, d: dict):
        self.d = d
        self.name = d["name"]
        self.frm = max(0, int(d.get("from", 0)))
        self.to = max(self.frm, int(d.get("to", self.frm)))
        self.intensity = Curve(d.get("intensity"), 1.0)
        pu = d.get("pulse")
        self.pulse = None if not pu else (max(1, int(pu.get("every", 8))), max(0.1, float(pu.get("decay", 2.5))),
                                          min(1.0, max(0.0, float(pu.get("floor", 0.3)))))
        self.freq = max(0.1, float(d.get("freq", 7)))
        self.roll = min(2.0, max(0.0, float(d.get("roll", 0.4))))

    def amount(self, tick):
        if not self.frm <= tick <= self.to + 1:
            return 0.0
        t = min(1.0, max(0.0, (tick - self.frm) / (self.to - self.frm))) if self.to > self.frm else 0.0
        a = max(0.0, self.intensity.at(t))
        if self.pulse:
            every, decay, floor = self.pulse
            a *= floor + (1 - floor) * math.exp(-((tick - self.frm) % every) / decay)
        return a


MAX_SHAKE = 6.0      # FxSettings.MAX_SHAKE


# ---------------------------------------------------------------------------------------------- destroços


class DebrisLayer:
    """`FxDebrisLayer`: mesmos sorteios e a mesma conta de órbita. O bloco é a cor do chão da prévia."""

    MAX_PIECES = 200

    def __init__(self, d: dict):
        self.d = d
        self.name = d["name"]
        self.hash = fnv(self.name)
        self.frm = max(0, int(d.get("from", 0)))
        self.to = max(self.frm, int(d.get("to", self.frm)))
        self.essential = bool(d.get("essential", False))
        self.rate = Curve(d.get("rate"), 0.0)
        self.burst = max(0, int(d.get("burst", 0)))
        pk = d.get("pick") or {}
        self.pick_radius = max(0.0, float(pk.get("radius", 1.0)))
        self.plants = min(1.0, max(0.0, float(pk.get("plants", 0.0))))
        self.life = _range(d.get("life"), 40)
        self.life[0] = max(1.0, self.life[0])
        self.life[1] = max(self.life[0], self.life[1])
        self.size = _range(d.get("size"), 0.1)
        self.radius = Curve(d.get("radius"), 1.0)
        self.height = Curve(d.get("height"), 0.0)
        self.spin = _range(d.get("spin"), 0.2)
        self.tumble = _range(d.get("tumble"), 0.2)
        self.alpha = Curve(d.get("alpha"), 1.0)
        self.pieces = []

    def progress(self, tick):
        return (tick - self.frm) / (self.to - self.frm) if self.to > self.frm else 0.0

    def spawn(self, inst, tick, k):
        """`FxDebrisLayer.tick`: os mesmos sorteios na mesma ordem (os do eixo e do pedaço da textura também, sem
        uso aqui, para a sequência não andar diferente)."""
        if not self.frm <= tick <= self.to:
            return 0
        r = max(0.0, self.rate.at(self.progress(tick)))
        n = int(r)
        if FxRandom.of(inst.tick_seed, self.hash, tick).next_double() < r - n:
            n += 1
        if tick == self.frm:
            n += self.burst
        for i in range(n):
            rnd = FxRandom.of(inst.tick_seed, self.hash, tick, i)
            keep_u = rnd.next_double()
            p = {"angle": rnd.next_double() * math.pi * 2}
            p["jitter"] = rnd.range(0.75, 1.15)
            p["life"] = rnd.range(self.life[0], self.life[1] + 1.0e-3)
            p["spin"] = rnd.range(*self.spin)
            p["size"] = rnd.range(*self.size)
            p["tumble"] = rnd.range(*self.tumble)
            p["tumble0"] = rnd.next_double() * math.pi * 2
            for _axis in range(3):
                rnd.next_double()
            p["plant"] = rnd.next_double() < self.plants and inst.plants is not None
            rnd.next_double()          # uo
            rnd.next_double()          # vo
            if len(self.pieces) >= self.MAX_PIECES:
                continue
            p["born"], p["keep_u"] = k, keep_u
            p["rgb"] = inst.plants if p["plant"] else inst.ground
            self.pieces.append(p)
        return n

    def snapshots(self, k, R, scale):
        """Pedaços vivos no tick absoluto k, como partículas da prévia (cubo ou cartão de planta)."""
        out, alive = [], []
        for p in self.pieces:
            age = k - p["born"]
            if age >= p["life"]:
                continue
            alive.append(p)
            t = age / p["life"]
            a = max(0.0, min(1.0, self.alpha.at(t)))
            ang = p["angle"] + p["spin"] * age
            r = self.radius.at(t) * R * p["jitter"]
            y = self.height.at(t) * scale
            size = p["size"] * (1.8 if p["plant"] else 1.0)
            out.append((math.cos(ang) * r, y, math.sin(ang) * r, size, tuple(p["rgb"]), a,
                        "@plant" if p["plant"] else "@cube", False, p["tumble0"] + p["tumble"] * age,
                        p["keep_u"], self.essential, self.name))
        self.pieces = alive
        return out



class GroundWaveLayer:
    """`FxGroundWaveLayer`: as mesmas colunas (chão plano: todas existem, a onda vai até `length`), os mesmos
    sorteios por coluna e a mesma conta de altura. Cada coluna vira um cubo da cor do chão (o jogo desenha o modelo
    do bloco de lá). A rachadura não aparece na prévia. Modo anel: a origem fica em (0, 0) (no jogo ela cai em
    qualquer ponto do bloco, então as colunas da borda podem mudar)."""

    STEP = 0.5
    MAX_COLUMNS = 400

    def __init__(self, d: dict):
        self.d = d
        self.name = d["name"]
        self.hash = fnv(self.name)
        self.frm = max(0, int(d.get("from", 0)))
        self.essential = bool(d.get("essential", False))
        self.ring = d.get("mode", "line") == "ring"
        self.edge = min(2.0, max(0.0, float(d.get("edge", 1.0))))
        self.speed = max(0.05, float(d.get("speed", 1.0)))
        self.start = max(0.0, float(d.get("start", 1.0)))
        self.length = max(self.start, float(d.get("length", 10.0)))
        self.width = min(8.0, max(0.0, float(d.get("width", 1.5))))
        self.lag = max(0.0, float(d.get("lag", 0.0)))
        self.life = max(1.0, float(d.get("life", 10.0)))
        self.rise = Curve(d.get("rise"), 1.0)
        self.height = float(d.get("height", 0.6))
        self.jitter = min(1.0, max(0.0, float(d.get("jitter", 0.0))))
        self.tilt = float(d.get("tilt", 0.0))
        self.columns = None
        self.k0 = 0

    def tick(self, inst, tick, k):
        """`FxGroundWaveLayer.build`, no primeiro toque do `from`."""
        if tick != self.frm or self.columns is not None:
            return
        self.k0 = k
        self.columns = []
        if self.ring:
            self._build_ring(inst)
            return
        seen = set()
        n = int(math.floor((self.length - self.start) / self.STEP + 1e-6))
        m = int(math.floor(2 * self.width / self.STEP + 1e-6))
        for i in range(n + 1):
            dist = self.start + i * self.STEP
            born = (dist - self.start) / self.speed
            for j in range(m + 1):
                lat = -self.width + j * self.STEP
                bx, bz = math.floor(dist), math.floor(lat)
                if (bx, bz) in seen:
                    continue
                seen.add((bx, bz))
                rnd = FxRandom.of(inst.seed, self.hash, bx, bz)
                lift = 1 + self.jitter * (rnd.next_double() * 2 - 1)
                rnd.next_int(4)
                if len(self.columns) >= self.MAX_COLUMNS:
                    continue
                self.columns.append((bx, bz, born + self.lag * abs(lat), lift))

    def _build_ring(self, inst):
        """`FxGroundWaveLayer.buildRing`: colunas de `start` a `length` da origem, da mais perto para a mais longe."""
        spots = []
        lo, hi = math.floor(-self.length), math.floor(self.length)
        for bx in range(lo, hi + 1):
            for bz in range(lo, hi + 1):
                dist = math.hypot(bx + 0.5, bz + 0.5)
                if self.start <= dist <= self.length + 1e-6:
                    spots.append((dist, bx, bz))
        spots.sort(key=lambda p: p[0])
        span = self.length - self.start
        for dist, bx, bz in spots:
            if len(self.columns) >= self.MAX_COLUMNS:
                return
            rnd = FxRandom.of(inst.seed, self.hash, bx, bz)
            lift = 1 + self.jitter * (rnd.next_double() * 2 - 1)
            rnd.next_int(4)
            frac = min(1.0, max(0.0, (dist - self.start) / span)) if span > 1e-4 else 0.0
            self.columns.append((bx, bz, (dist - self.start) / self.speed, lift * (1 + (self.edge - 1) * frac)))

    def snapshots(self, k, rgb):
        """Colunas erguidas no tick absoluto k, como cubos da prévia (centro, meia aresta 0,5)."""
        out = []
        if not self.columns:
            return out
        now = k - self.k0
        for bx, bz, born, lift in self.columns:
            age = now - born
            if age < 0 or age >= self.life:
                continue
            r = self.rise.at(age / self.life)
            up = self.height * r * lift
            if up <= 0.02:
                continue
            out.append((bx + 0.5, up - 0.5, bz + 0.5, 0.5, tuple(rgb), 1.0, "@cube", False, self.tilt * r,
                        0.0, self.essential, self.name))
        return out

    def pending(self, k):
        """Ainda há coluna por subir ou no ar (a simulação não termina antes)."""
        if self.columns is None:
            return False
        now = k - self.k0
        return any(now < born + self.life for _x, _z, born, _l in self.columns)


class RibbonLayer:
    """`FxRibbonLayer`: guarda a posição da instância a cada tick ativo; o quadro monta o caminho da cabeça para
    trás (até `age` ticks e `max_length` blocos). A tira em si (largura, textura) a prévia desenha."""

    MAX_POINTS = 64

    def __init__(self, d: dict):
        self.d = d
        self.name = d["name"]
        self.frm = max(0, int(d.get("from", 0)))
        self.to = max(self.frm, int(d.get("to", self.frm)))
        self.essential = bool(d.get("essential", False))
        self.age = max(0.25, float(d.get("age", 2)))
        self.max_length = max(0.05, float(d.get("max_length", 6)))
        self.min_step = max(0.05, float(d.get("min_step", 0.3)))
        self.width = Curve(d.get("width"), 0.2)
        self.color = ColorCurve(d.get("color"))
        self.alpha = Curve(d.get("alpha"), 1.0)
        self.texture = d.get("texture", "")
        self.uv_length = max(0.05, float(d.get("uv_length", 1)))
        self.scroll = float(d.get("scroll", 0))
        self.blend = d.get("blend", "translucent")
        self.offset = _vec(d.get("offset"))
        self.points = []                  # (x, y, z, relógio), o mais novo primeiro

    def active(self, tick):
        return self.frm <= tick <= self.to

    def tick(self, inst, tick, k):
        if not self.active(tick):
            return
        o = tuple(inst.origin[j] + self.offset[j] * inst.scale for j in range(3))
        if self.points and self.points[0][3] >= k:
            self.points[0] = (*o, self.points[0][3])
        else:
            self.points.insert(0, (*o, float(k)))
        del self.points[self.MAX_POINTS:]

    def path(self, inst, k, last_tick):
        """Caminho do quadro (relógio k, tick parcial 0): [(x, y, z, distância da cabeça)] e o comprimento."""
        if not self.points:
            return [], 0.0
        now = float(k)
        cutoff = now - self.age
        limit = self.max_length * inst.scale
        if inst.attached and last_tick <= self.to + 1:
            head = tuple(inst.origin[j] + self.offset[j] * inst.scale for j in range(3))
        else:
            head = self.points[0][:3]
        out = [(*head, 0.0)]
        length, prev_t, prev = 0.0, now, head
        for p in self.points:
            q = p[:3]
            t = min(p[3], prev_t)
            cut = t < cutoff
            if cut:
                f = (prev_t - cutoff) / (prev_t - t) if prev_t > t else 0.0
                f = max(0.0, min(1.0, f))
                q = tuple(prev[j] + (q[j] - prev[j]) * f for j in range(3))
            d = math.dist(q, prev)
            if length + d > limit:
                q = tuple(prev[j] + (q[j] - prev[j]) * (limit - length) / d for j in range(3))
                d = limit - length
            if d > 1e-4:
                length += d
                out.append((*q, length))
                prev = q
            prev_t = t
            if cut or length >= limit:
                break
        if len(out) >= 3 and self.d.get("smooth"):
            out = self._curve(out, self.min_step * inst.scale)
        return (out, length) if len(out) >= 2 and length >= 0.02 else ([], 0.0)

    @staticmethod
    def _curve(path, step):
        """`smooth`: curva pelos pontos (a mesma conta do Java: Hermite com a direção medida por bloco andado)."""
        def tangent(i):
            a, b = path[max(0, i - 1)], path[min(len(path) - 1, i + 1)]
            k = max(1e-4, b[3] - a[3])
            return [(b[j] - a[j]) / k for j in range(3)]
        out = [path[0]]
        for i in range(1, len(path)):
            a, b = path[i - 1], path[i]
            d = b[3] - a[3]
            ma, mb = tangent(i - 1), tangent(i)
            n = max(1, math.ceil(d / step))
            for q in range(1, n + 1):
                f = q / n
                h = (2 * f**3 - 3 * f * f + 1, (f**3 - 2 * f * f + f) * d, 3 * f * f - 2 * f**3, (f**3 - f * f) * d)
                out.append((*(a[j] * h[0] + ma[j] * h[1] + b[j] * h[2] + mb[j] * h[3] for j in range(3)), a[3] + d * f))
        return out


class BladeLayer:
    """`FxBladeLayer`: o leque entre punho e ponta, da posição de agora para trás até `age` ticks. O Java amostra a
    cada quadro; aqui, `SUB` amostras por tick da varrida (`demo`, a mesma conta) ou de `ends(t)` dado de fora (a
    prévia dos golpes lê o osso da animação do mob)."""

    SUB = 6

    def __init__(self, d: dict, ends=None):
        self.d = d
        self.name = d["name"]
        self.frm = max(0, int(d.get("from", 0)))
        self.to = max(self.frm, int(d.get("to", self.frm)))
        self.essential = bool(d.get("essential", False))
        self.age = max(0.25, float(d.get("age", 4)))
        self.inner = max(0.0, float(d.get("inner", 0.3)))
        self.outer = max(self.inner + 0.01, float(d.get("outer", 1.0)))
        self.color = ColorCurve(d.get("color"))
        self.alpha = Curve(d.get("alpha"), 1.0)
        self.texture = d.get("texture", "")
        self.blend = d.get("blend", "translucent")
        demo = d.get("demo") or {}
        self.dh = float(demo.get("height", 1.3))
        self.dr = float(demo.get("radius", 1.6))
        self.d0 = float(demo.get("from_deg", -80))
        self.d1 = float(demo.get("to_deg", 80))
        self.ends = ends
        self.line = float(d.get("line", 0))
        self.grow = Curve(d.get("grow"), 1.0)
        if d.get("smooth"):                # o Java arredonda entre as amostras; aqui, mais amostras da pose de verdade
            self.SUB = 14
        self.arc = bool(d.get("arc"))
        self.edge = max(0.0, float(d.get("edge", 0)))
        self.lift = max(0.0, float(d.get("lift", 0)))

    def facing(self, A, B, eye):
        """Com `edge`, os dois lados da fita do caminho da ponta, virada para a câmera (`FxBladeLayer.facing`)."""
        if not self.edge:
            return A, B
        import numpy as np
        t = np.gradient(B, axis=0) if len(B) > 1 else np.zeros_like(B)
        w = np.cross(t, B - np.asarray(eye, float))
        n = np.linalg.norm(w, axis=1)
        last = np.array([0.0, 1.0, 0.0])
        for i in range(len(w)):
            if n[i] > 1e-4:
                last = w[i] / n[i]
            w[i] = last * self.edge / 2
        return B - w, B + w

    def vs(self, strip):
        """O v da textura de cada amostra: a idade ou, com `arc`, o caminho da ponta (0 na lâmina, 1 no fim da cauda)."""
        if not self.arc:
            return [s[2] for s in strip]
        run = [0.0]
        for p, q in zip(strip, strip[1:]):
            run.append(run[-1] + math.dist(p[1], q[1]))
        total = max(0.8, run[-1])
        return [r / total for r in run]

    def _ends(self, inst, t):
        if self.ends is not None:
            return self.ends(t, self.inner, self.outer)
        u = min(1.0, max(0.0, (t - self.frm) / (self.to - self.frm))) if self.to > self.frm else 1.0
        a = math.radians(self.d0 + (self.d1 - self.d0) * u)
        d = (math.cos(a), 0.0, -math.sin(a))
        o = inst.origin
        r = self.dr * inst.scale
        piv = (o[0], o[1] + self.dh * inst.scale, o[2])
        return (tuple(piv[j] + d[j] * r * self.inner for j in range(3)),
                tuple(piv[j] + d[j] * r * self.outer for j in range(3)))

    def strip(self, inst, k):
        """As amostras do quadro no relógio k: [(punho, ponta, idade)], a mais nova primeiro."""
        if self.line > 0:
            if not self.frm <= k <= self.to:
                return []
            u = (k - self.frm + 0.5) / (self.to - self.frm + 1)
            a, b = self._ends(inst, k)
            g = min(1.0, max(0.0, self.grow.at(u)))
            return [(a, tuple(p + (q - p) * g for p, q in zip(a, b)), u)] if g > 0.01 else []
        head = min(float(k), self.to + 1.0)
        tail = max(float(self.frm), float(k) - self.age)
        if head <= tail:
            return []
        n = max(2, int(math.ceil((head - tail) * self.SUB)) + 1)
        out = []
        for i in range(n):
            t = head - (head - tail) * i / (n - 1)
            a, b = self._ends(inst, t)
            out.append((a, b, min(1.0, max(0.0, (k - t) / self.age))))
        return out


def _walker_at(w, k):
    """Posição (x, z) do andarilho da prévia no tick k: parado no começo do caminho até `from`, depois vai e
    volta pelo segmento com `speed` blocos/tick."""
    (x0, z0), (x1, z1) = w["path"]
    length = math.hypot(x1 - x0, z1 - z0)
    if length < 1e-6:
        return x0, z0
    walked = max(0.0, (k - w.get("from", 0)) * w.get("speed", 0.12))
    u = walked % (2 * length)
    u = u if u <= length else 2 * length - u
    f = u / length
    return x0 + (x1 - x0) * f, z0 + (z1 - z0) * f


class StepTracker:
    """`FxInstance.trackSteps` para um andarilho só."""

    def __init__(self, stride, width=0.6):
        self.stride, self.width = stride, width
        self.last = None
        self.acc, self.side = 0.0, 0.0

    def tick(self, pos, inside):
        if not inside:
            self.last = None
            return []
        if self.last is None:
            self.last = pos
            return []
        mx, mz = pos[0] - self.last[0], pos[1] - self.last[1]
        self.last = pos
        moved = math.hypot(mx, mz)
        if moved > 2 or moved < 1e-3:
            return []
        size = max(0.6, min(2.5, self.width / 0.6))
        self.acc += moved
        if self.acc < self.stride * size:
            return []
        self.acc = 0.0
        self.side = 1 - self.side
        left = self.side > 0.5
        foot = (1 if left else -1) * 0.13 * size
        nx, nz = -mz / moved, mx / moved
        return [((pos[0] + nx * foot, 0.0, pos[1] + nz * foot), math.atan2(mz, mx), left)]


def snapshot(p: Particle):
    L = p.layer
    return (p.x, p.y, p.z, p.size, tuple(p.rgb), p.alpha, L.frames[p.frame], L.additive, p.roll,
            p.keep_u, p.essential, L.name)


LOOP_FADE = 6      # FxSoundLayer.FADE_TICKS


def _motion_at(m, k):
    """Posição da instância da prévia no tick k (`PREVIEW["motion"]`): anda em linha reta até `ticks` e para. Com `to`, vai
    de `start` a `to` em `ticks`, com o topo do arco `arc` blocos acima da reta (`SpellProjectile.arcAt`)."""
    s, v = m.get("start", (0, 0, 0)), m.get("velocity", (0, 0, 0))
    t = min(k, int(m.get("ticks", 0)))
    if m.get("path"):                        # uma posição por tick (salto do jogador: a tabela do CONST)
        return tuple(float(v) for v in m["path"][min(t, len(m["path"]) - 1)])
    if m.get("to") is not None:
        u = t / max(1, int(m.get("ticks", 1)))
        lift = 4 * float(m.get("arc", 0)) * u * (1 - u)
        return tuple(float(s[j]) + (float(m["to"][j]) - float(s[j])) * u + (lift if j == 1 else 0) for j in range(3))
    return tuple(float(s[j]) + float(v[j]) * t for j in range(3))


def _aim_at(m, k):
    """A direção 3D da instância na prévia (malha com `aim`): `m["aim"]` (vetor ou função do tick), senão o rumo do passo."""
    if m.get("aim") is not None:
        return tuple(float(x) for x in (m["aim"](k) if callable(m["aim"]) else m["aim"]))
    n = int(m.get("ticks", 0))
    for q in (k, max(0, n - 1)):                       # parado (chegou): fica no último rumo
        a, b = _motion_at(m, q), _motion_at(m, q + 1)
        d = tuple(b[j] - a[j] for j in range(3))
        if any(abs(x) > 1e-6 for x in d):
            return d
    return (1.0, 0.0, 0.0)


def simulate(fx: Fx, frames_of, seed=7, radius=None, sources=(), walker=None, ground=None, plants=None,
             reduce_flashes=False, motion=None, blade_ends=None, skin=(), body=1.0, body_height=1.8):
    """Roda o efeito do tick 0 até o fim da cauda. `frames_of(sprite)` -> lista de ids de quadro.
    Com sustentação, segura o trecho por `fx.held()` ticks (como o `/osfx play`) e segue para a saída.
    `blade_ends(t, inner, outer)` -> (punho, ponta): o osso de verdade para as camadas `blade` (sem ele, a varrida
    de demonstração).
    `walker` (de `PREVIEW`): {"path": [[x, z], [x, z]], "speed", "from", "width"} anda dentro do efeito.
    `ground` e `plants` (de `PREVIEW`, "#rrggbb"): a cor do chão e das plantas para `ground_tint` e destroços.
    `reduce_flashes`: a opção do cliente "reduzir clarões" (sem piscar, luzes até 50%, sem tela de clarão).
    `motion` (de `PREVIEW`): {"start": [x, y, z], "velocity": [x, y, z], "ticks": n}, a entidade seguida (projétil):
    anda até `ticks` e some ali (a sustentação solta no `hold` do efeito; use o mesmo número)."""
    inst = Instance(seed=seed, scale=(radius / fx.radius) if radius else 1.0, sources=list(sources),
                    tick_seed=seed, skin=list(skin), body_scale=body, body_height=body_height)
    if ground:
        inst.ground = tuple(ColorCurve(ground).at(0))
    if plants:
        inst.plants = tuple(ColorCurve(plants).at(0))
    layers, sound_layers, decals, meshes, debris, waves = [], [], [], [], [], []
    bolts, lights, screens, shakes, ribbons, blade_layers = [], [], [], [], [], []
    flick = 0.0 if reduce_flashes else 1.0
    cap = 0.5 if reduce_flashes else 1.0
    for d in fx.layers:
        if d["type"] == "particle":
            layers.append(ParticleLayer(d, frames_of(d.get("sprite", "oldstories:fx_glow"))))
        elif d["type"] == "sound":
            sound_layers.append(d)
        elif d["type"] == "decal":
            decals.append(DecalLayer(d))
        elif d["type"] == "mesh":
            meshes.append(MeshLayer(d))
        elif d["type"] == "sheet":
            meshes.append(SheetLayer(d))
        elif d["type"] == "block_debris":
            debris.append(DebrisLayer(d))
        elif d["type"] == "ground_wave":
            waves.append(GroundWaveLayer(d))
        elif d["type"] == "bolt":
            bolts.append(BoltLayer(d))
        elif d["type"] == "light":
            lights.append(LightLayer(d))
        elif d["type"] == "screen" and not (reduce_flashes and d.get("flash")):
            screens.append(ScreenLayer(d))
        elif d["type"] == "hue_keep":
            screens.append(HueKeepLayer(d))
        elif d["type"] == "camera_shake":
            shakes.append(ShakeLayer(d))
        elif d["type"] == "ribbon":
            ribbons.append(RibbonLayer(d))
        elif d["type"] == "blade":
            blade_layers.append(BladeLayer(d, blade_ends))
    st = fx.steps or {}
    tracker = StepTracker(max(0.2, float(st.get("stride", 0.8))), (walker or {}).get("width", 0.6)) \
        if walker and fx.uses_steps() else None
    reach = fx.radius * inst.scale * max(0.05, float(st.get("reach", 1.0)))
    prints = {id(L): [] for L in decals}
    loops = {}                 # nome da camada -> SoundHit tocando
    clock = fx.playtime()
    tail = fx.tail()
    live: list[Particle] = []
    out, born, sounds, total, dec, walk, msh = [], [], [], 0, [], [], []
    f_bolts, f_lights, f_screens, f_shake, f_ticks, f_ribbons, f_blades = [], [], [], [], [], [], []
    if motion:
        inst.origin = _motion_at(motion, 0)
        inst.attached = True
    R = fx.radius * inst.scale
    drawn = fx.drawn_tail()
    last = -1
    for k in range(clock + tail + 1):
        for p in live:
            p.tick()
        live = [p for p in live if not p.dead]
        n = 0
        wpos = _walker_at(walker, k) if walker else None
        walk.append(wpos)
        frame_decals = []
        frame_meshes = []
        if motion:
            before = inst.origin
            inst.attached = k < int(motion.get("ticks", 0))
            inst.origin = _motion_at(motion, k)
            inst.moved = tuple(inst.origin[j] - before[j] for j in range(3))
        if k < clock:
            inst.steps = []
            if tracker is not None:
                inside = math.hypot(wpos[0], wpos[1]) <= reach
                inst.steps = tracker.tick(wpos, inside)
            tick, cycle = fx.effective(k)
            inst.tick_seed = seed if cycle == 0 else u64(seed ^ mix(cycle))
            last = tick
            inst.strikes = []
            inst.roots = []
            for L in bolts:
                L.tick(inst, tick, R, flick)
            for L in lights:
                L.tick(inst, tick, flick)
            for L in layers:
                new = L.spawn(inst, tick)
                n += len(new)
                live.extend(new)
            for L in debris:
                n += L.spawn(inst, tick, k)
            for L in waves:
                L.tick(inst, tick, k)
            for L in ribbons:
                L.tick(inst, tick, k)
            for d in sound_layers:
                if d.get("loop"):
                    _loop(d, inst, tick, k, loops, sounds)
                    continue
                for s in _sounds(d, inst, tick):
                    s.tick = k
                    sounds.append(s)
            for L in decals:
                if L.prints and L.active(tick):
                    for pos, yaw, _left in inst.steps:
                        prints[id(L)].append((pos[0], pos[2], yaw, k))
                if L.active(tick):
                    life = L.prints["life"] if L.prints else 0
                    pr = [(x, z, yaw, k - b) for x, z, yaw, b in prints[id(L)] if k - b <= life]
                    frame_decals.append((L, L.progress(tick), pr))
        elif k < clock + drawn:
            last = fx.clock() + (k - clock)          # cauda das camadas desenhadas: o relógio anda, nada nasce
        else:
            last = -1
        for L in meshes:
            if last >= 0 and L.visible(last):
                frame_meshes.append((L, L.progress(last)))
                if L.tether and len(inst.sources) >= 2 and not (motion or {}).get("tether"):       # a linha inteira (`playWhole`)
                    L.ropes[k] = tuple(float(inst.sources[-1][j]) - inst.origin[j] for j in range(3))
                if motion:
                    L.origins[k] = tuple(inst.origin)
                    if L.aim:
                        L.aims[k] = _aim_at(motion, k)
                    if L.tether and motion.get("tether"):
                        q = motion["tether"](k) if callable(motion["tether"]) else motion["tether"]
                        q = (q[0], q[1] + 1.8 * L.tether_at, q[2])                # `motion["tether"]` = os pés do alvo
                        L.ropes[k] = tuple(float(q[j]) - inst.origin[j] for j in range(3))
        f_bolts.append([(L, min(1.0, max(0.0, L.progress(last))), list(L.current)) for L in bolts
                        if last >= 0 and L.visible(last) and L.current])
        f_lights.append([(L, L.progress(last), L.intensity(last, cap),
                          list(inst.roots if L.at_roots else inst.strikes), tuple(inst.origin), L.spin * last)
                         for L in lights if last >= 0 and L.intensity(last, cap) > 0.003])
        f_screens.append([(L, L.progress(last)) for L in screens if last >= 0 and L.visible(last)])
        f_shake.append(min(MAX_SHAKE, sum(L.amount(last) for L in shakes)) if last >= 0 else 0.0)
        f_ticks.append(last)
        fr = []
        if last >= 0:
            for L in ribbons:
                pts, length = L.path(inst, k, last)
                if pts:
                    fr.append((L, pts, length, float(k)))
        f_ribbons.append(fr)
        fb = []
        if last >= 0:
            for L in blade_layers:
                st_ = L.strip(inst, k)
                if len(st_) >= 2 or (st_ and L.line > 0):
                    fb.append((L, st_))
        f_blades.append(fb)
        snaps = []
        for L in debris:
            snaps += L.snapshots(k, fx.radius * inst.scale, inst.scale)
        for L in waves:
            snaps += L.snapshots(k, inst.ground)
        for name, hit in loops.items():
            if hit.until is None and k >= clock:
                hit.until = clock + LOOP_FADE
        total += n
        born.append(n)
        out.append([snapshot(p) for p in live] + snaps)
        dec.append(frame_decals)
        msh.append(frame_meshes)
        if k >= clock and not live and not snaps and not fr and not fb and not any(L.pending(k) for L in waves):
            break                     # a cauda acabou antes da vida mais longa possível
    return Result(out, born, sounds, clock, total, dec, walk, inst.scale, msh, seed, tuple(inst.ground),
                  f_bolts, f_lights, f_screens, f_shake, f_ticks, f_ribbons, f_blades)


def _pitch(d, rnd):
    p = max(0.5, min(2.0, float(d.get("pitch", 1)))) * (1 + float(d.get("pitch_var", 0)) * (rnd.next_double() * 2 - 1))
    return max(0.5, min(2.0, p))


def _sounds(d, inst, tick):
    """`FxSoundLayer.tick`: toca no from; com every > 0, a cada every ticks até o to; com trigger "steps", um
    som por passo (até 4)."""
    frm = max(0, int(d.get("from", 0)))
    to = max(frm, int(d.get("to", frm)))
    if not frm <= tick <= to:
        return []
    h = fnv(d["name"])
    if d.get("trigger") == "steps":
        out = []
        for i, _step in enumerate(inst.steps[:4]):
            rnd = FxRandom.of(inst.tick_seed, h, tick, i)
            out.append(SoundHit(tick, d["name"], d.get("sound", ""), float(d.get("volume", 1)), _pitch(d, rnd)))
        return out
    every = max(0, int(d.get("every", 0)))
    if not (tick == frm or (every > 0 and (tick - frm) % every == 0)):
        return []
    rnd = FxRandom.of(inst.tick_seed, h, tick)
    return [SoundHit(tick, d["name"], d.get("sound", ""), float(d.get("volume", 1)), _pitch(d, rnd))]


def _loop(d, inst, tick, k, loops, sounds):
    """Laço (`"loop": true`): começa quando a camada fica ativa, some em 6 ticks quando ela sai da janela."""
    frm = max(0, int(d.get("from", 0)))
    to = max(frm, int(d.get("to", frm)))
    name = d["name"]
    on = frm <= tick <= to
    hit = loops.get(name)
    if on and (hit is None or hit.until is not None):
        rnd = FxRandom.of(inst.seed, fnv(name))
        hit = SoundHit(k, name, d.get("sound", ""), float(d.get("volume", 1)), _pitch(d, rnd))
        loops[name] = hit
        sounds.append(hit)
    elif not on and hit is not None and hit.until is None:
        hit.until = k + LOOP_FADE
