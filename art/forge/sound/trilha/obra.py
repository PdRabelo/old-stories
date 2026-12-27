"""Da partitura ao arquivo: toca as faixas (em paralelo), fecha cada peça, mede e instala."""
from __future__ import annotations

import json
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

from . import medir, mistura, partitura

OUT = Path(__file__).resolve().parents[2] / "out" / "trilha"


def _fecha(args):
    """Uma peça pronta: camadas e famílias em disco, e o relatório."""
    nome, mapa, completo = args
    peca = partitura.PECAS[nome]()
    camadas, partes = mistura.fechar(mistura.familias(peca, mapa), peca)
    for k, v in camadas.items():
        np.save(OUT / f"{nome}.{k}.npy", v.astype(np.float32))
    for (c, f), v in partes.items():
        np.save(OUT / f"{nome}.{c}.{f}.solo.npy", v.astype(np.float32))
    txt = medir.relatorio(peca, mapa, camadas, partes, completo)
    (OUT / f"medidas_{nome}.txt").write_text(txt, encoding="utf-8")
    return nome, txt


def fazer(nomes=(), medir=False, quieto=False):
    """Toca, mistura, mede e grava os OGG das peças pedidas (todas, sem nome)."""
    nomes = list(nomes) or list(partitura.PECAS)
    t = time.time()
    OUT.mkdir(parents=True, exist_ok=True)
    mapa = mistura.preparar([partitura.PECAS[n]() for n in nomes])
    t1 = time.time()
    with ProcessPoolExecutor(min(5, len(nomes))) as ex:
        for n, txt in ex.map(_fecha, [(n, mapa, medir) for n in sorted(nomes, key=lambda n: not n.startswith("fase"))]):
            if not quieto:
                print(txt, "\n", flush=True)
    t2 = time.time()
    gravar(nomes if len(nomes) < len(partitura.PECAS) else ())
    print(f"faixas {t1 - t:.0f} s, mesa e medidas {t2 - t1:.0f} s, OGG {time.time() - t2:.0f} s")


# ---------------------------------------------------------------------------------------------- do conjunto aos arquivos do jogo

NS = "oldstories"
ASSETS = Path(__file__).resolve().parents[4] / "src" / "main" / "resources" / "assets" / NS
#  arquivo no jogo: (peça, camada, qualidade do Vorbis, legenda em português, em inglês)
ARQUIVOS = {
    "champion_music_intro": ("entrada", "base", 5, "Uma caixinha de música desperta", "A music box wakes"),
    "champion_music_1": ("fase1", "base", 5, "Música: o duelo", "Music: the duel"),
    "champion_music_1_tension": ("fase1", "tensao", 4, None, None),
    "champion_music_to_2": ("vinheta_1_2", "base", 5, "A canção se quebra", "The song breaks"),
    "champion_music_2": ("fase2", "base", 5, "Música: a possessão", "Music: the possession"),
    "champion_music_2_tension": ("fase2", "tensao", 4, None, None),
    "champion_music_to_3": ("vinheta_2_3", "base", 5, "Um violino sozinho", "A lone violin"),
    "champion_music_3": ("fase3", "base", 5, "Música: a canção em pedaços", "Music: the song in pieces"),
    "champion_music_3_tension": ("fase3", "tensao", 4, None, None),
    "champion_finale": ("fim", "base", 5, "A canção de ninar, inteira", "The lullaby, whole"),
}
#  Fração da vida em que a camada de tensão começa a subir e em que está inteira, por fase (as fases viram em 60% e 25%).
TENSAO = [[0.96, 0.66], [0.56, 0.30], [0.27, 0.06]]


def ficha():
    """O bloco `music` do JSON do chefe, tirado da partitura: os tiques nunca saem do lugar."""
    fases = [partitura.PECAS[f"fase{i}"]() for i in (1, 2, 3)]
    evento = lambda n: f"{NS}:fx.{n}"
    tiques = lambda p, c: int(round((c - 1) * p.tempos * p.tique))
    porta = lambda n: (lambda p: int(round(p.compassos * p.tempos * p.tique)))(partitura.PECAS[n]())
    return {"tracks": [evento(f"champion_music_{i}") for i in (1, 2, 3)], "range": 40, "finale": evento("champion_finale"),
            "intro": evento("champion_music_intro"), "intro_ticks": porta("entrada"),
            "transitions": [evento("champion_music_to_2"), evento("champion_music_to_3")],
            "transition_ticks": [porta("vinheta_1_2"), porta("vinheta_2_3")],
            "tension": [evento(f"champion_music_{i}_tension") for i in (1, 2, 3)], "tension_life": TENSAO,
            "section_ticks": [[tiques(p, s[1]) for s in p.secoes] for p in fases],
            "loop_ticks": [tiques(p, p.compassos + 1) for p in fases]}


