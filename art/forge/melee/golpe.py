"""Autoria das animações de golpe do jogador (docs/COMBATE_CORPO_A_CORPO.md 15.2).

Um golpe é uma lista de quadros-chave em ticks, casada com as fases do golpe no ``weapon_family`` (preparo, ativo,
recuperação). Cada chave dá alguns canais; o que a chave não dá segue o vizinho. Entre chaves: giro pelo caminho
mais curto (quaternião), posição em linha reta, com a curva de aceleração da chave que FECHA o trecho (como o
GeckoLib). Depois, o cozimento a 40 quadros por segundo achata a hierarquia (quadril → tronco → braços e cabeça) nas
peças soltas do modelo do jogo e escreve o arquivo que a Player Animation Library lê.

Espaço de autoria (rig.py): +Y para cima, o jogador olha para −Z, +X é a direita dele. Ângulos em graus:
  pitch +  = inclina para a frente;  yaw + = gira para a direita;  roll + = tomba para a direita.

Canais de uma chave:
  quadril=(pitch, yaw, roll)    giro do corpo inteiro em volta do quadril (o osso body da biblioteca)
  quadril_pos=(x, y, z)         deslocamento do corpo inteiro (pixels; z − = para a frente, y − = abaixa)
  tronco=(pitch, yaw, roll)     o tronco em volta da cintura; braços e cabeça vão junto
  cabeca=(pitch, yaw, roll)     relativo ao tronco (sem chave: a cabeça olha para onde o jogador olha)
  mao_d / mao_e=(x, y, z)       para onde o braço aponta, no espaço do tronco (direção, não ponto)
  lamina_d / lamina_e=(x, y, z) para onde a lâmina aponta (gira o braço em volta dele mesmo)
  braco_d / braco_e=(pitch, yaw, roll)  o braço por ângulo, em vez de mão + lâmina
  perna_d / perna_e=(pitch, yaw, roll)  sem chave nenhuma, as pernas andam como no jogo
  item_d=(x, y, z)              o pulso à mão: valores crus do osso right_item (graus); sem isso, o pulso dobra
                                sozinho (até 80°) para a lâmina chegar aonde a chave pede
  giro_d=(graus,)               a arma roda na mão em volta do próprio cabo, por cima do pulso (0 = como fica parada;
                                180 = o outro lado na frente). Punho e ponta não saem do lugar.
"""
from __future__ import annotations

import json
import math
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

from ..color import ROOT
from ..render import EASINGS, ease, rx, ry, rz
from . import rig

FAMILIAS = ROOT.parent / "src" / "main" / "resources" / "data" / "oldstories" / "oldstories" / "weapon_family"
SAIDA = ROOT.parent / "src" / "main" / "resources" / "assets" / "oldstories" / "player_animations"
FPS = 40
SUB_GIRO = 4        # a arma rodando no cabo passa perto da trava dos ângulos: 4x mais quadros no osso do item

HIP = np.array([0.0, 12.0, 0.0])            # a cintura (giro do tronco), espaço A
ROOT_PIVOT = np.array([0.0, 0.75 / (rig.MODEL_SCALE / 16.0), 0.0])   # o pivô do osso body (0,75 bloco)
NECK = rig.part_to_a(rig.PARTS["torso"][0])
SHOULDER = {"d": rig.part_to_a(rig.PARTS["right_arm"][0]), "e": rig.part_to_a(rig.PARTS["left_arm"][0])}
LEG = {"d": rig.part_to_a(rig.PARTS["right_leg"][0]), "e": rig.part_to_a(rig.PARTS["left_leg"][0])}

AVISOS: set = set()

ROT_CANAIS = ("quadril", "tronco", "cabeca", "braco_d", "braco_e", "perna_d", "perna_e")
VEC_CANAIS = ("quadril_pos", "mao_d", "mao_e", "lamina_d", "lamina_e", "item_d", "giro_d")


def rot_a(pitch=0.0, yaw=0.0, roll=0.0):
    """O giro (pitch, yaw, roll) em graus no espaço A: yaw por fora, depois pitch, depois roll."""
    return (ry(math.radians(-yaw)) @ rx(math.radians(-pitch)) @ rz(math.radians(-roll)))[:3, :3]


def _unit(v):
    v = np.asarray(v, float)
    n = np.linalg.norm(v)
    return v / n if n > 1e-9 else v


