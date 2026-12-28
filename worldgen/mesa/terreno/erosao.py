"""O pincel `erosao`: a água esculpe a vitrine inteira de uma vez (docs/MUNDO_METODO.md, F1).

Os itens de terreno **antes** dele são o esqueleto (onde sobe, onde desce, a costa, as mesas); ele roda a erosão sobre
o conjunto, e o que vem **depois** são os marcos, por cima do relevo já esculpido.

    - id: agua
      pincel: erosao
      passos: 90            # quanto tempo a água teve; mais passos, vales mais fundos
      forca: 1.0            # o quanto cada passo cava: 1 vale suave, 2 garganta que entra pela escarpa. Não muda a altura do alto
      nascente: 4000        # blocos² de chuva para um córrego nascer: menos, mais sulcos na encosta
      macio: 0.25           # 0..0.9: o quanto a terra entre os rios se arredonda
      soergue: 0.5          # o quanto a terra repõe o que a água cava: menos, tudo baixa; o alto nunca passa do esqueleto
      talude: 1.35          # a encosta mais íngreme que fica em pé (blocos de altura por bloco)
      talude_varia: 0.55    # 0 = igual em toda parte; mais, trechos de paredão alternando com trechos de subida mansa
      queda: {para: oeste, blocos: 20}   # inclina a vitrine toda: os rios sabem para que lado correr
      torcer: 45            # entorta o esqueleto até ~isso em blocos: nenhuma borda desenhada fica reta
      saidas: [oeste]       # lados por onde os rios podem sair, além do mar
      camadas:              # rocha dura: faz a escarpa aparecer sozinha, sem linha reta
        - {topo: 112, espessura: 12, fator: 0.3, ondula: 10}
      areas:                # onde a rocha é diferente: fator < 1 segura, > 1 desmancha
        - {pontos: [[...], ...], fator: 0.2, borda: 60}
        - {pontos: [[...], ...], talude: 8}      # e onde a face fica em pé: 1.35 é encosta, 4 paredão, 8 penhasco
      estratos: {passo: 6, forca: 0.5}   # prateleiras na encosta de pedra
      miudo: 1.0            # o acabamento de perto: face que avança e recua, degrau quebrado em manchas (0 = liso)
      celula: 4             # blocos por célula da conta (8 = rascunho, 4x mais rápido)

A conta (Erosao.java) é feita uma vez para a vitrine inteira e fica em out/cache; recorte, prévia e grade grossa leem
dali, então todos veem o mesmo relevo. Mudar um item de depois da erosão não a refaz.
"""

from __future__ import annotations

import hashlib
import json
import shutil
import struct
import subprocess
import tempfile
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from osw.core.geom import sample_bicubic

from .campo import Grade, blur, dist_poligono, fbm, suave

PASTA = Path(__file__).resolve().parents[2] / "out" / "cache"
FONTE = Path(__file__).resolve().parent / "Erosao.java"
MARGEM = 192                # blocos em volta da vitrine: a borda não pode ter cara de borda
GUARDA = 12                  # quantas contas ficam no cache (~15 MB cada em 3072 x 3072)
PONTA_FORA = 24             # um rio sugerido passa da borda da vitrine por isto, e não mais
LADOS = {"norte": 1, "sul": 2, "oeste": 4, "leste": 8}


@dataclass
class Erodido:
    celula: float
    x0: float               # centro da primeira célula, local
    z0: float
    antes: np.ndarray       # [z, x] o esqueleto na grade da conta
    depois: np.ndarray
    area: np.ndarray        # blocos² que drenam por ali
    escorre: np.ndarray     # índice da célula para onde a água vai (-1 = foz)
    cheia: np.ndarray       # nível da água se as bacias enchessem


