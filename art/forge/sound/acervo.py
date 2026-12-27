"""O acervo: milhares de gravações de domínio público (CC0), com busca por tipo, nome e medida. Rodar de dentro de `art/`:

    python -m forge.sound.acervo baixar                       baixa e recorta a biblioteca (uma vez por máquina; ~1,5 GB de cache)
    python -m forge.sound.acervo tipos                        as categorias e quantas gravações cada uma tem
    python -m forge.sound.acervo buscar fogo --ate 2 --ordem ataque     lista com medidas; filtros abaixo
    python -m forge.sound.acervo ver fogo_0012 madeira_0003   espectrograma e medidas (PNG em out/acervo/)
    python -m forge.sound.acervo ouvir fogo_0012 ...          página para o usuário ouvir
    python -m forge.sound.acervo fixar                        copia para `acervo/` (git) toda gravação citada nas receitas e anota a origem

Filtros de `buscar`: palavras (categoria, título e rótulos em inglês), `--ate S`, `--de S` (duração), `--grave`, `--medio`, `--agudo` (onde está a
energia), `--seco` (ataque < 15 ms), `--macio` (> 60 ms), `--limpo` (fundo baixo), `--golpes N` (pelo menos N eventos), `--ordem ataque|dur|centro|fundo`,
`--n 30`.

Dois lugares: `biblioteca/` (tudo, fora do git, refeita por `baixar`) e `acervo/` (só o que as receitas usam, no git). `material.clip(nome)` procura
nos dois. Quem instala roda `fixar` (um processo só), senão outra máquina não gera o som. O índice `biblioteca.json` tem a origem de cada uma."""
from __future__ import annotations

import csv
import json
import re
import shutil
import sys
import threading
import unicodedata
import urllib.parse
import urllib.request
import zipfile
import zlib
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

HERE = Path(__file__).parent
USED, LIB, INDEX = HERE / "acervo", HERE / "biblioteca", HERE / "biblioteca.json"
CACHE = HERE.parent / "out" / "acervo_bruto"
SR = 44100
UA = {"User-Agent": "Mozilla/5.0"}
FSD = "https://huggingface.co/datasets/Fhrozen/FSD50k/resolve/main/"
VCSL = "https://raw.githubusercontent.com/sgossner/VCSL/master/"
VSCO = "https://raw.githubusercontent.com/sgossner/VSCO-2-CE/master/"                 # a orquestra (CC0): cordas, metais, órgão, tambores
OGA = "https://opengameart.org/sites/default/files/"

