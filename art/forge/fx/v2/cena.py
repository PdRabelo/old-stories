"""Cena de chefe em perspectiva: o momento inteiro de uma luta, com o mob de verdade (modelo, animação, textura da fase, brilho e
halos) e todos os efeitos V2 da linha do tempo dele, no salão de pedra, com profundidade.

Nasceu nos efeitos 9 e 10 do Campeão Caído: `pov` e `onmob` só abrem golpes, e a troca de fase, o fim ajoelhado e a sombra
arrancada não são golpes. Aqui os cues saem do próprio JSON que a forja do mob escreve, então o que se vê é o que vai para o jogo.

    python -m forge.fx.v2.cena <mob> <momento> <skill> [--phase N] [--dist 7] [--side 20] [--eye 1.62] [--look 1.3]
        [--sheet 10,20,30] [--tag nome] [--tail 30] [--alvo dist,lado] [--hall 12] [--size 854x480] [--terceira]

momento: o `anim` de um golpe; `fase2`, `fase3` (a troca que entra nessa fase: `boss.phases[].fx`); `fim` (`boss.defeat.fx`);
`sumir` (`boss.minion.vanish_fx`); `atordoar` (`boss.minion.stagger`: `hit_fx` e `stun_fx`); `acordar`
(`boss.minion.wake_fx`).
O mundo: a frente do mob é +x, a direita dele é +z, y para cima; a câmera fica a `dist` blocos, `side` graus fora da frente dele.
Desenha: mob, partículas, malhas, decalques, luzes, fitas e rastros presos a osso, chão erguido, tela e tremor. As linhas do
passo (`line_marker.fx`, `line_hits.fx`), a marca do Eco e o acerto (`hit_fx`, no peito do alvo) entram sozinhos.
Não desenha: ondas que viajam (`projectiles`, `fissures`), cicatrizes, pilares.
Grava art/forge/out/fx/<skill>/cena/<mob>_<momento>[_<tag>].mp4 (+ .png com `--sheet`) e devolve os quadros."""
from __future__ import annotations

import importlib
import json
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from forge import pendente
from forge import render as R
from forge.fx.v2 import sim
from forge.fx.v2.__main__ import OUT, load
from forge.fx.v2.api import Fx
from forge.fx.v2.compose import _sprites
from forge.fx.v2.onmob import ASSETS, _our_sounds
from forge.fx.v2.preview import Cam, Painter
from forge.fx.v2.stage import Play, Stage, View, _Camera, _splat

BLEND = 2                    # ticks de transição do controlador: no tick N do JSON a animação está em (N - 2) / 20 s
CEIL = 8.0
STONE = "#6f6b66"
MOBS = OUT.parent


def fx_from_json(path: Path) -> Fx:
    d = json.loads(path.read_text(encoding="utf-8"))
    f = Fx(path.stem, d.get("name", path.stem), d.get("radius", 1.0), d.get("length"), sustain=d.get("sustain"),
           hold=d.get("hold"), steps=d.get("steps"), turn=d.get("turn", False), bone_at=d.get("bone_at"))
    f.layers = d["layers"]
    return f


class Mob:
    """O mob exportado pela forja (art/forge/out/<mob>/), pronto para pôr no palco."""

    def __init__(self, ident):
        d = MOBS / ident
        self.ident = ident
        self.geo = R.Geo(str(d / f"{ident}.geo.json"))
        self.anims = R.Animations(str(d / f"{ident}.animation.json"))
        self.data = json.loads((d / f"{ident}.mob.json").read_text(encoding="utf-8"))
        novo = importlib.import_module(f"forge.mobs.{ident}").mob_json(ident)
        pendente.enxertar(ident, novo)                      # o que o jogo vai tocar hoje, não o que espera parecer
        self.data["model"] = {**self.data["model"], **novo["model"],
                              "render_scale": self.data["model"].get("render_scale", 1.0)}
        self.model = self.data["model"]
        self.boss = self.model.get("boss", {})
        self.units = 16 / (self.model.get("render_scale", 1.0) * float(self.data.get("scale", 1.0)))
        self.tex = {}
        for n in (1, 2, 3):
            f = d / (f"{ident}.png" if n == 1 else f"{ident}_p{n}.png")
            if f.exists():
                t = np.asarray(Image.open(f).convert("RGBA"), np.float32) / 255
                g = d / f.name.replace(".png", "_glowmask.png")
                glow = np.asarray(Image.open(g).convert("RGBA"), np.float32)[..., 3] / 255 if g.exists() else np.zeros(t.shape[:2])
                h = d / f.name.replace(".png", "_halo.json")
                self.tex[n] = (t, glow, json.loads(h.read_text(encoding="utf-8"))["halos"] if h.exists() else [])

    def texture(self, n):
        return self.tex.get(n) or self.tex[1]

    def has(self, anim):
        try:
            self.anims.find(anim)
            return True
        except KeyError:
            return False

    def pose(self, *layers):
        """[(animação, segundos)] uma por cima da outra; laço dá a volta, o resto segura no fim."""
        out = {}
        for name, t in layers:
            if not name or not self.has(name):
                continue
            L = self.anims.length(name)
            loop = self.anims.anims[self.anims.find(name) if isinstance(self.anims.find(name), str) else name].get("loop") \
                if hasattr(self.anims, "anims") and isinstance(self.anims.find(name), str) else False
            t = t % L if loop and L > 0 else min(t, L - 1e-4)
            out.update(self.anims.pose(name, max(0.0, t)))
        return out