def _java() -> str:
    import os
    import sys
    art = str(Path(__file__).resolve().parents[3] / "art")
    if art not in sys.path:
        sys.path.append(art)
    from forge.lab.servidor import ambiente
    casa = ambiente().get("JAVA_HOME")
    exe = Path(casa) / "bin" / ("java.exe" if os.name == "nt" else "java") if casa else None
    achado = str(exe) if exe and exe.exists() else shutil.which("java")
    if not achado:
        raise RuntimeError("a erosão precisa do JDK 21 (o mesmo do Gradle): defina JAVA_HOME")
    return achado


def _limpo(it: dict) -> dict:
    return {k: v for k, v in it.items() if not str(k).startswith("_")}


def chave(it: dict, antes: list[dict], ctx) -> str:
    aqui = Path(__file__).resolve().parent
    h = hashlib.sha1(json.dumps([_limpo(it), [_limpo(i) for i in antes], str(ctx.vitrine), list(ctx.tamanho),
                                 ctx.nivel_do_mar], sort_keys=True, default=str).encode())
    for f in (FONTE, Path(__file__), aqui / "relevo.py", aqui / "campo.py"):
        h.update(f.read_bytes())
    return h.hexdigest()[:20]


def checar(it: dict) -> list[str]:
    erros = [f"{it['id']}: saidas tem '{s}' (use {', '.join(LADOS)})" for s in it.get("saidas") or [] if s not in LADOS]
    for i, c in enumerate(it.get("camadas") or []):
        erros += [f"{it['id']}: camadas[{i}] pede '{k}'" for k in ("topo", "espessura") if k not in c]
    for i, a in enumerate(it.get("areas") or []):
        if len(a.get("pontos") or []) < 3 or not {"fator", "talude"} & set(a):
            erros.append(f"{it['id']}: areas[{i}] pede 'pontos' (3+) e 'fator' ou 'talude'")
    if it.get("queda") and it["queda"].get("para") not in LADOS:
        erros.append(f"{it['id']}: queda.para é um lado ({', '.join(LADOS)})")
    if not 2 <= float(it.get("celula", 4)) <= 16:
        erros.append(f"{it['id']}: celula de 2 a 16")
    return erros


