"""Passeio no Olho sobre a montagem local. Nenhum processo do jogo ou escrita no save."""
from __future__ import annotations

import hashlib
import os
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import yaml

from osw.build.template import State
from . import arte, avaliar, composicao
from .dados import ID_RE
from .lote.folha import cena_terreno
from .olho.geometria import Montador
from .olho.raster import Persp, pintar, preparar
from .olho.recursos import Recursos, SemRecurso
from .terreno import rochas, vaos

TAMANHO = (1152, 648)


def enquadramentos(v, lugar, p):
    arq = arte.FICHAS / v.id / "olho" / f"{lugar}.yaml"
    cfg = yaml.safe_load(arq.read_bytes()) if arq.exists() else {}
    vistas = dict(p["vistas"])
    for nome, dados in cfg.get("extras", {}).items():
        if not ID_RE.fullmatch(nome) or nome in vistas:
            raise ValueError(f"vista externa inválida ou repetida em {nome}")
        vistas[nome] = dados
        composicao.raios(dados)
    tx, tz = (v.config["tamanho"][k] for k in ("x", "z"))
    pontos = np.array([d[k][::2] for d in vistas.values() for k in ("olho", "alvo")])
    a, b = np.floor(pontos.min(axis=0)).astype(int) - 24
    c, d = np.ceil(pontos.max(axis=0)).astype(int) + 24
    tecnica = arte.FICHAS / v.id / f"{lugar}.yaml"
    if tecnica.exists():
        ficha = yaml.safe_load(tecnica.read_bytes())
        for secao, area in avaliar.areas(ficha):
            if secao != "superficie":
                meio = len(area) // 2
                a, b = min(a, area[0]), min(b, area[meio-1])
                c, d = max(c, area[meio]), max(d, area[-1])
    caixa = cfg.get("recorte", [max(0, int(a)), max(0, int(b)), min(tx, int(c)), min(tz, int(d))])
    x, z, X, Z = caixa
    if not (all(type(i) is int for i in caixa) and 0 <= x < X <= tx and 0 <= z < Z <= tz
            and np.all(pontos >= [x, z]) and np.all(pontos < [X, Z])):
        raise ValueError("recorte externo fora da região ou sem todas as câmeras e alvos")
    return caixa, vistas


def blocos(v, montagem, caixa):
    c, arv, pecas = montagem
    x, z, X, Z = caixa
    b = cena_terreno(c, *caixa)
    cams = vaos.camaras(v)
    if cams:
        lo, hi = vaos.vao_colunas(cams, vaos.teto(v), x, z, X-x, Z-z)
        # Expor a face interna onde a câmara cortou o maciço.
        pedra = State("minecraft:stone")
        for j, i in zip(*np.nonzero(hi >= 0)):
            u, w = x+int(i), z+int(j)
            for h in range(int(lo[j,i]), min(int(c.y[w,u]), int(hi[j,i]))+1):
                b.pop((u,h,w), None)
                for dx,dy,dz in ((0,1,0),(0,-1,0),(1,0,0),(-1,0,0),(0,0,1),(0,0,-1)):
                    a, k, m = u+dx, h+dy, w+dz
                    if x <= a < X and z <= m < Z and k <= c.y[m,a] and not lo[m-z,a-x] <= k <= hi[m-z,a-x]:
                        b.setdefault((a,k,m), pedra)
    for _, celulas in camadas(v, montagem, caixa):
        b.update(celulas)
    return b


def camadas(v, montagem, caixa):
    """[(quem, {pos: State})] do que se põe no chão, na ordem em que o jogo cola um por cima do outro."""
    from . import manual
    c, arv, pecas = montagem
    x, z, X, Z = caixa
    dentro = lambda p: x <= p[0] < X and z <= p[2] < Z
    if any(rochas.eh_rocha(it) for it in v.terreno):
        for r in rochas.rochas(v.terreno, rochas.Chao(c.y+1), v.vegetacao, (x,z,X-1,Z-1)):
            paleta = rochas.estados(r)
            onde = zip(r.x.tolist(), r.y.tolist(), r.z.tolist())
            yield f"rocha:{r.id}", {q: paleta[k] for q, k in zip(onde, r.bloco.tolist()) if dentro(q)}
    for n, a in enumerate(arv.plantadas):
        if not (x <= a.x < X and z <= a.z < Z):
            continue                                       # sem o tronco no recorte, a copa pareceria voar
        nome = f"folha:{a.grupo}" if a.especie.startswith("nenufar_") else f"arvore:{a.grupo}"
        if not a.especie.endswith(a.grupo):
            nome += f"/{n}"                                # sorteada: várias no mesmo grupo
        yield nome, {p: s for (i, h, j), s in arv.variantes[a.especie][a.variante].blocks.items()
                     if dentro(p := (a.x+i, a.y+1+h, a.z+j))}
    for nome, parte in pecas:
        yield nome, {p: s for p, s in parte.items() if dentro(p)}
    ox, oz = (v.config["origem_mundo"][k] for k in "xz")
    for u in manual.unidades(v.pasta):
        yield f"manual:{u.nome}", {q: s for p, s in u.blocos.items() if dentro(q := (p[0]-ox, p[1], p[2]-oz))}


