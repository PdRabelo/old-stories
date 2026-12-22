"""Sons do corpo a corpo por família de arma (docs/COMBATE_CORPO_A_CORPO.md 15.8), pela forja de som.

    python -m forge.melee sons todas             folha para ouvir: art/forge/out/melee/sons/index.html
    python -m forge.melee sons todas instalar a  (ou b) OGG, sounds.json, legendas e a camada de som dos efeitos melee_*

O som do ar mora no rastro (`melee_trail_<família>`), o do acerto no efeito de acerto. As famílias de lâmina dividiam
o `melee_hit_blade`; cada uma ganha o seu (`melee_hit_<família>`: o mesmo desenho, outro som).
"""
from __future__ import annotations

import copy
import html
import json
from pathlib import Path

import numpy as np

from .. import lang
from ..sound import bank, dsp, mix
from ..sound.bank import Sound
from ..sound.dsp import SR

ROOT = Path(__file__).resolve().parents[3]
ASSETS = ROOT / "src/main/resources/assets/oldstories"
FAMILIAS = ROOT / "src/main/resources/data/oldstories/oldstories/weapon_family"
OUT = Path(__file__).resolve().parents[1] / "out" / "melee" / "sons"

AR = ("Arma corta o ar", "Weapon cuts the air")
CORTE = ("Lâmina acerta", "Blade strikes")
PESADO = ("Golpe pesado", "Heavy blow")
#: o arquivo sai mais baixo para o ataque não bater no limitador (gravação tem 20 dB de crista); a camada compensa
FOLGA = -8.0


#: o caminho da espada: "seca" (gume e corpo) ou "aco" (a lâmina raspa por cima)
ESPADA = "seca"


def _a(fam, ato, legenda):
    prefixo = {"air": "swing", "hit": "hit", "heavy": "heavy"}[ato]
    return Sound(f"melee_{prefixo}_{fam}", "arms", kind=f"{fam}_{ato}", variants=5, subtitle=legenda, gain_db=FOLGA,
                 **({"style": ESPADA} if fam == "sword" else {}))


#: rastro (sem o prefixo) -> (som do ar, volume).
RASTRO = {
    "sword": (_a("sword", "air", AR), 0.55),
    "greatsword": (_a("greatsword", "air", AR), 0.8),
    "axe": (_a("axe", "air", AR), 0.65),
    "mace": (_a("mace", "air", AR), 0.7),
    "spear": (_a("spear", "air", AR), 0.55),
    "dagger": (_a("dagger", "air", AR), 0.45),
    "katar": (_a("katar", "air", AR), 0.5),
}
#: efeito de acerto -> (efeito de onde vem o desenho, som, volume)
ACERTO = {
    "melee_hit_sword": ("melee_hit_blade", _a("sword", "hit", CORTE), 0.9),
    "melee_hit_greatsword": ("melee_hit_blade", _a("greatsword", "hit", CORTE), 1.0),
    "melee_hit_axe": ("melee_hit_axe", _a("axe", "hit", ("Machado crava", "Axe bites")), 1.0),
    "melee_hit_blunt": ("melee_hit_blunt", _a("mace", "hit", ("Maça amassa", "Mace crunches")), 1.0),
    "melee_hit_spear": ("melee_hit_blade", _a("spear", "hit", ("Ponta fura", "Point pierces")), 0.9),
    "melee_hit_dagger": ("melee_hit_blade", _a("dagger", "hit", CORTE), 0.85),
    "melee_hit_katar": ("melee_hit_blade", _a("katar", "hit", CORTE), 0.9),
    "melee_heavy_sword": ("melee_hit_heavy", _a("sword", "heavy", PESADO), 1.0),
    "melee_heavy_axe": ("melee_hit_heavy", _a("axe", "heavy", PESADO), 1.0),
    "melee_heavy_spear": ("melee_hit_heavy", _a("spear", "heavy", PESADO), 1.0),
    "melee_heavy_dagger": ("melee_hit_heavy", _a("dagger", "heavy", PESADO), 1.0),
    "melee_heavy_katar": ("melee_hit_heavy", _a("katar", "heavy", PESADO), 0.95),
    "melee_heavy_greatsword": ("melee_hit_quake", _a("greatsword", "heavy", PESADO), 1.0),
    "melee_heavy_mace": ("melee_hit_quake", _a("mace", "heavy", PESADO), 1.0),
}
#: família -> efeito do acerto leve (as que dividiam o de lâmina)
TROCA = {"sword": "melee_hit_sword", "greatsword": "melee_hit_greatsword", "spear": "melee_hit_spear",
         "dagger": "melee_hit_dagger", "dual_daggers": "melee_hit_dagger", "katar": "melee_hit_katar"}
