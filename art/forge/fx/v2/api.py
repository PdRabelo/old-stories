"""API Python dos efeitos V2: espelha o JSON que `com.oldstories.fx.client.FxDefinition` lê.

    fx = Fx("v2_test", name="Teste", radius=1.5)
    fx.particle("anel", at=0, burst=48, sprite="oldstories:veil_spark", blend="additive",
                shape=ring(0.4), life=(14, 20), dir="out", speed=(0.22, 0.3), ...)
    fx.sound("estalo", at=0, sound="minecraft:block.amethyst_block.chime", pitch=1.3)

- `at` é a janela da camada em ticks: `at=5` (só o tick 5) ou `at=(2, 30)` (do 2 ao 30, inclusive). Vira
  `from`/`to` no JSON (`from` é palavra reservada no Python).
- O resto dos argumentos vai **com o mesmo nome** para o JSON. Faixas `(min, max)` viram listas; curvas
  ficam como estão (ver `curves.py`).
- Efeito de zona (furacão, lamaçal, telegrafia): `sustain=(de, até)` é o trecho que se repete enquanto a zona
  existe (ticks de..até-1); quando ela some, o efeito segue do `até` ao fim (saída). `hold` é por quantos ticks a
  prévia e o `/osfx play` seguram o trecho (padrão: duas voltas). Mesmo cálculo de `FxInstance.effective`.
- Cada camada nova é um método; o vocabulário (o que cada tipo aceita) está em `SCHEMA`, que o QA usa
  para recusar campo escrito errado (o Java ignoraria em silêncio).
"""
from __future__ import annotations

import json
import math
from pathlib import Path

# ---------------------------------------------------------------------------------------------- formas

SHAPE_FIELDS = {
    #  campos que cada forma lê (em FxShape.sample); "yaw" vale para todas menos "sources"
    "point": set(),
    "ring": {"radius", "height", "arc"},
    "disc": {"radius", "inner", "arc"},
    "column": {"radius", "inner", "height", "arc"},
    "sphere": {"radius", "inner"},
    "cone": {"angle", "length"},
    "line": {"length"},
    "spiral": {"radius", "height", "arc", "turns"},
    "sources": {"radius"},
    "steps": {"radius"},
    "strikes": {"radius"},
    "body": {"height"},
}
SHAPE_DEFAULTS = {"radius": 1, "inner": 0, "height": 0, "arc": 360, "angle": 20, "length": 2, "turns": 1,
                  "yaw": 0}


def shape(kind, **kw):
    return {"kind": kind, **kw}


def body_skin(top=0):
    """A pele da entidade seguida (`BodySkin`): o modelo de verdade, na pose do quadro. Tamanho, velocidade e `offset`
    da camada crescem com o corpo (1 = jogador). `top`: só até essa fração da altura da hitbox
    (0 = o corpo todo). `dir="away"` sai pela normal da pele. Confira em `python -m forge.fx.v2.onbody`."""
    return shape("body", height=top) if top else shape("body")


def point():
    return shape("point")


def ring(radius, **kw):
    return shape("ring", radius=radius, **kw)


def disc(radius, **kw):
    return shape("disc", radius=radius, **kw)


def column(radius, height, **kw):
    return shape("column", radius=radius, height=height, **kw)


def sphere(radius, **kw):
    return shape("sphere", radius=radius, **kw)


def cone(angle, length, **kw):
    return shape("cone", angle=angle, length=length, **kw)


def line(length, **kw):
    return shape("line", length=length, **kw)


def spiral(radius, height, turns=1, **kw):
    return shape("spiral", radius=radius, height=height, turns=turns, **kw)


def sources(radius=0.3):
    """Nasce nos pontos de fonte do terreno mandados pelo servidor (5.4)."""
    return shape("sources", radius=radius)


def steps(radius=0.15):
    """Nasce nos passos de quem anda dentro do efeito (respingo no pé); `rate` vira partículas por passo."""
    return shape("steps", radius=radius)


def strikes(radius=0.2):
    """Nasce onde os raios (`bolt` com `strikes`) tocaram neste tick; `rate` vira partículas por ponto. A camada
    `bolt` precisa vir antes na lista (o QA confere)."""
    return shape("strikes", radius=radius)


# ---------------------------------------------------------------------------------------------- vocabulário

COMMON = {"type", "name", "from", "to", "essential"}

