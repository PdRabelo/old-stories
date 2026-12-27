"""Os distritos de uma vitrine: cada um é uma pasta com a mesma forma da vitrine, para um autor por pasta.

    vitrines/<v>/distritos/<d>/
      distrito.yaml           id, nome, contorno, lei, e o que vale para ele todo (bioma, chao)
      terreno/ agua/ vegetacao/ lugares/ construcoes/ ocupantes/ marcas.json fotos.yaml

Quem lê a vitrine (mesa.dados.carregar) recebe tudo junto: primeiro a pasta da vitrine, depois os distritos em ordem de
nome. O que é da região inteira (base, mar, erosão, rios que atravessam) fica na pasta da vitrine; o distrito só mexe
dentro do contorno dele. As marcas da página vão sozinhas para o marcas.json do distrito onde estão.
Formato: docs/MESA_FORMATO.md, "Distritos".
"""

from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path

FORMATO_MARCAS = 1
SO_DA_VITRINE = ("base", "mar", "erosao")        # pincéis que valem para a região inteira
FOLGA = 96                                       # quanto um item de distrito pode passar do contorno (blocos)


def pastas(pasta: Path) -> list[tuple[str | None, Path]]:
    """[(None, a vitrine), (id, distrito), ...]: todas as pastas de onde os dados saem, na ordem de aplicação."""
    pasta = Path(pasta)
    return [(None, pasta)] + [(p.parent.name, p.parent) for p in sorted(pasta.glob("distritos/*/distrito.yaml"))]


def arquivos(pasta: Path, padrao: str) -> list[Path]:
    """Os arquivos que casam com `padrao` na vitrine e nos distritos (`ocupantes/*.yaml`)."""
    return [f for _, p in pastas(pasta) for f in sorted(p.glob(padrao))]


def obra(pasta: Path, cid: str, ext: str = ".py") -> Path:
    """O arquivo da construção, onde quer que ela more. Sem nenhum, o caminho na pasta da vitrine."""
    achado = [p / "construcoes" / f"{cid}{ext}" for _, p in pastas(pasta)]
    return next((a for a in achado if a.exists()), achado[0])


def caminho_terreno(pasta: Path, arquivo: str) -> Path:
    """O arquivo de um item de terreno pelo `_arquivo` dele (os de distrito trazem o caminho desde a vitrine)."""
    return Path(pasta) / arquivo if "/" in arquivo else Path(pasta) / "terreno" / arquivo


# ---------------------------------------------------------------- as marcas da página

def _arqs(pasta: Path) -> list[Path]:
    return [p / "marcas.json" for _, p in pastas(pasta) if (p / "marcas.json").exists()]


def versao_marcas(pasta: Path) -> str:
    arqs = _arqs(pasta)
    if not arqs:
        return "vazio"
    h = hashlib.sha1()
    for i, a in enumerate(arqs):
        h.update((b"\0" + str(a.parent.name).encode() + b"\0") * bool(i) + a.read_bytes())
    return h.hexdigest()[:12]


def ler_marcas(pasta: Path) -> list[dict]:
    return [m for a in _arqs(pasta) for m in json.loads(a.read_text(encoding="utf-8")).get("marcas", [])]


def _texto(marcas: list) -> str:
    """Uma marca por linha: o diff fica legível."""
    linhas = ",\n".join("  " + json.dumps(m, ensure_ascii=False) for m in marcas)
    return '{"formato": %d, "marcas": [\n%s\n]}\n' % (FORMATO_MARCAS, linhas) if marcas else \
        '{"formato": %d, "marcas": []}\n' % FORMATO_MARCAS


def gravar_marcas(pasta: Path, marcas: list) -> str:
    """Cada marca vai para o arquivo do distrito onde o ponto dela está; só os arquivos que mudaram são gravados (o
    autor do distrito vizinho não vê diferença nos dele). Cada gravação é atômica."""
    from .dados import dentro_poligono, ponto_da_marca
    import yaml
    todas = pastas(pasta)
    contornos = {d: (yaml.safe_load((p / "distrito.yaml").read_text(encoding="utf-8")) or {}).get("contorno") or []
                 for d, p in todas[1:]}
    por = {d: [] for d, _ in todas}
    for m in marcas:
        x, z = ponto_da_marca(m)
        por[next((d for d, c in contornos.items() if len(c) >= 3 and dentro_poligono(x, z, c)), None)].append(m)
    for d, p in todas:
        arq = p / "marcas.json"
        if d is not None and not por[d] and not arq.exists():
            continue
        texto = _texto(por[d])
        if arq.exists() and arq.read_text(encoding="utf-8") == texto:
            continue
        tmp = arq.with_suffix(".json.tmp")
        tmp.write_text(texto, encoding="utf-8")
        os.replace(tmp, arq)
    return versao_marcas(pasta)


# ---------------------------------------------------------------- juntar

