"""As contas de um lugar: o que se vê, de onde, em que ordem e a que custo se chega (docs/LUGAR_METODO.md).

A ficha diz o conceito, em ordem de importância, e o caminho de quem anda. As medidas saem da montagem inteira
(chão, água, rochas, árvores, cenas, obras), pela mesma pilha de camadas que vai para o jogo.

    # avaliacoes/<vitrine>/pontos/<lugar>.yaml
    percurso:                         # por onde se anda, na ordem de quem chega: pontos [x, z] ou o id de uma linha da mesa
      - {id: chegada, linha: ia0003}
      - {id: folhas, linha: [[962, 2004], [985, 2022]]}
    pontos:                           # do que mais importa para o que menos importa
      - id: arvore_dos_achados
        camadas: [arvore:salgueiro_dos_achados]     # começo do nome da camada; `caixa` [x, y, z, X, Y, Z] recorta um pedaço
        faz: procura o que é de alguém               # o que o jogador faz ali. Sem isto o ponto não tem por que existir
        papel: marco                  # marco (se vê de longe), destino (se vai até ele), achado (se descobre de perto)
        ilhado: {de: [980, 1994], agua: [25, 70]}    # só se chega por água, e a travessia tem esta largura
        encurta: {de: [x, z], para: [x, z]}          # existe para passar: o caminho por ela tem de valer a pena

As contas, com o que cada uma responde:

- **evidência**: que parte do campo de visão o ponto ocupa, na média do percurso (ângulo sólido visível, olhando para onde se
  anda, na ida e na volta), contando só os passos dados fora dele. A ordem medida tem de seguir a ordem declarada dentro de cada papel;
- **escala**: altura ÷ distância. A 45° se lê o detalhe, a 27° o objeto inteiro, a 18° ele com o que tem em volta
  (Maertens). Um marco pede as três distâncias no caminho; um achado pede a primeira;
- **ritmo**: de quantos em quantos passos aparece coisa nova. O silêncio mais comprido, em segundos a pé: nem coisa nova, nem se está
  dentro de um ponto;
- **travessia**: a menor largura de água até o ponto ilhado, e se há como saltar por cima dela;
- **atalho**: quanto tempo o caminho poupa a quem o usa. Perto de 1, a ponte ou o cais não serve para nada.

`campo` responde o contrário: dado um tamanho, onde no lugar uma coisa seria mais vista.
"""

from __future__ import annotations

import json
import math
import re
from collections import Counter, deque
from dataclasses import dataclass
from functools import lru_cache
from heapq import heappop, heappush

import numpy as np
import yaml

from . import arte
from .dados import ID_RE
from .obra.inspetor import nao_piso, passavel
from .terreno import plantas

PAPEIS = ("marco", "destino", "achado")
A_PE, NADANDO, REMANDO = 4.317, 2.2, 8.0         # blocos por segundo, do jogo
SALTO = 4                                        # vão que se salta correndo
OLHO = 1.62
PASSO = 6                                        # blocos entre duas leituras no percurso
ALCANCE = 128
VISTO = 0.02                                     # % do campo de visão: uns 2 x 2 graus, o que se nota
DENTRO = 6                                       # mais perto que isto já se está nele, e ele não disputa mais o olhar
MEIO_CAMPO = 55                                  # graus para cada lado de para onde se anda
NITIDO, INTEIRO, AMBIENTE = 45, 27, 18           # graus de altura aparente (Maertens)
VAZA = ("glass", "_pane", "iron_bars", "chain", "_carpet", "lily_pad", plantas.CORTINA, plantas.CORDA)


# ---------------------------------------------------------------- a ficha

def arquivo(v, lugar):
    return arte.FICHAS / v.id / "pontos" / f"{lugar}.yaml"