#  campo -> tipo: "num", "int", "bool", "str", "range", "curve", "color", "vec", "shape", "obj:<campos>",
#  ou um conjunto de valores aceitos
SCHEMA = {
    "particle": {
        "sprite": "str", "frames": {"life", "loop", "random"}, "frame_ticks": "num",
        "blend": {"additive", "translucent"}, "bright": "bool",
        "rate": "curve", "burst": "int", "shape": "shape", "offset": "vec", "lift": "num",
        "life": "range", "speed": "range",
        "dir": {"none", "out", "in", "up", "down", "forward", "back", "away"},
        "spread": "num", "gravity": "num", "drag": "num", "collide": "bool",
        "vortex": "obj:spin,pull,lift", "attract": "obj:point,strength",
        "turbulence": "obj:strength,scale,speed",
        "size": "curve", "size_var": "num", "color": "color", "alpha": "curve",
        "spin": "range", "roll": "bool", "ground_tint": "num", "along_path": "bool", "inherit": "num",
        "own_scale": "num",     # tamanho vezes isto na primeira pessoa de quem carrega o efeito
        "own_view": "bool",     # false: some na primeira pessoa de quem carrega o efeito
    },
    "sound": {
        "sound": "str", "every": "int", "volume": "num", "pitch": "num", "pitch_var": "num",
        "source": {"master", "music", "record", "weather", "block", "hostile", "neutral", "player",
                   "ambient", "voice"},
        "offset": "vec", "loop": "bool", "trigger": {"time", "steps"},
        "surface": {"step", "break"},
    },
    "decal": {
        "radius": "curve", "edge": "obj:noise,scale,soft", "rim": "obj:width,color",
        "search": "int", "lift": "num", "subdiv": "int", "drip": "bool",
        "passes": "passes", "prints": "obj:texture,size,life,color,alpha",
    },
    "mesh": {
        "form": {"funnel", "cylinder", "cone", "disc", "ring", "sphere"}, "segments": "int", "rings": "int",
        "radius": "curve", "height": "curve", "profile": "curve", "inner": "num", "offset": "vec",
        "spin": "num", "twist": "num", "lean": "vec2", "sway": "obj:amp,freq,speed", "ripple": "obj:amp,lobes,speed",
        "texture": "str", "repeat": "vec2", "scroll": "vec2",
        "blend": {"translucent", "additive", "emissive"}, "bright": "bool",
        "color": "color", "alpha": "curve", "fade": "vec2", "ground_tint": "num", "depth": "bool", "flat": "bool",
        "aim": "bool", "axis": "vec", "along": "curve", "move": "obj:x,y,z",
        "rim": "obj:color,strength,power", "soft": "num",
        "tether": "bool", "sag": "curve", "splay": "num", "snap": "num", "tether_at": "num",
        "squash": "vec2", "roll": "num", "clear": "vec2",
    },
    "sheet": {
        "plane": {"stand", "lay", "face"}, "radius": "curve", "width": "curve", "taper": "curve", "pivot": "num",
        "lift": "curve", "side": "curve", "along": "curve", "off": "curve", "offset": "vec", "span": "obj:from,to,soft",
        "texture": "str", "tile": "num", "scroll": "vec2", "blend": {"translucent", "additive"}, "bright": "bool",
        "color": "color", "alpha": "curve",
    },
    "block_debris": {
        "rate": "curve", "burst": "int", "pick": "obj:radius,search,plants", "life": "range", "size": "range",
        "radius": "curve", "height": "curve", "spin": "range", "tumble": "range", "alpha": "curve",
        "fallback": "str",
    },
    "ground_wave": {
        "mode": {"line", "ring"}, "edge": "num",
        "speed": "num", "start": "num", "length": "num", "width": "num", "search": "int", "lag": "num",
        "life": "num", "rise": "curve", "height": "num", "jitter": "num", "tilt": "num",
        "crack": "obj:texture,life,alpha",
    },
    "bolt": {
        "mode": {"strike", "arc", "ring"}, "count": "curve", "life": "int", "refresh": "int", "pulse": "curve",
        "reach": "num", "inner": "num", "top": "obj:height,spread", "length": "range", "bow": "num",
        "segments": "int", "jitter": "num", "branch": "obj:count,length,spread,width", "width": "vec2",
        "color": "color", "core": "color", "alpha": "curve", "flicker": "num", "strikes": "bool", "search": "int",
        "offset": "vec",
    },
    "light": {
        "texture": "str", "size": "curve", "color": "color", "alpha": "curve", "flicker": "num", "offset": "vec",
        "anchor": {"origin", "strikes", "roots"}, "depth": "bool", "spin": "num",
    },
    "screen": {
        "color": "color", "alpha": "curve", "vignette": "num", "texture": "str", "range": "vec2", "flash": "bool", "own_only": "bool",
        "from_side": "bool", "band": "num",
    },
    "hue_keep": {
        "strength": "curve", "hue": "vec2", "soft": "num", "min_sat": "num",
    },
    "ribbon": {
        "age": "num", "max_length": "num", "min_step": "num", "width": "curve", "color": "color", "alpha": "curve",
        "texture": "str", "uv_length": "num", "scroll": "num", "blend": {"translucent", "additive"}, "bright": "bool",
        "offset": "vec", "smooth": "bool",
    },
    "blade": {
        "age": "num", "inner": "num", "outer": "num", "color": "color", "alpha": "curve", "texture": "str",
        "blend": {"translucent", "additive"}, "bright": "bool", "demo": "obj:height,radius,from_deg,to_deg",
        "line": "num", "grow": "curve", "own_scale": "num", "lift": "num", "smooth": "bool", "arc": "bool", "edge": "num",
    },
    "camera_shake": {
        "intensity": "curve", "pulse": "obj:every,decay,floor", "range": "vec2", "freq": "num", "roll": "num",
    },
}

