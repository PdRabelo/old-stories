"""Cajado do Véu, versão de TESTE com o cristal que pulsa na textura (sem halo). Mesmo item do
veil_staff.py (mesma forma, ícone e 3D); só muda o brilho: aqui é a luz de dentro do cristal que respira
(clareia e escurece devagar, e de vez em quando acende um pouco mais), com a mesma curva do halo do
veil_staff, para comparar no jogo. Depois do teste, um dos dois sai."""
from forge.elements import halo_brightness
from forge.pixel.items import veil_staff as base

FRAMES = 24
META = dict(base.META, name="Cajado do Véu (pulso)", name_en="Veil Staff (pulse)", out="item/veil_staff_pulse.png",
            # cor suave sem mudar forma: interpolate=True é permitido (seção 7)
            animate=dict(frames=FRAMES, frametime=5, interpolate=True))

silhouettes = base.silhouettes


def pulse(t):
    """Mesma curva do halo (3 respiros e uma onda mais forte por ciclo), levada para -0,5..+1."""
    p = base.HALO_PULSE
    return (halo_brightness(t, p["pulse"], p["flare"]) / 0.72 - 1.0) / p["flare"]


def build(t=0.0):
    return base.build(pulse=pulse(t))


def model3d(t=0.0):
    return base.model3d(pulse=pulse(t), halo=False)
