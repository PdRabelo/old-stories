"""Folha de revisão das animações de um mob: uma página HTML com um GIF por animação (duas vistas, o chão andando pela
raiz ou pela passada, a camada de fase por cima), a régua de escorregão do pé, aprovar/refazer com nota e o parecer
para copiar. É o que o usuário revisa antes de qualquer Java ou instalação (skill /forge, fase 4).

    python -m forge revisao <mob>                     (da pasta art/, depois do `build <mob>`)
    python -m forge revisao <mob> --todas             refaz todos os GIFs (sem isso, só os que mudaram)
    python -m forge revisao <mob> --anim walk,run     só essas
    python -m forge revisao <mob> --parecer <arquivo> grava o parecer colado pelo usuário (antes de mexer nas animações)

Lê o export em art/forge/out/<mob>/ (geo, animação, textura, mob.json) e, se houver, o roteiro da revisão em
art/forge/fichas/<mob>.revisao.json (grupos, notas, camada de fase e mobs companheiros; formato no README).
Grava art/forge/out/<mob>/revisao/: index.html, gif/<nome>.gif, cache.json e arquivos.json (a lista pronta para
publicar a página como artifact: [{"as", "path"}]).

O parecer fica em art/forge/fichas/<mob>.parecer.json com o hash de cada animação no momento da revisão: a página
mostra o veredito anterior e marca o que mudou desde então; aprovada e sem mudança já vem marcada.
"""
import hashlib
import json
import re
import sys
from datetime import date
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from . import joelho as J
from . import render as R

ART = Path(__file__).resolve().parents[1]
OUT = ART / "forge/out"
FICHAS = ART / "forge/fichas"
FOOT_WORDS = ("foot", "paw", "tarsus", "hoof")
VIEWS = [(90, 20), (40, 18)]                    # perfil e 3/4
VIEW_SIZE = (360, 330)
SLIP_WARN = 4.0                                 # model px: acima disso o número sai em vermelho
GAIT_DIRS = {"forward": (0, -1), "back": (0, 1), "right": (1, 0), "left": (-1, 0)}