#  campos de cada passe do decalque (o QA confere cada um)
PASS_FIELDS = {"texture": "str", "tile": "num", "scroll": "vec2", "color": "color", "alpha": "curve",
               "rim": {"none", "tint", "fade"}, "blend": {"translucent", "additive"}, "map": {"world", "local", "forward"},
               "spin": "num", "flicker": "num"}


def _plain(v):
    if isinstance(v, tuple):
        return [_plain(x) for x in v]
    if isinstance(v, list):
        return [_plain(x) for x in v]
    if isinstance(v, dict):
        return {k: _plain(x) for k, x in v.items()}
    if isinstance(v, float):
        return round(v, 6)
    return v


def ground_wave_tail(l):
    """`FxGroundWaveLayer.tail`: até a última coluna assentar e a rachadura dela sumir."""
    speed = max(0.05, float(l.get("speed", 1.0)))
    start = max(0.0, float(l.get("start", 1.0)))
    length = max(start, float(l.get("length", 10.0)))
    width = min(8.0, max(0.0, float(l.get("width", 1.5))))
    crack = l.get("crack")
    crack_life = max(1.0, float(crack.get("life", 40))) if crack else 0.0
    if l.get("mode", "line") == "ring":
        return math.ceil((length - start) / speed + max(1.0, float(l.get("life", 10))) + crack_life)
    return math.ceil((length - start) / speed + max(0.0, float(l.get("lag", 0))) * (width + 0.5)
                     + max(1.0, float(l.get("life", 10))) + crack_life)


