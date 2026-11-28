"""O olho de região (E3, sessão 2): a vitrine inteira em ladrilhos isométricos texturizados, com zoom e
arrastar, numa página local (out/terreno/regiao/index.html).

Como desenha:
- cada bloco vira um sprite feito pelo próprio olho (mesa/olho: modelos e texturas do jogo, tinta, luz de
  face), numa projeção isométrica presa à grade de pixels: x anda (+A, +B) px, z anda (-A, +B), y anda (0, -C).
  Assim todo bloco cai num deslocamento inteiro e os sprites encaixam sem costura;
- a cena é o chão final (o mesmo do jogo), a água, as plantas do chão por área, as árvores e a grama baixa que o
  bioma põe (essa é simulada: o jogo sorteia a dele);
- pintor: o bloco com maior x + y + z fica na frente (câmera a sudeste, o norte ao fundo, como o iso.png);
- a imagem sai em faixas, é cortada em ladrilhos de LADO px e reduzida pela metade a cada nível de zoom.
"""

from __future__ import annotations

import json
import math
import shutil
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from PIL import Image

from osw.build.template import State

from .chao import SOB, branco

A, B, C = 8, 4, 10           # px por bloco: x -> (+A, +B), z -> (-A, +B), y -> (0, -C)
SW, SH = 2 * A, 2 * B + C    # tamanho do sprite
LADO = 512                   # ladrilho
FAIXA = 1024                 # altura da faixa de desenho (px)
CEU = (186, 208, 230)
GRAMA_BIOMA = 0.12           # fração das colunas de grama em que o bioma põe grama baixa (simulada)


# ------------------------------------------------------------------ sprites

class CamGrade:
    """Câmera do olho (mesma interface de raster.Orto) com a projeção presa à grade."""

    def __init__(self, a=A, b=B, c=C, tamanho=(SW, SH), desloc=(A, C)):
        self.a, self.b, self.c, self.tamanho, self.desloc = a, b, c, tamanho, desloc

    def projeta(self, P):
        x, y, z = P[:, 0], P[:, 1], P[:, 2]
        sx = self.desloc[0] + self.a * (x - z)
        sy = self.desloc[1] + self.b * (x + z) - self.c * y
        return np.c_[sx, sy, x + y + z], np.ones(len(P))

    def vezes(self, k):
        return CamGrade(self.a * k, self.b * k, self.c * k, (self.tamanho[0] * k, self.tamanho[1] * k),
                        (self.desloc[0] * k, self.desloc[1] * k))


@dataclass
class Atlas:
    estados: list            # State por índice
    cor: np.ndarray          # [n, SH, SW, 3] uint8
    alfa: np.ndarray         # [n, SH, SW] bool


def atlas(estados: list, rec) -> Atlas:
    """Um sprite por estado: desenhado duas vezes (fundo preto e branco) para achar a cobertura."""
    from mesa.olho.geometria import Montador
    from mesa.olho.raster import desenhar
    n = len(estados)
    cor = np.zeros((n, SH, SW, 3), np.uint8)
    alfa = np.zeros((n, SH, SW), bool)
    cam = CamGrade()
    for k, st in enumerate(estados):
        malha = Montador(rec).montar({(0, 0, 0): st}, com_luz=False)
        if not malha.quads:
            continue
        preto = np.asarray(desenhar(malha, cam, ssaa=1, fundo=np.array([0.0, 0.0, 0.0])), np.int16)
        branco_ = np.asarray(desenhar(malha, cam, ssaa=1, fundo=np.array([1.0, 1.0, 1.0])), np.int16)
        cobre = np.abs(branco_ - preto).max(axis=2) < 40
        if st.name == "minecraft:water":       # água: opaca, sobre um fundo de água funda
            fundo = np.asarray(desenhar(malha, cam, ssaa=1, fundo=np.array([0.16, 0.28, 0.50])), np.int16)
            cobre = np.abs(branco_ - preto).max(axis=2) > 0
            cor[k] = fundo.astype(np.uint8)
        else:
            cor[k] = preto.astype(np.uint8)
        alfa[k] = cobre
    return Atlas(estados, cor, alfa)


