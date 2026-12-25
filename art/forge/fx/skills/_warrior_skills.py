"""O comportamento das skills ativas do Guerreiro e do Revide (ficha: `art/forge/fichas/guerreiro_lote.md`; eventos:
`docs/FORJA_EFEITOS_V2.md`, "Skills corporais"). Uma função por skill, que recebe o `CONST` do módulo visual:

    from forge.fx.skills import _warrior_skills as w
    def skill():
        return w.shield_bash(CONST)

Os números que o módulo visual já tem vêm do `CONST` dele; o que só o jogo usa está aqui. Efeitos e animações seguem o padrão
`<id>_<parte>`; os que fogem disso estão nas tabelas do topo.
"""
from __future__ import annotations

ONE_HAND = ("sword", "axe", "mace", "spear", "dagger")
FAMILIES = ("sword", "greatsword", "axe", "mace", "spear", "dagger", "dual_daggers", "katar")
PAIRED = ("dual_daggers", "katar")

#: o jeito de agarrar por arma (a animação `hurl_<jeito>`; `shield` = escudo na outra mão)
HURL_GRIP = {"sword": "one", "axe": "one", "mace": "one", "dagger": "one", "greatsword": "greatsword", "spear": "spear",
             "shield": "shield", "dual_daggers": "twin", "katar": "katar"}
#: o meio do corpo do mob na mão, do tick 3 ao 12: frente, altura, direita, arfagem (`python -m forge.melee.skills.hurl pega`)
_TWIN = [(1.15, .95, .16, 0), (.95, .92, -.06, -13), (.80, 1.15, -.16, -32), (.16, 1.69, -.25, -52), (.27, 1.60, -.21, -56),
         (.31, 1.57, -.19, -59), (.28, 1.62, -.22, -61), (-.03, 1.64, -.22, -62), (-.36, 1.59, -.17, -62), (1.28, 1.24, .15, -42)]
_OVERHEAD = [(1.15, .95, .16, 0), (.99, .92, -.04, -13), (.89, 1.29, -.32, -48), (-.15, 2.01, -.22, -88), (-.02, 1.93, -.18, -92),
             (.03, 1.90, -.16, -95), (0, 1.95, -.19, -97), (-.43, 1.86, 0, -98), (-.83, 1.65, .04, -98), (1.23, 1.36, .11, -78)]
HURL_HOLD = {
    "one": _OVERHEAD, "greatsword": _OVERHEAD, "spear": _OVERHEAD, "twin": _TWIN, "katar": _TWIN,
    "shield": [(1.15, .95, .16, 0), (.93, .92, -.07, -13), (.73, 1.09, -.22, -38), (.17, 1.56, -.29, -66), (.27, 1.47, -.25, -70),
               (.31, 1.43, -.24, -73), (.28, 1.48, -.26, -75), (0, 1.50, -.32, -76), (-.30, 1.48, -.28, -76), (1.27, 1.24, .15, -56)],
}
HURL_TWIST = 14          # guinada do corpo atravessado na mão, do tick 6 ao 11

#: Arrastão: (ponta da arma à frente dos pés, meio do primeiro mob à frente dos pés) (`python -m forge.melee.skills.plow ponta`)
PLOW_TIP = {"sword": (1.83, 1.95), "shield": (1.61, 1.88), "greatsword": (-1.51, .95), "axe": (1.85, 1.97), "mace": (1.43, 1.55),
            "spear": (2.02, 2.14), "dagger": (1.67, 1.79), "dual_daggers": (1.61, 1.73), "katar": (1.47, 1.59)}
PLOW_WAY = {"dual_daggers": "twin"}
PLOW_HIT = {"mace": "melee_hit_blunt", "dual_daggers": "melee_hit_dagger", "shield": "melee_hit_sword"}
#: o acerto do golpe forte nas armas em que o pesado comum ergue o chão em cada mob
STRONG_HIT = {"greatsword": "crushing_blow_hit_greatsword", "mace": "crushing_blow_hit_mace"}
PLOW_QUEUE = 0.42        # o próximo mob encosta a tantos blocos do anterior
HALF = 0.6               # meio corpo do jogador mais meio corpo do mob


