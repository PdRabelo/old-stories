"""QA de um efeito V2 (6.2). Erro só para o que o agente não enxerga na prévia ou o jogo engoliria calado
(campo escrito errado, curva fora de 0..1, sprite ou som que não existe); o resto é aviso.

A skill (`skill()` do módulo, passo 4) tem a sua conferência em `skill()`: campo escrito errado, efeito que não
existe, evento de dano sem visual no mesmo tick (a regra dos tempos compartilhados) e área visual contra área de
jogo. O som tem a dele em `forge.sound.bank` (8.3).
"""
from __future__ import annotations

import json
import re
from functools import lru_cache
from pathlib import Path

from . import curves
from .api import COMMON, PASS_FIELDS, SCHEMA, SHAPE_DEFAULTS, SHAPE_FIELDS, Fx
from .preview import LIVE_WARN, live_counts
from .sim import Result
from .sprites import ASSETS, ROOT

FLASH_DELTA = 0.10        # variação de luminância relativa (linear) que conta como transição forte
FLASH_PER_SECOND = 3      # mais que isto em qualquer janela de 20 ticks: aviso


@lru_cache(maxsize=1)
def vanilla_sounds() -> frozenset[str]:
    """Eventos de som do jogo. O sounds.json do vanilla não está em nenhum jar: mora no cache de assets do
    Gradle (índice -> objeto por hash). Sem o cache, a conferência é pulada (vazio)."""
    assets = Path.home() / ".gradle" / "caches" / "neoformruntime" / "assets"
    for index in sorted((assets / "indexes").glob("*.json"), reverse=True):
        obj = json.loads(index.read_text(encoding="utf-8"))["objects"].get("minecraft/sounds.json")
        if obj:
            path = assets / "objects" / obj["hash"][:2] / obj["hash"]
            if path.exists():
                return frozenset(f"minecraft:{k}" for k in json.loads(path.read_text(encoding="utf-8")))
    return frozenset()


def our_sounds(extra=()) -> set[str]:
    path = ASSETS / "oldstories" / "sounds.json"
    have = {f"oldstories:{k}" for k in json.loads(path.read_text(encoding="utf-8"))} if path.exists() else set()
    return have | set(extra)


def _check_value(kind, value, where, err):
    if isinstance(kind, set):
        if value not in kind:
            err.append(f"{where}: '{value}' não é um de {sorted(kind)}")
    elif kind == "num" or kind == "int":
        if not isinstance(value, (int, float)) or isinstance(value, bool):
            err.append(f"{where}: esperava número, veio {value!r}")
    elif kind == "bool":
        if not isinstance(value, bool):
            err.append(f"{where}: esperava true/false, veio {value!r}")
    elif kind == "str":
        if not isinstance(value, str):
            err.append(f"{where}: esperava texto, veio {value!r}")
    elif kind == "vec":
        if not (isinstance(value, list) and len(value) == 3 and all(isinstance(v, (int, float)) for v in value)):
            err.append(f"{where}: esperava [x, y, z]")
    elif kind == "vec2":
        if not (isinstance(value, list) and len(value) == 2 and all(isinstance(v, (int, float)) for v in value)):
            err.append(f"{where}: esperava [u, v]")
    elif kind == "passes":
        if not isinstance(value, list) or not value:
            err.append(f"{where}: esperava lista de passes (o jogo recusa decalque sem passes)")
            return
        for j, ps in enumerate(value):
            w = f"{where}[{j}]"
            if not isinstance(ps, dict):
                err.append(f"{w}: passe precisa ser objeto")
                continue
            if not ps.get("texture"):
                err.append(f"{w}: passe sem texture (o jogo recusa o efeito)")
            for k, v in ps.items():
                if k not in PASS_FIELDS:
                    err.append(f"{w}.{k}: campo desconhecido (aceita {sorted(PASS_FIELDS)})")
                else:
                    _check_value(PASS_FIELDS[k], v, f"{w}.{k}", err)
    elif kind == "range":
        ok = isinstance(value, (int, float)) or (
            isinstance(value, list) and 1 <= len(value) <= 2 and all(isinstance(v, (int, float)) for v in value))
        if not ok:
            err.append(f"{where}: esperava número ou [min, max]")
    elif kind == "curve":
        err += [f"{where}: {p}" for p in curves.problems(value)]
    elif kind == "color":
        err += [f"{where}: {p}" for p in curves.problems(value, color=True)]
    elif kind.startswith("obj:"):
        allowed = set(kind[4:].split(","))
        if not isinstance(value, dict):
            err.append(f"{where}: esperava objeto com {sorted(allowed)}")
        else:
            for k in value:
                if k not in allowed:
                    err.append(f"{where}.{k}: campo desconhecido (aceita {sorted(allowed)})")


def _check_shape(s, where, err, warn):
    if not isinstance(s, dict):
        err.append(f"{where}: forma precisa ser objeto")
        return
    kind = s.get("kind", "point")
    if kind not in SHAPE_FIELDS:
        err.append(f"{where}: forma desconhecida '{kind}'")
        return
    for k in s:
        if k == "kind":
            continue
        if k not in SHAPE_DEFAULTS:
            err.append(f"{where}.{k}: campo desconhecido")
        elif k not in SHAPE_FIELDS[kind] and not (k == "yaw" and kind != "sources"):
            warn.append(f"{where}.{k}: a forma '{kind}' não usa este campo")
    if float(s.get("inner", 0)) > float(s.get("radius", 1)):
        err.append(f"{where}: inner maior que radius (o jogo recusa o efeito)")


def flashes(lum, threshold=FLASH_DELTA):
    """Transições fortes de luminância (entre extremos locais sucessivos), como lista de ticks."""
    out, ext = [], 0
    direction = 0
    for i in range(1, len(lum)):
        step = lum[i] - lum[i - 1]
        d = (step > 0) - (step < 0)
        if d and direction and d != direction:
            if abs(lum[i - 1] - lum[ext]) >= threshold:
                out.append(i - 1)
            ext = i - 1
        if d:
            direction = d
    if abs(lum[-1] - lum[ext]) >= threshold:
        out.append(len(lum) - 1)
    return out