# ------------------------------------------------------------------ cena

class _Cena:
    def __init__(self):
        self.estados: list = []
        self.idx: dict = {}
        self.partes = []          # (x, y, z, sprite, mult)

    def sprite(self, st) -> int:
        if isinstance(st, str):
            st = State(st)
        if st not in self.idx:
            self.idx[st] = len(self.estados)
            self.estados.append(st)
        return self.idx[st]

    def add(self, x, y, z, sp, mult=None):
        x = np.asarray(x, np.int32).ravel()
        n = len(x)
        sp = np.broadcast_to(np.asarray(sp, np.int32), (n,)).copy() if np.ndim(sp) == 0 else np.asarray(sp, np.int32).ravel()
        mult = np.ones(n, np.float32) if mult is None else np.broadcast_to(np.asarray(mult, np.float32), (n,)).copy()
        self.partes.append((x, np.asarray(y, np.int32).ravel(), np.asarray(z, np.int32).ravel(), sp, mult))

    def juntar(self):
        return [np.concatenate([p[k] for p in self.partes]) for k in range(5)]


def _coluna_em_pe(cena: _Cena, xs, zs, ytop, ybaixo, sp_topo, sp_lado, mult_topo):
    """Topo em ytop e enchimento de ybaixo+1 até ytop-1 (as faces de frente de um degrau)."""
    cena.add(xs, ytop, zs, sp_topo, mult_topo)
    n = np.clip(ytop - ybaixo - 1, 0, 400)
    tem = n > 0
    if not tem.any():
        return
    n = n[tem]
    rep = np.repeat(np.arange(len(n)), n)
    off = np.arange(n.sum()) - np.repeat(np.cumsum(n) - n, n)
    y = ytop[tem][rep] - 1 - off
    lado = np.asarray(sp_lado)[tem][rep] if np.ndim(sp_lado) else sp_lado
    cena.add(xs[tem][rep], y, zs[tem][rep], lado, 0.92)


