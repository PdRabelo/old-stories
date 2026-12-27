"""A folha de construção (E1): como a construção fica, sem abrir o jogo.

  - 4 vistas isométricas (sudeste, sudoeste, noroeste, nordeste), na mesma escala;
  - corte andar por andar (as paredes cortadas a 2 blocos do piso, vistas de cima);
  - a fachada da frente em perspectiva, a 6 e a 16 blocos, na altura do olho do jogador (FOV 70);
  - a noite, com as luzes acesas;
  - a lista do que é aproximado ou não desenhado.

E os ladrilhos: a mesma vista isométrica presa a uma grade do mundo, para o olho de região (E3).
"""

from __future__ import annotations

import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from .estrutura import com_chao
from .geometria import IGNORA, Malha, Montador
from .raster import Orto, Persp, desenhar

FUNDO = (24, 26, 32)
TEXTO = (226, 228, 232)
SUAVE = (150, 156, 168)

DIRECOES = {"sul": (0, 1), "norte": (0, -1), "leste": (1, 0), "oeste": (-1, 0)}
YAW_DA_FRENTE = {"sul": 0, "oeste": 270, "norte": 180, "leste": 90}


def _fonte(tam):
    for nome in ("segoeui.ttf", "arial.ttf", "Arial.ttf", "DejaVuSans.ttf"):
        try:
            return ImageFont.truetype(nome, tam)
        except OSError:
            continue
    return ImageFont.load_default()


def rotulo(img: Image.Image, texto: str, sub: str = "") -> Image.Image:
    alto = 48
    out = Image.new("RGB", (img.width, img.height + alto), FUNDO)
    out.paste(img, (0, alto))
    d = ImageDraw.Draw(out)
    d.text((8, 5), texto, fill=TEXTO, font=_fonte(17))
    if sub:
        d.text((8, 26), sub, fill=SUAVE, font=_fonte(13))
    return out


def lado_a_lado(imgs, espaco=8):
    w = sum(i.width for i in imgs) + espaco * (len(imgs) - 1)
    h = max(i.height for i in imgs)
    out = Image.new("RGB", (w, h), FUNDO)
    x = 0
    for i in imgs:
        out.paste(i, (x, 0))
        x += i.width + espaco
    return out


def empilha(imgs, espaco=8):
    w = max(i.width for i in imgs)
    h = sum(i.height for i in imgs) + espaco * (len(imgs) - 1)
    out = Image.new("RGB", (w, h), FUNDO)
    y = 0
    for i in imgs:
        out.paste(i, (0, y))
        y += i.height + espaco
    return out


# ============================================================ análise da construção

def caixa(blocos):
    ps = [p for p, s in blocos.items() if s.name not in IGNORA]
    xs, ys, zs = zip(*ps)
    return (min(xs), min(ys), min(zs)), (max(xs), max(ys), max(zs))


def frente(blocos) -> str:
    """O lado da porta: da porta, olha nos dois sentidos perpendiculares ao painel; o lado de fora é o que
    anda mais longe sem bater em bloco. Sem porta: sul."""
    votos = {k: 0 for k in DIRECOES}
    for (x, y, z), s in blocos.items():
        if not (s.name.endswith("_door") and s.get("half", "lower") == "lower"):
            continue
        eixo_z = s.get("facing", "north") in ("north", "south")
        lados = ("norte", "sul") if eixo_z else ("oeste", "leste")
        alcance = {}
        for lado in lados:
            dx, dz = DIRECOES[lado]
            n = 1
            while n < 16:
                o = blocos.get((x + dx * n, y, z + dz * n))
                if o is not None and o.name not in IGNORA:
                    break
                n += 1
            alcance[lado] = n
        votos[max(alcance, key=alcance.get)] += 1
    return max(votos, key=votos.get) if any(votos.values()) else "sul"


def andares(blocos, pe_direito_min=3) -> list[int]:
    """Alturas de piso: camadas com o miolo da planta coberto (>= 40%) por blocos sólidos ou lajes."""
    (x0, y0, z0), (x1, y1, z1) = caixa(blocos)
    miolo = [(x, z) for x in range(x0 + 1, x1) for z in range(z0 + 1, z1)]
    if not miolo:
        return [y0]
    pisos = []
    for y in range(y0, y1 + 1):
        n = 0
        for x, z in miolo:
            s = blocos.get((x, y, z))
            if s is None or s.name in IGNORA:
                continue
            c = s.name.split(":")[1]
            if not any(k in c for k in ("stairs", "door", "pane", "fence", "torch", "lantern", "bed", "carpet",
                                        "pressure_plate", "trapdoor", "wall")):
                n += 1
        if n >= 0.4 * len(miolo) and (not pisos or y - pisos[-1] >= pe_direito_min):
            # o piso é a camada de cima do bloco cheio: anda-se em y + 1
            pisos.append(y)
    acima = [p + 1 for p in pisos if p + 1 <= y1]
    return acima or [y0]


