"""Monta e roda os lotes do balanço (docs/BALANCO_COMBATE.md 3).

Id da luta: <mob>.<arena>.<persona>[~<restrição>].<nivel de habilidade>.s<n>. Restrições (jogo restrito):
`so-<skill>` (só essa fonte de dano; "golpe" é o golpe básico), `sem-<skill>`, `sem_esquiva`, `sem_bloqueio`,
`sem_andar`, `sem_defesa`, `sem_combo`, `sem_pocao`.
"""
from __future__ import annotations

import json
from pathlib import Path

from .. import contrato as K
from .. import lote as LO
from .. import quadros as Q
from . import builds as B

# A Sombra não morre nem luta sozinha, e o Soldado sem Rosto só existe invocado: entram pela luta do Campeão.
SO_ACOMPANHADO = {"champion_shade", "faceless_soldier"}
SEMENTES = {"novato": 2, "medio": 3, "bom": 2}


def mobs_do_jogo() -> list[str]:
    return [m for m in Q.todos() if not m.startswith("lab_") and m not in SO_ACOMPANHADO]


def encontro(mob: str) -> dict:
    """Quantos de uma vez e em que arena (metas.json, "encontro")."""
    return _metas()["encontro"].get(Q.de_base(mob), {})


def _metas() -> dict:
    return json.loads((Path(__file__).resolve().parent / "metas.json").read_text(encoding="utf-8"))


def papel(mob: str) -> str:
    return _metas()["papel_do_mob"].get(Q.de_base(mob)) or K.carregar(Q.de_base(mob)).patamar


def pocoes(mob: str) -> int:
    """Quantas poções de cura o jogador leva para esta luta (metas.json, por papel)."""
    return _metas()["papeis"].get(papel(mob), {}).get("pocoes", 0)


def _luta(mob: str, p: B.Persona, hab: str, s: int, arena: str | None = None, restr: str = "", nivel: int | None = None,
          max_s: float | None = None, bando: int | None = None) -> LO.Luta | None:
    f = Q.ficha(mob)
    e = encontro(mob)
    arena, bando = arena or e.get("arena", "plano"), bando or e.get("bando", 1)
    nv = nivel or max(1, f.nivel)
    so, sem_skill, sem, por_cima = None, (), (), {}
    if restr.startswith("so-"):
        so = restr[3:]
    elif restr == "sem_combo":
        por_cima["combo"] = False
    elif restr.startswith("sem-"):
        sem_skill = (restr[4:],)
    elif restr.startswith("sem_"):
        sem = (restr[4:],)
    base = B.montar(p, nv, so, sem_skill)
    if so and not any(k.get("dano", 0) > 0 for k in base["kit"]):
        return None
    c = B.cerebro(p, mob, hab, s, sem=sem, **por_cima)
    if restr != "sem_pocao" and pocoes(mob):
        base["personagem"]["pocoes"] = pocoes(mob)
    if restr:
        c["restricao"] = restr
    # o relógio passa folgado do teto da duração do contrato: uma luta cortada não é derrota nem vitória
    teto = _metas()["papeis"].get(papel(mob), {}).get("duracao_s", [0, 0])[1]
    seg = max_s or max(LO.MAX_S.get(K.carregar(Q.de_base(mob)).patamar, 120), teto * 1.4)
    tag = p.id + (f"~{restr}" if restr else "")
    extra = f"x{bando}" if bando > 1 else ""
    return LO.Luta(f"{mob}{extra}.{arena}.{tag}.{hab}.s{s}", mob, arena, "cerebro", s, int(seg * 20), nv, LO._dist(f),
                   mobs=bando, extra=dict(base, cerebro=c), classe=p.classe)


