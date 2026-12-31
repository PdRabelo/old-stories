"""Direção por vista. Separa evidências da montagem, do save e das fotos de jogo."""
from __future__ import annotations

import hashlib
import json
from dataclasses import asdict
from datetime import datetime
from pathlib import Path
from tempfile import NamedTemporaryFile

import numpy as np
import yaml
from PIL import Image

from . import composicao, mundo
from .dados import ID_RE

RAIZ = Path(__file__).resolve().parents[1]
FICHAS = RAIZ / "avaliacoes"
SAIDA = RAIZ / "out" / "avaliacoes"
VERSAO = 1

DICAS = {
    "marco": ("testar uma massa maior ou desobstruir a vista", "devolver espaço ao entorno"),
    "recorte": ("afastar o fundo da silhueta", "aproximar um plano de fundo"),
    "visivel": ("rever obstáculos entre a câmera e o marco", "experimentar uma revelação mais gradual"),
    "agua": ("abrir uma faixa de água entre as folhas", "testar uma margem mais próxima"),
    "flora_local": ("trazer a vegetação regional para a vista", "reservar uma clareira"),
    "vegetacao": ("rever porte e distribuição da vegetação", "deixar um intervalo entre as copas"),
    "aberto": ("abrir o horizonte", "compor o horizonte dentro do alcance"),
    "perto": ("experimentar uma moldura próxima", "liberar a frente da câmera"),
    "meio": ("criar uma transição no plano médio", "separar as massas intermediárias"),
    "fundo": ("testar um marco distante", "trazer uma massa para o plano médio"),
}


def assinatura(obj):
    return hashlib.sha256(json.dumps([VERSAO, obj], sort_keys=True).encode()).hexdigest()


def fichas(v):
    return sorted((FICHAS / v.id / "arte").glob("*.yaml"))


def painel(v, pasta):
    from . import ciclo
    lista = []
    for arq in fichas(v):
        try:
            p = ler(arq)
            raiz = pasta / v.id / arq.stem / "arte"
            dados = []
            for f in sorted(raiz.glob("*.json")):
                r = json.loads(f.read_text(encoding="utf-8"))
                if "foto" in r:
                    if r["foto"] not in p.get("fotos", []):
                        continue
                elif not r.get("erro") and r["ficha"] != assinatura(p):
                    continue
                dados.append(r)
            lista.append(dict(lugar=arq.stem, marco=p["marco"], fotos=p.get("fotos", []),
                              ciclos=ciclo.painel(raiz.parent / "ciclos"),
                              leituras=sorted(dados, key=lambda r: r["quando"], reverse=True)))
        except (ValueError, TypeError, KeyError, OSError, yaml.YAMLError) as e:
            lista.append(dict(lugar=arq.stem, erro=str(e)))
    return lista


def ler(arq):
    p = yaml.safe_load(arq.read_bytes())
    if not isinstance(p, dict) or not ID_RE.fullmatch(arq.stem):
        raise ValueError(f"ficha artística inválida em {arq}")
    if not p.get("marco") or not isinstance(p.get("vistas"), dict):
        raise ValueError("informe o marco e as vistas")
    for nome, vista in p["vistas"].items():
        if not ID_RE.fullmatch(nome) or not vista.get("intencao"):
            raise ValueError(f"nome ou intenção inválida em {nome}")
        for k, (lo, hi) in vista.get("metas", {}).items():
            if k not in DICAS or not 0 <= lo <= hi <= 100:
                raise ValueError(f"meta inválida em {nome}.{k}")
    for item in p.get("revelacoes", []):
        if (item["de"] not in p["vistas"] or item["para"] not in p["vistas"]
                or not -100 <= item["ganho_minimo"] <= 100):
            raise ValueError("revelação com câmera ausente ou ganho inválido")
    return p


def validar(v):
    from .foto import pontos
    for caminho in fichas(v):
        try:
            p = ler(caminho)
            composicao.Cena(p, v.config["tamanho"], validar=True)
            if (FICHAS / v.id / "olho" / caminho.name).is_file():
                from .externa import enquadramentos
                enquadramentos(v, caminho.stem, p)
            faltam = set(p.get("fotos", [])) - {f.id for f in pontos(v)}
            if faltam:
                raise ValueError(f"fotos ausentes: {sorted(faltam)}")
        except (OSError, AttributeError, KeyError, TypeError, ValueError, yaml.YAMLError) as e:
            yield f"arte/{caminho.name} · {e}"