#: família -> efeito do acerto pesado (cada arma tem o seu)
TROCA_PESADO = {f: f"melee_heavy_{'dagger' if f == 'dual_daggers' else f}" for f in
                ("sword", "greatsword", "axe", "mace", "spear", "dagger", "dual_daggers", "katar")}

#: versão B: gravações do jogo por baixo do nosso som, com outro tom (tocadas pelo id, nada é copiado).
#: efeito ou rastro -> [(evento, volume, tom)]
GRAVADO = {
    "melee_trail_greatsword": [("entity.player.attack.sweep", 0.5, 0.6)],
    "melee_trail_sword": [("entity.player.attack.sweep", 0.45, 1.0)],
    "melee_trail_axe": [("entity.player.attack.sweep", 0.45, 0.8)],
    "melee_trail_spear": [("item.trident.throw", 0.5, 1.5)],
    "melee_hit_sword": [("item.trident.hit", 0.9, 0.95), ("block.honey_block.break", 1.0, 1.0)],
    "melee_hit_greatsword": [("item.trident.hit", 0.8, 0.7), ("block.bone_block.break", 1.0, 0.7),
                             ("block.anvil.land", 0.06, 0.6)],
    "melee_hit_axe": [("item.axe.strip", 1.0, 0.85), ("block.bone_block.break", 1.0, 1.0),
                      ("block.honey_block.break", 1.0, 1.0)],
    "melee_hit_blunt": [("entity.zombie.attack_iron_door", 0.22, 1.5), ("block.bone_block.break", 1.0, 0.65),
                        ("block.heavy_core.break", 0.6, 0.9)],
    "melee_hit_spear": [("item.trident.hit", 0.9, 1.5)],
    "melee_heavy_sword": [("item.trident.hit", 0.9, 0.95), ("block.bone_block.break", 1.0, 0.9),
                          ("block.honey_block.break", 1.0, 0.95)],
    "melee_heavy_greatsword": [("item.trident.hit", 0.9, 0.6), ("block.anvil.land", 0.1, 0.5),
                               ("item.mace.smash_ground", 0.5, 0.8)],
    "melee_heavy_axe": [("item.axe.strip", 1.0, 0.7), ("block.bone_block.break", 1.0, 0.75),
                        ("block.roots.break", 0.9, 0.8)],
    "melee_heavy_mace": [("entity.zombie.attack_iron_door", 0.35, 1.1), ("item.mace.smash_ground", 0.6, 1.0),
                         ("block.bone_block.break", 1.0, 0.6)],
    "melee_heavy_spear": [("item.trident.hit", 0.9, 1.1), ("block.bone_block.break", 1.0, 1.2)],
    # adaga: o fio curto e o molhado; katar: o punho primeiro, a lâmina e a armação junto
    "melee_trail_dagger": [("entity.player.attack.sweep", 0.3, 1.6)],
    "melee_trail_katar": [("entity.player.attack.sweep", 0.35, 1.25)],
    "melee_hit_dagger": [("item.trident.hit", 0.6, 1.85), ("block.honey_block.break", 0.9, 1.3)],
    "melee_hit_katar": [("entity.player.attack.strong", 0.8, 1.2), ("item.trident.hit", 0.6, 1.3),
                        ("block.chain.break", 0.35, 1.25)],
    "melee_heavy_dagger": [("item.trident.hit", 0.8, 1.6), ("block.honey_block.break", 1.0, 1.05),
                           ("block.bone_block.break", 0.6, 1.5)],
    "melee_heavy_katar": [("entity.player.attack.strong", 1.0, 1.0), ("item.trident.hit", 0.8, 1.15),
                          ("block.bone_block.break", 0.8, 1.3), ("block.chain.break", 0.4, 1.1)],
}

