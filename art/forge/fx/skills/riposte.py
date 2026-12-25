"""Revide (`riposte`), passiva do Guerreiro (ficha em `art/forge/fichas/guerreiro_lote.md`): cada golpe bloqueado acende um rebite do
escudo; o próximo Golpe de Escudo solta todos.

Só brasa e ar quente: sem dourado, sem coluna de luz, sem língua de fogo. Frente = +X.
- `riposte_charge_1`, `_2`, `_3` (**presos a um ponto do escudo**, `RIVETS`; laço enquanto a carga existe, o servidor solta): a cabeça do
  rebite em brasa. O estalo e as faíscas são só do acender.
- `riposte_spend_1`, `_2` (no peito do Guerreiro, tick `hit` do Golpe de Escudo, com 1 ou 2 cargas): sopro de brasa, maior com 2.
- `riposte_flash` (nos pés, já com o passo, no mesmo tick, com 3 cargas): o leque baixo de 60° × 5.
Sem animação nova: é a do `shield_bash`. Prévia: `python -m forge.melee.skills.riposte`.
"""
from __future__ import annotations

import numpy as np
from PIL import Image

from forge.fx.v2 import Fx, cone, disc, ring, smooth, sphere
from forge.sound import Sound

from .crushing_blow import PUFF
from .shield_bash import CONST as BASH, FAISCA, _reach, _vanilla, chip_frames

CONST = {
    "charges": 3, "last": [200, 200, 400, 400, 400], "bonus": [20, 25, 30, 35, 40], "flash": [50, 60, 75, 85, 100],
    "arc": 60, "range": 5.0, "stun5": 10, "hit": BASH["hit"], "step": BASH["step"],
}
#: (x, y) de cada rebite no `ford_shield` e no `ford_shield_raised`, em pixels do arquivo do modelo (o escudo é centrado em 0, 0). Em fila
#: no alto da tábua de cima: com o escudo abaixado, em primeira pessoa, y = 8 já está na beira de baixo da tela e x > 1,5 sai pela
#: esquerda; e em triângulo os três viram um rosto. Os mesmos números estão em `assets/oldstories/shield_points/`.
#: O rebite atravessa a tábua, então acende nas duas faces: `FACES` = o z da cabeça (frente) e o da ponta batida (costas, a que o dono vê).
RIVETS = [(-4.1, 9.3), (-1.6, 9.9), (0.9, 9.3)]
FACES = (2.2, -0.35)
EMBER = [[0, "#ffdba6"], [0.3, "#ff9d48"], [0.75, "#e8632a"], [1, "#7a2412"]]
#: soltas no ar: mistura normal e acesas (`bright`). Somadas, pegam o verde da grama e viram dourado, que é do Paladino.
BRASAS = {**FAISCA, "color": [[0, "#fff0e4"], [0.1, "#ff8a4c"], [0.45, "#ee4c1e"], [1, "#6e1a0c"]], "gravity": 0.012}


def fx():
    return [*(charge(i) for i in range(1, 4)), spend(1), spend(2), flash()]


def charge(i):
    #  o sorteio das três é o mesmo; o ritmo, não: pulsando juntas elas viram pisca-pisca
    volta = (34, 42, 38)[i - 1]
    f = Fx(f"riposte_charge_{i}", name=f"Revide: carga {i}", radius=0.3, length=volta + 8, sustain=(6, volta), hold=volta)
    brasa = dict(texture="oldstories:riposte_ember", essential=True, depth=True)
    f.light("acende", at=(0, 5), size=smooth([[0, 0.4], [0.3, 0.8], [1, 0.32]]), color=[[0, "#fff4de"], [1, "#ffb469"]],
            alpha=smooth([[0, 1], [1, 0.95]]), **brasa)
    f.light("brasa", at=(6, volta - 1), size=smooth([[0, 0.32], [0.45, 0.28], [0.7, 0.34], [1, 0.32]]), color="#ffb469",
            alpha=smooth([[0, 0.95], [0.4, 0.8], [0.72, 1], [1, 0.95]]), **brasa)
    f.light("apaga", at=(volta, volta + 7), size=smooth([[0, 0.32], [1, 0.16]]), color=[[0, "#ffb469"], [1, "#b03a1a"]],
            alpha=smooth([[0, 0.95], [1, 0]]), **brasa)
    f.particle("faiscas", at=0, burst=9, essential=True, shape=cone(65, 0.02), life=(5, 9), dir="away", speed=(0.05, 0.12), spread=0.02,
               **{**BRASAS, "gravity": 0.03, "drag": 0.86, "size": [[0, 0.05], [1, 0.02]]})
    f.sound("som_carga", at=0, sound=f"oldstories:fx.riposte_charge_{i}", volume=0.9, pitch_var=0.02, source="player")
    return f