class Actor:
    """Um corpo no palco: `pose(t)`, `at(t)` (blocos), `phase(t)` (textura), `show(t)`."""

    def __init__(self, mob, pose, at=None, phase=None, show=None, yaw=0.0):
        self.mob, self.pose = mob, pose
        self.at = at or (lambda t: (0.0, 0.0, 0.0))
        self.phase = phase or (lambda t: 1)
        self.show = show or (lambda t: True)
        self.yaw = yaw
        self._mats = {}

    def world(self, p, t):
        """Unidades da geometria (x direita, y cima, z trás) -> blocos no mundo."""
        p = np.asarray(p, float) / self.mob.units
        c, s = math.cos(self.yaw), math.sin(self.yaw)
        f, r = -p[..., 2], p[..., 0]
        a = self.at(t)
        return np.stack([f * c - r * s + a[0], p[..., 1] + a[1], f * s + r * c + a[2]], -1)

    def local(self, p, t):
        """Idem, no referencial do efeito preso (frente, cima, direita) a partir da origem do mundo."""
        p = np.asarray(p, float) / self.mob.units
        c, s = math.cos(-self.yaw), math.sin(-self.yaw)
        a = self.at(t)
        ax, az = a[0] * c - a[2] * s, a[0] * s + a[2] * c
        return np.stack([-p[..., 2] + ax, p[..., 1] + a[1], p[..., 0] + az], -1)

    def bone(self, name, off, t, f=1.0):
        key = round(t * 6)
        if key not in self._mats:
            self._mats[key] = R.bone_matrices(self.mob.geo, self.pose(key / 6))
        b = self.mob.geo.bones[name]
        q = b["pivot"] + np.array([-off[0], off[1], off[2]], float) * f
        return tuple(self.local((self._mats[key][name] @ np.r_[q, 1.0])[:3], t))

    def draw(self, img, inv, cam, t, ambient):
        if not self.show(t):
            return []
        tex, glow, halos = self.mob.texture(self.phase(t))
        th, tw = tex.shape[:2]
        pose = self.pose(t)
        for P, UV, n, _ in R.build_triangles(self.mob.geo, pose):
            W = self.world(P, t)
            if W[:, 1].max() < 0:
                continue
            nw = self.world(np.array([[0, 0, 0], n]), t)
            nw = nw[1] - nw[0]
            if nw @ (cam.eye - W[0]) <= 0:
                continue
            S = cam.project(W)
            if S[:, 2].min() < 0.12:
                continue
            S[:, 2] = 1 / S[:, 2]
            lit = min(1.0, 0.4 + 0.6 * (max(0.0, n @ R._L0) + max(0.0, n @ R._L1))) * ambient

            def color(u, v, lit=lit):
                iu = np.clip(np.floor(u - 1e-4 * np.sign(u)), 0, tw - 1).astype(int)
                iv = np.clip(np.floor(v - 1e-4 * np.sign(v)), 0, th - 1).astype(int)
                q, g = tex[iv, iu], glow[iv, iu][..., None]
                return q[..., :3] * (lit * (1 - g) + g), q[..., 3]
            R.raster_into(img, inv, S, UV, color)
        out = []
        for h in halos:
            if h["bone"] not in self.mob.geo.bones:
                continue
            m = R.bone_matrices(self.mob.geo, pose)[h["bone"]]
            if np.linalg.norm(m[:3, 0]) < 1e-3:
                continue
            o = self.mob.geo.bones[h["bone"]]["pivot"] + np.array([-h["offset"][0], h["offset"][1], h["offset"][2]], float)
            a = h["alpha"] * (1 + h.get("pulse", 0) * math.sin(math.tau * t / 20 / max(0.1, h.get("period", 2))))
            out.append((self.world((m @ np.r_[o, 1.0])[:3], t), 2 * h["radius"] / self.mob.units,
                        np.asarray(h["color"], np.float32) / 255, a, h.get("toward_camera", 0) / self.mob.units))
        return out

    def skin(self, t, n=500, seed=3):
        """A pele na pose do tick, como o `BodySkin`: [(ponto, normal)] no referencial do efeito."""
        rng = np.random.default_rng(seed)
        quads = [(P, nrm) for P, _, nrm, _ in R.build_triangles(self.mob.geo, self.pose(t))]
        w = np.array([np.linalg.norm(np.cross(P[1] - P[0], P[3] - P[0])) for P, _ in quads])
        out = []
        for i in rng.choice(len(quads), n, p=w / w.sum()):
            P, k = quads[i]
            u, v = rng.random(2)
            p = (P[0] + (P[1] - P[0]) * u + (P[3] - P[0]) * v) / self.mob.units
            out.append(((-p[2] - k[2] * 0.03, p[1] + k[1] * 0.03, p[0] + k[0] * 0.03), (-k[2], k[1], k[0])))
        return out