class Fx:
    """Um efeito V2 (vira `assets/oldstories/fx/<ident>.json`)."""

    def __init__(self, ident, name, radius=1.0, length=None, namespace="oldstories", sustain=None, hold=None,
                 steps=None, turn=False, bone_at=None):
        self.ident, self.name, self.radius, self.length = ident, name, radius, length
        self.namespace = namespace
        self.sustain = tuple(int(x) for x in sustain) if sustain else None
        self.hold = hold
        self.turn = turn              # preso a alguém: a frente gira com o corpo dele (padrão: a de quando nasceu)
        self.bone_at = bone_at        # preso a um osso: a origem a esta fração do caminho até a ponta (padrão 1)
        self.steps = steps            # {"stride": 0.8, "reach": 1.0}: passos de quem anda dentro (FxInstance)
        self.layers: list[dict] = []

    @property
    def id(self):
        return f"{self.namespace}:{self.ident}"

    def layer(self, type_, name, at=0, **kw):
        frm, to = (at, at) if isinstance(at, (int, float)) else at
        d = {"type": type_, "name": name, "from": int(frm), "to": int(to)}
        d.update({k: v for k, v in kw.items() if v is not None})
        self.layers.append(_plain(d))
        return self

    def particle(self, name, at=0, **kw):
        return self.layer("particle", name, at, **kw)

    def sound(self, name, at=0, **kw):
        return self.layer("sound", name, at, **kw)

    def decal(self, name, at=0, **kw):
        """Mancha no chão que segue o relevo (FxDecalLayer): `passes` é uma lista de dicts (textura, tile, rolagem,
        cor, alfa, rim); as texturas moram em `textures/fx/<nome>.png` (o `world_textures()` do módulo)."""
        return self.layer("decal", name, at, **kw)

    def mesh(self, name, at=0, **kw):
        """Geometria procedural texturizada (FxMeshLayer): funil, cilindro, cone, disco, anel, esfera, com giro,
        torção, balanço, ondulação e UV correndo. A textura mora em `textures/fx/<nome>.png` (`world_textures()`).
        `lean` [x, z] (tubos e esfera): quantos blocos o topo cai para a frente e para a direita (× altura^1,5: curva
        de garra, não poste torto).
        Malha deitada: `axis` [x, y, z] é para onde a altura dela aponta, na base do efeito; `aim=True` faz a altura apontar para a
        direção 3D viva do efeito (projétil: a velocidade; preso a alguém: o olhar; solto: a direção do pacote), para cima e para
        baixo também. `along` (curva, blocos) desliza a malha no próprio eixo e `move` {x, y, z} (curvas, blocos) soma ao
        `offset` no tempo da camada: a peça que voa até o lugar dela. Exemplo: `stone_lance.py`. Na prévia, `motion["aim"]`.
        **Volume** (tubos e esfera): `rim` {color, strength, power} acende a silhueta pelo ângulo da câmera e `soft` (0..1) a apaga
        (fumaça grossa). Sem um dos dois, malha lisa de cor escura lê como recorte de papel (crítica do usuário aos espinhos da
        sombra, 2026-12-25). Corpo curvo: `lean` + `sway`, `profile` que afina, 8 segmentos ou mais.
        **Corda** (`tether=True`, com `"tether": true` no cue de osso): vai do osso até o peito do alvo, quadro a quadro; `height` é
        a fração do caminho (1 chega), `sag` a barriga em blocos, `splay` espalha a chegada, `snap` a distância em que arrebenta, `tether_at` a altura
        da chegada (0,62 peito, 0,9 olhos).
        Exemplo: os fios da garra em `shade_blows.py`. Num efeito de linha inteira (`air_fx` do passo ou do corte de chefe) a corda vai de uma
        ponta à outra da linha.
        **Rasgo** (`squash` [x, z], `roll`): achata a seção do tubo; com `profile` de lente e `squash=(1, 0.2)`, um corte no ar que tem
        barriga visto de lado. Exemplo: `champion_rift.py`.
        **Perto dos olhos** (`clear` [some, inteira], blocos): a peça apaga com a câmera perto da origem do efeito; use em todo acerto no corpo
        do alvo, senão a marca vira uma tábua na tela de quem apanhou."""
        return self.layer("mesh", name, at, **kw)

    def sheet(self, name, at=0, **kw):
        """Folha fina esticada ao longo da linha do efeito (`SheetLayer` em `sim.py`, `FxSheetLayer` no jogo): origem no meio, raio =
        meio comprimento. Exemplo: `ley_line.py`."""
        return self.layer("sheet", name, at, **kw)

    def block_debris(self, name, at=0, **kw):
        """Pedaços com a textura do chão do lugar (FxDebrisLayer), em órbita em volta do eixo do efeito. Na prévia,
        cubos da cor `PREVIEW["ground"]`."""
        return self.layer("block_debris", name, at, **kw)

    def ground_wave(self, name, at=0, **kw):
        """O chão de verdade subindo numa onda que corre para a frente (FxGroundWaveLayer, o Tremor): o modelo do
        próprio bloco de cada coluna, na grade, erguido e tombando quando a crista passa; rachadura opcional no topo
        (`crack.texture` em `textures/fx/`). `mode="ring"`: a onda sai da origem para todos os lados, de `start` a
        `length` blocos, a altura caindo até `edge` (fração) na borda e o tombo para fora; `width` e `lag` não valem.
        Na prévia, cubos da cor `PREVIEW["ground"]` em chão plano."""
        return self.layer("ground_wave", name, at, **kw)

    def bolt(self, name, at=0, **kw):
        """Raio procedural (FxBoltLayer): `mode` strike (céu ao chão), arc (arco no chão) ou ring (corre pelo anel);
        fica `life` ticks em cada lugar e refaz a forma a cada `refresh`. Com `strikes`, os pontos onde toca alimentam
        a forma `strikes()` e as luzes com `anchor="strikes"` que vêm depois na lista."""
        return self.layer("bolt", name, at, **kw)

    def light(self, name, at=0, **kw):
        """Clarão (FxLightLayer): sprite aditivo virado para a câmera (`textures/fx/<texture>.png`, preto onde é
        transparente), `size` em blocos; `anchor="strikes"` põe uma luz em cada ponto onde um raio tocou."""
        return self.layer("light", name, at, **kw)

    def screen(self, name, at=0, **kw):
        """Sobreposição na tela de quem está perto (FxScreenLayer): cor, alfa, vinheta (textura esticada) e `range`
        [cheio, some] em blocos. `flash=True` marca clarão: a opção "reduzir clarões" corta a camada.
        `own_only=True`: só na tela de quem carrega o efeito, em qualquer câmera (a distância não conta).
        `from_side=True`: aviso de fora da vista; a textura (pintada para a borda ESQUERDA, 64x64) entra pelo lado em que a origem
        está e some quando ela está na tela; `band` = largura, em fração da altura da tela."""
        return self.layer("screen", name, at, **kw)

    def hue_keep(self, name, at=0, **kw):
        """Tira as cores da tela, menos as de uma faixa de matiz (FxHueKeepLayer, pós-processamento), só na tela de quem
        carrega o efeito, em qualquer câmera. `strength` 0..1 ao longo da camada (a entrada e a saída são dela), `hue`
        [de, até] em graus (0 vermelho, 120 verde, 240 azul; pode cruzar o 360), `soft` graus de queda fora da faixa,
        `min_sat` a saturação abaixo da qual a cor sai mesmo dentro dela. As camadas `screen` ficam por cima, com cor."""
        return self.layer("hue_keep", name, at, **kw)

    def camera_shake(self, name, at=0, **kw):
        """Tremor de câmera (FxShakeLayer): `intensity` em graus, `pulse` {every, decay, floor}, `range` [cheio, some]
        em blocos, `freq` (Hz) e `roll`. Vezes a opção "tremor de câmera" do cliente."""
        return self.layer("camera_shake", name, at, **kw)

    def ribbon(self, name, at=0, **kw):
        """Fita que segue o caminho andado (FxRibbonLayer): tira virada para a câmera da posição de agora para trás,
        até `age` ticks e `max_length` blocos; `width`, `color` e `alpha` ao longo dela (0 cabeça, 1 cauda); textura
        em `textures/fx/<nome>.png` com `uv_length` blocos por repetição e `scroll` repetições/tick. Só se lê numa
        instância que anda (projétil, zona, osso): na prévia, `PREVIEW["motion"]`. `smooth=True`: curva pelos pontos, sem quina
        (use sempre que ela for presa a um osso que gira)."""
        return self.layer("ribbon", name, at, **kw)

    def blade(self, name, at=0, **kw):
        """Rastro de lâmina (FxBladeLayer, R5 do Campeão Caído): a faixa entre o punho e a ponta do osso a que o
        efeito está preso, amostrada a cada quadro, de agora para trás até `age` ticks; `inner`/`outer` = frações do
        pivô até a ponta; `color`/`alpha` na idade (0 agora, 1 `age` atrás); textura com `u` do punho à ponta e `v` na
        idade. Sem osso (prévia, /osfx play), varre o `demo` {height, radius, from_deg, to_deg}.

        `line` (largura em blocos): em vez do rastro, uma tira virada para a câmera em cima do osso como ele está agora,
        de `inner` até `inner + (outer - inner) * grow`; `grow`, `color` e `alpha` na vida da camada (0..1); textura com
        `u` do punho à ponta e `v` na largura. É o que fica no fio de uma arma parada. `lift` (blocos) puxa a tira para a
        câmera: 0,1 na arma e 0,2 no braço, senão ela some dentro da peça. `smooth=True`: borda redonda em giro rápido (use em todo rastro novo).
        `arc=True`: o `v` da textura corre no comprimento do arco, não na idade: a textura desenha a lua do corte já no quadro do impacto.
        `edge` (blocos): em vez do leque, só o caminho da ponta, numa fita virada para a câmera: o corte que vem reto em quem olha não some."""
        return self.layer("blade", name, at, **kw)

    # ------------------------------------------------------------------ medidas (mesma conta do Java)

    def clock(self):
        """Ticks em que as camadas recebem o relógio (`FxDefinition.length`)."""
        last = max((l.get("to", l.get("from", 0)) for l in self.layers), default=0)
        return max(last + 1, self.length or 0)

    def held(self):
        """Ticks de sustentação na prévia (`hold`; padrão duas voltas, como o Java)."""
        if not self.sustain:
            return 0
        a, b = self.sustain
        return int(self.hold) if self.hold is not None else 2 * (b - a)

    def playtime(self):
        """Ticks absolutos que a prévia toca: o relógio, mais as voltas da sustentação segurada."""
        if not self.sustain:
            return self.clock()
        b = self.sustain[1]
        return b + self.held() + (self.clock() - b)

    def effective(self, k, release=None):
        """Tick absoluto -> (tick do efeito, volta). Espelho de `FxInstance.effective` (release = tick absoluto
        em que a zona sumiu; None = o da prévia, `até + hold`)."""
        if not self.sustain:
            return k, 0
        a, b = self.sustain
        rel = b + self.held() if release is None else release
        if k < b:
            return (k, 0) if k < rel else (b + (k - rel), 0)     # solto antes do fim do trecho: pula para a saída
        r = max(rel, b)
        if k < r:
            return a + (k - a) % (b - a), (k - a) // (b - a)
        return b + (k - r), 0

    def uses_steps(self):
        """Alguma camada usa passos (mesma regra do `FxDefinition.usesSteps`)."""
        for l in self.layers:
            if l["type"] == "particle" and (l.get("shape") or {}).get("kind") == "steps":
                return True
            if l["type"] == "sound" and l.get("trigger") == "steps":
                return True
            if l["type"] == "decal" and l.get("prints"):
                return True
        return False

    def drawn_tail(self):
        """Ticks a mais que a instância vive para as camadas desenhadas por ela (`FxDefinition.drawnTail`)."""
        out = 0
        for l in self.layers:
            if l["type"] == "block_debris":
                life = l.get("life", 40)
                hi = life if isinstance(life, (int, float)) else max(life)
                out = max(out, math.ceil(hi))
            if l["type"] == "ground_wave":
                out = max(out, ground_wave_tail(l))
            if l["type"] == "ribbon":
                out = max(out, math.ceil(max(0.25, float(l.get("age", 2)))) + 1)
            if l["type"] == "blade":
                out = max(out, math.ceil(max(0.25, float(l.get("age", 4)))) + 1)
        return out

    def tail(self):
        out = 0
        for l in self.layers:
            if l["type"] in ("particle", "block_debris"):
                life = l.get("life", 20 if l["type"] == "particle" else 40)
                hi = life if isinstance(life, (int, float)) else max(life)
                out = max(out, math.ceil(hi))
        return out

    def json(self):
        d = {"name": self.name, "radius": self.radius}
        if self.length:
            d["length"] = self.length
        if self.sustain:
            d["sustain"] = list(self.sustain)
            if self.hold is not None:
                d["hold"] = int(self.hold)
        if self.steps:
            d["steps"] = _plain(self.steps)
        if self.turn:
            d["turn"] = True
        if self.bone_at is not None:
            d["bone_at"] = self.bone_at
        d["layers"] = self.layers
        return d

    def text(self):
        """JSON legível: uma camada por bloco, curvas e listas curtas numa linha só."""
        head = {k: v for k, v in self.json().items() if k != "layers"}
        lines = ["{"]
        for k, v in head.items():
            lines.append(f"  {json.dumps(k)}: {json.dumps(v, ensure_ascii=False)},")
        lines.append('  "layers": [')
        body = []
        for layer in self.layers:
            items = [f"{json.dumps(k)}: {json.dumps(v, ensure_ascii=False)}" for k, v in layer.items()]
            rows, row = [], ""
            for it in items:
                if row and len(row) + len(it) > 100:
                    rows.append(row.rstrip())
                    row = ""
                row += it + ", "
            rows.append(row.rstrip(", "))
            body.append("    {" + "\n     ".join(rows) + "}")
        lines.append(",\n".join(body))
        lines.append("  ]")
        lines.append("}")
        return "\n".join(lines) + "\n"

    def write(self, path: Path):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(self.text(), encoding="utf-8")