class Subject:
    """Um mob exportado (o principal ou um companheiro) pronto para renderizar."""

    def __init__(self, mob_id, label=None):
        d = OUT / mob_id
        if not (d / f"{mob_id}.geo.json").exists():
            sys.exit(f"revisao: {d} não tem o export; rode `python -m forge build {mob_id}` antes")
        self.id, self.label, self.dir = mob_id, label, d
        self.geo = R.Geo(str(d / f"{mob_id}.geo.json"))
        self.anims = R.Animations(str(d / f"{mob_id}.animation.json"))
        self.tex = Image.open(d / f"{mob_id}.png")
        mp = d / f"{mob_id}.mob.json"
        self.mob = json.loads(mp.read_text(encoding="utf-8")) if mp.exists() else {}
        info = d / "forja_info.json"
        info = json.loads(info.read_text(encoding="utf-8")) if info.exists() else {}
        self.k = info.get("k", 2)
        bones = {b["name"] for b in json.loads((d / f"{mob_id}.geo.json").read_text(encoding="utf-8"))
                 ["minecraft:geometry"][0]["bones"]}
        self.feet = [f for f in info.get("feet") or sorted(b for b in bones if any(w in b.lower() for w in FOOT_WORDS))
                     if f in bones]
        self.knees = [c for c in info.get("knees") or [] if all(b in bones for b in c)]
        raw = json.loads((d / f"{mob_id}.animation.json").read_text(encoding="utf-8"))["animations"]
        self.raw = {k.split(".")[-1]: v for k, v in raw.items()}
        self.base_hash = _sha(*(p.read_bytes() for p in (d / f"{mob_id}.geo.json", d / f"{mob_id}.png")))

        # um bloco do jogo em unidades da geometria: o modelo é desenhado a render_scale (1/k vezes o render_mul)
        self.block = 16.0 / float(self.mob.get("model", {}).get("render_scale") or 1.0 / self.k)
        self.effects = False                          # "efeitos": true no roteiro

    def names(self):
        return list(self.raw)

    def fx(self, name):
        """Partículas do JSON, boneco-alvo, área de acerto e o avanço das investidas (mobfx), ou None."""
        if not self.effects:
            return None
        from .mobfx import MobFx
        f = MobFx(self.mob, name, length=self.anims.length(name), lag=2, units=self.block)
        return f if f.tl["bursts"] or f.tl["hits"] else None

    def key(self, name):
        return f"{self.label}:{name}" if self.label else name

    def has_loop(self, name):
        return bool(self.raw[name].get("loop"))

    def root(self, name):
        """-> (fn(t) -> (x, z) em unidades da geometria, 'raiz' | 'passada') ou (None, None)."""
        model = self.mob.get("model", {})
        rows = model.get("root_motion", {}).get(name)
        K = self.k
        if rows:
            ts = np.array([r[0] for r in rows], float)
            fw = np.array([r[1] for r in rows], float)
            rt = np.array([r[2] for r in rows], float)

            def f(t):
                tick = t * 20 + 2                       # 2 ticks de transição do controlador
                return (np.interp(tick, ts, rt) * 16 * K, -np.interp(tick, ts, fw) * 16 * K)
            return f, "raiz"
        for g in model.get("gaits", []):
            if g["anim"] == name:
                d = GAIT_DIRS[g.get("dir", "forward")]
                v = g["stride"] * self.block / g["cycle"]
                return (lambda t: (d[0] * v * t, d[1] * v * t)), "passada"
        return None, None

    def pose(self, name, overlay, t):
        pose = self.anims.pose(name, t)
        if overlay:
            L2 = self.anims.length(overlay)
            pose.update(self.anims.pose(overlay, t % L2 if self.has_loop(overlay) else min(t, L2)))
        return pose

    def anim_hash(self, name, overlay):
        model = self.mob.get("model", {})
        gait = [g for g in model.get("gaits", []) if g["anim"] == name]
        parts = [self.raw[name], self.raw.get(overlay), model.get("root_motion", {}).get(name), gait]
        if self.effects:
            from .mobfx import _bursts
            parts.append(_bursts(self.mob, name))
        return _sha(self.base_hash.encode(), json.dumps(parts, sort_keys=True).encode())[:16]


def _sha(*parts):
    h = hashlib.sha1()
    for p in parts:
        h.update(p)
    return h.hexdigest()


def frame_cams(subj, name, overlay):
    """Enquadra a animação inteira (todas as poses, a camada junto) em cada vista. -> [Camera]."""
    L = subj.anims.length(name)
    pts = np.concatenate([np.concatenate([P for P, *_ in R.build_triangles(subj.geo, subj.pose(name, overlay, L * i / 8))])
                          for i in range(9)])
    pts = pts[pts[:, 1] >= 0]                            # o que está embaixo do chão não aparece (clip_ground)
    pts = np.r_[pts, [[0, 0, 0]]]                        # o chão sob a entidade entra no quadro
    fx = subj.fx(name)
    if fx is not None and fx.has_target:                 # o boneco-alvo, perto; o mob é quem tem de ficar grande no quadro
        z = -min(fx.target0, 1.3) * subj.block
        pts = np.r_[pts, [[0, 0, z], [0, 1.2 * subj.block, z]]]
    cams = []
    for yaw, pitch in VIEWS:
        c = R.Camera(yaw, pitch, 1.0, (0, 0, 0), VIEW_SIZE)
        q = (pts - c.center) @ c.R.T
        w, h = np.ptp(q[:, 0]), np.ptp(q[:, 1])
        scale = 0.74 * min(VIEW_SIZE[0] / max(w, 1e-6), (VIEW_SIZE[1] - 16) / max(h, 1e-6))
        mid = np.array([(q[:, 0].max() + q[:, 0].min()) / 2, (q[:, 1].max() + q[:, 1].min()) / 2 + 8 / scale, 0])
        cams.append((yaw, pitch, scale, c.R.T @ mid))
    return cams