class Player:
    """O alvo: as caixas do modelo do jogador, cor lisa."""

    def __new__(cls, at, face=math.pi):
        from forge.fx.v2.onbody import _human
        geo, tex, _pose, _w, _h, rs = _human()
        m = object.__new__(Mob)
        m.ident, m.geo, m.units = "jogador", geo, 16 / rs
        t = np.asarray(tex, np.float32) / 255
        m.tex = {1: (t, np.zeros(t.shape[:2]), [])}
        return Actor(m, lambda t: {}, lambda t: at, yaw=face)


def hall(cam, half, dusk):
    """O salão: chão e teto em blocos, paredes, escurecendo com a distância. -> (imagem, profundidade)."""
    img = np.zeros((cam.h, cam.w, 3), np.float32)
    best = np.full((cam.h, cam.w), np.inf, np.float32)
    base = np.array([0.36, 0.345, 0.33])
    tone = lambda a, b: 0.86 + 0.14 * ((np.floor(a) * 12.9898 + np.floor(b) * 78.233) * 0.7137 % 1.0)      # noqa: E731
    grain = lambda a, b: 0.95 + 0.1 * ((np.floor(a * 16) * 5.131 + np.floor(b * 16) * 9.727) * 0.3179 % 1.0)  # noqa: E731
    with np.errstate(divide="ignore", invalid="ignore"):
        for y, g in ((0.0, 1.0), (CEIL, 0.55)):
            t = (y - cam.eye[1]) / cam.rays[..., 1]
            t = np.where(np.isfinite(t) & (t > 0.05), t, np.inf)
            k = np.where(np.isfinite(t), t, 0)
            x, z = cam.eye[0] + cam.rays[..., 0] * k, cam.eye[2] + cam.rays[..., 2] * k
            ok = (np.abs(x) <= half) & (np.abs(z) <= half) & (t < best)
            edge = np.minimum(np.minimum(x % 1, 1 - x % 1), np.minimum(z % 1, 1 - z % 1)) < 0.03
            c = g * tone(x, z) * grain(x, z) * np.where(edge, 0.8, 1) / (1 + k / 45)
            img[ok], best[ok] = (base * c[..., None])[ok], t[ok]
        for ax in (0, 2):
            for side in (-half, half):
                t = (side - cam.eye[ax]) / cam.rays[..., ax]
                k = np.where(np.isfinite(t) & (t > 0), t, 1e6)
                y = cam.eye[1] + cam.rays[..., 1] * k
                o = cam.eye[2 - ax] + cam.rays[..., 2 - ax] * k
                ok = (k < best) & (y >= 0) & (y <= CEIL)
                c = 0.75 * tone(o, y) * grain(o, y) / (1 + k / 45)
                img[ok], best[ok] = (base * c[..., None])[ok], k[ok]
    return (img * dusk).astype(np.float32), np.where(np.isfinite(best), best, 1e6).astype(np.float32)