def _axis_angle(axis, ang):
    axis = _unit(axis)
    x, y, z = axis
    c, s, C = math.cos(ang), math.sin(ang), 1 - math.cos(ang)
    return np.array([[c + x * x * C, x * y * C - z * s, x * z * C + y * s],
                     [y * x * C + z * s, c + y * y * C, y * z * C - x * s],
                     [z * x * C - y * s, z * y * C + x * s, c + z * z * C]])


def _align(a, b):
    """O menor giro que leva a direção a para b."""
    a, b = _unit(a), _unit(b)
    v = np.cross(a, b)
    c = float(np.dot(a, b))
    if np.linalg.norm(v) < 1e-9:
        if c > 0:
            return np.eye(3)
        perp = _unit(np.cross(a, [1, 0, 0] if abs(a[0]) < 0.9 else [0, 0, 1]))
        return _axis_angle(perp, math.pi)
    return _axis_angle(v, math.atan2(np.linalg.norm(v), c))


# a lâmina no braço em repouso (espaço A, a partir do ombro), mão direita e esquerda
def _blade_rest(left):
    g, t = rig.blade_in_arm(left)
    return _unit(rig.FLIP @ (t - g))


BLADE_REST = {"d": _blade_rest(False), "e": _blade_rest(True)}
_g, _t = rig.blade_in_arm(False, rig.STAFF, rig.STAFF_GRIP, rig.STAFF_TIP)
BLADE_REST["cajado"] = _unit(rig.FLIP @ (_t - _g))      # o cajado na mão direita (Golpe.EMPUNHA)
ARM_DOWN = np.array([0.0, -1.0, 0.0])


def arm_from_aim(hand, blade, side="d"):
    """O giro do braço (espaço do tronco, A) que aponta a mão para ``hand`` e, girando o braço em volta dele mesmo,
    a lâmina o mais perto de ``blade``."""
    h = _unit(hand)
    R = _align(ARM_DOWN, h)
    if blade is None:
        return R
    b1 = R @ BLADE_REST[side]
    want = _unit(blade)
    p1 = b1 - h * np.dot(b1, h)
    p2 = want - h * np.dot(want, h)
    if np.linalg.norm(p1) < 1e-6 or np.linalg.norm(p2) < 1e-6:
        return R
    p1, p2 = _unit(p1), _unit(p2)
    ang = math.atan2(np.dot(np.cross(p1, p2), h), np.dot(p1, p2))
    return _axis_angle(h, ang) @ R


# o espaço da mão (depois de Rx(−90)·Ry(180) no braço): onde o pulso (osso do item) gira
Q_HAND = (rx(math.radians(-90)) @ ry(math.radians(180)))[:3, :3]
PULSO_MAX = math.radians(80)


def _blade_hand(side):
    """A lâmina no espaço da mão, sem pulso (a exibição do item aplicada ao sprite)."""
    left = side == "e"
    d = rig.item_display(rig.HANDHELD_LEFT if left else rig.HANDHELD, left)[:3, :3]
    return _unit(d @ (rig.TIP_ITEM - rig.GRIP_ITEM))


BLADE_HAND = {"d": _blade_hand("d"), "e": _blade_hand("e"),
              "cajado": _unit(rig.item_display(rig.STAFF)[:3, :3] @ (rig.STAFF_TIP - rig.STAFF_GRIP))}


def pulso(R_arm_a, blade, side="d", maximo=None):
    """O giro do pulso (espaço da mão) que leva a lâmina de onde o braço deixou até ``blade`` (até 80°)."""
    if blade is None:
        return np.eye(3)
    Rp = rig.rot_part_from_a(R_arm_a)
    alvo = _unit((Rp @ Q_HAND).T @ (rig.FLIP @ _unit(blade)))
    b0 = BLADE_HAND[side]
    ang = math.acos(max(-1.0, min(1.0, float(np.dot(b0, alvo)))))
    if ang < 1e-6:
        return np.eye(3)
    eixo = np.cross(b0, alvo)
    if np.linalg.norm(eixo) < 1e-9:
        return np.eye(3)
    return _axis_angle(eixo, min(ang, maximo or PULSO_MAX))


def giro_no_cabo(Rw, graus):
    """A arma roda ``graus`` em volta do próprio cabo: o pulso novo e a posição do osso (pixels). O osso gira em volta
    da origem da mão, e o cabo passa ao lado dela: a posição desfaz esse desvio."""
    disp = rig.item_display()
    eixo = _unit(disp[:3, :3] @ (rig.TIP_ITEM - rig.GRIP_ITEM))
    centro = disp[:3, 3] / rig.PX                       # o centro do item, um ponto da linha do cabo
    S = _axis_angle(eixo, math.radians(graus))
    p = Q_HAND @ Rw @ (centro - S @ centro)
    return Rw @ S, [p[0], -p[1], p[2]]


