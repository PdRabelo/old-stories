"""Amostra a mesma câmera na montagem e nos chunks. Cada célula guarda classe e pertencimento ao marco."""
from __future__ import annotations

from functools import lru_cache
from io import BytesIO
from base64 import b64encode

import numpy as np
from PIL import Image

from osw.core import anvil
from .obra.inspetor import PLANTAS
from .olho.raster import Persp
from .terreno import chao, rochas, vaos

W, H = 160, 90
AR, MASSA, AGUA, FLORA, LOCAL = range(5)
MARCO = 8
AUSENTE = 255
IGNORAR = {"minecraft:" + k for k in PLANTAS | {"air", "cave_air", "void_air", "light", "structure_void",
           "vine", "spore_blossom", "ladder", "torch", "wall_torch"}}


def raios(vista):
    olho, alvo = np.asarray(vista["olho"], float), np.asarray(vista["alvo"], float)
    fov = vista.get("fov", 70)
    if (olho.shape != (3,) or alvo.shape != (3,) or not np.isfinite([olho, alvo]).all()
            or np.array_equal(olho[::2], alvo[::2]) or not 0 < fov < 180):
        raise ValueError("olho, alvo ou campo de visão inválido")
    cam = Persp(olho, alvo, fov, (W, H))
    j, i = np.indices((H, W))
    d = np.stack((i + .5 - W/2, H/2 - j - .5, np.full_like(i, cam.fpx, dtype=float)), axis=-1) @ cam.R
    return olho, d / np.linalg.norm(d, axis=-1, keepdims=True)