def _id(name):
    return f"oldstories:{name}"


def _bones(fx, *bones, **kw):
    return [{"fx": _id(fx), "bone": f"player:{b}", **kw} for b in bones]


def _base(name, description, ident, cooldown, stamina=None, cast=0, active=1, **kw):
    out = {"name": name, "description": description, "icon": _id(f"skill_{ident}"), "cooldown_ticks": cooldown[0],
           "target": {"type": "self"}, "phases": {"active": {"ticks": active}}}
    if stamina is not None:
        out["cost"] = {"stamina": stamina if isinstance(stamina, (int, float)) else stamina[0]}
    if cast:
        out["phases"] = {"cast": {"ticks": cast, "interruptible": False}, **out["phases"]}
    return {**out, **kw}


def _ranks(values, milestones, notes):
    return {"max": 5, "values": {k: v for k, v in values.items() if isinstance(v, (list, tuple))}, "milestones": milestones,
            "notes": notes}


def _event(ident, kind, **kw):
    return {"id": ident, "phase": "active", "tick": kw.pop("tick", 0), "type": kind, **kw}


# ================================================================================================== Escudo

def shield_bash(c):
    e = "events.bash"
    return {
        **_base("Golpe de Escudo", "Um passo curto e o escudo na cara do mob: empurra, atordoa e corta o golpe que ele estiver "
                "armando. Pede escudo.", "shield_bash", c["cooldown"], c["stamina"], cast=c["hit"]),
        "events": [_event(
            "bash", "windup_strike", shape={"type": "arc", "angle": c["arc"], "range": c["range"]}, max_targets=16,
            controls=[{"push": c["push"], "max_size": "medium"}, {"stun": c["stun"][0], "max_size": "boss"}],
            shield={"power": c["power"][0], "cut_fx": _id("shield_bash_cut"), "riposte": True},
            fx=_id("shield_bash_fan"), hit_fx=_id("shield_bash_hit"),
            body={"anim": _id("bash_sword"), "windup": c["hit"], "freeze": c["freeze"], "recover": c["free"] - c["hit"],
                  "step": c["step"]})],
        "ranks": _ranks(
            {f"{e}.shield.power": c["power"], f"{e}.controls.1.stun": c["stun"], "cooldown_ticks": c["cooldown"]},
            {"3": {f"{e}.shield.silence": c["no_attack"]},
             "5": {f"{e}.shape.angle": c["arc_wide"], f"{e}.fx": _id("shield_bash_fan_wide")}},
            {"3": "Quem teve o golpe cortado não ataca por 2 segundos.", "5": "O golpe pega meia volta à sua frente."}),
        "forms": {f: {f"{e}.body.anim": _id(f"bash_{f}")} for f in ONE_HAND},
    }