def item_pal(Rw, prev=None):
    """O pulso → valores do osso right_item/left_item (graus): a biblioteca gira Rz(−y)·Ry(−z)·Rx(−x).
    prev = os valores do quadro anterior: escolhe a solução mais perto deles (giros grandes)."""
    if prev is not None:
        prev = np.radians([-prev[0], -prev[2], -prev[1]])
    e = rig.euler_zyx(Rw, prev)
    return [-math.degrees(e[0]), -math.degrees(e[2]), -math.degrees(e[1])]


# ---------------------------------------------------------------------------------------------------- quaterniões

def quat(R):
    R = np.asarray(R, float)
    t = np.trace(R)
    if t > 0:
        s = math.sqrt(t + 1.0) * 2
        q = [0.25 * s, (R[2, 1] - R[1, 2]) / s, (R[0, 2] - R[2, 0]) / s, (R[1, 0] - R[0, 1]) / s]
    elif R[0, 0] > R[1, 1] and R[0, 0] > R[2, 2]:
        s = math.sqrt(1.0 + R[0, 0] - R[1, 1] - R[2, 2]) * 2
        q = [(R[2, 1] - R[1, 2]) / s, 0.25 * s, (R[0, 1] + R[1, 0]) / s, (R[0, 2] + R[2, 0]) / s]
    elif R[1, 1] > R[2, 2]:
        s = math.sqrt(1.0 + R[1, 1] - R[0, 0] - R[2, 2]) * 2
        q = [(R[0, 2] - R[2, 0]) / s, (R[0, 1] + R[1, 0]) / s, 0.25 * s, (R[1, 2] + R[2, 1]) / s]
    else:
        s = math.sqrt(1.0 + R[2, 2] - R[0, 0] - R[1, 1]) * 2
        q = [(R[1, 0] - R[0, 1]) / s, (R[0, 2] + R[2, 0]) / s, (R[1, 2] + R[2, 1]) / s, 0.25 * s]
    q = np.array(q)
    return q / np.linalg.norm(q)


def mat(q):
    w, x, y, z = q
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                     [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                     [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])


def slerp(a, b, u):
    d = float(np.dot(a, b))
    if d < 0:
        b, d = -b, -d
    if d > 0.9995:
        q = a + u * (b - a)
        return q / np.linalg.norm(q)
    th = math.acos(d)
    return (math.sin((1 - u) * th) * a + math.sin(u * th) * b) / math.sin(th)

# ---------------------------------------------------------------------------------------------------- o golpe

@dataclass
class Chave:
    t: float                 # ticks
    canais: dict
    ease: str = "easeInOutSine"


