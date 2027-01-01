"""Leitura de um trecho já gerado. Fichas em avaliacoes/<vitrine>, fora das fontes do pacote."""

from __future__ import annotations

import hashlib
import json
from collections import Counter
from functools import lru_cache
from heapq import heappop, heappush
from math import dist, floor
from pathlib import Path

import numpy as np
import yaml

from osw.core import anvil
from . import arte, construir, foto, mundo
from .dados import ID_RE
from .obra.inspetor import PERIGO, sem_colisao
from .olho.raster import Persp
from .terreno import carta, plantas

RAIZ = Path(__file__).resolve().parents[1]
MAPA = RAIZ / "out" / "terreno" / "regiao"
SAIDA = RAIZ / "out" / "avaliacoes"
FORMATO = 1


def leitor(save, origem):
    @lru_cache(maxsize=128)
    def chunk(cx, cz):
        c = anvil.ler_chunk(save, cx, cz)
        if c is None:
            raise ValueError(f"chunk ausente ou incompleto em ({cx}, {cz}) no save {save.name}")
        return c

    def bloco(x, y, z):
        x, z = int(x) + origem["x"], int(z) + origem["z"]
        return chunk(x // 16, z // 16).estado(x, int(y), z).name

    return bloco


def componentes(celulas):
    """Conexão por lados, sem unir cantos."""
    restantes = set(celulas)
    while restantes:
        fila = [restantes.pop()]
        for x, z in fila:
            for p in ((x-1, z), (x+1, z), (x, z-1), (x, z+1)):
                if p in restantes:
                    restantes.remove(p)
                    fila.append(p)
        yield fila


def vao(a, b):
    """Mínima entre bordas de células no plano XZ. Limita a memória em manchas grandes."""
    if a is b:
        return 0.
    a, b = np.asarray(a), np.asarray(b)
    menor = float("inf")
    for i in range(0, len(a), 64):
        delta = np.abs(a[i:i+64, None, :] - b[None, :, :])
        menor = min(menor, float((np.maximum(0, delta - 1) ** 2).sum(axis=2).min()))
    return menor ** .5


def colunas(caixa):
    x0, z0, x1, z1 = caixa
    for x in range(x0, x1):
        for z in range(z0, z1):
            yield x, z


def _faixa(bloco, p, y):
    caixa = p["caixa"]
    eixo = {"x": 0, "z": 1}[p["eixo"]]
    livres, impedimentos = set(), Counter()
    for x, z in colunas(caixa):
        if bloco(x, y, z) not in p["materiais"]:
            continue
        for altura in (y+1, y+2):
            b = bloco(x, altura, z)
            curto = b.removeprefix("minecraft:")
            if not sem_colisao(curto) or curto in PERIGO:
                impedimentos[b] += 1
                break
        else:
            livres.add((x, z))
    passa = any(min(a[eixo] for a in g) == caixa[eixo] and
                max(a[eixo] for a in g) == caixa[eixo+2]-1 for g in componentes(livres))
    return passa, len(livres), len(livres) + impedimentos.total(), impedimentos


def piso(bloco, p, r):
    nome = p["nome"]
    # Uma faixa precisa atravessar em uma única cota. Nunca somar pisos de andares diferentes.
    faixas = [(*_faixa(bloco, p, y), y) for y in p["niveis"]]
    passa, livres, total, impedimentos, y = max(faixas, key=lambda item: item[:3])
    r["medidas"].update({f"{nome}.piso": total, f"{nome}.livre": livres, f"{nome}.passagem": int(passa)})
    if total:
        r["medidas"][f"{nome}.y"] = y
    r["obstaculos"] = dict(sorted(impedimentos.items()))
    if not passa:
        r["falhas"].append(f"{nome}: sem faixa de piso livre no eixo {p['eixo']} em {p['niveis']}, caixa {p['caixa']}")


def travessia(bloco, p, r):
    grupos = list(componentes((x, z) for x, z in colunas(p["caixa"])
                              if bloco(x, p["y"], z) == p["bloco"]))
    r["medidas"]["travessia.manchas"] = len(grupos)
    indice = {c: g for g in grupos for c in g}
    paradas = list(p["paradas"])
    if len(paradas) < 2:
        raise ValueError("a travessia precisa de pelo menos duas paradas")
    for nome, pos in p["paradas"].items():
        if tuple(pos) not in indice:
            r["falhas"].append(f"{nome}: falta {p['bloco']} em {pos}, y={p['y']}")
    for a, b in zip(paradas, paradas[1:]):
        ga, gb = (indice.get(tuple(p["paradas"][k])) for k in (a, b))
        if ga is None or gb is None:
            continue
        d = vao(ga, gb)
        r["medidas"][f"vao.{a}.{b}"] = round(d, 2)
        if d > p["revisar_acima"]:
            r["avisos"].append(f"{a} → {b}: vão direto de {d:.2f} blocos, testar salto nos dois sentidos")


ABRE = ("_door", "_fence_gate")


def com_moradores(v, cs: dict) -> dict:
    """`moradores: true` num caminho: de cada morador das obras dali até a primeira parada, e de volta, a pé. Os lugares saem do
    postos.json do último `construir`, então casa nova entra sozinha na conta."""
    arq = Path(v.pasta) / "postos.json"
    obras = json.loads(arq.read_text(encoding="utf-8"))["construcoes"] if arq.exists() else {}
    out = {}
    for nome, c in cs.items():
        out[nome] = c
        if not c.get("moradores"):
            continue
        x0, z0, x1, z1 = c["caixa"]
        for o in obras.values():
            for q in o["postos"]:
                if q["de"] != "obra":
                    continue                               # o meio da planta é palpite, ninguém trabalha ali
                x, z = q["local"]
                if x0 <= x < x1 and z0 <= z < z1:
                    out[f"{nome}.{q['nome']}"] = {**c, "paradas": [c["paradas"][0], [x, int(q["y"]), z]]}
    return out


def caminhos(bloco, p, r):
    """Anda de verdade entre as paradas, na ida e na volta, com o corpo do jogador (1 x 2) sobre os blocos finais.

    Sobe 1, desce até 3 e pula até `salto` blocos sem chão (também na diagonal); água não conta como chão nem como passagem.
    Todo bloco com colisão vale por inteiro (laje, escada, folha gigante): bom para achar o que tapa o caminho, não
    para provar um pulo no limite. Porta e portão se abrem. A parada é [x, z] (o piso mais baixo dali) ou [x, y, z] (o pé, até
    um acima)."""
    @lru_cache(maxsize=None)
    def solido(x, y, z):
        curto = bloco(x, y, z).removeprefix("minecraft:")
        return not sem_colisao(curto) and not curto.endswith(ABRE) and curto not in PERIGO and curto != "water"

    @lru_cache(maxsize=None)
    def livre(x, y, z):
        curto = bloco(x, y, z).removeprefix("minecraft:")
        return (sem_colisao(curto) or curto.endswith(ABRE)) and curto not in PERIGO and curto != "water"

    def cabe(x, y, z):
        return livre(x, y, z) and livre(x, y + 1, z)

    for nome, c in p.items():
        x0, z0, x1, z1 = c["caixa"]
        y0, y1 = c["y"]
        salto = int(c.get("salto", 2))

        def em_pe(x, y, z):
            return y0 <= y <= y1 and x0 <= x < x1 and z0 <= z < z1 and solido(x, y - 1, z) and cabe(x, y, z)

        def passos(q):
            x, y, z = q
            for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (1, -1), (-1, 1), (-1, -1)):
                for n in range(1, salto + 2):
                    a, b = x + dx * n, z + dz * n
                    if not (x0 <= a < x1 and z0 <= b < z1):
                        break
                    if dx and dz and not (cabe(a - dx, y, b) and cabe(a, y, b - dz)):
                        break                              # na diagonal o corpo raspa nas duas quinas
                    if em_pe(a, y + 1, b) and livre(x, y + 2, z):
                        yield (a, y + 1, b), n > 1
                        break
                    if not cabe(a, y, b) or (n > 1 and not livre(a, y + 2, b)):
                        break                              # algo na altura do corpo fecha o rumo
                    h = next((h for h in range(y, y - 4, -1) if em_pe(a, h, b)), None)
                    if h is not None and all(livre(a, k, b) for k in range(h, y)):
                        yield (a, h, b), n > 1
                        break

        paradas = [tuple(q) for q in c["paradas"]]
        andares = [(q[1], q[1] + 1) if len(q) == 3 else (y0, y1) for q in paradas]
        pes = [next((p for p in ((q[0], y, q[-1]) for y in range(a, b + 1)) if em_pe(*p)), None) for q, (a, b) in zip(paradas, andares)]
        for q, p, (a, b) in zip(pes, paradas, andares):
            if q is None:
                r["falhas"].append(f"caminho {nome}: não dá para ficar de pé em ({p[0]}, {p[-1]}) entre y={a} e {b}")
        if None in pes:
            continue
        total, pulos = 0, 0
        for a, b in [*zip(pes, pes[1:]), *zip(pes[:0:-1], pes[-2::-1])]:
            veio, custo, fila = {a: None}, {a: 0}, [(0, a)]       # um pulo custa mais: só conta onde não há volta
            while fila:
                d, q = heappop(fila)
                if q == b:
                    break
                if d > custo[q]:
                    continue
                for prox, pulo in passos(q):
                    novo = d + (6 if pulo else 1)
                    if novo < custo.get(prox, 1e9):
                        veio[prox], custo[prox] = (q, pulo), novo
                        heappush(fila, (novo, prox))
            if b not in veio:
                r["falhas"].append(f"caminho {nome}: sem passagem a pé de ({a[0]}, {a[2]}) para ({b[0]}, {b[2]})")
                continue
            q = b
            while veio[q]:
                q, pulo = veio[q]
                total, pulos = total + 1, pulos + pulo
        r["medidas"].update({f"caminho.{nome}.passos": total, f"caminho.{nome}.pulos": pulos})