def render_gif(subj, name, overlay, root, path, scale_cap=None):
    L = subj.anims.length(name)
    n = max(2, int(round(L * 20)))
    cams = frame_cams(subj, name, overlay)
    if scale_cap:                                         # o corpo no mesmo tamanho em todas as animações
        cams = [(y, p, min(s, scale_cap[i]), c) for i, (y, p, s, c) in enumerate(cams)]
    frames = []
    fx = subj.fx(name)
    for i in range(n):
        t = L * i / n
        pose = subj.pose(name, overlay, t)
        under, over = fx.layers(t) if fx else (None, None)
        shift = None if root is None else root(t)
        if shift is None and fx and fx.tl["lunges"]:     # a investida empurra a entidade: o chão anda por baixo
            shift = (0.0, -fx.frame(t)["mob_z"] * subj.block)
        out = Image.new("RGB", (VIEW_SIZE[0] * len(cams), VIEW_SIZE[1]), (236, 233, 240))
        for j, (yaw, pitch, scale, center) in enumerate(cams):
            im = R.render(subj.geo, subj.tex, pose, R.Camera(yaw, pitch, scale, center, VIEW_SIZE), ssaa=1,
                          ground_shift=shift, clip_ground=True, under=under, over=over)
            out.paste(im, (VIEW_SIZE[0] * j, 0))
        ImageDraw.Draw(out).text((6, 4), f"{name}  {t:.2f}s" + (f"  (+{overlay})" if overlay else ""),
                                 fill=(40, 40, 50))
        frames.append(out)
    path.parent.mkdir(parents=True, exist_ok=True)
    frames[0].save(path, save_all=True, append_images=frames[1:], duration=50, loop=0)


def body_scale(subj):
    """Escala comum do corpo, por vista: a mediana do enquadramento das animações sem camada. O mob fica do mesmo
    tamanho de um GIF para outro; a que não cabe (um salto alto) usa a própria, menor."""
    s = np.array([[c[2] for c in frame_cams(subj, name, None)] for name in subj.names()])
    return list(np.median(s, axis=0))


def slip(subj, name, root, n_per_s=40):
    """Quanto cada pé escorrega NO MUNDO enquanto está apoiado (sola a até 0,3 px do chão), em model px: um ponto
    fixo da sola levado pelo osso do pé, mais o que a entidade anda. -> {pé: (total, pior por tick)}."""
    if not subj.feet:
        return {}
    K = subj.k
    L = subj.anims.length(name)
    n = max(4, int(L * n_per_s))
    rest_tris = R.build_triangles(subj.geo, {})
    rest_m = R.bone_matrices(subj.geo, {})
    ref = {}
    for f in subj.feet:
        pts = [P for P, uv, nn, b in rest_tris if b == f]
        if not pts:
            continue
        V = np.concatenate(pts)
        sole = V[V[:, 1] <= V[:, 1].min() + 0.3 * K].mean(0)
        ref[f] = np.linalg.inv(rest_m[f]) @ np.r_[sole, 1]
    prev, out = {}, {f: (0.0, 0.0) for f in ref}
    for i in range(n + 1):
        t = L * i / n
        pose = subj.anims.pose(name, t)
        mats = R.bone_matrices(subj.geo, pose)
        tris = R.build_triangles(subj.geo, pose)
        rx, rz = (0.0, 0.0) if root is None else root(t)
        for f in ref:
            low = min(P[:, 1].min() for P, uv, nn, b in tris if b == f)
            w = (mats[f] @ ref[f])[:3]
            w = np.array([w[0] + rx, w[2] + rz]) / K
            on = low / K <= 0.3
            if f in prev and on and prev[f][1]:
                d = float(np.hypot(*(w - prev[f][0])))
                tot, worst = out[f]
                out[f] = (tot + d, max(worst, d * n / L / 20.0))
            prev[f] = (w, on)
    return {f: (round(a, 1), round(b, 2)) for f, (a, b) in out.items()}


def auto_groups(subj):
    """Sem roteiro: marchas, golpes (ataques do JSON), transições de fase, o resto."""
    model = subj.mob.get("model", {})
    names = subj.names()
    gaits = [g["anim"] for g in model.get("gaits", [])]
    attacks = [a["anim"] for a in model.get("attacks", []) if a.get("anim")]
    phases = [p.get("transition_anim") for p in model.get("boss", {}).get("phases", [])]
    used, groups = set(), []
    for gid, title, pick in (("movimento", "Movimento", gaits), ("golpes", "Golpes", attacks),
                             ("fases", "Transições de fase", phases)):
        sel = [n for n in names if n in pick and n not in used]
        used |= set(sel)
        if sel:
            groups.append(dict(id=gid, titulo=title, texto="", anims=sel))
    rest = [n for n in names if n not in used]
    if rest:
        groups.append(dict(id="outras", titulo="Outras", texto="", anims=rest))
    return groups


