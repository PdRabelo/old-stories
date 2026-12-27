"""Os mobs de teste do laboratório (portão da F4, docs/LAB_COMBATE.md 11): respostas conhecidas para as métricas.

Vivem num pacote de dados só do mundo do laboratório (run-lab/lab/datapacks/labteste), escrito depois que o Python
apaga o mundo e antes de o servidor ligar; o servidor o carrega sozinho ("new data pack, loading it automatically").
Não existem no jogo do usuário. A base é o lobo (corpo e modelo), sem temperamento e sem espaçamento.

- lab_parado: nunca ataca (a faixa do único golpe começa a 31 blocos) e não anda (velocidade 0). Contra o bot inerte
  longe dele, a luta é 100% ar morto: nenhuma pressão e nenhuma oportunidade.
- lab_inescapavel: um golpe com dois impactos em área (raio 10, volta inteira) a 6 ticks um do outro, que sai com o
  bot a até 8 blocos (o kiter não foge dele). Uma esquiva (5 ticks de invulnerabilidade de fato) não cobre os dois, a segunda não sai a tempo (recarga de 12) e não dá para correr 10
  blocos: até o oráculo leva um dos dois. É o "combo inescapável plantado" que as métricas têm de achar.
- lab_golpe: parado, um golpe só, em área (raio 10), com preparo de GOLPE_T ticks e dano baixo. Só a janela da esquiva
  salva: é a autoconsistência (6.10), a taxa de esquiva do novato contra a que a distribuição de reação dele prevê.
"""
from __future__ import annotations

import json
from pathlib import Path

from . import quadros as Q

BASE = "wolf"
GOLPE_T = 13       # o preparo do golpe do lab_golpe (a autoconsistência da esquiva)
PACK_FORMAT = 48   # 1.21.1


def _base() -> dict:
    d = json.loads((Q.DATA / "mob" / f"{BASE}.json").read_text(encoding="utf-8"))
    d.pop("temperament", None)
    d.pop("spacing", None)
    d["drops"] = []
    d["xp"] = 0
    return d


def definicoes() -> dict[str, dict]:
    parado = _base()
    parado.update(name="Teste: parado", health=400, speed=0.0, follow_range=32)
    parado["model"]["attacks"] = [{
        "anim": "bite", "weight": 1, "min_range": 31.0, "max_range": 32.0, "length_ticks": 18, "cooldown_ticks": 18,
        "hits": [{"tick": 8, "damage": 1.0, "reach": 0.5, "arc": 90}]}]
    inesc = _base()
    inesc.update(name="Teste: inescapável", health=400, damage=4, follow_range=32)
    inesc["model"]["attacks"] = [{
        "anim": "bite", "weight": 1, "min_range": 0.0, "max_range": 8.0, "length_ticks": 40, "cooldown_ticks": 30,
        "turn_speed": 30,
        "hits": [{"tick": 12, "damage": 1.0, "reach": 10.0, "arc": 360, "aoe": True},
                 {"tick": 18, "damage": 1.0, "reach": 10.0, "arc": 360, "aoe": True}]}]
    golpe = _base()
    golpe.update(name="Teste: golpe medido", health=4000, damage=1, speed=0.0, follow_range=32)
    golpe["model"]["attacks"] = [{
        "anim": "bite", "weight": 1, "min_range": 0.0, "max_range": 4.0, "length_ticks": 30, "cooldown_ticks": 40,
        "turn_speed": 30,
        "hits": [{"tick": GOLPE_T, "damage": 0.5, "reach": 10.0, "arc": 360, "aoe": True}]}]
    from .balanco import variantes_mob      # o mesmo mob com números trocados, para comparar no mesmo lote
    return {"lab_parado": parado, "lab_inescapavel": inesc, "lab_golpe": golpe, **variantes_mob.definicoes()}


def eh_teste(mob: str) -> bool:
    return mob.split(":")[-1] in definicoes()


def escrever(mundo: Path) -> Path:
    """Escreve o pacote em <mundo>/datapacks/labteste."""
    pack = mundo / "datapacks" / "labteste"
    pasta = pack / "data" / "oldstories" / "oldstories" / "mob"
    pasta.mkdir(parents=True, exist_ok=True)
    (pack / "pack.mcmeta").write_text(json.dumps({"pack": {
        "pack_format": PACK_FORMAT, "description": "Old Stories: mobs de teste do laboratório de combate"}}),
        encoding="utf-8")
    for nome, d in definicoes().items():
        (pasta / f"{nome}.json").write_text(json.dumps(d, ensure_ascii=False, indent=2), encoding="utf-8")
    from . import variantes      # as classes de variante (balanço de classe) moram no mesmo pacote
    variantes.escrever(pack)
    return pack
