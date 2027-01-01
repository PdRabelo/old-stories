"""`mesa tempo`: para onde foi o tempo de uma sessão de criação de mundo.

Lê o registro da sessão do Claude Code (~/.claude/projects/<pasta>/<sessão>.jsonl), que guarda a hora de cada passo, e reparte
o relógio entre o agente (pensar, escrever código e comandos, escrever texto), as ferramentas (por comando da mesa, testes,
leituras) e a espera por tarefas em segundo plano. O tempo em que se esperava o usuário fica de fora.

Cada intervalo entre dois passos pertence ao passo que o fecha: até um bloco do agente, foi o agente; até um resultado, foi a
ferramenta. O que roda em segundo plano enquanto o agente trabalha não conta duas vezes; só conta quando alguém espera por ele.
"""

from __future__ import annotations

import json
import re
from collections import defaultdict
from datetime import datetime
from pathlib import Path

from . import mundo

REGISTROS = Path.home() / ".claude" / "projects"
COMANDOS = "construir|terreno|foto|avaliar|conferir|ciclo|pontos|planta|leis|validar|recolher|instalar|cenas|lote|relevo|obra|olho|inspecionar|testar|run|serve"
MESA = re.compile(rf"-m mesa(?:\s+--vitrine\s+\S+)?\s+({COMANDOS})\b(?:\s+(ver))?")
ESPERA = re.compile(r"out/(terreno|construir|motor|foto|suite)[a-z0-9_]*\.log")


def classe(nome: str, entrada: dict) -> str:
    """A ferramenta mais cara que aparece na chamada dá o nome a ela."""
    if nome in ("Agent", "Task"):
        return "subagente"
    texto = entrada.get("command") or ""
    if not texto:
        return "arquivos e páginas"
    achou = [f"mesa {a}{' ' + b if b else ''}" for a, b in MESA.findall(texto)]
    if "sleep" in texto and (m := ESPERA.search(texto)):
        achou.append({"motor": "mesa avaliar", "suite": "testes"}.get(m[1], "mesa " + m[1]))
    if "pytest" in texto or "mesa testar" in achou:
        achou.append("testes")
    for caro in ("mesa construir", "mesa terreno", "testes", "mesa foto", "mesa avaliar", "mesa conferir"):
        if caro in achou:
            return caro
    if achou:
        return achou[0]
    if re.search(r"-m forge", texto):
        return "forja"
    if re.search(r"gradlew", texto):
        return "gradle"
    if re.search(r"python[^|;&]*(?:-\s|-c\s|\.py)", texto):
        return "script avulso"
    return "leitura e git"


def _passos(arquivo: Path):
    vistos = set()
    for linha in arquivo.open(encoding="utf-8"):
        d = json.loads(linha)
        if d.get("type") not in ("user", "assistant") or d.get("isSidechain") or d.get("uuid") in vistos:
            continue
        vistos.add(d.get("uuid"))
        yield datetime.fromisoformat(d["timestamp"].replace("Z", "+00:00")), d


def repartir(passos) -> tuple[dict, dict, list]:
    """(segundos por parte, vezes por parte, as chamadas mais demoradas)."""
    gasto, vezes, longas, chamadas, antes = defaultdict(float), defaultdict(int), [], {}, None
    for quando, d in sorted(passos, key=lambda p: p[0]):
        s = (quando - antes).total_seconds() if antes else 0.0
        antes = quando
        conteudo = d["message"]["content"]
        blocos = conteudo if isinstance(conteudo, list) else [{"type": "text", "text": conteudo}]
        tipos = {b["type"] for b in blocos}
        if d["type"] == "assistant":
            parte = "agente · comandos e código" if "tool_use" in tipos else "agente · pensar" if "thinking" in tipos else "agente · texto"
            chamadas.update({b["id"]: b for b in blocos if b["type"] == "tool_use"})
        elif "tool_result" in tipos:
            b = chamadas.get(next(b["tool_use_id"] for b in blocos if b["type"] == "tool_result"))
            parte = "ferramenta · " + (classe(b["name"], b["input"]) if b else "?")
            longas.append((s, parte, (b or {}).get("input", {}).get("description", "")))
        else:
            texto = " ".join(b.get("text", "") for b in blocos)
            if d.get("isCompactSummary"):
                parte = "agente · resumir a conversa"
            elif "task-notification" in texto or "SYSTEM NOTIFICATION" in texto:
                parte = "ferramenta · segundo plano"
            elif d.get("isMeta"):
                parte = "agente · texto"
            else:
                parte = "usuário"
        gasto[parte] += s
        vezes[parte] += 1
    return gasto, vezes, sorted(longas, reverse=True)[:12]


def registros(pasta: Path | None = None) -> list[Path]:
    pasta = pasta or REGISTROS / re.sub(r"[^A-Za-z0-9]", "-", str(mundo.RAIZ.parent))
    return sorted(pasta.glob("*.jsonl"), key=lambda p: p.stat().st_mtime, reverse=True)


def rodar(a) -> int:
    todos = registros()
    arquivo = next((p for p in todos if p.stem.startswith(a.sessao or "")), None)
    if arquivo is None:
        print("ERRO: nenhuma sessão" + (f" começa com {a.sessao}" if a.sessao else " registrada nesta pasta"))
        return 1
    passos = [(q, d) for q, d in _passos(arquivo) if not a.desde or q.astimezone().strftime("%Y-%m-%dT%H:%M") >= a.desde]
    gasto, vezes, longas = repartir(passos)
    gasto.pop("usuário", None)
    total = sum(gasto.values())
    print(f"sessão {arquivo.stem[:8]} · {total / 60:.0f} min de trabalho, sem contar a espera pelo usuário")
    for dono in ("agente", "ferramenta"):
        partes = sorted(((s, k) for k, s in gasto.items() if k.startswith(dono)), reverse=True)
        soma = sum(s for s, _ in partes)
        print(f"{dono}  {soma / 60:.0f} min  {100 * soma / max(total, 1):.0f}%")
        for s, k in partes:
            if s >= 1:
                print(f"  {k.split(' · ')[1]:28} {s / 60:7.1f} min {100 * s / total:5.1f}%   {vezes[k]:4} vez(es), {s / vezes[k]:6.1f} s cada")
    print("as esperas mais longas")
    for s, k, oque in longas:
        print(f"  {s:6.0f} s  {k.split(' · ')[1]:18} {oque}")
    return 0