# ============================================================ vistas

def _escala_para(malha: Malha, yaw, pitch, largura, altura, margem=0.9):
    cam = Orto(yaw, pitch, 1.0, (largura, altura))
    S, _ = cam.projeta(malha.pontos())
    w = S[:, 0].max() - S[:, 0].min()
    h = S[:, 1].max() - S[:, 1].min()
    return min(largura * margem / max(w, 1e-6), altura * margem / max(h, 1e-6))


def _centro(malha: Malha):
    P = malha.pontos()
    return (P.min(0) + P.max(0)) / 2


def iso(malha, yaw=45, pitch=30, escala=None, tamanho=(560, 440), noite=False, filtro=None, centro=None):
    if escala is None:
        escala = _escala_para(malha, yaw, pitch, *tamanho)
    c = _centro(malha) if centro is None else centro
    return desenhar(malha, Orto(yaw, pitch, escala, tamanho, centro=c), noite=noite, filtro=filtro)


def fachada(malha, blocos, lado, distancia, tamanho=(640, 400), noite=False, chao=None):
    (x0, y0, z0), (x1, y1, z1) = caixa(blocos)
    cx, cz = (x0 + x1 + 1) / 2, (z0 + z1 + 1) / 2
    dx, dz = DIRECOES[lado]
    borda = {"sul": z1 + 1, "norte": z0, "leste": x1 + 1, "oeste": x0}[lado]
    portas = [(x, z) for (x, y, z), s in blocos.items() if s.name.endswith("_door")]
    if portas:                                   # a distância conta da parede da porta, não dos enfeites
        x, z = portas[0]
        borda = {"sul": z + 1, "norte": z, "leste": x + 1, "oeste": x}[lado]
    ox, oz = (cx, borda + dz * distancia) if dz else (borda + dx * distancia, cz)
    if chao:                                     # com terreno: o chão no ponto exato do olho
        piso = _chao_em(chao, ox, oz, y1 + 4, y0 - 24)
    else:
        piso = _chao_na_frente(blocos, lado)
    olho_y = piso + 1.62
    olho = (ox, olho_y, oz)
    alvo = (cx, olho_y + 0.6, cz)
    return desenhar(malha, Persp(olho, alvo, 70, tamanho), noite=noite)


def _chao_em(chao, x, z, y_de, y_ate):
    xi, zi = math.floor(x), math.floor(z)
    for y in range(y_de, y_ate, -1):
        s = chao.get((xi, y, zi))
        if s is not None and s.name not in IGNORA and "grass" not in s.name.split(":")[1].replace("grass_block", ""):
            return y + 1
    return y_ate


def _chao_na_frente(blocos, lado):
    (x0, y0, z0), (x1, y1, z1) = caixa(blocos)
    dx, dz = DIRECOES[lado]
    alturas = []
    fonte = blocos
    xs = range(x0, x1 + 1) if dz else [x1 + 1 if dx > 0 else x0 - 1]
    zs = range(z0, z1 + 1) if dx else [z1 + 1 if dz > 0 else z0 - 1]
    for x in xs:
        for z in zs:
            for y in range(y1, y0 - 16, -1):
                s = fonte.get((x, y, z))
                if s is not None and s.name not in IGNORA:
                    alturas.append(y + 1)
                    break
    return int(np.median(alturas)) if alturas else y0


# ============================================================ a folha