def erodir(it: dict, antes: list[dict], ctx) -> Erodido:
    """A erosão da vitrine inteira, do cache se o esqueleto não mudou."""
    if not getattr(ctx, "tamanho", None):
        raise ValueError(f"{it['id']}: o pincel 'erosao' precisa do tamanho da vitrine no contexto")
    PASTA.mkdir(parents=True, exist_ok=True)
    arq = PASTA / f"erosao_{chave(it, antes, ctx)}.npz"
    if arq.exists():
        with np.load(arq) as d:
            return Erodido(float(d["celula"]), float(d["x0"]), float(d["z0"]), d["antes"], d["depois"], d["area"],
                           d["escorre"], d["cheia"])
    from .relevo import relevo
    cel = float(it.get("celula", 4))
    tx, tz = ctx.tamanho
    nx, nz = int((tx + 2 * MARGEM) / cel), int((tz + 2 * MARGEM) / cel)
    g = Grade.pixels(-MARGEM + cel / 2, -MARGEM + cel / 2, cel, nx, nz)
    X, Z = g.malha()
    s = ctx.semente(it)
    h0 = relevo(g, [dict(i) for i in antes], ctx)
    torce = float(it.get("torcer", 45)) * 1.6
    if torce:
        dx = torce * fbm(X, Z, s + 11, 420, 4)
        dz = torce * fbm(X, Z, s + 12, 420, 4)
        for w, f in ((130, 0.32), (48, 0.13)):      # reentrâncias e pontas: beirada de escarpa não é uma fita
            dx, dz = dx + torce * f * fbm(X, Z, s + w, w, 3), dz + torce * f * fbm(X, Z, s + w + 1, w, 3)
        h0 = sample_bicubic(h0, np.clip((X + dx - g.xs[0]) / cel, 0, nx - 1), np.clip((Z + dz - g.zs[0]) / cel, 0, nz - 1), 0.0)
    q = it.get("queda") or {}
    if q:
        eixo, ext = ((X, tx) if q["para"] in ("oeste", "leste") else (Z, tz))
        t = np.clip(eixo / ext, -0.2, 1.2)
        h0 = np.where(h0 > ctx.nivel_do_mar, h0 + float(q.get("blocos", 20)) * (t if q["para"] in ("oeste", "norte") else 1 - t), h0)
    # um tremor pequeno: sem ele, num plano perfeito a água não sabe para onde ir
    h = (h0 + 1.2 * fbm(X, Z, s, 90, 4) + np.random.default_rng(s & 0xFFFF).uniform(-0.2, 0.2, h0.shape)).astype("<f4")
    mar = float(ctx.nivel_do_mar)
    talude = float(it.get("talude", 1.35)) * np.exp(1.6 * float(it.get("talude_varia", 0.55)) * (fbm(X, Z, s + 31, 300, 3) - 0.05))
    k = 0.1 * float(it.get("forca", 1.0)) * np.clip(1 + 0.6 * fbm(X, Z, s + 1, 480, 4), 0.25, 2.2)
    for a in it.get("areas") or []:
        b = float(a.get("borda", 40))
        w = suave((dist_poligono(g, np.asarray(a["pontos"], float), b) + b) / (2 * b))
        k = k * np.exp(np.log(max(float(a.get("fator", 1.0)), 1e-3)) * w)
        if "talude" in a:
            talude = np.exp(np.log(talude) * (1 - w) + np.log(float(a["talude"])) * w)
    up = np.clip((h0 - mar - 3) / 80.0, 0, 1.3) * float(it.get("soergue", 0.5))
    # a conta cava enquanto a terra sobe, e o alto acaba acima do desenho. No fim a altura é comprimida para voltar a ele:
    # `volta` diz quanto, e o talude e as camadas entram na conta já esticados
    passos = int(it.get("passos", 90))
    volta = np.where(h0 > mar + 3, (h0 - mar) / np.maximum(h0 - mar + up * passos, 1e-3), 1.0)
    volta = blur(volta, 3)
    talude = talude / volta
    camadas = it.get("camadas") or []
    tops = [mar + (float(c["topo"]) - mar) / volta + float(c.get("ondula", 8)) * fbm(X, Z, s + 20 + i, 700, 3) for i, c in enumerate(camadas)]
    saidas = sum(LADOS[x] for x in it.get("saidas") or [])
    with tempfile.TemporaryDirectory(prefix="erosao_") as tmp:
        ent, sai = Path(tmp) / "e.bin", Path(tmp) / "s.bin"
        with open(ent, "wb") as f:
            f.write(struct.pack("<6i6f", nz, nx, passos, len(camadas), saidas, s & 0x7FFFFFFF, cel, 1.0,
                                mar, 0.45,
                                float(it.get("nascente", 4000)), min(float(it.get("macio", 0.25)), 0.9)))
            for m in (h, up, k, talude, *tops):
                f.write(np.ascontiguousarray(m, dtype="<f4").tobytes())
            for c in camadas:
                f.write(struct.pack("<2f", float(c["espessura"]) * 1.5, float(c.get("fator", 0.3))))
        r = subprocess.run([_java(), str(FONTE), str(ent), str(sai)], capture_output=True, text=True)
        if r.returncode:
            raise RuntimeError(f"{it['id']}: a erosão falhou: {r.stderr.strip()[-400:]}")
        bruto = sai.read_bytes()
    n = nx * nz
    depois, area = (np.frombuffer(bruto, "<f4", n, 4 * n * i).reshape(nz, nx).copy() for i in (0, 1))
    escorre = np.frombuffer(bruto, "<i4", n, 8 * n).reshape(nz, nx).copy()
    cheia = np.frombuffer(bruto, "<f4", n, 12 * n).reshape(nz, nx).copy()
    seco = depois >= cheia - 0.05
    depois, cheia = (np.where(a > mar, mar + (a - mar) * volta, a).astype("f4") for a in (depois, cheia))
    vai = np.where(escorre >= 0, escorre, np.arange(n).reshape(nz, nx))
    while (sobe := cheia.reshape(-1)[vai] > cheia).any():       # `volta` muda de lugar para lugar: a água não pode subir
        cheia = np.where(sobe, cheia.reshape(-1)[vai], cheia)
    depois = np.where(seco, cheia, depois)
    # o que é côncavo amacia: o córrego de uma célula vira um valezinho e o pé da escarpa ganha o entulho dela
    liso = blur(depois.astype(np.float64), 1)
    depois = np.where((liso > depois) & (depois >= mar), depois + 0.6 * (liso - depois), depois).astype("f4")
    e = Erodido(cel, float(g.xs[0]), float(g.zs[0]), h0.astype("f4"), depois, area, escorre, cheia)
    tmp_arq = arq.with_suffix(".tmp.npz")
    np.savez(tmp_arq, celula=cel, x0=e.x0, z0=e.z0, antes=e.antes, depois=depois, area=area, escorre=escorre, cheia=cheia)
    tmp_arq.replace(arq)
    for velho in sorted(PASTA.glob("erosao_*.npz"), key=lambda p: -p.stat().st_mtime)[GUARDA:]:
        velho.unlink(missing_ok=True)
    return e