class Cena:
    """Grade local [y,z,x]. Só aloca o volume que contém os feixes de raios da ficha."""

    def __init__(self, p, tamanho, validar=False):
        alcance = p["alcance"]
        a, b = p["planos"]
        if not 0 < a < b < alcance <= 256 or not p["vistas"]:
            raise ValueError("esperado 0 < perto < meio < alcance <= 256 e ao menos uma vista")
        self.cameras = {k: raios(v) for k, v in p["vistas"].items()}
        for k, v in p["vistas"].items():
            x, y, z = v["olho"]
            for i, (dx, dz) in enumerate(v.get("desvios", [])):
                self.cameras[k, i] = raios({**v, "olho": [x+dx, y, z+dz]})
        extremos = []
        for olho, d in self.cameras.values():
            extremos.extend([olho, olho + alcance*d.min(axis=(0, 1)), olho + alcance*d.max(axis=(0, 1))])
        x, y, z = self.inicio = np.floor(np.min(extremos, axis=0)).astype(int)
        X, Y, Z = self.fim = np.floor(np.max(extremos, axis=0)).astype(int) + 1
        if x < 0 or z < 0 or X > tamanho["x"] or Z > tamanho["z"]:
            raise ValueError("a vista sai da região, reduza o alcance ou ajuste a câmera")
        if (Y-y)*(Z-z)*(X-x) > 65_000_000:
            raise ValueError("vistas muito distantes, separe em fichas menores")
        if not validar:
            self.grade = np.full((Y-y, Z-z, X-x), AUSENTE, np.uint8)
        self.caixa = np.asarray(p["caixa"], int)
        if self.caixa.shape != (6,) or (self.caixa[:3] >= self.caixa[3:]).any():
            raise ValueError("caixa do marco inválida")
        materiais, locais = set(p["materiais"]), set(p["flora_local"])
        if not materiais or not all(isinstance(m, str) and ":" in m for m in materiais | locais):
            raise ValueError("informe os materiais do marco e use nomes de bloco com namespace")

        @lru_cache(None)
        def classe(nome):
            if nome in locais:
                c = LOCAL
            elif nome == "minecraft:water":
                c = AGUA
            elif nome.endswith("_leaves"):
                c = FLORA
            elif nome in IGNORAR:
                c = AR
            else:
                c = MASSA
            return (c or MASSA) | MARCO if nome in materiais else c
        self.classe = classe

    def chunks(self, origem):
        x, _, z = (int(k) for k in self.inicio)
        X, _, Z = (int(k) for k in self.fim)
        ox, oz = origem["x"], origem["z"]
        return {(cx, cz) for cx in range((x+ox)//16, (X+ox-1)//16+1) for cz in range((z+oz)//16, (Z+oz-1)//16+1)}

    def do_save(self, save, origem):
        """Traduz a paleta por chunk, inclusive para origens negativas fora da grade de 16."""
        x, y, z = self.inicio
        X, Y, Z = self.fim
        ox, oz = origem["x"], origem["z"]
        for cx, cz in sorted(self.chunks(origem)):
            c = anvil.ler_chunk(save, cx, cz)
            if c is None:
                continue
            i, j = cx*16-ox, cz*16-oz
            u, v = max(i, x), max(j, z)
            rec = self.grade[:, v-z:min(j+16, Z)-z, u-x:min(i+16, X)-x]
            rec.fill(AR)
            lo, hi = max(y, c.y0), min(Y, c.y0 + len(c.blocos))
            if lo < hi:
                paleta = np.array([self.classe(s.name) for s in c.paleta], np.uint8)
                rec[lo-y:hi-y] = paleta[c.blocos[lo-c.y0:hi-c.y0, v-j:v-j+rec.shape[1], u-i:u-i+rec.shape[2]]]

    def da_montagem(self, v, terreno, arv, pecas):
        x, y, z = self.inicio
        X, Y, Z = self.fim
        g = self.grade
        rec = np.s_[z:Z, x:X]
        h = terreno.y[rec]
        alturas = np.arange(y, Y)[:, None, None]
        g[:] = AR
        g[alturas <= terreno.agua[rec]] = AGUA
        g[alturas <= h] = MASSA
        cams = vaos.camaras(v)
        if cams:
            lo, hi = vaos.vao_colunas(cams, vaos.teto(v), x, z, X-x, Z-z)
            g[(hi >= 0) & (lo <= alturas) & (alturas <= hi)] = AR
        if any(rochas.eh_rocha(it) for it in v.terreno):
            piso = rochas.Chao(h + 1, x, z)
            for r in rochas.rochas(v.terreno, piso, v.vegetacao, (x, z, X-1, Z-1)):
                ok = (r.x >= x) & (r.x < X) & (r.z >= z) & (r.z < Z) & (r.y >= y) & (r.y < Y)
                pal = np.array([self.classe(nome.split("[")[0]) for nome in r.nomes], np.uint8)
                g[r.y[ok]-y, r.z[ok]-z, r.x[ok]-x] = pal[r.bloco[ok]]

        def por(i, k, j, s):
            if x <= i < X and z <= j < Z and y <= k < Y:
                g[k-y, j-z, i-x] = self.classe(s.name)

        for j, i in zip(*np.nonzero(terreno.planta[rec])):
            for k, s in chao.blocos_da_coluna(terreno, z+j, x+i):
                if k > h[j, i]:
                    por(x+i, k, z+j, s)
        for a in arv.plantadas:
            t = arv.variantes[a.especie][a.variante]
            for (i, k, j), s in t.blocks.items():
                por(a.x+i, a.y+1+k, a.z+j, s)
        for _, blocos in pecas:
            for pos, s in blocos.items():
                por(*pos, s)

    def pes(self, olho):
        """Quanto há entre os olhos e o que os sustenta (chão, folha, convés ou água). None: mergulhado, ou sem apoio na grade."""
        x, y, z = np.floor(olho).astype(int) - self.inicio
        coluna = self.grade[:y+1, z, x] & 7
        apoio = np.flatnonzero((coluna != AR) & (coluna != FLORA))
        if coluna[-1] == AGUA:
            return None
        return round(float(olho[1] - (self.inicio[1] + apoio[-1] + 1)), 2) if len(apoio) else None

    def projetar(self, camera, alcance):
        """Primeira superfície e projeção isolada do marco nos mesmos raios, passo de meio bloco."""
        olho, d = self.cameras[camera]
        pos = olho - self.inicio
        lo, hi = self.caixa.reshape(2, 3) - self.inicio
        tipo = np.zeros((H, W), np.uint8)
        distancia = np.full((H, W), alcance + 1.)
        isolado = np.zeros_like(tipo, bool)
        for t in np.arange(.5, alcance+.01, .5):
            pts = (pos + d*t).astype(np.int32)
            x, y, z = pts.transpose(2, 0, 1)
            v = self.grade[y, z, x]
            if (v == AUSENTE).any():
                raise ValueError(f"{camera}: faltam chunks na área de leitura")
            if (v & MARCO).any():
                dentro = ((x >= lo[0]) & (x < hi[0]) & (y >= lo[1]) & (y < hi[1]) & (z >= lo[2]) & (z < hi[2]))
                v[~dentro] &= 7
                isolado |= (v & MARCO) > 0
            novo = (tipo == AR) & (v != AR)
            tipo[novo] = v[novo]
            distancia[novo] = t
        return tipo, distancia, isolado


def porcento(mask):
    return round(float(np.mean(mask))*100, 2)


def leitura(tipo, dist, isolado, planos, diagrama=True):
    """Recorte = parte do contorno do marco em que o vizinho fica ≥8 blocos atrás ou em aberto."""
    alvo = (tipo & MARCO) > 0
    classe = tipo & 7
    perto, meio = planos
    a = dist <= perto
    b = (dist > perto) & (dist <= meio)
    c = (dist > meio) & (classe != AR)
    arestas = separadas = 0
    for eixo in (0, 1):
        borda = np.diff(alvo, axis=eixo)
        salto = np.diff(dist, axis=eixo) * -np.diff(alvo.astype(int), axis=eixo)
        aberto = np.diff(classe == AR, axis=eixo)
        arestas += int(borda.sum())
        separadas += int((borda & (aberto | (salto >= 8))).sum())
    m = dict(marco=porcento(alvo), perto=porcento(a), meio=porcento(b), fundo=porcento(c),
             aberto=porcento(classe == AR), agua=porcento(classe == AGUA),
             vegetacao=porcento(classe >= FLORA), flora_local=porcento(classe == LOCAL))
    if isolado.any():
        m["visivel"] = round(100*int(alvo.sum())/int(isolado.sum()), 2)
    if arestas:
        m["recorte"] = round(100*separadas/arestas, 2)
    if not diagrama:
        return m, None
    # Diagrama do campo de visão. O dourado é a parte do marco efetivamente vista.
    rgb = np.empty((*tipo.shape, 3), np.uint8)
    rgb[:] = (224, 236, 233)
    rgb[a], rgb[b], rgb[c] = (28, 55, 70), (66, 119, 128), (141, 175, 179)
    rgb[alvo] = (255, 185, 65)
    buf = BytesIO()
    Image.fromarray(rgb).save(buf, format="PNG")
    return m, b64encode(buf.getvalue()).decode("ascii")
