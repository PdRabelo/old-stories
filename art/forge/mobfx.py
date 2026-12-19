"""Prévia das partículas e dos golpes de um mob, lidas do JSON dele (o mesmo arquivo que vai para o jogo).

O servidor manda cada emissão como o `Burst.emit` do mod faz: offset [direita, cima, frente] girado com o mob,
forma (ponto, anel, disco, coluna), posição com sorteio gaussiano (`spread`) e velocidade gaussiana (`speed`).
O cliente 1.21.1 cria a partícula com a física da classe dela. As duas metades são aproximadas aqui com os números
das classes do cliente (tamanho, vida, gravidade, atrito, o que a classe faz com a velocidade pedida). Serve para
ver onde, quando e com que tamanho o efeito sai; não é pixel a pixel (as texturas das partículas viram formas).

Também desenha, nas animações de golpe:
- o boneco-alvo (caixa de jogador 0,6 x 1,8) parado à frente; leva o empurrão do golpe (knockback e lift como
  o `applyPush` do mod) e pisca de vermelho quando o golpe pega;
- no tick de cada golpe, a área da caixa de acerto no chão (`Mob.getAttackBoundingBox` inflada pelo `reach`,
  cortada pelo `arc`): vermelha se pega o alvo, cinza se erra;
- o avanço dos `lunges` (o mundo e o alvo andam para trás, o mob fica no centro do quadro).

Uso: `MobFx(mob_json, "kick").layers(t)` devolve (under, over) para `render.render(..., under=, over=)`.
"""
import math

import numpy as np
from PIL import Image, ImageDraw

from . import render as R


def _push(k, lift, no_chao=True):
    """(horizontal, vertical) que o corpo do jogador recebe depois do golpe: lab.fisica.recebido (o servidor monta
    0,2 + k, o fantasma anda um passo de atrito e o corpo recebe 2 ticks depois; conferido no jogo na F2)."""
    from .lab import fisica as LF
    h, _, vy = LF.recebido(LF.impacto(k, lift, "out", resistencia=LF.RESISTENCIA_REF), no_chao)
    return h, vy

ATTACK_BOX_REACH = math.sqrt(2.04) - 0.6
PLAYER_W, PLAYER_H = 0.6, 1.8
LUNGE_BRAKE = 0.35

# cor média da textura do bloco (as partículas de bloco ainda saem a 60% dessa cor: TerrainParticle)
BLOCK_RGB = {
    "minecraft:hay_block": (196, 164, 52), "minecraft:coarse_dirt": (119, 85, 59), "minecraft:dirt": (134, 96, 67),
    "minecraft:grass_block": (110, 140, 70), "minecraft:stone": (125, 125, 125), "minecraft:snow_block": (240, 248, 248),
    "minecraft:sand": (219, 207, 163), "minecraft:gravel": (131, 127, 126), "minecraft:oak_leaves": (70, 110, 40),
    "minecraft:mud": (60, 57, 61), "minecraft:packed_ice": (140, 180, 250), "minecraft:bone_block": (229, 225, 207),
}


