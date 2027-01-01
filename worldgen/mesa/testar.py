"""`mesa testar`: a suíte inteira em processos lado a lado, na ordem que termina antes.

Nenhum teste é pulado: os arquivos são os mesmos do `pytest tests`, só que repartidos. A última corrida diz quanto cada arquivo leva; o mais
demorado sai primeiro e os miúdos andam juntos num processo só. Quem usa o continente espera o primeiro deles montá-lo
(tests/conftest.py guarda o resultado pelo hash do código).
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
TEMPOS = RAIZ / "out" / "testes" / "tempos.json"
JUNTOS = 12.0       # segundos: os arquivos miúdos se juntam até este tanto
SEM_MEDIDA = 20.0   # palpite para um arquivo que nunca rodou


def grupos(arquivos: list[str], tempos: dict[str, float]) -> list[list[str]]:
    """Do mais demorado ao mais rápido, com os miúdos reunidos."""
    quanto = lambda a: tempos.get(a, SEM_MEDIDA)
    out, pote, soma = [], [], 0.0
    for a in sorted(arquivos, key=lambda a: (-quanto(a), a)):
        if quanto(a) >= JUNTOS:
            out.append([a])
            continue
        pote.append(a)
        soma += quanto(a)
        if soma >= JUNTOS:
            out.append(pote)
            pote, soma = [], 0.0
    return out + ([pote] if pote else [])


def _rodar(grupo: list[str], extra: list[str]) -> tuple[list[str], float, int, str]:
    t0 = time.time()
    env = {**os.environ, "NUMBA_NUM_THREADS": "2", "OPENBLAS_NUM_THREADS": "2", "PYTHONUTF8": "1"}
    r = subprocess.run([sys.executable, "-X", "utf8", "-m", "pytest", "-q", "--durations=0", "--tb=short", *extra,
                        *(f"tests/{a}" for a in grupo)], cwd=RAIZ, env=env, capture_output=True, text=True, encoding="utf-8")
    return grupo, time.time() - t0, r.returncode, r.stdout + r.stderr


def _medir(saida: str) -> dict[str, float]:
    out: dict[str, float] = {}
    for s, arq in re.findall(r"^\s*([\d.]+)s (?:setup|call|teardown)\s+tests[/\\](\w+\.py)", saida, re.M):
        out[arq] = out.get(arq, 0.0) + float(s)
    return out


def testar(processos: int | None = None, extra: list[str] = ()) -> int:
    processos = processos or max(2, min(6, (os.cpu_count() or 4) // 2))
    arquivos = sorted(p.name for p in (RAIZ / "tests").glob("test_*.py"))
    tempos = json.loads(TEMPOS.read_text("utf-8")) if TEMPOS.exists() else {}
    t0 = time.time()
    continente = {a for a in arquivos if re.search(r"\bcontinent\b", (RAIZ / "tests" / a).read_text("utf-8"))}
    filas = grupos([a for a in arquivos if a not in continente], tempos)
    do_continente = sorted(continente, key=lambda a: -tempos.get(a, SEM_MEDIDA))
    passou = falhou = 0
    medidas, ruins = dict(tempos), []

    with ThreadPoolExecutor(processos) as ex:
        # o primeiro do continente monta (ou lê) o continente; os outros entram na fila quando ele termina
        primeiro = ex.submit(_rodar, do_continente[:1], list(extra)) if do_continente else None
        futuros = [ex.submit(_rodar, g, list(extra)) for g in filas]
        if primeiro:
            futuros = [primeiro, *futuros]
            primeiro.result()
            futuros += [ex.submit(_rodar, [a], list(extra)) for a in do_continente[1:]]
        for f in futuros:
            grupo, dt, codigo, saida = f.result()
            medidas.update({a: 0.0 for a in grupo})
            medidas.update(_medir(saida))
            passou += sum(map(int, re.findall(r"(\d+) passed", saida)))
            falhou += sum(map(int, re.findall(r"(\d+) (?:failed|error)", saida)))
            print(f"  {dt:5.0f} s  {'ok   ' if codigo in (0, 5) else 'FALHA'} {' '.join(a[5:-3] for a in grupo)}", flush=True)
            if codigo not in (0, 5):
                ruins.append(saida)
    TEMPOS.parent.mkdir(parents=True, exist_ok=True)
    TEMPOS.write_text(json.dumps({k: round(v, 1) for k, v in sorted(medidas.items())}, indent=1), "utf-8")
    for s in ruins:
        corte = re.search(r"=+ (?:FAILURES|ERRORS) =+", s)
        print((s[corte.start():] if corte else s).split("slowest")[0])
        print("\n".join(re.findall(r"^(?:FAILED|ERROR) .*", s, re.M)))
    soma = sum(medidas.get(a, 0) for a in arquivos)
    print(f"{passou} passaram, {falhou} falharam em {time.time() - t0:.0f} s ({soma:.0f} s de teste em {processos} processos)")
    return 1 if ruins else 0
