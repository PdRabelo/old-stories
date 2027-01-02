"""Caracol-Lume: caracol do brejo de concha translúcida verde-água, que anda em grupo nas pedras e troncos molhados.

A luz: viva. A concha acende por dentro e respira devagar; atrás de cada um fica um fio de muco que ainda brilha.
Sem olhos desenhados: antenas curtas e o resto é concha.

Desenhos (`look`): 0 um grande, 1 um grande e dois filhotes, 2 três em fila subindo, 3 dois de costas um para o outro,
4 um sozinho recolhido, quase apagado.
"""
import numpy as np

from forge.block.blocks import _luzes as L
from forge.block.blocks import _vau as V
from forge.core import Paint, noise3

META = dict(name="Caracol-Lume", name_en="Glow Snail", kind="shape", faces=["floor", "wall"], k=2, texture=256,
            looks=["um", "ninhada", "fila", "costas", "recolhido"], sound="slime", light=7, collision=False,
            outline="bounds", quantize="lab", max_colors=48, animate=dict(frames=8, frametime=12, interpolate=True),
            desc="Caracol do brejo de concha clara como água; anda em grupo e deixa um rastro que brilha.")

# do fundo do sulco ao miolo
CONCHA = np.array([(30, 84, 82), (52, 124, 114), (78, 164, 146), (118, 200, 176), (170, 230, 204), (220, 250, 232)], float)
APAGADA = np.array([(38, 60, 60), (52, 80, 78), (68, 100, 94), (86, 120, 110), (106, 140, 126), (130, 160, 144)], float)
CORPO = np.array([(54, 62, 52), (80, 92, 70), (108, 122, 92), (142, 154, 118)], float)
TAU = 2 * np.pi


class Bicho:
    """Coordenadas do caracol: a = para onde anda, u = para longe do pé, d = espessura. No chão a é X e u é Y; na parede
    ele sobe (a é Y), u vai para o lado e a parede fica em d."""

    def __init__(self, m, nome, face, a0, u0, d0, rumo=1, lado=1, atraso=0.0):
        self.m, self.nome, self.wall = m, nome, face == "wall"
        self.a0, self.u0, self.d0, self.rumo, self.lado, self.atraso = a0, u0, d0, rumo, lado, atraso
        self.n = 0

    def ponto(self, a, u, d):
        a, u = self.a0 + a * self.rumo, self.u0 + u * self.lado
        if self.wall:
            return (u, a, self.d0 + d)
        return (a, u, self.d0 + d)

    def caixa(self, s, a, u, d, paint, tags=(), card=False):
        p, q = self.ponto(a[0], u[0], d[0]), self.ponto(a[1], u[1], d[1])
        frm, to = tuple(map(min, p, q)), tuple(map(max, p, q))
        self.n += 1
        f = self.m.card if card else self.m.box
        f("root", f"{self.nome}_{s}", frm, to, paint, tags=tags, inflate=0.0 if card else (self.n + 24 * (ord(self.nome) - 97)) / 1024)

    def local(self, c):
        wx, wy, wz = (np.asarray(c[k], float) for k in ("wx", "wy", "wz"))
        a, u = (wy, wx) if self.wall else (wx, wy)
        return (a - self.a0) * self.rumo, (u - self.u0) * self.lado, wz - self.d0


def _concha_paint(b, ca, cu, r, vivo):
    """Espiral de dentro para fora; o miolo é o mais claro, como luz vista através da casca."""
    ramp = CONCHA if vivo else APAGADA

    def fn(c):
        a, u, d = b.local(c)
        x, y = a - (ca - r * 0.22), u - (cu - r * 0.18)
        rho = np.hypot(x, y) / (r * 1.15)
        ang = (np.arctan2(y, x) / TAU) % 1.0
        volta = (rho * 1.9 - ang) % 1.0
        sopro = L.pulso(c, b.atraso)
        t = 4.6 - 2.6 * np.clip(rho, 0, 1) + (0.55 * sopro if vivo else 0.12 * sopro)
        t = np.where((volta < 0.30) & (rho > 0.16), t - 2.0, t)
        t = np.where((y > r * 0.75) & (x > -r * 0.2) & (rho > 0.6), t + 1.2, t)       # o lume da umidade no alto
        t = t + 0.5 * (noise3(a, u, d, 0.5, 4) - 0.5)
        return Paint(rgb=ramp[np.clip(np.round(t), 0, 5).astype(int)])
    fn._face = True
    return fn