def bulwark_advance(c):
    e = "events.advance"
    speed = [round(d / c["push"], 4) for d in c["distance"]]

    def anim(part, length, **kw):
        return {"id": _id(f"bulwark_{part}_sword"), "length": length, **kw}
    return {
        **_base("Avanço de Muralha", "Avança com o escudo erguido, bloqueando de graça, e leva o bando junto. Quem fica entre o "
                "escudo e uma parede é esmagado e atordoado. Pede escudo.", "bulwark_advance", c["cooldown"], c["stamina"]),
        "events": [
            _event("start_fx", "fx", fx=_id("bulwark_advance_start"), at="caster"),
            #  sem golpe próprio na chegada: quem é alcançado leva o `pass`, e quem é prensado, o `press`
            _event("advance", "dash", delay=c["plant"], speed=speed[0], distance=c["distance"][0], stop="none", trail="none",
                   fx_run=_id("bulwark_advance_push"), fx_stop=_id("bulwark_advance_stop"),
                   run_anim=anim("push", 13, loop_from=c["plant"]), strike_anim=anim("end", 8), strike_delay=1,
                   recover=c["recover"] - 1, strike={"power": 0, "shape": {"type": "arc", "angle": 90, "range": 1}},
                   carry={"max_size": "medium", "width": c["width"], "gap": round(c["gap"] - HALF, 2), "stop": True, "guard": True,
                          "touch_fx": _id("bulwark_advance_hit"), "pass": {"power": c["power"], "body": True},
                          "press": {"strike": {"power": c["press"][0], "body": True, "max_targets": 16,
                                               "controls": [{"stun": c["stun"][0], "max_size": "boss"}]},
                                    "freeze": c["press_freeze"], "fx": _id("bulwark_advance_press"), "anim": anim("press", 12)},
                          "trail": {"every": c["furrow"], "fx": [_id("bulwark_advance_furrow")], "width": c["width"]}}),
        ],
        "ranks": _ranks(
            {f"{e}.distance": c["distance"], f"{e}.speed": speed, f"{e}.carry.press.strike.power": c["press"],
             f"{e}.carry.press.strike.controls.0.stun": c["stun"], "cost.stamina": c["stamina"], "cooldown_ticks": c["cooldown"]},
            {"3": {f"{e}.carry.max_size": "large"}, "5": {f"{e}.carry.then": _id("shield_bash")}},
            {"3": "Leva também os mobs grandes.", "5": "Termina com um Golpe de Escudo de graça, se você já o aprendeu."}),
        "forms": {f: {f"{e}.run_anim.id": _id(f"bulwark_push_{f}"), f"{e}.strike_anim.id": _id(f"bulwark_end_{f}"),
                      f"{e}.carry.press.anim.id": _id(f"bulwark_press_{f}")} for f in ONE_HAND},
    }


def riposte(c):
    return {
        "name": "Revide",
        "description": "Cada golpe que você bloqueia acende uma marca no escudo, até 3, por 10 segundos. O próximo Golpe de Escudo "
                       "gasta todas e bate mais forte. Com as 3, solta um clarão que fere quem estiver à frente.",
        "icon": _id("skill_riposte"),
        "passive": {"riposte": {
            "charge_power": c["bonus"][0], "max": c["charges"], "ticks": c["last"][0],
            "marks": [_bones(f"riposte_charge_{i + 1}", f"rivet_{i + 1}") for i in range(c["charges"])],
            "spend_fx": [_id("riposte_spend_1"), _id("riposte_spend_2")],
            "flash": {"strike": {"power": c["flash"][0], "body": True, "max_targets": 16,
                                 "shape": {"type": "arc", "angle": c["arc"], "range": c["range"]}},
                      "fx": _id("riposte_flash")}}},
        "ranks": _ranks(
            {"passive.riposte.charge_power": c["bonus"], "passive.riposte.flash.strike.power": c["flash"]},
            {"3": {"passive.riposte.ticks": c["last"][2]},
             "5": {"passive.riposte.flash.strike.controls": [{"stun": c["stun5"], "max_size": "boss"}]}},
            {"3": "As marcas duram 20 segundos.", "5": "O clarão atordoa por meio segundo."}),
    }


# =============================================================================================== Sacrifício