def overlay_fn(spec):
    """camada: {"*": padrão, "<anim>": outra ou null (sem camada)}."""
    cam = spec.get("camada", {})
    return lambda name: cam[name] if name in cam else cam.get("*")


PARECER_RE = re.compile(r"^-\s*(\S+?):\s*(aprovada|REFAZER|sem marca)(?:\s*[—-]\s*(.*))?$")


def import_parecer(mob_id, text, hashes):
    """Texto colado da página -> fichas/<mob>.parecer.json, com o hash de cada animação AGORA (grave o parecer antes
    de mexer nas animações: o hash é o da versão que o usuário viu)."""
    rows = {}
    for line in text.splitlines():
        m = PARECER_RE.match(line.strip())
        if m:
            name, verdict, note = m.group(1), m.group(2), (m.group(3) or "").strip()
            rows[name] = dict(veredito={"aprovada": "ok", "REFAZER": "refazer"}.get(verdict, ""), nota=note,
                              hash=hashes.get(name))
            if name not in hashes:
                print(f"aviso: '{name}' do parecer não existe na revisão")
    if not rows:
        sys.exit("revisao --parecer: nenhuma linha '- nome: aprovada|REFAZER|sem marca — nota' no arquivo")
    p = FICHAS / f"{mob_id}.parecer.json"
    p.write_text(json.dumps(dict(data=date.today().isoformat(), animacoes=rows), ensure_ascii=False, indent=1),
                 encoding="utf-8")
    ok = sum(r["veredito"] == "ok" for r in rows.values())
    redo = [n for n, r in rows.items() if r["veredito"] == "refazer"]
    print(f"parecer gravado em {p.relative_to(ART.parent)}: {ok} aprovadas, {len(redo)} a refazer")
    for n in redo:
        print(f"  refazer {n}: {rows[n]['nota']}")