def _parada(mob: str, s: int, arena: str | None = None) -> LO.Luta:
    """O jogador que não reage: quanto o mob leva para matar. A persona de vida mediana do nível."""
    f = Q.ficha(mob)
    nv = max(1, f.nivel)
    ps = sorted((p for p in B.personas().values() if p.serve(nv) and not p.extra),
                key=lambda p: B.personagem(p, nv).stats["max_health"])
    p = ps[len(ps) // 2]
    e = encontro(mob)
    arena, bando = arena or e.get("arena", "plano"), e.get("bando", 1)
    return LO.Luta(f"{mob}{f'x{bando}' if bando > 1 else ''}.{arena}.inerte.inerte.s{s}", mob, arena, "inerte", s,
                   120 * 20, nv, LO._dist(f), mobs=bando, extra=B.montar(p, nv), classe=p.classe)


def gravar(nome: str, lutas: list[LO.Luta], paralelo: int = 32) -> Path:
    LO.LOTES.mkdir(parents=True, exist_ok=True)
    arq = LO.LOTES / f"{nome}.json"
    arq.write_text(json.dumps({"nome": nome, "paralelo": paralelo, "lutas": [l.json() for l in lutas]},
                              ensure_ascii=False), encoding="utf-8")
    return arq


def base(mobs: list[str] | None = None, personas: list[str] | None = None, habs: dict[str, int] | None = None,
         arena: str | None = None, inerte: bool = True) -> list[LO.Luta]:
    """A linha de base: todo mob contra toda persona do nível dele, nos três níveis de habilidade."""
    out = []
    todas = B.personas()
    for m in mobs or mobs_do_jogo():
        nv = max(1, Q.ficha(m).nivel)
        if inerte:
            out += [_parada(m, s, arena) for s in (1, 2)]
        for pid, p in todas.items():
            if (pid not in personas if personas else p.extra) or not p.serve(nv):
                continue
            for hab, n in (habs or SEMENTES).items():
                out += [_luta(m, p, hab, s, arena) for s in range(1, n + 1)]
    return [l for l in out if l]


def restrito(mobs: list[str], personas: list[str] | None = None, hab: str = "medio", sementes: int = 2,
             tipos: tuple[str, ...] = ("so", "sem", "corpo")) -> list[LO.Luta]:
    """O jogo restrito: cada skill sozinha, cada skill de fora, e sem cada ferramenta do corpo."""
    out = []
    for m in mobs:
        nv = max(1, Q.ficha(m).nivel)
        for pid, p in B.personas().items():
            if (pid not in personas if personas else p.extra) or not p.serve(nv):
                continue
            fontes = B.fontes(p, nv)
            rs = [""]
            if "so" in tipos and len(fontes) > 1:
                rs += [f"so-{x}" for x in fontes]
            if "sem" in tipos and len(fontes) > 1:
                rs += [f"sem-{x}" for x in fontes]
            if "corpo" in tipos:
                rs += ["sem_andar"]
                if p.classe == "warrior":
                    rs += ["sem_esquiva"]
                if B.golpe_basico(B.personagem(p, nv)) and "offhand" in B.equipamento(p, nv):
                    rs += ["sem_bloqueio"]
                if p.cerebro.get("combo"):
                    rs += ["sem_combo"]
            out += [_luta(m, p, hab, s, restr=r) for r in rs for s in range(1, sementes + 1)]
    return [l for l in out if l]


# A bateria de chefe: as sete personas principais fazem o grosso, as tortas e os níveis vizinhos entram com menos
# sementes, o oráculo (reação perfeita) diz o que não tem como evitar, e as variantes tiram uma peça da luta.
CHEFE = {"principais": {"novato": 4, "medio": 8, "bom": 6}, "extras": {"novato": 1, "medio": 4, "bom": 3},
         "niveis": {-5: 3, -2: 3, 2: 3}, "oraculo": 2, "variantes": {"medio": 4, "bom": 2}}


def chefe(mob: str, arena: str, partes: tuple[str, ...] = ("principais", "extras", "niveis", "oraculo", "variantes"),
          variantes: list[str] | None = None, plano: dict | None = None,
          personas: list[str] | None = None) -> list[LO.Luta]:
    """A bateria inteira de um chefe. Id de quem joga em outro nível: `...s<n>n<nível>`."""
    from . import variantes_mob as VM
    plano, out = {**CHEFE, **(plano or {})}, []
    nv = Q.ficha(mob).nivel
    ps = [p for p in B.personas().values() if p.serve(nv) and (not personas or p.id in personas)]
    principais, extras = [p for p in ps if not p.extra], [p for p in ps if p.extra]

    def poe(m, quem, habs, nivel=None):
        for p in quem:
            for hab, n in habs.items():
                for s in range(1, n + 1):
                    l = _luta(m, p, hab, s, arena, nivel=nivel)
                    if l and nivel:
                        l.id += f"n{nivel}"
                    out.append(l)
    if "principais" in partes:
        poe(mob, principais, plano["principais"])
    if "extras" in partes:
        poe(mob, extras, plano["extras"])
    if "niveis" in partes:
        for d, n in plano["niveis"].items():
            poe(mob, principais, {"medio": n}, nv + d)
    if "oraculo" in partes:
        poe(mob, principais, {"oraculo": plano["oraculo"]})
    if "variantes" in partes:
        for v in variantes or VM.ler().get(mob, {}):
            poe(VM.nome(mob, v), principais, plano["variantes"])
    return [l for l in out if l]


def rodar(nome: str, lutas: list[LO.Luta], paralelo: int = 32) -> dict:
    gravar(nome, lutas, paralelo)
    r = LO.rodar(nome)
    print(f"  {r['lutas']} lutas em {r['segundos_lote']:.0f} s")
    return r