def folha(blocos: dict, rec, titulo: str, chao=True, lado=None, terreno=None, pisos=None) -> tuple[Image.Image, dict]:
    """Devolve (imagem, informações). blocos = {(x, y, z): State}. terreno: o chão que a obra traz (caminho,
    cascalho, grama), desenhado mas fora das contas de tamanho, andares e frente."""
    base = {p: s for p, s in blocos.items() if s.name not in IGNORA}
    terreno = {p: s for p, s in (terreno or {}).items() if s.name not in IGNORA and p not in base}
    y_chao = min(p[1] for p in terreno) if terreno else None
    lado = lado or frente(base)

    def _com_chao(margem=4):
        if terreno and margem <= 4:
            # o terreno da obra recortado perto da construção: a isométrica fica na escala da casa
            (bx0, _, bz0), (bx1, _, bz1) = caixa(base)
            perto = {p: s for p, s in terreno.items()
                     if bx0 - margem <= p[0] <= bx1 + margem and bz0 - margem <= p[2] <= bz1 + margem}
            return {**perto, **base}
        if terreno:
            return {**terreno, **base}
        return com_chao(base, margem=margem, y0=y_chao)

    cena = _com_chao() if chao else {**terreno, **base}
    mont = Montador(rec)
    malha = mont.montar(cena)
    yaw_f = YAW_DA_FRENTE[lado]
    yaws = [yaw_f + 45, yaw_f - 45, yaw_f + 135, yaw_f - 135]
    escala = min(_escala_para(malha, y, 30, 560, 440) for y in yaws)
    vistas = [rotulo(iso(malha, y, 30, escala), f"isométrica {i + 1}", "frente à esquerda" if i == 0 else
                     ("frente à direita" if i == 1 else "fundos"))
              for i, y in enumerate(yaws)]
    linha1 = lado_a_lado(vistas[:2])
    linha2 = lado_a_lado(vistas[2:])

    pisos = list(pisos) if pisos else andares(base)
    (x0, y0, z0), (x1, y1, z1) = caixa(base)
    cortes = []
    for i, p in enumerate(pisos):
        corte = p + 2
        cena_corte = {pp: s for pp, s in cena.items() if pp[1] <= corte}
        m2 = Montador(rec).montar(cena_corte)
        img = iso(m2, yaw_f + 45, 55, escala, (560, 440), centro=_centro(malha))
        cortes.append(rotulo(img, f"corte do andar {i + 1}", f"piso em y={p}, paredes cortadas em y={corte}"))
    linhas_corte = [lado_a_lado(cortes[i:i + 2]) for i in range(0, len(cortes), 2)]

    # na perspectiva o chão vai até o horizonte do quadro (senão a 16 blocos se vê a borda da "ilha")
    malha_p = Montador(rec).montar(_com_chao(24)) if chao else malha
    chao_cena = _com_chao(24) if chao else None
    f6 = rotulo(fachada(malha_p, base, lado, 6, (560, 380), chao=chao_cena), "fachada a 6 blocos",
                f"frente: {lado}, olho a 1,62")
    f16 = rotulo(fachada(malha_p, base, lado, 16, (560, 380), chao=chao_cena), "fachada a 16 blocos",
                 f"frente: {lado}")
    noite = rotulo(iso(malha, yaws[0], 30, escala, noite=True), "noite", "só a luz de bloco e a lua")
    noite_f = rotulo(fachada(malha_p, base, lado, 6, (560, 380), noite=True, chao=chao_cena),
                     "noite, fachada a 6 blocos",
                     "as luzes acesas")

    tam = (x1 - x0 + 1, y1 - y0 + 1, z1 - z0 + 1)
    obs = []
    if malha.aproximados:
        obs.append("aproximado (o jogo desenha em código): " +
                   ", ".join(f"{k.split(':')[1]} x{v}" for k, v in sorted(malha.aproximados.items())))
    if malha.faltando:
        obs.append("não desenhado: " + ", ".join(f"{k.split(':')[1]} x{v}" for k, v in sorted(malha.faltando.items())))
    cab = Image.new("RGB", (linha1.width, 70 + 20 * len(obs)), FUNDO)
    d = ImageDraw.Draw(cab)
    d.text((10, 8), titulo, fill=TEXTO, font=_fonte(24))
    d.text((10, 42), f"{tam[0]} x {tam[1]} x {tam[2]} blocos (x, y, z)  ·  {len(base)} blocos  ·  "
                     f"{len(pisos)} andar(es)  ·  frente: {lado}  ·  escala {escala:.1f} px/bloco",
           fill=SUAVE, font=_fonte(14))
    for i, o in enumerate(obs):
        d.text((10, 64 + 20 * i), o, fill=(230, 190, 120), font=_fonte(14))
    img = empilha([cab, linha1, linha2, *linhas_corte, lado_a_lado([f6, f16]), lado_a_lado([noite, noite_f])])
    info = {"tamanho": tam, "blocos": len(base), "andares": pisos, "frente": lado, "escala": escala,
            "aproximados": malha.aproximados, "faltando": malha.faltando}
    return img, info


# ============================================================ ladrilhos

def ladrilhos(blocos: dict, rec, pasta: Path, escala=16, tam=256, yaw=45, pitch=30, noite=False) -> list[Path]:
    """A vista isométrica presa à grade do mundo: o px (0, 0) da tela é o ponto (0, 0, 0) do mundo, e cada
    ladrilho é o retângulo [tx·tam, (tx+1)·tam) x [ty·tam, (ty+1)·tam). Ladrilhos vizinhos emendam sem costura
    (a luz é do mundo e a superamostragem é local)."""
    malha = Montador(rec).montar(blocos)
    cam0 = Orto(yaw, pitch, escala, (tam, tam), ancora=(0, 0))
    S = cam0.tela(malha.pontos())
    tx0, tx1 = int(math.floor(S[:, 0].min() / tam)), int(math.floor(S[:, 0].max() / tam))
    ty0, ty1 = int(math.floor(S[:, 1].min() / tam)), int(math.floor(S[:, 1].max() / tam))
    pasta.mkdir(parents=True, exist_ok=True)
    out = []
    for ty in range(ty0, ty1 + 1):
        for tx in range(tx0, tx1 + 1):
            cam = Orto(yaw, pitch, escala, (tam, tam), ancora=(tx * tam, ty * tam))
            p = pasta / f"{tx}_{ty}.png"
            desenhar(malha, cam, noite=noite).save(p)
            out.append(p)
    return out