def montar_cena(t, chao, arv=None):
    """Lista de blocos visíveis da vitrine: (x, y, z, sprite, mult) e os estados dos sprites."""
    from . import arvores as arv_mod
    cena = _Cena()
    c = chao
    tz, tx = c.y.shape
    Z, X = np.mgrid[0:tz, 0:tx]
    ox, oz = c.origem
    Xw, Zw = X + ox, Z + oz
    molhado = c.molhado
    # superfície vista: água onde há água
    sup = np.where(molhado, c.agua, c.y)
    sp_ = np.pad(sup, ((0, 1), (0, 1)), mode="edge")
    frente = np.minimum(sp_[1:, :-1], sp_[:-1, 1:])     # vizinhos de frente (z+1 e x+1)

    paleta = list(c.paleta)
    topo_nome = np.array(paleta, dtype=object)[c.topo]
    # encosta: o jogo põe pedra (com um pouco de andesito); o olho imita
    pedra = np.where(branco(Xw, Zw, 77) < 0.3, "minecraft:andesite", "minecraft:stone")
    topo_nome = np.where(c.ingreme, pedra, topo_nome)
    nomes_topo = sorted(set(topo_nome.ravel().tolist()))
    cod = {n: cena.sprite(State.of(n, snowy=False) if n in ("minecraft:grass_block", "minecraft:podzol") else n)
           for n in nomes_topo}
    cod_sob = {n: cena.sprite(SOB.get(n, n)) for n in nomes_topo}
    sp_topo = np.vectorize(cod.get, otypes=[np.int32])(topo_nome)
    sp_sob = np.vectorize(cod_sob.get, otypes=[np.int32])(topo_nome)

    # sombra de pé de encosta: o vizinho de trás (x-1 ou z-1) mais alto escurece o topo
    sb = np.pad(sup, ((1, 0), (1, 0)), mode="edge")
    tras = np.maximum(sb[:-1, 1:], sb[1:, :-1])
    mult = np.where(tras > sup, 0.80, 1.0).astype(np.float32)

    seco = ~molhado
    _coluna_em_pe(cena, X[seco], Z[seco], c.y[seco], frente[seco], sp_topo[seco], sp_sob[seco], mult[seco])
    agua_sp = cena.sprite(State.of("minecraft:water", level=0))
    prof = (c.agua - c.y)[molhado]
    m_agua = (1.0 - 0.055 * np.clip(prof - 1, 0, 7)) * mult[molhado]
    _coluna_em_pe(cena, X[molhado], Z[molhado], c.agua[molhado], frente[molhado], agua_sp, agua_sp, m_agua)

    # plantas do chão por área
    from .chao import blocos_da_coluna
    tem = np.nonzero(c.planta > 0)
    px, py, pz, ps = [], [], [], []
    for i, j in zip(*tem):
        for y, st in blocos_da_coluna(c, i, j):
            if y > c.y[i, j]:                  # o topo trocado já está na coluna
                px.append(j), py.append(y), pz.append(i), ps.append(cena.sprite(st))
    if px:
        cena.add(px, py, pz, ps)
    # grama baixa do bioma (simulada): só onde o chão é grama, seco, sem planta e sem encosta
    capim = (topo_nome == "minecraft:grass_block") & seco & ~c.ingreme & (c.planta == 0)
    capim &= branco(Xw, Zw, 4242) < GRAMA_BIOMA
    cena.add(X[capim], c.y[capim] + 1, Z[capim], cena.sprite("minecraft:short_grass"))

    # árvores: só o que fica acima do chão e não está escondido por todos os lados vistos
    if arv is not None and arv.plantadas:
        blocos = {}
        for (x, y, z), st in arv_mod.blocos_no_mundo(arv):
            if 0 <= x < tx and 0 <= z < tz and y > c.y[z, x]:
                blocos[(x, y, z)] = st
        cheio = set(blocos)
        bx, by, bz, bs = [], [], [], []
        for (x, y, z), st in blocos.items():
            if (x + 1, y, z) in cheio and (x, y + 1, z) in cheio and (x, y, z + 1) in cheio:
                continue
            bx.append(x), by.append(y), bz.append(z), bs.append(cena.sprite(st))
        cena.add(bx, by, bz, bs)
    # as peças das marcas da mesa (obras no lugar, cercas, pontes, lavouras, arrimos)
    pl = getattr(t, "plano", None)
    if pl is not None and pl.pecas:
        blocos = {}
        for pc in pl.pecas:
            for (x, y, z), st in pc.blocos.items():
                if st.name != "minecraft:air" and 0 <= x < tx and 0 <= z < tz:
                    blocos[(x, y, z)] = st
        cheio = set(blocos)
        bx, by, bz, bs = [], [], [], []
        for (x, y, z), st in blocos.items():
            if (x + 1, y, z) in cheio and (x, y + 1, z) in cheio and (x, y, z + 1) in cheio:
                continue
            bx.append(x), by.append(y), bz.append(z), bs.append(cena.sprite(st))
        if bx:
            cena.add(bx, by, bz, bs)
    return cena


# ------------------------------------------------------------------ desenho

def _tela(x, y, z):
    """Canto do sprite (px) na imagem base, antes do deslocamento global."""
    return A * (x - z) - A, B * (x + z) - C * (y + 1)


