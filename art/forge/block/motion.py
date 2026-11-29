"""Peça com partes móveis: um `shape` cujo corpo parado é o modelo do bloco e cujas partes giram numa charneira,
desenhadas no cliente pelo AnimatedPieceRenderer (caso: `forge_bellows`). Parada, fica aberta; o jogador aciona.

O arquivo da peça define:
    META["motion"] = dict(pivot=[x, y, z],          # charneira, em px de autoria
                          axis="x",                 # só X (a charneira atravessa a peça de lado a lado)
                          min=6.0, max=28.0,        # ângulos (graus; positivo levanta o lado +Z)
                          rest=28.0,                # pose parada: item, cartão, olho da mesa; é o max
                          blow_ticks=20, open_ticks=30,    # cada clique fecha em blow_ticks e reabre em open_ticks
                          sound=dict(id=..., volume=..., pitch=...),    # opcional: o som do sopro cheio
                          parts=[dict(name="top", frac=1.0), ...])   # fração do ângulo que cada parte gira
    model(m, face, variant)   o corpo parado
    part(m, name)             uma parte móvel desenhada FECHADA (plana, ângulo 0)

Segundo tipo, o GIRO A PEDAL (caso: `grindstone_wheel`): uma roda no eixo X com manivela, uma biela e um pedal em
charneira (mecanismo de quatro barras). Cada clique dá impulso; a roda perde força e para onde estiver.
    META["motion"] = dict(type="spin",
                          axle=[x, y, z],         # centro do eixo da roda, px de autoria
                          crank=1.5,              # do eixo ao pino da manivela
                          hinge=[x, y, z],        # charneira do pedal, atrás (+Z) do eixo
                          reach=5.6,              # da charneira ao pino de baixo da biela, no pedal
                          rod=6.5,                # comprimento da biela entre os pinos
                          rest=60.0,              # ângulo da roda no item, no cartão e no olho da mesa
                          kick=9.0, max_speed=24.0, drag=0.97, friction=0.08, stop=0.4,   # graus por tick
                          sound=dict(...),        # opcional: o som da pedalada
                          parts=[dict(name="wheel", follow="wheel"), dict(name="rod", follow="rod"),
                                 dict(name="pedal", follow="pedal")])
Ângulo da roda: 0 = pino no alto; positivo leva o topo para a frente (-Z), na direção de quem amola. Desenho das
partes: "wheel" no lugar, com o pino no alto; "rod" EM PÉ, com o pino de baixo em (x, axle.y - rod, axle.z) e o de
cima no eixo; "pedal" DEITADO (plano, na altura da charneira), estendido para -Z.

Limites: kind="shape", só face floor, sem variantes. A colisão é a caixa do conjunto em repouso e não se mexe.

Saídas: um modelo por parte (<nome>_part_<parte>), o campo "motion" em oldstories_blocks.json e o modelo do item
como composto do NeoForge (neoforge:composite), em que cada parte ganha a rotação de repouso pelo campo
"transform", que aceita qualquer ângulo (os elementos do formato vanilla só aceitam múltiplos de 22,5).

QA: o conjunto fechado não pode ter elemento solto nem faces laterais no mesmo plano (elas continuam no mesmo
plano em qualquer ângulo, porque o giro é em X); aviso se a peça aberta passar do teto do bloco.
"""
from __future__ import annotations

import math

import numpy as np
from PIL import Image

from forge import elements_render as ER
from forge import render as R

from . import node as N
from . import scene as S


def part_key(name):
    return f"part_{name}"


def _pivot_px(mo):
    from . import pieces as PC
    return [float(v + o) for v, o in zip(mo["pivot"], PC.OFFSET)]


def hinge(mo, deg):
    """Matriz (px do bloco) que gira uma parte `deg` graus na charneira, levantando o lado +Z."""
    px, py, pz = _pivot_px(mo)
    return R.tr(px, py, pz) @ R.rx(-math.radians(deg)) @ R.tr(-px, -py, -pz)


def is_spin(mo):
    return mo.get("type") == "spin"