def static(fx: Fx, sprites=None, sounds_extra=()):
    """Conferência do texto do efeito, antes de simular (a simulação não roda sobre efeito com erro)."""
    err, warn = [], []
    names = {}
    vanilla = vanilla_sounds()
    for i, layer in enumerate(fx.layers):
        t = layer.get("type")
        where = f"camada {i} '{layer.get('name')}'"
        if t not in SCHEMA:
            err.append(f"{where}: tipo desconhecido '{t}' (o motor tem {sorted(SCHEMA)})")
            continue
        if layer.get("name") in names:
            warn.append(f"{where}: mesmo nome da camada {names[layer['name']]} -> mesma semente, sorteios iguais")
        names[layer.get("name")] = i
        schema = SCHEMA[t]
        for k, v in layer.items():
            if k in COMMON:
                continue
            if k not in schema:
                err.append(f"{where}.{k}: campo desconhecido (o jogo ignoraria)")
            elif schema[k] == "shape":
                _check_shape(v, f"{where}.shape", err, warn)
            else:
                _check_value(schema[k], v, f"{where}.{k}", err)
        if layer.get("to", 0) < layer.get("from", 0):
            warn.append(f"{where}: to antes de from (o jogo usa to = from)")
        if t == "particle":
            speed = layer.get("speed", 0)
            moving = (speed if isinstance(speed, (int, float)) else max(speed)) > 0
            if moving and layer.get("dir", "none") == "none":
                warn.append(f"{where}: speed sem dir (dir 'none' não move)")
            if not moving and layer.get("dir", "none") != "none":
                warn.append(f"{where}: dir sem speed")
            drag = layer.get("drag", 1)
            if isinstance(drag, (int, float)) and not 0 <= drag <= 1:
                warn.append(f"{where}.drag: {drag} fora de 0..1 (o jogo limita)")
            if not layer.get("rate") and not layer.get("burst"):
                warn.append(f"{where}: sem rate nem burst (não nasce nada)")
        if t == "decal":
            pr = layer.get("prints")
            if isinstance(pr, dict):
                for k in ("color",):
                    if k in pr:
                        err += [f"{where}.prints.{k}: {p}" for p in curves.problems(pr[k], color=True)]
                if "alpha" in pr:
                    err += [f"{where}.prints.alpha: {p}" for p in curves.problems(pr["alpha"])]
                if not pr.get("texture"):
                    err.append(f"{where}.prints: sem texture")
            if layer.get("subdiv", 4) > 8:
                warn.append(f"{where}.subdiv: o jogo limita a 8")
        if t == "mesh":
            if not layer.get("texture"):
                err.append(f"{where}: malha sem texture (o jogo recusa o efeito)")
            for k in ("segments", "rings"):
                v = layer.get(k)
                if isinstance(v, (int, float)) and not (3 if k == "segments" else 1) <= v <= (128 if k == "segments" else 64):
                    warn.append(f"{where}.{k}: {v} fora do limite do jogo")
            if layer.get("form") in ("disc", "ring") and "profile" in layer:
                warn.append(f"{where}.profile: disco e anel não usam o perfil")
        if t == "sheet" and not layer.get("texture"):
            err.append(f"{where}: folha sem texture (o jogo recusa o efeito)")
        if t == "ribbon":
            if not layer.get("texture"):
                err.append(f"{where}: fita sem texture (o jogo recusa o efeito)")
            if float(layer.get("age", 2)) * 20 < 1:
                warn.append(f"{where}.age: menor que um tick, a fita não aparece")
        if t == "blade":
            if not layer.get("texture"):
                err.append(f"{where}: lâmina sem texture (o jogo recusa o efeito)")
            if float(layer.get("outer", 1.0)) <= float(layer.get("inner", 0.3)):
                warn.append(f"{where}: outer <= inner, a faixa some")
        if t == "block_debris":
            if not layer.get("rate") and not layer.get("burst"):
                warn.append(f"{where}: sem rate nem burst (não nasce nada)")
            fb = layer.get("fallback", "minecraft:dirt")
            if ":" not in str(fb):
                err.append(f"{where}.fallback: id sem namespace '{fb}'")
        if t == "ground_wave":
            crack = layer.get("crack")
            if isinstance(crack, dict):
                if not crack.get("texture"):
                    err.append(f"{where}.crack: sem texture (o jogo recusa o efeito)")
                if "alpha" in crack:
                    err += [f"{where}.crack.alpha: {p}" for p in curves.problems(crack["alpha"])]
            if "rise" in layer:
                err += [f"{where}.rise: {p}" for p in curves.problems(layer["rise"])]
            if float(layer.get("length", 10)) < float(layer.get("start", 1)):
                warn.append(f"{where}: length antes de start (o jogo usa length = start)")
            if layer.get("mode", "line") == "ring":
                for k in ("width", "lag"):
                    if k in layer:
                        warn.append(f"{where}.{k}: não vale no modo anel (o jogo ignora)")
            elif "edge" in layer:
                warn.append(f"{where}.edge: só vale no modo anel (o jogo ignora)")
        if t == "bolt":
            for k, lo, hi in (("segments", 1, 7), ("search", 0, 12)):
                v = layer.get(k)
                if isinstance(v, (int, float)) and not lo <= v <= hi:
                    warn.append(f"{where}.{k}: {v} fora de {lo}..{hi} (o jogo limita)")
            if layer.get("refresh", 2) > layer.get("life", 8):
                warn.append(f"{where}: refresh maior que life (a forma nunca é refeita no mesmo lugar)")
            segs = layer.get("segments", 5)
            if isinstance(segs, int) and segs >= 6 and layer.get("mode", "strike") == "ring":
                warn.append(f"{where}: anel com {segs} subdivisões = {4 * 2 ** segs + 1} pontos por raio")
        if t in ("light", "screen") and layer.get("texture") == "":
            err.append(f"{where}.texture: vazio (sem textura, tire o campo)")
        if t == "screen" and isinstance(layer.get("range"), list) and len(layer["range"]) == 2 \
                and layer["range"][1] <= layer["range"][0]:
            err.append(f"{where}.range: o segundo valor (some) precisa ser maior que o primeiro (cheio)")
        if t == "hue_keep" and "hue" not in layer:
            err.append(f"{where}: falta 'hue' (a faixa preservada, [de, até] em graus)")
        if t == "screen" and not layer.get("flash"):
            alpha = layer.get("alpha", 1)
            peak = alpha if isinstance(alpha, (int, float)) else max(
                p[1] for p in (alpha["points"] if isinstance(alpha, dict) else alpha))
            if peak > 0.5:
                warn.append(f"{where}: tela com alfa {peak} sem 'flash': a opção 'reduzir clarões' não a corta")
        if t == "particle" and (layer.get("shape") or {}).get("kind") == "strikes":
            first_bolt = next((j for j, l in enumerate(fx.layers) if l.get("type") == "bolt"
                               and l.get("strikes", l.get("mode", "strike") == "strike")), None)
            if first_bolt is None:
                warn.append(f"{where}: forma strikes sem camada bolt com strikes (não nasce nada)")
            elif first_bolt > i:
                warn.append(f"{where}: forma strikes antes do raio (camada {first_bolt}): no jogo vale a ordem da "
                            f"lista, a partícula não veria os pontos deste tick")
        if t == "light" and layer.get("anchor") == "strikes":
            if not any(l.get("type") == "bolt" for l in fx.layers[:i]):
                warn.append(f"{where}: luz em strikes sem camada bolt antes dela na lista")
        if t == "sound":
            if layer.get("loop") and layer.get("trigger") == "steps":
                err.append(f"{where}: som em laço não toca por passo (o jogo recusa o efeito)")
            sid = layer.get("sound", "")
            if ":" not in sid:
                err.append(f"{where}.sound: id sem namespace '{sid}'")
            elif sid.startswith("minecraft:") and vanilla and sid not in vanilla:
                err.append(f"{where}.sound: '{sid}' não existe no sounds.json do jogo (som mudo)")
            elif sid.startswith("oldstories:") and sid not in our_sounds(sounds_extra):
                err.append(f"{where}.sound: '{sid}' não está no nosso sounds.json (som mudo)")
            p = layer.get("pitch", 1)
            if isinstance(p, (int, float)) and not 0.5 <= p <= 2:
                warn.append(f"{where}.pitch: {p} fora de 0,5..2 (o jogo limita)")
    if fx.sustain:
        a, b = fx.sustain
        if not 0 <= a < b <= fx.clock():
            err.append(f"sustain {list(fx.sustain)} fora do efeito (relógio {fx.clock()}): o jogo recusa o efeito")
        if fx.hold is not None and fx.hold < 0:
            err.append("hold negativo")
    if not any(l.get("essential") for l in fx.layers if l.get("type") in ("particle", "decal", "mesh", "sheet",
                                                                          "block_debris", "bolt", "ground_wave",
                                                                          "ribbon", "blade")):
        warn.append("nenhuma camada essential: em qualidade baixa e longe, nada é garantido na tela")
    if sprites is not None:
        for layer in fx.layers:
            if layer.get("type") == "particle" and isinstance(layer.get("sprite", ""), str):
                for frame in sprites.frames(layer.get("sprite", "oldstories:fx_glow")):
                    sprites.image(frame)
        for layer in fx.layers:
            if layer.get("type") == "decal":
                for ps in layer.get("passes") or []:
                    if isinstance(ps, dict) and ps.get("texture"):
                        sprites.texture(ps["texture"])
                if isinstance(layer.get("prints"), dict) and layer["prints"].get("texture"):
                    sprites.texture(layer["prints"]["texture"])
            crack = layer.get("crack")
            if layer.get("type") == "ground_wave" and isinstance(crack, dict) and crack.get("texture"):
                sprites.texture(layer["crack"]["texture"])
            if layer.get("type") in ("mesh", "sheet", "ribbon", "blade") and isinstance(layer.get("texture"), str) and layer.get("texture"):
                sprites.texture(layer["texture"])
            if layer.get("type") == "light":
                sprites.texture(layer.get("texture", "oldstories:light_glow"))
            if layer.get("type") == "screen" and layer.get("texture"):
                sprites.texture(layer["texture"])
        if sprites.missing:
            err.append(f"sprite sem textura: {sorted(sprites.missing)}")
    return err, warn


