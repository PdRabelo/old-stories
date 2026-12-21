"""Variantes de skill só do laboratório (balanço de classe com números, não no chute).

Cada variante é uma classe do laboratório (`lab_<variante>`): a barra do Elementalista com o Projétil Arcano trocado
por uma cópia de mana e recarga diferentes (`lab_bolt_<variante>`). Vivem no mesmo pacote de dados dos mobs de teste
(run-lab/lab/datapacks/labteste): não existem no jogo do usuário, e todas rodam no mesmo lote, lado a lado.

O "sem empurrão" é outro pacote (labsemempurrao), ligado com /reload entre dois lotes: ele põe o tipo de dano
`minecraft:indirect_magic` (o dos projéteis de skill) na etiqueta `no_knockback`. Vale para todos os projéteis de
skill (Projétil, Jato e Lança), não só para o Projétil.
"""
from __future__ import annotations

import json
from pathlib import Path

from . import cerebro as C

BASE_CLASSE = "elementalist"
BASE_SKILL = "arcane_bolt"
VARIANTES = {
    "atual": {"mana": 4, "recarga": 0},
    "m8": {"mana": 8, "recarga": 0},
    "m8c20": {"mana": 8, "recarga": 20},
    "m8c30": {"mana": 8, "recarga": 30},
    "m6c30": {"mana": 6, "recarga": 30},
    "m10c40": {"mana": 10, "recarga": 40},
}
SEM_EMPURRAO = ("atual", "m8c30")


def _ler(pasta: str, nome: str) -> dict:
    return json.loads((C.DADOS / pasta / f"{nome}.json").read_text(encoding="utf-8"))


def skill(v: str) -> dict:
    d = _ler("skill", BASE_SKILL)
    p = VARIANTES[v]
    d["name"] = f"{d['name']} ({v})"
    d["cost"] = dict(d.get("cost", {}), mana=p["mana"])
    if p["recarga"]:
        d["cooldown_ticks"] = p["recarga"]
    else:
        d.pop("cooldown_ticks", None)
    return d


def classe(v: str) -> dict:
    d = _ler("class", BASE_CLASSE)
    d["name"] = f"{d['name']} (lab {v})"
    d["skill_bar"] = [f"oldstories:lab_bolt_{v}" if s == f"oldstories:{BASE_SKILL}" else s for s in d["skill_bar"]]
    return d


def classes() -> list[str]:
    return [f"lab_{v}" for v in VARIANTES]


def json_de(pasta: str, nome: str) -> dict | None:
    """O JSON de uma classe ou skill do laboratório (para o kit derivar), ou nulo se não é do laboratório."""
    if pasta == "class" and nome.startswith("lab_") and nome[4:] in VARIANTES:
        return classe(nome[4:])
    if pasta == "skill" and nome.startswith("lab_bolt_") and nome[9:] in VARIANTES:
        return skill(nome[9:])
    return None


def escrever(pack: Path) -> None:
    base = pack / "data" / "oldstories" / "oldstories"
    (base / "skill").mkdir(parents=True, exist_ok=True)
    (base / "class").mkdir(parents=True, exist_ok=True)
    for v in VARIANTES:
        (base / "skill" / f"lab_bolt_{v}.json").write_text(json.dumps(skill(v), ensure_ascii=False, indent=2),
                                                         encoding="utf-8")
        (base / "class" / f"lab_{v}.json").write_text(json.dumps(classe(v), ensure_ascii=False, indent=2),
                                                     encoding="utf-8")
    # o Guerreiro de referência do corpo a corpo (docs/COMBATE_CORPO_A_CORPO.md 11)
    (base / "class" / "lab_guerreiro.json").write_text(json.dumps(C.CLASSE_GUERREIRO, ensure_ascii=False, indent=2),
                                                       encoding="utf-8")


def escrever_sem_empurrao(mundo: Path) -> Path:
    pack = mundo / "datapacks" / "labsemempurrao"
    tag = pack / "data" / "minecraft" / "tags" / "damage_type"
    tag.mkdir(parents=True, exist_ok=True)
    (pack / "pack.mcmeta").write_text(json.dumps({"pack": {
        "pack_format": 48, "description": "Old Stories: projéteis de skill sem empurrão (laboratório)"}}),
        encoding="utf-8")
    (tag / "no_knockback.json").write_text(json.dumps({"replace": False, "values": ["minecraft:indirect_magic"]}),
                                           encoding="utf-8")
    return pack


def rodar(nome: str = "var", mobs: list[str] | None = None, sementes: int = 3) -> tuple[str, str]:
    """Os dois lotes: as variantes com empurrão e, depois de ligar o pacote sem empurrão, as de SEM_EMPURRAO."""
    from . import lote as L
    from . import servidor as S
    a, b = f"{nome}", f"{nome}-sem-empurrao"
    comum = dict(mobs=mobs, niveis=["novato", "medio"], estilos=["kiter", "colado", "esquivador"], pontos=["meio"],
                 sementes=sementes, inerte=False)
    L.montar_f4(a, classes=classes(), **comum)
    L.montar_f4(b, classes=[f"lab_{v}" for v in SEM_EMPURRAO], **comum)
    print(L.rodar(a, desligar=False))
    escrever_sem_empurrao(S.RUN_LAB / "lab")
    sv = S.ServidorLab()
    sv.ligar()
    print("reload:", sv.cmd("reload").strip() or "ok")
    import time
    time.sleep(15)          # o reload roda no servidor depois de responder
    print(L.rodar(b))
    return a, b