#  categoria -> (rótulos do FSD50K, quantas no máximo, segundos no máximo)
TYPES = {
    "chuva": ("Rain Raindrop", 90, 10), "trovao": ("Thunder Thunderstorm", 90, 9), "vento": ("Wind", 110, 10),
    "mar": ("Ocean Waves_and_surf", 60, 10), "riacho": ("Stream", 60, 9), "gota": ("Drip", 80, 4),
    "respingo": ("Splash_and_splatter", 140, 4), "despejo": ("Pour Fill_(with_liquid) Trickle_and_dribble", 110, 6),
    "gorgolejo": ("Gurgling Boiling", 100, 6), "fogo": ("Fire", 130, 9), "crepitar": ("Crackle", 80, 6), "chiado": ("Hiss", 80, 5),
    "explosao": ("Explosion Boom", 180, 7), "tiro": ("Gunshot_and_gunfire", 60, 4), "fogos": ("Fireworks", 50, 5),
    "pancada": ("Thump_and_thud", 180, 3), "batida": ("Knock Tap", 120, 3), "porta_bate": ("Slam", 90, 4), "racha": ("Crack", 70, 3),
    "esmaga": ("Crushing", 90, 4), "estilhaco": ("Shatter", 110, 4), "vidro": ("Glass Chink_and_clink", 130, 4),
    "madeira": ("Wood", 160, 4), "serra": ("Sawing", 40, 5), "martelo": ("Hammer", 70, 4), "ferramenta": ("Tools Ratchet_and_pawl", 90, 4),
    "talher": ("Cutlery_and_silverware Dishes_and_pots_and_pans", 100, 3), "tesoura": ("Scissors", 50, 3), "moeda": ("Coin_(dropping)", 60, 3),
    "chaves": ("Keys_jangling", 50, 4), "chocalho": ("Rattle Rattle_(instrument)", 90, 4), "rangido": ("Squeak Screech", 140, 4),
    "porta": ("Sliding_door Drawer_open_or_close Cupboard_open_or_close", 90, 5), "sopro": ("Whoosh_and_swoosh_and_swish", 166, 3),
    "rasgo": ("Tearing Packing_tape_and_duct_tape", 110, 4), "papel": ("Crumpling_and_crinkling", 80, 4), "escrita": ("Writing", 50, 4),
    "ziper": ("Zipper_(clothing)", 30, 3), "passos": ("Walk_and_footsteps", 170, 7), "corrida": ("Run", 80, 6),
    "rosnado": ("Growling", 54, 6), "cachorro": ("Bark Dog", 80, 5), "gato": ("Cat Purr", 50, 5),
    "fera": ("Wild_animals", 170, 6), "gado": ("Livestock_and_farm_animals_and_working_animals", 90, 5), "sapo": ("Frog", 37, 6),
    "inseto": ("Insect Cricket Buzz", 110, 6), "ave": ("Crow Gull_and_seagull Fowl", 100, 5), "passaro": ("Chirp_and_tweet", 60, 7),
    "respiracao": ("Breathing Gasp Sigh", 120, 5), "grito": ("Screaming Yell Shout", 130, 4), "tosse": ("Cough", 40, 3),
    "mastiga": ("Chewing_and_mastication", 80, 4), "arroto": ("Burping_and_eructation", 60, 3), "sussurro": ("Whispering", 60, 6),
    "gemido": ("Crying_and_sobbing", 40, 5), "canto": ("Singing", 40, 6), "sino": ("Church_bell Bell", 130, 7), "carrilhao": ("Chime Wind_chime", 110, 7),
    "gongo": ("Gong", 75, 8), "prato": ("Crash_cymbal Cymbal", 90, 6), "tambor": ("Bass_drum Drum", 120, 3),
    "cordas": ("Bowed_string_instrument", 110, 7), "harpa": ("Harp", 60, 6), "sopro_metal": ("Brass_instrument", 50, 6), "orgao": ("Organ", 30, 7),
    "mecanismo": ("Mechanisms", 70, 5), "motor_grave": ("Idling", 30, 6), "relogio": ("Tick-tock", 40, 5), "alarme_sino": ("Bicycle_bell", 20, 3),
}
#  pacotes CC0 do OpenGameArt (licença conferida na página em 2026-12-25): página -> arquivo
PACKS = {
    "swishes-sound-pack": "swishes.zip", "100-cc0-metal-and-wood-sfx": "100-CC0-wood-metal-SFX.zip", "100-cc0-sfx-2": "sfx_100_v2.zip",
    "20-sword-sound-effects-attacks-and-clashes": "sword_-_starninjas_1.zip sword_clash_-_starninjas_0.zip", "100-cc0-sfx": "100-CC0-SFX_0.zip",
    "80-cc0-rpg-sfx": "80-CC0-RPG-SFX_0.zip", "80-cc0-creature-sfx": "80-CC0-creature-SFX_0.zip", "80-cc0-creture-sfx-2": "80-CC0-creature-sfx-2.zip",
    "75-cc0-breaking-falling-hit-sfx": "sfx_breaking_and_falling.zip", "30-cc0-sfx-loops": "sfx_loops.zip",
    "40-cc0-water-splash-slime-sfx": "water-splash-slime-sfx.zip", "25-cc0-bang-firework-sfx": "25-CC0-bang-sfx.zip",
    "monster-sound-pack-volume-1": "monster-sounds-volume-2.zip", "sound-effects-pack": "Owlish%20Media%20Sound%20Effects.zip",
    "rpg-sound-pack": "rpg_sound_pack.zip",
}
#  palavra no caminho do arquivo -> categoria (pacotes)
WORDS = (("sword|swords|blade|knife", "espada"), ("swish|swing|whoosh", "sopro"), ("monster|creature|growl|roar|beast|ogre|giant|mnstr|shade|gutteral|wolfman",
         "criatura"), ("spell|magic", "magia"), ("slime|mud|goo", "gosma"), ("splash|water|bubble", "respingo"), ("foot|step", "passos"),
         ("glass", "vidro"), ("stone|rock", "pedra"), ("wood|door", "madeira"), ("metal|hammer|chain|armor|lock|key|tool", "metal"),
         ("bang|explo|firework|thunder", "explosao"), ("break|fall|crash", "quebra"), ("hit|punch|impact|battle", "pancada"),
         ("cloth|leather|bag|inventory|item|book|coin|bottle", "objeto"), ("loop|ambien", "ambiente"), ("air|wind", "vento"),
         ("breath|laugh|scream|human|voice|cough", "voz"))