def aplicar(h, g: Grade, it: dict, ctx, antes: list[dict]):
    e = erodir(it, antes, ctx)
    out = np.empty_like(h)
    s = ctx.semente(it)
    miudo, est = float(it.get("miudo", 1.0)), it.get("estratos") or {}
    gz, gx = np.gradient(blur(e.depois.astype(np.float64), 1), e.celula)
    ingreme = np.hypot(gx, gz)
    face = blur(ingreme, 3)                          # larga: o desvio não pode mudar de força de repente
    for i in range(0, h.shape[0], 256):             # aos pedaços: a grade fina de 3072 é grande
        sl = (slice(i, i + 256), slice(None))
        X, Z = g.malha(sl)
        px, pz = (X - e.x0) / e.celula, (Z - e.z0) / e.celula
        dentro = (px > 0) & (pz > 0) & (px < e.depois.shape[1] - 1) & (pz < e.depois.shape[0] - 1)
        cx, cz = np.clip(px, 0, e.depois.shape[1] - 1), np.clip(pz, 0, e.depois.shape[0] - 1)
        if miudo:                                   # a face avança e recua, e a curva de nível treme: nada fica passado a pente
            f = miudo * (0.45 + suave((sample_bicubic(face, cx, cz, 0.0) - 0.4) / 0.8)) / e.celula
            cx = cx + f * (9 * fbm(X, Z, s + 8, 34, 3) + 4 * fbm(X, Z, s + 9, 11, 2))
            cz = cz + f * (9 * fbm(X, Z, s + 10, 34, 3) + 4 * fbm(X, Z, s + 11, 11, 2))
            cx, cz = np.clip(cx, 0, e.depois.shape[1] - 1), np.clip(cz, 0, e.depois.shape[0] - 1)
        novo = sample_bicubic(e.depois, cx, cz, 0.0)
        inc = suave((sample_bicubic(ingreme, cx, cz, 0.0) - 0.45) / 0.5)
        v = novo
        if est:
            passo = float(est.get("passo", 6))
            q = (v + 0.45 * passo * fbm(X, Z, s + 5, 70, 3)) / passo
            f = q - np.floor(q)
            v = v + (suave((f - 0.35) / 0.3) - f) * passo * float(est.get("forca", 0.5)) * inc \
                * suave(0.5 + 2.0 * fbm(X, Z, s + 7, 160, 2))     # em manchas: escada por toda parte cansa
        if miudo:
            v = v + miudo * (0.35 + 1.4 * inc) * fbm(X, Z, s + 6, 22, 3)
            v = v + miudo * 0.9 * (1 - inc) * fbm(X, Z, s + 12, 13, 2)      # no manso, quebra o degrau em manchas
        out[sl] = np.where(dentro, v, h[sl])
    return out


