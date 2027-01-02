"""Onde os NPCs ficam nas construções que estão no jogo (HISTORIA_MODELO.md seção 9, Q3).

A história diz QUEM é o NPC; a mesa diz ONDE ele mora e trabalha (o ocupante) e a construção diz em que ponto
dela ele fica de pé (o posto). Este módulo junta as duas coisas num arquivo versionado da vitrine,
`vitrines/<v>/postos.json`, que o compilador da história lê para escrever a `position` do NPC:

  python -m mesa postos        refaz o postos.json a partir do último `mesa construir` (segundos)

O `mesa construir` refaz o arquivo sozinho no fim. A posição de cada obra (origem, rotação e o y do piso) vem do
relatório do último construir (`out/terreno/construir.json`); os postos vêm do programa da obra, rodado como na
prova (o interior não depende do terreno: o piso local y=0 é o `y0` do relatório).

O posto de uma obra, em ordem:
1. `o.posto(nome, x, y, z, olhar)` no programa da obra (atrás do balcão, na bigorna);
2. sem posto declarado: dois blocos para dentro da porta principal (a porta entre um cômodo e o lado de fora, de
   preferência no lado da frente), olhando para a porta;
3. sem porta: o bloco andável mais perto do meio da obra, olhando para a frente.
"""

from __future__ import annotations

import json
import time
from pathlib import Path

from . import distritos
from .obra.kit import DIRS
from .obra.lugar import girar

ARQUIVO = "postos.json"
YAW = {"south": 0, "west": 90, "north": 180, "east": 270}          # o yaw do Minecraft (sul = 0, horário)
FRENTE = {"sul": "south", "norte": "north", "leste": "east", "oeste": "west"}
_INVERSO = {v: k for k, v in YAW.items()}


def _solido(blocos: dict, p) -> bool:
    s = blocos.get(p)
    return s is not None and s.name != "minecraft:air"


def _livre(blocos: dict, p) -> bool:
    s = blocos.get(p)
    return s is None or s.name == "minecraft:air" or s.name.endswith(("_carpet", "_pressure_plate"))


def andavel(blocos: dict, x: int, y: int, z: int) -> bool:
    """Dá para ficar de pé em (x, y, z): pés e cabeça livres, chão sólido embaixo."""
    return _livre(blocos, (x, y, z)) and _livre(blocos, (x, y + 1, z)) and _solido(blocos, (x, y - 1, z)) \
        and not blocos[(x, y - 1, z)].name.endswith(("_door", "_fence", "_wall", "_fence_gate"))


def _ceu(blocos: dict, x: int, y: int, z: int, altura: int = 14) -> bool:
    """A coluna acima de (x, y, z) está aberta (é lado de fora)."""
    return not any(_solido(blocos, (x, yy, z)) for yy in range(y + 2, y + 2 + altura))


def _portas(obra, blocos: dict) -> list[tuple[int, int, int, str]]:
    """As portas para fora: (x, y, z, lado de fora). Uma porta é para fora quando um lado dela fica num cômodo
    declarado e o outro não; sem cômodos, quando só um lado vê o céu (o beiral engana, por isso o cômodo vem antes)."""
    out = []
    oposto = {"south": "north", "north": "south", "east": "west", "west": "east"}
    for (x, y, z), s in blocos.items():
        if not s.name.endswith("_door") or "trapdoor" in s.name:
            continue
        pr = dict(s.props)
        if pr.get("half") != "lower" or pr.get("facing") not in DIRS:
            continue
        dx, dz = DIRS[pr["facing"]]
        if obra.comodos:
            a = obra.comodo_em(x + dx, y, z + dz) is None
            b = obra.comodo_em(x - dx, y, z - dz) is None
        else:
            a, b = _ceu(blocos, x + dx, y, z + dz), _ceu(blocos, x - dx, y, z - dz)
        if a != b:
            out.append((x, y, z, pr["facing"] if a else oposto[pr["facing"]]))
    return out


