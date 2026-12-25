"""Trilha da prévia de um efeito (6.1): mistura os sons das camadas `sound` nos ticks em que tocam, com o tom
como o jogo faz (tom = velocidade de reprodução), e monta o vídeo da prévia (quadros + som).

Sons do vanilla são lidos do cache de assets do Gradle só para ouvir a prévia (nunca copiados para o mod:
são da Mojang). Sem o cache, ficam de fora da trilha e a lista diz isso.
"""
from __future__ import annotations

import json
import subprocess
import tempfile
from functools import lru_cache
from pathlib import Path

import numpy as np

from . import bank
from .dsp import SR, resample

TICK = 1 / 20
ASSETS = Path.home() / ".gradle" / "caches" / "neoformruntime" / "assets"


@lru_cache(maxsize=1)
def _index():
    for index in sorted((ASSETS / "indexes").glob("*.json"), reverse=True):
        objs = json.loads(index.read_text(encoding="utf-8"))["objects"]
        if "minecraft/sounds.json" in objs:
            h = objs["minecraft/sounds.json"]["hash"]
            sj = json.loads((ASSETS / "objects" / h[:2] / h).read_text(encoding="utf-8"))
            return objs, sj
    return {}, {}


def _object(name):
    objs, _ = _index()
    o = objs.get(f"minecraft/sounds/{name}.ogg")
    if not o:
        return None
    p = ASSETS / "objects" / o["hash"][:2] / o["hash"]
    return p if p.exists() else None


def vanilla(sound_id, pick=0):
    """(amostras mono 44,1 kHz, volume do sounds.json) do evento do vanilla, ou None."""
    _, sj = _index()
    entry = sj.get(sound_id.split(":", 1)[1])
    if not entry or not entry.get("sounds"):
        return None
    files = entry["sounds"]
    s = files[pick % len(files)]
    name, vol = (s, 1.0) if isinstance(s, str) else (s["name"], s.get("volume", 1.0))
    if isinstance(s, dict) and s.get("type") == "event":
        return vanilla(f"minecraft:{name}", pick)
    p = _object(name)
    if p is None:
        return None
    import soundfile as sf
    x, sr = sf.read(str(p), always_2d=True)
    x = x.mean(axis=1)
    if sr != SR:
        x = resample(x, sr / SR)
    return x, vol


def track(hits, ticks, ours: dict, extra_seconds=1.5):
    """`hits`: [(tick, id, volume, pitch)] ou [(tick, id, volume, pitch, até)]: com `até` (tick), o som é um laço
    que repete sem intervalo do tick ao `até`, entrando e saindo em 6 ticks (como o `FxSoundLayer` em laço).
    `ours`: {id: [variantes]}. Devolve (trilha, avisos)."""
    out = np.zeros(int((ticks * TICK + extra_seconds) * SR))
    missing, k = set(), 0
    for hit in hits:
        tick, sid, volume, pitch = hit[:4]
        until = hit[4] if len(hit) > 4 else None
        if sid in ours:
            v = ours[sid]
            x, vol = v[k % len(v)], 1.0
        else:
            got = vanilla(sid, k) if sid.startswith("minecraft:") else None
            if got is None:
                missing.add(sid)
                continue
            x, vol = got
        k += 1
        x = resample(x, max(0.5, min(2.0, pitch)))
        if until is not None and len(x):
            n = max(1, int((until - tick) * TICK * SR))
            x = np.tile(x, n // len(x) + 1)[:n]
            fade = min(n // 2, int(6 * TICK * SR))
            if fade > 0:
                x = x.copy()
                x[:fade] *= np.linspace(0, 1, fade)
                x[-fade:] *= np.linspace(1, 0, fade)
        i = int(tick * TICK * SR)
        if i >= len(out):
            continue
        j = min(len(out), i + len(x))
        out[i:j] += x[:j - i] * min(1.0, volume) * vol
    peak = np.abs(out).max()
    if peak > 0.97:
        out *= 0.97 / peak
    return out, sorted(missing)


def video(frames, audio, path: Path, fps=20):
    """Quadros (PIL) + som num .mp4 que abre em qualquer reprodutor. A imagem para no último quadro enquanto a
    cauda do som termina."""
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        for i, im in enumerate(frames):
            im = im.convert("RGB")
            im.resize((im.width // 2 * 2, im.height // 2 * 2)).save(tmp / f"f{i:05d}.png")
        wav = tmp / "a.wav"
        bank.write_wav(wav, audio)
        dur = max(len(frames) / fps, len(audio) / SR)
        subprocess.run([bank.ffmpeg(), "-y", "-loglevel", "error", "-framerate", str(fps), "-i", str(tmp / "f%05d.png"),
                        "-i", str(wav), "-vf", f"tpad=stop_mode=clone:stop_duration={dur}", "-t", f"{dur:.2f}",
                        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", str(path)],
                       check=True)