def _na_tela(f, forca, ticks):
    """Quem solta o golpe sente: a beira da tela esquenta. Em primeira pessoa o escudo tapa o chão, e é isto que diz que saiu carregado."""
    f.screen("calor", at=(0, ticks), own_only=True, flash=forca > 0.4, color="#ff5a1e", vignette=1.0, texture="oldstories:screen_vignette",
             alpha=smooth([[0, forca], [0.3, forca * 0.8], [1, 0]]))


def spend(n):
    """1 ou 2 cargas, no peito: o golpe comum já é ar branco e faísca, então aqui a massa é brasa, na altura dos olhos, e dobra por carga."""
    r = (2.6, 3.5)[n - 1]
    f = Fx(f"riposte_spend_{n}", name=f"Revide: gasta {n}", radius=r, length=12)
    f.mesh("sopro", at=(0, 4 + n), form="cylinder", segments=48, rings=5, essential=True, radius=[[0, 0.3], [0.7, 0.95], [1, 1.0]],
           height=smooth([[0, 0.55 + 0.3 * n], [1, 0.3]]), offset=(0, -0.55, 0), texture="oldstories:riposte_wave", blend="emissive",
           color=[[0, "#fff0e4"], [0.2, "#ff7a3e"], [0.6, "#ee4e20"], [1, "#a82c10"]],
           alpha=smooth([[0, 0.35 + 0.2 * n], [0.5, 0.3 + 0.2 * n], [1, 0]]), fade=(0.0, 0.55))
    v = _reach(r - 0.5, 0.82)
    f.particle("brasas", at=0, burst=(32, 64)[n - 1], essential=True, shape=ring(0.7, arc=(50, 74)[n - 1]), offset=(0, 0.1, 0), life=(7, 13),
               dir="out", speed=(v * 0.35, v), spread=0.05, **{**BRASAS, "drag": 0.82, "size": [[0, 0.08 + 0.02 * n], [1, 0.03]]})
    f.light("estouro", at=(0, 2), offset=(1.3, 0.1, 0), size=[[0, 0.9 + 0.7 * n], [1, 0.5]], color=[[0, "#ffd2a4"], [1, "#e8481c"]],
            alpha=[[0, 0.3 + 0.2 * n], [1, 0]])
    _na_tela(f, (0.22, 0.38)[n - 1], 4 + n)
    f.camera_shake("tremor", at=(0, 4), intensity=[[0, 1.0 + 0.7 * n], [1, 0]], range=(2, 7), freq=9, roll=0.4)
    f.sound("som_sopro", at=0, sound="oldstories:fx.riposte_flash", volume=(0.6, 0.85)[n - 1], pitch=(1.25, 1.1)[n - 1], pitch_var=0.04,
            source="player")
    _vanilla(f, "som_brasa", 0, "item.firecharge.use", (0.2, 0.35)[n - 1], (0.95, 0.8)[n - 1])
    return f