def blood_strike(c):
    from forge.fx.skills.blood_strike import pesado
    e = "events.strike"

    def forma(f):
        hands = ("arm", "arm_off") if f in PAIRED else ("arm",)
        edges = ("edge", "edge_off") if f in PAIRED else ("edge",)
        tipo = pesado(f)["shape"]["type"]
        jato = "blood_strike_jet" if tipo == "line" else "blood_strike_sheet"
        out = {f"{e}.body.anim": _id(f"blood_{f}"), f"{e}.fx": _id(f"blood_strike_{f}"),
               f"{e}.body.prep_fx": _bones("blood_strike_arm", *hands) + _bones(f"blood_strike_edge_{f}", *edges),
               f"{e}.body.swing_fx": _bones(jato, "blade")}
        if f in STRONG_HIT:
            out[f"{e}.hit_fx"] = _id(STRONG_HIT[f])
        if f == "mace":
            out[f"{e}.wide_fx"] = _id("blood_strike_mace_wide")
        return out
    base = forma("sword")
    return {
        **_base("Golpe de Sangue", "Paga 6% da sua vida máxima, não stamina, e descarrega um golpe mais forte que o pesado da arma. A "
                "vida sai no começo: cancelar não devolve. Não sai se a vida não der.", "blood_strike", c["cooldown"],
                cast=c["windup"]),
        "cost": {"health_percent": c["life_cost"]},
        "events": [_event("strike", "windup_strike", heavy=c["power"][0], area=1, effect={"roll": True},
                          fx=base[f"{e}.fx"], mark_fx=_id("blood_strike_hit"),
                          body={"anim": base[f"{e}.body.anim"], "windup": c["windup"], "freeze": c["freeze"],
                                "recover": c["free"] - c["windup"], "exact": True, "prep_fx": base[f"{e}.body.prep_fx"],
                                "swing_fx": base[f"{e}.body.swing_fx"]})],
        "ranks": _ranks({f"{e}.heavy": c["power"], "cooldown_ticks": c["cooldown"]},
                        {"3": {"cost.refund_on_kill": True}, "5": {f"{e}.area": c["wide"]}},
                        {"3": "Se o golpe matar, a vida paga volta.", "5": "A área do golpe cresce 50%."}),
        "forms": {f: forma(f) for f in FAMILIES},
    }


def hungry_blade(c):
    from forge.fx.skills.hungry_blade import THIN

    def forma(f):
        thin = "_thin" if f in THIN else ""
        edges = ("edge", "edge_off") if f in PAIRED else ("edge",)
        return {"events.gesture.anim": _id(f"hungry_{f}"),
                "events.gesture.prep_fx": _bones(f"hungry_blade_draw{thin}", *edges) + _bones("hungry_blade_palm", "arm_off"),
                "events.state.attach": _bones(f"hungry_blade_edge{thin}", *edges),
                "events.state.land_fx": _id(f"hungry_blade_swell{thin}")}
    base = forma("sword")
    return {
        **_base("Lâmina Faminta", "Passa a mão no fio da arma. Enquanto durar, cada golpe devolve parte do dano em vida. Esquivar no "
                "gesto cancela sem custo.", "hungry_blade", c["cooldown"], c["stamina"], cast=c["gesture"]),
        "events": [
            _event("gesture", "gesture", anim=base["events.gesture.anim"], windup=c["gesture"], recover=3,
                   prep_fx=base["events.gesture.prep_fx"]),
            _event("state", "state", state="hungry_blade", ticks=c["duration"][0], heal=c["heal"][0],
                   attach=base["events.state.attach"], proc_fx=_id("hungry_blade_thread"), beat_delay=c["travel"],
                   land_fx=base["events.state.land_fx"], beat_fx=_id("hungry_blade_drink"))],
        "ranks": _ranks({"events.state.ticks": c["duration"], "events.state.heal": c["heal"], "cooldown_ticks": c["cooldown"]},
                        {"3": {"events.state.bleed": True}, "5": {"events.state.on_kill": "renew"}},
                        {"3": "O sangramento que você causa também cura.", "5": "Matar recomeça a duração."}),
        "forms": {f: forma(f) for f in FAMILIES},
    }