#: na versão B o nosso som recua para as gravações aparecerem
RECUO_B = 0.6

NOMES = {"sword": "Espada", "greatsword": "Espadão", "axe": "Machado", "mace": "Maça", "spear": "Lança",
         "dagger": "Adaga", "dual_daggers": "Adagas duplas", "katar": "Katar"}
#: o que tocava antes desta forja (para a folha comparar, mesmo depois de instalar)
ANTES = {
    "melee_trail_sword": ("entity.player.attack.sweep", 0.5, 1.15),
    "melee_trail_greatsword": ("entity.player.attack.sweep", 0.65, 0.75),
    "melee_trail_axe": ("entity.player.attack.sweep", 0.5, 0.9),
    "melee_trail_mace": ("item.mace.smash_air", 0.5, 1.0),
    "melee_trail_spear": ("item.trident.throw", 0.45, 1.25),
    "melee_trail_dagger": ("entity.player.attack.sweep", 0.35, 1.6),
    "melee_trail_katar": ("entity.player.attack.sweep", 0.3, 1.8),
    "melee_hit_blade": ("entity.player.attack.strong", 0.55, 1.15),
    "melee_hit_axe": ("entity.player.attack.strong", 0.6, 0.9),
    "melee_hit_blunt": ("entity.player.attack.knockback", 0.7, 0.85),
    "melee_hit_heavy": ("entity.player.attack.crit", 0.7, 0.85),
    "melee_hit_quake": ("item.mace.smash_ground", 0.8, 0.9),
}


def _json(p):
    return json.loads(p.read_text(encoding="utf-8"))


def _curto(ident):
    return ident.split(":", 1)[1]


def toques(familia, versao):
    """[(tick, id, volume, tom)] da sequência inteira duas vezes e do pesado, com os ticks do JSON da família.
    `versao`: "antes" (os sons do jogo), "a" (só a forja) ou "b" (a forja com gravações do jogo por baixo)."""
    d = _json(FAMILIAS / f"{familia}.json")
    rastro = _curto(d["trail"]["fx"])
    if versao == "antes":
        leve = "melee_hit_blade" if familia in TROCA else {"axe": "melee_hit_axe", "mace": "melee_hit_blunt"}[familia]
        pesado = "melee_hit_quake" if familia in ("greatsword", "mace") else "melee_hit_heavy"
        ar, hit, hvy = ([("minecraft:" + ANTES[k][0],) + ANTES[k][1:]] for k in (rastro, leve, pesado))
    else:
        leve = TROCA.get(familia) or {"axe": "melee_hit_axe", "mace": "melee_hit_blunt"}[familia]
        som, vol = RASTRO[rastro.removeprefix("melee_trail_")]
        ar = [(som.id, vol, 1.0)]
        hit, hvy = ([(ACERTO[k][1].id, ACERTO[k][2], 1.0)] for k in (leve, TROCA_PESADO[familia]))
        if versao == "b":
            ar, hit, hvy = ([(c[0][0], c[0][1] * (RECUO_B if k in GRAVADO else 1), 1.0)] for c, k in
                            ((ar, rastro), (hit, leve), (hvy, TROCA_PESADO[familia])))
            for camadas, k in ((ar, rastro), (hit, leve), (hvy, TROCA_PESADO[familia])):
                camadas += [("minecraft:" + e, v, tom) for e, v, tom in GRAVADO.get(k, ())]
    out, t = [], 2
    rng = np.random.default_rng(7)

    def soma(quando, camadas):
        k = rng.uniform(0.95, 1.05)
        out.extend((quando, sid, vol, tom * k) for sid, vol, tom in camadas)

    def golpe(m, acerto, t):
        inicio = t + m["windup"]
        vezes = [inicio] + ([inicio + m["offhand"].get("delay", 3)] if "offhand" in m else [])
        n = m.get("hits", 1)
        for v in vezes:
            soma(v, ar)
        for v in vezes if n == 1 else [inicio + k * m["active"] / n for k in range(n)]:
            soma(v + 1, acerto)
        return inicio + m["active"] + m["recover"]

    for _ in range(2):
        for m in d["combo"]:
            t = golpe(m, hit, t)
    t = golpe(d["heavy"], hvy, t + d["charge_ticks"])
    return out, t