def medir(p, cena):
    medidas, avisos, vistas = {}, [], []
    for nome, vista in p["vistas"].items():
        m, imagem = composicao.leitura(*cena.projetar(nome, p["alcance"]), p["planos"])
        medidas.update({f"{nome}.{k}": x for k, x in m.items()})
        vistas.append(dict(nome=nome, olho=vista["olho"], intencao=vista["intencao"], imagem=imagem))
        # em pé são 1,62; o degrau e a laje dão a folga. Câmera no ar aprova uma vista que ninguém tem
        pes = cena.pes(vista["olho"])
        if pes is not None and not 0 <= pes <= 2.7:
            avisos.append(f"{nome} · a câmera está {f'{pes:g} acima do chão' if pes > 0 else 'dentro de um bloco'}. "
                          "Pôr os olhos onde o jogador passa (chão + 1,62).")
        if not m["marco"]:
            avisos.append(f"{nome} · marco sem amostras visíveis. Conferir caixa, materiais, alcance e obstáculos.")
        amostras = [m]
        for i, _ in enumerate(vista.get("desvios", [])):
            outra, _ = composicao.leitura(*cena.projetar((nome, i), p["alcance"]), p["planos"], diagrama=False)
            amostras.append(outra)
        metas = vista.get("metas", {})
        for k, (lo, hi) in metas.items():
            valores = [a[k] for a in amostras if k in a]
            if len(valores) < len(amostras):
                avisos.append(f"{nome} · {k} sem leitura em parte da amostra. Conferir a presença do marco.")
            if not valores:
                continue
            if len(amostras) > 1:
                medidas[f"{nome}.{k}.min"] = min(valores)
                medidas[f"{nome}.{k}.max"] = max(valores)
            ok = sum(lo <= x <= hi for x in valores)
            if 0 < ok < len(valores):
                avisos.append(f"{nome} · {k} varia de {min(valores):g}% a {max(valores):g}%. "
                              f"Só {ok}/{len(amostras)} posições na faixa de {lo}–{hi}%. Conferir ao caminhar.")
            elif not ok and k in m:
                dica = DICAS[k][int(m[k] > hi)]
                avisos.append(f"{nome} · {k} {m[k]:g}% (faixa {lo}–{hi}%). {dica.capitalize()}.")
        if len(amostras) > 1 and metas:
            vistas[-1]["amostras"] = [dict(desvio=delta, valores={k: a.get(k) for k in metas})
                                      for delta, a in zip([[0, 0], *vista["desvios"]], amostras)]
            juntos = sum(all(k in a and lo <= a[k] <= hi for k, (lo, hi) in metas.items()) for a in amostras)
            medidas[f"{nome}.metas_juntas"] = round(100*juntos/len(amostras), 2)
            if not juntos:
                avisos.append(f"{nome} · nenhuma das {len(amostras)} posições reúne todas as metas. "
                              "Rever a composição ou as faixas antes de acrescentar detalhes.")
    for item in p.get("revelacoes", []):
        a, b = item["de"], item["para"]
        ganho = round(medidas[f"{b}.marco"] - medidas[f"{a}.marco"], 2)
        medidas[f"ganho.{a}.{b}"] = ganho
        if ganho < item["ganho_minimo"]:
            avisos.append(f"{a} → {b} · ganho de {ganho:g} p.p. Rever onde o caminho revela o marco.")
    return dict(marco=p["marco"], ficha=assinatura(p), medidas=medidas, avisos=avisos, vistas=vistas)


def diferenca(antes, agora):
    if not antes or antes["ficha"] != agora["ficha"] or antes["fonte"] != agora["fonte"]:
        return None
    a, b = antes["medidas"], agora["medidas"]
    return dict(quando=antes["quando"], diferencas={k: round(x-a[k], 3) for k, x in b.items() if k in a and x != a[k]},
                novas=sorted(b.keys()-a.keys()), sem_leitura=sorted(a.keys()-b.keys()))