def flash():
    r, arc = CONST["range"], CONST["arc"]
    f = Fx("riposte_flash", name="Revide: clarão", radius=r, length=46)
    #  o sopro: uma parede baixa de ar em brasa que corre até a borda exata do cone
    f.mesh("sopro", at=(0, 6), form="cylinder", segments=48, rings=5, essential=True, radius=[[0, 0.16], [0.7, 0.93], [1, 1.0]],
           height=smooth([[0, 1.9], [0.6, 1.7], [1, 0.7]]), offset=(0, 0.05, 0), texture="oldstories:riposte_wave", blend="emissive",
           color=[[0, "#fff0e4"], [0.17, "#ff7a3e"], [0.5, "#ee4e20"], [1, "#a82c10"]], alpha=smooth([[0, 0.6], [0.3, 0.9], [0.6, 0.75], [1, 0]]), fade=(0.0, 0.55))
    #  o chão acende na passagem e esfria; é ele que mostra a área
    f.decal("chao", at=(0, 8), essential=True, search=3, lift=0.02, subdiv=2, radius=smooth([[0, 0.25], [0.35, 1.0], [1, 1.0]]),
            edge={"noise": 0.0, "soft": 0.02},
            passes=[{"texture": "oldstories:riposte_ground", "map": "forward", "tile": 1.0,
                     "color": [[0, "#ff7038"], [0.4, "#e8481c"], [1, "#6a1a0c"]], "alpha": smooth([[0, 0.95], [0.5, 0.8], [1, 0]])},
                    #  um pouco de luz por cima, quase só vermelho: de noite o passe de baixo escurece com o lugar
                    {"texture": "oldstories:riposte_ground_glow", "map": "forward", "tile": 1.0, "blend": "additive",
                     "color": "#ff2a08", "alpha": smooth([[0, 0.4], [0.5, 0.3], [1, 0]])}])
    for nome, y, k, n in (("brasas", 0.35, 1.0, 74), ("brasas_altas", 1.35, 0.95, 80)):
        v = _reach((r - 0.8) * k, 0.8)
        f.particle(nome, at=0, burst=n, essential=True, shape=ring(0.7, arc=arc - 4), offset=(0, y, 0), life=(7, 13), dir="out",
                   speed=(v * 0.3, v), spread=0.03, **{**BRASAS, "drag": 0.8, "size": [[0, 0.11], [1, 0.03]]})
    v = _reach(r - 1.0, 0.78)
    f.particle("poeira", at=1, burst=26, shape=ring(0.8, arc=arc - 6), offset=(0, 0.12, 0), life=(9, 15), dir="out", speed=(v * 0.5, v * 0.95),
               drag=0.78, size=[[0, 0.16], [1, 0.5]], **PUFF)
    f.camera_shake("tremor", at=(0, 5), intensity=[[0, 3.2], [1, 0]], range=(3, 9), freq=8, roll=0.5)
    f.light("estouro", at=(0, 3), offset=(1.5, 1.25, 0), size=[[0, 3.4], [1, 1.2]], color=[[0, "#ffdcb4"], [1, "#e8481c"]], alpha=[[0, 0.9], [1, 0]])
    _na_tela(f, 0.65, 9)
    #  o chão fica tostado: some devagar, sem luz
    f.decal("tostado", at=(5, 44), search=3, lift=0.015, subdiv=2, radius=1.0, edge={"noise": 0.0, "soft": 0.02},
            passes=[{"texture": "oldstories:riposte_ground", "map": "forward", "tile": 1.0, "color": "#1c100a",
                     "alpha": smooth([[0, 0], [0.12, 0.6], [0.6, 0.5], [1, 0]])}])
    f.sound("som_sopro", at=0, sound="oldstories:fx.riposte_flash", volume=1.0, pitch_var=0.04, source="player")
    _vanilla(f, "som_brasa", 0, "item.firecharge.use", 0.55, 0.65)
    _vanilla(f, "som_peso", 0, "item.mace.smash_ground", 0.6, 0.8)
    return f


def skill():
    from . import _warrior_skills as w
    return w.riposte(CONST)


def sounds():
    k = {"gain_db": -6.0}
    return [
        *(Sound(f"riposte_charge_{i}", "shield", kind="ember", weight=w, variants=3, subtitle=("Rebite acende", "Rivet glows"), **k)
          for i, w in ((1, 1.0), (2, 1.35), (3, 1.85))),
        Sound("riposte_flash", "shield", kind="flash", variants=4, subtitle=("Escudo solta o calor", "Shield releases its heat"),
              gain_db=-4.0),
    ]


# ================================================================================================== texturas


def ember_texture(s=16):
    """A cabeça do rebite em brasa: disco pequeno de borda firme (12% do lado de raio) e um lume curto em volta. Somada: preto = nada."""
    y, x = (np.mgrid[0:s, 0:s] + 0.5) / s * 2 - 1
    d = np.hypot(x, y)
    cab = np.clip((0.4 - d) / 0.08, 0, 1)
    quente = np.clip(1 - np.hypot(x + 0.08, y + 0.1) / 0.3, 0, 1)
    lume = np.clip(1 - d, 0, 1) ** 2.4 * 0.5
    rgb = lume[..., None] * (255, 92, 24) + cab[..., None] * (150, 88, 34) + (cab * quente)[..., None] * (60, 110, 130)
    return Image.fromarray(np.dstack([np.clip(rgb, 0, 255), np.full((s, s), 255.0)]).round().astype(np.uint8), "RGBA")