def _bursts(mob, anim):
    """Linha do tempo da animação: emissões (tick, burst, de_golpe), golpes, investidas e a habilidade."""
    m = mob.get("model", {})
    out = dict(bursts=[], hits=[], lunges=[], slam=None, attack=None)
    for atk in m.get("attacks", []):
        if atk.get("anim") != anim:
            continue
        out["attack"] = atk
        out["bursts"] += [(b.get("tick", 0), b, False) for b in atk.get("effects", [])]
        out["hits"] += atk.get("hits", [])
        out["lunges"] += atk.get("lunges", [])
    for ab in mob.get("abilities", []):
        if ab.get("anim") != anim or ab.get("type") != "ground_slam":
            continue
        w = ab["windup_ticks"]
        out["slam"] = ab
        edge = {"type": "minecraft:dust", "color": ab.get("edge_color", [1, 0.3, 0.2]), "scale": 1.4}
        fill = {"type": "minecraft:dust", "color": ab.get("fill_color", [1, 0.5, 0.3]), "scale": 1.0}
        r = ab.get("radius", 3.0)
        for t in range(0, w, 2):                     # GroundSlamAbility.tickWindup: dois anéis a cada 2 ticks
            n = max(12, int(r * 10))
            out["bursts"].append((t, dict(particle=edge, count=n, shape="ring", radius=r, offset=[0, 0.15, 0],
                                          anchor="ground", exact_ring=True), False))
            rf = max(0.3, r * min(1.0, t / w))
            out["bursts"].append((t, dict(particle=fill, count=max(12, int(rf * 10)), shape="ring", radius=rf,
                                          offset=[0, 0.15, 0], anchor="ground", exact_ring=True), False))
        out["bursts"] += [(w, b, False) for b in ab.get("hit_particles", [])]
    ph = m.get("phases")
    ph = ph[0] if isinstance(ph, list) and ph else ph
    if isinstance(ph, dict) and ph.get("transition_anim") == anim:
        out["bursts"] += [(ph.get("burst_tick", 0), b, False) for b in ph.get("burst_particles", [])]
    dm = m.get("dormant") or {}
    if dm.get("wake_anim") == anim:
        out["bursts"] += [(b.get("tick", 0), b, False) for b in dm.get("wake_particles", [])]
    bw = mob.get("burrow")
    if bw:                                               # MobBurrow: o bloco de baixo quebrando e o golpe do despertar
        every = bw.get("dig_particles_every", 5)        # no jogo são 64 por vez; aqui menos, para ver o bicho
        hits = bw.get("wake_hits", []) if dm.get("wake_anim") == anim else []
        until = {dm.get("wake_anim"): min([h["tick"] for h in hits] or [dm.get("wake_ticks", 40)]),
                 dm.get("rest_anim"): dm.get("rest_anim_ticks", 40),
                 bw.get("surface_anim", "surface"): bw.get("surface_anim_ticks", 30)}.get(anim, 0)
        dig = dict(particle={"type": "minecraft:block", "block_state": "minecraft:sand"}, count=9, offset=[0, 0.3, 0],
                   spread=[0.3, 0.25, 0.3], speed=0.05)
        if every > 0:
            out["bursts"] += [(t, dig, False) for t in range(0, until, every)]
        out["hits"] += [dict(h, arc=360, round=True) for h in hits]
    return out


def _ground_travel(ticks):
    d, s = 0.0, 1.0
    for _ in range(ticks):
        d += s
        s *= 0.546
    return d