def postos_locais(obra, blocos: dict) -> list[dict]:
    """Os postos da obra em coordenada local da obra (rotação 0): [{nome, x, y, z, olhar, de}]."""
    if obra.postos:
        return [{"nome": n, "x": x, "y": y, "z": z, "olhar": lado, "de": "obra"}
                for n, (x, y, z, lado) in obra.postos.items()]
    frente = FRENTE.get(obra.frente or "sul", "south")
    portas = sorted(_portas(obra, blocos), key=lambda p: (p[3] != frente, abs(p[1] - 1), p[0], p[2]))
    for x, y, z, fora in portas:
        dx, dz = DIRS[fora]
        for passo in (2, 1):                         # dois para dentro; se não der, um
            cx, cz = x - dx * passo, z - dz * passo
            if andavel(blocos, cx, y, cz):
                return [{"nome": "porta", "x": cx, "y": y, "z": cz, "olhar": fora, "de": "porta"}]
    # sem porta: o bloco andável mais perto do meio da obra, nos andares de baixo
    cols = {(x, z) for (x, y, z) in blocos if y >= 0}
    if not cols:
        return []
    mx = sum(c[0] for c in cols) / len(cols) + 0.5            # o meio, em coordenada contínua
    mz = sum(c[1] for c in cols) / len(cols) + 0.5
    melhor = None
    for (x, z) in cols:
        for y in range(0, 4):
            if andavel(blocos, x, y, z):
                d = (x + 0.5 - mx) ** 2 + (z + 0.5 - mz) ** 2 + 4 * abs(y - 1)
                if melhor is None or d < melhor[0]:
                    melhor = (d, x, y, z)
                break
    if melhor is None:
        return []
    _, x, y, z = melhor
    return [{"nome": "meio", "x": x, "y": y, "z": z, "olhar": frente, "de": "meio"}]


def no_mundo(p: dict, pos, rot: int, y0: int, origem) -> dict:
    """Um posto local da obra -> coordenada de mundo (centro do bloco) e local da vitrine, com o yaw."""
    rx, rz = girar(int(p["x"]), int(p["z"]), rot)
    vx, vz = int(pos[0]) + rx, int(pos[1]) + rz
    yaw = (YAW[p["olhar"]] + rot) % 360
    return {"nome": p["nome"], "de": p["de"], "local": [vx, vz],
            "x": origem[0] + vx + 0.5, "y": int(y0) + int(p["y"]), "z": origem[1] + vz + 0.5,
            "olhar": yaw, "lado": _INVERSO[yaw]}


def calcular(pasta_vitrine: Path, relatorio: dict) -> dict:
    """{construcao: {marca, pos, rot, y0, postos: [...]}} para cada obra do relatório do construir."""
    from . import obra as ob
    import yaml
    cfg = yaml.safe_load((pasta_vitrine / "vitrine.yaml").read_text(encoding="utf-8")) or {}
    o = cfg.get("origem_mundo") or {}
    origem = (int(o.get("x", 0)), int(o.get("z", 0)))
    out = {}
    for item in relatorio.get("obras", []):
        cid = item["id"]
        arq = distritos.obra(pasta_vitrine, cid)
        if not arq.exists() or item.get("y0") is None:
            continue
        locais = item.get("postos")
        if locais is None:                           # a obra de lote já traz os dela do construir; a da mesa roda aqui
            locais = postos_locais(*ob.construir(arq))
        out[cid] = {"marca": item.get("marca"), "pos": list(item["pos"]), "rot": int(item.get("rot", 0)),
                    "y0": int(item["y0"]),
                    "postos": [no_mundo(p, item["pos"], int(item.get("rot", 0)), item["y0"], origem) for p in locais]}
    return out


def gravar(pasta_vitrine: Path, construcoes: dict, quando: str | None = None) -> Path:
    arq = pasta_vitrine / ARQUIVO
    dados = {"formato": 1, "quando": quando or time.strftime("%Y-%m-%d %H:%M"),
             "nota": "gerado por 'python -m mesa postos' (e no fim do 'mesa construir'); não edite: o posto vem "
                     "da obra (o.posto) e a posição do último construir",
             "construcoes": construcoes}
    arq.write_text(json.dumps(dados, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return arq


def refazer(pasta_vitrine: Path, relatorio_json: Path) -> str:
    if not relatorio_json.exists():
        return f"postos: sem {relatorio_json} (rode 'python -m mesa construir' primeiro)"
    rel = json.loads(relatorio_json.read_text(encoding="utf-8"))
    cons = calcular(pasta_vitrine, rel)
    arq = gravar(pasta_vitrine, cons, rel.get("quando"))
    linhas = [f"postos: {arq} ({len(cons)} construção(ões) no jogo)"]
    for cid, c in cons.items():
        for p in c["postos"]:
            linhas.append(f"  {cid:20s} {p['nome']:8s} ({p['de']}) /tp @s {p['x']} {p['y']} {p['z']} {p['olhar']} 0")
        if not c["postos"]:
            linhas.append(f"  {cid:20s} sem posto (nem porta nem chão andável)")
    return "\n".join(linhas)