def suspenso(bloco, pos, regra, limite):
    """A corda vertical precisa terminar em um dos apoios da copa dentro da caixa."""
    x, y, z = pos
    for h in range(y+1, limite):
        b = bloco(x, h, z)
        if b != regra["fio"]:
            return h > y+1 and b in regra["apoios"]
    return False


def visada(bloco, olho, alvo):
    """Aproximação por cubos. Retorna as leituras com folhagem opaca e transparente."""
    folha = False
    pts = np.linspace(olho, alvo, int(5 * dist(olho, alvo)) + 1)
    destino = tuple(np.floor(alvo).astype(int))
    for pos in np.floor(pts).astype(int):
        if tuple(pos) == destino:
            break
        b = bloco(*pos)
        if b.endswith("_leaves") or b == plantas.CORTINA:
            folha = True
        elif not sem_colisao(b.removeprefix("minecraft:")) and b != "minecraft:water":
            return 0, 0
    return int(not folha), 1


def foco(bloco, p, r):
    x0, y0, z0, x1, y1, z1 = p["caixa"]
    nome, m = p["nome"], r["medidas"]
    pontos = [(x, y, z) for x in range(x0, x1) for z in range(z0, z1) for y in range(y0, y1)
              if bloco(x, y, z) == p["bloco"]]
    m[f"{nome}.total"] = len(pontos)
    if "suspensao" in p:
        s = p["suspensao"]
        n = sum(suspenso(bloco, pos, s, y1) for pos in pontos)
        m[f"{nome}.na_copa"] = n
        if n < s["minimo"]:
            r["falhas"].append(f"{nome}: quantidade presa à copa abaixo do mínimo de {s['minimo']}")
    if not pontos:
        r["falhas"].append(f"{nome}: nenhum alvo no recorte")
        return
    alvos = np.asarray(pontos, float) + .5
    for camera, olho in p["olhos"].items():
        if not 0 < p["fov"] < 180 or (olho[0], olho[2]) == (p["alvo"][0], p["alvo"][2]):
            raise ValueError(f"câmera inválida em {camera}")
        cam = Persp(olho, p["alvo"], fov=p["fov"], tamanho=(1920, 1080))
        tela, w = cam.projeta(alvos)
        dentro = (w > 0) & (tela[:, :2] >= 0).all(axis=1) & (tela[:, :2] < cam.tamanho).all(axis=1)
        raios = [visada(bloco, olho, alvo) for alvo in alvos[dentro]]
        prefixo = f"{nome}.{camera}"
        m[f"{prefixo}.distancia_mediana"] = round(float(np.median(np.linalg.norm(alvos - olho, axis=1))), 1)
        m[f"{prefixo}.no_quadro"] = len(raios)
        m[f"{prefixo}.folhas_opacas"] = sum(a for a, b in raios)
        m[f"{prefixo}.folhas_transparentes"] = sum(b for a, b in raios)


