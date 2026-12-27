"""python -m forge <command> ...   (run from the art/ folder)

  build <mob>            builds art/forge/mobs/<mob>.py -> art/forge/out/<mob>/ (files + QA + previews)
  build <mob> --gif      also writes one GIF per animation
  build <mob> --install  copies geo/animation/texture (+ mob json) into the mod resources
  build <mob> --anim <name>   iterating on one animation: QA and previews only for it (qa_anim_<name>.txt);
                              the files are still all written (and installed with --install)
  build <mob> --no-previews   skips the PNG/GIF previews (QA and files only)
  check [<mob> ...]      validates the installed mob JSON against the Java codecs + boss rules (all mobs if none)
  revisao <mob> [--todas] [--anim a,b] [--parecer <arquivo>]
                         folha de revisão das animações (HTML + GIFs) em art/forge/out/<mob>/revisao/ (ver revisao.py)
  ref <geo> <anim> <png> renders previews of an existing GeckoLib model (e.g. the Blockbench reference)
  lab <comando> ...      laboratório de combate (docs/LAB_COMBATE.md): "lab conta [<mob> ...] [--abrir]" checa a
                         coerência dos golpes e escreve art/forge/out/lab/conta/index.html; "lab ficha <mob>"
"""
import importlib.util
import json
import math
import os
import shutil
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image

from . import authoring as AU
from . import render as R
from .core import PAL, TINTA, plain, srgb_to_oklab

ART = Path(__file__).resolve().parents[1]
REPO = ART.parent
ASSETS = REPO / "src/main/resources/assets/oldstories"
DATA = REPO / "src/main/resources/data/oldstories/oldstories"

# ---- identity QA thresholds (see docs/FORJA_MOBS_PLANO.md, decision 12, and FORJA_MOBS_V3.md 1.7).
# All of these are WARNINGS now; the only hard colour rule left is the reserved ramps (core.RESERVED),
# which is a build error.
FOOT_DIP = 0.3          # model px an animation may dip into the ground (same as the rest-pose tolerance)
MEAN_DE = 0.15          # max OKLab distance between the mob's mean colour (lighting removed) and the signature
VALUE_STD = 55.0        # max std of value over the lit render ("drizzle" meter)
SAT_RATIO = 0.6         # mean saturation >= this x mean saturation of the primary chain (warning only)
DOMINANT = 0.15         # a ramp is dominant at 16 px when it covers at least this share
ACCENT_MAX = 0.25       # share of painted texels the secondary nature (and accents) may cover
SKY = (255, 0, 255)     # no palette colour (nor any of its lit versions) has green 0
RAMP_TITLE = {plain(n): n.capitalize() for n in PAL.ramps}


def load_mob(name):
    p = ART / "forge/mobs" / f"{name}.py"
    spec = importlib.util.spec_from_file_location(f"forge.mobs.{name}", p)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    model = mod.build()
    model.lang_entries = getattr(mod, "lang_entries", None)   # falas e nomes que o próprio mob escreve
    return model


def min_y(geo, pose, with_bone=False):
    y, b = R.lowest_point(geo, pose)
    return (y, b) if with_bone else y


def _views(geo, tex, size=(240, 240), views=("front", "3/4 right", "right", "3/4 left", "left", "back")):
    """Renders the rest pose in the six contact views with no ground and a magenta sky, once with the
    texture and once with a white one (same alpha) to read the light. -> list of (lit, light, mask)."""
    white = Image.new("RGBA", tex.size, (255, 255, 255, 255))
    white.putalpha(tex.convert("RGBA").getchannel("A"))
    scale = min(R.fit_camera(geo, {}, *R.VIEWS[v], size)[0] for v in views)
    pts = np.concatenate([P for P, *_ in R.build_triangles(geo, {})])
    center = tuple((pts.max(0) + pts.min(0)) / 2)
    out = []
    for v in views:
        cam = R.Camera(*R.VIEWS[v], scale, center, size)
        lit = np.asarray(R.render(geo, tex, {}, cam, bg=SKY, ground=False, ssaa=1), float)
        light = np.asarray(R.render(geo, white, {}, cam, bg=SKY, ground=False, ssaa=1), float)
        mask = np.abs(lit - SKY).sum(2) > 0
        out.append((lit, light[..., 0] / 255.0, mask))
    return out


