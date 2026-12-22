"""Sons prontos para o jogo: variantes, volume por categoria, QA (8.3), OGG, `sounds.json` e cartão.

    Sound("mud_emerge", "mud", kind="emerge", variants=4, subtitle=("Lama brota", "Mud bubbles up"))

vira o evento `oldstories:fx.mud_emerge`, com os arquivos `assets/oldstories/sounds/fx/mud_emerge_<n>.ogg`
(mono, 44,1 kHz, Vorbis q5) sorteados pelo jogo, e a legenda `subtitles.oldstories.fx.mud_emerge`.
O cliente toca pelo id, sem `SoundEvent` registrado no Java (conferido no `SoundManager` do 1.21.1: evento só
do `sounds.json` toca; o jogo só registra "Not having sound event" em nível de depuração).
"""
from __future__ import annotations

import json
import shutil
import subprocess
import tempfile
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from . import dsp, recipes
from .dsp import SR

NS = "oldstories"

#  categoria -> (alvo LUFS, faixa aceita). Impacto mede o máximo momentâneo (400 ms); o resto, o integrado. Impacto alto e curto; sustentação mais baixa (fica tocando por
#  baixo de tudo); ambiente ainda mais baixo.
TARGETS = {"impact": (-11.0, (-15.0, -7.0)), "sustain": (-20.0, (-25.0, -16.0)), "ambient": (-26.0, (-32.0, -21.0))}
CEILING_DB = -1.0
HISS_HZ, HISS_WARN = 12000, 0.08
LEAD_SILENCE = 0.03     # mais que isto de silêncio no começo atrasa o som em relação ao visual


class Sound:
    """Um evento de som (`oldstories:fx.<name>`) feito de `variants` sementes da mesma receita."""
    name: str
    recipe: str
    kind: str | None = None
    variants: int = 4
    seconds: float | None = None
    subtitle: tuple[str, str] | str | None = None     # (pt-br, en)
    category: str | None = None                        # padrão: o da receita
    gain_db: float = 0.0                               # ajuste fino depois do alvo da categoria
    seed: int = 1

    @property
    def event(self):
        return f"fx.{self.name}"

    @property
    def id(self):
        return f"{NS}:{self.event}"

    def __init__(self, name, recipe, kind=None, variants=4, seconds=None, subtitle=None, category=None,
                 gain_db=0.0, seed=1, **params):
        self.name, self.recipe, self.kind, self.variants = name, recipe, kind, variants
        self.seconds, self.subtitle, self.category, self.gain_db, self.seed = seconds, subtitle, category, gain_db, seed
        self.params = params


@dataclass
class Rendered:
    sound: Sound
    audio: list            # um vetor float por variante (final, já com volume e limitador)
    loop: bool
    category: str
    stats: list            # por variante: dict de medidas
    warnings: list
    errors: list


def finish(work, ctx, category, loop, gain_db=0.0):
    """Volume da categoria, limitador e cortes. Em laço, o ganho é calculado no período e aplicado ao trecho de
    trabalho inteiro antes do recorte (a emenda continua perfeita)."""
    work = work - np.mean(ctx.out(work))
    target = TARGETS[category][0] + gain_db
    for boost in (40.0, 4.0):        # 2ª volta: o limitador comeu volume de um som de picos? até +4 dB
        cur = dsp.loudness(ctx.out(work), category == "impact")
        if cur > -98:
            work = work * 10 ** (min(target - cur, boost) / 20)
        work = dsp.limit(work, CEILING_DB)
    out = ctx.out(work)
    if not loop:
        out = trim(out)
        out = dsp.fades(out, 0.002, 0.03)
    return out


def trim(x, floor_db=-60.0):
    """Tira silêncio do começo (deixa 5 ms) e do fim (deixa 50 ms)."""
    thr = 10 ** (floor_db / 20) * max(np.abs(x).max(), 1e-9)
    loud = np.nonzero(np.abs(x) > thr)[0]
    if not len(loud):
        return x
    a = max(0, loud[0] - int(0.005 * SR))
    b = min(len(x), loud[-1] + int(0.05 * SR))
    return x[a:b]