def _worst(lum):
    ticks = flashes(lum)
    return ticks, max((sum(1 for x in ticks if s <= x < s + 20) for s in range(len(lum))), default=0)


def run(res: Result, lum=None, lum_reduced=None):
    """Conferência da simulação e da prévia: orçamento e clarão (normal e com "reduzir clarões"). -> (avisos,
    resumo)."""
    warn = []
    stats = ""
    if res is not None:
        counts = live_counts(res)
        peaks = {k: max(v + [0]) for k, v in counts.items()}
        stats = (f"relógio {res.clock}t, {res.total} partículas, vivas no pico: "
                 + ", ".join(f"{k} {v}" for k, v in peaks.items()))
        if peaks["alta"] > LIVE_WARN:
            warn.append(f"orçamento: pico de {peaks['alta']} vivas em qualidade alta (aviso acima de {LIVE_WARN}); "
                        f"média {peaks['média']}, baixa {peaks['baixa']}")
    if lum:
        ticks, worst = _worst(lum)
        if lum_reduced:
            rticks, rworst = _worst(lum_reduced)
            stats += f", transições fortes de luz: {len(ticks)} (pior segundo {worst}); com 'reduzir clarões': " \
                     f"{len(rticks)} (pior segundo {rworst})"
            if worst > FLASH_PER_SECOND:
                warn.append(f"clarão: {worst} transições fortes num segundo (ticks {ticks[:16]}); com 'reduzir "
                            f"clarões': {rworst}. Justificar na ficha")
            if rworst > FLASH_PER_SECOND:
                warn.append(f"clarão: mesmo com 'reduzir clarões' há {rworst} transições fortes num segundo "
                            f"(ticks {rticks[:16]}): a opção não basta")
        else:
            stats += f", transições fortes de luz: {len(ticks)}"
            if worst > FLASH_PER_SECOND:
                warn.append(f"clarão: {worst} transições fortes num segundo (ticks {ticks}); precisa da opção "
                            f"'reduzir clarões' e de justificativa")
    return warn, stats


# ---------------------------------------------------------------------------------------------- skill

PHASES = ("cast", "active", "land", "recover")
TARGET_FIELDS = {"type", "range", "radius", "height", "lock"}
ARC_FIELDS = {"ticks", "height"}
SKILL_FIELDS = {"name", "description", "icon", "cost", "mana", "cooldown_ticks", "cast_ticks", "effect", "target",
                "telegraph", "phases", "events", "terrain", "ranks", "passive", "charges", "charge_fx", "forms", "cast_style"}
PASSIVE_FIELDS = {"stats", "riposte"}
COST_FIELDS = {"mana", "stamina", "health_percent", "refund_on_kill"}
PHASE_FIELDS = {"ticks", "interruptible", "fx", "on", "zone", "radius", "charge", "fixed_time", "free_walk"}
#: conjuração de segurar (spell.CastCharge), a bolha que prende (spell.Captures) e o status de um evento
CHARGE_FIELDS = {"min_ticks", "hold_ticks", "power", "range", "scale", "fx_full", "fx_ticks"}
CAPTURE_FIELDS = {"ticks", "level", "rise_delay", "rise_ticks", "fx", "fx_tremble", "tremble_ticks", "margin", "burst", "refused_status", "recast",
                  "extra", "extra_range"}
BURST_FIELDS = {"radius", "height", "amount", "element", "damage_type", "wet_ticks", "fx"}
SPELL_STATUS = {"id", "ticks", "amplifier", "chance"}
EVENT_COMMON = {"phase", "tick", "every", "until", "type", "id", "if"}
AREA = {"shape", "radius", "height"}
EVENT_FIELDS = {
    #  o que cada tipo lê (spell.SpellActions); campo fora daqui o Java ignoraria em silêncio
    "fx": {"fx", "at", "attach", "radius", "yaw"},
    "damage": AREA | {"amount", "element", "damage_type", "hit_interval", "status", "react"},
    "pull": AREA | {"strength", "lift", "swirl", "max_speed", "lift_height", "forward", "hit_interval"},
    "push": AREA | {"strength", "lift", "swirl", "max_speed", "lift_height", "forward", "hit_interval"},
    "status": AREA | {"status", "hit_interval"},
    "spawn_zone": {"fx", "at", "radius", "ticks", "fan", "fan_fx"},
    "transform_zone": {"status", "skills", "fx", "mark", "height", "then"},
    "blink": {"distance", "through_mobs", "fx_out", "fx_path", "fx_in"},
    "slam": AREA | {"delay", "speed", "stun"},
    "draw_line": {"range", "length", "margin", "mark", "tap_under", "tap_length", "jump", "depth_min", "depth_max", "cut", "wait", "amount",
                  "element", "status", "echo", "fx_mark", "fx_pen", "fx_draw", "fx_lock", "fx_cut", "fx_hit"},
    "swarm": {"count", "amount", "range", "cone", "open", "gap", "speed", "speed_ticks", "turn", "fan", "element", "damage_type",
              "retarget", "master", "fx", "fx_go", "fx_hit"},
    "move_zone": {"mode", "speed", "turn", "range", "blocked"},
    "projectile": {"element", "damage", "speed", "radius", "wet_ticks", "fx_impact", "fx", "muzzle", "range", "pierce",
                   "fx_pierce", "pierce_falloff", "knockback", "arc", "status", "status_full", "fx_stick", "capture"},
    "shield": {"amount", "duration_ticks", "fx", "fx_hit", "fx_break", "break_push", "fx_stages", "break_mana"},
    "weapon_strike": {"strike"},
    "dash": {"delay", "speed", "distance", "stop", "gap", "behind", "pass_width", "fx_run", "fx_stop", "run_anim",
             "strike_anim", "strike_delay", "recover", "trail", "strike", "carry"},
    "windup_strike": {"heavy", "power_mul", "shape", "max_targets", "area", "active", "speed", "effect", "controls", "fx",
                      "wide_fx", "hit_fx", "mark_fx", "again", "body", "shield"},
    "gesture": {"anim", "windup", "freeze", "recover", "beats", "beat_fx", "break_push", "prep_fx"},
    "state": {"state", "ticks", "icon", "fx", "attach", "proc_fx", "beat_delay", "land_fx", "beat_fx", "end_fx", "heal", "bleed", "on_kill",
              "debt", "damage", "attack_speed", "push"},
    "hurl": {"body", "grab", "up", "throw", "recover", "reach", "gap", "max_size", "distance", "speed", "arc", "thrown", "struck",
             "wall_stun", "shoulder", "fx"},
    "leap": {"body", "height", "path", "strike", "again", "fx"},
    "anim": {"anim"},
    "taunt": {"radius", "height", "ticks", "travel", "boss", "voices", "fx", "status", "guard"},
}
#: a redução de dano da provocação (spell.Taunts.Guard)
GUARD_FIELDS = {"ticks", "percent", "per_mob", "per_mob_max", "allies"}
#: os blocos de dentro do golpe carregado (combat.melee.WindupSpec)
WINDUP_BODY = {"anim", "windup", "freeze", "recover", "step", "glint_fx", "glint_at", "break_push", "exact", "prep_fx",
               "swing_fx"}