def desenhar(cena: _Cena, at: Atlas, pasta: Path, nome_faixa=None):
    """Desenha a imagem base em faixas e grava os ladrilhos do nível 0 em pasta/0/. Devolve (W, H, desloc)."""
    x, y, z, sp, mult = cena.juntar()
    u, v = _tela(x.astype(np.int64), y.astype(np.int64), z.astype(np.int64))
    du, dv = -u.min(), -v.min()
    u, v = u + du, v + dv
    W = int(u.max()) + SW
    H = int(v.max()) + SH
    W = int(math.ceil(W / LADO) * LADO)
    H = int(math.ceil(H / LADO) * LADO)
    ordem = np.argsort(v, kind="stable")
    u, v, sp, mult = u[ordem], v[ordem], sp[ordem], mult[ordem]
    chave = (x + y + z)[ordem]
    (pasta / "0").mkdir(parents=True, exist_ok=True)
    pix = [(dy, dx) for dy in range(SH) for dx in range(SW) if at.alfa[:, dy, dx].any()]
    for f0 in range(0, H, FAIXA):
        f1 = f0 + FAIXA
        a0 = np.searchsorted(v, f0 - SH, "left")
        a1 = np.searchsorted(v, f1, "left")
        img = np.empty((FAIXA, W, 3), np.uint8)
        img[:] = CEU
        zb = np.full((FAIXA, W), np.iinfo(np.int32).min, np.int32)    # chave do bloco que está no px
        if a1 > a0:
            o = a0 + np.argsort(chave[a0:a1], kind="stable")      # de trás para a frente
            uu, vv, ss, mm, kk = u[o], v[o] - f0, sp[o], mult[o], chave[o].astype(np.int32)
            luz = mm != 1.0
            for dy, dx in pix:
                yy = vv + dy
                ok = (yy >= 0) & (yy < FAIXA) & at.alfa[ss, dy, dx]
                if not ok.any():
                    continue
                ok[ok] = kk[ok] >= zb[yy[ok], uu[ok] + dx]   # entre passadas: só o da frente (ou empate)
                if not ok.any():
                    continue
                zb[yy[ok], uu[ok] + dx] = kk[ok]              # na mesma passada, o último (o da frente) fica
                cor = at.cor[ss[ok], dy, dx]
                lz = luz[ok]
                if lz.any():
                    cor = cor.copy()
                    cor[lz] = np.clip(cor[lz] * mm[ok][lz, None], 0, 255).astype(np.uint8)
                img[yy[ok], uu[ok] + dx] = cor                 # o último (o da frente) fica
        for ty in range(FAIXA // LADO):
            for tx_ in range(W // LADO):
                bloco = img[ty * LADO:(ty + 1) * LADO, tx_ * LADO:(tx_ + 1) * LADO]
                if (bloco == CEU).all():
                    continue
                Image.fromarray(bloco).save(pasta / "0" / f"{tx_}_{f0 // LADO + ty}.jpg", quality=88)
    return W, H, (int(du), int(dv))


def piramide(pasta: Path, W: int, H: int) -> int:
    """Níveis 1.. reduzindo pela metade até a imagem caber em um ladrilho. Devolve o número de níveis."""
    nivel, w, h = 0, W, H
    while w > LADO or h > LADO:
        src, dst = pasta / str(nivel), pasta / str(nivel + 1)
        dst.mkdir(parents=True, exist_ok=True)
        nw, nh = (w + 1) // 2, (h + 1) // 2
        for ty in range(int(math.ceil(nh / LADO))):
            for tx in range(int(math.ceil(nw / LADO))):
                cv = Image.new("RGB", (2 * LADO, 2 * LADO), CEU)
                algum = False
                for dy in range(2):
                    for dx in range(2):
                        p = src / f"{2 * tx + dx}_{2 * ty + dy}.jpg"
                        if p.exists():
                            cv.paste(Image.open(p), (dx * LADO, dy * LADO))
                            algum = True
                if algum:
                    cv.resize((LADO, LADO), Image.LANCZOS).save(dst / f"{tx}_{ty}.jpg", quality=88)
        nivel, w, h = nivel + 1, nw, nh
    return nivel + 1


def _rotulos(t, chao, arv, desloc):
    """Nomes para a página: pinceladas, rios, lagos, áreas de chão e grupos de árvores, na posição de tela."""
    out = []
    tz, tx = chao.y.shape

    def pos(x, z, nome, tipo):
        xi, zi = int(min(max(x, 0), tx - 1)), int(min(max(z, 0), tz - 1))
        y = int(max(chao.y[zi, xi], chao.agua[zi, xi]))
        u, v = _tela(xi, y, zi)
        out.append({"nome": nome, "tipo": tipo, "u": int(u + desloc[0] + A), "v": int(v + desloc[1]),
                    "x": xi, "z": zi})

    for it in t.vitrine.terreno:
        if it["pincel"] in ("base", "mar", "rugosidade"):
            continue
        p = np.asarray(it["pontos"], float)
        cx, cz = (p[len(p) // 2] if it["pincel"] == "serra" else p.mean(axis=0))
        if 0 <= cx < tx and 0 <= cz < tz:
            pos(cx, cz, it["id"], "relevo")
    for r in t.agua.rios:
        i = r.controle[len(r.controle) // 2]
        pos(*r.centro[i], r.id, "agua")
    for lg in t.agua.lagos:
        p = np.asarray(lg["contorno"], float).mean(axis=0)
        pos(*p, lg["id"], "agua")
    veg = t.vitrine.vegetacao
    for a in (veg.get("chao") or {}).get("areas") or []:
        p = np.asarray(a["pontos"], float).mean(axis=0) if a.get("pontos") else a["centro"]
        pos(p[0], p[1], a["id"], "chao")
    av = veg.get("arvores") or {}
    for g in (av.get("bosques") or []):
        p = np.asarray(g["pontos"], float).mean(axis=0)
        pos(p[0], p[1], g["id"], "arvores")
    for g in (av.get("pomares") or []):
        pos(*g["centro"], g["id"], "arvores")
    for g in (av.get("avulsas") or []):
        pos(*g["em"], g["id"], "arvores")
    return out


ALTURA_BASE = 64          # altura.bin guarda y + ALTURA_BASE (u16), para caber o fundo do mar


def superficie(chao) -> np.ndarray:
    """O y do bloco de cima visto em cada coluna: a água onde há água, senão o chão. Sem árvores: a mesa
    marca no chão, e o clique "atravessa" a copa."""
    return np.where(chao.molhado, chao.agua, chao.y).astype(np.int32)


def superficie_bin(chao, destino: Path) -> Path:
    """[z, x] u16 little-endian com y + ALTURA_BASE: a página lê para achar o bloco sob o clique."""
    s = np.clip(superficie(chao) + ALTURA_BASE, 0, 65535).astype("<u2")
    destino.write_bytes(s.tobytes())
    return destino


def vista_de_cima(cena: _Cena, at: Atlas, chao, destino: Path) -> Path:
    """Vista de cima de apoio, 1 px por bloco: a cor média do topo do sprite mais alto de cada coluna (árvores
    incluídas), com sombra de relevo. Mesmas cores do isométrico."""
    from .mapa import _sombra
    tz, tx = chao.y.shape
    x, y, z, sp, mult = cena.juntar()
    ok = (x >= 0) & (x < tx) & (z >= 0) & (z < tz)
    x, y, z, sp, mult = x[ok], y[ok], z[ok], sp[ok], mult[ok]
    chave = z.astype(np.int64) * tx + x
    o = np.lexsort((y, chave))                     # por coluna, de baixo para cima
    ultimo = np.r_[chave[o][1:] != chave[o][:-1], True]
    o = o[ultimo]
    topo = at.alfa[:, :2 * B + 1, :]
    soma = (at.cor[:, :2 * B + 1, :, :].astype(np.float64) * topo[..., None]).sum(axis=(1, 2))
    n = np.maximum(topo.sum(axis=(1, 2)), 1)[:, None]
    media = soma / n
    img = np.zeros((tz, tx, 3), np.float64)
    img[:] = CEU
    img[z[o], x[o]] = media[sp[o]]
    sh = _sombra(superficie(chao).astype(np.float64))
    img *= (0.62 + 0.45 * sh)[..., None]
    Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).save(destino, quality=90)
    return destino


def gerar(t, chao, arv, rec, pasta: Path) -> Path:
    """Cena -> sprites -> ladrilhos -> pirâmide -> index.html. Devolve o caminho da página."""
    if pasta.exists():
        shutil.rmtree(pasta)
    pasta.mkdir(parents=True)
    cena = montar_cena(t, chao, arv)
    at = atlas(cena.estados, rec)
    W, H, desloc = desenhar(cena, at, pasta)
    niveis = piramide(pasta, W, H)
    tz, tx = chao.y.shape
    info = {"largura": W, "altura": H, "lado": LADO, "niveis": niveis, "vitrine": t.vitrine.id,
            "nome": t.vitrine.config.get("nome", t.vitrine.id), "rotulos": _rotulos(t, chao, arv, desloc),
            "blocos": int(sum(len(p[0]) for p in cena.partes)), "sprites": len(cena.estados),
            # para a mesa (E4): projeção, tamanho da vitrine e a superfície por coluna
            "proj": {"A": A, "B": B, "C": C, "du": desloc[0], "dv": desloc[1]},
            "tamanho": [int(tx), int(tz)], "altura_base": ALTURA_BASE}
    superficie_bin(chao, pasta / "altura.bin")
    vista_de_cima(cena, at, chao, pasta / "cima.jpg")
    (pasta / "info.json").write_text(json.dumps(info, ensure_ascii=False), encoding="utf-8")
    pag = pasta / "index.html"
    pag.write_text(PAGINA.replace("__INFO__", json.dumps(info, ensure_ascii=False)), encoding="utf-8")
    return pag


PAGINA = r"""<!doctype html>
<html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Olho de região</title>
<style>
  :root { --fundo: #bad0e6; --painel: rgba(20,24,30,.82); --texto: #f2f2f2; }
  html, body { margin: 0; height: 100%; overflow: hidden; background: var(--fundo); font: 13px system-ui, sans-serif; }
  canvas { display: block; cursor: grab; }
  canvas.arrasta { cursor: grabbing; }
  #painel { position: fixed; top: 10px; left: 10px; background: var(--painel); color: var(--texto); padding: 8px 10px;
            border-radius: 6px; line-height: 1.5; max-width: 320px; }
  #painel label { display: block; cursor: pointer; }
  #painel b { font-size: 14px; }
</style></head>
<body>
<canvas id="c"></canvas>
<div id="painel">
  <b id="titulo"></b><br><span id="zoom"></span>
  <label><input type="checkbox" data-t="relevo" checked> relevo</label>
  <label><input type="checkbox" data-t="agua" checked> água</label>
  <label><input type="checkbox" data-t="chao"> áreas de chão</label>
  <label><input type="checkbox" data-t="arvores"> árvores</label>
  <span style="opacity:.7">roda: zoom · arrastar: mover · 0: ver tudo</span>
</div>
<script>
const INFO = __INFO__;
const cv = document.getElementById("c"), ctx = cv.getContext("2d");
const cache = new Map();
let esc = 1, ox = 0, oy = 0;          // px da tela por px da imagem base; canto da imagem na tela
const mostra = {relevo: true, agua: true, chao: false, arvores: false};
const COR = {relevo: "#3b3024", agua: "#16407a", chao: "#5b4a12", arvores: "#1d4d1d"};
document.getElementById("titulo").textContent = INFO.nome + " — olho de região";
document.querySelectorAll("#painel input").forEach(i => i.onchange = () => { mostra[i.dataset.t] = i.checked; pinta(); });

function cabe() {
  esc = Math.min(innerWidth / INFO.largura, innerHeight / INFO.altura) * 0.95;
  ox = (innerWidth - INFO.largura * esc) / 2; oy = (innerHeight - INFO.altura * esc) / 2;
}
function tamanho() { cv.width = innerWidth * devicePixelRatio; cv.height = innerHeight * devicePixelRatio;
  cv.style.width = innerWidth + "px"; cv.style.height = innerHeight + "px"; pinta(); }
function ladrilho(n, x, y) {
  const k = n + "/" + x + "_" + y; let im = cache.get(k);
  if (!im) { im = new Image(); im.onload = () => pinta(); im.onerror = () => { im.falhou = true; };
    im.src = k + ".jpg"; cache.set(k, im); }
  return im;
}
function pinta() {
  const d = devicePixelRatio;
  ctx.setTransform(d, 0, 0, d, 0, 0);
  ctx.fillStyle = "#bad0e6"; ctx.fillRect(0, 0, innerWidth, innerHeight);
  let n = Math.max(0, Math.min(INFO.niveis - 1, Math.floor(Math.log2(1 / (esc * d)))));
  const f = 2 ** n, lado = INFO.lado * f * esc;          // tamanho de um ladrilho do nível n na tela
  const x0 = Math.max(0, Math.floor(-ox / lado)), y0 = Math.max(0, Math.floor(-oy / lado));
  const x1 = Math.floor((innerWidth - ox) / lado), y1 = Math.floor((innerHeight - oy) / lado);
  ctx.imageSmoothingEnabled = esc * d < 1.5;
  for (let y = y0; y <= y1; y++) for (let x = x0; x <= x1; x++) {
    if (x * INFO.lado * f >= INFO.largura || y * INFO.lado * f >= INFO.altura) continue;
    const im = ladrilho(n, x, y);
    if (im.complete && !im.falhou && im.naturalWidth) ctx.drawImage(im, ox + x * lado, oy + y * lado, lado + 0.5, lado + 0.5);
    else {   // enquanto carrega, o nível de cima esticado
      const p = ladrilho(Math.min(n + 1, INFO.niveis - 1), x >> 1, y >> 1);
      if (n + 1 < INFO.niveis && p.complete && !p.falhou && p.naturalWidth)
        ctx.drawImage(p, (x & 1) * INFO.lado / 2, (y & 1) * INFO.lado / 2, INFO.lado / 2, INFO.lado / 2,
                      ox + x * lado, oy + y * lado, lado + 0.5, lado + 0.5);
    }
  }
  ctx.font = "12px system-ui"; ctx.textAlign = "center";
  for (const r of INFO.rotulos) {
    if (!mostra[r.tipo]) continue;
    const sx = ox + r.u * esc, sy = oy + r.v * esc;
    if (sx < -100 || sy < -20 || sx > innerWidth + 100 || sy > innerHeight + 20) continue;
    const w = ctx.measureText(r.nome).width + 8;
    ctx.fillStyle = COR[r.tipo] + "d0"; ctx.fillRect(sx - w / 2, sy - 18, w, 16);
    ctx.fillStyle = "#fff"; ctx.fillText(r.nome, sx, sy - 6);
  }
  document.getElementById("zoom").textContent = "zoom " + (esc * 100).toFixed(esc < 0.1 ? 1 : 0) + "% · nível " + n;
}
let arr = null;
cv.onmousedown = e => { arr = [e.clientX - ox, e.clientY - oy]; cv.classList.add("arrasta"); };
onmouseup = () => { arr = null; cv.classList.remove("arrasta"); };
onmousemove = e => { if (arr) { ox = e.clientX - arr[0]; oy = e.clientY - arr[1]; pinta(); } };
cv.onwheel = e => { e.preventDefault(); const k = Math.exp(-e.deltaY * 0.0015);
  const ne = Math.min(4, Math.max(0.01, esc * k)), r = ne / esc;
  ox = e.clientX - (e.clientX - ox) * r; oy = e.clientY - (e.clientY - oy) * r; esc = ne; pinta(); };
onkeydown = e => { if (e.key === "0") { cabe(); pinta(); } };
onresize = tamanho;
cabe(); tamanho();
</script></body></html>
"""