def measure(x, loop, category, gain_db=0.0):
    """Medidas do QA (8.3) e os avisos/erros que elas dão."""
    warn, err = [], []
    peak = dsp.db(np.abs(x).max())
    lufs = dsp.loudness(x, category == "impact")
    dc = float(np.mean(x))
    hiss = dsp.spectrum_share(x, HISS_HZ)
    lo, hi = (v + gain_db for v in TARGETS[category][1])     # `gain_db` é pedido: a faixa anda junto
    st = {"segundos": round(len(x) / SR, 2), "pico_dB": round(peak, 1), "LUFS": round(lufs, 1),
          "acima_12k": round(hiss, 3)}
    if peak > CEILING_DB + 0.05:
        err.append(f"pico {peak:.1f} dBFS acima de {CEILING_DB} (corte)")
    if not lo <= lufs <= hi:
        warn.append(f"volume {lufs:.1f} LUFS fora da faixa de {category} ({lo} a {hi})")
    if abs(dc) > 0.01:
        warn.append(f"nível contínuo {dc:+.3f}")
    if hiss > HISS_WARN:
        warn.append(f"{hiss:.0%} da energia acima de 12 kHz (chiado)")
    if loop:
        # a volta é um passo como os outros? compara com a 2ª diferença (o que a curva "previa")
        seam = abs(x[0] - (2 * x[-1] - x[-2]))
        d2 = np.abs(x[2:] - 2 * x[1:-1] + x[:-2])
        st["emenda"] = round(float((d2 < seam).mean()), 3)        # percentil da volta entre os passos
        if seam > d2.max():
            err.append(f"emenda do laço salta {seam:.3f} (maior que qualquer passo do próprio som)")
        elif st["emenda"] > 0.999:
            warn.append(f"emenda do laço no percentil {st['emenda']:.1%} dos passos (pode estalar)")
        w = SR // 10                                      # volume em janelas de 100 ms, na volta e no resto
        rms = np.array([dsp.db(np.sqrt(np.mean(x[i:i + w] ** 2)) + 1e-9) for i in range(0, len(x) - w + 1, w)])
        jump = abs(rms[0] - rms[-1])
        usual = np.abs(np.diff(rms)).max() if len(rms) > 2 else 0
        if jump > max(usual, 3.0) + 1.0:
            warn.append(f"volume muda {jump:.1f} dB na volta do laço (o normal deste som é até {usual:.1f})")
    else:
        thr = 10 ** (-40 / 20) * np.abs(x).max()
        first = np.nonzero(np.abs(x) > thr)[0]
        lead = first[0] / SR if len(first) else 0
        if lead > LEAD_SILENCE:
            warn.append(f"{lead * 1000:.0f} ms de silêncio no começo (o som atrasa em relação ao visual)")
        tail = np.abs(x[-int(0.01 * SR):]).max()
        if tail > 10 ** (-40 / 20):
            warn.append("o fim não chega ao silêncio (corte audível)")
    return st, warn, err


def render(sound: Sound) -> Rendered:
    r = recipes.RECIPES.get(sound.recipe)
    if r is None:
        return Rendered(sound, [], False, "impact", [], [], [f"receita '{sound.recipe}' não existe"])
    audio, stats, warn, err = [], [], [], []
    for v in range(sound.variants):
        work, ctx, cat, loop = recipes.render(sound.recipe, sound.kind, sound.seconds,
                                              seed=sound.seed * 1000 + v, **sound.params)
        cat = sound.category or cat
        x = finish(work, ctx, cat, loop, sound.gain_db)
        st, w, e = measure(x, loop, cat, sound.gain_db)
        audio.append(x)
        stats.append(st)
        warn += [f"variante {v}: {m}" for m in w]
        err += [f"variante {v}: {m}" for m in e]
    if sound.subtitle is None:
        warn.append("sem legenda (subtitle): a legenda é acessibilidade")
    return Rendered(sound, audio, loop, cat, stats, warn, err)