def linkage(mo, theta):
    """(ângulo do pedal, ângulo da biela, pino de baixo (y, z)), em radianos e px de autoria, com a roda em `theta`
    graus. None se o mecanismo não fecha nesse ângulo."""
    _, ay, az = mo["axle"]
    _, hy, hz = mo["hinge"]
    t = math.radians(theta)
    cy, cz = ay + mo["crank"] * math.cos(t), az - mo["crank"] * math.sin(t)
    vy, vz = cy - hy, cz - hz
    d, rod = mo["reach"], mo["rod"]
    k = (vy * vy + vz * vz + d * d - rod * rod) / (2 * d)       # vy sen(f) - vz cos(f) = k
    amp = math.hypot(vy, vz)
    if abs(k) > amp:
        return None
    phi = math.asin(k / amp) - math.atan2(-vz, vy)
    by, bz = hy + d * math.sin(phi), hz - d * math.cos(phi)
    psi = math.atan2(-(cz - bz), cy - by)                       # da vertical para -Z
    return phi, psi, (by, bz)


def spin_matrix(mo, follow, theta):
    """Matriz (px do bloco) que leva a parte, do jeito que foi desenhada, à pose da roda em `theta` graus."""
    from . import pieces as PC
    ox, oy, oz = PC.OFFSET
    _, ay, az = mo["axle"]
    _, hy, hz = mo["hinge"]
    if follow == "wheel":
        return R.tr(ox, ay + oy, az + oz) @ R.rx(-math.radians(theta)) @ R.tr(-ox, -(ay + oy), -(az + oz))
    phi, psi, (by, bz) = linkage(mo, theta)
    if follow == "pedal":
        return R.tr(ox, hy + oy, hz + oz) @ R.rx(phi) @ R.tr(-ox, -(hy + oy), -(hz + oz))
    if follow == "rod":
        return R.tr(ox, by + oy, bz + oz) @ R.rx(-psi) @ R.tr(-ox, -(ay - mo["rod"] + oy), -(az + oz))
    raise SystemExit(f"motion spin: follow {follow!r} (wheel, rod, pedal)")


def blow_duration(mo, strength):
    return max(2.0, mo["blow_ticks"] * strength)


def angle_at(mo, tick, strength=1.0):
    """O ângulo `tick` ticks depois de um acionamento de força `strength` (a mesma curva do PieceMotion.angle)."""
    def ease(x):
        return 0.5 - 0.5 * math.cos(math.pi * x)

    lo, hi, blow = mo["min"], mo["max"], blow_duration(mo, strength)
    if tick < blow:
        return lo + (hi - lo) * strength * ease(1.0 - max(0.0, tick) / blow)
    return lo + (hi - lo) * ease(min(1.0, (tick - blow) / mo["open_ticks"]))


def _check_meta(name, meta):
    mo = meta["motion"]
    if meta["kind"] != "shape" or list(meta.get("faces", ["floor"])) != ["floor"] or int(meta.get("variants", 1)) > 1:
        raise SystemExit(f"{name}: motion só em shape de face floor, sem variantes")
    if is_spin(mo):
        bad = [t for t in range(0, 360, 3) if linkage(mo, t) is None]
        if bad:
            raise SystemExit(f"{name}: o mecanismo não fecha com a roda em {bad[:6]} graus (reveja crank, reach, rod)")
        if not (0 < mo["drag"] < 1) or mo["kick"] <= 0 or mo["max_speed"] < mo["kick"]:
            raise SystemExit(f"{name}: drag entre 0 e 1, kick positivo e max_speed >= kick")
        return mo
    if mo.get("axis", "x") != "x":
        raise SystemExit(f"{name}: motion só no eixo x")
    if mo["blow_ticks"] < 1 or mo["open_ticks"] < 1:
        raise SystemExit(f"{name}: blow_ticks e open_ticks têm que ser positivos")
    if mo["rest"] != mo["max"]:
        raise SystemExit(f"{name}: parada a peça fica toda aberta, então rest tem que ser igual a max")
    return mo