def grava_ogg(path, st, q):
    """Estéreo (a música não tem lugar no mundo); a duração sai com o número exato de amostras, que é o que fecha o laço."""
    import subprocess
    import tempfile

    import soundfile as sf

    from .. import bank
    from ..dsp import SR
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        wav = Path(tmp) / "a.wav"
        sf.write(str(wav), np.asarray(st, np.float32).T, SR, subtype="FLOAT")
        subprocess.run([bank.ffmpeg(), "-y", "-loglevel", "error", "-i", str(wav), "-c:a", "libvorbis", "-q:a", str(q),
                        "-map_metadata", "-1", "-fflags", "+bitexact", str(path)], check=True)


def notas_do_iai():
    """As seis notas do Iai saem da receita dele. A versão gravada desta trilha (uma oitava acima) foi reprovada em 2026-12-27: "piorou"."""
    from ..receitas import champion_iai
    return champion_iai.notas()


def gravar(nomes=()):
    """Os OGG em out/trilha/ogg (é o que a página toca e o que `instalar` copia)."""
    from concurrent.futures import ThreadPoolExecutor

    from .. import bank
    d = OUT / "ogg"
    with ThreadPoolExecutor(6) as ex:
        list(ex.map(lambda a: grava_ogg(d / f"{a[0]}_0.ogg", np.load(OUT / f"{a[1][0]}.{a[1][1]}.npy"), a[1][2]),
                    [a for a in ARQUIVOS.items() if not nomes or a[1][0] in nomes]))
    if not nomes:
        for i, x in enumerate(notas_do_iai()):
            bank.write_ogg(d / f"champion_iai_{i + 1}_0.ogg", x)
    return d


def usadas():
    """As gravações que a trilha de fato toca: `acervo fixar` lê esta lista e leva só elas para o git."""
    from . import instrumentos, mistura
    nomes = set()
    for p in (f() for f in partitura.PECAS.values()):
        for cam, quem in sorted({(e.camada, e.quem) for e in p.eventos}):
            nomes |= set(json.loads((mistura.FAIXAS / f"{p.nome}.{cam}.{quem}.{mistura._chave(p, cam, quem)}.json").read_text(encoding="utf-8")))
    return sorted(nomes | {instrumentos.CAIXINHA[0]})


def instalar():
    """Copia os OGG, atualiza sounds.json e legendas (lidos de novo logo antes de gravar) e escreve a lista de gravações usadas."""
    import shutil

    from ... import lang
    from .. import bank
    d = OUT / "ogg"
    entradas, textos = {}, {"pt_br": {}, "en_us": {}}
    for nome, (_, _, _, pt, en) in ARQUIVOS.items():
        shutil.copy(d / f"{nome}_0.ogg", ASSETS / "sounds" / "fx" / f"{nome}_0.ogg")
        entradas[f"fx.{nome}"] = {"sounds": [{"name": f"{NS}:fx/{nome}_0", "stream": True}]}
        if pt:
            chave = f"subtitles.{NS}.fx.{nome}"
            entradas[f"fx.{nome}"]["subtitle"] = chave
            textos["pt_br"][chave], textos["en_us"][chave] = pt, en
    for i in range(1, len(partitura.IAI) + 1):
        nome = f"champion_iai_{i}"
        shutil.copy(d / f"{nome}_0.ogg", ASSETS / "sounds" / "fx" / f"{nome}_0.ogg")
        chave = f"subtitles.{NS}.fx.{nome}"
        entradas[f"fx.{nome}"] = {"sounds": [{"name": f"{NS}:fx/{nome}_0", "stream": False}], "subtitle": chave}
        textos["pt_br"][chave], textos["en_us"][chave] = "Nota da caixinha de música", "Music box note"
    bank.merge_sounds_json(ASSETS / "sounds.json", entradas)
    lang.merge(textos)
    (Path(__file__).parent / "usadas.json").write_text(json.dumps(usadas(), indent=0), encoding="utf-8")
    print(len(entradas), "sons instalados;", sum((ASSETS / "sounds" / "fx" / f"{n}_0.ogg").stat().st_size for n in ARQUIVOS) // 1024, "KB de música")