# ---------------------------------------------------------------------------------------------- arquivos

def ffmpeg():
    exe = shutil.which("ffmpeg")
    if not exe:
        raise RuntimeError("ffmpeg não encontrado no PATH (precisa de libvorbis)")
    return exe


def write_wav(path: Path, x):
    import soundfile as sf
    sf.write(str(path), np.asarray(x, np.float32), SR, subtype="FLOAT")


def write_ogg(path: Path, x):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        wav = Path(tmp) / "a.wav"
        write_wav(wav, x)
        subprocess.run([ffmpeg(), "-y", "-loglevel", "error", "-i", str(wav), "-ac", "1", "-ar", str(SR),
                        "-c:a", "libvorbis", "-q:a", "5", str(path)], check=True)


def write_m4a_video(path: Path, image: Image.Image, x):
    """Vídeo curto (imagem parada + som) que abre em qualquer reprodutor."""
    with tempfile.TemporaryDirectory() as tmp:
        wav, png = Path(tmp) / "a.wav", Path(tmp) / "a.png"
        write_wav(wav, x)
        im = image.convert("RGB")
        im = im.resize((im.width // 2 * 2, im.height // 2 * 2))
        im.save(png)
        subprocess.run([ffmpeg(), "-y", "-loglevel", "error", "-loop", "1", "-framerate", "2", "-i", str(png),
                        "-i", str(wav), "-c:v", "libx264", "-tune", "stillimage", "-pix_fmt", "yuv420p",
                        "-c:a", "aac", "-b:a", "192k", "-t", f"{len(x) / SR:.2f}", str(path)], check=True)


def files(rendered: Rendered):
    """{caminho relativo a assets/oldstories/: vetor} e a entrada do sounds.json."""
    s = rendered.sound
    out = {f"sounds/fx/{s.name}_{i}.ogg": x for i, x in enumerate(rendered.audio)}
    entry = {"sounds": [{"name": f"{NS}:fx/{s.name}_{i}", "stream": False} for i in range(len(rendered.audio))]}
    if s.subtitle:
        entry["subtitle"] = f"subtitles.{NS}.{s.event}"
    return out, entry


def lang_entries(rendered: Rendered):
    s = rendered.sound
    if not s.subtitle:
        return {}
    pt, en = (s.subtitle, s.subtitle) if isinstance(s.subtitle, str) else s.subtitle
    key = f"subtitles.{NS}.{s.event}"
    return {"pt_br": {key: pt}, "en_us": {key: en}}


def merge_sounds_json(path: Path, entries: dict):
    cur = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    cur.update(entries)
    path.write_text(json.dumps(dict(sorted(cur.items())), indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


# ---------------------------------------------------------------------------------------------- cartão

try:
    FONT = ImageFont.truetype("arial.ttf", 13)
    FONT_B = ImageFont.truetype("arialbd.ttf", 15)
except OSError:
    FONT = FONT_B = ImageFont.load_default()

_CMAP = np.array([[8, 8, 20], [40, 20, 90], [130, 30, 120], [220, 70, 70], [250, 170, 60], [255, 250, 200]], float)


def spectrogram(x, size=(560, 150), fmin=30, fmax=16000, floor=-80):
    """Espectrograma em escala de frequência logarítmica (grave embaixo)."""
    w, h = size
    nfft, hop = 2048, max(64, len(x) // w)
    win = np.hanning(nfft)
    xp = np.concatenate([np.zeros(nfft // 2), x, np.zeros(nfft)])
    frames = np.stack([xp[i:i + nfft] * win for i in range(0, len(x), hop)][:w])
    mag = 20 * np.log10(np.abs(np.fft.rfft(frames, axis=1)) + 1e-9)
    mag -= mag.max()
    freqs = np.fft.rfftfreq(nfft, 1 / SR)
    rows = np.geomspace(fmin, fmax, h)[::-1]
    img = np.stack([np.interp(rows, freqs, m) for m in mag], axis=1)      # h x quadros
    u = np.clip((img - floor) / -floor, 0, 1) * (len(_CMAP) - 1)
    i = np.minimum(u.astype(int), len(_CMAP) - 2)
    f = (u - i)[..., None]
    rgb = _CMAP[i] * (1 - f) + _CMAP[i + 1] * f
    im = Image.fromarray(rgb.astype(np.uint8)).resize((w, h))
    d = ImageDraw.Draw(im)
    for hz, label in ((100, "100"), (1000, "1k"), (10000, "10k")):
        y = int(np.interp(np.log(hz), np.log(rows[::-1]), np.arange(h)[::-1]))
        d.line([(0, y), (6, y)], fill=(200, 200, 200))
        d.text((8, y - 7), label, fill=(200, 200, 200), font=FONT)
    return im


def waveform(x, size=(560, 50)):
    w, h = size
    im = Image.new("RGB", size, (24, 26, 32))
    d = ImageDraw.Draw(im)
    n = len(x)
    for px in range(w):
        seg = x[px * n // w:(px + 1) * n // w + 1]
        if len(seg):
            a, b = seg.min(), seg.max()
            d.line([(px, h / 2 - b * h / 2), (px, h / 2 - a * h / 2)], fill=(120, 200, 255))
    thr = 10 ** (CEILING_DB / 20)
    for y in (h / 2 - thr * h / 2, h / 2 + thr * h / 2):
        d.line([(0, y), (w, y)], fill=(90, 40, 40))
    return im


def card(rendered_list, title):
    """Uma linha por variante: nome, medidas, forma de onda e espectrograma, na mesma escala de tempo do
    som mais longo (para comparar durações)."""
    rows = [(r, i, x) for r in rendered_list for i, x in enumerate(r.audio)]
    longest = max((len(x) for _, _, x in rows), default=SR)
    W, row_h = 900, 230
    im = Image.new("RGB", (W, 40 + row_h * len(rows)), (16, 17, 22))
    d = ImageDraw.Draw(im)
    d.text((12, 10), title, fill=(240, 240, 240), font=FONT_B)
    for k, (r, i, x) in enumerate(rows):
        y = 40 + k * row_h
        frac = len(x) / longest
        sw = max(40, int(560 * frac))
        pad = np.zeros(int(longest - len(x)))
        im.paste(waveform(np.concatenate([x, pad]), (560, 50)), (320, y + 8))
        im.paste(spectrogram(np.concatenate([x, pad]), (560, 150)), (320, y + 64))
        st = r.stats[i]
        lines = [f"{r.sound.id}  #{i}", f"{r.sound.recipe} / {r.sound.kind or '-'}  ({r.category}"
                 f"{', laço' if r.loop else ''})"]
        lines += [f"{k2}: {v}" for k2, v in st.items()]
        for j, t in enumerate(lines):
            d.text((12, y + 8 + 17 * j), t, fill=(235, 235, 235) if j == 0 else (170, 175, 190),
                   font=FONT_B if j == 0 else FONT)
        d.line([(320 + sw, y + 8), (320 + sw, y + 214)], fill=(70, 70, 80))
    return im


def audition_track(rendered_list, gap=0.45, loop_repeats=2):
    """Todas as variantes em sequência; laços tocam `loop_repeats` vezes seguidas (para ouvir a emenda)."""
    parts = []
    for r in rendered_list:
        for x in r.audio:
            parts.append(np.tile(x, loop_repeats) if r.loop else x)
            parts.append(np.zeros(int(gap * SR)))
    return np.concatenate(parts) if parts else np.zeros(SR)