def last_breath(c):
    return {
        **_base("Último Suspiro", "Por alguns segundos, nenhum golpe leva sua vida abaixo de 1. No fim, você perde parte do que curou "
                "nesse tempo; essa conta nunca mata. Sai na hora, até no meio de outra ação.", "last_breath", c["cooldown"]),
        "events": [
            #  a borda sai do laço 20 ticks antes do fim: a saída dela é o último segundo
            _event("state", "state", state="last_breath", ticks=c["duration"][0], debt=c["toll"][0], fx=_id("last_breath_enter"),
                   attach=_bones("last_breath_rim", "body", early=c["last"]), proc_fx=_id("last_breath_deny"),
                   end_fx=_id("last_breath_toll")),
            _event("jolt", "anim", anim={"id": _id("breath_sword"), "length": c["jolt"]})],
        "ranks": _ranks({"events.state.ticks": c["duration"], "events.state.debt": c["toll"], "cooldown_ticks": c["cooldown"]},
                        {"3": {"events.state.damage": c["power"]}, "5": {"events.state.on_kill": "forgive"}},
                        {"3": "Você causa 15% mais dano enquanto dura.", "5": "Se matar alguém nesse tempo, não paga nada."}),
        "forms": {f: {"events.jolt.anim.id": _id(f"breath_{f}")} for f in FAMILIES},
    }


# =================================================================================================== Ímpeto

def hurl(c):
    e = "events.hurl"

    def hold(jeito):
        rows = HURL_HOLD[jeito]
        return [[*row, HURL_TWIST] if 6 <= c["grab"] + i <= 11 else list(row) for i, row in enumerate(rows)]
    fell = {"stun": c["down"], "max_size": "medium"}
    return {
        **_base("Arremesso", "Agarra o mob da frente, ergue e joga onde a mira estiver; quem ele atinge cai também. Mob grande demais "
                "leva uma ombrada. Sem ninguém para agarrar, não sai e não cobra.", "hurl", c["cooldown"], c["stamina"]),
        "events": [_event(
            "hurl", "hurl", body={"anim": _id("hurl_one"), "hold": hold("one")}, grab=c["grab"], up=c["up"], throw=c["throw"],
            recover=c["free"] - c["throw"], reach=c["reach"], gap=c["gap"], max_size="medium", distance=c["distance"][0],
            speed=c["flight"], arc=c["arc"], wall_stun=0,
            thrown={"power": c["thrown"][0], "body": True, "controls": [dict(fell)]},
            struck={"power": c["struck"][0], "body": True, "controls": [dict(fell)], "hit_fx": _id("hurl_hit")},
            shoulder={"anim": _id("hurl_shoulder"), "at": c["shoulder"], "recover": 16 - c["shoulder"], "fx": _id("hurl_shoulder"),
                      "strike": {"power": c["bash"][0], "body": True, "controls": [{"push": c["shoulder_push"], "max_size": "boss"}]}},
            fx={k: _id(f"hurl_{k}") for k in ("grab", "aim", "throw", "flight", "land", "wall")})],
        "ranks": _ranks(
            {f"{e}.distance": c["distance"], f"{e}.thrown.power": c["thrown"], f"{e}.struck.power": c["struck"],
             f"{e}.shoulder.strike.power": c["bash"], "cost.stamina": c["stamina"], "cooldown_ticks": c["cooldown"]},
            {"3": {f"{e}.wall_stun": c["wall_stun"]},
             "5": {f"{e}.max_size": "large", f"{e}.thrown.controls.0.max_size": "large"}},
            {"3": "Quem bate na parede fica atordoado por 1 segundo.", "5": "Agarra também os mobs grandes."}),
        "forms": {f: {f"{e}.body.anim": _id(f"hurl_{j}"), f"{e}.body.hold": hold(j)} for f, j in HURL_GRIP.items()},
    }