WINDUP_SHIELD = {"power", "cut_fx", "silence", "riposte"}
WINDUP_AGAIN = {"delay", "range", "fx", "ground_fx"}
EFFECT_FIELDS = {"mul", "ticks", "percent", "distance", "roll"}
#: o golpe com a arma na mão (combat.melee.SkillStrike) e a animação do jogador (SkillAnim)
STRIKE_FIELDS = {"power", "power_mul", "shape", "max_targets", "controls", "hit_fx", "mark_fx", "effect", "heavy", "body"}
CONTROL_FIELDS = {"push", "stun", "max_size", "lift"}
ANIM_FIELDS, SWEEP_FIELDS = {"id", "length", "loop_from", "from", "sweep"}, {"from", "to", "up", "down"}
#: a corrida que leva mobs (combat.melee.DashCarry), os estados, o arremesso e o salto
CARRY = {"max_size", "width", "gap", "stop", "guard", "ground", "touch_fx", "pass", "press", "trail", "tip", "then", "queue"}
CARRY_PRESS = {"strike", "reach", "freeze", "fx", "anim"}
CARRY_TRAIL = {"every", "fx", "width", "ticks", "slow", "ahead"}
CARRY_TIP = {"ahead", "plant_at", "plant_fx", "drag", "strike_fx", "land_fx"}
STATES, ON_KILL = ("hungry_blade", "last_breath", "unshakable"), ("none", "renew", "forgive")
BONES = re.compile(r"player:(main|off|blade|blade_off|edge|edge_off|arm|arm_off|shield|head|body|rivet_[1-9])$")
BONE_FIELDS = {"fx", "bone", "at", "early"}
DASH_STOPS, DASH_TRAILS = ("target", "behind", "none"), ("blade", "sound", "none")
SIZES = ("small", "medium", "large", "boss")
AREA_TOLERANCE = 0.15


def installed_fx() -> set[str]:
    base = ASSETS / "oldstories" / "fx"
    return {f"oldstories:{p.stem}" for p in base.glob("*.json")} if base.exists() else set()


def installed_anims() -> dict:
    """{id: a animação} das animações do jogador instaladas (forja melee)."""
    out = {}
    for p in (ASSETS / "oldstories" / "player_animations").glob("*.json"):
        for nome, anim in json.loads(p.read_text(encoding="utf-8")).get("animations", {}).items():
            out[f"oldstories:{nome}"] = anim
    return out


def _strike(where, st, refs, err, shape=True):
    """`shape=False`: quem leva o golpe já foi escolhido (a passagem, a prensa, o arremessado)."""
    if not isinstance(st, dict) or shape and "shape" not in st:
        err.append(f"{where}.strike: precisa de pelo menos 'shape'")
        return
    err += [f"{where}.strike.effect.{k}: campo desconhecido" for k in st.get("effect") or {} if k not in EFFECT_FIELDS]
    err += [f"{where}.strike.{k}: campo desconhecido (o jogo ignoraria)" for k in st if k not in STRIKE_FIELDS]
    for i, c in enumerate(st.get("controls", [])):
        err += [f"{where}.strike.controls[{i}].{k}: campo desconhecido" for k in c if k not in CONTROL_FIELDS]
        if c.get("max_size", "medium") not in SIZES:
            err.append(f"{where}.strike.controls[{i}].max_size: use {SIZES}")
    refs += [(f"{where}.strike.{k}", st[k]) for k in ("hit_fx", "mark_fx") if st.get(k)]


def _known(where, block, fields, err):
    err += [f"{where}.{k}: campo desconhecido (o jogo ignoraria)" for k in block or {} if k not in fields]


def _bones(where, lista, refs, err):
    for i, b in enumerate(lista or []):
        _known(f"{where}[{i}]", b, BONE_FIELDS, err)
        if not BONES.match(str(b.get("bone"))):
            err.append(f"{where}[{i}].bone: '{b.get('bone')}' não é ponto do corpo do jogador")
        refs.append((f"{where}[{i}].fx", b.get("fx")))


def _fxs(where, block, keys, refs):
    refs += [(f"{where}.{k}", block[k]) for k in keys if (block or {}).get(k)]


def _anim(where, nome, fim, err, cauda=False):
    """A animação existe e dura `fim` ticks (com `cauda`, pode passar: o resto é o assentar, e o jogo a corta)."""
    a = installed_anims().get(nome)
    if a is None:
        err.append(f"{where}: animação '{nome}' não está em player_animations (python -m forge.melee build <arquivo>)")
        return
    tem = a["animation_length"] * 20
    if fim is not None and (tem < fim - 0.01 if cauda else abs(tem - fim) > 0.01):
        err.append(f"{where}: precisa de {fim} ticks mas a animação tem {tem:g}")


def _skill_anim(where, a, err):
    _known(where, a, ANIM_FIELDS, err)
    _known(f"{where}.sweep", a.get("sweep"), SWEEP_FIELDS, err)
    _anim(where, a.get("id"), a.get("length"), err)


def _carry(where, c, refs, err):
    _known(where, c, CARRY, err)
    _fxs(where, c, ("touch_fx",), refs)
    if c.get("max_size", "medium") not in SIZES:
        err.append(f"{where}.max_size: use {SIZES}")
    if c.get("pass"):
        _strike(f"{where}.pass", c["pass"], refs, err, shape=False)
    if c.get("press"):
        _known(f"{where}.press", c["press"], CARRY_PRESS, err)
        _strike(f"{where}.press", c["press"].get("strike"), refs, err, shape=False)
        _fxs(f"{where}.press", c["press"], ("fx",), refs)
        if c["press"].get("anim"):
            _skill_anim(f"{where}.press.anim", c["press"]["anim"], err)
    if c.get("trail"):
        _known(f"{where}.trail", c["trail"], CARRY_TRAIL, err)
        refs += [(f"{where}.trail.fx[{i}]", f) for i, f in enumerate(c["trail"].get("fx", []))]
    if c.get("tip"):
        _known(f"{where}.tip", c["tip"], CARRY_TIP, err)
        _fxs(f"{where}.tip", c["tip"], ("plant_fx", "strike_fx", "land_fx"), refs)
        _bones(f"{where}.tip.drag", c["tip"].get("drag"), refs, err)