def ler(v, lugar) -> dict:
    p = yaml.safe_load(arquivo(v, lugar).read_bytes()) or {}
    linhas = {m["id"]: m["pontos"] for m in v.marcas if m.get("tipo") == "linha"}
    if not p.get("percurso") or not p.get("pontos"):
        raise ValueError(f"{lugar}: a ficha precisa de percurso e pontos")
    for t in p["percurso"]:
        if isinstance(t["linha"], str):
            if t["linha"] not in linhas:
                raise ValueError(f"percurso {t['id']}: não há linha {t['linha']} na mesa")
            t["linha"] = linhas[t["linha"]]
        if t.get("inverte"):
            t["linha"] = t["linha"][::-1]
    ids = [q.get("id") for q in p["pontos"]]
    for q in p["pontos"]:
        nome = q.get("id") or "?"
        if not ID_RE.fullmatch(nome) or ids.count(nome) > 1:
            raise ValueError(f"ponto {nome}: id inválido ou repetido")
        if q.get("papel") not in PAPEIS:
            raise ValueError(f"ponto {nome}: papel precisa ser {', '.join(PAPEIS)}")
        if not (q.get("camadas") or q.get("caixa")):
            raise ValueError(f"ponto {nome}: diga as camadas ou a caixa")
        if len(str(q.get("faz") or "").split()) < 3:
            raise ValueError(f"ponto {nome}: o que o jogador faz ali? Ponto sem `faz` é enfeite: tire ou junte a outro")
    return p


def validar(v):
    for arq in sorted((arte.FICHAS / v.id / "pontos").glob("*.yaml")):
        try:
            ler(v, arq.stem)
        except (OSError, ValueError, KeyError, TypeError, AttributeError, yaml.YAMLError) as e:
            yield f"pontos/{arq.name} · {e}"


# ---------------------------------------------------------------- o volume

@dataclass
class Volume:
    """O lugar em grade [y, z, x]: 0 = deixa ver, 1 = tapa; `dono` = índice do ponto + 1."""
    x: int
    y: int
    z: int
    cheio: np.ndarray
    dono: np.ndarray
    piso: np.ndarray                             # [y, z, x] bool: dá para ficar de pé em cima deste bloco
    agua: np.ndarray                             # [z, x] nível da água, ou -1
    chao: np.ndarray                             # [z, x] altura do terreno
    pontos: list

    @property
    def forma(self):
        return self.cheio.shape


@lru_cache(None)
def _vaza(nome: str) -> bool:
    c = nome.removeprefix("minecraft:")
    return c in ("air", "cave_air", "light", "water", "structure_void") or passavel(c) and not c.endswith("_door") or any(k in nome for k in VAZA)


def caixa_do_lugar(v, p, folga=ALCANCE) -> tuple:
    tx, tz = (v.config["tamanho"][k] for k in "xz")
    ps = np.array([q for t in p["percurso"] for q in t["linha"]])
    a, b = ps.min(0) - folga, ps.max(0) + folga
    return tuple(int(q) for q in (max(0, a[0]), max(0, a[1]), min(tx, b[0]), min(tz, b[1])))