def publicar(v, lugar, nome, dados):
    """Um arquivo por fonte, com troca atômica para a página nunca ler JSON parcial."""
    pasta = SAIDA / v.id / lugar / "arte"
    pasta.mkdir(parents=True, exist_ok=True)
    arq = pasta / f"{nome}.json"
    dados.update(lugar=lugar, quando=datetime.now().isoformat(timespec="seconds"))
    if arq.exists():
        antes = json.loads(arq.read_text(encoding="utf-8"))
        dados["comparacao"] = diferenca(antes, dados)
    with NamedTemporaryFile(dir=pasta, delete=False, encoding="utf-8", mode="w") as f:
        json.dump(dados, f, ensure_ascii=False, allow_nan=False)
    Path(f.name).replace(arq)
    return dados


def chunks(v, arq):
    """Os chunks que as vistas da ficha enxergam."""
    return composicao.Cena(ler(arq), v.config["tamanho"], validar=True).chunks(v.config["origem_mundo"])


def analisar(v, arq, montagem=None, revisao=None, copia=None):
    """Lê a montagem, o save, ou a `copia` que o motor acabou de gerar."""
    p = ler(arq)
    cena = composicao.Cena(p, v.config["tamanho"])
    if montagem is None:
        cena.do_save(copia or mundo.save(v), v.config["origem_mundo"])
        fonte = "motor" if copia else "save"
    else:
        cena.da_montagem(v, *montagem)
        fonte = "previa"
    r = medir(p, cena)
    r.update(fonte=fonte, revisao=revisao)
    return publicar(v, arq.stem, fonte, r)


def resumo(r):
    """As miniaturas ficam no painel. O agente recebe números, instruções e deltas."""
    return {**r, "vistas": [{k: x for k, x in v.items() if k != "imagem"} for v in r["vistas"]]}


def imprimir(r):
    print(f"Arte · {r['lugar']} · {r['fonte']} · {r['marco']}")
    m = r["medidas"]
    for k, x in m.items():
        if k.endswith(".marco"):
            nome = k.split(".")[0]
            itens = [f"{chave} {m[nome+'.'+chave]:g}%" for chave in
                     ("marco", "visivel", "recorte", "flora_local", "agua") if nome+"."+chave in m]
            print(f"  {nome} · " + " · ".join(itens))
        elif k.startswith("ganho."):
            print(f"  {k} {x:+g} p.p.")
    for aviso in r["avisos"]:
        print("  REVISAR", aviso)
    if r.get("comparacao"):
        dif = r["comparacao"]["diferencas"]
        print(f"  {len(dif)} medida(s) alterada(s) desde {r['comparacao']['quando']}")


def automatico(v, montagem=None, fotos=None, fonte=None, revisao=None, incompletas=()):
    """Diagnósticos opcionais. Um erro em uma ficha não invalida as demais nem interrompe a exportação."""
    for arq in fichas(v):
        try:
            if fotos is None:
                imprimir(analisar(v, arq, montagem))
            else:
                p = ler(arq)
                for ponto, caminho in fotos:
                    if ponto.id in p.get("fotos", []):
                        r = medir_foto(ponto, caminho, fonte)
                        r.update(revisao=revisao, completa=ponto.id not in incompletas,
                                 png=hashlib.sha256(caminho.read_bytes()).hexdigest())
                        publicar(v, arq.stem, "foto_" + ponto.id, r)
                        print(f"Arte · {ponto.id} · {r['medidas']}")
        except Exception as e:
            print(f"ARTE PENDENTE · {arq.stem} · {type(e).__name__}: {e}")
            if fotos is None:
                publicar_erro(v, arq.stem, str(e))


def publicar_erro(v, lugar, erro):
    try:
        publicar(v, lugar, "previa", dict(fonte="previa", ficha=None, erro=erro, medidas={}))
    except (OSError, ValueError, KeyError):
        pass


def medir_foto(ponto, caminho, fonte):
    """Contraste tonal robusto e cor do quadro renderizado. Nenhuma imagem é alterada."""
    with Image.open(caminho) as im:
        rgb = np.asarray(im.convert("RGB"), dtype=np.float32) / 255
        tamanho = im.size
    luma = rgb @ np.array([.2126, .7152, .0722], dtype=np.float32)
    p5, p95 = np.percentile(luma, [5, 95])
    m = {"contraste": p95-p5, "croma": (rgb.max(axis=2)-rgb.min(axis=2)).mean(),
         "sombras": (luma < .08).mean(), "luzes": (luma > .92).mean()}
    return dict(foto=ponto.id, fonte=fonte, ficha=assinatura([asdict(ponto), tamanho]),
                medidas={k: round(float(x)*100, 2) for k, x in m.items()})