def _state(where, ev, refs, err):
    if ev.get("state") not in STATES:
        err.append(f"{where}.state: use {STATES}")
    if ev.get("on_kill", "none") not in ON_KILL:
        err.append(f"{where}.on_kill: use {ON_KILL}")
    if not int(ev.get("ticks", 0)):
        err.append(f"{where}.ticks: falta")
    _known(f"{where}.push", ev.get("push"), {"radius", "distance", "max_size"}, err)
    _fxs(where, ev, ("fx", "proc_fx", "land_fx", "beat_fx", "end_fx"), refs)
    _bones(f"{where}.attach", ev.get("attach"), refs, err)


def _hurl(where, ev, refs, err):
    corpo, ombro = ev.get("body") or {}, ev.get("shoulder") or {}
    _known(f"{where}.body", corpo, {"anim", "hold"}, err)
    _known(f"{where}.shoulder", ombro, {"anim", "at", "recover", "strike", "fx"}, err)
    _known(f"{where}.fx", ev.get("fx"), {"grab", "aim", "throw", "flight", "land", "wall"}, err)
    agarra, joga = ev.get("grab", 3), ev.get("throw", 12)
    if not agarra < agarra + 1 <= ev.get("up", 6) <= joga:
        err.append(f"{where}: a ordem é grab < up <= throw")
    if corpo.get("hold") and len(corpo["hold"]) != joga - agarra + 1:
        err.append(f"{where}.body.hold: {len(corpo['hold'])} linhas; é uma por tick, do {agarra} ao {joga} ({joga - agarra + 1})")
    if "distance" not in ev:
        err.append(f"{where}.distance: falta")
    _anim(f"{where}.body.anim", corpo.get("anim"), joga + ev.get("recover", 8), err)
    _anim(f"{where}.shoulder.anim", ombro.get("anim"), ombro.get("at", 4) + ombro.get("recover", 16), err)
    for k in ("thrown", "struck"):
        _strike(f"{where}.{k}", ev.get(k), refs, err, shape=False)
    _strike(f"{where}.shoulder", ombro.get("strike"), refs, err, shape=False)
    _fxs(f"{where}.shoulder", ombro, ("fx",), refs)
    _fxs(f"{where}.fx", ev.get("fx"), tuple(ev.get("fx") or ()), refs)


def _leap(where, ev, sk, refs, err):
    corpo, alto, anda = ev.get("body") or {}, ev.get("height") or [], ev.get("path") or []
    _known(f"{where}.body", corpo, {"anim", "crouch", "freeze", "recover"}, err)
    _known(f"{where}.fx", ev.get("fx"), {"mark", "jump", "air", "land"}, err)
    if len(alto) != len(anda) or len(alto) < 3 or alto[-1] != 0 or anda[-1] != 1:
        err.append(f"{where}: height e path têm um valor por tick, do 0 ao impacto; acabam em 0 e em 1")
    alvo = sk.get("target") or {}
    if alvo.get("type") != "ground" or not alvo.get("range"):
        err.append(f"{where}: o salto cai no ponto-alvo; use target.type 'ground' com 'range'")
    raio = ((ev.get("strike") or {}).get("shape") or {}).get("radius")
    if alvo.get("radius") is not None and raio != alvo["radius"]:
        err.append(f"{where}: a mira mostra raio {alvo['radius']} e o golpe tem {raio}")
    _strike(where, ev.get("strike"), refs, err)
    _anim(f"{where}.body.anim", corpo.get("anim"), len(alto) - 1 + corpo.get("recover", 14), err)
    _fxs(f"{where}.fx", ev.get("fx"), tuple(ev.get("fx") or ()), refs)


def _riposte(r, refs, err):
    onde = "passive.riposte"
    _known(onde, r, {"charge_power", "max", "ticks", "flash", "marks", "spend_fx"}, err)
    #  um efeito só, ou um por número de cargas gastas
    gasto = r.get("spend_fx") or []
    refs += [(f"{onde}.spend_fx", ref) for ref in ([gasto] if isinstance(gasto, str) else gasto)]
    if r.get("marks") and len(r["marks"]) != r.get("max", 3):
        err.append(f"{onde}.marks: {len(r['marks'])} marcas para {r.get('max', 3)} cargas")
    for i, m in enumerate(r.get("marks", [])):
        _bones(f"{onde}.marks[{i}]", m, refs, err)
    if r.get("flash"):
        _strike(f"{onde}.flash", r["flash"].get("strike"), refs, err)
        _fxs(f"{onde}.flash", r["flash"], ("fx",), refs)


def _dash(where, ev, refs, err):
    for k in ("speed", "distance", "run_anim", "strike_anim", "strike"):
        if k not in ev:
            err.append(f"{where}.{k}: falta")
    if ev.get("stop", "target") not in DASH_STOPS:
        err.append(f"{where}.stop: use {DASH_STOPS}")
    if ev.get("trail", "blade") not in DASH_TRAILS:
        err.append(f"{where}.trail: use {DASH_TRAILS}")
    refs += [(f"{where}.{k}", ev[k]) for k in ("fx_run", "fx_stop") if ev.get(k)]
    for k in ("run_anim", "strike_anim"):
        _skill_anim(f"{where}.{k}", ev.get(k) or {}, err)
    if ev.get("carry"):
        _carry(f"{where}.carry", ev["carry"], refs, err)


def _windup(where, ev, sk, refs, err):
    corpo = ev.get("body") or {}
    for nome, bloco, campos in (("body", corpo, WINDUP_BODY), ("again", ev.get("again") or {}, WINDUP_AGAIN),
                                ("effect", ev.get("effect") or {}, EFFECT_FIELDS)):
        err += [f"{where}.{nome}.{k}: campo desconhecido (o jogo ignoraria)" for k in bloco if k not in campos]
    for i, c in enumerate(ev.get("controls", [])):
        err += [f"{where}.controls[{i}].{k}: campo desconhecido" for k in c if k not in CONTROL_FIELDS]
    refs += [(f"{where}.{k}", ev[k]) for k in ("fx", "wide_fx", "hit_fx", "mark_fx") if ev.get(k)]
    refs += [(f"{where}.again.{k}", ev["again"][k]) for k in ("fx", "ground_fx") if (ev.get("again") or {}).get(k)]
    if corpo.get("glint_fx"):
        refs.append((f"{where}.body.glint_fx", corpo["glint_fx"]))
    if ev.get("phase", "active") != "active" or int(ev.get("tick", 0)) != 0:
        err.append(f"{where}: fica no tick 0 da fase 'active' (o preparo é a conjuração)")
    if not int((sk.get("phases") or {}).get("cast", {}).get("ticks", 0)):
        err.append(f"{where}: phases.cast.ticks é o preparo; sem ele a arma não sobe")
    _known(f"{where}.shield", ev.get("shield"), WINDUP_SHIELD, err)
    _fxs(f"{where}.shield", ev.get("shield"), ("cut_fx",), refs)
    for k in ("prep_fx", "swing_fx"):
        _bones(f"{where}.body.{k}", corpo.get(k), refs, err)
    fim = corpo.get("windup", 0) + corpo.get("recover", 12)
    #  sem forma, a recuperação é a do pesado da arma (com "exact", a daqui)
    _anim(f"{where}.body.anim", corpo.get("anim"), fim if ev.get("shape") or corpo.get("exact") else None, err,
          cauda=bool(corpo.get("exact")))