@dataclass
class Golpe:
    nome: str                # sword_1, sword_heavy, sword_charge
    familia: str
    indice: int | None       # 0.. sequência, -1 pesado, None carga
    chaves: list = field(default_factory=list)
    loop_desde: float | None = None   # carga: volta para este tick em loop
    duracao: float | None = None      # carga: o fim do loop
    nota: str = ""

    PULSO = PULSO_MAX
    EMPUNHA = {"d": "d", "e": "e"}      # como cada mão segura: a chave de BLADE_REST/BLADE_HAND (o cajado troca a direita)

    def __post_init__(self):
        self.W = self.A = self.R = 0
        if self.indice is not None:
            fam = json.loads((FAMILIAS / f"{self.familia}.json").read_text(encoding="utf-8"))
            mv = fam["heavy"] if self.indice < 0 else fam["combo"][self.indice]
            self.W, self.A, self.R = mv["windup"], mv["active"], mv["recover"]
            self.golpe_nome = mv.get("name", "")
            self.forma = mv.get("shape", {})
            self.offhand = mv.get("offhand")       # adagas duplas: a mão esquerda acerta ``delay`` ticks depois
            self.strikes = mv.get("strikes", 1)
        else:
            self.golpe_nome = "carga"
            self.forma = {}
            self.offhand = None
            self.strikes = 1

    # tempo por fase: p("w", 0.5) = metade do preparo; "a" ativo; "r" recuperação
    def p(self, fase, frac=1.0):
        base = {"w": 0, "a": self.W, "r": self.W + self.A}[fase]
        dur = {"w": self.W, "a": self.A, "r": self.R}[fase]
        return base + dur * frac

    @property
    def fim(self):
        return self.duracao if self.indice is None else self.W + self.A + self.R

    def chave(self, t, ease="easeInOutSine", **canais):
        for k in canais:
            if k not in ROT_CANAIS and k not in VEC_CANAIS:
                raise ValueError(f"{self.nome}: canal desconhecido {k}")
        if ease.lower() not in EASINGS:
            raise ValueError(f"{self.nome}: curva desconhecida {ease}")
        self.chaves.append(Chave(float(t), canais, ease))
        return self

    # --- amostra ---

    def _canal(self, nome, t):
        ks = sorted((k for k in self.chaves if nome in k.canais), key=lambda k: k.t)
        if not ks:
            return None
        if t <= ks[0].t:
            return ks[0].canais[nome], ks[0].canais[nome], 0.0
        for a, b in zip(ks, ks[1:]):
            if t <= b.t:
                u = (t - a.t) / max(1e-9, b.t - a.t)
                return a.canais[nome], b.canais[nome], ease(b.ease, u)
        return ks[-1].canais[nome], ks[-1].canais[nome], 0.0

    def _rot(self, nome, t):
        s = self._canal(nome, t)
        if s is None:
            return None
        a, b, u = s
        return mat(slerp(quat(rot_a(*a)), quat(rot_a(*b)), u))

    def _vec(self, nome, t):
        s = self._canal(nome, t)
        if s is None:
            return None
        a, b, u = s
        return np.asarray(a, float) * (1 - u) + np.asarray(b, float) * u

    def _braco(self, side, t):
        """(giro local do braço, giro do pulso): por ângulo (pulso solto), ou por mão + lâmina, resolvidos chave a
        chave e interpolados no giro."""
        if self._canal(f"braco_{side}", t) is not None:
            return self._rot(f"braco_{side}", t), None
        ks = sorted((k for k in self.chaves if f"mao_{side}" in k.canais), key=lambda k: k.t)
        if not ks:
            return None, None

        def resolve(k):
            lam = k.canais.get(f"lamina_{side}")
            if lam is None:      # a lâmina mais recente até essa chave
                prev = [c for c in self.chaves if c.t <= k.t and f"lamina_{side}" in c.canais]
                lam = max(prev, key=lambda c: c.t).canais[f"lamina_{side}"] if prev else None
            if lam is not None:
                ang = math.degrees(math.acos(max(-1.0, min(1.0, float(np.dot(_unit(k.canais[f"mao_{side}"]),
                                                                              _unit(lam)))))))
                if ang < 12 or ang > 168:
                    AVISOS.add(f"{self.nome} t={k.t:g}: mão e lâmina a {ang:.0f}° (a lâmina sai de lado do braço: "
                               f"o pulso só alcança 10° a 170°)")
            pega = self.EMPUNHA[side]
            Ra = arm_from_aim(k.canais[f"mao_{side}"], lam, pega)
            return quat(Ra), quat(pulso(Ra, lam, pega, self.PULSO))

        if t <= ks[0].t:
            qa, qw = resolve(ks[0])
            return mat(qa), mat(qw)
        for a, b in zip(ks, ks[1:]):
            if t <= b.t:
                u = ease(b.ease, (t - a.t) / max(1e-9, b.t - a.t))
                (a1, w1), (a2, w2) = resolve(a), resolve(b)
                return mat(slerp(a1, a2, u)), mat(slerp(w1, w2, u))
        qa, qw = resolve(ks[-1])
        return mat(qa), mat(qw)

    def amostra(self, t):
        """A pose em A no tick t: {"root": (R, pos), peça: (R_A, origem_A)}; peças sem chave ficam de fora."""
        out = {}
        Rq = self._rot("quadril", t)
        pq = self._vec("quadril_pos", t)
        if Rq is not None or pq is not None:
            out["root"] = (Rq if Rq is not None else np.eye(3), pq if pq is not None else np.zeros(3))
        Rt = self._rot("tronco", t)
        tem_bracos = any(self._canal(c, t) is not None for c in ("mao_d", "mao_e", "braco_d", "braco_e"))
        if Rt is not None or tem_bracos:
            Rt = Rt if Rt is not None else np.eye(3)
            out["torso"] = (Rt, HIP + Rt @ (NECK - HIP))
            for side, part, item in (("d", "right_arm", "right_item"), ("e", "left_arm", "left_item")):
                Rl, Rw = self._braco(side, t)
                if Rl is None:
                    Rl = np.eye(3)       # sem chave, segue o tronco solto
                out[part] = (Rt @ Rl, HIP + Rt @ (SHOULDER[side] - HIP))
                if Rw is not None:
                    out[item] = Rw
            Rh = self._rot("cabeca", t)
            out["head"] = (Rt @ Rh if Rh is not None else None, HIP + Rt @ (NECK - HIP))
        for side, part in (("d", "right_leg"), ("e", "left_leg")):
            Rl = self._rot(f"perna_{side}", t)
            if Rl is not None:
                out[part] = (Rl, LEG[side])
        Ri = self._vec("item_d", t)
        if Ri is not None:            # valores crus por cima (substitui o pulso resolvido)
            out["right_item"] = np.asarray(Ri, float)
        return out

    def _rodando(self, t):
        s = self._canal("giro_d", t)
        return s is not None and float(s[0][0]) != float(s[1][0])

    # --- cozimento ---

    def cozinhar(self):
        """{osso: {"rotation": {t: [x, y, z]}, "position": {...}}} nos valores do arquivo da biblioteca."""
        n = int(round(self.fim * FPS / 20.0)) * SUB_GIRO
        bones: dict = {}
        prev: dict = {}
        for i in range(n + 1):
            t = i * 20.0 / (FPS * SUB_GIRO)
            entre = i % SUB_GIRO != 0           # quadro a mais: só o item, e só enquanto a arma roda na mão
            if entre and not self._rodando(t):
                continue
            key = f"{t / 20.0:.4f}".rstrip("0").rstrip(".") if t else "0.0"
            pose = self.amostra(t)
            for nome, valor in pose.items():
                if entre and nome != "right_item":
                    continue
                if nome == "root":
                    R, p = valor
                    e = rig.euler_zyx(R, prev.get("body"))
                    prev["body"] = e
                    rot = [-math.degrees(e[0]), -math.degrees(e[1]), math.degrees(e[2])]
                    pos = [-p[0] * rig.MODEL_SCALE, p[1] * rig.MODEL_SCALE, p[2] * rig.MODEL_SCALE]
                    _put(bones, "body", key, rot, pos)
                    continue
                if nome in ("right_item", "left_item"):
                    giro = self._vec("giro_d", t) if nome == "right_item" and np.ndim(valor) == 2 else None
                    pos = None
                    if giro is not None:
                        valor, pos = giro_no_cabo(valor, float(giro[0]))
                    vals = (list(valor) if np.ndim(valor) == 1
                            else item_pal(valor, prev.get(nome) if giro is not None else None))
                    if nome in prev:
                        vals = [prev[nome][i] + ((vals[i] - prev[nome][i] + 180) % 360 - 180) for i in range(3)]
                    prev[nome] = vals
                    _put(bones, nome, key, vals, pos)
                    continue
                R, origin = valor
                x0, y0, z0 = rig.PARTS[nome][0]
                op = rig.a_to_part(origin)
                pos = [op[0] - x0, -(op[1] - y0), op[2] - z0]
                if R is None:            # cabeça sem chave: só a posição acompanha o tronco
                    _put(bones, nome, key, None, pos)
                    continue
                e = rig.euler_zyx(rig.rot_part_from_a(R), prev.get(nome))
                prev[nome] = e
                _put(bones, nome, key, [math.degrees(a) for a in e], pos)
        return bones

    def exportar(self):
        anim = {"animation_length": round(self.fim / 20.0, 4), "bones": self.cozinhar()}
        if self.indice is None and self.loop_desde is not None:
            anim["loopTick"] = round(self.loop_desde / 20.0, 4)
            anim["loop"] = True
        else:
            anim["loop"] = "hold_on_last_frame"
        return anim


def _put(bones, nome, key, rot, pos):
    b = bones.setdefault(nome, {})
    if rot is not None:
        b.setdefault("rotation", {})[key] = [round(v, 3) for v in rot]
    if pos is not None:
        b.setdefault("position", {})[key] = [round(v, 3) for v in pos]


def escrever(familia, golpes, saida=SAIDA):
    saida.mkdir(parents=True, exist_ok=True)
    data = {"format_version": "1.8.0", "animations": {g.nome: g.exportar() for g in golpes}}
    path = saida / f"{familia}.json"
    path.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    return path