def verificar(v, ficha, b, caixa, r):
    x,z,X,Z = caixa
    def bloco(i,h,j):
        if not (x <= i < X and z <= j < Z):
            raise ValueError("amplie o recorte do Olho para cobrir a checagem técnica")
        s = b.get((i,h,j))
        return s.name if s else "minecraft:air"
    for k, func in (("piso", avaliar.piso), ("travessia", avaliar.travessia), ("caminhos", avaliar.caminhos), ("foco", avaliar.foco)):
        if k in ficha:
            func(bloco, ficha[k], r)
    if "foto" in ficha:
        avaliar.alvo_foto(v, ficha["foto"], r)


def fotografar(blocos_, vistas, pasta, tamanho=TAMANHO):
    """Um PNG por vista, com até 4 processos pintando (threads derrubam o numpy no Windows com vetores deste tamanho)."""
    try:
        malha = Montador(Recursos()).montar(blocos_)
    except SemRecurso as exc:
        raise ValueError(f"recursos do Olho indisponíveis: {exc}") from exc
    pasta.mkdir(parents=True, exist_ok=True)
    pedidos = {nome: preparar(malha, Persp(d["olho"], d["alvo"], d.get("fov", 70), tamanho), noite=d.get("noite", False))
               for nome, d in vistas.items()}
    n = min(4, len(pedidos), max(1, (os.cpu_count() or 2) // 2))
    if n > 1:
        with ProcessPoolExecutor(n) as fila:
            imagens = list(fila.map(pintar, *zip(*pedidos.values())))
    else:
        imagens = [pintar(*pd) for pd in pedidos.values()]
    out = {}
    for nome, im in zip(pedidos, imagens):
        out[nome] = pasta / f"{nome}.png"
        im.save(out[nome])
    return out


def rascunho(v, lugar, p, montagem, pasta, so=()):
    """O laço curto do autor: refaz os gigantes e as rochas pela ficha de agora, em cima do chão guardado, e desenha
    pequeno. Não vale como evidência do ciclo: chão, água, cenas e árvores sorteadas são os da última montagem."""
    from .terreno import arvores
    caixa, vistas = enquadramentos(v, lugar, p)
    if set(so) - set(vistas):
        raise ValueError(f"vista desconhecida, use {', '.join(vistas)}")
    c, arv, pecas = montagem
    arv = arvores.refazer_gigantes(c, arv, v.vegetacao, v.semente, caixa)
    b = blocos(v, (c, arv, pecas), caixa)
    r = dict(medidas={}, falhas=[], avisos=[])
    ficha = arte.FICHAS / v.id / f"{lugar}.yaml"
    if ficha.exists():
        verificar(v, yaml.safe_load(ficha.read_bytes()), b, caixa, r)
    for k, n in r["medidas"].items():
        if k.count(".") == 1:                              # sem a conta câmera a câmera
            print(f"  {k}: {n}")
    imagens = fotografar(b, {k: d for k, d in vistas.items() if not so or k in so}, pasta, (TAMANHO[0] // 2, TAMANHO[1] // 2))
    return r, imagens


def gerar(v, lugar, p, montagem, destino, r):
    if destino.exists():
        raise ValueError(f"pasta de vistas já existente, escolha outro nome: {destino}")
    caixa, vistas = enquadramentos(v, lugar, p)
    ficha = arte.FICHAS / v.id / f"{lugar}.yaml"
    tec = yaml.safe_load(ficha.read_bytes()) if ficha.exists() else {}
    b = blocos(v, montagem, caixa)
    verificar(v, tec, b, caixa, r)
    r["externa"] = dict(ficha=arte.assinatura([caixa, vistas, TAMANHO]),
                        imagens={nome: hashlib.sha256(png.read_bytes()).hexdigest()
                                 for nome, png in fotografar(b, vistas, destino).items()})
    return tec