def volume(v, p, montagem, caixa=None) -> Volume:
    from .externa import camadas
    c = montagem[0]
    x, z, X, Z = caixa or caixa_do_lugar(v, p)
    h, ag = c.y[z:Z, x:X], c.agua[z:Z, x:X]
    lista = [(nome, bl) for nome, bl in camadas(v, montagem, (x, z, X, Z)) if bl]
    y0 = int(h.min()) - 2
    y1 = max([int(h.max())] + [max(q[1] for q in bl) for _, bl in lista]) + 4
    ys = np.arange(y0, y1)[:, None, None]
    cheio = (ys <= h).astype(np.uint8)
    piso = ys == h
    dono = np.zeros(cheio.shape, np.uint8)
    regras = [(i + 1, [re.compile(re.escape(k)) for k in q.get("camadas") or [""]], q.get("caixa"), set(q.get("blocos") or [])) for i, q in enumerate(p["pontos"])]
    for nome, bl in lista:
        meus = sorted(((i, cx, so) for i, ks, cx, so in regras if any(k.match(nome) for k in ks)), key=lambda r: bool(r[1]) + bool(r[2]))
        for (a, k, b), s in bl.items():
            q = (k - y0, b - z, a - x)
            if not 0 <= q[0] < y1 - y0:
                continue
            vaza = _vaza(s.name)
            cheio[q] = not vaza
            curto = s.name.removeprefix("minecraft:")
            piso[q] = not passavel(curto) and not nao_piso(curto, s) or s.name == plantas.FOLHA
            dono[q] = 0
            if s.name.endswith(("air", "light")):
                continue
            for i, cx, so in meus:               # o pedaço (caixa ou blocos) vale mais que a camada inteira
                if (not so or s.name in so) and (not cx or cx[0] <= a < cx[3] and cx[1] <= k < cx[4] and cx[2] <= b < cx[5]):
                    dono[q] = i
    for i, ks, cx, so in regras:                 # caixa sem camada: o próprio chão (um mirante, uma praia)
        if cx and not p["pontos"][i - 1].get("camadas"):
            rec = np.s_[max(0, cx[1] - y0):cx[4] - y0, max(0, cx[2] - z):cx[5] - z, max(0, cx[0] - x):cx[3] - x]
            dono[rec] = np.where((dono[rec] == 0) & (cheio[rec] > 0), i, dono[rec])
    agua = np.where(ag > h, ag, -1)
    return Volume(x, y0, z, cheio, dono, piso, agua, h, p["pontos"])


# ---------------------------------------------------------------- andar

def percurso(vol: Volume, p, passo=PASSO) -> list[dict]:
    """[{trecho, pos (os pés), rumo, andou}] a cada `passo` blocos, na altura do piso de verdade."""
    out, andou, y = [], 0.0, None
    for t in p["percurso"]:
        pts = np.array(t["linha"], float)
        for a, b in zip(pts, pts[1:]):
            d = b - a
            comp = float(np.hypot(*d))
            if not comp:
                continue
            for s in np.arange(0, comp, passo):
                q = a + d * s / comp
                y = _pe(vol, *q, y)
                out.append(dict(trecho=t["id"], pos=(float(q[0]) + .5, float(y), float(q[1]) + .5), rumo=d / comp, andou=andou + s))
            andou += comp
    return out


def _pe(vol, x, z, antes):
    i, j = int(z) - vol.z, int(x) - vol.x
    livres = [k for k in np.nonzero(vol.piso[:, i, j])[0] if not vol.cheio[k + 1:k + 3, i, j].any()]
    chao = max(int(vol.chao[i, j]), int(vol.agua[i, j]) - 1) - vol.y
    ks = [k for k in livres if k >= chao] or [chao]
    alvo = chao if antes is None else antes - 1 - vol.y
    return min(ks, key=lambda k: abs(k - alvo)) + 1 + vol.y


# ---------------------------------------------------------------- ver

def _raios(passo_graus=1.5):
    az = np.radians(np.arange(0, 360, passo_graus))
    el = np.radians(np.arange(-40, 62, passo_graus))
    A, E = np.meshgrid(az, el)
    d = np.stack([np.cos(A) * np.cos(E), np.sin(E), np.sin(A) * np.cos(E)], -1)
    return d.reshape(-1, 3).astype(np.float32), np.cos(E).ravel()


def _ver(vol: Volume, olho, d, alcance=ALCANCE, passo=0.6):
    """(dono visto + distância) por raio. Anda até bater no que tapa; o que deixa ver mas é de um ponto conta."""
    pos = np.asarray(olho, np.float32) - (vol.x, vol.y, vol.z)
    n = len(d)
    visto, dist = np.zeros(n, np.uint8), np.full(n, np.inf, np.float32)
    vivo = np.arange(n)
    F = np.array(vol.forma)
    for t in np.arange(passo, alcance, passo):
        q = pos + d[vivo] * t
        i = np.floor(q).astype(np.int32)
        ok = (i[:, 0] >= 0) & (i[:, 0] < F[2]) & (i[:, 2] >= 0) & (i[:, 2] < F[1]) & (i[:, 1] >= 0) & (i[:, 1] < F[0])
        vivo, i = vivo[ok], i[ok]
        if not len(vivo):
            break
        o = vol.dono[i[:, 1], i[:, 2], i[:, 0]]
        c = vol.cheio[i[:, 1], i[:, 2], i[:, 0]]
        novo = (o > 0) & (visto[vivo] == 0)
        visto[vivo[novo]] = o[novo]
        dist[vivo[novo]] = t
        vivo = vivo[(c == 0) & ~novo]
    return visto, dist