class Cena(Stage):
    """O palco com atores GeckoLib, rastros de osso e efeitos já instalados (além dos do módulo)."""

    def __init__(self, skill, size=(854, 480), dusk=0.9, half=12.0):
        super().__init__(skill, size, dusk)
        self.half = half

    def effect(self, ident):
        ident = ident.split(":")[-1]
        if ident not in self.fxs:
            path = ASSETS / "fx" / f"{ident}.json"           # ainda não instalado: o último que a forja gerou
            self.fxs[ident] = fx_from_json(path if path.exists() else next(OUT.glob(f"*/{ident}.json"), path))
            self.hidden[ident] = {l["name"] for l in self.fxs[ident].layers if l.get("own_view") is False}
        return self.fxs[ident]

    def _blades(self, img, zb, cam, p, res, pt, k):
        for L, strip in (res.blades[k] if k < len(res.blades) else ()):
            if L.line > 0 or len(strip) < 2:
                continue
            A, B = (np.asarray([s[i] for s in strip], float) for i in (0, 1))
            age = np.asarray([s[2] for s in strip], float)
            from forge.fx.v2.stage import _spin
            A, B = _spin(A, p.yaw) + np.asarray(p.at), _spin(B, p.yaw) + np.asarray(p.at)
            pa, pb = cam.project(A), cam.project(B)
            if min(pa[:, 2].min(), pb[:, 2].min()) < 0.2:
                continue
            n = int(min(1500, max(8, np.hypot(*np.diff(pb[:, :2], axis=0).T).max() * (len(B) - 1) * 1.6)))
            m = int(min(500, max(4, np.hypot(*(pb - pa)[:, :2].T).max() * 1.6)))
            src = np.linspace(0, len(strip) - 1, n)
            j = np.floor(src).astype(int).clip(0, len(strip) - 2)
            f = (src - j)[:, None]
            Ai, Bi = A[j] * (1 - f) + A[j + 1] * f, B[j] * (1 - f) + B[j + 1] * f
            ai = age[j] * (1 - f[:, 0]) + age[j + 1] * f[:, 0]
            ac = np.linspace(0, 1, m)
            pos = Ai[:, None] + (Bi - Ai)[:, None] * ac[None, :, None]
            U = np.broadcast_to((ac * (1 - 1e-6))[None], (n, m))
            V = np.broadcast_to(np.clip(ai, 0, 0.9999)[:, None], (n, m))
            smp = self._texture(pt, L.texture, U, V).reshape(-1, 4)
            col = np.repeat(np.array([L.color.at(x) for x in ai], np.float32), m, 0)
            al = np.repeat(np.clip(np.array([L.alpha.at(x) for x in ai], np.float32), 0, 1), m)
            _splat(img, zb, cam, pos.reshape(-1, 3), smp[:, :3] * col, smp[:, 3] * al, L.blend == "additive")

    def film(self, total, view, actors, plays, path, picks=(), label=None, extra_sounds=(), first_person=False, skill=None,
             overlay=None):
        """`plays`: [(Play, {"motion", "blade_ends", "skin", "body"...})]."""
        from forge.sound import bank, mix
        runs = []
        self.own = first_person
        for n, (p, kw) in enumerate(plays):
            f = self.effect(p.ident)
            old = f.hold
            if p.hold is not None and f.sustain:
                f.hold = p.hold
            res = sim.simulate(f, self.sprites.frames, seed=p.seed + n, radius=p.radius, ground=STONE, **kw)
            f.hold = old
            runs.append((p, res, Painter(self.sprites, Cam(0, 30, 20, (0, 0, 0), (8, 8)), (8, 8), seed=p.seed + n,
                                         scale=res.scale)))
        frames, room, last = [], None, None
        glow = np.asarray(Image.open(ASSETS / "textures/fx/fx_light.png").convert("RGB"), np.float32) / 255 \
            if (ASSETS / "textures/fx/fx_light.png").exists() else None
        for t in range(total):
            v = view(t)
            cam = _Camera(v, self.size)
            if repr(v) != last:
                room, last = hall(cam, self.half, self.dusk), repr(v)
            img, zb = room[0].copy(), room[1].copy()
            inv = 1 / zb
            halos = []
            for a in actors:
                halos += a.draw(img, inv, cam, float(t), self.dusk)
            zb = (1 / inv).astype(np.float32)
            shake, screens = 0.0, []
            for p, res, pt in runs:
                k = t - p.tick
                if 0 <= k < len(res.frames) and (p.stop is None or t < p.stop):
                    self._blades(img, zb, cam, p, res, pt, k)
                    s, q = self._effect(img, zb, cam, p, res, pt, k, t)
                    screens.append((pt, s))
                    shake += q
            for at, size, rgb, al, near in halos:
                d = cam.eye - at
                at = at + d / max(1e-6, np.linalg.norm(d)) * near
                _halo(img, zb, cam, at, size, rgb, al, glow)
            np.clip(img, 0, 1, out=img)
            for pt, s in screens:
                if s:
                    img = pt.screens(img, s)
            img = Painter.shake(img, shake, t)
            im = Image.fromarray((np.clip(img, 0, 1) * 255 + 0.5).astype(np.uint8), "RGB")
            if overlay:                                     # falas e barra (forge.gui.falas): por cima de tudo, como no jogo
                im = overlay(im, cam, t)
            if label:
                ImageDraw.Draw(im).text((6, 4), label(t), fill=(200, 196, 210))
            frames.append(im)
        hits = [(s.tick + p.tick, s.sound, s.volume * p.volume, s.pitch,
                 None if s.until is None else min(s.until + p.tick, p.stop or 10 ** 6))
                for p, res, _ in runs if p.sound for s in res.sounds if p.stop is None or s.tick + p.tick < p.stop]
        ours = _our_sounds(skill or self.skill)
        ours.update({r.sound.id: r.audio for r in (bank.render(s) for s in getattr(self.mod, "sounds", list)())})
        audio, missing = mix.track(hits + list(extra_sounds), len(frames), ours)
        path.parent.mkdir(parents=True, exist_ok=True)
        mix.video(frames, audio, path)
        if picks:
            cols = 3
            W, H = self.size
            sheet = Image.new("RGB", (W * cols, H * math.ceil(len(picks) / cols)))
            for i, t in enumerate(picks):
                sheet.paste(frames[min(t, total - 1)], (i % cols * W, i // cols * H))
            sheet.save(path.with_suffix(".png"))
        print("ok", path, f"(sem som: {missing})" if missing else "")
        return frames


def _halo(img, zb, cam, at, size, rgb, al, glow):
    s = cam.project(at)[0]
    if s[2] < 0.3 or al <= 0:
        return
    n = max(2, int(round(cam.foc * size / s[2])))
    if n > 700:
        return
    y, x = np.mgrid[0:n, 0:n] + 0.5
    k = np.clip(1 - np.hypot(x - n / 2, y - n / 2) / (n / 2), 0, 1)[..., None] ** 2
    x0, y0 = int(round(s[0] - n / 2)), int(round(s[1] - n / 2))
    X0, Y0, X1, Y1 = max(0, x0), max(0, y0), min(cam.w, x0 + n), min(cam.h, y0 + n)
    if X1 <= X0 or Y1 <= Y0:
        return
    vis = (s[2] < zb[Y0:Y1, X0:X1] + 0.05)[..., None]
    img[Y0:Y1, X0:X1] += k[Y0 - y0:Y1 - y0, X0 - x0:X1 - x0] * rgb * al * vis


# ================================================================================================== o momento de um mob


def moment(mob: Mob, what, phase=1):
    """O roteiro de um momento: dict(pose, phase, length, cues, sounds, root, extra)."""
    b, m = mob.boss, mob.model
    sec = lambda t: max(0.0, t - BLEND) / 20                                     # noqa: E731
    if what.startswith("fase"):
        n = int(what[4:])
        ph = b["phases"][n - 2]
        L, burst = ph["transition_ticks"], ph["burst_tick"]
        idle = ph.get("idle_anim", "idle")

        def pose(t):
            if t < L:
                return mob.pose((ph["transition_anim"], sec(t)), (f"phase_break{n}", sec(t)))
            return mob.pose((idle, (t - L) / 20), (f"phase{n}", (t - L) / 20))
        snd = [(0, s) for s in ph.get("start_sounds", [])] + [(burst, s) for s in ph.get("burst_sounds", [])]
        return dict(pose=pose, phase=lambda t: n if t >= burst else n - 1, length=L, cues=ph.get("fx", []), sounds=snd,
                    n=n - 1, spawn=ph)
    if what == "fim":
        d = b["defeat"]
        L = d["anim_ticks"]

        def pose(t):
            over = (f"phase{phase}", t / 20)
            return mob.pose((d["anim"], sec(t)), over) if t < L else mob.pose((d["loop_anim"], (t - L) / 20), over)
        return dict(pose=pose, phase=lambda t: phase, length=L, cues=d.get("fx", []), sounds=[(0, s) for s in d.get("sounds", [])],
                    n=phase)
    mi = b.get("minion", {})
    if what == "sumir":
        L = mi.get("vanish_ticks", 0)
        anim = mi.get("vanish_anim")
        pose = lambda t: mob.pose((anim, sec(t))) if anim else mob.pose(("idle", t / 20))         # noqa: E731
        cue = mi.get("vanish_fx", [])
        return dict(pose=pose, phase=lambda t: 1, length=max(4, L), cues=cue, n=1,
                    sounds=[(0, mi["vanish_sound"])] if "vanish_sound" in mi else [], gone=L)
    if what == "atordoar":
        st = mi["stagger"]
        pose = lambda t: mob.pose((st["anim"], sec(t)))                          # noqa: E731
        cue = [dict(id=st["stun_fx"], follow=True)] if "stun_fx" in st else []
        cue += [dict(id=st["hit_fx"], offset=[m["width"] * 0.4, m["height"] * 0.55, 0])] if "hit_fx" in st else []
        return dict(pose=pose, phase=lambda t: 1, length=st["stun_ticks"], cues=cue, n=1,
                    sounds=[(0, st["sound"])] if "sound" in st else [])
    if what == "acordar":
        dm = m["dormant"]
        L = dm["wake_ticks"]
        pose = lambda t: mob.pose((dm["wake_anim"], sec(t))) if t < L else mob.pose(("idle", (t - L) / 20))   # noqa: E731
        cues = mi.get("wake_fx", [])
        snd = [(0, dm["wake_sound"])] if "wake_sound" in dm else []
        return dict(pose=pose, phase=lambda t: 1, length=L, cues=cues, n=1,
                    sounds=snd + [(s["tick"], s) for s in dm.get("wake_timed_sounds", [])])
    atk = next(a for a in m["attacks"] if a.get("anim") == what)
    mv = b.get("moves", {}).get(what, {})
    L = atk["length_ticks"]
    over = f"phase{phase}"
    idle = "idle" if phase < 3 else "tired_idle"

    def pose(t):
        return mob.pose((what, sec(t)), (over, t / 20)) if t < L else mob.pose((idle, (t - L) / 20), (over, t / 20))
    snd = [(s["tick"], s) for s in mv.get("sounds", [])] + [(s["tick"], s) for s in atk.get("sounds", [])]
    snd += [(0, atk["sound"])] if isinstance(atk.get("sound"), dict) else []
    return dict(pose=pose, phase=lambda t: phase, length=L, cues=mv.get("fx", []), sounds=snd, n=phase, atk=atk, move=mv)


def _travel(mob, sc, target):
    """Onde o corpo está em cada tick do golpe: root motion, passo-relâmpago e bote (o servidor é quem anda)."""
    atk, mv = sc.get("atk"), sc.get("move", {})
    N = sc["length"] + 200
    x = np.zeros((N, 3))
    y0 = 0.3 if mob.model.get("flight") else 0.0
    x[:, 1] = y0
    if not atk:
        return x, []
    rows = mob.model.get("root_motion", {}).get(atk["anim"])
    if rows:
        ts = [r[0] for r in rows]
        x[:, 0] += np.interp(np.arange(N), ts, [r[1] for r in rows])
        x[:, 2] += np.interp(np.arange(N), ts, [r[2] for r in rows])
    drag = 0.91 if mob.model.get("flight") else 0.546
    for l in atk.get("lunges", []):
        v, d = l.get("forward", 0.0), 0.0
        for t in range(l["tick"], N):
            d += v
            v *= drag
            x[t, 0] += d
    lines = []
    for d in ([mv["dash"]] if "dash" in mv else []) + mv.get("dashes", []):
        a = x[d["start_tick"]].copy()
        gap = np.array([target[0] - a[0], 0, target[1] - a[2]])
        n = np.linalg.norm(gap)
        go = gap / max(n, 1e-6) * min(d.get("distance", 9), n + d.get("overshoot", 2))
        for t in range(d["start_tick"], N):
            x[t] = a + go * min(1.0, (t - d["start_tick"]) / max(1, d["end_tick"] - d["start_tick"])) + (x[t] - a) * 0
        lines.append((a, a + go))
    if "leap" in mv:                                                              # o arco que o servidor faz até o ponto de queda
        l, end = mv["leap"], np.array(_landing(x[0], target))
        t0, t1 = l["start_tick"], l["land_tick"]
        a = x[t0].copy()
        for t in range(t0, N):
            u = min(1.0, (t - t0) / max(1, t1 - t0))
            x[t] = a + (end - a) * u + np.array([0, 4 * l.get("height", 3.0) * u * (1 - u), 0])
    return x, lines


def _landing(at, target):
    """Um bloco antes do alvo, no rumo de quem salta (`BossMoveRunner.landingNear`)."""
    d = np.array([target[0] - at[0], 0.0, target[1] - at[2]])
    n = max(np.linalg.norm(d), 1e-6)
    return tuple(np.array([at[0], 0.0, at[2]]) + d * max(0.0, n - 1.0) / n)


def plays_of(st: Cena, actor: Actor, sc, target, seed=5, delay=0):
    """Os efeitos do roteiro, cada um na âncora dele, como o `BossMoveRunner` toca."""
    out = []
    n = sc["n"]
    name = lambda i: i.replace("{phase}", str(n)).split(":")[-1]                 # noqa: E731
    here = lambda t: np.asarray(actor.at(t), float)                              # noqa: E731
    put = lambda o, p: (p[0] + o[0], p[1] + o[1], p[2] + o[2])                    # noqa: E731
    L = 400
    tgt = (target[0], 0.0, target[1])
    for c in sc["cues"]:
        t0, off, anchor = c.get("tick", 0) + delay, c.get("offset", [0, 0, 0]), c.get("anchor", "mob")
        ident = name(c["id"])
        f = st.effect(ident)
        r = c.get("radius") or None
        kw = {}
        body = any((l.get("shape") or {}).get("kind") == "body" for l in f.layers)
        if body:
            kw["skin"] = actor.skin(t0 + min(10, f.clock() / 2))
            kw["body"], kw["body_height"] = sim.body_scale(actor.mob.model["width"], actor.mob.model["height"]), actor.mob.model["height"]
        if anchor == "bone":
            at = f.bone_at if f.bone_at is not None else 1.0
            pt = lambda t, c=c, off=off, at=at: actor.bone(c["bone"], off, t, at)                       # noqa: E731
            kw["motion"] = {"path": [pt(t0 + k) for k in range(L)], "ticks": L}
            kw["blade_ends"] = lambda t, a, b, c=c, off=off, t0=t0: (actor.bone(c["bone"], off, t0 + t, a),
                                                                      actor.bone(c["bone"], off, t0 + t, b))
            out.append((Play(ident, t0, (0, 0, 0), actor.yaw, r, seed=seed), kw))
        elif anchor == "mob":
            if c.get("follow"):
                kw["motion"] = {"path": [put(off, here(t0 + k)) for k in range(L)], "ticks": L}
                out.append((Play(ident, t0, (0, 0, 0), actor.yaw, r, seed=seed), kw))
            else:
                out.append((Play(ident, t0, put(off, here(t0)), actor.yaw, r, seed=seed), kw))
        elif anchor in ("target", "aim", "landing"):
            to = _landing(here(0), target) if anchor == "landing" else tgt
            out.append((Play(ident, t0, put(off, to), actor.yaw, r, seed=seed), kw))
    mv, atk = sc.get("move", {}), sc.get("atk")
    ln = sc.get("lines", [])
    if mv.get("leap", {}).get("land_fx"):
        out.append((Play(name(mv["leap"]["land_fx"]), mv["leap"]["land_tick"] + delay, _landing(here(0), target), actor.yaw, seed=seed), {}))
    yaw = lambda a, b: math.atan2(b[2] - a[2], b[0] - a[0])                       # noqa: E731

    def along(ident, a, b, t0, spacing, wait, age=0):
        d = np.asarray(b) - np.asarray(a)
        k = max(1, math.ceil(np.linalg.norm(d) / spacing))
        for i in range(k):
            p = np.asarray(a) + d * (i + 0.5) / k
            out.append((Play(name(ident), t0 + round(i * wait) - age, (p[0], 0.0, p[2]), yaw(a, b), seed=seed + i, sound=i == 0), {}))
    dashes = ([mv["dash"]] if "dash" in mv else []) + mv.get("dashes", [])
    mk = mv.get("line_marker", {})
    for i, d in enumerate(dashes):
        cut = min([h["tick"] for h in mv.get("line_hits", []) if h.get("dash", 0) == i] or [d["end_tick"]])
        if mk.get("fx"):
            age = max(0, mk.get("fx_ticks", 0) - (cut - d["lock_tick"])) if mk.get("fx_ticks") else 0
            along(mk["fx"], *ln[i], d["lock_tick"] + delay, mk.get("fx_spacing", 1), 0, age)
    for h in mv.get("line_hits", []):
        if h.get("fx"):
            along(h["fx"], *ln[h.get("dash", 0)], h["tick"] + delay, h.get("fx_spacing", 1), h.get("fx_delay", 0))
    if atk:
        echo = mv.get("echo", {})
        for a, b_ in zip(echo.get("from", []), echo.get("hits", [])):
            if echo.get("marker_fx"):
                out.append((Play(name(echo["marker_fx"]), atk["hits"][a - 1]["tick"], tgt, actor.yaw, seed=seed + a), {}))
        for i, h in enumerate(atk["hits"]):
            if h.get("hit_fx"):
                p = here(h["tick"])
                out.append((Play(name(h["hit_fx"]), h["tick"], (tgt[0], 1.1, tgt[2]), yaw(p, tgt), seed=seed + i), {}))
    return out


def run(mob, what, skill, phase=1, dist=7.0, side=20.0, eye=1.62, look=1.3, sheet=(), tag="", tail=30, target=None, half=12.0,
        size=(854, 480), third=False, dusk=1.2, hit=True, overlay=None, label=True):
    st = Cena(skill, size, dusk, max(half, dist + 1))
    m = Mob(mob)
    sc = moment(m, what, phase)
    a = math.radians(side)
    cam = (dist * math.cos(a), eye, dist * math.sin(a))
    target = target or ((dist * math.cos(a), dist * math.sin(a)) if not third else (3.0, 0.0))
    path, sc["lines"] = _travel(m, sc, target)
    actor = Actor(m, sc["pose"], lambda t: path[min(len(path) - 1, int(t))], sc["phase"],
                  (lambda t: t < sc["gone"]) if "gone" in sc else None)
    actors = [actor]
    plays = plays_of(st, actor, sc, target)
    sounds = [(t, s["sound"], s.get("volume", 1), s.get("pitch", 1)) for t, s in sc["sounds"]]
    ph = sc.get("spawn", {})
    if ph.get("shade_entity"):                              # a sombra solta nasce na pose em que some do modelo dele
        sp = ph["shade_spawn"]
        sm = Mob(ph["shade_entity"].split(":")[-1])
        s2 = moment(sm, "acordar")
        at = (-sp.get("back", 0), sp.get("up", 0), sp.get("right", 0))
        t0 = sp["tick"]
        actors.append(Actor(sm, lambda t: s2["pose"](max(0, t - t0)), lambda t: at, show=lambda t: t >= t0))
        plays += plays_of(st, Actor(sm, s2["pose"], lambda t: at), s2, target, delay=t0)
        sounds += [(t + t0, s["sound"], s.get("volume", 1), s.get("pitch", 1)) for t, s in s2["sounds"]]
    if third:
        actors.append(Player((target[0], 0.0, target[1]), math.pi + math.atan2(target[1], target[0])))
    total = sc["length"] + tail
    out = OUT / skill / "cena" / f"{mob}_{what}{'_' + tag if tag else ''}.mp4"
    if not hit:
        plays = [q for q in plays if "hit" not in q[0].ident]
    return st.film(total, lambda t: View(cam, (0.0, look, 0.0)), actors, plays, out, picks=sheet,
                   label=(lambda t: f"{mob} {what}  a {dist:g} blocos  tick {t}") if label else None,
                   extra_sounds=sounds + (overlay.sounds() if overlay else []), first_person=not third,
                   overlay=(lambda im, cam, t: overlay(im, cam, t, actors)) if overlay else None)


def main(argv):
    if len(argv) < 3:
        print(__doc__)
        return 1
    opt = lambda k, d, f=float: f(argv[argv.index(k) + 1]) if k in argv else d   # noqa: E731
    pair = lambda s: tuple(float(x) for x in s.split(","))                       # noqa: E731
    run(argv[0], argv[1], argv[2], phase=opt("--phase", 1, int), dist=opt("--dist", 7.0), side=opt("--side", 20.0),
        eye=opt("--eye", 1.62), look=opt("--look", 1.3), tag=opt("--tag", "", str), tail=opt("--tail", 30, int),
        target=opt("--alvo", None, pair), half=opt("--hall", 12.0), third="--terceira" in argv, dusk=opt("--luz", 1.2),
        size=opt("--size", (854, 480), lambda s: tuple(int(x) for x in s.split("x"))), hit="--sem-acerto" not in argv,
        sheet=[int(x) for x in opt("--sheet", "", str).split(",") if x])
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