# ---------------------------------------------------------------- o mapa e o rascunho (`mesa relevo erosao`)

def desenhar(e: Erodido, tamanho, mar: float, lista=()):
    """O relevo visto de cima (sombra + altura + rocha) com os rios achados. Uma cor por altura, sem distritos."""
    from PIL import Image, ImageDraw
    m0, m1 = int(-e.x0 / e.celula + 0.5), int(-e.z0 / e.celula + 0.5)
    nx, nz = int(tamanho[0] / e.celula), int(tamanho[1] / e.celula)
    h = e.depois[m1:m1 + nz, m0:m0 + nx].astype(np.float64)
    gz, gx = np.gradient(h, e.celula)
    ing = np.hypot(gx, gz)
    alt = [mar, mar + 12, mar + 45, mar + 90, mar + 150, mar + 230]
    cores = np.array([(206, 196, 142), (124, 160, 82), (150, 165, 92), (178, 160, 112), (150, 140, 132), (236, 238, 242)], float)
    cor = np.stack([np.interp(h, alt, cores[:, c]) for c in range(3)], -1)
    r = np.clip((ing - 0.5) / 0.4, 0, 1)[..., None]
    cor = cor * (1 - r) + np.array([128, 121, 116.0]) * r
    cor = cor * np.clip(0.9 - 0.5 * gx - 0.5 * gz, 0.3, 1.35)[..., None]
    fundo = np.clip((h - (mar - 20)) / 20, 0, 1)[..., None]
    cor = np.where((h < mar)[..., None], np.array([40, 88, 135.0]) + fundo * np.array([40, 60, 50.0]), cor)
    k = 1024 / max(nx, nz)
    im = Image.fromarray(np.clip(cor, 0, 255).astype("uint8")).resize((int(nx * k), int(nz * k)), Image.LANCZOS)
    d, q = ImageDraw.Draw(im), k / e.celula
    for n, rio in enumerate(lista):
        d.line([(x * q, z * q) for x, z in rio["pontos"]], fill=(45, 110, 200), width=max(2, int(np.sqrt(rio["area"]) / 500)))
        x, z = rio["pontos"][len(rio["pontos"]) // 2]
        d.text((x * q + 6, z * q - 6), str(n + 1), fill=(255, 255, 255), stroke_width=2, stroke_fill=(20, 50, 100))
    return im


def rascunho(v, celula: float | None = None, area_min: float = 250_000, maximo: int = 8) -> dict:
    """Roda a erosão da vitrine e grava out/erosao/<vitrine>/: mapa.png e rios.yaml (sugestão; não entra sozinha)."""
    from .montar import Contexto, _itens
    from .marcas import plano
    itens, _ = _itens(v, plano(v))
    k = next((i for i, it in enumerate(itens) if it["pincel"] == "erosao"), None)
    if k is None:
        raise ValueError("a vitrine não tem um item `pincel: erosao` em terreno/ (docs/MESA_PINCEIS.md)")
    it = dict(itens[k], celula=celula) if celula else itens[k]
    tam = (v.config["tamanho"]["x"], v.config["tamanho"]["z"])
    ctx = Contexto(vitrine=v.semente, nivel_do_mar=int(v.config["nivel_do_mar"]), tamanho=tam)
    e = erodir(it, itens[:k], ctx)
    lista = rios(e, tam, ctx.nivel_do_mar, area_min, maximo)
    pasta = PASTA.parent / "erosao" / v.id
    pasta.mkdir(parents=True, exist_ok=True)
    desenhar(e, tam, ctx.nivel_do_mar, lista).save(pasta / "mapa.png")
    (pasta / "rios.yaml").write_text(rios_yaml(lista), encoding="utf-8")
    dentro = e.depois[e.depois >= ctx.nivel_do_mar]
    return {"pasta": pasta, "rios": len(lista), "min": float(e.depois.min()), "max": float(e.depois.max()),
            "terra": float(dentro.size / e.depois.size)}


# ---------------------------------------------------------------- os rios que a água abriu

def rios(e: Erodido, tamanho, mar: float, area_min: float = 250_000, maximo: int = 8, comprimento_min: float = 350):
    """Os rios principais do relevo, da nascente à foz, em coordenadas locais: [{pontos, area (blocos²), entra_em}].
    O primeiro é o maior; um afluente termina no rio em que deságua."""
    r, c = e.depois.shape
    A = e.area.reshape(-1)
    rc = e.escorre.reshape(-1)
    h = e.depois.reshape(-1)
    terra = h >= mar
    # o afluente de cada célula que mais água traz: por ele se sobe da foz à nascente
    ordem = np.argsort(A, kind="stable")
    sobe = np.full(r * c, -1, dtype=np.int64)
    ok = rc[ordem] >= 0
    sobe[rc[ordem][ok]] = ordem[ok]                 # os maiores gravam por último
    dono = np.full(r * c, -1, dtype=np.int64)
    out = []

    def dentro(a):
        x, z = e.x0 + (a % c) * e.celula, e.z0 + (a // c) * e.celula
        return 0 <= x < tamanho[0] and 0 <= z < tamanho[1]

    bocas = [a for a in np.nonzero(terra & (A >= area_min))[0]
             if rc[a] < 0 or not terra[rc[a]] or not dentro(rc[a])]
    fila = sorted(((A[a], int(a), -1) for a in bocas), reverse=True)
    while fila and len(out) < maximo:
        fila.sort(reverse=True)
        _, boca, pai = fila.pop(0)
        if dono[boca] >= 0:
            continue
        linha, a = [], boca
        while a >= 0 and A[a] >= area_min * 0.35:
            linha.append(a)
            a = sobe[a]
        # só o trecho de dentro, com uma ponta de fora: o que sai da vitrine e volta mais acima é outro rio
        ins = [dentro(a) for a in linha]
        if not any(ins):
            continue
        ini = ins.index(True)
        fim = next((i for i in range(ini, len(linha)) if not ins[i]), len(linha))
        ponta = int(np.ceil(PONTA_FORA / e.celula))
        volta = next((i for i in range(fim, len(linha)) if ins[i]), None)
        if volta is not None:
            fila.append((A[linha[volta]], int(linha[volta]), -1))
        linha = linha[max(ini - ponta, 0):min(fim + ponta, volta or len(linha))]
        boca = linha[0]
        if (fim - ini) * e.celula < comprimento_min:
            continue
        k = len(out)
        dono[linha] = k
        inicio = [rc[boca]] if pai >= 0 or rc[boca] >= 0 else []
        pts = [(e.x0 + (a % c) * e.celula, e.z0 + (a // c) * e.celula) for a in reversed([*inicio, *linha])]
        out.append({"pontos": _simplificar(_sem_laco(pts, _largura(A[boca])), 6.0), "area": float(A[boca]), "entra_em": pai})
        if pai >= 0:                                # o rio de quem recebe foi arredondado: a foz vai até onde ele está
            out[-1]["pontos"].append(_mais_perto(out[pai]["pontos"], out[-1]["pontos"][-1]))
        for a in linha[1:]:
            i, j = divmod(a, c)
            for di in (-1, 0, 1):
                for dj in (-1, 0, 1):
                    u, w = i + di, j + dj
                    b = u * c + w
                    if 0 <= u < r and 0 <= w < c and rc[b] == a and dono[b] < 0 and A[b] >= area_min and b != sobe[a]:
                        fila.append((A[b], int(b), k))
    return out


def _largura(area: float) -> float:
    return float(np.clip(np.sqrt(area) / 95, 4, 26))


def _sem_laco(pts, largura: float):
    """O caminho da água anda de célula em célula e se dobra em cotovelos menores que o próprio rio. Corta o laço em que
    o rio encostaria nele mesmo e arredonda as curvas para o tamanho dele. As pontas (nascente e foz) não saem do lugar."""
    p = np.asarray(pts, float)
    perto, i = 2.6 * largura + 14, 0
    fica = []
    while i < len(p):
        fica.append(i)
        s = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(p[i:], axis=0).T))])
        d = np.hypot(*(p[i:] - p[i]).T)
        volta = np.nonzero((d < perto) & (s > 2.2 * perto))[0]
        i += int(volta[-1]) if len(volta) else 1
    p = p[fica]
    passo = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(p, axis=0).T))])
    if passo[-1] < 8:
        return p
    t = np.linspace(0, passo[-1], max(int(passo[-1] / 4), 2))
    p = np.column_stack([np.interp(t, passo, p[:, k]) for k in (0, 1)])
    r = max(int(1.3 * largura / 4), 2)
    for _ in range(2):
        q = np.pad(p, ((r, r), (0, 0)), mode="edge")
        m = np.column_stack([np.convolve(q[:, k], np.ones(2 * r + 1) / (2 * r + 1), "valid") for k in (0, 1)])
        w = np.clip(np.minimum(np.arange(len(p)), np.arange(len(p))[::-1]) / (2 * r), 0, 1)[:, None]
        p = p * (1 - w) + m * w
    return p


