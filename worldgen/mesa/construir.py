"""Depois de construir a partir das marcas (E4, `python -m mesa construir`): o que volta para a mesa.

- as marcas que viraram terreno, obra ou peça passam de `aceita` a `feita`;
- as propostas da IA entram no marcas.json (autor `ia`, estado `proposta`), cada uma com `sobre` = a marca de que
  ela fala. Uma proposta nova troca a antiga da mesma marca que o usuário ainda não aceitou nem descartou:
  - o assentamento sem ficha vira um alfinete pedindo a ficha;
  - a obra com aviso (declive, água) vira uma posição tracejada no lugar melhor que a IA achou perto, ou um
    alfinete com o aviso quando não há lugar melhor;
- o relatório (`out/terreno/construir.json`) que a página mostra no painel.
"""

from __future__ import annotations

import hashlib
import json
import time
from pathlib import Path

from .cenas import eh_cena
from .dados import carregar, erros_marcas
from .distritos import gravar_marcas, ler_marcas


def _propostas_das_obras(pl) -> list[dict]:
    out = []
    for nl in pl.obras:
        if not nl.avisos:
            continue
        texto = "; ".join(nl.avisos)
        if nl.sugestao:
            out.append({"tipo": "posicao", "alvo": f"{'cena' if eh_cena(nl.arquivo) else 'construcao'}:{nl.id}", "autor": "ia", "estado": "proposta",
                        "sobre": nl.marca, "pontos": [nl.sugestao["pos"]], "rotacao": nl.sugestao["rot"],
                        "texto": f"lugar melhor para {nl.id} ({nl.sugestao['motivo']}). No lugar marcado: {texto}"})
        else:
            x, z = nl.pos
            out.append({"tipo": "alfinete", "autor": "ia", "estado": "proposta", "sobre": nl.marca,
                        "pontos": [[x, z]], "texto": f"{nl.id}: {texto}"})
    return out


def registrar(v, pl) -> str:
    """Grava no marcas.json: feitas e propostas. Lê o arquivo de novo (a página pode ter mudado) e só mexe nas
    marcas pelo id."""
    pasta = v.pasta
    marcas = ler_marcas(pasta)
    feitas = 0
    for m in marcas:
        if m["id"] in pl.usadas and m.get("estado") == "aceita":
            m["estado"] = "feita"
            feitas += 1
    novas = list(pl.propostas) + _propostas_das_obras(pl)
    sobre = {n["sobre"] for n in novas}
    marcas = [m for m in marcas if not (m.get("autor") == "ia" and m.get("estado") == "proposta"
                                        and m.get("sobre") in sobre)]
    usados = {m["id"] for m in marcas}
    k = 1
    for n in novas:
        while f"ia{k:04d}" in usados:
            k += 1
        n = {"id": f"ia{k:04d}", **n}
        usados.add(n["id"])
        marcas.append(n)
    erros = erros_marcas(carregar(pasta), marcas)
    if erros:
        return "marcas NÃO gravadas (a lista nova não passou na checagem):\n  " + "\n  ".join(erros[:10])
    gravar_marcas(pasta, marcas)
    return f"marcas: {feitas} passaram a 'feita'; {len(novas)} proposta(s) da IA na mesa"


def relatorio(pl, destino: Path, exportou: bool, vitrine: str) -> str:
    obras = [{"marca": nl.marca, "id": nl.id, "pos": list(nl.pos), "rot": nl.rot, "y0": nl.y0,
              "foge": [round(nl.foge[0], 2), round(nl.foge[1], 2)], "avisos": nl.avisos,
              "sugestao": nl.sugestao, "inspetor": nl.inspecao, "blocos": len(nl.blocos)} for nl in pl.obras]
    obras += [{"marca": f"lote {ol.lote}", "id": ol.id, "pos": list(ol.pos), "rot": ol.rot, "y0": ol.piso,
               "foge": [0, 0], "avisos": [], "sugestao": None, "inspetor": ol.inspecao, "blocos": len(ol.blocos), "postos": ol.postos}
              for ol in getattr(pl, "obras_lote", [])]
    rel = {"quando": time.strftime("%Y-%m-%d %H:%M"), "vitrine": vitrine, "exportou": exportou, "usadas": pl.usadas,
           "obras": obras, "pecas": [{"nome": p.nome, "blocos": len(p.blocos)} for p in pl.pecas],
           "notas": pl.notas}
    destino.parent.mkdir(parents=True, exist_ok=True)
    destino.write_text(json.dumps(rel, ensure_ascii=False, indent=1), encoding="utf-8")
    return f"relatório em {destino}"