def plow(c):
    e = "events.plow"
    speed = [round(d / c["drag"], 5) for d in c["distance"]]
    start = c["plant"] + 1
    late = c["rip"] - 2                        # a animação da arrancada começa 2 ticks antes da pancada
    angle, reach = c["cone"]

    def forma(f):
        way, (ahead, mob) = PLOW_WAY.get(f, f), PLOW_TIP[f]
        blades = ("blade", "blade_off") if f in PAIRED else ("blade",)
        out = {f"{e}.run_anim.id": _id(f"plow_drag_{way}"), f"{e}.strike_anim.id": _id(f"plow_rip_{way}"),
               f"{e}.carry.gap": round(mob - HALF, 2), f"{e}.carry.trail.ahead": ahead, f"{e}.carry.tip.ahead": ahead,
               f"{e}.carry.tip.drag": _bones("plow_tip", *blades),
               f"{e}.carry.pass.hit_fx": _id(PLOW_HIT.get(f, f"melee_hit_{f}"))}
        if f in STRONG_HIT:
            out[f"{e}.strike.hit_fx"] = _id(STRONG_HIT[f])
        return out
    b = forma("sword")
    furrow = lambda deep="": [_id(f"plow_furrow{deep}_{i}") for i in range(3)]                     # noqa: E731
    return {
        **_base("Arrastão", "Crava a arma no chão e avança rasgando a terra, levando quem estiver no caminho. No fim, arranca para cima e "
                "o da frente voa junto. Mob grande leva o dano e não sai do lugar.", "plow", c["cooldown"], c["stamina"]),
        "events": [_event(
            "plow", "dash", delay=start, speed=speed[0], distance=c["distance"][0], stop="none", trail="blade",
            fx_run=_id("plow_drag"),
            run_anim={"id": b[f"{e}.run_anim.id"], "length": 8, "loop_from": c["plant"]},
            #  o corpo para no 18 com a arrancada já no tick 1 dela: a pancada (tick 2) cai no 19
            strike_anim={"id": b[f"{e}.strike_anim.id"], "length": c["free"] - late, "from": 1,
                         "sweep": {"from": 1.5, "to": 4, "up": 120, "down": 60}},
            strike_delay=1, recover=c["free"] - c["rip"],
            strike={"heavy": c["heavy"][0], "shape": {"type": "arc", "angle": angle, "range": reach}, "max_targets": 1,
                    "controls": [{"lift": c["toss"], "stun": c["stun"], "max_size": "medium"}]},
            carry={"max_size": "medium", "width": c["width"], "gap": b[f"{e}.carry.gap"], "queue": PLOW_QUEUE, "ground": True,
                   "pass": {"power": c["pass"][0], "hit_fx": b[f"{e}.carry.pass.hit_fx"]},
                   "trail": {"every": c["step"], "fx": furrow(), "width": c["width"], "ahead": b[f"{e}.carry.trail.ahead"]},
                   "tip": {"ahead": b[f"{e}.carry.tip.ahead"], "plant_at": c["plant"], "plant_fx": _id("plow_plant"),
                           "drag": b[f"{e}.carry.tip.drag"], "strike_fx": _id("plow_rip"), "land_fx": _id("plow_land")}})],
        "ranks": _ranks(
            {f"{e}.distance": c["distance"], f"{e}.speed": speed, f"{e}.carry.pass.power": c["pass"], f"{e}.strike.heavy": c["heavy"],
             "cost.stamina": c["stamina"], "cooldown_ticks": c["cooldown"]},
            {"3": {f"{e}.carry.trail.ticks": c["furrow_deep"], f"{e}.carry.trail.fx": furrow("_deep")},
             "5": {f"{e}.strike.max_targets": 16, f"{e}.carry.tip.strike_fx": _id("plow_rip_wide")}},
            {"3": "O sulco fica no chão por 3 segundos e deixa lento quem pisa nele.",
             "5": "O golpe final joga para o alto todos à sua frente."}),
        "forms": {f: forma(f) for f in PLOW_TIP},
    }


