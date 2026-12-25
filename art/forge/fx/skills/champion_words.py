"""O que o Campeão diz e o que a sombra apaga (R7 de docs/CAMPEAO_REFORMA.md): o som das duas vozes e o Esquecimento no corpo e na
tela.

- **Falas** (só som, `sounds()`): a dele é a respiração antes da palavra; a da entidade, gente cochichando ao contrário. O texto é do
  Java (`client/render/BossSpeech.java`), que toca um destes por fala (`boss.lines[].sound`).
- **Esquecimento** (`forgetting_body`, status de 5 s da mordida): a cor do mundo escorre pela metade e só o violeta fica; nos cantos da
  tela, fios claros se soltam para fora. De fora, quem foi mordido solta os mesmos fios pela cabeça. Na saída a cor volta de uma vez.
  É **leve** de propósito: o golpe já some com os ícones da barra; a luta tem de continuar legível."""
from __future__ import annotations

import numpy as np

from forge.fx.skills import champion_iai as CI
from forge.fx.skills import champion_rites as CR
from forge.fx.skills import champion_strikes as CS
from forge.fx.v2 import Fx, smooth, sphere
from forge.sound import Sound

STRAND = "oldstories:rite_strand"
CONST = {"in": 7, "beat": 40, "out": 12, "drain": 0.5, "frame": 0.62}
FRAME = dict(vignette=1.0, own_only=True, color="#ffffff", essential=True)


def _sound(f, name, at, volume):
    f.sound(name, at=at, sound=f"oldstories:fx.{name}", volume=volume, pitch_var=0.04, source="hostile")


def fx():
    return [forgetting_body()]