def _gesture(where, ev, sk, refs, err):
    if ev.get("phase", "active") != "active" or int(ev.get("tick", 0)) != 0:
        err.append(f"{where}: fica no tick 0 da fase 'active' (o preparo é a conjuração)")
    if not int((sk.get("phases") or {}).get("cast", {}).get("ticks", 0)):
        err.append(f"{where}: phases.cast.ticks é o preparo; sem ele o gesto não toca")
    err += [f"{where}.beats: {b} cai fora do preparo ({ev.get('windup')} ticks)" for b in ev.get("beats", [])
            if not 0 < b < ev.get("windup", 0)]
    anims, known = installed_anims(), []
    known.append((f"{where}.anim", ev.get("anim")))
    known += [(f"forms.{f}.anim", v[f"events.{ev.get('id')}.anim"]) for f, v in (sk.get("forms") or {}).items()
              if f"events.{ev.get('id')}.anim" in v]
    refs += [(f"{where}.beat_fx", ev["beat_fx"])] if ev.get("beat_fx") else []
    refs += [(f"forms.{f}.beat_fx", v[f"events.{ev.get('id')}.beat_fx"]) for f, v in (sk.get("forms") or {}).items()
             if f"events.{ev.get('id')}.beat_fx" in v]
    _bones(f"{where}.prep_fx", ev.get("prep_fx"), refs, err)
    fim = ev.get("windup", 0) + ev.get("recover", 12)
    for onde, nome in known:
        if nome not in anims:
            err.append(f"{onde}: animação '{nome}' não está em player_animations (python -m forge.melee build <arquivo>)")
        elif abs(anims[nome]["animation_length"] * 20 - fim) > 0.01:
            err.append(f"{onde}: windup + recover = {fim} mas a animação tem {anims[nome]['animation_length'] * 20:g} ticks")


def _taunt(where, ev, refs, err):
    err += [f"{where}.guard.{k}: campo desconhecido (o jogo ignoraria)" for k in ev.get("guard") or {} if k not in GUARD_FIELDS]
    if ev.get("fx"):
        refs.append((f"{where}.fx", ev["fx"]))


def _spell(where, ev, sk, refs, err):
    """Os campos do lote do Mago (spell.SpellActions): escudo por estágio, projétil que prende ou crava, blink, zona que vira outra."""
    t = ev.get("type")
    for k in ("status", "status_full", "refused_status"):
        if isinstance(ev.get(k), dict):
            _known(f"{where}.{k}", ev[k], SPELL_STATUS, err)
    if t == "shield":
        abaixo = 1.0
        for i, s in enumerate(ev.get("fx_stages", [])):
            _known(f"{where}.fx_stages[{i}]", s, {"below", "fx"}, err)
            refs.append((f"{where}.fx_stages[{i}].fx", s.get("fx")))
            if not 0 < s.get("below", 0) < abaixo:
                err.append(f"{where}.fx_stages[{i}].below: fração do escudo, do maior para o menor")
            abaixo = s.get("below", 0)
    if t == "projectile":
        _fxs(where, ev, ("fx_stick",), refs)
        cap = ev.get("capture")
        if cap is not None:
            estouro = cap.get("burst") or {}
            _known(f"{where}.capture", cap, CAPTURE_FIELDS, err)
            _known(f"{where}.capture.burst", estouro, BURST_FIELDS, err)
            _known(f"{where}.capture.refused_status", cap.get("refused_status"), SPELL_STATUS, err)
            _fxs(f"{where}.capture", cap, ("fx", "fx_tremble"), refs)
            _fxs(f"{where}.capture.burst", estouro, ("fx",), refs)
            if not int(cap.get("ticks", 0)) or not estouro.get("radius"):
                err.append(f"{where}.capture: precisa de 'ticks' e de 'burst.radius'")
            if estouro.get("amount") and not estouro.get("fx"):
                err.append(f"{where}.capture.burst: dano sem efeito visual (o jogador precisa ver onde dói)")
    if t == "draw_line":
        eco = ev.get("echo") or {}
        _known(f"{where}.echo", eco, {"delay", "power", "fx"}, err)
        _fxs(f"{where}.echo", eco, ("fx",), refs)
        _fxs(where, ev, ("fx_mark", "fx_pen", "fx_draw", "fx_lock", "fx_cut", "fx_hit"), refs)
        fases = sk.get("phases") or {}
        fim = ev.get("wait", 8) + max(ev.get("cut", 3) + 1, eco.get("delay", 0)) + 1
        if ev.get("phase", "active") != "active" or ev.get("tick", 0) or ev.get("every") != 1:
            err.append(f"{where}: fica no tick 0 da fase 'active', com every 1 (ele conta os ticks até o corte)")
        if int(fases.get("active", {}).get("ticks", 0)) < fim:
            err.append(f"{where}: a fase 'active' precisa de {fim} ticks (espera do risco, corte e segundo corte)")
        if int(fases.get("cast", {}).get("ticks", 0)) <= ev.get("mark", 0):
            err.append(f"{where}: phases.cast.ticks é a runa ('mark') mais o tempo de riscar")
        for k in ("fx_lock", "fx_cut", "fx_hit"):
            if not ev.get(k):
                err.append(f"{where}.{k}: falta (o jogador precisa ver onde dói)")
    if t == "swarm":
        mestra = ev.get("master") or {}
        _known(f"{where}.master", mestra, {"power", "fx", "fx_hit"}, err)
        _fxs(f"{where}.master", mestra, ("fx", "fx_hit"), refs)
        _fxs(where, ev, ("fx", "fx_go", "fx_hit"), refs)
        if ev.get("phase", "active") != "active" or ev.get("every") or ev.get("tick", 0):
            err.append(f"{where}: fica no tick 0 da fase 'active'")
        if not ev.get("fx") or not ev.get("fx_hit"):
            err.append(f"{where}: precisa de 'fx' (a seta) e de 'fx_hit'")
    if t == "blink":
        _fxs(where, ev, ("fx_out", "fx_path", "fx_in"), refs)
        if not ev.get("distance"):
            err.append(f"{where}.distance: falta")
    if t == "spawn_zone":
        _fxs(where, ev, ("fan_fx",), refs)
    if t == "transform_zone":
        _fxs(where, ev, ("fx",), refs)
        if not ev.get("fx") or not ev.get("mark") or not (ev.get("status") or ev.get("skills")):
            err.append(f"{where}: precisa de 'fx', 'mark' e de 'status' ou 'skills' (o que a transforma)")
        for i, e in enumerate(ev.get("then", [])):
            onde = f"{where}.then[{i}]"
            if e.get("type") not in EVENT_FIELDS:
                err.append(f"{onde}: tipo desconhecido")
                continue
            _known(onde, e, EVENT_FIELDS[e["type"]] | {"type", "id"}, err)
            _fxs(onde, e, ("fx",), refs)
            _spell(onde, e, sk, refs, err)


def event_ticks(ev, phase_len):
    """Ticks (da fase) em que o evento toca, como `TimelineEvent.fires`."""
    tick, every, until = int(ev.get("tick", 0)), int(ev.get("every", 0)), int(ev.get("until", -1))
    if every <= 0:
        return [tick] if tick < max(phase_len, 1) else []
    last = phase_len - 1 if until < 0 else min(until, phase_len - 1)
    return list(range(tick, last + 1, every))