def _corners(el):
    lo, hi = el["from"], el["to"]
    return [np.array([(hi if i else lo)[0], (hi if j else lo)[1], (hi if k else lo)[2], 1.0])
            for i in (0, 1) for j in (0, 1) for k in (0, 1)]


def posed(info, deg):
    """[(modelo, textura, matriz)] das partes no ângulo `deg` (charneira: a abertura; giro: o ângulo da roda)."""
    mo = info["motion"]["meta"]
    if is_spin(mo):
        return [(p["model"], p["tex"], spin_matrix(mo, how, deg)) for p, how in info["motion"]["parts"]]
    return [(p["model"], p["tex"], hinge(mo, deg * frac)) for p, frac in info["motion"]["parts"]]


def put(sc, info, pos=(0, 0, 0), deg=None):
    """Põe na cena o modelo da peça e, se ela se mexe, as partes no ângulo `deg` (padrão: repouso)."""
    sc.model(info["model"], info["tex"], pos)
    if "motion" in info:
        a = info["motion"]["meta"]["rest"] if deg is None else deg
        for mj, tex, M in posed(info, a):
            sc.model(mj, tex, pos, M=M)
    return sc


def build(name, mod, models, export, new_model):
    """Constrói as partes, acrescenta-as a `models` (o install copia tudo o que está lá), marca o corpo
    (models["floor"]) com a pose e faz o QA do conjunto. -> (erros, avisos)."""
    from . import pieces as PC
    meta = mod.META
    mo = _check_meta(name, meta)
    body = models["floor"]
    errors, warnings, parts = [], [], []
    for p in mo["parts"]:
        mn = f"{name}_{part_key(p['name'])}"

        def draw(phase, mn=mn, pname=p["name"]):
            m = new_model(mn, int(meta.get("k", 1)), int(meta.get("texture", 64)))
            m.phase = phase
            mod.part(m, pname)
            return m

        info = export(mn, draw, meta, "shape", "floor")
        # sozinha a parte não toca o chão: o apoio se confere no conjunto, abaixo
        errors += [e for e in info["errors"] if "solto no ar" not in e]
        warnings += [w for w in info["warnings"] if "sai do bloco" not in w]
        models[part_key(p["name"])] = info
        parts.append((info, p["follow"] if is_spin(mo) else float(p["frac"])))

    # no giro, a biela só se prende pela conta do mecanismo (conferida em _check_meta): fica fora do apoio
    union = [dict(el, name=f"{i}:{el.get('name')}")
             for i, info in enumerate([body] + [p for p, how in parts if how != "rod"])
             for el in info["model"]["elements"]]
    for nm in PC.floating(union, PC._host("shape", "floor")):
        errors.append(f"{name}/{nm}: solto no ar no conjunto fechado")
    sides = [dict(e, faces={f: v for f, v in e["faces"].items() if f in ("east", "west")})
             for e in union if not e.get("rotation")]
    for pair in PC.coplanar(sides):
        errors.append(f"{name}: faces laterais coplanares entre partes {pair} (z-fighting ao girar)")

    body["motion"] = dict(meta=mo, parts=parts)
    poses = range(0, 360, 15) if is_spin(mo) else (mo["max"],)
    ys = [float((M @ c)[1]) for a in poses for mj, _, M in posed(body, a) for el in mj["elements"]
          if not el.get("rotation") for c in _corners(el)]
    top = max(ys)
    if is_spin(mo) and min(ys) < -0.25:
        warnings.append(f"{name}: girando, uma parte desce a {min(ys):.1f} px e atravessa o chão")
    if top > 16.0 + 1e-6:
        warnings.append(f"{name}: aberta, a peça chega a {top:.1f} px e atravessa o bloco de cima")

    # colisão e contorno: o corpo e as partes em repouso, numa caixa só
    pts = [c[:3] for el in body["model"]["elements"] for c in _corners(el)]
    pts += [(M @ c)[:3] for mj, _, M in posed(body, mo["rest"]) for el in mj["elements"] for c in _corners(el)]
    lo = np.clip(np.floor(np.min(pts, 0)), 0, 16)
    hi = np.clip(np.ceil(np.max(pts, 0)), 0, 16)
    body["boxes"] = [[int(v) for v in np.r_[lo, hi]]]
    return errors, warnings