def alvo_foto(v, p, r):
    ponto = next((f for f in foto.pontos(v) if f.id == p["ponto"]), None)
    marca = next((m for m in v.marcas if m["id"] == p["marca"] and m["estado"] == "feita"), None)
    if not ponto or not marca:
        raise ValueError(f"foto {p['ponto']} ou marca feita {p['marca']} não encontrada")
    d = dist((ponto.para[0], ponto.para[-1]), marca["pontos"][0])
    r["medidas"][f"foto.{ponto.id}.desvio_xz"] = round(d, 2)
    if d > p["revisar_acima"]:
        r["avisos"].append(f"{ponto.id}: alvo a {d:.1f} blocos da marca {p['marca']}, conferir enquadramento")


def _publicacao(v):
    save = mundo.save(v)
    versao = construir.revisao(v)
    if not construir.publicada(MAPA, versao) or not construir.publicada(save / "oldstories/worldgen", versao):
        raise ValueError("fontes, mapa e pacote instalado precisam ter a mesma revisão para medir")
    info = json.loads((MAPA / "info.json").read_text(encoding="utf-8"))
    tx, tz = (v.config["tamanho"][k] for k in ("x", "z"))
    if info["vitrine"] != v.id or info["tamanho"] != [tx, tz]:
        raise ValueError("o mapa publicado é de outra vitrine ou tamanho")
    return save, versao, info