def wave_texture(seed=8):
    """Brasa soprada: riscos deitados, cheios embaixo e rasgados em cima, só nos 60° da frente (u = 0 é a frente)."""
    rng, w, h, half = np.random.default_rng(seed), 384, 20, CONST["arc"] / 720
    a = np.zeros((h, w))
    for _ in range(90):
        y = h - 1 - min(h - 1, int(rng.exponential(5.5)))
        c, L = rng.uniform(-half, half) * w, rng.uniform(4, 15)
        for x in range(int(c - L / 2), int(c + L / 2) + 1):
            if abs(x + 0.5) <= half * w:
                a[y, x % w] = max(a[y, x % w], 0.3 + 0.7 * (1 - abs(x - c) / (L / 2 + 1)))
    u = (np.arange(w) + 0.5) / w
    dentro = np.abs(np.where(u > 0.5, u - 1, u)) < half
    a = np.maximum(a, dentro * np.linspace(0.02, 0.3, h)[:, None])
    a *= np.clip((half - np.abs(np.where(u > 0.5, u - 1, u))) * w / 7, 0.12, 1)       # as pontas se desfazem, sem quina de vidro
    return Image.fromarray(np.dstack([np.full((h, w, 3), 255.0), a * 255]).round().astype(np.uint8), "RGBA")


def ground_texture(s=160, seed=5, soma=False):
    """O leque de 60° no chão, de borda exata: brasa em manchas quebradas, sem riscos compridos (em faixas lia como tábua), e a beira
    mais cheia. `soma`: a mesma, preta onde é vazia."""
    rng = np.random.default_rng(seed)
    v, u = (np.mgrid[0:s, 0:s] + 0.5) / s * 2 - 1
    d, ang = np.hypot(u, v), np.degrees(np.arctan2(v, u))
    half = CONST["arc"] / 2
    dentro = (np.abs(ang) <= half) & (d <= 0.98) & (d > 0.14)
    m = np.zeros((s, s))
    for passo, peso in ((20, 0.5), (8, 0.3), (4, 0.2)):                   # ruído liso em três tamanhos
        g = Image.fromarray((rng.random((s // passo + 2,) * 2) * 255).astype(np.uint8)).resize((s, s), Image.BICUBIC)
        m += np.asarray(g, float) / 255 * peso
    m = np.clip((m - 0.38) / 0.24, 0, 1)
    beira = np.clip(1 - (half - np.abs(ang)) * d / 2.0, 0, 1) * 0.6 + np.clip(1 - (0.98 - d) / 0.06, 0, 1) * 0.8
    a = np.round(np.clip(0.24 + m * 0.6 + beira * rng.uniform(0.4, 1.0, (s, s)), 0, 1) * 6) / 6 * dentro
    tom = np.clip(0.62 + 0.38 * m + rng.uniform(-0.08, 0.05, (s, s)), 0, 1)
    if soma:
        return Image.fromarray(np.dstack([a * tom * 255] * 3 + [np.full((s, s), 255.0)]).round().astype(np.uint8), "RGBA")
    return Image.fromarray(np.dstack([tom * 255] * 3 + [a * 255]).round().astype(np.uint8), "RGBA")


def textures():
    return {"hot_chip": chip_frames()}


def world_textures():
    return {"fx/riposte_ember": ember_texture(), "fx/riposte_wave": wave_texture(), "fx/riposte_ground": ground_texture(), "fx/riposte_ground_glow": ground_texture(soma=True)}


_G = "#7d6a48"
_R = {"yaw": 24, "pitch": 10, "ppb": 300, "center": (0, 0, 0)}
PREVIEW = {
    **{f"riposte_charge_{i}": {"seed": 5, "ground": _G, "view": _R} for i in (1, 2, 3)},
    **{f"riposte_spend_{n}": {"seed": 5, "ground": _G, "view": {"yaw": 24, "pitch": 20, "ppb": 70, "center": (1.2, 0.2, 0)}} for n in (1, 2)},
    "riposte_flash": {"seed": 5, "ground": _G, "view": {"yaw": 24, "pitch": 30, "ppb": 56, "center": (2.4, 0.4, 0)}},
}