class MobFx:
    def __init__(self, mob, anim, length=None, lag=2, units=32.0, seed=7, target=None):
        self.mob, self.anim, self.lag, self.U = mob, anim, lag, units
        self.rng = np.random.default_rng(seed)
        tl = _bursts(mob, anim)
        self.tl = tl
        m = mob.get("model", {})
        self.half = m.get("width", 0.6) / 2
        self.eye = m.get("height", 1.8) * 0.85
        atk, slam = tl["attack"], tl["slam"]
        self.has_target = bool(tl["hits"] or slam)
        if target is None:
            if slam:
                target = self.half + PLAYER_W / 2 + slam.get("trigger_range", 2.0) * 0.6
            elif atk:
                gap = atk.get("max_range", 2.0) * (0.75 if tl["lunges"] else 0.8)
                target = self.half + PLAYER_W / 2 + gap
            elif tl["hits"]:                             # golpe do despertar: alguém dentro do raio
                target = self.half + PLAYER_W / 2 + 0.6
            else:
                target = 2.0
        self.target0 = target
        last = max([b[0] for b in tl["bursts"]] + [h["tick"] for h in tl["hits"]] + [0])
        n = int(math.ceil((length or 0) * 20)) + lag + 1
        self.n = max(n, last + 1)
        self._simulate()

    # ------------------------------------------------------------------ simulação por tick
    def _simulate(self):
        rng = self.rng
        tl = self.tl
        # golpe com janela: o alcance é medido de novo a cada tick dela e acerta uma vez só
        hits_at = {h["tick"] + k: h for h in tl["hits"] for k in range(h.get("window", 0) + 1)}
        struck = set()
        aimed = any(l.get("aim") for l in tl["lunges"])
        lunges_at = {l["tick"]: l for l in tl["lunges"]}
        mob_z, mob_v = 0.0, 0.0
        tz, ty, tvz, tvy = self.target0, 0.0, 0.0, 0.0
        tx, tvx = 0.0, 0.0                               # push "side": sai de lado da linha
        chega = {}                                       # empurrões a caminho do corpo (tick -> vx, vz, vy)
        flash = 0
        parts = []
        self.frames = []
        for tick in range(self.n):
            if tick in lunges_at:
                ln = lunges_at[tick]
                f = ln.get("forward", 0.0)
                if ln.get("aim") and self.has_target:
                    later = [h["tick"] for h in tl["hits"] if h["tick"] > tick]
                    ticks = max(1, (min(later) if later else tick + 1) - tick)
                    travel = (tz - mob_z) - (self.half * 2 + PLAYER_W) * 0.5 - 0.2
                    f = min(f, max(0.0, travel) / _ground_travel(ticks))
                mob_v += f                            # o jogo soma o empurrão à velocidade
            area = None
            if tick in hits_at:
                h = hits_at[tick]
                if aimed:                             # só o bote mirado freia no golpe
                    mob_v *= LUNGE_BRAKE
                box = self.half + ATTACK_BOX_REACH + h.get("reach", 0.6)
                arc = h.get("arc", 180)
                dz = tz - mob_z
                hit = self.has_target and abs(dz) <= box + PLAYER_W / 2 and (arc >= 360 or dz > 0) and ty < 3.0 \
                    and id(h) not in struck
                area = (box, -1 if h.get("round") else arc, hit)
                if hit:
                    struck.add(id(h))
                    flash = 4
                    k = h.get("knockback", 0.0)
                    # o corpo recebe o empurrão 2 ticks depois, com um passo de atrito do fantasma do servidor
                    # (lab.fisica.recebido, conferido no jogo na F2): chega no movimento do tick seguinte
                    vz_, vy_ = _push(k, h.get("lift", 0.0), ty <= 0)
                    if h.get("push") == "side":
                        side = _push(0.0, 0.0, ty <= 0)[0] / 0.4           # o fator do passo do fantasma
                        chega[tick + 1] = (-k * side, 0.2 * side, vy_)     # para a esquerda (câmera de perfil)
                    else:
                        chega[tick + 1] = (0.0, vz_, vy_)
                    for b in h.get("particles", []):
                        parts += self._emit(b, mob_z, (tz, ty))
            if tl["slam"] and tick == tl["slam"]["windup_ticks"]:
                r = tl["slam"].get("radius", 3.0)
                dz = tz - mob_z
                hit = abs(dz) <= r
                area = (r, -1, hit)
                if hit:
                    flash = 4
                    vz_, vy_ = _push(tl["slam"].get("knockback", 0.0), 0.0, ty <= 0)
                    chega[tick + 1] = (0.0, vz_, vy_)
            for t0, b, _ in tl["bursts"]:
                if t0 == tick:
                    parts += self._emit(b, mob_z, (tz, ty))
            # física dos jogadores/mob (blocos por tick), na ordem do jogo: anda, depois atrito
            if tick in chega:
                tvx, tvz, tvy = chega.pop(tick)
            mob_z += mob_v
            mob_v *= 0.546
            tz += tvz
            tx += tvx
            ty += tvy
            if ty <= 0:
                ty, tvy = 0.0, 0.0
                tvz *= 0.546
                tvx *= 0.546
            else:
                tvy = (tvy - 0.08) * 0.98
                tvz *= 0.91
                tvx *= 0.91
            alive = []
            for p in parts:
                p["age"] += 1
                if p["age"] >= p["life"]:
                    continue
                p["pos"] = p["pos"] + p["vel"]
                if p.get("floor") and p["pos"][1] < 0.02:
                    p["pos"][1] = 0.02
                    p["vel"] = p["vel"] * np.array([0.7, 0.0, 0.7])
                p["vel"] = p["vel"] * p["fric"]
                p["vel"][1] -= p["grav"] * 0.04
                p["vel"][1] += p.get("rise", 0.0)
                alive.append(p)
            parts = alive
            self.frames.append(dict(mob_z=mob_z, target=(tz, ty), target_x=tx, flash=flash > 0, area=area,
                                    parts=[dict(p) for p in parts]))
            flash = max(0, flash - 1)
        # a área de acerto fica mais 3 ticks no chão (só para ler a prévia), onde o mob estava no golpe
        for i, f in enumerate(self.frames):
            if f["area"] and not f.get("_spread"):
                for k in range(1, 4):
                    if i + k < len(self.frames) and not self.frames[i + k]["area"]:
                        self.frames[i + k]["area"] = f["area"]
                        self.frames[i + k]["_spread"] = True
                        self.frames[i + k]["area_mob_z"] = f["mob_z"]
                f["area_mob_z"] = f["mob_z"]

    def _emit(self, b, mob_z, target):
        """Burst.emit: base pela âncora, offset girado com o mob (aqui o mob olha para +frente)."""
        rng = self.rng
        anchor = b.get("anchor", "mob")
        off = np.array(b.get("offset", [0, 0, 0]), float)
        if anchor == "target":
            base = np.array([0.0, target[1], target[0]])
        elif anchor == "eye":
            base = np.array([0.0, self.eye, mob_z])
        else:
            base = np.array([0.0, 0.0, mob_z])
        at = base + off
        spread = np.array(b.get("spread", [0, 0, 0]), float)
        speed = float(b.get("speed", 0.0))
        count = int(b.get("count", 8))
        shape = b.get("shape", "point")
        r = float(b.get("radius", 1.0))
        pts = []
        for i in range(count):
            if shape == "ring":
                a = 2 * math.pi * i / count
                c = at + np.array([math.cos(a) * r, 0, math.sin(a) * r])
            elif shape in ("disc", "column"):
                a = 2 * math.pi * rng.random()
                rr = r * math.sqrt(rng.random())
                c = at + np.array([math.cos(a) * rr, spread[1] * i / count if shape == "column" else 0, math.sin(a) * rr])
            else:
                c = at
            sp = spread.copy()
            if shape == "column":
                sp[1] = 0
            pos = c + rng.normal(size=3) * sp
            vel = rng.normal(size=3) * speed
            p = self._particle(b["particle"], pos, vel)
            if p:
                pts += p if isinstance(p, list) else [p]
        return pts

    def _particle(self, opt, pos, vel):
        """Números das classes do cliente 1.21.1 (Particle, TerrainParticle, DustParticleBase, CritParticle,
        AttackSweepParticle, ExplodeParticle, HugeExplosionParticle, GustParticle, GustSeedParticle)."""
        rng = self.rng
        typ = opt["type"]
        r = rng.random

        def base_vel(v):                                  # Particle(level, x, y, z, xd, yd, zd)
            v = v + rng.uniform(-1, 1, 3) * 0.4
            f = (r() + r() + 1) * 0.15
            n = np.linalg.norm(v) or 1.0
            v = v / n * f * 0.4
            v[1] += 0.1
            return v

        q = 0.1 * (r() * 0.5 + 0.5) * 2                  # quadSize base (meia largura)
        P = dict(pos=np.array(pos, float), age=0, fric=0.98, grav=0.0, alpha=1.0, shape="square")
        if typ == "minecraft:block":
            st = opt.get("block_state", {})
            name = st if isinstance(st, str) else st.get("Name", "")
            c = np.array(BLOCK_RGB.get(name, (140, 130, 120)), float) * 0.6
            P.update(vel=base_vel(vel), life=int(4 / (r() * 0.9 + 0.1)), h=q / 2, rgb=c * (0.85 + 0.3 * r()),
                     grav=1.0, floor=True)
        elif typ == "minecraft:dust":
            s = float(opt.get("scale", 1.0))
            col = np.array(opt.get("color", [1, 0, 0]), float) * 255 * (r() * 0.4 + 0.6)
            P.update(vel=base_vel(vel) * 0.1, life=max(1, int(8 / (r() * 0.8 + 0.2) * s)), h=q * 0.75 * s,
                     rgb=col, fric=0.96)
        elif typ == "minecraft:crit":
            v = base_vel(np.zeros(3)) * 0.1 + vel * 0.4
            g = (r() * 0.3 + 0.6) * 255
            P.update(vel=v, life=max(1, int(6 / (r() * 0.8 + 0.6))), h=q * 0.75, rgb=np.array([g, g, g * 0.95]),
                     fric=0.7, grav=0.5, shape="star")
        elif typ == "minecraft:sweep_attack":
            g = (r() * 0.6 + 0.4) * 255
            P.update(vel=np.zeros(3), life=4, h=1.0 - vel[0] * 0.5, rgb=np.array([g, g, g]), fric=1.0,
                     shape="sweep", alpha=0.9)
        elif typ == "minecraft:poof":
            g = (r() * 0.3 + 0.7) * 255
            v = vel + rng.uniform(-1, 1, 3) * 0.05
            P.update(vel=v, life=int(16 / (r() * 0.8 + 0.2)) + 2, h=q * (r() * 2 + 0.2) * 0.9, rgb=np.array([g] * 3),
                     fric=0.9, shape="puff", alpha=0.9, rise=0.004)
        elif typ == "minecraft:explosion":
            g = (r() * 0.6 + 0.4) * 255
            P.update(vel=np.zeros(3), life=6 + int(r() * 4), h=2.0 * (1 - vel[0] * 0.5), rgb=np.array([g] * 3),
                     fric=1.0, shape="puff", alpha=0.85)
        elif typ in ("minecraft:gust", "minecraft:small_gust"):
            P.update(vel=np.zeros(3), life=12 + int(r() * 4), h=1.0 if typ == "minecraft:gust" else 0.15,
                     rgb=np.array([235.0, 240, 245]), fric=1.0, shape="gust", alpha=0.85)
        elif typ in ("minecraft:gust_emitter_small", "minecraft:gust_emitter_large"):
            scale, n = (1.0, 2) if typ.endswith("small") else (3.0, 7)
            out = []
            for _ in range(n):
                p = pos + np.array([(r() - r()) * scale, (r() - r()) * scale, (r() - r()) * scale])
                out.append(dict(P, pos=p, vel=np.zeros(3), life=12 + int(r() * 4), h=1.0,
                                rgb=np.array([235.0, 240, 245]), fric=1.0, shape="gust", alpha=0.85))
            return out
        elif typ == "minecraft:dust_plume":
            g = 0.85 + 0.15 * r()
            P.update(vel=vel * 0.5 + np.array([0, 0.03, 0]), life=int(8 / (r() * 0.8 + 0.2) * 0.75) + 4,
                     h=q * 1.5, rgb=np.array([225.0, 215, 195]) * g, fric=0.94, shape="puff", alpha=0.85, rise=0.004)
        else:
            P.update(vel=base_vel(vel), life=int(8 / (r() * 0.8 + 0.2)), h=q, rgb=np.array([200.0] * 3))
        P["life"] = max(1, P["life"])
        return P

    # ------------------------------------------------------------------ desenho
    def frame(self, t):
        i = int(round(t * 20)) + self.lag
        return self.frames[max(0, min(len(self.frames) - 1, i))]

    def layers(self, t, area=True, dummy=True):
        f = self.frame(t)
        U = self.U
        mob_z = f["mob_z"]

        def to_model(p):                                   # mundo (direita, cima, frente) -> modelo (+X, +Y, -Z)
            return np.array([p[0] * U, p[1] * U, -(p[2] - mob_z) * U])

        def under(img, zb, cam):
            if area and f["area"]:
                box, arc, hit = f["area"]
                cz = f.get("area_mob_z", mob_z)
                pts = []
                if arc == -1:                              # habilidade: círculo
                    for k in range(48):
                        a = 2 * math.pi * k / 48
                        pts.append((box * math.cos(a), 0.03, cz + box * math.sin(a)))
                else:
                    a0 = -min(arc, 360) / 2
                    steps = 64
                    if arc < 360:
                        pts.append((0, 0.03, cz))
                    for k in range(steps + 1):
                        a = math.radians(a0 + min(arc, 360) * k / steps)
                        d = box / max(abs(math.cos(a)), abs(math.sin(a)))
                        pts.append((d * math.sin(a), 0.03, cz + d * math.cos(a)))
                S = cam.project(np.array([to_model(p) for p in pts]))
                H2, W2 = zb.shape
                mask = Image.new("L", (W2, H2), 0)
                ImageDraw.Draw(mask).polygon([(float(x), float(y)) for x, y, _ in S], fill=255)
                M = np.asarray(mask, float)[..., None] / 255.0 * 0.38
                col = np.array([215.0, 50, 40]) if hit else np.array([120.0, 120, 130])
                img[:] = img * (1 - M) + col * M
            if dummy and self.has_target:
                tz, ty = f["target"]
                x0, x1 = f["target_x"] - PLAYER_W / 2, f["target_x"] + PLAYER_W / 2
                z0, z1 = tz - PLAYER_W / 2, tz + PLAYER_W / 2
                y0, y1 = ty, ty + PLAYER_H
                V = lambda x, y, z: to_model((x, y, z))
                faces = [((V(x0, y0, z0), V(x1, y0, z0), V(x1, y1, z0), V(x0, y1, z0)), 0.85),
                         ((V(x0, y0, z1), V(x1, y0, z1), V(x1, y1, z1), V(x0, y1, z1)), 0.7),
                         ((V(x0, y0, z0), V(x0, y0, z1), V(x0, y1, z1), V(x0, y1, z0)), 0.75),
                         ((V(x1, y0, z0), V(x1, y0, z1), V(x1, y1, z1), V(x1, y1, z0)), 0.75),
                         ((V(x0, y1, z0), V(x1, y1, z0), V(x1, y1, z1), V(x0, y1, z1)), 1.0)]
                base = np.array([225.0, 70, 60]) if f["flash"] else np.array([150.0, 160, 185])
                for quad, shade in faces:
                    c = base * shade
                    R.raster_into(img, zb, cam.project(np.array(quad)), np.zeros((4, 2)),
                                  lambda u, v, c=c: (np.broadcast_to(c, u.shape + (3,)), np.ones(u.shape)))

        def over(img, zb, cam):
            H2, W2 = zb.shape
            ps = sorted(f["parts"], key=lambda p: cam.project(to_model(p["pos"])[None])[0, 2])
            for p in ps:
                sx, sy, dz = cam.project(to_model(p["pos"])[None])[0]
                life_t = p["age"] / max(1, p["life"])
                h = p["h"] * U * cam.scale
                if p["shape"] == "puff":
                    h *= 0.6 + 0.6 * life_t if p["h"] < 1.5 else 1.0
                if p["shape"] == "dust":
                    pass
                hp = max(0.8, h)
                xa, xb = int(max(0, math.floor(sx - hp))), int(min(W2 - 1, math.ceil(sx + hp)))
                ya, yb = int(max(0, math.floor(sy - hp))), int(min(H2 - 1, math.ceil(sy + hp)))
                if xa > xb or ya > yb:
                    continue
                xs = np.arange(xa, xb + 1)[None, :] + 0.5 - sx
                ys = np.arange(ya, yb + 1)[:, None] + 0.5 - sy
                d = np.hypot(xs, ys)
                shape = p["shape"]
                if shape == "square":
                    m = (np.abs(xs) <= hp) & (np.abs(ys) <= hp)
                elif shape == "star":
                    m = ((np.abs(xs) <= hp * 0.3) & (np.abs(ys) <= hp)) | ((np.abs(ys) <= hp * 0.3) & (np.abs(xs) <= hp))
                elif shape == "puff":
                    m = d <= hp
                elif shape == "gust":
                    ang = np.arctan2(ys, xs) + life_t * 6.0
                    m = (d <= hp) & (d >= hp * (0.45 + 0.25 * ((ang % (2 * math.pi)) / (2 * math.pi))))
                elif shape == "sweep":
                    m = (d <= hp) & (d >= hp * 0.62) & (ys <= hp * 0.15)
                else:
                    m = d <= hp
                sub = zb[ya:yb + 1, xa:xb + 1]
                m &= dz > sub
                if not m.any():
                    continue
                a = p["alpha"]
                if shape in ("puff", "gust"):
                    a *= (1 - life_t) ** 0.6
                if shape == "sweep":
                    a *= 1 - 0.5 * life_t
                A = np.full(d.shape, a)
                if shape == "puff":                       # nuvem: borda macia (a textura do jogo é um tufo)
                    A *= np.clip(1 - (d / hp) ** 2, 0, 1) ** 0.8 * 0.85
                elif shape == "gust":
                    A *= 0.7
                reg = img[ya:yb + 1, xa:xb + 1]
                reg[m] = reg[m] * (1 - A[m][:, None]) + p["rgb"] * A[m][:, None]

        return under, over
