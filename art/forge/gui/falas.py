"""Prévia das falas do chefe e da barra dele, por cima da cena em perspectiva (R7 de docs/CAMPEAO_REFORMA.md).

    python -m forge.gui.falas <mob> <fase2|fase3|fim> <skill> [--dist 5] [--side 20] [--sheet 10,20] [--lang pt|en] [--tail 60] [--luz 1.2]

Refaz em Python a conta de `client/render/BossSpeech.java` e `client/hud/BossBarHud.java` (as constantes têm o mesmo nome lá) com a fonte do
jogo, lida do jar do cliente que o Gradle já baixou. Serve para julgar ritmo, tamanho, quebra de linha e o que a fala tapa; o jogo é
quem manda. Grava em out/fx/<skill>/cena/<mob>_<momento>_falas.mp4."""
from __future__ import annotations

import json
import math
import sys
import zipfile
from pathlib import Path

import numpy as np
from PIL import Image

from forge.fx.v2 import cena
from forge.gui import boss_bar
from forge.lang import LANGS

JAR = Path.home() / ".gradle/caches/neoformruntime/artifacts/minecraft_1.21.1_client.jar"
SCALE, WRAP, ROW_H, LIFT = 0.025, 150, 11, 0.42
MAX_PITCH, MAX_PITCH_SHADE = 0.364, 0.404
FADE, FADE_SHADE, SCRAMBLE, CUT, YIELD = 10, 15, 4, 5, 12
BONE, BONE_INK = (232, 224, 208), (23, 17, 13)
VIOLET, VIOLET_DIM, VIOLET_INK = (233, 190, 250), (184, 120, 220), (18, 6, 26)
PHASE_COLOR = ((185, 175, 156), (201, 139, 224), (240, 230, 255))
EVENTS = {"fase2": [("phase2", 0), ("summon", 70)], "fase3": [("phase3", 0)], "fim": [("defeat", 0)], "acordar": [("wake", 0)]}
LIFE = {"fase2": (0.62, 0.6, 2), "fase3": (0.27, 0.25, 3), "fim": (0.03, 0.0, 3), "acordar": (1.0, 1.0, 1)}


class Font:
    """A fonte padrão do jogo: {letra: (máscara, subida)} e a largura de cada uma."""

    def __init__(self):
        with zipfile.ZipFile(JAR) as z:
            meta = json.loads(z.read("assets/minecraft/font/include/default.json"))
            self.g = {}
            for p in reversed(meta["providers"]):
                img = np.asarray(Image.open(z.open("assets/minecraft/textures/" + p["file"].split(":")[1])).convert("RGBA"))[..., 3] > 0
                rows = p["chars"]
                h, w = img.shape[0] // len(rows), img.shape[1] // len(rows[0])
                for j, line in enumerate(rows):
                    for i, ch in enumerate(line):
                        if ch != "\0":
                            m = img[j * h:(j + 1) * h, i * w:(i + 1) * w]
                            cols = np.nonzero(m.any(0))[0]
                            self.g[ch] = (m, p["ascent"], (cols[-1] + 1 if len(cols) else 0) + 1)
        self.g[" "] = (np.zeros((8, 8), bool), 7, 4)

    def width(self, text):
        return sum(self.g.get(c, self.g["?"])[2] for c in text)

    def mask(self, text, italic=False, pad=1):
        """Máscara da palavra (linha de base a 7 px do topo + folga de 3 em cima para acento), com o itálico do jogo."""
        w = self.width(text) + 2 * pad + (4 if italic else 0)
        out = np.zeros((14 + 2 * pad, w), bool)
        x = pad + (1 if italic else 0)
        for c in text:
            m, asc, adv = self.g.get(c, self.g["?"])
            for j in range(m.shape[0]):
                y = pad + 10 - asc + j
                dx = int(round(1 - 0.25 * (y - pad - 3))) if italic else 0
                for i in np.nonzero(m[j])[0]:
                    if 0 <= y < out.shape[0] and 0 <= x + i + dx < w:
                        out[y, x + i + dx] = True
            x += adv
        return out


def noise(a, b):
    m = 0xFFFFFFFF
    h = (a * 374761393 + b * 668265263) & m
    h = ((h ^ (h >> 13)) * 1274126177) & m
    return ((h ^ (h >> 16)) & 0xFFFF) / 65535