def _mais_perto(linha, p) -> list[int]:
    """O ponto da linha mais perto de p."""
    q, p = np.asarray(linha, float), np.asarray(p, float)
    a, d = q[:-1], np.diff(q, axis=0)
    t = np.clip(((p - a) * d).sum(1) / np.maximum((d ** 2).sum(1), 1e-9), 0, 1)
    c = a + d * t[:, None]
    return [int(round(v)) for v in c[np.hypot(*(c - p).T).argmin()]]


def _simplificar(pts, tol: float):
    """Douglas-Peucker: só os pontos que fazem a curva."""
    p = np.asarray(pts, float)
    fica = np.zeros(len(p), bool)
    fica[[0, -1]] = True
    pilha = [(0, len(p) - 1)]
    while pilha:
        a, b = pilha.pop()
        if b - a < 2:
            continue
        d = p[b] - p[a]
        n = np.hypot(*d) or 1.0
        q = p[a + 1:b] - p[a]
        dist = np.abs(q[:, 0] * d[1] - q[:, 1] * d[0]) / n
        k = int(dist.argmax())
        if dist[k] > tol:
            fica[a + 1 + k] = True
            pilha += [(a, a + 1 + k), (a + 1 + k, b)]
    return [[int(round(x)), int(round(z))] for x, z in p[fica]]


def rios_yaml(lista) -> str:
    """Os rios no formato de agua/rios.yaml. A largura cresce com a água que passa."""
    linhas = ["# Tirados da drenagem da erosão (`mesa relevo erosao`). Correm no fundo dos vales que a água abriu.",
              "# Pode editar: nomes, larguras, vaus, margens. O principal vem primeiro.", "itens:"]
    for k, r in enumerate(lista):
        larg = _largura(r["area"])
        n = len(r["pontos"])
        linhas += [f"  - id: rio_{k + 1}" + (f"          # afluente do rio_{r['entra_em'] + 1}" if r["entra_em"] >= 0 else ""),
                   f"    pontos: {json.dumps(r['pontos'])}", "    meandro: 2", "    sinuosidade: 0", "    trechos:",
                   f"      - {{de: 0, largura: {max(larg * 0.45, 3):.0f}, profundidade: 1.5}}",
                   f"      - {{de: {n // 3}, largura: {max(larg * 0.75, 4):.0f}, profundidade: 2}}",
                   f"      - {{de: {2 * n // 3}, largura: {larg:.0f}, profundidade: {3 if larg > 12 else 2}}}"]
    return "\n".join(linhas) + "\n"