def crushing_leap(c):
    e = "events.leap"
    return {
        **_base("Salto Esmagador", "Salta até o ponto marcado e cai com a arma: quem está em volta é derrubado e jogado para fora. No ar "
                "você ainda leva dano, mas não há dano de queda.", "crushing_leap", c["cooldown"], c["stamina"]),
        "target": {"type": "ground", "range": c["distances"][0], "radius": c["radii"][0]},
        "events": [_event(
            "leap", "leap", height=c["height"], path=c["path"], again=0,
            body={"anim": _id("leap_sword"), "crouch": c["crouch"], "freeze": c["freeze"], "recover": c["free"] - c["impact"]},
            strike={"heavy": c["heavy"][0], "shape": {"type": "circle", "radius": c["radii"][0], "offset": 0}, "max_targets": 16,
                    "controls": [{"push": c["push"], "stun": c["down"], "max_size": "medium"}], "hit_fx": _id("crushing_leap_hit")},
            fx={"mark": _id("crushing_leap_mark"), "jump": _id("crushing_leap_jump"), "air": _id("crushing_leap_air"),
                "land": _id("crushing_leap_impact")})],
        "ranks": _ranks(
            {"target.range": c["distances"], "target.radius": c["radii"], f"{e}.strike.shape.radius": c["radii"],
             f"{e}.strike.heavy": c["heavy"], "cost.stamina": c["stamina"], "cooldown_ticks": c["cooldown"]},
            #  um impacto por rank: a terra que sobe vai até o raio daquele rank
            {"2": {f"{e}.fx.land": _id("crushing_leap_impact_r2")},
             "3": {f"{e}.strike.controls.0.max_size": "large", f"{e}.fx.land": _id("crushing_leap_impact_wide")},
             "4": {f"{e}.fx.land": _id("crushing_leap_impact_r4")},
             "5": {f"{e}.again": c["again"], f"{e}.fx.land": _id("crushing_leap_impact_max")}},
            {"3": "Derruba também os mobs grandes.", "5": "Pode saltar de novo em até 3 segundos, pagando só a stamina."}),
        "forms": {f: {f"{e}.body.anim": _id(f"leap_{f}")} for f in (*FAMILIES, "shield")},
    }


def unshakable(c):
    from forge.fx.skills.unshakable import EYES
    return {
        **_base("Inabalável", "Nada te atordoa, empurra, derruba, deixa lento nem corta o seu preparo. O dano continua entrando. Sai "
                "na hora, até atordoado, e solta você do que já estiver te prendendo.", "unshakable", c["cooldown"], c["stamina"],
                active=c["stomp"] + 1),
        "events": [
            _event("state", "state", state="unshakable", ticks=c["duration"][0], proc_fx=_id("unshakable_refuse"),
                   attach=[{"fx": _id("unshakable_eye"), "bone": "player:head", "at": list(eye)} for eye in EYES]),
            _event("stomp", "anim", anim={"id": _id("stomp_sword"), "length": c["free"]}),
            _event("stomp_fx", "fx", tick=c["stomp"], fx=_id("unshakable_stomp"), at="caster")],
        "ranks": _ranks(
            {"events.state.ticks": c["duration"], "cooldown_ticks": c["cooldown"]},
            {"3": {"events.state.attack_speed": round(c["attack_speed"] * 100)},
             "5": {"events.state.push": {"radius": c["push_radius"], "distance": c["push"], "max_size": "large"},
                   "events.+": _event("wave_fx", "fx", tick=c["stomp"], fx=_id("unshakable_wave"), at="caster")}},
            {"3": "Você ataca 10% mais rápido enquanto dura.", "5": "Ao ativar, empurra 2 blocos quem estiver a até 4 blocos."}),
        "forms": {f: {"events.stomp.anim.id": _id(f"stomp_{f}")} for f in (*FAMILIES, "shield")},
    }


#: as ativas e o Revide, por id
SKILLS = {f.__name__: f for f in (shield_bash, bulwark_advance, riposte, blood_strike, hungry_blade, last_breath, hurl, plow,
                                  crushing_leap, unshakable)}