class Falas:
    def __init__(self, mob, what, lang="pt"):
        self.font = Font()
        data = json.loads((cena.ASSETS.parent.parent / f"data/oldstories/oldstories/mob/{mob}.json").read_text(encoding="utf-8"))
        texts = json.loads(LANGS["pt_br" if lang == "pt" else "en_us"].read_text(encoding="utf-8"))
        self.boss, self.what, self.texts = data["model"]["boss"], what, texts
        self.name = texts.get(data["name"], data["name"]) if isinstance(data["name"], str) else "O Campeão Caído"
        self.box = data["model"]["height"]
        self.sheet = boss_bar.sheet()
        self.said, self.noises = [], []
        busy = 0
        due = sorted((t0 + ln.get("delay_ticks", 0), i, ln) for ev, t0 in EVENTS[what] for i, ln in enumerate(self.boss["lines"])
                     if ln["event"] == ev)
        for at, _, ln in due:
            at = at if ln.get("cut") else max(at, busy)
            for s in self.said:
                s["end"] = min(s["end"], at + (CUT if ln.get("cut") else YIELD))
            text = texts[ln["key"]]
            s = {"at": at, "end": at + ln["ticks"], "shade": ln.get("voice") == "entity", "scream": text.startswith("§k"), "bone": ln.get("bone", "")}
            self._layout(s, text.removeprefix("§k"), ln.get("word_ticks", 3))
            self.said.append(s)
            busy = at + ln["ticks"] - 8
            if "sound" in ln:
                self.noises.append((at, ln["sound"]["sound"], ln["sound"].get("volume", 1), 1.0))

    def sounds(self):
        return self.noises

    def _layout(self, s, text, pace):
        rows, row, used = [], [], 0
        for w in text.split(" "):
            n = self.font.width(w)
            if row and used + 4 + n > WRAP:
                rows.append(row)
                row, used = [], 0
            used += (4 if row else 0) + n
            row.append(w)
        rows.append(row)
        s["rows"], s["glyphs"], at, seed = len(rows), [], 0.0, 0
        for r, words in enumerate(rows):
            x = -(sum(self.font.width(w) for w in words) + 4 * (len(words) - 1)) / 2
            for w in words:
                if s["shade"]:
                    cx = x
                    for i, c in enumerate(w):
                        s["glyphs"].append((c, cx, r, at + (0 if s["scream"] else i * 0.35), seed))
                        cx += self.font.width(c)
                        seed += 1
                else:
                    s["glyphs"].append((w, x, r, at, seed))
                    seed += 1
                x += self.font.width(w) + 4
                at += pace * (3 if w[-1] in ".?!" else 2 if w[-1] == "," else 1)

    def __call__(self, im, cam, t, actors):
        img = np.asarray(im).astype(np.float32)
        for s in self.said:
            if s["at"] <= t < s["end"]:
                self._speak(img, cam, t, s, actors)
        self._bar(img, t)
        return Image.fromarray(np.clip(img, 0, 255).astype(np.uint8))

    def _speak(self, img, cam, t, s, actors):
        who = actors[0]
        if s["shade"] and len(actors) > 1 and hasattr(actors[1], "bone") and (actors[1].show is None or actors[1].show(t)):
            who = actors[1]
        try:
            at = np.asarray(who.bone("shade_head", (0, 0, 0), t), float) + (0, 0.75, 0) if s["bone"] else None
        except (KeyError, AttributeError, TypeError):
            at = None
        if at is None:
            at = np.asarray(who.world((0, 0, 0), t), float).reshape(3) + (0, self.box + LIFT, 0)
        flat = max(1.0, math.hypot(at[0] - cam.eye[0], at[2] - cam.eye[2]))
        scale = SCALE * min(2.4, max(1.0, float(np.linalg.norm(at - cam.eye)) / 6))
        at[1] = min(at[1], cam.eye[1] + flat * (MAX_PITCH_SHADE if s["shade"] else MAX_PITCH) - s["rows"] * ROW_H * scale)
        sx, sy, z = cam.project(at)[0]
        px = scale * cam.foc / max(z, 0.1)
        age = t - s["at"]
        left = s["end"] - s["at"]
        for text, x, row, start, seed in s["glyphs"]:
            k = age - start
            if k < 0:
                continue
            y = (row - s["rows"]) * ROW_H
            if not s["shade"]:
                n = min(1, k / 4)
                a = n * min(1, max(0, (left - age) / FADE))
                self._put(img, text, False, sx + px * x, sy + px * (y + (1 - n) ** 2 * 4), px, BONE, BONE_INK, a)
                continue
            n = min(1, k / 3)
            out = min(1, max(0, (age - (left - FADE_SHADE) - noise(seed, 7) * 4) / (FADE_SHADE - 4)))
            step = math.floor(age * 0.7 + noise(seed, 1) * 3)
            shake = 0.35 + 1.6 * (1 - n) + (1.4 if s["scream"] else 0)
            dx = (noise(step, seed) - 0.5) * 2 * shake + (noise(seed, 3) - 0.5) * 26 * out * out + (x * 0.022 * age if s["scream"] else 0)
            dy = (noise(seed, step + 31) - 0.5) * 2 * shake - (6 + noise(seed, 5) * 16) * out * out
            c = text
            if s["scream"] or k < SCRAMBLE or out > 0.35:
                c = "ABCDEFGHKLNOPRSTUVXZ0123456789#&?"[int(noise(seed * 7 + int(t), 77) * 32)]
            self._put(img, c, True, sx + px * (x + dx), sy + px * (y + dy), px, VIOLET_DIM if noise(step, seed + 11) < 0.22 else VIOLET, VIOLET_INK,
                      n * (1 - out))

    def _put(self, img, text, italic, x, y, px, color, ink, alpha):
        if alpha < 0.03:
            return
        m = self.font.mask(text, italic)
        grown = m.copy()
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                grown |= np.roll(np.roll(m, dx, 1), dy, 0)
        self._blit(img, grown, x - px, y - px * 4, px, ink, alpha)
        self._blit(img, m, x - px, y - px * 4, px, color, alpha)

    @staticmethod
    def _blit(img, m, x, y, px, color, alpha):
        w, h = max(1, round(m.shape[1] * px)), max(1, round(m.shape[0] * px))
        a = np.asarray(Image.fromarray((m * 255).astype(np.uint8)).resize((w, h), Image.BOX), np.float32) / 255 * alpha
        x0, y0 = round(x), round(y)
        xa, ya, xb, yb = max(0, x0), max(0, y0), min(img.shape[1], x0 + w), min(img.shape[0], y0 + h)
        if xa < xb and ya < yb:
            q = a[ya - y0:yb - y0, xa - x0:xb - x0, None]
            img[ya:yb, xa:xb] = img[ya:yb, xa:xb] * (1 - q) + np.array(color, np.float32) * q

    def _bar(self, img, t):
        """A barra no tamanho de interface 2 numa tela de 854x480 (a mesma proporção do jogo em janela)."""
        k = 2 if img.shape[0] >= 440 else 1
        a, b, ph = LIFE[self.what]
        turn = {"fase2": 0, "fase3": 0}.get(self.what)
        hp = a if t < 2 else b
        trail = max(hp, a - max(0, t - 16) * 0.006)
        shown = 1.0 if self.what != "fim" else min(1, max(0, 1 - (t - 24) / 30))
        ease = 1 - (1 - shown) ** 2
        sw = Image.new("RGBA", (240, 16))
        row = boss_bar.ROW
        crop = lambda r, x0, x1: self.sheet.crop((x0, r * row, x1, (r + 1) * row))            # noqa: E731
        f, l = boss_bar.X0 + round(boss_bar.LEN * hp), boss_bar.X0 + round(boss_bar.LEN * trail)
        sw.alpha_composite(crop(2 * ph - 2, 0, 240), (0, 0))
        if l > f:
            m = np.asarray(crop(7 if ph == 3 else 6, f, l)).copy()
            m[..., :3] = (232, 90, 70) if ph == 1 else (255, 210, 255)
            sw.alpha_composite(Image.fromarray(m, "RGBA"), (f, 0))
        if f > boss_bar.X0:
            sw.alpha_composite(crop(2 * ph - 1, boss_bar.X0, f), (boss_bar.X0, 0))
        q = np.asarray(sw.resize((240 * k, 16 * k), Image.NEAREST), np.float32)
        x, y = img.shape[1] // 2 - 120 * k, 18 * k
        al = q[..., 3:] / 255 * ease
        img[y:y + 16 * k, x:x + 240 * k] = img[y:y + 16 * k, x:x + 240 * k] * (1 - al) + q[..., :3] * al
        mid = img.shape[1] / 2
        self._put(img, self.name, False, mid - self.font.width(self.name) * k / 2, y - 11 * k, k, BONE, (30, 28, 26), ease)
        title = self.texts[self.boss["bar"]["titles"][ph - 1]]
        n = min(1, t / 26) if turn is not None else 1
        settle = 1 - (1 - n) ** 3
        sc = (2.2 + (1 - 2.2) * settle) * k
        c = tuple(255 + (v - 255) * settle for v in PHASE_COLOR[ph - 1])
        self._put(img, title, False, mid - self.font.width(title) * sc / 2, y + 18 * k, sc, c, (30, 28, 26), ease * min(1, n * 4 if turn is not None else 1))


def main(argv):
    if len(argv) < 3:
        print(__doc__)
        return 1
    opt = lambda k, d, f=float: f(argv[argv.index(k) + 1]) if k in argv else d   # noqa: E731
    mob, what, skill = argv[:3]
    cena.run(mob, what, skill, dist=opt("--dist", 5.0), side=opt("--side", 20.0), look=opt("--look", 1.62), tag="falas", tail=opt("--tail", 60, int), dusk=opt("--luz", 1.2),
             sheet=[int(x) for x in opt("--sheet", "", str).split(",") if x], overlay=Falas(mob, what, opt("--lang", "pt", str)), label=False)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
