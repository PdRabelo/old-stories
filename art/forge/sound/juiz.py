"""O ouvido emprestado: quem escreve som aqui não escuta. Um classificador de áudio (AST, treinado no AudioSet do Google com 2 milhões de
trechos rotulados por gente) diz **com o que o som se parece**. Nasceu porque o grito da sombra soava "um tijolo quebrando" e nenhuma medida
de espectro acusou.

    python -m forge.sound.juiz arquivo.ogg grito_0005 fx.shade_burst_1 ...     # arquivo, gravação da biblioteca ou som instalado
    python -m forge.sound.juiz baixar                                          # o modelo (90 MB, fora do git)

Como ler: é pista, não nota. As chances são baixas em som curto e misturado (0,05 já conta); o que vale é a **ordem** e a comparação com as
gravações reais do mesmo tipo. Um grito tem de aparecer como Screaming/Shout antes de Breaking/Smash; se aparece "Gunshot", "Door" ou "Brick",
o material está errado. Não afinar o som para agradar o juiz: ele não sabe o que é bonito.

Modelo: MIT/ast-finetuned-audioset-10-10-0.4593 (BSD-3), na versão ONNX. Só ferramenta: nada dele vai para o jogo."""
from __future__ import annotations

import json
import sys
from functools import lru_cache
from pathlib import Path

import numpy as np

PASTA = Path(__file__).parent / "biblioteca" / "juiz"
FONTE = "https://huggingface.co/Xenova/ast-finetuned-audioset-10-10-0.4593/resolve/main/"
SONS = Path(__file__).resolve().parents[3] / "src/main/resources/assets/oldstories/sounds"
RATE, WIN, HOP, FFT, MELS, FRAMES = 16000, 400, 160, 512, 128, 1024
MEAN, STD = -4.2677393, 4.5689974


def baixar():
    import urllib.request
    PASTA.mkdir(parents=True, exist_ok=True)
    for remoto, local in (("config.json", "config.json"), ("onnx/model_quantized.onnx", "model_quantized.onnx")):
        if not (PASTA / local).exists():
            urllib.request.urlretrieve(FONTE + remoto, PASTA / local)


@lru_cache(maxsize=1)
def _modelo():
    import onnxruntime as ort
    if not (PASTA / "model_quantized.onnx").exists():
        raise SystemExit("falta o modelo: python -m forge.sound.juiz baixar")
    op = ort.SessionOptions()
    op.intra_op_num_threads = 2
    nomes = json.loads((PASTA / "config.json").read_text(encoding="utf-8"))["id2label"]
    s = ort.InferenceSession(str(PASTA / "model_quantized.onnx"), op, providers=["CPUExecutionProvider"])
    return s, [nomes[str(i)] for i in range(len(nomes))]


def _reamostra(x, sr):
    if sr == RATE:
        return x
    n = int(round(len(x) * RATE / sr))
    X = np.fft.rfft(x)
    k = n // 2 + 1
    Y = np.zeros(k, complex)
    Y[:min(k, len(X))] = X[:min(k, len(X))]
    return np.fft.irfft(Y, n) * n / len(x)


@lru_cache(maxsize=1)
def _mel():
    """Banco de filtros do Kaldi (triângulos na escala mel, 20 Hz a 8 kHz)."""
    mel = lambda f: 1127.0 * np.log(1.0 + f / 700.0)
    lo, hi = mel(20.0), mel(RATE / 2)
    pts = lo + (hi - lo) / (MELS + 1) * np.arange(MELS + 2)
    m = mel(np.arange(FFT // 2) * RATE / FFT)
    up = (m[None] - pts[:-2, None]) / (pts[1:-1] - pts[:-2])[:, None]
    down = (pts[2:, None] - m[None]) / (pts[2:] - pts[1:-1])[:, None]
    return np.maximum(0.0, np.minimum(up, down))


def _fbank(x):
    x = x - x.mean()
    n = 1 + (len(x) - WIN) // HOP
    f = x[np.arange(WIN)[None] + HOP * np.arange(n)[:, None]]
    f = f - f.mean(1, keepdims=True)
    f = np.concatenate([f[:, :1] * 0.03, f[:, 1:] - 0.97 * f[:, :-1]], 1) * np.hanning(WIN)
    p = np.abs(np.fft.rfft(f, FFT, axis=1)[:, :FFT // 2]) ** 2
    return np.log(np.maximum(p @ _mel().T, 1.1920929e-07))


def julga(x, sr=44100, top=8):
    """-> [(chance, rótulo)] do mais provável ao menos. Sons curtos entram num pouco de silêncio, como um trecho de vídeo."""
    s, nomes = _modelo()
    x = np.asarray(x, float)
    x = x.mean(1) if x.ndim == 2 else x
    x = _reamostra(x, sr)
    x = x / (np.abs(x).max() + 1e-9) * 0.7
    x = np.concatenate([np.zeros(RATE // 4), x, np.zeros(RATE // 2)])
    fb = _fbank(x)[:FRAMES]
    alvo = np.zeros((FRAMES, MELS))
    alvo[:len(fb)] = fb
    y = s.run(None, {s.get_inputs()[0].name: ((alvo - MEAN) / (2 * STD))[None].astype(np.float32)})[0][0]
    p = 1 / (1 + np.exp(-y))
    return [(float(p[i]), nomes[i]) for i in np.argsort(-p)[:top]]


def carrega(nome):
    """Arquivo, gravação da biblioteca (grito_0005) ou som instalado (fx/shade_burst_1, com ou sem .ogg)."""
    import soundfile as sf
    from . import material as m
    for p in (Path(nome), SONS / f"{nome}.ogg", SONS / f"{nome.replace('.', '/')}.ogg"):
        if p.is_file():
            return sf.read(str(p))
    return m._load(nome), 44100


def main(nomes):
    if nomes == ["baixar"]:
        return baixar()
    for n in nomes:
        print(f"{Path(n).stem:28s}", "  ".join(f"{lab} {p:.2f}" for p, lab in julga(*carrega(n), top=6)))


if __name__ == "__main__":
    main(sys.argv[1:])