VCSL_DIRS = (("Wine Glasses", "taca"), ("Vibraphone/Bowed", "vibra_arco"), ("Psaltery, Bowed and Plucked", "salterio"), ("Anvil", "bigorna"),
             ("Brake Drum", "freio"), ("Bell Tree", "arvore_sinos"), ("Clash Cymbals", "prato"), ("Suspended Cymbal 1", "prato"), ("Finger Cymbals", "sininho"),
             ("Hand Bells", "sininho"), ("Hand Chimes", "sino_mao"), ("Gong", "gongo"), ("Tubular Bells 1", "sino_tubo"), ("Triangles/", "triangulo"),
             ("Vibraslap", "chocalho"), ("Sleigh Bells", "guizo"), ("Folk Harp", "harpa"), ("Timpani", "timpano"), ("Bass Drum", "tambor"),
             ("Frame Drum", "tambor"), ("Thunder", "chapa_trovao"), ("Ocean Drum", "mar"), ("Wood Block", "madeira"), ("Log Drum", "madeira"),
             ("Claves", "madeira"), ("Tam", "gongo"), ("Didgeridoo", "didgeridoo"), ("Flexatone", "flexatone"), ("Rain", "chocalho"), ("Slit", "madeira"))
#  título que cheira a obra de terceiros, música ou efeito já pronto de computador
BAD = re.compile(r"star ?wars|light ?saber|minecraft|zelda|mario|pokemon|sonic|doom|halo\b|quake|half.?life|simpson|movie|film|tv\b|radio|8.?bit|chiptune|"
                 r"retro|synth|techno|dubstep|bpm|beat|remix|song|melody|arcade|laser|vocoder|text.?to.?speech|robot", re.I)


# ---------------------------------------------------------------------------------------------- medidas

def measure(x):
    """O que dá para saber sem ouvir. `fundo`: quanto o trecho mais quieto fica abaixo do mais forte (dB): alto = gravação limpa."""
    n = max(1, int(0.005 * SR))
    m = len(x) // n
    e = np.sqrt(np.mean(x[:m * n].reshape(m, n) ** 2, axis=1)) + 1e-9
    top = int(e.argmax())
    start = top
    while start > 0 and e[start - 1] > e[top] * 0.1:
        start -= 1
    after = np.nonzero(e[top:] < e[top] * 0.1)[0]
    X = np.abs(np.fft.rfft(x)) ** 2
    f = np.fft.rfftfreq(len(x), 1 / SR)
    T = X.sum() + 1e-20
    bands = [float(X[(f >= a) & (f < b)].sum() / T) for a, b in ((0, 300), (300, 2000), (2000, 6000), (6000, 3e4))]
    smooth = np.convolve(e, np.ones(6) / 6, "same")
    on = (smooth[1:-1] > smooth[:-2]) & (smooth[1:-1] >= smooth[2:]) & (smooth[1:-1] > smooth.max() * 0.25)
    hits, last = 0, -99
    for i in np.nonzero(on)[0]:
        if i - last > 24 and smooth[max(0, i - 16):i + 1].min() < smooth[i + 1] * 0.5:            # 120 ms entre um e outro, com um vale antes
            hits, last = hits + 1, i
    mid = X[(f > 80) & (f < 9000)]
    return {"s": round(len(x) / SR, 2), "centro": int((X * f).sum() / T), "nota": int(f[(f > 80) & (f < 9000)][mid.argmax()]) if len(mid) else 0,
            "faixas": [round(b * 100) for b in bands], "ataque": (top - start) * 5, "queda": int((after[0] if len(after) else m - top) * 5),
            "fundo": round(float(20 * np.log10(np.percentile(e, 8) / e[top]))), "golpes": max(1, hits)}


