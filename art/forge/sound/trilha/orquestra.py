"""O que a trilha pede da orquestra: VSCO 2 Community Edition (cordas, metais, madeiras, tambores) e VCSL (tímpanos, mbira, sinos), as duas da
Versilian Studios em CC0. `python -m forge.sound.trilha baixar` soma ao índice do acervo o que faltar (só a primeira vez; em máquina nova,
`python -m forge.sound.acervo baixar` já traz tudo). Só o que a trilha toca vai para o git (`acervo fixar`)."""
from __future__ import annotations

import json
import re

from .. import acervo

VSCO_TREE = "https://api.github.com/repos/sgossner/VSCO-2-CE/git/trees/master?recursive=1"

#  categoria, biblioteca, caminho (expressão regular), segundos guardados
QUERO = [
    ("orq_celo", "vsco", r"^Strings/Cello Section/susvib/", 6.0),
    ("orq_celo_spic", "vsco", r"^Strings/Cello Section/spic/", 1.2),
    ("orq_celo_trem", "vsco", r"^Strings/Cello Section/trem/", 5.0),
    ("orq_celo_pizz", "vsco", r"^Strings/Cello Section/pizzT/", 2.5),
    ("orq_viola", "vsco", r"^Strings/Viola Section/susvib/", 6.0),
    ("orq_viola_spic", "vsco", r"^Strings/Viola Section/spic/", 1.2),
    ("orq_viola_trem", "vsco", r"^Strings/Viola Section/trem/", 5.0),
    ("orq_violino", "vsco", r"^Strings/Violin Section/susVib/", 6.0),
    ("orq_violino_spic", "vsco", r"^Strings/Violin Section/Spic/", 1.2),
    ("orq_violino_trem", "vsco", r"^Strings/Violin Section/Trem/", 5.0),
    ("orq_baixo", "vsco", r"^Strings/Solo Contrabass/SusVib/", 6.0),
    ("orq_baixo_spic", "vsco", r"^Strings/Solo Contrabass/Spic/", 1.2),
    ("orq_baixo_pizz", "vsco", r"^Strings/Solo Contrabass/Pizz/", 2.5),
    ("orq_violino_solo", "vsco", r"^Strings/Solo Violin/Arco Vib/", 7.0),
    ("orq_harpa", "vsco", r"^Strings/Harp/", 6.0),
    ("orq_trompa", "vsco", r"^Brass/F Horn/sus/", 6.0),
    ("orq_trompa_stac", "vsco", r"^Brass/F Horn/stac/.*_v[23]_", 1.5),
    ("orq_trombone", "vsco", r"^Brass/Tenor Trombone/sus/", 6.0),
    ("orq_trombone_stac", "vsco", r"^Brass/Tenor Trombone/stac/.*_v[34]_", 1.5),
    ("orq_tuba", "vsco", r"^Brass/Tuba/sus/", 6.0),
    ("orq_tuba_stac", "vsco", r"^Brass/Tuba/stac/.*_v2_rr[12]", 1.5),
    ("orq_fagote", "vsco", r"^Woodwinds/Bassoon/sus/", 5.0),
    ("orq_clarinete", "vsco", r"^Woodwinds/Clarinet/susLong/.*_v[12]_", 6.0),
    ("orq_flauta", "vsco", r"^Woodwinds/Flute/susvib/", 5.0),
    ("orq_orgao", "vsco", r"^Keys/Organ/Quiet/", 5.0),
    ("orq_tambor_gigante", "vsco", r"^VSCO 1 Percussion/drums/other/ethnic/giant/", 2.5),
    ("orq_tambor_grave", "vsco", r"^VSCO 1 Percussion/drums/tenor/tenor_lower/", 2.0),
    ("orq_tambor_medio", "vsco", r"^VSCO 1 Percussion/drums/tenor/tenor_higher/", 2.0),
    ("orq_bumbo", "vsco", r"^VSCO 1 Percussion/drums/bass/bdrum", 4.0),
    ("orq_gongo", "vsco", r"^VSCO 1 Percussion/varMetal/Gong/", 8.0),
    ("orq_timpano", "vcsl", r"Timpani 2/Hit/Timpani\d[A-E]_hit_(v[23]_rr1|v5_rr[12])_main", 4.0),
    ("orq_timpano_rufo", "vcsl", r"Timpani 1/Roll/", 7.0),
    ("orq_mbira", "vcsl", r"Kalimba, Tanzania/", 4.0),
    ("orq_glock", "vcsl", r"Glockenspiel/glock_(soft|medium)", 5.0),
    ("orq_vibrafone", "vcsl", r"Vibraphone/Soft Mallets/", 6.0),
    ("orq_sino", "vcsl", r"Tubular Bells 2/", 7.0),
    ("orq_prato", "vcsl", r"Suspended Cymbal 2/susCymb2_(cresc|hit_[fmp]|roll_pp1_nloop|roll_f1_nloop)", 8.0),
]


def plano():
    trees = {"vsco": acervo._get(VSCO_TREE, acervo.CACHE / "vsco.json"), "vcsl": acervo.CACHE / "vcsl.json"}
    if not trees["vcsl"].exists():
        acervo._get("https://api.github.com/repos/sgossner/VCSL/git/trees/master?recursive=1", trees["vcsl"])
    files = {k: [f["path"] for f in json.loads(p.read_text(encoding="utf-8"))["tree"] if f["path"].lower().endswith(".wav")]
             for k, p in trees.items()}
    return [{"c": cat, "src": f"{lib}:{f}", "t": f.rsplit("/", 1)[1][:-4], "por": "Versilian Studios", "lim": sec}
            for cat, lib, pat, sec in QUERO for f in sorted(files[lib]) if re.search(pat, f)]
