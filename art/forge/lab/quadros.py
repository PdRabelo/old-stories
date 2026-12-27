"""Os quadros de cada golpe (laboratório de combate, F1; docs/LAB_COMBATE.md seção 3.2).

Lê o JSON do mob (o mesmo que o jogo lê) e monta a ficha técnica da luta: para cada golpe, quando cada impacto cai,
até onde alcança (borda a borda), o que o empurrão faz com o alvo, quanto o mob fica parado depois. Tudo com a física
de `fisica` e as regras do mod conferidas no Java:

- O golpe sai quando a distância ENTRE AS BORDAS das caixas está em [min_range, max_range] (MobAttack.inRange via
  GeoRpgMob.attackGap), sorteado por peso entre os disponíveis, evitando repetir o último se houver outro.
- Depois do golpe, o mob não começa outro por `cooldown_ticks` (x `cooldown_mul` da fase); `recharge_ticks` é a recarga
  própria de cada golpe.
- O impacto acerta quem a caixa de ataque (caixa do mob + INFLA_ATAQUE + reach) toca, dentro do arco e à vista.
- O `ground_slam` (habilidade) acerta quem está a até `radius` do ponto onde o mob estava no começo, no fim da armação
  (`windup_ticks`), com dano absoluto e empurrão a partir desse ponto.
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

from . import fisica as F

REPO = Path(__file__).resolve().parents[3]
DATA = REPO / "src/main/resources/data/oldstories/oldstories"
CHASE_PADRAO = 1.15                 # MobDefinition.Movement.DEFAULT
COOLDOWN_PADRAO = 20                # MobAttack: cooldown_ticks
REACH_PADRAO = 0.6
ARCO_PADRAO = 180.0


@dataclass
class Impacto:
    indice: int                     # 1, 2... dentro do golpe
    tick: int
    janela: int                     # o impacto vale do tick até tick + janela
    dano: float                     # absoluto (dano do mob x multiplicador do impacto)
    alcance: float                  # distância máxima borda a borda em que acerta (com o bote até ele)
    arco: float
    knock: float
    lift: float
    push: str
    aoe: bool
    lock: int
    v0: tuple[float, float, float]  # velocidade que o corpo recebe (2 ticks depois), parado no chão antes
    voo: F.Trajetoria               # o alvo sem apertar tecla
    empurrao_do_dano: bool = True   # falso quando cai na janela de invulnerabilidade do motor (ver Golpe.impactos)
    once: bool = False              # "once": não sai se o golpe já acertou (corrida com vários impactos que fere uma vez)

    @property
    def empurrao_real(self) -> float:
        return (self.v0[0] ** 2 + self.v0[1] ** 2) ** 0.5


@dataclass
class Golpe:
    nome: str
    origem: str                     # "ataque" | "ground_slam"
    peso: float
    faixa: tuple[float, float]      # (min_range, max_range), borda a borda; o slam usa a distância centro a centro
    duracao: int
    recarga_global: int             # cooldown_ticks: pausa depois do golpe antes de qualquer outro
    recarga_propria: int            # recharge_ticks (ou o cooldown da habilidade)
    giro: float                     # turn_speed (graus/tick) durante a armação
    impactos: list[Impacto]
    avancos: list[dict] = field(default_factory=list)
    fases: tuple[int, ...] = (1,)
    follow_up: str | None = None
    notas: list[str] = field(default_factory=list)
    extras_moveis: list[str] = field(default_factory=list)  # boss.moves que andam ou acertam fora dos hits
    so_reacao: bool = False         # resposta da guarda (riposte, follow_up da carapaça): sai sem olhar a faixa
    raiz: list = field(default_factory=list)                # model.root_motion[anim]: [tick, frente, direita] cumulativo

    @property
    def geometrico(self) -> bool:
        """A conta mede este golpe inteiro no chão plano (sem passo, salto, pilar, projétil, fenda ou Iai)."""
        return not self.extras_moveis

    def raiz_ate(self, tick: int) -> float:
        """O quanto a animação já levou o mob para a frente até o tick (root motion no servidor)."""
        antes = [r for r in self.raiz if r[0] <= tick]
        return antes[-1][1] if antes else 0.0

    @property
    def preparo(self) -> int:
        """Ticks do começo do golpe até o primeiro impacto."""
        return min((i.tick for i in self.impactos), default=self.duracao)

    @property
    def fim_ativo(self) -> int:
        return max((i.tick + i.janela for i in self.impactos), default=self.duracao)

    @property
    def recuperacao(self) -> int:
        """Ticks do último impacto até o fim do golpe (o mob parado, preso à animação)."""
        return max(0, self.duracao - self.fim_ativo)

    @property
    def dano_total(self) -> float:
        return sum(i.dano for i in self.impactos)

    @property
    def grupo_inicial(self) -> list[int]:
        """O primeiro impacto e os "once" colados nele (a corrida: vários testes de um impacto só)."""
        if not self.impactos:
            return []
        grupo = [self.impactos[0].indice]
        for i in self.impactos[1:]:
            if not i.once:
                break
            grupo.append(i.indice)
        return grupo

    def pares_de_emenda(self) -> list[tuple["Impacto", "Impacto"]]:
        """Impactos consecutivos que são golpes de verdade (os "once" são tentativas do mesmo impacto)."""
        reais = [i for k, i in enumerate(self.impactos) if k == 0 or not i.once]
        return list(zip(reais, reais[1:]))


@dataclass
class Ficha:
    id: str
    nome: str
    nivel: int
    vida: float
    dano: float
    velocidade: float               # atributo speed
    chase: float                    # modificador de perseguição
    largura: float
    altura: float
    comportamento: str
    golpes: list[Golpe]
    fases: list[dict]               # model.phases (uma troca) ou model.boss.phases
    spacing: dict | None
    voa: bool
    nada: bool
    chefe: bool
    habilidades_fora: list[str] = field(default_factory=list)   # habilidades que a conta não modela
    notas: list[str] = field(default_factory=list)
    dados: dict = field(default_factory=dict)

    @property
    def perseguicao(self) -> float:
        """Velocidade final de perseguição no chão (blocos/tick)."""
        return F.velocidade_mob(self.velocidade, self.chase)

    def golpe(self, nome: str) -> Golpe | None:
        return next((g for g in self.golpes if g.nome == nome), None)

    def golpes_da_fase(self, fase: int) -> list[Golpe]:
        return [g for g in self.golpes if fase in g.fases]

    @property
    def n_fases(self) -> int:
        return 1 + len(self.fases)


def _avanco_ate(golpe: dict, tick: int) -> float:
    """O que os botes sem mira já andaram até o tick (os com "aim" calculam o impulso até o alvo: ficam de fora)."""
    total = 0.0
    for lg in golpe.get("lunges", []):
        n = tick - lg.get("tick", 0)
        if n > 0 and not lg.get("aim"):
            total += F.avanco_lunge(lg.get("forward", 0.0), lg.get("up", 0.0), n)
    return total


def _fases_do_golpe(nome: str, phases: dict | None) -> tuple[int, ...]:
    if not phases:
        return (1,)
    trancado = nome in phases.get("locked_attacks", [])     # só na fase 2
    aposentado = nome in phases.get("retired_attacks", [])  # só na fase 1
    if trancado and aposentado:
        return ()
    if trancado:
        return (2,)
    if aposentado:
        return (1,)
    return (1, 2)


def _impactos(golpe: dict, dano_mob: float) -> list[Impacto]:
    hits = sorted(golpe.get("hits", []), key=lambda h: h.get("tick", 0))
    out: list[Impacto] = []
    ultimo_dano_tick: int | None = None
    for i, h in enumerate(hits):
        tick = h.get("tick", 0)
        knock, lift = h.get("knockback", 0.0), h.get("lift", 0.0)
        # o mesmo alvo levando dois impactos a até 10 ticks: o segundo cai na invulnerabilidade do motor (só o dano que
        # passa do anterior entra, sem o empurrão do dano); o applyPush do mod ainda empurra se entrou algum dano
        # (invulnerableTime começa em 20 e cai 1 por tick; o ramo parcial vale enquanto passa de 10: n < 10 ticks,
        # com folga de 1 tick pela ordem das entidades no tick)
        na_janela = (ultimo_dano_tick is not None and tick - ultimo_dano_tick < F.JANELA_INVULNERAVEL
                     and not h.get("once", False))
        # o corpo recebe um passo do fantasma, 2 ticks depois (F.recebido; conferido no jogo na F2)
        v0 = F.recebido(F.impacto(knock, lift, h.get("push", "forward"), resistencia=F.RESISTENCIA_REF,
                                  empurrao_do_dano=not na_janela))
        out.append(Impacto(
            indice=i + 1, tick=tick, janela=h.get("window", 0), dano=dano_mob * h.get("damage", 1.0),
            alcance=F.alcance_impacto(h.get("reach", REACH_PADRAO), _avanco_ate(golpe, tick + h.get("window", 0))),
            arco=h.get("arc", ARCO_PADRAO), knock=knock, lift=lift, push=h.get("push", "forward"),
            aoe=h.get("aoe", False), lock=h.get("lock_ticks", 0), v0=v0, voo=F.voo(v0),
            empurrao_do_dano=not na_janela, once=h.get("once", False)))
        ultimo_dano_tick = tick
    return out


def _slam(ab: dict, mob: dict) -> Golpe:
    """ground_slam como golpe: um impacto no fim da armação, área circular em volta de onde o mob estava."""
    windup = ab.get("windup_ticks", 30)
    radius = ab.get("radius", 4.0)
    knock = ab.get("knockback", 1.2)
    # hurt() empurra 0,4 a partir do mob; depois player.knockback(k) a partir do ponto do golpe (o mesmo, no chão)
    v0 = F.recebido(F.impacto(knock, 0.0, resistencia=F.RESISTENCIA_REF))
    imp = Impacto(indice=1, tick=windup, janela=0, dano=ab.get("damage", 10.0), alcance=radius,
                  arco=360.0, knock=knock, lift=0.0, push="out", aoe=True, lock=windup, v0=v0, voo=F.voo(v0))
    anim = ab.get("anim_ticks", 0) or windup + 12
    g = Golpe(nome=ab.get("anim", "ground_slam") or "ground_slam", origem="ground_slam", peso=0.0,
              faixa=(0.0, ab.get("trigger_range", 3.0)), duracao=max(anim, windup + 1),
              recarga_global=0, recarga_propria=ab.get("cooldown_seconds", 8) * 20, giro=0.0, impactos=[imp],
              fases=(1, 2) if mob.get("model", {}).get("phases") else (1,))
    g.notas.append(f"habilidade: sai quando o alvo está a até {ab.get('trigger_range', 3.0):g} (centro a centro), "
                   f"acerta a até {radius:g} do ponto onde o mob estava, recarga {ab.get('cooldown_seconds', 8)} s")
    return g


def ficha(mob_id: str, dados: dict | None = None) -> Ficha:
    """A ficha técnica de um mob pelo JSON instalado (ou `dados`, o JSON já lido)."""
    if dados is None:
        arq = DATA / "mob" / f"{mob_id}.json"
        if not arq.exists():
            from . import mobs_teste    # os mobs de teste do laboratório (só no mundo dele)
            if mob_id in mobs_teste.definicoes():
                dados = mobs_teste.definicoes()[mob_id]
        if dados is None:
            dados = json.loads(arq.read_text(encoding="utf-8"))
    model = dados.get("model") or {}
    phases = model.get("phases")
    boss = model.get("boss") or {}
    dano_mob = float(dados.get("damage", 2.0))
    golpes: list[Golpe] = []
    moveis = ("dash", "dashes", "leap", "pillar", "projectiles", "fissures", "iai", "line_hits")
    reacoes = {(boss.get("guard") or {}).get("riposte", "riposte") if boss.get("guard") else None,
               (dados.get("guard") or {}).get("follow_up")}
    raizes = model.get("root_motion") or {}
    for a in model.get("attacks", []):
        if not isinstance(a, dict):
            continue
        nome = a.get("anim", "attack")
        g = Golpe(nome=nome, origem="ataque", peso=a.get("weight", 1.0),
                  faixa=(a.get("min_range", 0.0), a.get("max_range", 2.0)), duracao=a.get("length_ticks", 20),
                  recarga_global=a.get("cooldown_ticks", COOLDOWN_PADRAO), recarga_propria=a.get("recharge_ticks", 0),
                  giro=a.get("turn_speed", 15.0), impactos=_impactos(a, dano_mob), avancos=a.get("lunges", []),
                  fases=_fases_do_golpe(nome, phases), follow_up=a.get("follow_up"))
        if a.get("rays") or a.get("beam"):
            g.notas.append("raio/feixe: alcance e acerto ficam para a arena")
        if any(lg.get("aim") for lg in a.get("lunges", [])):
            g.notas.append("bote com mira: o impulso é calculado até o alvo (até o 'forward')")
        move = boss.get("moves", {}).get(nome) or {}
        g.extras_moveis = [k for k in moveis if k in move]
        if g.extras_moveis:
            g.notas.append("extras de chefe que andam ou acertam fora dos hits (" + ", ".join(g.extras_moveis)
                           + "): a conta não mede este golpe, fica para a arena")
        elif move:
            g.notas.append("extras de chefe (" + ", ".join(sorted(move)) + "): só os hits entram na conta")
        g.so_reacao = nome in reacoes
        if g.so_reacao:
            g.notas.append("resposta da guarda: sai sem olhar a faixa (a faixa não vale)")
        g.raiz = raizes.get(nome, [])
        if g.raiz:
            g.notas.append(f"root motion: a animação anda {g.raiz[-1][1]:.2f} blocos para a frente")
        golpes.append(g)
    fora: list[str] = []
    for ab in dados.get("abilities", []):
        if ab.get("type") == "ground_slam":
            golpes.append(_slam(ab, dados))
        else:
            fora.append(ab.get("type", "?"))
    movement = dados.get("movement") or {}
    f = Ficha(
        id=mob_id, nome=dados.get("name", mob_id), nivel=dados.get("level", 1), vida=float(dados.get("health", 20)),
        dano=dano_mob, velocidade=float(dados.get("speed", 0.25)), chase=float(movement.get("chase", CHASE_PADRAO)),
        largura=float(model.get("width", 0.6)), altura=float(model.get("height", 1.8)),
        comportamento=dados.get("behavior", "melee"), golpes=golpes,
        fases=[phases] if phases else list(boss.get("phases", [])), spacing=dados.get("spacing"),
        voa=bool(model.get("flight")), nada=bool(dados.get("swim")), chefe=bool(boss), habilidades_fora=fora,
        dados=dados)
    if not model.get("attacks") and not any(g.origem != "ataque" for g in golpes):
        f.notas.append("sem golpes no JSON: ataca pelo golpe do motor (sem frame data); a conta só mede o andar")
    if f.voa:
        f.notas.append("voador: a perseguição no ar e o mergulho ficam para a arena (a conta mede o chão)")
    if f.nada:
        f.notas.append("nadador: a perseguição na água fica para a arena")
    if boss:
        f.notas.append("chefe: passos, saltos, pilares, perigos e a IA (boss.*) têm cobertura parcial na conta")
    return f


def de_base(mob_id: str) -> str:
    """O mob de verdade por trás de uma variante do laboratório (balanco/variantes_mob.py): `x_v_sem_sombra` -> `x`."""
    return mob_id.split("_v_")[0]


def todos() -> list[str]:
    return [p.stem for p in sorted((DATA / "mob").glob("*.json"))]


def regras_esquiva() -> F.RegrasEsquiva:
    regras = json.loads((DATA / "combat/default.json").read_text(encoding="utf-8"))
    return F.RegrasEsquiva.de_json(regras.get("dodge", {}))


def regras_combate() -> dict:
    return json.loads((DATA / "combat/default.json").read_text(encoding="utf-8"))