def _corpo_paint(b):
    def fn(c):
        a, u, d = b.local(c)
        i = np.where(u > 0.75, 2, 1)
        i = np.where(noise3(a, u, d, 0.7, 9) > 0.68, 3, i)
        i = np.where(u < 0.3, 0, i)
        return Paint(rgb=CORPO[i])
    fn._face = True
    return fn


def _rastro(b, a1, comp, forca):
    """Fio de muco: uma linha fina que serpenteia e vai falhando para trás. Chapa encostada no apoio."""
    def fn(c):
        a, u, d = b.local(c)
        longe = np.clip((a1 - a) / comp, 0, 1)
        lado = u if b.wall else d
        meio = 0.7 * np.sin((a1 - a) * 0.75)
        on = (np.abs(lado - meio) < 0.55 - 0.25 * longe) & ~((longe > 0.55) & (np.floor(a * 2) % 3 == 0))
        brilho = 1.0 - longe + 0.15 * L.pulso(c, b.atraso + 0.5)
        i = np.where(brilho > 0.75, 4, np.where(brilho > 0.4, 3, 2))
        i = np.clip(i - (0 if forca else 1), 1, 5)
        return Paint(rgb=CONCHA[i], alpha=on.astype(float))
    fn._face = True
    return fn


def caracol(m, nome, face, a0, u0, d0, r=3.5, rumo=1, lado=1, rastro=7.0, atraso=0.0, recolhido=False):
    """O caracol com o pé em (a0, u0): concha de raio r sobre um corpo comprido, cabeça para +rumo."""
    b = Bicho(m, nome, face, a0, u0, d0, rumo, lado, atraso)
    meio = lambda v: round(v * 2) / 2  # noqa: E731
    pele = _corpo_paint(b)
    esp = meio(r * 0.8)                                 # espessura da concha
    if b.wall:                                          # o lado de trás do miolo encosta na parede
        b.d0 = 8.0 - meio(esp / 2) - 0.5
    h = 0.5 if recolhido else meio(r * 0.35)            # quanto o pé levanta a concha
    ca, cu = 0.0, h + r - 0.5
    casca = _concha_paint(b, ca - 0.5, cu - 0.5, r, not recolhido)
    luz = ("light:4",) if recolhido else ("light:13",)
    e = meio(esp / 2)
    for s, a, u, dd in (("bojo", (-r, r - 0.5), (-r + 1.0, r * 0.35), e),
                        ("domo", (-r + 0.5, r * 0.35), (0.0, r), e - 0.25 if e > 0.75 else e),
                        ("barriga", (-r * 0.45, r * 0.7), (-r, -r + 1.5), e),
                        ("ombro", (r * 0.2, r * 0.7), (0.0, r * 0.65), e),
                        ("miolo", (-r * 0.6, r * 0.25), (-r * 0.55, r * 0.3), e + 0.5)):
        a0, a1, u0_, u1_, dd = meio(a[0]), meio(a[1]), meio(u[0]), meio(u[1]), meio(dd)
        b.caixa(s, (ca + a0, ca + a1), (cu + u0_, cu + u1_), (-dd, dd), casca, ("glow",) if s == "miolo" and not recolhido else luz)
    if recolhido:
        b.caixa("pe", (ca - meio(r * 0.7), ca + meio(r * 0.8)), (0.0, 0.5), (-meio(esp / 2), meio(esp / 2)), pele)
    else:
        w = max(0.5, meio(r * 0.3))
        b.caixa("pe", (-r - 0.5, r + 0.5), (0.0, h + 0.5), (-w, w), pele)
        b.caixa("cauda", (-r - meio(r * 0.6), -r - 0.5), (0.0, 0.5), (-0.5, 0.5), pele)
        b.caixa("cabeca", (r - 0.5, r + meio(r * 0.55)), (0.0, h + meio(r * 0.45)), (-w - 0.5, w + 0.5), pele)
        topo = h + meio(r * 0.45)
        ponta = r + meio(r * 0.55)
        alto = meio(r * 0.4)
        for s, dd, extra in (("e", -w - 0.5, 0.5), ("d", w, 0.0)):
            b.caixa(f"ant_{s}", (ponta - 0.5, ponta), (topo, topo + alto), (dd, dd + 0.5), pele)
            t = topo + alto - 0.5
            b.caixa(f"pon_{s}", (ponta, ponta + 0.5), (t, t + alto + extra), (dd, dd + 0.5), pele)
            b.caixa(f"fim_{s}", (ponta + 0.5, ponta + 1.0), (t + alto + extra - 0.5, t + alto + extra + 0.5),
                    (dd, dd + 0.5), _concha_paint(b, ponta, t + alto, 2.0, True), ("light:8",))
    if rastro:
        a1 = -r if recolhido else -r - meio(r * 0.6) + 0.5
        faixa = (a1 - rastro, a1)
        if b.wall:                                                       # chapa rente à parede
            z = 8.0 - b.d0
            b.caixa("rastro", faixa, (0.0, 1.5), (z - 0.5, z), _rastro_parede(b, a1, rastro, not recolhido), luz)
        else:
            b.caixa("rastro", faixa, (0.25, 0.25), (-1.5, 1.5), _rastro(b, a1, rastro, not recolhido), luz, card=True)


