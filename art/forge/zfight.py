"""Z-fighting entre caixas (faces coplanares sobrepostas).

Duas caixas que dividem um plano (o topo de uma costela e o topo da peça que a continua, dois dedos que nascem do
mesmo ponto com a mesma espessura) brigam pelo buffer de profundidade e cintilam no jogo. A prévia da forja não
mostra, porque o rasterizador desempata sempre do mesmo jeito.

`find(m)` lista os pares de faces coplanares na geometria atual e `resolve_poses(m, poses)` dá a cada caixa em
conflito uma dilatação (`inflate`) diferente, olhando o repouso e qualquer pose dada (as animações): as faces passam
a ficar em planos separados, sem mexer no UV.

Cartas (espessura zero) entram como faces dos dois lados (o jogo desenha a carta sem culling, então ela briga com uma
face de caixa no mesmo plano, voltada para qualquer lado), mas nunca são dilatadas (virariam caixa): quem se move é a
caixa do par. Carta contra carta no mesmo plano não se resolve por dilatação e sobra para o script corrigir.

Desde a reforma do Campeão Caído (2026-12-05) o build roda isto em TODO mob (o campeão nunca tinha passado por aqui e
o jogador viu o z-fighting), e o que sobra é erro do qa.txt e impede o --install. A separação mínima (`tol`) foi
aumentada para valer de longe e com shader: 0,12 unidade emitida (com k=2, ~0,004 bloco).

Unidades: as de saída do `geo_json` (k vezes o px de modelo); `inflate` das caixas é em px de modelo.
"""
import hashlib
import json
from pathlib import Path

import numpy as np

from . import render as R

# Resultado do resolve_poses por (geometria sem inflate, poses, parâmetros): refazer só quando algo muda.
CACHE_DIR = Path(__file__).parent / "out" / "_cache"


def _faces(m, pose=None, geo=None, cards=False):
    """(cubo, normal, d do plano, 4 cantos, é_carta). Com cards=True as cartas entram com as duas normais."""
    geo = geo or R.Geo(m.geo_json())
    mats = R.bone_matrices(geo, pose or {})
    by_bone = {}
    for c in m.cubes:
        by_bone.setdefault(c.bone, []).append(c)
    out = []
    for name in geo.order:
        cubes = by_bone.get(name, [])
        for idx, gc in enumerate(geo.bones[name]["cubes"]):
            cube = cubes[idx]
            card = 0 in cube.size
            if card and not cards:
                continue
            cm = mats[name] @ R.tr(*gc["pivot"]) @ R.rot_zyx(gc["rot"]) @ R.tr(*(-gc["pivot"]))
            seen_plane = False
            for face, verts, uvs in R.cube_quads(gc, geo.tw, geo.th):
                hv = (np.c_[verts, np.ones(4)] @ cm.T)[:, :3]
                n = cm[:3, :3] @ np.array(R.NORMALS[face], float)
                nn = np.linalg.norm(n)
                if nn < 1e-9:
                    break                     # osso com escala zero (peça escondida nesta pose): não tem face
                n = n / nn
                if card:
                    # só a face que tem área (as outras são degeneradas), uma vez, com as duas normais
                    if seen_plane or np.linalg.norm(_cross(hv[1] - hv[0], hv[3] - hv[0])) < 1e-9:
                        continue
                    seen_plane = True
                    out.append((cube, n, float(n @ hv[0]), hv, True))
                    out.append((cube, -n, float(-n @ hv[0]), hv, True))
                    continue
                out.append((cube, n, float(n @ hv[0]), hv, False))
    return out