def chunks_da_ficha(v, ficha, margem=2):
    """Os chunks que a ficha lê bloco a bloco, com o espaço entre cada câmera e o que ela procura."""
    o, cs = v.config["origem_mundo"], set()
    for secao, caixa in areas(ficha):
        if secao == "superficie":      # sai do mapa de alturas, sem abrir chunk
            continue
        n = len(caixa) // 2
        olhos = list(ficha[secao].get("olhos", {}).values()) if secao == "foco" else []
        xs = [caixa[0], caixa[n], *(p[0] for p in olhos)]
        zs = [caixa[n-1], caixa[-1], *(p[2] for p in olhos)]
        (x0, x1), (z0, z1) = ((int(floor(min(c) + d - margem)) // 16, int(floor(max(c) + d + margem)) // 16)
                              for c, d in ((xs, o["x"]), (zs, o["z"])))
        cs |= {(cx, cz) for cx in range(x0, x1 + 1) for cz in range(z0, z1 + 1)}
    return cs


def do_motor(v, ficha, artistica=None):
    """Um servidor sem tela gera, numa cópia, os chunks que as duas fichas leem. O save não é tocado."""
    from .recolher import gerar_gabarito
    save = _publicacao(v)[0]
    cs = chunks_da_ficha(v, ficha)
    return gerar_gabarito(save, cs | arte.chunks(v, artistica) if artistica else cs)


def avaliar(v, ficha, copia=None):
    """Mede o save, ou a `copia` que saiu de `do_motor`."""
    save, versao, info = _publicacao(v)
    tx, tz = info["tamanho"]
    if not isinstance(ficha, dict) or not ficha or set(ficha) - {"superficie", "piso", "travessia", "foco", "foto", "caminhos"}:
        raise ValueError("ficha vazia ou seção de avaliação desconhecida")
    for secao, caixa in areas(ficha):
        n = 3 if secao == "foco" else 2
        if (len(caixa) != 2*n or not all(type(i) is int for i in caixa)
                or not all(a < b for a, b in zip(caixa[:n], caixa[n:]))
                or caixa[0] < 0 or caixa[n-1] < 0 or caixa[n] > tx or caixa[-1] > tz):
            raise ValueError(f"caixa inválida em {secao}")
    r = {"revisao": versao, "medidas": {}, "falhas": [], "avisos": []}
    if copia:
        r["fonte"] = "motor"
    bloco = leitor(copia or save, v.config["origem_mundo"])
    if "superficie" in ficha:
        x, z, X, Z = ficha["superficie"]
        h = np.memmap(MAPA / "altura.bin", dtype="<u2", mode="r", shape=(tz, tx))
        dados = carta.medidas(h[z:Z, x:X].astype(float) - info["altura_base"])
        r["medidas"].update({f"superficie.{k}": a for k, a in dados.items() if isinstance(a, (int, float))})
    for chave, func in (("piso", piso), ("travessia", travessia), ("caminhos", caminhos), ("foco", foco)):
        if chave in ficha:
            func(bloco, com_moradores(v, ficha[chave]) if chave == "caminhos" else ficha[chave], r)
    if "foto" in ficha:
        alvo_foto(v, ficha["foto"], r)
    return r


def areas(ficha):
    """(seção, caixa) de tudo o que a ficha técnica olha."""
    for secao, p in ficha.items():
        if secao == "superficie":
            yield secao, p
        elif secao == "caminhos":
            yield from ((secao, c["caixa"]) for c in p.values())
        elif secao != "foto":
            yield secao, p["caixa"]


def assinatura(ficha):
    # Preservar a ordem das paradas, ignorar mudanças de comentário e espaços.
    return hashlib.sha256(json.dumps(ficha).encode()).hexdigest()


def comparar(atual, antes):
    if any(antes[k] != atual[k] for k in ("formato", "vitrine", "lugar", "ficha")):
        raise ValueError("comparação exige a mesma ficha, vitrine, lugar e versão do avaliador")
    a, b = antes["medidas"], atual["medidas"]
    if atual.get("fonte", "save") != antes.get("fonte", "save"):
        raise ValueError("compare leituras da mesma fonte (prévia, Olho, motor ou save)")
    return {"revisao_anterior": antes["revisao"],
            "diferencas": {k: round(b[k] - a[k], 5) for k in b if k in a and a[k] != b[k]},
            "sem_leitura": sorted(a.keys() - b.keys()), "novas": sorted(b.keys() - a.keys()),
            "falhas_resolvidas": sorted(set(antes["falhas"]) - set(atual["falhas"]))}


def imprimir(r):
    origem = "montagem de " + r["revisao"] if r.get("fonte") in ("previa", "externa") else "pacote " + r["revisao"][:12]
    if r.get("fonte") == "motor":
        origem += ", gerado pelo motor numa cópia"
    print(f"{r['vitrine']} / {r['lugar']}  |  {origem}")
    comp = r.get("comparacao")
    for k, valor in r["medidas"].items():
        d = comp and comp["diferencas"].get(k)
        print(f"  {k}: {valor}" + (f" ({d:+g})" if d is not None else ""))
    if r.get("obstaculos"):
        print("  sobre o piso:", r["obstaculos"])
    if comp:
        print(f"Comparação com {comp['revisao_anterior'][:12]}: {len(comp['diferencas'])} medida(s) alterada(s)")
        for k in ("sem_leitura", "novas", "falhas_resolvidas"):
            for s in comp[k]:
                print(f"  {k}: {s}")
    for chave, rotulo in (("falhas", "FALHA"), ("avisos", "REVISAR")):
        for texto in r[chave]:
            print(f"{rotulo}  {texto}")
    if "arte" in r:
        arte.imprimir(r["arte"])
        if comp:
            if comp.get("arte") is None:
                print("  Sem base artística compatível para essa comparação.")
            else:
                for k, delta in comp["arte"]["diferencas"].items():
                    print(f"  {k} {delta:+g} p.p. em relação à base escolhida")
    if "arquivo" in r:
        print(f"Leitura guardada em {r['arquivo']}")


def _rascunho(v, lugar, ficha, pasta, so):
    from .externa import rascunho
    from .terreno import guardado
    if not guardado.existe(v.id):
        raise ValueError("sem montagem guardada da vitrine, rode mesa terreno")
    *montagem, meta = guardado.carregar(v.id)
    r, imagens = rascunho(v, lugar, ficha, montagem, pasta, so)
    print(f"rascunho sobre a montagem de {meta['quando']} (gigantes e rochas pela ficha de agora)")
    for png in imagens.values():
        print(" ", png)
    for chave, rotulo in (("falhas", "FALHA"), ("avisos", "REVISAR")):
        for texto in r[chave]:
            print(f"{rotulo}  {texto}")
    return 0


def rodar(v, a):
    try:
        if v.erros:
            raise ValueError("vitrine inválida, rode 'mesa validar' com a mesma vitrine")
        for nome in (a.id, a.guardar, a.comparar):
            if nome is not None and not ID_RE.fullmatch(nome):
                raise ValueError("use nomes com letras minúsculas, números e _, começando por letra")
        pasta_fichas = RAIZ / "avaliacoes" / v.id
        artistica = pasta_fichas / "arte" / f"{a.id}.yaml"
        externa = getattr(a, "externa", False)
        pasta = SAIDA / v.id / a.id
        if externa and (not a.guardar or a.previa):
            raise ValueError("use --externa --guardar NOME sem --previa")
        motor = getattr(a, "motor", False)
        if motor and (externa or getattr(a, "previa", False)):
            raise ValueError("--motor mede os chunks gerados; use sem --externa nem --previa")
        if getattr(a, "rascunho", None) is not None:
            return _rascunho(v, a.id, arte.ler(artistica), pasta / "rascunho", a.rascunho)
        anterior = None
        if a.comparar:
            anterior = json.loads((pasta / f"{a.comparar}.json").read_text(encoding="utf-8"))
            if externa and anterior.get("fonte") != "externa":
                raise ValueError("compare o Olho com outra leitura externa")
        if externa or getattr(a, "previa", False):
            from .terreno import guardado
            if not guardado.existe(v.id):
                raise ValueError("sem montagem guardada da vitrine, rode mesa terreno")
            c, arv, pecas, meta = guardado.carregar(v.id)
            if arv is None:
                raise ValueError("montagem sem árvores")
            ficha = arte.ler(artistica)
            r = dict(fonte="previa", revisao=meta["quando"], medidas={}, falhas=[], avisos=[])
            r["arte"] = arte.resumo(arte.analisar(v, artistica, (c, arv, pecas), meta["quando"]))
            if externa:
                from .externa import gerar
                if (pasta / f"{a.guardar}.json").exists():
                    raise ValueError("leitura já guardada, use outro nome")
                r["fonte"] = "externa"
                tecnica = gerar(v, a.id, ficha, (c, arv, pecas), pasta / "olho" / a.guardar, r)
                ficha = [ficha, tecnica, r["externa"]["ficha"]]
        else:
            arq = pasta_fichas / f"{a.id}.yaml"
            copia = None
            if motor and not arq.exists():
                raise ValueError("--motor precisa da ficha técnica do lugar")
            if artistica.is_file() and not arq.exists():
                ficha = arte.ler(artistica)
                r = dict(revisao=_publicacao(v)[1], medidas={}, falhas=[], avisos=[])
            else:
                ficha = yaml.safe_load(arq.read_bytes())
                if motor:
                    copia = do_motor(v, ficha, artistica if artistica.is_file() else None)
                r = avaliar(v, ficha, copia)
            if artistica.is_file():
                r["arte"] = arte.resumo(arte.analisar(v, artistica, revisao=r["revisao"], copia=copia))
        r.update(formato=FORMATO, vitrine=v.id, lugar=a.id, ficha=assinatura(ficha))
        if a.comparar:
            r["comparacao"] = comparar(r, anterior)
            if "arte" in r:
                r["comparacao"]["arte"] = arte.diferenca(anterior.get("arte"), r["arte"])
        if a.guardar:
            pasta.mkdir(parents=True, exist_ok=True)
            destino = pasta / f"{a.guardar}.json"
            with destino.open("x", encoding="utf-8") as f:
                json.dump(r, f, ensure_ascii=False, indent=2)
            r["arquivo"] = str(destino)
        if a.json:
            print(json.dumps(r, ensure_ascii=False, indent=2))
        else:
            imprimir(r)
        return 2 if a.exigir and r["falhas"] else 0
    except (OSError, RuntimeError, ValueError, TypeError, AttributeError, KeyError, IndexError, yaml.YAMLError) as e:
        print(json.dumps({"erro": str(e)}, ensure_ascii=False) if a.json else f"ERRO: {e}")
        return 1