def _zone_alive(sk, phase, t):
    """Há zona viva neste tick desta fase? (zona da fase, ou spawn_zone antes dele que ainda vale)."""
    if (sk.get("phases") or {}).get(phase, {}).get("zone"):
        return True
    for ev in sk.get("events", []):
        if ev.get("type") == "spawn_zone" and ev.get("phase", "active") == phase:
            t0, ticks = int(ev.get("tick", 0)), int(ev.get("ticks", 0))
            if t0 <= t and (ticks <= 0 or t < t0 + ticks):
                return True
    return False


def _visual_at(sk, phase, t, fxs=None):
    phases = sk.get("phases") or {}
    if _zone_alive(sk, phase, t):
        return True
    if t == 0 and phases.get(phase, {}).get("fx"):
        return True
    plen = int(phases.get(phase, {}).get("ticks", 0)) or t + 1
    #  efeito deste módulo que ainda está tocando também mostra (os punhos do Esmagar fecham antes de o dano sair)
    dura = lambda ev: max(1, fxs[ev["fx"]].clock()) if fxs and ev.get("fx") in fxs else 1          # noqa: E731
    return any(ev.get("type") == "fx" and ev.get("phase", "active") == phase
               and any(t0 <= t < t0 + dura(ev) for t0 in event_ticks(ev, plen)) for ev in sk.get("events", []))


def area_extent(res: Result, start=0):
    """Raio horizontal (percentil 90) das partículas vivas a partir do tick `start` da prévia."""
    import math
    ds = sorted(math.hypot(p[0], p[2]) for frame in res.frames[start:] for p in frame)
    return ds[int(0.9 * (len(ds) - 1))] if ds else 0.0


def skill(sk: dict, fxs: dict, sims: dict):
    """Conferência do JSON de comportamento. `fxs`: {id: Fx} deste módulo; `sims`: {id: Result}.

    Com "ranks" (docs/CLASSES_MAGO.md seção 5), cada rank é conferido inteiro; um problema que aparece só em alguns
    ranks sai com a lista deles.
    """
    if "ranks" in sk:
        return _ranked(sk, fxs, sims)
    if "forms" in sk:
        return _formed(sk, fxs, sims)
    err, warn = [], []
    if "passive" in sk:
        if sk.get("phases") or sk.get("events"):
            err.append("skill passiva não tem 'phases' nem 'events' (só soma números no personagem)")
        passive = sk["passive"]
        if not isinstance(passive, dict) or not isinstance(passive.get("stats", {}), dict):
            err.append("passive: {\"stats\": {\"mana_regen\": 1.5, ...}}")
        else:
            err += [f"passive.{k}: campo desconhecido" for k in passive if k not in PASSIVE_FIELDS]
            if passive.get("riposte"):
                refs = []
                _riposte(passive["riposte"], refs, err)
                known = set(fxs) | installed_fx()
                err += [f"{where}: efeito '{ref}' não existe" for where, ref in refs if ref not in known]
        err += [f"skill.{k}: campo desconhecido (o jogo ignoraria)" for k in sk if k not in SKILL_FIELDS]
        return err, warn
    for k in sk:
        if k not in SKILL_FIELDS:
            err.append(f"skill.{k}: campo desconhecido (o jogo ignoraria)")
    _known("cost", sk.get("cost"), COST_FIELDS, err)
    if "effect" in sk:
        err.append("skill com 'effect' é o formato antigo; a forja só escreve o V2 ('phases')")
    if sk.get("terrain") is not None:
        warn.append("skill.terrain: o terreno ainda não tem efeito no jogo (entra com o Elementalista)")
    phases = sk.get("phases") or {}
    if not phases:
        err.append("skill sem 'phases'")
    for name, ph in phases.items():
        if name not in PHASES:
            err.append(f"phases.{name}: fase desconhecida (aceita {list(PHASES)})")
            continue
        for k in ph:
            if k not in PHASE_FIELDS:
                err.append(f"phases.{name}.{k}: campo desconhecido")
    err += [f"target.{k}: campo desconhecido" for k in sk.get("target") or {} if k not in TARGET_FIELDS]
    if (sk.get("target") or {}).get("lock", "start") not in ("start", "release"):
        err.append("target.lock: use start (começo da conjuração) ou release (ao soltar)")
    #  a fase "land" começa onde o projétil cai: sem um projétil na fase ativa ela nunca começaria
    shots = [ev for ev in sk.get("events", []) if ev.get("type") == "projectile" and ev.get("phase", "active") == "active"]
    if phases.get("land") and len(shots) != 1:
        err.append(f"phases.land: precisa de exatamente um 'projectile' na fase active (tem {len(shots)})")
    known = set(fxs) | installed_fx()
    refs = []
    for name, ph in phases.items():
        refs += [(f"phases.{name}.{k}", ph[k]) for k in ("fx", "zone") if ph.get(k)]
        if ph.get("charge") is not None:
            _known(f"phases.{name}.charge", ph["charge"], CHARGE_FIELDS, err)
            _fxs(f"phases.{name}.charge", ph["charge"], ("fx_full",), refs)
            if name != "cast" or int(ph.get("ticks", 0)) < int(ph["charge"].get("min_ticks", 5)):
                err.append(f"phases.{name}.charge: só na conjuração, e ela (os ticks até encher) não pode ser menor que min_ticks")
    if sk.get("telegraph"):
        refs.append(("telegraph.fx", sk["telegraph"].get("fx")))
    for i, ev in enumerate(sk.get("events", [])):
        t = ev.get("type")
        where = f"evento {i} ({t})"
        if t not in EVENT_FIELDS:
            err.append(f"{where}: tipo desconhecido (o jogo tem {sorted(EVENT_FIELDS)})")
            continue
        for k in ev:
            if k not in EVENT_COMMON and k not in EVENT_FIELDS[t]:
                err.append(f"{where}.{k}: campo desconhecido (o jogo ignoraria)")
        if ev.get("phase", "active") not in PHASES:
            err.append(f"{where}.phase: '{ev.get('phase')}' não é fase")
        if t in ("fx", "spawn_zone") and ev.get("fx"):
            refs.append((f"{where}.fx", ev["fx"]))
        if t == "shield":
            for k in ("fx", "fx_hit", "fx_break"):
                if ev.get(k):
                    refs.append((f"{where}.{k}", ev[k]))
        _spell(where, ev, sk, refs, err)
        if t in ("dash", "weapon_strike"):
            _strike(where, ev.get("strike"), refs, err)
        if t == "dash":
            _dash(where, ev, refs, err)
        if t == "windup_strike":
            _windup(where, ev, sk, refs, err)
        if t == "gesture":
            _gesture(where, ev, sk, refs, err)
        if t == "state":
            _state(where, ev, refs, err)
        if t == "hurl":
            _hurl(where, ev, refs, err)
        if t == "leap":
            _leap(where, ev, sk, refs, err)
        if t == "anim":
            _skill_anim(f"{where}.anim", ev.get("anim") or {}, err)
        if t == "taunt":
            _taunt(where, ev, refs, err)
        if t == "projectile" and ev.get("arc") is not None:
            err += [f"{where}.arc.{k}: campo desconhecido" for k in ev["arc"] if k not in ARC_FIELDS]
            if (sk.get("target") or {}).get("type") != "ground":
                err.append(f"{where}.arc: o arco cai no ponto-alvo; use target.type 'ground'")
        if t == "projectile" and ev.get("fx"):
            refs.append((f"{where}.fx", ev["fx"]))
            if ev.get("fx_impact"):
                refs.append((f"{where}.fx_impact", ev["fx_impact"]))
            if ev.get("fx_pierce"):
                refs.append((f"{where}.fx_pierce", ev["fx_pierce"]))
    if sk.get("charge_fx"):
        refs.append(("skill.charge_fx", sk["charge_fx"]))
    if "charges" in sk and (not isinstance(sk["charges"], int) or not 1 <= sk["charges"] <= 9):
        err.append("skill.charges: inteiro de 1 a 9 (cargas guardadas; a recarga enche uma por vez)")
    for where, ref in refs:
        if ref not in known:
            err.append(f"{where}: efeito '{ref}' não existe (nem neste módulo nem em assets/oldstories/fx)")
    #  tempos compartilhados: todo dano tem visual no mesmo tick
    for i, ev in enumerate(sk.get("events", [])):
        if ev.get("type") != "damage":
            continue
        phase = ev.get("phase", "active")
        plen = int(phases.get(phase, {}).get("ticks", 0))
        ticks = event_ticks(ev, plen)
        if not ticks:
            warn.append(f"evento {i} (damage): nunca toca (fase '{phase}' tem {plen} ticks)")
            continue
        if ev.get("shape", "zone") == "zone" and not any(_zone_alive(sk, phase, t) for t in ticks):
            err.append(f"evento {i} (damage): forma 'zone' sem zona viva na fase '{phase}' (não acerta ninguém)")
            continue
        blind = [t for t in ticks if not _visual_at(sk, phase, t, fxs)]
        if blind:
            err.append(f"evento {i} (damage): sem efeito visual nos ticks {blind[:8]} da fase '{phase}' "
                       f"(o jogador precisa ver onde dói)")
    #  área visual contra área de jogo, nas zonas deste módulo
    zone_ids = {ph.get("zone") for ph in phases.values() if ph.get("zone")}
    zone_ids |= {ev.get("fx") for ev in sk.get("events", []) if ev.get("type") in ("spawn_zone", "transform_zone")}
    if sk.get("telegraph"):
        zone_ids.add(sk["telegraph"].get("fx"))
    for zid in sorted(z for z in zone_ids if z in fxs and z in sims):
        fx, res = fxs[zid], sims[zid]
        start = fx.sustain[0] if fx.sustain else 0
        decals = [l for l in fx.layers if l.get("type") == "decal"]
        if decals:
            #  a mancha no chão é a área que se lê: o maior raio dela no trecho que se repete
            a, b = fx.sustain or (0, fx.clock())
            ext = 0.0
            for l in decals:
                c = curves.Curve(l.get("radius"), 1.0)
                lo, hi = int(l.get("from", 0)), int(l.get("to", 0))
                for tk in range(max(a, lo), min(b, hi + 1)):
                    ext = max(ext, fx.radius * c.at((tk - lo) / (hi - lo) if hi > lo else 0))
        else:
            ext = area_extent(res, start)
        if fx.radius > 0 and abs(ext - fx.radius) / fx.radius > AREA_TOLERANCE:
            warn.append(f"{zid}: área visual {ext:.2f} contra raio de projeto {fx.radius:g} "
                        f"({(ext / fx.radius - 1) * 100:+.0f}%; o jogador precisa ver onde dói)")
        if not fx.sustain:
            warn.append(f"{zid}: visual de zona sem 'sustain' (toca uma vez e some enquanto a zona continua)")
    return err, warn