def _downsample(albedo, mask, height=16):
    """Box-downsamples the mob (cropped to its bounding box) to `height` px, weighting by coverage:
    what the eye gets at ~18 blocks. -> colours of the cells at least half covered."""
    ys, xs = np.nonzero(mask)
    a, m = albedo[ys.min():ys.max() + 1, xs.min():xs.max() + 1], mask[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    H, W = m.shape
    h = height
    w = max(1, round(W * h / H))
    out = []
    for j in range(h):
        for i in range(w):
            sl = (slice(j * H // h, max(j * H // h + 1, (j + 1) * H // h)),
                  slice(i * W // w, max(i * W // w + 1, (i + 1) * W // w)))
            cov = m[sl]
            if cov.mean() >= 0.5:
                out.append(a[sl][cov].mean(0))
    return np.array(out).reshape(-1, 3)


def identity_qa(model, geo, tex):
    """The nature has to read from the rendered mob, not from the keys used (GDD 9.1)."""
    if not model.natures:
        return ["identity: not checked (Model has no nature)"], 0
    prim, sec = model.natures[0], (model.natures[1] if len(model.natures) > 1 else None)
    sig_ramp = prim.ramps[0]
    anchors = [k for k in PAL.chain(sig_ramp) if k != TINTA]
    sig = srgb_to_oklab(np.array([PAL.rgb(k) for k in anchors], float)).mean(0)
    allowed = {"tinta"} | set(prim.ramps) | set(prim.accent) | (set(sec.ramps) | set(sec.accent) if sec else set())
    rep, fails, warns = [], 0, 0

    def check(ok, text, hard=True):
        """hard -> FAIL; soft -> warning (the mob's concept and the user decide). Since V3 every
        identity check is soft (the free colour mode made the drizzle/greying meters noisy guides)."""
        nonlocal fails, warns
        fails += hard and not ok
        warns += (not hard) and not ok
        rep.append(f"identity: {text} " + ("OK" if ok else "<- FAIL" if hard else "<- aviso"))

    views = _views(geo, tex)
    lit_px = np.concatenate([lit[m] for lit, light, m in views])
    alb_px = np.concatenate([(lit / np.maximum(light, 1e-3)[..., None])[m] for lit, light, m in views])
    alb_px = np.clip(alb_px, 0, 255)

    mean = alb_px.mean(0)
    de = float(np.linalg.norm(srgb_to_oklab(mean) - sig))
    check(de <= MEAN_DE, f"mean colour {tuple(int(x) for x in mean)} is dE {de:.3f} from the "
                         f"{RAMP_TITLE[sig_ramp]} signature (max {MEAN_DE})", hard=False)

    pal_keys = list(PAL.hex)
    pal_lab = srgb_to_oklab(np.array([PAL.rgb(k) for k in pal_keys], float))
    cells = np.concatenate([_downsample(lit / np.maximum(light, 1e-3)[..., None], m) for lit, light, m in views])
    near = np.argmin(np.linalg.norm(srgb_to_oklab(cells)[:, None] - pal_lab[None], axis=2), axis=1)
    share = {}
    for i in near:
        r = PAL.ramp_name[pal_keys[i]]
        share[r] = share.get(r, 0) + 1 / len(near)
    dom = sorted(((s, r) for r, s in share.items() if s >= DOMINANT), reverse=True)
    bad = [r for s, r in dom if r not in allowed]
    check(not bad, "dominant at 16 px: " + ", ".join(f"{RAMP_TITLE[r]} {s:.0%}" for s, r in dom)
          + (f" (outside the nature: {', '.join(RAMP_TITLE[r] for r in bad)})" if bad else ""), hard=False)

    std = float(lit_px.mean(1).std())
    check(std <= VALUE_STD, f"value std {std:.1f} (max {VALUE_STD:.0f}; above that it reads as drizzle)", hard=False)

    sat = float((alb_px.max(1) - alb_px.min(1)).mean())
    # floor from the SIGNATURE chain (palette data, not any existing mob): calibrate thresholds only on
    # known-good (palette, external reference) and known-bad (old Wendigo), never on the forge's own mobs.
    ch = np.array([PAL.rgb(k) for k in PAL.chain(sig_ramp)], float)
    floor = SAT_RATIO * float((ch.max(1) - ch.min(1)).mean())
    check(sat >= floor, f"saturation {sat:.1f} (min {floor:.1f} = {SAT_RATIO:.0%} of the {RAMP_TITLE[sig_ramp]} chain)",
          hard=False)

    capped = (set(sec.ramps) | set(sec.accent) if sec else set()) - set(prim.ramps) | set(prim.accent)
    total = sum(model.ramp_area.values()) or 1
    acc = sum(model.ramp_area.get(r, 0) for r in capped) / total
    if capped:
        check(acc <= ACCENT_MAX, f"accent area {acc:.0%} of the painted texels "
                                 f"({', '.join(RAMP_TITLE[r] for r in sorted(capped))}; max {ACCENT_MAX:.0%})",
              hard=False)
    verdict = f"FAIL ({fails})" if fails else "OK"
    rep.append(f"identity: {model.nature} -> {verdict}" + (f", {warns} aviso(s) para julgar na prévia" if warns else ""))
    return rep, fails


LIFT_MIN_PX = 1.0       # gait: a swing clearance under this (or under LIFT_MIN_FRAC of the height) drags
LIFT_MIN_FRAC = 0.04


def gait_qa(model, height):
    """Lines for the declared gaits (stride, lift, stance, the rate the game will use). Warnings only."""
    rows = getattr(model, "gait_rows", None)
    if not rows:
        return []
    rep = []
    for r in rows:
        feet = ", ".join(r["feet"]) if r["feet"] else "nenhum no chão"
        way = "" if r.get("dir", "forward") == "forward" else f" [{r['dir']}]"
        line = (f"gait {r['anim']}{way}: stride {r['stride']:.2f} blocos/ciclo ({r['source']}"
                + (f"; medida {r['measured']:.2f}" if r["source"] == "manual" and r["measured"] else "")
                + f"), ciclo {r['cycle']:.2f}s, pés: {feet}")
        if r["stance"] is not None:
            line += f", apoio {r['stance']:.0%}"
        if r["lift"] is not None:
            low = max(LIFT_MIN_PX, LIFT_MIN_FRAC * height)
            ok = r["lift"] >= low
            line += f", lift {r['lift']:.2f} px " + ("OK" if ok else
                     f"-> dispensado ({model.waive['gait_lift']})" if "gait_lift" in model.waive else
                     f"<- aviso pé arrastando (mín {low:.2f} px)")
        if r.get("enter") is not None:
            line += f", enter {r['enter']} exit {r['exit']} b/tick"
        rep.append(line)
    if model.mob_json:
        for st in model.gait_states(rows):
            rep.append(f"gait {st['label']}: {st['speed']:.2f} b/s -> {st['gait']} taxa {st['rate']:.2f} "
                       + ("OK" if st["ok"] else
                          f"-> dispensado ({model.waive['gait_rate']})" if "gait_rate" in model.waive else
                          "<- aviso falta marcha: anime mais rápido/lento ou crie outra marcha"))
    return rep


# Caixa de ataque vanilla (Mob.getAttackBoundingBox): a hitbox cresce sqrt(2,04) - 0,6 bloco na horizontal.
ATTACK_BOX_REACH = math.sqrt(2.04) - 0.6


def reach_qa(model):
    """Golpe sem investida que começa de mais longe do que acerta: o mob arma no ar e erra. O golpe alcança
    `ATTACK_BOX_REACH + reach` entre as bordas das hitboxes; `max_range` deve ficar dentro disso."""
    rep = []
    for atk in (model.mob_json or {}).get("model", {}).get("attacks", []):
        if atk.get("lunges") or not atk.get("hits"):         # raio e feixe não têm golpe corpo a corpo
            continue
        first = min(atk["hits"], key=lambda h: h.get("tick", 0))
        reach = ATTACK_BOX_REACH + first.get("reach", 0.6)
        path = (model.mob_json or {}).get("model", {}).get("root_motion", {}).get(atk.get("anim"), [])
        walked = max([row[1] for row in path if row[0] <= first.get("tick", 0)] or [0.0])
        reach += walked
        top = atk.get("max_range", 2.0)
        rep.append(f"reach {atk.get('anim')}: max_range {top:.2f} vs golpe {reach:.2f} blocos "
                   + (f"(anda {walked:.2f} até o primeiro impacto) " if walked else "")
                   + ("OK" if top <= reach else "<- aviso arma fora do alcance: baixe max_range ou aumente reach"))
    return rep


def weapon_reach_qa(model, geo, anims):
    """A caixa de acerto bate com a arma? No quadro do golpe (janela de 4 ticks, cobre o atraso da animação), mede
    o ponto do modelo mais longe do centro dentro do arco e compara com a borda da caixa (meia largura +
    ATTACK_BOX_REACH + reach), medida no eixo. Caixa bem maior que a arma = acerta de longe sem encostar; arma
    bem maior que a caixa = a lâmina passa pelo jogador e não acerta. A caixa é um quadrado: na diagonal vai
    até 1,41 vezes mais longe."""
    mj = model.mob_json or {}
    half = mj.get("model", {}).get("width", 0.6) / 2
    unit = 16.0 * model.k / getattr(model, "render_mul", 1.0)   # no jogo o modelo encolhe por render_mul
    rep = []
    for atk in mj.get("model", {}).get("attacks", []):
        name = atk.get("anim")
        if not name or name not in [n.split(".")[-1] for n in anims.names()]:
            continue
        for i, h in enumerate(atk.get("hits", [])):
            arc = h.get("arc", 180)
            box = half + ATTACK_BOX_REACH + h.get("reach", 0.6)
            far = 0.0
            for tk in range(h["tick"] - 3, h["tick"] + 2):
                pts = np.concatenate([P for P, *_ in R.build_triangles(geo, anims.pose(name, max(0, tk) / 20))])
                x, z = pts[:, 0] / unit, -pts[:, 2] / unit            # frente = -Z
                r = np.hypot(x, z)
                ang = np.degrees(np.abs(np.arctan2(x, z)))
                inside = ang <= arc / 2 + 1e-6
                if inside.any():
                    far = max(far, float(r[inside].max()))
            gap = box - far
            flag = ("OK" if abs(gap) <= 0.5 else
                    "<- aviso caixa maior que o golpe: acerta sem encostar. Olhe a pose antes (linha `mira`); se ela está certa, baixe reach" if gap > 0 else
                    "<- aviso golpe maior que a caixa: a arma passa sem acertar, aumente reach")
            rep.append(f"alcance {name}#{i}: modelo chega a {far:.2f} b, caixa a {box:.2f} b no eixo "
                       f"({box * 1.414:.2f} na diagonal) {flag}")
    return rep


def weapon_aim_qa(model, geo, anims):
    """A arma passa por quem está na frente, na hora em que o golpe acerta? O alcance sozinho não responde: a estocada e a varrida do Campeão tinham
    alcance, e uma apontava 31 graus para fora e a outra ainda estava acima do ombro (achado em 2026-12-26, depois de várias revisões no olho).
    A arma é o osso do rastro do golpe (`boss.moves.<golpe>.fx` com `anchor: bone`, o `offset` é a ponta). Mede, de 1,5 tick antes ao fim da janela
    do acerto, o menor ângulo entre a frente do mob e a metade de fora da lâmina, só onde ela está na altura de um corpo (0 a 1,9 bloco)."""
    mj = (model.mob_json or {}).get("model", {})
    unit = 16.0 * model.k / getattr(model, "render_mul", 1.0)
    names, rep = [n.split(".")[-1] for n in anims.names()], []
    for atk in mj.get("attacks", []):
        name = atk.get("anim")
        cues = [c for c in mj.get("boss", {}).get("moves", {}).get(name, {}).get("fx", []) if c.get("anchor") == "bone" and c.get("bone") in geo.bones and not c.get("tether")]
        late = mj.get("boss", {}).get("moves", {}).get(name, {}).get("echo", {}).get("hits", [])     # o Eco acerta pela marca no chão, não pela lâmina
        for i, h in enumerate(atk.get("hits", []) if name in names else ()):
            T = h["tick"]
            if i + 1 in late:
                continue
            mine = [c for c in cues if T - 6 <= c.get("tick", 0) <= T and np.linalg.norm(c.get("offset", (0, 0, 0))) > 8]
            if not mine:
                continue
            c = max(mine, key=lambda c: c.get("tick", 0))
            piv, off = geo.bones[c["bone"]]["pivot"], np.array(c["offset"], float) * (-1, 1, 1)
            best = None
            for tk in np.arange(T - 1.5, T + max(1, h.get("window", 1)) + 0.01, 0.125):
                M = R.bone_matrices(geo, anims.pose(name, min(max(0.0, tk - 2) / 20, anims.length(name) - 1e-4)))[c["bone"]]   # o jogo mistura 2 ticks na entrada
                for f in (0.55, 0.75, 1.0):
                    x, y, z = (M @ np.r_[piv + off * f, 1.0])[:3] / unit
                    if -0.1 <= y <= 1.9 and math.hypot(x, z) > 0.8:
                        a = math.degrees(math.atan2(x, -z))
                        if best is None or abs(a) < abs(best[0]):
                            best = (a, math.hypot(x, z), y, tk - T)
            why = getattr(model, "waive", {}).get(f"mira {name}")
            rep.append(f"mira {name}#{i} ({c['bone']}): " + (f"-> dispensado ({why})" if why else
                "a lâmina não passa na altura de um corpo <- aviso corrija a pose" if best is None else
                f"passa a {best[0]:.0f} graus da frente, a {best[1]:.1f} b, altura {best[2]:.1f}, {best[3]:+.1f} tick "
                + ("OK" if abs(best[0]) <= 15 else "<- aviso a arma não cruza a frente: quem está ali apanha de uma lâmina que não passou por ele; corrija a pose")))
    return rep


def _push(k, lift, no_chao=True):
    """Velocidade que o corpo do jogador recebe depois do golpe (2 ticks depois; ver lab.fisica.recebido): no servidor
    o hurt() dá knockback(0,4) e o applyPush chama knockback(k), que divide o anterior por 2; o fantasma do servidor
    anda um passo de atrito antes de mandar (conferido no jogo, docs/LAB_COMBATE.md F2)."""
    from .lab import fisica as LF
    h, _, vy = LF.recebido(LF.impacto(k, lift, "out", resistencia=LF.RESISTENCIA_REF), no_chao)
    return h, vy


def combo_qa(model):
    """Golpe de vários acertos: o 1º empurrão tira o jogador do 2º? Simula um jogador parado bem à frente, na
    metade e no fim do max_range, com a física do jogador (0,546 de atrito no chão, 0,91 no ar) e as investidas
    mira das do JSON. "X." = o 1º pegou e o 2º errou."""
    mj = model.mob_json or {}
    m = mj.get("model", {})
    half = m.get("width", 0.6) / 2
    rep = []
    for atk in m.get("attacks", []):
        hits = sorted(atk.get("hits", []), key=lambda h: h["tick"])
        if len(hits) < 2:
            continue
        row = []
        for frac in (0.5, 1.0):
            gap = max(0.3, atk.get("max_range", 2.0) * frac)
            z, y, vz, vy = half + 0.3 + gap, 0.0, 0.0, 0.0
            mz, mv = 0.0, 0.0
            lunges = {l["tick"]: l for l in atk.get("lunges", [])}
            got = []
            chega = {}                       # o empurrão chega ao corpo no movimento de 1 tick depois do acerto
            for tick in range(hits[-1]["tick"] + 1):
                if tick in lunges:
                    ln = lunges[tick]
                    f = ln.get("forward", 0.0)
                    if ln.get("aim"):
                        nxt = [h["tick"] for h in hits if h["tick"] > tick]
                        n = max(1, (min(nxt) if nxt else tick + 1) - tick)
                        f = min(f, max(0.0, z - mz - half - 0.3 - 0.2) / sum(0.546 ** i for i in range(n)))
                    mv = f
                for h in hits:
                    if h["tick"] != tick:
                        continue
                    mv *= 0.35
                    box = half + ATTACK_BOX_REACH + h.get("reach", 0.6) + 0.3
                    ok = abs(z - mz) < box and y < 3.0 and (h.get("arc", 180) >= 360 or z > mz)
                    got.append(ok)
                    if ok:
                        chega[tick + 1] = _push(h.get("knockback", 0.0), h.get("lift", 0.0), y <= 0)
                if tick in chega:
                    vz, vy = chega.pop(tick)
                z += vz; y += vy; mz += mv; mv *= 0.546
                if y <= 0:
                    y, vy = 0.0, 0.0
                    vz *= 0.546
                else:
                    vy = (vy - 0.08) * 0.98
                    vz *= 0.91
            row.append((gap, "".join("X" if g else "." for g in got)))
        bad = any(r.startswith("X.") for _, r in row)
        rep.append(f"combo {atk.get('anim')}: " + ", ".join(f"borda a {g:.1f} b -> {r}" for g, r in row) + " "
                   + ("<- aviso o empurrão do 1º acerto tira o jogador do seguinte: baixe o knockback do 1º "
                      "(0,05 segura) ou ponha uma investida mirada entre eles" if bad else "OK"))
    return rep


def qa(model, geo, anims, out, tex=None, only_anim=None):
    """only_anim: só a QA dessa animação (e da pose de repouso), em qa_anim_<nome>.txt; o qa.txt completo fica."""
    rep = []
    k = model.k
    lo, hi = model.bounds()
    rest_min = min_y(geo, {}) / k
    pts = np.concatenate([P for P, *_ in R.build_triangles(geo, {})])
    ext = (pts.max(0) - pts.min(0)) / k
    rep.append(f"cubes {len(model.cubes)}, bones {len(model.bones)}, texture {model.tex}x{model.tex_h} "
               f"(UV rows used {model._uv_rows}), k={k} ({k * k} texels per model px)")
    rep.append(f"rest pose: lowest point y={rest_min:.2f} px " + ("OK" if abs(rest_min) <= 0.3 else "<- feet not on the ground"))
    rep.append(f"size: {ext[0]:.0f} x {ext[1]:.0f} x {ext[2]:.0f} px (w x h x length) = "
               f"{ext[0]/16:.2f} x {ext[1]/16:.2f} x {ext[2]/16:.2f} blocks")
    for name in anims.names():
        short = name.split(".")[-1]
        if only_anim and short != only_anim:
            continue
        L = anims.length(short)
        n = max(2, int(L * 20))
        ys = [min_y(geo, anims.pose(short, L * i / n), True) for i in range(n + 1)]
        worst, wb = min(ys)
        at = L * ys.index((worst, wb)) / n
        worst /= k
        flag = "OK" if worst >= -FOOT_DIP else f"<- {wb} dips {-worst:.2f} px into the ground at {at:.2f}s"
        a = anims.anims[name]
        nkeys = sum(len(c) for b in a["bones"].values() for c in b.values() if isinstance(c, dict))
        rep.append(f"anim {short}: {L}s loop={a.get('loop', False)} bones={len(a['bones'])} keys={nkeys} lowest={worst:.2f} {flag}")
        if getattr(model, "knees", None):
            from . import joelho
            r = joelho.check(geo, anims, short, [c for c, lo, hi in model.knees.values()])
            if r:
                rep.append(f"knees {short}: <- aviso joelho invertido (perna de cachorro): {joelho.line(r)}")
    rep += gait_qa(model, ext[1])
    rep += reach_qa(model)
    left = getattr(model, "zfight_left", None)
    if left is not None:
        rep.append(f"zfight: {len(left)} pares de faces no mesmo plano sobraram "
                   + ("OK" if not left else "<- FAIL (pisca no jogo; não instala): " + "; ".join(left)))
    if not only_anim:
        rep += weapon_reach_qa(model, geo, anims)
        rep += weapon_aim_qa(model, geo, anims)
        rep += combo_qa(model)
    rep += [f"note: {n}" for n in model.notes]
    if only_anim:
        (out / f"qa_anim_{only_anim}.txt").write_text(chr(10).join(rep), encoding="utf-8")
        return rep
    if tex is not None:
        a = np.asarray(tex.convert("RGBA"))
        op = a[..., 3] > 0
        rep.append(f"colors: {len(np.unique(a[op][:, :3], axis=0))} distinct (mode {model.color}"
                   + (f", max_colors {model.max_colors}" if model.max_colors else "") + ")")
        rep += identity_qa(model, geo, tex)[0]
        rep += [f"authoring {line}" for line in AU.authoring_qa(model, geo, tex)[0]]
    (out / "qa.txt").write_text("\n".join(rep), encoding="utf-8")
    return rep


def previews(model, geo, tex, anims, out, gif=False, only_anim=None):
    if not only_anim:
        R.contact_sheet(geo, tex).save(out / "01_contact.png")
        AU.previews(model, geo, tex, out)
        big = tex.resize((tex.width * 8, tex.height * 8), Image.NEAREST)
        big.save(out / "02_texture_x8.png")
    jobs = []
    for name in anims.names():
        short = name.split(".")[-1]
        if only_anim and short != only_anim:
            continue
        L = anims.length(short)
        a = model.anims.get(short)
        n = 8
        times = sorted({round(L * i / n, 3) for i in range(n)} | {round(t, 3) for t in (a.cuts if a else []) if t < L})
        if len(times) > 12:
            times = [times[int(i * (len(times) - 1) / 11)] for i in range(12)]
        cam = {"view": (55, 14), "size": (300, 240), "scale": 5.5, "center": (0, 10, -3), **model.preview}
        # the camera is authored in model px; the exported geometry is k times bigger
        cam["scale"] = cam["scale"] / model.k
        cam["center"] = tuple(c * model.k for c in cam["center"])
        root = preview_root(model, short)
        jobs.append((geo, tex, {t: anims.pose(short, t) for t in times},
                     None if root is None else {t: root(t) for t in times}, short, times, cam, out / f"03_anim_{short}.png"))
        if gif:
            fx = None
            if model.mob_json:
                from .mobfx import MobFx
                fx = MobFx(model.mob_json, short, length=L, lag=getattr(model, "fx_lag", 0), units=16.0 * model.k)
                if not (fx.tl["bursts"] or fx.tl["hits"]):
                    fx = None
            R.anim_gif(geo, tex, anims, short, out / f"anim_{short}.gif", view=cam["view"], center=cam["center"],
                       scale=cam["scale"] * 1.1, size=(cam["size"][0] + 20, cam["size"][1] + 20), root=root, fx=fx)
    if len(jobs) < 4:
        for j in jobs:
            R.anim_sheet(j)
    else:                                                     # um chefe tem 30 animações: cada folha num processo
        with ProcessPoolExecutor(max(2, min(6, (os.cpu_count() or 4) // 2))) as pool:
            list(pool.map(R.anim_sheet, jobs))


def preview_root(model, short):
    """O chão das prévias anda como a entidade andaria: root motion da animação (set_root) ou, numa marcha, o
    passo medido (stride por ciclo, na direção dela). Um pé plantado fica parado no ladrilho; se escorrega, patina.
    -> fn(t) -> (x, z) em unidades da geometria, ou None (chão parado)."""
    from .core import GAIT_DIRS
    a = model.anims.get(short)
    k = model.k
    if a is not None and a.root is not None:
        return lambda t: (a.root_at(t)[0] * k, a.root_at(t)[2] * k)
    for r in getattr(model, "gait_rows", None) or []:
        if r["anim"] == short:
            d = GAIT_DIRS[r.get("dir", "forward")]
            v = r["stride"] * 16.0 / r["cycle"]           # model px por segundo
            return lambda t: (d[0] * v * t * k, d[2] * v * t * k)
    return None


def install(model, files):
    copies = [(files["geo"], ASSETS / "geo/entity" / f"{model.id}.geo.json"),
              (files["anim"], ASSETS / "animations/entity" / f"{model.id}.animation.json"),
              (files["tex"], ASSETS / "textures/entity" / f"{model.id}.png")]
    glow = files["tex"].with_name(f"{model.id}_glowmask.png")
    if glow.exists():
        copies.append((glow, ASSETS / "textures/entity" / f"{model.id}_glowmask.png"))
    stone = files["tex"].with_name(f"{model.id}_stone.png")
    if stone.exists():
        copies.append((stone, ASSETS / "textures/entity" / f"{model.id}_stone.png"))
    halo = files["tex"].with_name(f"{model.id}_halo.json")
    if halo.exists():
        copies.append((halo, ASSETS / "textures/entity" / f"{model.id}_halo.json"))
    for suffix, _ in getattr(model, "tex_variants", []):      # variantes de textura: png, brilho, pedra e halo de cada uma
        for tail in (".png", "_glowmask.png", "_stone.png", "_halo.json"):
            f = files["tex"].with_name(f"{model.id}_{suffix}{tail}")
            if f.exists():
                copies.append((f, ASSETS / "textures/entity" / f.name))
    mob = files["geo"].with_name(f"{model.id}.mob.json")
    if mob.exists():
        # o jogo recusa o mob inteiro se o JSON falha (carga estrita): confere antes, com os limites dos codecs Java
        from . import mobcheck
        rep = mobcheck.check(json.loads(mob.read_text(encoding="utf-8")), mobcheck.Report(), anim_path=files["anim"])
        mobcheck.print_report(model.id, rep)
        if rep.errors:
            sys.exit(f"{model.id}: nada instalado; corrija os erros acima (python -m forge check {model.id})")
        copies.append((mob, DATA / "mob" / f"{model.id}.json"))
    for src, dst in copies:
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src, dst)
        print("installed", dst.relative_to(REPO))


def main(argv):
    if not argv or argv[0] in ("-h", "--help"):
        print(__doc__)
        return
    cmd = argv[0]
    if cmd == "build":
        name = argv[1]
        only_anim = argv[argv.index("--anim") + 1] if "--anim" in argv else None
        model = load_mob(name)
        if only_anim and only_anim not in model.anims:
            sys.exit(f"--anim {only_anim}: animação não existe (tem: {', '.join(model.anims)})")
        out = ART / "forge/out" / name
        # z-fighting: todo mob passa pelo resolvedor (repouso + instantes de cada animação); o script pode ter chamado
        # antes com parâmetros próprios (as gárgulas). O que sobra é erro do qa.txt e impede o --install.
        if not getattr(model, "zfight_done", False):
            from . import zfight
            poses = zfight.sample_poses(model, per_anim=8)
            first, left = zfight.resolve_poses(model, poses, groups=model.zfight_groups)
            model.notes.append(f"z-fighting: {first} pares coplanares persistentes separados por inflate (automático "
                               f"do build); sobraram {left}")
        files = model.build(out)
        from .core import feet_of
        (out / "forja_info.json").write_text(json.dumps({"k": model.k, "feet": feet_of(model),
                                                         "knees": [c for c, lo, hi in model.knees.values()]}),
                                             encoding="utf-8")
        geo, tex, anims = R.Geo(files["geo"]), Image.open(files["tex"]), R.Animations(files["anim"])
        for line in qa(model, geo, anims, out, tex, only_anim):
            print(line)
        print("palette keys used:", "".join(sorted(files["used"])), "| glow mask:", files["glow"])
        if "--no-previews" not in argv:
            previews(model, geo, tex, anims, out, gif="--gif" in argv, only_anim=only_anim)
        if "--install" in argv:
            if getattr(model, "zfight_left", None):
                sys.exit(f"{model.id}: nada instalado; {len(model.zfight_left)} pares de z-fighting sobraram "
                         f"(veja a linha zfight do qa.txt e afaste as peças no script)")
            install(model, files)
            if model.lang_entries:
                from . import lang
                print("lang:", lang.merge(model.lang_entries()) or "sem chave nova")
        print("out:", out)
    elif cmd == "revisao":
        from . import revisao
        revisao.main(argv[1:])
    elif cmd == "check":
        from . import mobcheck
        sys.exit(mobcheck.main(argv[1:]))
    elif cmd == "lab":
        from .lab import cli as lab_cli
        sys.exit(lab_cli.main(argv[1:]))
    elif cmd == "ref":
        geo, anims, tex = R.Geo(argv[1]), R.Animations(argv[2]), Image.open(argv[3])
        out = ART / "forge/out/ref"
        out.mkdir(parents=True, exist_ok=True)
        R.contact_sheet(geo, tex).save(out / "01_contact.png")
        for name in anims.names():
            short = name.split(".")[-1]
            L = anims.length(short)
            ims = R.anim_frames(geo, tex, anims, short, [L * i / 8 for i in range(8)], view=(55, 14),
                                size=(300, 240), scale=5.5, center=(0, 10, -3))
            R.sheet(ims, 4).save(out / f"03_anim_{short}.png")
            if "--gif" in argv:
                R.anim_gif(geo, tex, anims, short, out / f"anim_{short}.gif", view=(55, 14), scale=6, size=(320, 260))
        print("out:", out)
    else:
        print(__doc__)


main(sys.argv[1:])
