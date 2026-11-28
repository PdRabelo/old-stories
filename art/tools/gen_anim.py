import json, math
r = lambda x: round(x, 3)
TAU = 2*math.pi
def series(T, N, fn):
    out = {}
    for k in range(N + 1):
        t = T * k / N
        for bone, ch in fn(t, T).items():
            out.setdefault(bone, {}).setdefault(round(t, 4), {}).update(ch)
    return {b: [dict(time=t, **v) for t, v in sorted(d.items())] for b, d in out.items()}

def idle(t, T):
    w = TAU * t / T
    d = {
        "body": {"position": [0, r(0.3 * (1 - math.cos(w)) / 2), 0], "rotation": [r(1.2 * math.sin(w)), 0, 0]},
        "head": {"rotation": [r(1.5 * math.sin(w - 0.8)), r(3 * math.sin(w)), 0]},
        "jaw": {"rotation": [r(-2 * (0.5 + 0.5 * math.sin(2 * w))), 0, 0]},
    }
    for i, a in enumerate([6, 8, 10, 12], 1):
        d[f"tail_{i}"] = {"rotation": [0, r(a * math.sin(w - 0.7 * i)), 0]}
    for i, p in enumerate([0, .2, .4, .6, .8], 1):
        d[f"growth_{i}"] = {"scale": r(1 + 0.12 * (0.5 - 0.5 * math.cos(TAU * (t / T - p))))}
    d["head_growth"] = {"scale": r(1 + 0.12 * (0.5 - 0.5 * math.cos(TAU * (t / T - 0.5))))}
    return d

def walk(t, T):
    w = TAU * t / T
    d = {
        "body": {"position": [0, r(0.4 * math.cos(2 * w)), 0], "rotation": [0, r(3 * math.sin(w)), r(1.5 * math.sin(w))]},
        "head": {"rotation": [r(-2.5 * math.cos(2 * w)), r(-4 * math.sin(w)), 0]},
        "jaw": {"rotation": [r(-2 - 1.5 * math.cos(2 * w)), 0, 0]},
    }
    legs = {"fr": (20, 0, 30), "bl": (26, 0, 25), "fl": (28, math.pi, 30), "br": (22, math.pi, 25)}
    for n, (A, ph, flex) in legs.items():
        th = w + ph
        d[f"leg_{n}"] = {"rotation": [r(A * math.sin(th)), 0, 0]}
        d[f"leg_{n}_lower"] = {"rotation": [r(-flex * max(0, math.cos(th))), 0, 0]}
    for i, a in enumerate([8, 11, 14, 16], 1):
        d[f"tail_{i}"] = {"rotation": [0, r(a * math.sin(w - 0.6 * i)), 0]}
    for i in range(1, 6):
        d[f"growth_{i}"] = {"rotation": [0, 0, r(5 * math.sin(2 * w + i * 0.8))]}
    return d

for name, fn, T, N in (("idle", idle, 3.0, 8), ("walk", walk, 1.0, 8)):
    json.dump(series(T, N, fn), open(f"anim_{name}.json", "w"), separators=(",", ":"))
    print(name, len(open(f"anim_{name}.json").read()), "bytes")