# ------------------------------------------------------------------ o pacote com o servidor ligado

PENDENTE = Path(__file__).resolve().parent.parent / "out" / "terreno" / "pendente"
REVISAO = "mesa-revisao.txt"


def revisao(v) -> str:
    """Identifica as fontes do pacote e do mapa, inclusive em outro checkout."""
    from . import mundo
    raiz = PENDENTE.parents[2]
    arquivos = [mundo.PASTA / "mundo.yaml", mundo.PASTA / "continente.npz"]
    for pasta in (raiz / "mesa" / "terreno", raiz / "mesa" / "obra", raiz / "osw", raiz / "cenas"):
        arquivos.extend(a for a in sorted(pasta.rglob("*.py")) if a.name not in ("inspetor.py", "detalhe.py"))       # estes julgam, não põem bloco
    h = hashlib.sha256()
    for pasta in mundo.pastas(v):
        h.update(mundo.digest(pasta).encode())
    for arq in arquivos:
        if arq.is_file():
            h.update(arq.relative_to(raiz).as_posix().encode() + b"\0" + arq.read_bytes() + b"\0")
    return h.hexdigest()


def publicada(pasta: Path, versao: str) -> bool:
    try:
        return (pasta / REVISAO).read_text(encoding="utf-8").strip() == versao
    except FileNotFoundError:
        return False


def registrar_revisao(pasta: Path, versao: str) -> None:
    temporario = pasta / (REVISAO + ".tmp")
    temporario.write_text(versao + "\n", encoding="utf-8")
    temporario.replace(pasta / REVISAO)


def preparar_pendente(t, veg, save: Path) -> list[str]:
    """Com o servidor ligado: escreve o pacote numa cópia (out/terreno/pendente) do oldstories/ do save, para
    instalar em segundos quando ele parar (`python -m mesa instalar`). Devolve as regiões que vão mudar."""
    import shutil
    from .terreno.pacote import exportar
    if PENDENTE.exists():
        shutil.rmtree(PENDENTE)
    PENDENTE.mkdir(parents=True)
    if (save / "oldstories").exists():
        shutil.copytree(save / "oldstories", PENDENTE / "oldstories")
    mudou = exportar(t, PENDENTE, veg)
    (PENDENTE / "save.txt").write_text(str(save), encoding="utf-8")
    from . import manual, mundo
    (PENDENTE / "manual.txt").write_text(manual.digest(mundo.pastas(t.vitrine)), encoding="utf-8")
    return mudou


def instalar_pendente(save: Path, v, descartar: bool = False) -> str:
    """Põe o pacote pendente no save (servidor desligado), os biomas no level.dat e apaga as regiões que mudaram.
    Levanta EdicaoNaoRecolhida, sem mexer em nada, se há edição à mão no que seria apagado."""
    import shutil
    from osw.regen import EdicaoNaoRecolhida, conferir, regen
    from . import manual, mundo
    src = PENDENTE / "oldstories"
    if not src.exists():
        return "nada pendente"
    if not descartar:
        conferir(save, set(json.loads((src / "worldgen" / "dirty.json").read_text(encoding="utf-8"))))
        guardado = PENDENTE / "manual.txt"
        if guardado.exists() and guardado.read_text(encoding="utf-8") != manual.digest(mundo.pastas(v)):
            raise EdicaoNaoRecolhida({"o pacote pendente é de antes do último recolher (rode 'mesa construir')": 0})
    dst = save / "oldstories"
    for sub in ("worldgen", "regions", "spawn_zones"):
        if not (src / sub).exists():
            continue
        if sub == "worldgen":
            if (dst / sub).exists():
                shutil.rmtree(dst / sub)
            shutil.copytree(src / sub, dst / sub)
        else:                                       # só os wg_*.json da ferramenta; os feitos à mão ficam
            (dst / sub).mkdir(parents=True, exist_ok=True)
            for f in (dst / sub).glob("wg_*.json"):
                f.unlink()
            for f in (src / sub).glob("wg_*.json"):
                shutil.copy2(f, dst / sub / f.name)
    msg = []
    if (save / "level.dat").exists():
        from osw.export.leveldat import update_biomes
        biomas = json.loads((dst / "worldgen" / "biomes.json").read_text(encoding="utf-8"))
        msg.append(str(update_biomes(save / "level.dat", biomas)))
    apagadas = regen(save, descartar=descartar)
    shutil.rmtree(PENDENTE)
    msg.append(f"pacote instalado em {dst / 'worldgen'}; regen: {len(apagadas)} arquivo(s) de região apagados")
    return "\n".join(msg)