def _render():
    sons = [s for s, _ in RASTRO.values()] + [s for _, s, _ in ACERTO.values()]
    rend = [bank.render(s) for s in sons]
    ok = True
    for r in rend:
        centro = []
        for x in r.audio:
            m = np.abs(np.fft.rfft(x)) ** 2
            centro.append(float((np.fft.rfftfreq(len(x), 1 / SR) * m).sum() / m.sum()))
        flag = "ERRO" if r.errors else "aviso" if r.warnings else "ok"
        print(f"[{flag}] {r.sound.name}: " + " ".join(f"{s['LUFS']}" for s in r.stats)
              + f" LUFS, {r.stats[0]['segundos']} s, centro {np.mean(centro):.0f} Hz")
        for m in r.errors + r.warnings:
            print("   ", m)
        ok = ok and not r.errors
    return rend, ok


def folha():
    rend, ok = _render()
    OUT.mkdir(parents=True, exist_ok=True)
    ours = {r.sound.id: r.audio for r in rend}
    for velho in OUT.glob("*.ogg"):
        velho.unlink()
    linhas = []
    aco = {}
    for r in rend:
        if r.sound.recipe == "arms" and r.sound.kind.startswith("sword_"):
            v = bank.render(Sound(r.sound.name, "arms", kind=r.sound.kind, variants=5, subtitle=r.sound.subtitle,
                                  gain_db=FOLGA, style="aco"))
            for m in v.errors + v.warnings:
                print("   espada de aço:", m)
            aco[r.sound.id] = v.audio
    listas = [("sword", "Espada 1: seca", ours), ("sword", "Espada 2: aço", {**ours, **aco})]
    listas += [(f, n, ours) for f, n in NOMES.items() if f != "sword"]
    for i, (fam, nome, banco) in enumerate(listas):
        cels = []
        for tag in ("antes", "a", "b"):
            hits, fim = toques(fam, tag)
            x, falta = mix.track(hits, fim, banco, 1.0)
            if falta:
                print("sem o som do jogo no cache:", falta)
            bank.write_ogg(OUT / f"{i}_{fam}_{tag}.ogg", x)
            cels.append(f'<td><audio controls preload="none" src="{i}_{fam}_{tag}.ogg"></audio></td>')
        linhas.append(f"<tr><th>{html.escape(nome)}</th>{''.join(cels)}</tr>")
    soltos = []
    for r in rend:
        partes = []
        for x in r.audio:
            partes += [x, np.zeros(int(0.4 * SR))]
        bank.write_ogg(OUT / f"{r.sound.name}.ogg", np.concatenate(partes))
        soltos.append(f'<tr><th>{html.escape(r.sound.name)}</th><td>'
                      f'<audio controls preload="none" src="{r.sound.name}.ogg"></audio></td></tr>')
    bank.card(rend, "Sons do corpo a corpo").save(OUT / "cartao.png")
    page = OUT / "index.html"
    page.write_text(f"""<!doctype html><html lang="pt-br"><meta charset="utf-8">
<meta name="viewport" content="width=device-width"><title>Sons do corpo a corpo</title>
<style>:root{{color-scheme:light dark}}body{{font:16px/1.5 system-ui;max-width:1150px;margin:2rem auto;padding:0 16px}}
th{{text-align:left;padding:.4rem 1rem .4rem 0;font-weight:600}}audio{{width:290px;max-width:100%}}
table{{border-collapse:collapse}}</style>
<h1>Sons do corpo a corpo</h1>
<p>Cada faixa é a sequência inteira duas vezes, acertando sempre, e depois o golpe pesado, nos tempos reais da arma.</p>
<table><tr><th></th><th>Hoje (sons do jogo)</th><th>A: só a forja</th><th>B: forja + gravações do jogo</th></tr>{''.join(linhas)}</table>
<details><summary>Cada som sozinho (as variantes em sequência)</summary><table>{''.join(soltos)}</table></details></html>""",
                    encoding="utf-8")
    print(f"folha: {page}")
    return ok