def definition(name, meta):
    """O campo "motion" de oldstories_blocks.json (lido por block/PieceMotion.java e pelo olho da mesa)."""
    mo = meta["motion"]
    sound = {"sound": dict(mo["sound"])} if "sound" in mo else {}
    if is_spin(mo):
        from . import pieces as PC
        px = lambda v: [float(a + o) for a, o in zip(v, PC.OFFSET)]
        keys = ("crank", "reach", "rod", "rest", "kick", "max_speed", "drag", "friction", "stop")
        return dict(type="spin", axle=px(mo["axle"]), hinge=px(mo["hinge"]), **{k: mo[k] for k in keys}, **sound,
                    parts=[dict(model=f"oldstories:block/piece/{name}_{part_key(p['name'])}", follow=p["follow"])
                           for p in mo["parts"]])
    return dict(pivot=_pivot_px(mo), min=mo["min"], max=mo["max"], rest=mo["rest"],
                blow_ticks=int(mo["blow_ticks"]), open_ticks=int(mo["open_ticks"]), **sound,
                parts=[dict(model=f"oldstories:block/piece/{name}_{part_key(p['name'])}", frac=p["frac"])
                       for p in mo["parts"]])


def item_model(name, meta):
    """Item: corpo + partes na pose de repouso, num modelo composto."""
    mo = meta["motion"]
    if is_spin(mo):
        return _spin_item_model(name, mo)
    origin = [v / 16.0 for v in _pivot_px(mo)]
    children = {"body": {"parent": f"oldstories:block/piece/{name}_floor"}}
    for p in mo["parts"]:
        children[p["name"]] = {
            "parent": f"oldstories:block/piece/{name}_{part_key(p['name'])}",
            "transform": {"origin": origin, "rotation": {"x": round(-mo["rest"] * p["frac"], 4)}}}
    return {"parent": "minecraft:block/block", "loader": "neoforge:composite",
            "textures": {"particle": f"oldstories:block/piece/{name}_floor"}, "children": children}


def _spin_item_model(name, mo):
    """Cada parte na pose de repouso: um giro em X em volta da origem mais um deslocamento (a matriz é sempre
    isso, porque todo o movimento é no plano YZ)."""
    children = {"body": {"parent": f"oldstories:block/piece/{name}_floor"}}
    for p in mo["parts"]:
        M = spin_matrix(mo, p["follow"], mo["rest"])
        angle = math.degrees(math.atan2(M[2][1], M[1][1]))
        children[p["name"]] = {
            "parent": f"oldstories:block/piece/{name}_{part_key(p['name'])}",
            "transform": {"origin": [0, 0, 0], "rotation": {"x": round(angle, 4)},
                          "translation": [round(float(M[i][3]) / 16.0, 6) for i in range(3)]}}
    return {"parent": "minecraft:block/block", "loader": "neoforge:composite",
            "textures": {"particle": f"oldstories:block/piece/{name}_floor"}, "children": children}


def card_rows(built):
    """Linhas do cartão: fechado, meio e aberto, de lado e de três quartos."""
    info = built["models"]["floor"]
    mo = info["motion"]["meta"]
    if is_spin(mo):
        poses = tuple((f"roda a {a}", a) for a in (0, 90, 180, 270))
        views = ((90, 6, "de um lado"), (270, 6, "do outro"), (140, 25, "de três quartos"))
    else:
        poses = (("fechado", mo["min"]), ("meio", (mo["min"] + mo["max"]) / 2), ("aberto", mo["max"]))
        views = ((90, 6, "de lado"), (55, 25, "de três quartos"))
    rows = []
    for yaw, pitch, view in views:
        row = []
        for label, a in poses:
            sc = put(S.Scene(), info, deg=a)
            row.append(ER.label(sc.render_scale(240, yaw=yaw, pitch=pitch, size=(300, 270), center=(8, 7, 8)),
                                f"{view}, {label} ({a:g}°)"))
        rows.append(ER.hstack(row))
    return rows