def _formed(sk: dict, fxs: dict, sims: dict):
    """A skill e cada forma dela por arma ("forms": {família ou "shield": {caminho: valor}}, SkillDefinition.withForms)."""
    import copy

    from . import ranks as R
    base = {k: v for k, v in sk.items() if k != "forms"}
    err, warn = skill(base, fxs, sims)
    familias = {p.stem for p in (ROOT / "src/main/resources/data/oldstories/oldstories/weapon_family").glob("*.json")}
    for arma, patch in sk["forms"].items():
        if arma != "shield" and arma not in familias:
            err.append(f"forms.{arma}: não é família de arma nem 'shield'")
            continue
        variante = copy.deepcopy(base)
        try:
            for path, valor in patch.items():
                R._set(variante, path, copy.deepcopy(valor), must_exist=False)
        except ValueError as e:
            err.append(f"forms.{arma}: {e}")
            continue
        e, w = skill(variante, fxs, sims)
        err += [f"forms.{arma}: {m}" for m in e if m not in err]
        warn += [f"forms.{arma}: {m}" for m in w if m not in warn]
    return err, warn


def _ranked(sk: dict, fxs: dict, sims: dict):
    from . import ranks as R
    err = R.shape_errors(sk["ranks"])
    if err:
        return err, []
    mx = sk["ranks"]["max"]
    found_err, found_warn = {}, {}
    base = {k: v for k, v in sk.items() if k != "ranks"}
    for r in range(1, mx + 1):
        try:
            variant = R.apply(base, sk["ranks"], r)
        except ValueError as e:
            found_err.setdefault(f"ranks: {e}", []).append(r)
            continue
        e, w = skill(variant, fxs, sims)
        for m in e:
            found_err.setdefault(m, []).append(r)
        for m in w:
            found_warn.setdefault(m, []).append(r)

    def fmt(found):
        return [m if len(rs) == mx else f"{m} (rank {', '.join(map(str, rs))})" for m, rs in found.items()]
    warn = fmt(found_warn)
    lacking = R.missing_notes(sk["ranks"])
    if lacking:
        warn.append(f"ranks: marco sem nota no rank {', '.join(lacking)} (a dica da árvore fica muda; "
                    f"escreva em ranks.notes)")
    return fmt(found_err), warn


# ---------------------------------------------------------------------------------------------- status no corpo

STATUS_FIELDS = {"tint", "fx", "icon", "head"}
TINT_FIELDS = {"color", "alpha", "below", "fade", "dirt", "cracks", "film"}


def status_fx(sid: str, sfx: dict, local: set) -> list:
    """Visual de status (seção 7; `StatusFxDefinitions` no Java). Erro para campo escrito errado, efeito que não
    existe e status fora da tag `#oldstories:visual` (o servidor não mandaria o status a ninguém)."""
    err = []
    for k in sfx:
        if k not in STATUS_FIELDS:
            err.append(f"status_fx.{k}: campo desconhecido (aceita {sorted(STATUS_FIELDS)})")
    tint = sfx.get("tint")
    if tint is not None:
        for k, v in tint.items():
            if k not in TINT_FIELDS:
                err.append(f"status_fx.tint.{k}: campo desconhecido (aceita {sorted(TINT_FIELDS)})")
        if "color" in tint and not curves.HEX.match(str(tint["color"])):
            err.append(f"status_fx.tint.color: '{tint['color']}' não é #rrggbb")
    for k in ("icon", "head"):
        if k in sfx and not isinstance(sfx[k], bool):
            err.append(f"status_fx.{k}: é true ou false")
    ref = sfx.get("fx")
    if ref and ref not in local | installed_fx():
        err.append(f"status_fx.fx: efeito '{ref}' não existe")
    tag = ROOT / "src" / "main" / "resources" / "data" / "oldstories" / "tags" / "mob_effect" / "visual.json"
    values = json.loads(tag.read_text(encoding="utf-8")).get("values", []) if tag.exists() else []
    if f"oldstories:{sid}" not in values:
        err.append(f"oldstories:{sid} não está na tag #oldstories:visual ({tag.relative_to(ROOT)}): ninguém veria")
    return err