def medir(vol: Volume, p) -> dict:
    d, w = _raios()
    passos = percurso(vol, p)
    n = len(p["pontos"])
    parte = np.zeros((len(passos), n))            # % do campo de visão, na ida
    volta = np.zeros((len(passos), n))
    alt = np.zeros((len(passos), n))              # altura aparente, em graus, do que se vê
    perto = np.full((len(passos), n), np.inf)
    centros = [np.argwhere(vol.dono == i + 1) for i in range(n)]
    cos_campo = math.cos(math.radians(MEIO_CAMPO))
    plano = np.hypot(d[:, 0], d[:, 2])
    elev = np.degrees(np.arcsin(d[:, 1]))
    for k, s in enumerate(passos):
        olho = np.array(s["pos"]) + (0, OLHO, 0)
        visto, dist = _ver(vol, olho, d)
        frente = (d[:, 0] * s["rumo"][0] + d[:, 2] * s["rumo"][1]) / np.maximum(plano, 1e-6)
        for mask, onde in ((frente >= cos_campo, parte), (frente <= -cos_campo, volta)):
            total = w[mask].sum()
            conta = np.bincount(visto[mask], weights=w[mask], minlength=n + 1)[1:n + 1]
            onde[k] = 100 * conta / total
        for i in range(n):
            meu = visto == i + 1
            if meu.any():
                e = elev[meu]
                alt[k, i] = float(np.percentile(e, 98) - np.percentile(e, 2)) + 1.5
            if len(centros[i]):
                q = centros[i][::max(1, len(centros[i]) // 400)]
                perto[k, i] = float(np.hypot(q[:, 2] + vol.x + .5 - olho[0], q[:, 1] + vol.z + .5 - olho[2]).min())
    out = dict(pontos={}, trechos=[t["id"] for t in p["percurso"]], comprimento=round(passos[-1]["andou"] + PASSO, 1))
    seg = lambda b: round(b / A_PE, 1)
    media = (parte + volta) / 2
    fora = perto > DENTRO
    for i, q in enumerate(p["pontos"]):
        ve = media[:, i] >= VISTO
        ida = parte[:, i] >= VISTO
        H = int(np.ptp(centros[i][:, 0]) + 1) if len(centros[i]) else 0
        a = alt[:, i][ve] if ve.any() else np.zeros(1)
        out["pontos"][q["id"]] = dict(
            papel=q["papel"], blocos=len(centros[i]), altura=H,
            evidencia=round(float(media[fora[:, i], i].mean()), 3) if fora[:, i].any() else 0.0,
            a_vista=round(100 * float(ve.mean()), 1),
            aparece=seg(passos[int(np.argmax(ida))]["andou"]) if ida.any() else None,
            mais_perto=round(float(perto[:, i].min()), 1) if len(centros[i]) else None,
            graus=[round(float(a.min()), 1), round(float(a.max()), 1)],
            faixas=[k for k, (lo, hi) in dict(ambiente=(6, AMBIENTE + 4.5), inteiro=(AMBIENTE + 4.5, 36), nitido=(36, 180)).items()
                    if ((a >= lo) & (a < hi)).any()])
    out["ritmo"] = _ritmo(passos, perto, p, seg)
    out["avisos"] = _avisos(out, p)
    return out


def _ritmo(passos, perto, p, seg, raio=16) -> dict:
    """Os encontros: a primeira vez que se passa a `raio` blocos de cada ponto."""
    enc = []
    for i, q in enumerate(p["pontos"]):
        k = np.nonzero(perto[:, i] <= raio)[0]
        if len(k):
            enc.append((passos[int(k[0])]["andou"], q["id"]))
    enc.sort()
    fim = passos[-1]["andou"]
    novos, desde, vaos = {a for a, _ in enc}, 0.0, [0.0]
    for s, d in zip(passos, perto):                                # quem está dentro de um ponto tem o que fazer: o silêncio recomeça
        vaos.append(s["andou"] - desde)
        if s["andou"] in novos or d.min() <= DENTRO:
            desde = s["andou"]
    vaos.append(fim - desde)
    return dict(encontros=[[seg(a), nome] for a, nome in enc], por_minuto=round(len(enc) / max(fim / A_PE / 60, 1e-6), 1),
                silencio=seg(max(vaos)))


def _avisos(r, p) -> list[str]:
    out = []
    for papel in ("marco", "destino"):
        lista = [(q["id"], r["pontos"][q["id"]]["evidencia"]) for q in p["pontos"] if q["papel"] == papel]
        for (a, x), (b, y) in zip(lista, lista[1:]):
            if y > x * 1.15:
                out.append(f"{b} chama mais atenção ({y:g}%) que {a} ({x:g}%), que a ficha diz ser mais importante")
    for q in p["pontos"]:
        m = r["pontos"][q["id"]]
        if not m["blocos"]:
            out.append(f"{q['id']}: nada no mapa com essas camadas ou nessa caixa")
        elif q["papel"] == "marco" and set(m["faixas"]) != {"ambiente", "inteiro", "nitido"}:
            falta = {"ambiente": "de longe, com o que tem em volta", "inteiro": "inteiro", "nitido": "de perto, para ler o detalhe"}
            out.append(f"{q['id']}: o percurso não o mostra {' nem '.join(falta[k] for k in falta if k not in m['faixas'])}")
        elif q["papel"] == "destino" and m["evidencia"] < 0.15:
            out.append(f"{q['id']}: é um destino e quase não se vê do caminho ({m['evidencia']:g}% do campo de visão, à vista em {m['a_vista']:g}% dele)")
        elif q["papel"] == "destino" and m["graus"][1] < AMBIENTE:
            out.append(f"{q['id']}: nunca passa de {m['graus'][1]:g} graus de altura. Pequeno demais ou longe demais para um destino")
        elif q["papel"] == "achado" and m["mais_perto"] is not None and m["mais_perto"] > 24:
            out.append(f"{q['id']}: o caminho passa a {m['mais_perto']:g} blocos. Ninguém o descobre")
    if r["ritmo"]["silencio"] > 20:
        out.append(f"{r['ritmo']['silencio']:g} s a pé sem nada novo")
    return out


# ---------------------------------------------------------------- chegar

def _tempos(vol: Volume, de, tira: np.ndarray | None = None, nado=NADANDO, salto=SALTO):
    """Segundos do ponto `de` até cada coluna: a pé, saltando vãos de até `salto` e nadando. Uma cota por coluna, a mais alta
    em que se fica de pé perto do chão. `tira`: colunas em que o feito à mão não conta (para medir o que ele poupa)."""
    Z, X = vol.chao.shape
    chao = np.maximum(vol.chao, 0).astype(int)
    seco = vol.agua < 0
    topo = np.where(seco, chao, vol.agua).astype(int)
    alto = topo.copy()
    pisa = seco.copy()
    k = np.arange(vol.forma[0])[:, None, None] + vol.y
    base = np.where(seco, chao, vol.agua)
    cand = vol.piso & (k >= base) & (k <= base + 3)
    cand[:-2] &= (vol.cheio[1:-1] == 0) & (vol.cheio[2:] == 0)
    tem = cand.any(0)
    if tira is not None:
        tem &= ~tira
    alto = np.where(tem, vol.y + (vol.forma[0] - 1 - np.argmax(cand[::-1], 0)), alto)
    pisa |= tem
    i, j = int(de[1]) - vol.z, int(de[0]) - vol.x
    t = np.full((Z, X), np.inf)
    t[i, j] = 0
    fila = [(0.0, i, j)]
    while fila:
        c, i, j = heappop(fila)
        if c > t[i, j]:
            continue
        for di, dj in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (1, -1), (-1, 1), (-1, -1)):
            m = math.hypot(di, dj)
            a, b = i + di, j + dj
            if not (0 <= a < Z and 0 <= b < X):
                continue
            sobe = alto[a, b] - alto[i, j]
            if pisa[a, b]:
                if sobe <= 1 or not pisa[i, j] and sobe <= 1:
                    novo = c + m / (A_PE if pisa[i, j] else nado)
                    if novo < t[a, b]:
                        t[a, b] = novo
                        heappush(fila, (novo, a, b))
            else:
                novo = c + m / nado
                if nado and novo < t[a, b]:
                    t[a, b] = novo
                    heappush(fila, (novo, a, b))
                if pisa[i, j]:                   # e o salto por cima
                    for n in range(2, int(salto / m) + 2):
                        a, b = i + di * n, j + dj * n
                        if not (0 <= a < Z and 0 <= b < X):
                            break
                        if pisa[a, b]:
                            if (n - 1) * m <= salto and alto[a, b] - alto[i, j] <= 1:
                                novo = c + n * m / A_PE
                                if novo < t[a, b]:
                                    t[a, b] = novo
                                    heappush(fila, (novo, a, b))
                            break
    return t


def travessias(vol: Volume, p, r) -> None:
    for i, q in enumerate(p["pontos"]):
        if q.get("ilhado"):
            d = q["ilhado"]
            alvo = _colunas(vol, i + 1, d.get("para"))
            seco = _tempos(vol, d["de"], nado=0 or 1e-9)        # nadar não vale: sobra andar e saltar
            pe = float(np.min(seco[alvo])) < 1e6
            largura = _largura(vol, d["de"], alvo)
            nada = float(np.min(_tempos(vol, d["de"])[alvo]))
            r["pontos"][q["id"]]["travessia"] = dict(agua=largura, a_pe=pe, nadando=round(nada, 1), remando=round(largura / REMANDO, 1))
            lo, hi = d["agua"]
            if pe:
                r["avisos"].append(f"{q['id']}: é uma ilha e dá para chegar a pé ou aos saltos")
            if not lo <= largura <= hi:
                r["avisos"].append(f"{q['id']}: {largura} blocos de água até lá, e a ficha pede de {lo} a {hi}")
        if q.get("encurta"):
            d = q["encurta"]
            tira = (vol.dono == i + 1).any(0)
            x, z = (int(d["para"][k]) - (vol.x, vol.z)[k] for k in (0, 1))
            com, sem = (float(_tempos(vol, d["de"], t, nado=1e-9)[z, x]) for t in (None, tira))
            poupa = None if com > 1e6 else round(min(sem, 999) / max(com, .1), 2)
            r["pontos"][q["id"]]["atalho"] = dict(com=None if com > 1e6 else round(com, 1), sem=None if sem > 1e6 else round(sem, 1), vezes=poupa)
            if poupa is None:
                r["avisos"].append(f"{q['id']}: existe para passar, e por ele não se chega a {d['para']}")
            elif poupa < 1.3:
                r["avisos"].append(f"{q['id']}: existe para passar, mas sem ele o caminho é quase o mesmo ({poupa}x)")


def _colunas(vol, dono, para=None):
    if para is None:
        return (vol.dono == dono).any(0) & (vol.agua < 0)
    m = np.zeros(vol.chao.shape, bool)
    m[int(para[1]) - vol.z, int(para[0]) - vol.x] = True
    return m


def _largura(vol, de, alvo) -> int:
    """A menor quantidade de colunas de água entre a margem de quem sai e o ponto (0 = mesma terra firme)."""
    seco = vol.agua < 0
    Z, X = seco.shape
    i, j = int(de[1]) - vol.z, int(de[0]) - vol.x
    t = np.full((Z, X), 10 ** 6)
    t[i, j] = 0
    fila = deque([(i, j)])
    while fila:
        i, j = fila.popleft()
        for di, dj in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            a, b = i + di, j + dj
            if 0 <= a < Z and 0 <= b < X:
                custo = 0 if seco[a, b] else 1
                if t[i, j] + custo < t[a, b]:
                    t[a, b] = t[i, j] + custo
                    (fila.append if custo else fila.appendleft)((a, b))
    # só conta a terra firme do ponto: o alvo pode ter raiz dentro d'água
    return int(t[alvo].min())


# ---------------------------------------------------------------- onde pôr

def campo(vol: Volume, p, tamanho=(12, 5), acima=2, grade=2, alcance=80, folga=0):
    """Para uma coisa de `tamanho` (largura, altura) com o pé `acima` do chão ou da água, quanto dela se veria do percurso em
    cada ponto da grade: a média do ângulo sólido, só do que nada tapa. (mapa [z, x], extensão)"""
    passos = percurso(vol, p)
    olhos = np.array([s["pos"] for s in passos]) + (0, OLHO, 0)
    rumos = np.array([s["rumo"] for s in passos])
    Z, X = vol.chao.shape
    gz, gx = np.mgrid[0:Z:grade, 0:X:grade]
    base = np.maximum(vol.chao, vol.agua)[gz, gx] + 1 + acima
    larg, altura = tamanho
    area = larg * altura
    soma = np.zeros(gx.shape)
    alvos = [np.stack([gx + .5 + vol.x, base + altura * f, gz + .5 + vol.z], -1) for f in (0.2, 0.8)]
    for olho, rumo in zip(olhos, rumos):
        for al in alvos:
            v = al - olho
            d = np.linalg.norm(v, axis=-1)
            lado = np.abs(v[..., 0] * rumo[0] + v[..., 2] * rumo[1]) / np.maximum(np.hypot(v[..., 0], v[..., 2]), 1e-6)
            quer = (d < alcance) & (d > max(3, 0.8 * larg)) & (lado > math.cos(math.radians(MEIO_CAMPO)))
            idx = np.argwhere(quer)
            if not len(idx):
                continue
            vv, dd = v[quer], d[quer]
            livre = np.ones(len(vv), bool)
            fr = np.linspace(0, 1, int(alcance / 0.9))
            for f in fr[1:-1]:
                m = livre & (dd * (1 - f) > larg / 2)
                if not m.any():
                    break
                q = np.floor(olho + vv[m] * f - (vol.x, vol.y, vol.z)).astype(int)
                dentro = (q >= 0).all(1) & (q[:, 0] < X) & (q[:, 2] < Z) & (q[:, 1] < vol.forma[0])
                tapa = np.zeros(len(q), bool)
                tapa[dentro] = vol.cheio[q[dentro, 1], q[dentro, 2], q[dentro, 0]] > 0
                livre[np.nonzero(m)[0][tapa]] = False
            omega = np.minimum(area / np.maximum(dd, 4) ** 2, 1.0) * livre
            soma[quer] += omega / 2
    return 100 * soma / len(olhos) / 2.6, (vol.x, vol.z, grade)          # 2,6 sr: o campo de visão de cada passo


def melhores(mapa, ext, quantos=6, longe=14) -> list[tuple[int, int, float]]:
    x, z, g = ext
    m, out = mapa.copy(), []
    zz, xx = np.mgrid[0:m.shape[0], 0:m.shape[1]]
    for _ in range(quantos):
        i, j = np.unravel_index(int(m.argmax()), m.shape)
        if m[i, j] <= 0:
            break
        out.append((x + j * g, z + i * g, round(float(m[i, j]), 2)))
        m[np.hypot(zz - i, xx - j) * g < longe] = 0
    return out


# ---------------------------------------------------------------- comando

def imprimir(r):
    print(f"Percurso de {r['comprimento']:g} blocos ({r['comprimento'] / A_PE:.0f} s a pé) · {r['ritmo']['por_minuto']:g} encontros por "
          f"minuto · maior silêncio {r['ritmo']['silencio']:g} s")
    print(f"  {'ponto':24} {'papel':8} {'evidência':>9} {'à vista':>8} {'aparece':>8} {'passa a':>8} {'graus':>13}")
    for nome, m in r["pontos"].items():
        ap = "nunca" if m["aparece"] is None else f"{m['aparece']:g} s"
        print(f"  {nome:24} {m['papel']:8} {m['evidencia']:8.2f}% {m['a_vista']:7g}% {ap:>8} {m['mais_perto'] if m['mais_perto'] is not None else '-':>8} "
              f"{m['graus'][0]:5g}–{m['graus'][1]:g}")
        if "travessia" in m:
            t = m["travessia"]
            print(f"  {'':24} {t['agua']} blocos de água: {t['nadando']:g} s nadando, {t['remando']:g} s de barco" + (", e dá para ir a pé" if t["a_pe"] else ""))
        if "atalho" in m:
            t = m["atalho"]
            print(f"  {'':24} por ele {t['com']} s, sem ele {t['sem'] or 'não se chega'}")
    for a in r["avisos"]:
        print("REVISAR ", a)


def avaliar(v, lugar, montagem) -> tuple[dict, Volume, dict]:
    p = ler(v, lugar)
    vol = volume(v, p, montagem)
    r = medir(vol, p)
    travessias(vol, p, r)
    return r, vol, p


def rodar(v, a) -> int:
    from .terreno import guardado
    try:
        if not guardado.existe(v.id):
            raise ValueError("sem montagem guardada da vitrine, rode mesa terreno")
        *montagem, meta = guardado.carregar(v.id)
        r, vol, p = avaliar(v, a.id, montagem)
        r["revisao"] = meta["quando"]
        destino = arte.SAIDA / v.id / a.id
        destino.mkdir(parents=True, exist_ok=True)
        (destino / "pontos.json").write_text(json.dumps(r, ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"montagem de {meta['quando']}")
        imprimir(r)
        if a.onde:
            mapa, ext = campo(vol, p, tuple(a.onde[:2]), a.onde[2] if len(a.onde) > 2 else 2)
            print(f"Onde algo de {a.onde[0]:g} x {a.onde[1]:g} seria mais visto do percurso:")
            for x, z, q in melhores(mapa, ext):
                print(f"  ({x}, {z})  {q:g}% do campo de visão")
            print("  mapa em", desenhar(vol, p, mapa, ext, destino / "campo.png"))
        return 2 if a.exigir and r["avisos"] else 0
    except (OSError, ValueError, KeyError, TypeError, yaml.YAMLError) as e:
        print(f"ERRO: {type(e).__name__}: {e}")
        return 1


def desenhar(vol, p, mapa, ext, arq, k=4):
    from PIL import Image, ImageDraw
    x, z, g = ext
    Z, X = vol.chao.shape
    chao = np.where(vol.agua >= 0, 60, 96)[..., None] * np.array([0.7, 1.0, 0.9]) + (vol.chao - vol.chao.min())[..., None] * 1.2
    cor = np.repeat(np.repeat(mapa / max(mapa.max(), 1e-6), g, 0), g, 1)[:Z, :X, None] ** 0.7
    im = Image.fromarray(np.clip(chao * (1 - 0.8 * cor) + np.array([255, 190, 60]) * cor * 0.95, 0, 255).astype(np.uint8)).resize((X * k, Z * k), 0)
    dr = ImageDraw.Draw(im)
    for t in p["percurso"]:
        dr.line([((a - x) * k, (b - z) * k) for a, b in t["linha"]], fill=(255, 255, 255), width=3)
    for n, (a, b, q) in enumerate(melhores(mapa, ext), 1):
        dr.ellipse([(a - x) * k - 8, (b - z) * k - 8, (a - x) * k + 8, (b - z) * k + 8], outline=(255, 60, 60), width=3)
        dr.text(((a - x) * k + 11, (b - z) * k - 6), f"{n}: {q:g}%", fill=(255, 255, 255))
    im.save(arq)
    return arq