def _clip(subject, clip):
    """Sutherland-Hodgman em 2D (polígonos convexos; o clip é normalizado para anti-horário)."""
    def area2(p):
        return sum(p[i][0] * p[(i + 1) % len(p)][1] - p[(i + 1) % len(p)][0] * p[i][1] for i in range(len(p)))
    if area2(clip) < 0:
        clip = clip[::-1]
    out = list(subject)
    for i in range(len(clip)):
        a, b = clip[i], clip[(i + 1) % len(clip)]
        inp, out = out, []
        if not inp:
            break
        side = lambda p: (b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0])
        for j in range(len(inp)):
            p, q = inp[j], inp[(j + 1) % len(inp)]
            sp, sq = side(p), side(q)
            if sp >= 0:
                out.append(p)
            if (sp >= 0) != (sq >= 0):
                t = sp / (sp - sq)
                out.append((p[0] + t * (q[0] - p[0]), p[1] + t * (q[1] - p[1])))
    return out


def _grow(poly3, margin):
    """Retângulo 3D (4 cantos) alargado em `margin` em cada lado (a dilatação aumenta a face no próprio plano)."""
    if margin <= 0:
        return poly3
    c = poly3.mean(axis=0)
    a = poly3[1] - poly3[0]
    b = poly3[3] - poly3[0]
    la, lb = np.linalg.norm(a), np.linalg.norm(b)
    if la < 1e-9 or lb < 1e-9:
        return poly3
    a, b = a / la, b / lb
    out = []
    for p in poly3:
        d = p - c
        out.append(p + margin * (np.sign(d @ a) * a + np.sign(d @ b) * b))
    return np.array(out)


def _cross(a, b):
    """np.cross para dois vetores de 3 (o np.cross genérico é lento em chamadas pequenas; mesma conta)."""
    return np.array([a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]])


def _overlap(pa, pb, n, ma=0.0, mb=0.0):
    ref = np.array([1.0, 0, 0]) if abs(n[0]) < 0.9 else np.array([0, 1.0, 0])
    u = _cross(n, ref)
    u /= np.linalg.norm(u)
    v = _cross(n, u)
    pa, pb = _grow(pa, ma), _grow(pb, mb)
    A = [(float(p @ u), float(p @ v)) for p in pa]
    B = [(float(p @ u), float(p @ v)) for p in pb]
    poly = _clip(A, B)
    if len(poly) < 3:
        return 0.0
    return abs(sum(poly[i][0] * poly[(i + 1) % len(poly)][1] - poly[(i + 1) % len(poly)][0] * poly[i][1]
                   for i in range(len(poly)))) / 2


def find(m, tol=0.03, min_area=0.04, pose=None):
    """-> {(id_a, id_b): (cube_a, cube_b, área)} das faces coplanares, de mesma direção e sobrepostas, na geometria
    ATUAL (com os inflates que as caixas já têm). tol e min_area em unidades emitidas."""
    faces = _faces(m, pose)
    N = np.array([f[1] for f in faces])
    D = np.array([f[2] for f in faces])
    same = (N @ N.T > 0.9995) & (np.abs(D[:, None] - D[None, :]) < tol)
    same = np.triu(same, 1)
    pairs = {}
    for i, j in zip(*np.nonzero(same)):
        if faces[i][0] is faces[j][0]:
            continue
        area = _overlap(faces[i][3], faces[j][3], N[i])
        if area > min_area:
            key = (id(faces[i][0]), id(faces[j][0]))
            pairs[key] = (faces[i][0], faces[j][0], max(area, pairs.get(key, (0, 0, 0))[2]))
    return pairs


def sample_poses(m, per_anim=10):
    """Poses (rest + `per_anim` instantes de cada animação) para procurar conflitos que só aparecem em movimento
    (dedos paralelos depois de girar, uma peça passando rente a outra). Exporta as animações do modelo.
    Guarda em `m.zfight_groups` de qual animação veio cada pose (0 = repouso), para o resolve_poses medir a
    persistência dentro de uma mesma animação. `m.zfight_until` ({animação: segundos}) corta o fim de uma animação em que o
    corpo é esticado ou some por escala (a sombra arrancada): ali as faces se espremem e a malha toda seria dilatada à toa."""
    until = getattr(m, "zfight_until", {})
    anims = R.Animations.__new__(R.Animations)
    anims._keys = {}
    anims.anims = m.anim_json()["animations"]
    poses = [{}]
    groups = [0]
    m.zfight_group_names = ["repouso"]
    for g, name in enumerate(anims.names(), start=1):
        short = name.split(".")[-1]
        m.zfight_group_names.append(short)
        L = min(anims.length(short), until.get(short, 1e9))
        for i in range(per_anim + 1):
            poses.append(anims.pose(short, L * i / per_anim))
            groups.append(g)
    m.zfight_groups = groups
    return poses