def _cut(x, limit, head=False):
    """Tira o silêncio e guarda o trecho mais forte de até `limit` s, começando pouco antes de um ataque. `head`: guarda o começo da nota
    (instrumento: o arco que ataca e segue)."""
    x = x - x.mean()
    peak = np.abs(x).max()
    if peak < 1e-3:
        return None
    flat = np.mean(np.abs(x) > 0.995 * peak)
    if peak > 0.99 and flat > 0.002:                                                       # gravação estourada na origem
        return None
    n = int(0.01 * SR)
    m = len(x) // n
    if m < 4:
        return None
    e = np.sqrt(np.mean(x[:m * n].reshape(m, n) ** 2, axis=1))
    on = np.nonzero(e > e.max() * 0.012)[0]
    a, b = max(0, on[0] - 1), min(m, on[-1] + 4)
    w = int(limit * 100)
    if head:
        b = min(b, a + w)
    if b - a > w:
        c = np.concatenate([[0], np.cumsum(e[a:b] ** 2)])
        best = int((c[w:] - c[:-w]).argmax()) + a
        lo = max(a, best - 40)
        best = lo + int(e[lo:best + 40].argmin())                                      # começa num vale, não no meio de um golpe
        a, b = best, min(b, best + w)
    y = x[a * n:b * n].copy()
    k = min(len(y) // 4, int(0.03 * SR))
    y[:88] *= np.linspace(0, 1, 88)
    y[-k:] *= np.linspace(1, 0, k) ** 2
    return y * 0.9 / np.abs(y).max()


# ---------------------------------------------------------------------------------------------- baixar

_TRAVAS, _TRAVA = {}, threading.Lock()


def _get(url, dst: Path):
    # um download por arquivo: os 16 trabalhadores pedem o mesmo pacote ao mesmo tempo, e no Windows um derrubava o `.parte` do outro
    with _TRAVA:
        trava = _TRAVAS.setdefault(str(dst), threading.Lock())
    with trava:
        return _baixa(url, dst)


def _baixa(url, dst: Path):
    if not dst.exists() or not dst.stat().st_size:
        dst.parent.mkdir(parents=True, exist_ok=True)
        tmp = dst.with_name(dst.name + ".parte")
        for k in range(4):
            try:
                with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r, open(tmp, "wb") as f:
                    shutil.copyfileobj(r, f)
                tmp.replace(dst)
                break
            except OSError:
                if k == 3:
                    return None
                import time
                time.sleep(2 * (k + 1))
    return dst


def _read(p, one=False):
    """Mono. `one`: só o microfone mais forte (na orquestra os dois são afastados: somar cava buracos no timbre)."""
    import soundfile as sf
    from .dsp import resample
    x, sr = sf.read(str(p), always_2d=True)
    x = x[:, (x ** 2).sum(axis=0).argmax()] if one else x.mean(axis=1)
    if sr > SR:                                                                          # desce sem dobrar o agudo
        X = np.fft.rfft(x)
        X[int(len(x) * SR / 2 / sr):] = 0
        x = np.fft.irfft(X, len(x))
    return x if sr == SR else resample(x, sr / SR)


def source_file(src):
    """O arquivo bruto de uma origem (`fsd:dev/123`, `oga:<zip>#<dentro>`, `vcsl:<caminho>`, `vsco:<caminho>`), do cache ou da rede."""
    kind, ref = src.split(":", 1)
    if kind == "fsd":
        split, ident = ref.split("/")
        return _get(f"{FSD}clips/{split}/{ident}.wav", CACHE / "fsd" / f"{ident}.wav")
    if kind in ("vcsl", "vsco"):
        return _get({"vcsl": VCSL, "vsco": VSCO}[kind] + urllib.parse.quote(ref), CACHE / kind / re.sub(r"[^\w.-]+", "_", ref))
    pack, inner = ref.split("#", 1)
    z = _get(OGA + pack, CACHE / "oga" / pack)
    dst = CACHE / "oga" / re.sub(r"[^\w.-]+", "_", f"{pack}_{inner}")
    if z and not dst.exists():
        with zipfile.ZipFile(z) as f:
            dst.write_bytes(f.read(inner))
    return dst if z else None


def _fsd_plan():
    clips = {}
    for split in ("dev", "eval"):
        info = _get(f"{FSD}metadata/{split}_clips_info_FSD50K.json", CACHE / f"{split}_info.json")
        for i, v in json.loads(info.read_text(encoding="utf-8")).items():
            clips[i] = dict(v, split=split, labels=[])
        for r in csv.DictReader(_get(f"{FSD}labels/{split}.csv", CACHE / f"{split}.csv").read_text(encoding="utf-8").splitlines()):
            clips[r["fname"]]["labels"] = r["labels"].split(",")
    free = {i: v for i, v in clips.items() if "publicdomain/zero" in v.get("license", "") and not BAD.search(v["title"])}
    taken, plan = set(), []
    for cat, (labels, cap, sec) in sorted(TYPES.items(), key=lambda kv: kv[1][1]):           # as categorias raras escolhem primeiro
        want, per = labels.split(), {}
        pool = [i for i, v in free.items() if i not in taken and any(w in v["labels"] for w in want)
                and ("Music" not in v["labels"] or cat in ("sino", "carrilhao", "gongo", "prato", "tambor", "cordas", "harpa", "sopro_metal", "orgao",
                                                                        "canto", "chocalho", "alarme_sino"))]
        pool.sort(key=lambda i: (len(free[i]["labels"]), int(i)))                       # menos rótulos = som mais puro
        got = 0
        for i in pool:
            v = free[i]
            if per.get(v["uploader"], 0) >= max(6, cap // 10) or got >= cap:                 # variedade: poucas de cada autor
                continue
            per[v["uploader"]] = per.get(v["uploader"], 0) + 1
            taken.add(i)
            got += 1
            plan.append({"c": cat, "src": f"fsd:{v['split']}/{i}", "t": v["title"], "por": v["uploader"], "rot": v["labels"], "lim": sec})
    return plan


def _pack_plan():
    plan = []
    for page, files in PACKS.items():
        for pack in files.split():
            z = _get(OGA + pack, CACHE / "oga" / pack)
            if not z:
                print("falhou", pack)
                continue
            for name in sorted(zipfile.ZipFile(z).namelist()):
                if not re.search(r"\.(wav|ogg|flac)$", name, re.I) or "__MACOSX" in name or "/._" in name:
                    continue
                low = f"{Path(pack).stem} {name}".lower()
                inner = name.lower()
                cat = next((c for w, c in WORDS if re.search(w, inner)), None) or next((c for w, c in WORDS if re.search(w, low)), "variado")
                if not re.search(r"menu|music|retro|sci|laser", inner):
                    plan.append({"c": cat, "src": f"oga:{pack}#{name}", "t": Path(name).stem, "por": page, "rot": [], "lim": 8})
    return plan


def _vcsl_plan():
    tree = _get("https://api.github.com/repos/sgossner/VCSL/git/trees/master?recursive=1", CACHE / "vcsl.json")
    plan, count = [], {}
    for f in json.loads(tree.read_text(encoding="utf-8"))["tree"]:
        p = f["path"]
        if not p.lower().endswith(".wav") or f["size"] > 12e6 or "Legacy" in p:
            continue
        cat = next((c for d, c in VCSL_DIRS if d in p), None)
        if cat and count.get((cat, p.rsplit("/", 1)[0]), 0) < 14:
            count[(cat, p.rsplit("/", 1)[0])] = count.get((cat, p.rsplit("/", 1)[0]), 0) + 1
            plan.append({"c": cat, "src": f"vcsl:{p}", "t": Path(p).stem, "por": "Versilian Studios", "rot": [], "lim": 7})
    return plan


def _make(item, name):
    import soundfile as sf
    try:
        p = source_file(item["src"])
        note = item["c"].startswith("orq_")                                               # instrumento da trilha: um microfone, do ataque em diante
        x = None if p is None else _cut(_read(p, note), item["lim"], note)
    except Exception as e:                                                               # arquivo corrompido: fica de fora
        print("  pulou", item["src"], type(e).__name__)
        return None
    if x is None or len(x) < 0.04 * SR:
        return None
    LIB.mkdir(exist_ok=True)
    sf.write(str(LIB / f"{name}.flac"), x, SR, subtype="PCM_16")
    return measure(x)


def assemble():
    """Escolhe, baixa e indexa do zero (só para ampliar o acervo: muda os números dos nomes; prefira somar ao índice)."""
    plan = _vcsl_plan() + _pack_plan() + _fsd_plan()
    print(len(plan), "candidatas")
    count = {}
    for it in plan:
        count[it["c"]] = count.get(it["c"], 0) + 1
        it["n"] = f"{it['c']}_{count[it['c']]:04d}"
    with ThreadPoolExecutor(16) as ex:
        got = list(ex.map(lambda it: _make(it, it["n"]), plan))
    index = [dict({k: it[k] for k in ("n", "c", "t", "por", "rot", "src", "lim")}, **g) for it, g in zip(plan, got) if g]
    _save(index)
    print(len(index), "no índice")


def add(plan):
    """Soma gravações ao índice sem mexer nos nomes das que já existem. `plan`: itens com c, src, t, por, lim."""
    index = load()
    have, last = {i["src"] for i in index}, {}
    for i in index:
        last[i["c"]] = max(last.get(i["c"], 0), int(i["n"].rsplit("_", 1)[1]))
    todo = []
    for it in plan:
        if it["src"] not in have:
            last[it["c"]] = last.get(it["c"], 0) + 1
            todo.append(dict(it, n=f"{it['c']}_{last[it['c']]:04d}", rot=it.get("rot", [])))
    with ThreadPoolExecutor(16) as ex:
        got = list(ex.map(lambda it: _make(it, it["n"]), todo))
    new = [dict({k: it[k] for k in ("n", "c", "t", "por", "rot", "src", "lim")}, **g) for it, g in zip(todo, got) if g]
    _save(load() + new)
    print(len(new), "somadas;", len(todo) - len(new), "falharam")


def _save(index):
    INDEX.write_text("[\n" + ",\n".join(json.dumps(i, ensure_ascii=False, separators=(",", ":")) for i in index) + "\n]\n", encoding="utf-8")


def load():
    return json.loads(INDEX.read_text(encoding="utf-8"))


def fetch():
    todo = [i for i in load() if not (LIB / f"{i['n']}.flac").exists()]
    print(len(todo), "para baixar")
    with ThreadPoolExecutor(16) as ex:
        ok = sum(bool(r) for r in ex.map(lambda i: _make(i, i["n"]), todo))
    print(ok, "prontas")


# ---------------------------------------------------------------------------------------------- usar

def _plain(s):
    return unicodedata.normalize("NFD", s.lower()).encode("ascii", "ignore").decode()


def search(words=(), ate=None, de=None, grave=False, medio=False, agudo=False, seco=False, macio=False, limpo=False, golpes=1, ordem=None, n=30):
    out = []
    for i in load():
        hay = _plain(f"{i['c']} {i['n']} {i['t']} {' '.join(i['rot'])} {i['src']}")
        b = i["faixas"]
        if (all(_plain(w) in hay for w in words) and (ate is None or i["s"] <= ate) and (de is None or i["s"] >= de) and (not grave or b[0] >= 45)
                and (not medio or b[1] >= 45) and (not agudo or b[2] + b[3] >= 60) and (not seco or i["ataque"] < 15)
                and (not macio or i["ataque"] > 60) and (not limpo or i["fundo"] <= -45) and i["golpes"] >= golpes):
            out.append(i)
    key = {"dur": "s", "centro": "centro", "ataque": "ataque", "fundo": "fundo"}.get(ordem)
    return (sorted(out, key=lambda i: i[key]) if key else out)[:n], len(out)


def line(i):
    b = i["faixas"]
    return (f"{i['n']:18s} {i['s']:5.2f}s centro {i['centro']:5d} nota {i['nota']:5d}  grave{b[0]:3d} medio{b[1]:3d} aspero{b[2]:3d} brilho{b[3]:3d}  "
            f"ataque {i['ataque']:4d}ms queda {i['queda']:4d}ms fundo {i['fundo']:4d}dB golpes {i['golpes']:2d}  {i['t'][:46]} [{','.join(i['rot'][:3])}]")


def fix(manter=()):
    """Só as gravações que algum código da forja de som cita pelo nome, e as de `manter`. Reescreve o fim de `LICENCAS.md`."""
    index = {i["n"]: i for i in load()}
    code = "\n".join(p.read_text(encoding="utf-8") for p in (*HERE.rglob("*.py"), *HERE.glob("trilha/*.json")) if p.name != "acervo.py")
    names = sorted((set(re.findall(r"\b[a-z_]+_\d{4}\b", code)) | set(manter)) & set(index))
    rows = []
    for n in names:
        i = index[n]
        if not (USED / f"{n}.flac").exists():
            shutil.copy(LIB / f"{n}.flac", USED / f"{n}.flac")
        kind, ref = i["src"].split(":", 1)
        url = {"fsd": f"https://freesound.org/s/{ref.split('/')[-1]}", "oga": f"https://opengameart.org/content/{i['por']}",
               "vcsl": "https://github.com/sgossner/VCSL", "vsco": "https://github.com/sgossner/VSCO-2-CE"}[kind]
        rows.append(f"| `{n}` | {i['t'].replace('|', '/')} | {i['por']}: {url} |")
    for p in USED.glob("*_[0-9][0-9][0-9][0-9].flac"):                                    # ninguém mais usa
        if p.stem in index and p.stem not in names:
            p.unlink()
    book, mark = USED / "LICENCAS.md", "\n## Vindas da biblioteca\n"
    text = book.read_text(encoding="utf-8").split(mark)[0].rstrip("\n")
    book.write_text(text + "\n" + mark + "\n| Gravação | Título | Origem |\n|---|---|---|\n" + "\n".join(rows) + "\n", encoding="utf-8")
    print(len(names), "gravações no git")


def look(names):
    from PIL import Image, ImageDraw
    from . import bank, material
    rows, index = [], {i["n"]: i for i in load()}
    for n in names:
        x = material._read(n)
        im = Image.new("RGB", (1000, 176), (24, 26, 32))
        im.paste(bank.spectrogram(x, (560, 150)), (0, 24))
        im.paste(bank.waveform(x, (420, 150)), (570, 24))
        ImageDraw.Draw(im).text((4, 5), line(index[n]) if n in index else n, fill=(235, 235, 235))
        rows.append(im)
    out = Image.new("RGB", (1000, 176 * len(rows)))
    for k, im in enumerate(rows):
        out.paste(im, (0, 176 * k))
    p = HERE.parent / "out" / "acervo" / f"ver_{names[0]}_{zlib.crc32(' '.join(names).encode()):08x}.png"        # um por pedido: vários agentes ao mesmo tempo
    p.parent.mkdir(parents=True, exist_ok=True)
    out.save(p)
    print(p)


def listen(names):
    d = HERE.parent / "out" / "acervo"
    d.mkdir(parents=True, exist_ok=True)
    index = {i["n"]: i for i in load()}
    rows = "".join(f'<tr><td>{n}</td><td>{index[n]["t"] if n in index else ""}</td><td><audio controls preload="none" src="'
                   f'{(LIB if (LIB / f"{n}.flac").exists() else USED).as_uri()}/{n}.flac"></audio></td></tr>' for n in names)
    p = d / "ouvir.html"
    p.write_text(f'<!doctype html><meta charset="utf-8"><title>Acervo</title><body style="background:#17141f;color:#eee;font:16px system-ui">'
                 f"<table>{rows}</table>", encoding="utf-8")
    print(p)


def main(argv):
    if not argv:
        print(__doc__)
        return 1
    cmd, rest = argv[0], list(argv[1:])
    if cmd == "montar":
        assemble()
    elif cmd == "baixar":
        fetch()
    elif cmd == "tipos":
        count = {}
        for i in load():
            count[i["c"]] = count.get(i["c"], 0) + 1
        print(sum(count.values()), "gravações\n" + "  ".join(f"{k} {v}" for k, v in sorted(count.items())))
    elif cmd == "buscar":
        kw, words = {}, []
        while rest:
            a = rest.pop(0)
            if not a.startswith("--"):
                words.append(a)
            elif a[2:] in ("grave", "medio", "agudo", "seco", "macio", "limpo"):
                kw[a[2:]] = True
            else:
                v = rest.pop(0)
                kw[a[2:]] = v if a == "--ordem" else float(v) if a in ("--ate", "--de") else int(v)
        got, total = search(words, **kw)
        print("\n".join(map(line, got)) + f"\n{len(got)} de {total}")
    elif cmd == "fixar":
        fix(rest)
    elif cmd in ("ver", "ouvir"):
        {"ver": look, "ouvir": listen}[cmd](rest)
    else:
        print(__doc__)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