def _rastro_parede(b, a1, comp, forca):
    base = _rastro(b, a1, comp, forca)

    def fn(c):
        a, u, d = b.local(c)
        longe = np.clip((a1 - a) / comp, 0, 1)
        on = (np.abs(u - 0.75 - 0.4 * np.sin((a1 - a) * 0.75)) < 0.55 - 0.25 * longe) & ~((longe > 0.55) & (np.floor(a * 2) % 3 == 0))
        return base(c)._replace(alpha=on.astype(float))
    fn._face = True
    return fn


def _pedra(m, nome, x, y, z, w, h, d, seed):
    L.seixo(m, nome, x, y, z, w, h, d, L.CINZA, musgo=0.38, seed=seed)


def chao(m, look):
    f = "floor"
    if look == 0:
        caracol(m, "a", f, 1.0, 0.0, 0.0, r=4.0, rastro=5.0)
    elif look == 1:
        caracol(m, "a", f, 0.0, 0.0, 2.0, r=3.5, rastro=4.0)
        caracol(m, "b", f, 4.0, 0.0, -3.5, r=2.0, rastro=5.0, atraso=0.35)
        caracol(m, "c", f, -4.5, 0.0, -4.5, r=1.5, rastro=2.0, atraso=0.7)
    elif look == 2:
        _pedra(m, "p1", 1.5, 0.0, 2.25, 7.0, 3.0, 5.0, 2)
        _pedra(m, "p2", 4.5, 3.0, 2.25, 5.5, 3.0, 4.5, 3)
        caracol(m, "a", f, -5.0, 0.0, 0.5, r=2.0, rastro=1.0, atraso=0.0)
        caracol(m, "b", f, 0.0, 3.0, 0.5, r=2.0, rastro=2.0, atraso=0.33)
        caracol(m, "c", f, 4.0, 6.0, 1.0, r=2.5, rastro=2.0, atraso=0.66)
    elif look == 3:
        caracol(m, "a", f, 3.5, 0.0, 0.5, r=3.0, rumo=1, rastro=0.0)
        caracol(m, "b", f, -3.5, 0.0, -1.0, r=2.5, rumo=-1, rastro=0.0, atraso=0.5)
    else:
        _pedra(m, "p", -3.5, 0.0, 2.0, 6.0, 2.5, 5.0, 5)
        caracol(m, "a", f, 2.0, 0.0, -0.5, r=3.0, rastro=4.0, recolhido=True)


def parede(m, look):
    """a = altura no bloco, u = de lado (x); a concha tem a espessura saindo da parede."""
    f = "wall"

    def um(nome, x, y, r, rumo=1, lado=1, **kw):
        caracol(m, nome, f, y, x, 0.0, r=r, rumo=rumo, lado=lado, **kw)

    if look == 0:
        um("a", -3.0, 9.5, 4.0, rastro=4.0)
    elif look == 1:
        um("a", -1.0, 9.0, 3.5, rastro=5.0)
        um("b", -5.5, 4.0, 2.0, rastro=2.0, atraso=0.35)
        um("c", 5.0, 5.5, 1.5, lado=-1, rastro=3.0, atraso=0.7)
    elif look == 2:
        um("a", -3.0, 2.5, 2.0, rastro=1.0)
        um("b", 3.0, 7.5, 2.0, lado=-1, rastro=1.0, atraso=0.33)
        um("c", -2.5, 12.0, 2.5, rastro=0.0, atraso=0.66)
    elif look == 3:
        um("a", -3.0, 11.5, 3.0, rumo=1, rastro=0.0)
        um("b", 2.5, 4.5, 2.5, rumo=-1, lado=-1, rastro=0.0, atraso=0.5)
    else:
        um("a", -2.5, 9.0, 3.0, rastro=6.0, recolhido=True)


def model(m, face, variant):
    (chao if face == "floor" else parede)(m, variant)