def _som(fx, chave, som, vol, versao):
    """Troca a(s) camada(s) de som do efeito: a nossa e, na versão B, as gravações do jogo."""
    velhas = [c for c in fx["layers"] if c["type"] == "sound"]
    if not velhas:
        raise ValueError(f"{fx['name']}: sem camada de som")
    fx["layers"] = [c for c in fx["layers"] if c["type"] != "sound"]
    camadas = [(som.id, vol, 1.0)]
    if versao == "b" and chave in GRAVADO:
        camadas = [(som.id, round(vol * RECUO_B, 2), 1.0)]
        camadas += [("minecraft:" + e, v, tom) for e, v, tom in GRAVADO[chave]]
    for i, (sid, v, tom) in enumerate(camadas):
        fx["layers"].append({**velhas[0], "name": velhas[0]["name"].split("_")[0] + (f"_{i}" if i else ""),
                             "sound": sid, "volume": v, "pitch": tom, "pitch_var": 0.05})


def _escreve(p, d, indent):
    p.write_text(json.dumps(d, indent=indent, ensure_ascii=False) + "\n", encoding="utf-8")


def instalar(versao="a"):
    rend, ok = _render()
    if not ok:
        print("QA com erro, nada instalado")
        return False
    entries, langs = {}, {}
    for r in rend:
        for old in (ASSETS / "sounds/fx").glob(f"{r.sound.name}_[0-9].ogg"):
            old.unlink()
        fs, entry = bank.files(r)
        for f, x in fs.items():
            bank.write_ogg(ASSETS / f, x)
        entries[r.sound.event] = entry
        for lg, kv in bank.lang_entries(r).items():
            langs.setdefault(lg, {}).update(kv)
    bank.merge_sounds_json(ASSETS / "sounds.json", entries)
    lang.merge(langs)
    for nome, (som, vol) in RASTRO.items():
        p = ASSETS / "fx" / f"melee_trail_{nome}.json"
        d = _json(p)
        _som(d, f"melee_trail_{nome}", som, vol, versao)
        _escreve(p, d, 1)
    for ident, (base, som, vol) in ACERTO.items():
        d = copy.deepcopy(_json(ASSETS / "fx" / f"{base}.json"))
        _som(d, ident, som, vol, versao)
        if ident != base:
            d["name"] = f"Corpo a corpo: {ident.removeprefix('melee_')}"
        _escreve(ASSETS / "fx" / f"{ident}.json", d, 1)
    for campo, troca in (("hit_fx", TROCA), ("heavy_hit_fx", TROCA_PESADO)):
        for fam, fx in troca.items():
            p = FAMILIAS / f"{fam}.json"
            s = p.read_text(encoding="utf-8")
            velho = json.loads(s)[campo]
            p.write_text(s.replace(f'"{campo}": "{velho}"', f'"{campo}": "oldstories:{fx}"', 1), encoding="utf-8")
    print(f"instalado: {len(entries)} sons, {len(RASTRO)} rastros, {len(ACERTO)} acertos")
    return True