def main(argv):
    mob_id = argv[0]
    dest = OUT / mob_id / "revisao"
    cache_p = dest / "cache.json"
    cache = json.loads(cache_p.read_text(encoding="utf-8")) if cache_p.exists() else {}
    only = set(argv[argv.index("--anim") + 1].split(",")) if "--anim" in argv else None
    todas = "--todas" in argv
    sp = FICHAS / f"{mob_id}.revisao.json"
    spec = json.loads(sp.read_text(encoding="utf-8")) if sp.exists() else {}
    pp = FICHAS / f"{mob_id}.parecer.json"
    parecer = json.loads(pp.read_text(encoding="utf-8")).get("animacoes", {}) if pp.exists() else {}

    main_subj = Subject(mob_id)
    main_subj.effects = bool(spec.get("efeitos"))
    sections = []
    plan = []                                     # (subj, grupo, nome, camada, nota)
    groups = spec.get("grupos") or auto_groups(main_subj)
    listed = {n for g in groups for n in g["anims"]}
    missing = [n for n in main_subj.names() if n not in listed]
    if missing:
        groups = groups + [dict(id="outras", titulo="Fora do roteiro", texto="", anims=missing)]
    ov = overlay_fn(spec)
    for g in groups:
        sections.append(dict(id=g["id"], titulo=g["titulo"], texto=g.get("texto", ""), cards=[]))
        for n in g["anims"]:
            if n not in main_subj.raw:
                print(f"aviso: o roteiro cita '{n}', que não existe no export; ignorada")
                continue
            o = ov(n)
            plan.append((main_subj, sections[-1], n, o if o in main_subj.raw else None, spec.get("notas", {}).get(n, "")))
    for comp in spec.get("companheiros", []):
        cs = Subject(comp["id"], comp.get("rotulo", comp["id"]))
        sections.append(dict(id=comp.get("rotulo", comp["id"]), titulo=comp.get("titulo", comp["id"]),
                             texto=comp.get("texto", ""), cards=[]))
        for n in comp.get("anims") or cs.names():
            plan.append((cs, sections[-1], n, None, comp.get("notas", {}).get(n, "")))

    if "--parecer" in argv:
        hashes = {subj.key(n): subj.anim_hash(n, o) for subj, sec, n, o, note in plan}
        import_parecer(mob_id, Path(argv[argv.index("--parecer") + 1]).read_text(encoding="utf-8"), hashes)
        return
    scales = {}
    rendered = 0
    for subj, sec, n, o, note in plan:
        key = subj.key(n)
        h = subj.anim_hash(n, o)
        gif = dest / "gif" / (f"{subj.label}/" if subj.label else "") / f"{n}.gif"
        root, kind = subj.root(n)
        c = cache.get(key, {})
        stale = todas or c.get("hash") != h or not gif.exists()
        if stale and (only is None or key in only):
            if subj.id not in scales:
                scales[subj.id] = body_scale(subj)
            render_gif(subj, n, o, root, gif, scale_cap=None if o else scales[subj.id])
            c = dict(hash=h, slip=slip(subj, n, root), joelho=J.check(subj.geo, subj.anims, n, subj.knees))
            cache[key] = c
            rendered += 1
            print(f"gif {key}" + "".join(f"  {f} {a} px (pior {b})" for f, (a, b) in c["slip"].items()), flush=True)
        prev = parecer.get(key, {})
        sec["cards"].append(dict(
            nome=key, src=gif.relative_to(dest).as_posix(), dur=round(subj.anims.length(n), 2),
            loop=subj.has_loop(n), camada=o, chao={"raiz": "chão andando pela raiz", "passada":
                                                    "chão andando pela passada"}.get(kind, "chão parado"),
            nota=note, slip=c.get("slip", {}), joelho=c.get("joelho", {}), hash=c.get("hash", h),
            atual=c.get("hash") == h,
            antes=dict(veredito=prev.get("veredito", ""), nota=prev.get("nota", ""),
                       mudou=bool(prev) and prev.get("hash") != h) if prev else None))
    dest.mkdir(parents=True, exist_ok=True)
    cache_p.write_text(json.dumps(cache, indent=1), encoding="utf-8")
    title = spec.get("titulo") or main_subj.mob.get("name") or mob_id
    data = dict(mob=mob_id, titulo=title, intro=spec.get("intro", ""), secoes=sections, aviso=SLIP_WARN,
                data=date.today().isoformat())
    html = TEMPLATE.replace("__TITLE__", _esc(title)).replace(
        "__DATA__", json.dumps(data, ensure_ascii=False).replace("</", "<\\/"))
    (dest / "index.html").write_text(html, encoding="utf-8")
    if "--arquivo-unico" in argv:
        # um HTML só, com os GIFs embutidos (data URI): abre em qualquer lugar (celular), sem a pasta gif/
        import base64
        for sec in sections:
            for card in sec["cards"]:
                raw = (dest / card["src"]).read_bytes()
                card["src"] = "data:image/gif;base64," + base64.b64encode(raw).decode("ascii")
        one = TEMPLATE.replace("__TITLE__", _esc(title)).replace(
            "__DATA__", json.dumps(data, ensure_ascii=False).replace("</", "<\\/"))
        p1 = dest / f"{mob_id}_revisao.html"
        p1.write_text(one, encoding="utf-8")
        print(f"arquivo único: {p1} ({p1.stat().st_size / 1e6:.1f} MB)")
    files = [{"as": "index.html", "path": str(dest / "index.html")}]
    files += [{"as": card["src"], "path": str(dest / card["src"])} for sec in sections for card in sec["cards"]]
    (dest / "arquivos.json").write_text(json.dumps(files, indent=1), encoding="utf-8")
    stale = [c["nome"] for s in sections for c in s["cards"] if not c["atual"]]
    print(f"{rendered} GIFs renderizados; página: {dest / 'index.html'}")
    if stale:
        print("AVISO: GIF antigo (fora do --anim) para: " + ", ".join(stale))


def _esc(s):
    return str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


TEMPLATE = (Path(__file__).with_name("revisao_pagina.html")).read_text(encoding="utf-8")