def juntar_vegetacao(nome: str, partes: list[tuple[str | None, dict]], erros: list[str]) -> dict:
    """chao.yaml ou arvores.yaml da vitrine e dos distritos num só: listas emendam, mapas se somam. Um distrito não
    redefine o que outro já definiu (tipo de chão, espécie) nem os padrões da região."""
    out: dict = {}
    for d, parte in partes:
        for k, val in parte.items():
            onde = f"distritos/{d}/vegetacao/{nome}.yaml" if d else f"vegetacao/{nome}.yaml"
            if k not in out:
                if d and not isinstance(val, (list, dict)):
                    erros.append(f"{onde}: '{k}' é da região inteira: fica na vegetacao/{nome}.yaml da vitrine")
                    continue
                out[k] = list(val) if isinstance(val, list) else dict(val) if isinstance(val, dict) else val
            elif isinstance(val, list) and isinstance(out[k], list):
                out[k] += val
            elif isinstance(val, dict) and isinstance(out[k], dict):
                rep = sorted(set(out[k]) & set(val))
                if rep:
                    erros.append(f"{onde}: {k} já definido antes: {', '.join(map(str, rep))} (use outro nome, com o do distrito)")
                out[k].update({a: b for a, b in val.items() if a not in rep})
            else:
                erros.append(f"{onde}: '{k}' é da região inteira: fica na vegetacao/{nome}.yaml da vitrine")
    return out


def chao_dos_distritos(distritos: dict) -> list[dict]:
    """O chão que cobre o distrito todo (`chao:` do distrito.yaml), com a fronteira misturada em `borda` blocos. Vem
    antes das outras áreas: qualquer área pintada fica por cima."""
    return [{"id": f"distrito_{d}", "tipo": c["chao"], "pontos": c["contorno"], "borda": c.get("borda", 40)}
            for d, c in distritos.items() if c.get("chao") and len(c.get("contorno") or []) >= 3]


def checar(v) -> None:
    """O distrito só mexe no que é dele, e dois não disputam o mesmo chão."""
    import numpy as np
    from .terreno.campo import Grade, dist_poligono
    from .terreno.pacote import DESIGN
    import re
    tx, tz = v.config["tamanho"]["x"], v.config["tamanho"]["z"]
    g = Grade.pixels(16, 16, 32, tx // 32, tz // 32)
    dono = np.zeros(g.forma, dtype=int)
    nomes = list(v.distritos)
    biomas = set()
    if any(c.get("bioma") for c in v.distritos.values()):
        for f in (DESIGN / "biomes").glob("*.yaml"):
            biomas |= set(re.findall(r"\bid:\s*([a-z0-9_]+:[a-z0-9_]+)", f.read_text(encoding="utf-8")))
    tipos = (v.vegetacao.get("chao") or {}).get("tipos") or {}
    for i, (d, c) in enumerate(v.distritos.items(), 1):
        onde = f"distritos/{d}/distrito.yaml"
        if c.get("id") != d:
            v.erros.append(f"{onde}: id '{c.get('id')}' diferente do nome da pasta")
        if len(c.get("contorno") or []) < 3:
            v.erros.append(f"{onde}: falta contorno (3+ pontos)")
            continue
        if c.get("bioma") and c["bioma"] not in biomas:
            v.erros.append(f"{onde}: bioma '{c['bioma']}' não está em design/biomes")
        if c.get("chao") and c["chao"] not in tipos:
            v.erros.append(f"{onde}: chao '{c['chao']}' não é um tipo do vegetacao/chao.yaml")
        dentro = dist_poligono(g, c["contorno"], 1.0) > 0
        for j in sorted(set(dono[dentro].tolist()) - {0}):
            n = int((dentro & (dono == j)).sum())
            if n * 32 * 32 > 0.02 * dentro.sum() * 32 * 32:
                v.erros.append(f"{onde}: {n * 1024} blocos² em cima do distrito '{nomes[j - 1]}'")
        dono[dentro & (dono == 0)] = i

        def fora(pts):
            q = np.asarray(pts, dtype=float).reshape(-1, 2)
            return [(int(x), int(z)) for x, z in q
                    if _longe(x, z, c["contorno"]) > FOLGA]
        for it in v.terreno + v.terreno_propostas + [x for xs in v.agua.values() for x in xs]:
            if it.get("_distrito") != d:
                continue
            if it.get("pincel") in SO_DA_VITRINE:
                v.erros.append(f"distritos/{d}: '{it['id']}' ({it['pincel']}) vale para a região inteira: "
                               f"fica no terreno/ da vitrine")
                continue
            pts = it.get("pontos") or ([it["centro"][:2]] if it.get("centro") else [])
            ruins = fora(pts) if pts else []
            if ruins:
                v.erros.append(f"distritos/{d}: '{it['id']}' sai do distrito em {ruins[0]} (mais de {FOLGA} blocos do contorno)")
        for e in [*v.lugares.values(), *v.construcoes.values()]:
            pos = e.dados.get("posicao")
            if e.distrito == d and pos and fora([(pos["x"], pos["z"])]):
                v.erros.append(f"{e.ref}: está na pasta do distrito '{d}' mas fica fora dele")


def _longe(x: float, z: float, contorno) -> float:
    """Distância até o contorno; 0 dentro."""
    import numpy as np
    from .dados import dentro_poligono
    if dentro_poligono(x, z, contorno):
        return 0.0
    p = np.asarray(contorno, dtype=float)
    q = np.roll(p, -1, axis=0)
    d = q - p
    t = np.clip(((x - p[:, 0]) * d[:, 0] + (z - p[:, 1]) * d[:, 1]) / np.maximum((d ** 2).sum(1), 1e-9), 0, 1)
    return float(np.hypot(p[:, 0] + t * d[:, 0] - x, p[:, 1] + t * d[:, 1] - z).min())