def forgetting_body():
    a, b, out = CONST["in"], CONST["in"] + CONST["beat"], CONST["out"]
    L = b + out
    f = Fx("forgetting_body", name="Esquecimento", radius=1.0, length=L + 1, sustain=(a, b), hold=2 * CONST["beat"])
    d, k = CONST["drain"], CONST["frame"]
    n = L - 1
    at = lambda t: round(t / n, 4)                                                            # noqa: E731
    f.hue_keep("cor_escorre", at=(0, n), strength=smooth([[0, 0], [at(a), d], [at(b), d], [at(b + 4), d * 0.25], [1, 0]]), hue=(262, 325), soft=16,
               min_sat=0.12, essential=True)
    f.screen("cantos_entra", at=(0, a - 1), texture="oldstories:forget_frame", alpha=smooth([[0, 0], [1, k]]), **FRAME)
    f.screen("cantos", at=(a, b - 1), texture="oldstories:forget_frame", alpha=k, **FRAME)
    f.screen("cantos_sai", at=(b, n), texture="oldstories:forget_frame", alpha=smooth([[0, k], [0.4, 0.2], [1, 0]]), **FRAME)
    for i in range(2):                                      # os fios da borda respiram em contratempo
        t = a + i * CONST["beat"] // 2
        f.screen(f"fios{i + 1}", at=(t, t + CONST["beat"] // 2 - 1), texture=f"oldstories:forget_threads_{i}",
                 alpha=smooth([[0, 0], [0.35, 0.5], [0.7, 0.4], [1, 0]]), **FRAME)
    f.particle("lembranca", at=(0, b), rate=0.55, essential=True, sprite=STRAND, frames="random", roll=False, blend="additive", shape=sphere(0.2),
               offset=(0, 1.68, 0), life=(12, 20), dir="up", speed=(0.02, 0.05), spread=0.45, drag=0.97, gravity=-0.002, own_view=False,
               size=[[0, 0.08], [0.4, 0.24], [1, 0.1]], size_var=0.35, color=[[0, "#e6d6f7"], [0.6, "#b99bd6"], [1, CI.DEEP]],
               alpha=smooth([[0, 0], [0.25, 0.75], [1, 0]]))
    f.particle("cinza", at=(0, b), rate=0.3, sprite=CS.WISP, frames="random", shape=sphere(0.22), offset=(0, 1.7, 0), life=(10, 16), dir="up",
               speed=(0.015, 0.04), drag=0.96, own_view=False, size=[[0, 0.12], [1, 0.3]], size_var=0.3, color=[[0, "#3d1c53"], [1, "#0f0815"]],
               alpha=smooth([[0, 0], [0.3, 0.45], [1, 0]]))
    _sound(f, "forget_in", 0, 0.8)
    _sound(f, "forget_out", b, 0.7)
    return f


def status_fx():
    return {"forgetting": {"fx": "oldstories:forgetting_body"}}


def sounds():
    s = lambda n, kind, db, v, pt, en: Sound(n, "champion_words", kind=kind, variants=v, gain_db=db, subtitle=(pt, en))        # noqa: E731
    return [
        s("champion_say", "say", -14.0, 4, "O Campeão toma fôlego", "The Champion draws breath"),
        s("shade_say", "shade", -11.0, 5, "Uma voz ao contrário", "A voice in reverse"),
        s("forget_in", "forget", -9.0, 2, "Uma lembrança escapa", "A memory slips away"),
        s("forget_out", "remember", -11.0, 2, "A lembrança volta", "The memory returns"),
    ]


# ================================================================================================== texturas


def forget_frame(w=192, h=108):
    """Os cantos escurecem em violeta quase preto, com a beira comida; o meio fica limpo (três quartos da largura)."""
    y, x = np.mgrid[0:h, 0:w] + 0.5
    u, v = x / w * 2 - 1, y / h * 2 - 1
    d = np.hypot(u, v) / 2 ** 0.5
    n = CS._noise2(h, w, 21, 18) * 0.6 + CS._noise2(h, w, 22, 7) * 0.4 - 0.5
    q = np.clip((d + 0.17 * n - 0.66) / 0.36, 0, 1)
    rim = np.clip(1 - np.abs(q - 0.3) / 0.22, 0, 1)[..., None]
    rgb = np.array([14, 7, 20.0]) + (np.array([44, 24, 60.0]) - np.array([14, 7, 20.0])) * rim
    return CS._rgba(rgb / 255.0, np.round(q ** 1.15 * 14) / 14 * 0.95)


def threads(k, w=384, h=216):
    """Mechas de fios finos sendo puxadas da beira para fora: cada mecha é um feixe que nasce em ponta para o lado de dentro e se abre,
    curvada para o mesmo lado. Nunca chegam ao meio."""
    rng = np.random.default_rng(300 + k)
    a = np.zeros((h, w))
    y, x = np.mgrid[0:h, 0:w] + 0.5
    u, v = (x / w * 2 - 1) * w / h, y / h * 2 - 1
    for i in range(9):
        base = 2 * np.pi * (i + rng.uniform(-0.35, 0.35)) / 9 + k * 0.35
        root = np.array([np.cos(base), np.sin(base)])
        root *= 1.04 * min((w / h) / max(abs(root[0]), 1e-6), 1 / max(abs(root[1]), 1e-6))      # logo fora da tela
        turn = rng.uniform(0.35, 0.7) * (1 if k else -1)
        for j in range(7):
            ang = base + np.pi + turn * 0.4 + (j - 3) * 0.055 + rng.uniform(-0.02, 0.02)
            ln = rng.uniform(0.35, 0.72)
            dx, dy = np.cos(ang), np.sin(ang)
            s = (u - root[0]) * dx + (v - root[1]) * dy                          # 0 na beira, cresce para dentro
            q = np.clip(s / ln, 0, 1)
            off = np.abs(-(u - root[0]) * dy + (v - root[1]) * dx - turn * 0.55 * s * s / ln - (j - 3) * 0.01)
            wd = 0.0055 * (1 - q) ** 0.8
            a = np.maximum(a, np.clip((wd - off) / 0.006 + 0.6, 0, 1) * (s > -0.2) * (s < ln) * (1 - q) ** 0.7 * rng.uniform(0.35, 1))
    rgb = np.array([0.80, 0.70, 0.93]) * np.ones((h, w, 3))
    return CS._rgba(rgb, a * 0.85)


def textures():
    return {"rite_strand": CR.textures()["rite_strand"]}


def world_textures():
    return {"fx/forget_frame": forget_frame(), "fx/forget_threads_0": threads(0), "fx/forget_threads_1": threads(1)}


PREVIEW = {"forgetting_body": {"seed": 4, "ground": "#6d6a66", "view": {"yaw": 24, "pitch": 12, "ppb": 80, "center": (0.0, 0.95, 0.0)}}}