def resolve_poses(m, poses, step=0.05, tol=0.12, min_area=0.04, reach=1.8, rounds=300, persist=3, cap=0.6,
                  groups=None):
    """Dá `inflate` diferente às caixas que dividem plano em QUALQUER das poses (repouso e animações), olhando a
    geometria dilatada de verdade:
    1) com inflate zero, calcula uma vez por pose todos os pares de faces de mesma direção a menos de `reach`
       (unidades emitidas) um do outro, que é o que uma dilatação razoável ainda consegue pôr no mesmo plano;
    2) a cada rodada, o plano de cada face sobe `k * inflate` e o retângulo cresce o mesmo no plano; todo par que cair
       a menos de `tol` com sobreposição conta como conflito (inclusive peças vizinhas que só se tocavam e passaram a
       se sobrepor);
    3) a menor caixa de cada par em conflito sobe um passo irregular (0,6 a 1,4 de `step`); repete até não sobrar.
    Só conta conflito PERSISTENTE (o par coincide em pelo menos `persist` poses): duas peças que giram uma em relação à
    outra cruzam o mesmo plano por um instante e nenhuma dilatação evita isso; piscar por um quadro não é z-fighting.
    `cap` limita a dilatação de cada caixa (px). Rápido porque só mexe em números.
    Cartas entram (ver o topo do módulo) e nunca são dilatadas.
    `groups` (de `sample_poses`, em `m.zfight_groups`): com ele, persistente = no repouso, ou em `persist` instantes
    da MESMA animação (pernas que se cruzam uma vez por passo, em animações diferentes, não somam). Faces voltadas
    para baixo no nível do chão (solas, y ~ 0) não contam: só se veem por baixo do chão.
    -> (pares em conflito na 1ª rodada, pares que sobraram). Os nomes dos que sobraram ficam em `m.zfight_left`
    e `m.zfight_done` vira True (o build não roda de novo)."""
    m.zfight_done = True
    for c in m.cubes:
        c.inflate = 0.0
    k = float(m.k)
    geo = R.Geo(m.geo_json())
    cache_key = _cache_key(m, geo, poses, (step, tol, min_area, reach, rounds, persist, cap, "cards4",
                                           tuple(groups) if groups else None))
    cached = _cache_load(cache_key)
    if cached is not None and len(cached["inflate"]) == len(m.cubes) and "pairs" in cached:
        for c, v in zip(m.cubes, cached["inflate"]):
            c.inflate = v
        m.zfight_left = cached["pairs"]
        return cached["first"], cached["left"]
    index = {id(c): i for i, c in enumerate(m.cubes)}
    is_card = np.array([0 in c.size for c in m.cubes])
    infl = np.zeros(len(m.cubes))
    vol = np.array([float(np.prod([max(s_, 0.25) for s_ in c.size])) for c in m.cubes])
    # Folga da caixa envolvente: o retângulo de cada face cresce até k * inflate por lado (inflate passa do cap em
    # no máximo um passo); pares cujas caixas não se tocam nem com essa folga nunca se sobrepõem.
    slack = 2.0 * k * (cap + 2 * step) * 1.5 + tol
    stores = []
    ground = 0.3 * k             # até 0,3 px do chão: a sola
    for pose in poses:
        faces = _faces(m, pose, geo, cards=True)
        faces = [f for f in faces if not (f[1][1] < -0.99 and f[3][:, 1].max() <= ground)]
        N = np.array([f[1] for f in faces])
        D = np.array([f[2] for f in faces])
        ci = np.array([index[id(f[0])] for f in faces])
        lo = np.array([f[3].min(axis=0) for f in faces])
        hi = np.array([f[3].max(axis=0) for f in faces])
        mask = (N @ N.T > 0.9995) & (np.abs(D[:, None] - D[None, :]) < reach) & (ci[:, None] != ci[None, :])
        ii, jj = np.nonzero(np.triu(mask, 1))
        near = np.all((hi[ii] + slack >= lo[jj]) & (hi[jj] + slack >= lo[ii]), axis=1)
        ii, jj = ii[near], jj[near]
        stores.append((faces, N, ii, jj, D[ii] - D[jj], ci[ii], ci[jj]))
    bump = (0.6, 1.0, 1.4, 0.8, 1.2)
    first = None
    left = 0
    for r in range(rounds):
        count = {}
        for pi, (faces, N, ii, jj, dD, ca, cb) in enumerate(stores):
            now = dD + k * (infl[ca] - infl[cb])
            seen = set()
            for t in np.nonzero(np.abs(now) < tol)[0]:
                a, b = ca[t], cb[t]
                key = (min(a, b), max(a, b))
                if key in seen:
                    continue
                area = _overlap(faces[ii[t]][3], faces[jj[t]][3], N[ii[t]], k * infl[a], k * infl[b])
                if area > min_area:
                    seen.add(key)
            g = groups[pi] if groups else 0
            for key in seen:
                per = count.setdefault(key, {})
                per[g] = per.get(g, 0) + (persist if groups and g == 0 else 1)
        bad = [key for key, per in count.items()
               if (max(per.values()) if groups else sum(per.values())) >= persist]
        if first is None:
            first = len(bad)
        left = len(bad)
        if not bad:
            break
        moved = False
        for a, b in bad:
            if is_card[a] and is_card[b]:
                continue                      # carta com carta: só o script resolve
            if is_card[a] or is_card[b]:
                box = b if is_card[a] else a  # a carta não dilata: a caixa sai do plano dela
                if infl[box] < cap:
                    infl[box] += step * bump[(r + box) % len(bump)]
                    moved = True
                continue
            small = a if vol[a] <= vol[b] else b
            if infl[small] < cap:
                infl[small] += step * bump[(r + small) % len(bump)]
                moved = True
            elif infl[a if small == b else b] < cap:
                other = a if small == b else b
                infl[other] += step * bump[(r + other) % len(bump)]
                moved = True
        if not moved:
            break
    for c, v in zip(m.cubes, infl):
        c.inflate = round(float(v), 4)
    gnames = getattr(m, "zfight_group_names", None) if groups else None

    def where(key):
        """Em qual animação o par persiste (a que mais conta): o que corrigir depende disso."""
        if not gnames:
            return ""
        per = count.get(key, {})
        g = max(per, key=per.get) if per else 0
        return f" ({gnames[g]})" if g < len(gnames) else ""
    names = sorted({f"{getattr(m.cubes[a], 'name', a)} | {getattr(m.cubes[b], 'name', b)}{where((a, b))}"
                    for a, b in (bad if left else [])})
    m.zfight_left = names
    _cache_save(cache_key, {"inflate": [c.inflate for c in m.cubes], "first": first or 0, "left": left,
                            "pairs": names})
    return first or 0, left


def _cache_key(m, geo, poses, params):
    h = hashlib.sha256()
    h.update(json.dumps(m.geo_json(), sort_keys=True).encode())
    for pose in poses:
        for bone in sorted(pose):
            h.update(bone.encode())
            h.update(np.round(np.asarray(pose[bone], float), 6).tobytes())
        h.update(b"|")
    h.update(repr(params).encode())
    return h.hexdigest()[:32]


def _cache_load(key):
    p = CACHE_DIR / f"zfight_{key}.json"
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def _cache_save(key, data):
    try:
        CACHE_DIR.mkdir(parents=True, exist_ok=True)
        (CACHE_DIR / f"zfight_{key}.json").write_text(json.dumps(data), encoding="utf-8")
    except OSError:
        pass
