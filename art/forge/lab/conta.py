"""As checagens de coerência da conta (laboratório de combate, F1; docs/LAB_COMBATE.md seção 3.3).

A régua é o próprio mod (D3): as faixas dos golpes, as regras da esquiva (combat/default.json), o contrato. Tudo aqui é
AVISO (guardrails enxutos); erro de verdade continua com o `mobcheck`. O motor do jogo entra só porque é ele que
executa os números do mod, pela `fisica`.

O coração é `simular_golpe`: um golpe inteiro tick a tick em chão plano, com o mob virado para +X, o alvo (o jogador,
0,6 de largura) à frente a `gap` blocos de borda a borda, os botes, o giro até a trava, os impactos (caixa de ataque,
arco, invulnerabilidade da esquiva e a do motor), o empurrão e uma resposta opcional do jogador (esquiva ou andar).
A ordem dentro do tick segue o servidor: primeiro o jogador anda (o pacote do cliente chega antes do tick), depois o
mob gira, dá o bote, acerta, freia e anda.

O que a conta não faz (fica para a arena): relevo, pathing, IA de chefe, voo, nado, raio e feixe.
"""
from __future__ import annotations

import math
import random
import re
from dataclasses import dataclass, field

from . import contrato as K
from . import fisica as F
from . import quadros as Q

# Faixas de reação (docs/LAB_COMBATE.md 6.7): hipótese da literatura de fatores humanos, até a calibração.
FAIXAS_REACAO_MS = {"novato": (400.0, 500.0), "médio": (280.0, 360.0), "bom": (200.0, 260.0)}
# Ticks entre o servidor começar o golpe e a tela mostrar (pacote + interpolação do cliente). Hipótese: a F2 mede.
ATRASO_TELA_TICKS = 2
LUNGE_STOP_GAP = 0.2                # GeoRpgMob.LUNGE_STOP_GAP
PARADA_GAP = 0.3                    # o caminho até uma entidade termina colado nela (closeLastGap anda o resto)
LUNGE_BRAKE = 0.35                  # GeoRpgMob.LUNGE_BRAKE
MEIA_LARGURA_ALVO = F.LARGURA_JOGADOR / 2


@dataclass
class Achado:
    checagem: str                   # C1..C9, D10
    nivel: str                      # "aviso" | "info"
    alvo: str                       # golpe, emenda ou "mob"
    texto: str
    numeros: dict = field(default_factory=dict)

    def __post_init__(self):
        # pt-br: vírgula decimal no texto (o D10 cita código, fica como está)
        if self.checagem != "D10":
            self.texto = re.sub(r"(?<=\d)\.(?=\d)", ",", self.texto)


@dataclass
class Resposta:
    """O que o jogador faz durante o golpe: esquiva(s) ou andar, a partir de um tick (contado do começo do golpe)."""
    tipo: str = "nada"              # "nada" | "esquiva" | "anda"
    tick: int = 0
    direcao: tuple[float, float] = (1.0, 0.0)     # (+1, 0) = para longe do mob; (0, ±1) = de lado
    segunda: int | None = None      # tick de uma segunda esquiva (na mesma direção)


@dataclass
class EventoImpacto:
    impacto: Q.Impacto
    tick: int
    acertou: bool
    motivo: str                     # "acertou" | "alcance" | "arco" | "esquiva" | "invulnerável (motor)"
    gap: float
    dano: float


@dataclass
class SimGolpe:
    eventos: list[EventoImpacto]
    gap_fim: float                  # distância borda a borda no último tick do golpe
    gap_repouso: float              # onde o alvo para (sem tecla), medido do mob no fim do golpe
    alvo_v_fim: tuple[float, float, float]
    alvo_chao_fim: bool
    avanco_mob: float

    @property
    def dano(self) -> float:
        return sum(e.dano for e in self.eventos)

    def acertou(self, indice: int) -> bool:
        return any(e.acertou for e in self.eventos if e.impacto.indice == indice)

    def alcancou(self, indice: int) -> bool:
        """O impacto chegou no alvo (acertou, ou só não entrou por esquiva ou pela invulnerabilidade do motor)."""
        return any(e.motivo in ("acertou", "esquiva", "invulnerável (motor)")
                   for e in self.eventos if e.impacto.indice == indice)

    @property
    def conectou(self) -> bool:
        return any(e.acertou for e in self.eventos)


# --- reação --------------------------------------------------------------------------------------------------------
def p_reacao_ate(nivel: str, ate_ms: float) -> float:
    """P(tempo de reação <= ate_ms) numa lognormal com a faixa do nível como ±1 desvio."""
    lo, hi = FAIXAS_REACAO_MS[nivel]
    if ate_ms <= 0:
        return 0.0
    m, s = math.sqrt(lo * hi), math.log(hi / lo) / 2.0
    return 0.5 * (1.0 + math.erf((math.log(ate_ms) - math.log(m)) / (s * math.sqrt(2.0))))


def p_janelas(nivel: str, janelas: list[tuple[int, int]], sabe_o_tempo: bool) -> float:
    """Chance de responder a tempo. `janelas` = intervalos de tick (do começo do golpe) em que apertar funciona.
    Quem reage já aperta assim que vê (tick = reação + atraso da tela); quem sabe o tempo espera o momento certo, então
    só precisa ter visto antes do fim de alguma janela."""
    if not janelas:
        return 0.0
    def ms(tick: float) -> float:
        return (tick - ATRASO_TELA_TICKS) * 50.0
    if sabe_o_tempo:
        return p_reacao_ate(nivel, ms(max(b for _, b in janelas) + 1))
    total = 0.0
    for a, b in janelas:
        total += max(0.0, p_reacao_ate(nivel, ms(b + 1)) - p_reacao_ate(nivel, ms(a)))
    return min(1.0, total)


def intervalos(ticks: list[int]) -> list[tuple[int, int]]:
    out: list[tuple[int, int]] = []
    for t in sorted(set(ticks)):
        if out and t == out[-1][1] + 1:
            out[-1] = (out[-1][0], t)
        else:
            out.append((t, t))
    return out


# --- o golpe tick a tick -------------------------------------------------------------------------------------------
def _angulo(x: float, y: float) -> float:
    return math.degrees(math.atan2(y, x))


def _dif(a: float, b: float) -> float:
    return (a - b + 180.0) % 360.0 - 180.0


def _aproxima(atual: float, alvo: float, passo: float) -> float:
    d = _dif(alvo, atual)
    return atual + max(-passo, min(passo, d))


def _impulso_mirado(lunge: dict, golpe: Q.Golpe, t: int, mob_x: float, alvo: dict, vel_medida: tuple, yaw: float,
                    meia_mob: float) -> float:
    """GeoRpgMob.aimedGroundImpulse: o impulso que leva até a frente do alvo no próximo impacto, até o 'forward'."""
    proximos = [i.tick for i in golpe.impactos if i.tick >= t]
    ticks = max(1, (min(proximos) if proximos else golpe.duracao) - t)
    px = alvo["x"] + vel_medida[0] * ticks
    py = alvo["y"] + vel_medida[1] * ticks
    fx, fy = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    along = (px - mob_x) * fx + py * fy
    travel = along - (meia_mob + MEIA_LARGURA_ALVO) - LUNGE_STOP_GAP
    andar = F.avanco_lunge(1.0, lunge.get("up", 0.0), ticks)
    return min(lunge.get("forward", 0.0), max(0.0, travel) / andar if andar > 0 else 0.0)


def simular_golpe(f: Q.Ficha, golpe: Q.Golpe, gap: float, resposta: Resposta | None = None,
                  regras: F.RegrasEsquiva | None = None, alvo_v: tuple[float, float, float] = (0.0, 0.0, F.Y_PARADO),
                  alvo_chao: bool = True, extra_ticks: int = 0) -> SimGolpe:
    """Um golpe inteiro contra o jogador a `gap` blocos (borda a borda) à frente do mob."""
    regras = regras or Q.regras_esquiva()
    meia_mob = f.largura / 2.0
    resposta = resposta or Resposta()
    # o alvo: posição do centro no plano (x para a frente do mob, y para o lado), velocidade e chão
    alvo = {"x": meia_mob + MEIA_LARGURA_ALVO + gap, "y": 0.0, "alt": 0.0, "v": alvo_v, "chao": alvo_chao}
    # o fantasma do servidor (F.recebido): o golpe mexe na velocidade dele; o corpo a recebe 2 ticks depois
    fantasma = (0.0, 0.0, F.Y_PARADO if alvo_chao else alvo_v[2])
    entregas: dict[int, tuple[float, float, float]] = {}
    marcado = False
    mob_x, mob_v, mob_alt, mob_sobe, mob_chao = 0.0, 0.0, 0.0, 0.0, True
    yaw = 0.0
    trava = golpe.preparo - max((i.lock for i in golpe.impactos if i.tick == golpe.preparo), default=0)
    if golpe.origem != "ataque":
        trava = 0
    entrada = (0.0, 0.0)
    invulneravel_ate = -1
    ultimo_dano_tick, ultimo_dano = None, 0.0
    eventos: list[EventoImpacto] = []
    ja_acertou: set[int] = set()
    anterior = (alvo["x"], alvo["y"])
    vel_medida = (0.0, 0.0)
    freios = {min((i.tick for i in golpe.impactos if i.tick >= lg.get("tick", 0)), default=-1)
              for lg in golpe.avancos if lg.get("aim")}
    origem_slam = 0.0
    t = -1
    while t + 1 < golpe.duracao + extra_ticks or entregas:
        t += 1
        # 0. o pacote de velocidade de um golpe chega ao cliente e substitui a velocidade do corpo
        if t in entregas:
            alvo["v"] = entregas.pop(t)
        # 1. o jogador: a resposta começa neste tick, depois ele anda
        if resposta.tipo == "esquiva" and t in (resposta.tick, resposta.segunda):
            n = math.hypot(*resposta.direcao) or 1.0
            dx, dy = resposta.direcao[0] / n, resposta.direcao[1] / n
            s = regras.velocidade
            alvo["v"] = (dx * s, dy * s, 0.15 if alvo["chao"] else alvo["v"][2])
            entrada = (dx, dy)
            # o pedido da esquiva entra na fase de rede, antes de o relógio do mundo avançar: com
            # invulnerable_ticks = 6, o servidor guarda "agora + 6" e os impactos dos ticks de mundo t a t + 4 é que
            # caem dentro (5, não 6; medido na F4 com o lab_golpe, docs/LAB_COMBATE.md "Feito")
            invulneravel_ate = t + regras.invulneravel - 2
        elif resposta.tipo == "anda" and t == resposta.tick:
            entrada = resposta.direcao
        e = {"h": alvo["x"], "l": alvo["y"], "y": alvo["alt"], "v": alvo["v"], "chao": alvo["chao"]}
        F.passo(e, entrada)
        alvo.update(x=e["h"], y=e["l"], alt=e["y"], v=e["v"], chao=e["chao"])
        vel_medida = (alvo["x"] - anterior[0], alvo["y"] - anterior[1])
        anterior = (alvo["x"], alvo["y"])
        if t >= golpe.duracao:
            continue
        # 2. o mob gira para o alvo até a trava
        rumo = _angulo(alvo["x"] - mob_x, alvo["y"])
        if t < trava:
            yaw = _aproxima(yaw, rumo, golpe.giro)
        # 3. botes
        for lg in golpe.avancos:
            if lg.get("tick", 0) == t:
                imp = (_impulso_mirado(lg, golpe, t, mob_x, alvo, vel_medida, yaw, meia_mob) if lg.get("aim")
                       else lg.get("forward", 0.0))
                mob_v += imp * math.cos(math.radians(yaw))
                if lg.get("up", 0.0) > 0:
                    mob_sobe = lg["up"] - 0.0784
        # 4. impactos
        for imp in golpe.impactos:
            if not (imp.tick <= t <= imp.tick + imp.janela) or imp.indice in ja_acertou:
                continue
            if imp.once and any(e.acertou for e in eventos):
                continue
            if golpe.origem == "ground_slam":
                dist = math.hypot(alvo["x"] - origem_slam, alvo["y"])
                dentro = dist <= imp.alcance
                motivo_fora = "alcance"
                gap_agora = max(0.0, dist - MEIA_LARGURA_ALVO)
            else:
                # a caixa de ataque (centro no mob): meia largura + INFLA_ATAQUE + reach; o bote a simulação já anda
                r = meia_mob + imp.alcance - _avanco_ate(golpe, imp)
                dx = abs(alvo["x"] - mob_x) - MEIA_LARGURA_ALVO
                dy = abs(alvo["y"]) - MEIA_LARGURA_ALVO
                gap_agora = math.hypot(max(0.0, dx - meia_mob), max(0.0, dy - meia_mob))
                dentro = dx <= r and dy <= r
                motivo_fora = "alcance"
                if dentro and imp.arco < 360.0 and abs(_dif(rumo, yaw)) > imp.arco / 2.0:
                    dentro, motivo_fora = False, "arco"
            if not dentro:
                if t == imp.tick + imp.janela:
                    eventos.append(EventoImpacto(imp, t, False, motivo_fora, gap_agora, 0.0))
                continue
            if t <= invulneravel_ate:
                eventos.append(EventoImpacto(imp, t, False, "esquiva", gap_agora, 0.0))
                ja_acertou.add(imp.indice)
                continue
            na_janela_motor = ultimo_dano_tick is not None and t - ultimo_dano_tick < F.JANELA_INVULNERAVEL
            if na_janela_motor and imp.dano <= ultimo_dano:
                eventos.append(EventoImpacto(imp, t, False, "invulnerável (motor)", gap_agora, 0.0))
                ja_acertou.add(imp.indice)
                continue
            dano = imp.dano - ultimo_dano if na_janela_motor else imp.dano
            # empurrão: o do dano (do centro do mob para fora) e o do mod (para onde o mob olha, para fora ou de lado),
            # na velocidade do fantasma (a que o servidor vê)
            v = fantasma
            fora = (alvo["x"] - mob_x, alvo["y"])
            if not na_janela_motor:
                v = F.knockback(v, F.EMPURRAO_DO_DANO, fora, alvo["chao"], F.RESISTENCIA_REF)
            if imp.knock > 0:
                if golpe.origem == "ground_slam" or imp.push == "out":
                    d = fora
                elif imp.push == "side":
                    lado = 1.0 if alvo["y"] >= 0 else -1.0
                    d = (-math.sin(math.radians(yaw)) * lado, math.cos(math.radians(yaw)) * lado)
                else:
                    d = (math.cos(math.radians(yaw)), math.sin(math.radians(yaw)))
                v = F.knockback(v, imp.knock, d, alvo["chao"], F.RESISTENCIA_REF)
            if imp.lift > 0:
                v = (v[0], v[1], v[2] + imp.lift)
            fantasma = v
            marcado = True
            eventos.append(EventoImpacto(imp, t, True, "acertou", gap_agora, dano))
            ja_acertou.add(imp.indice)
            ultimo_dano_tick, ultimo_dano = (t, imp.dano) if not na_janela_motor else (ultimo_dano_tick, imp.dano)
        # 4b. a rede do servidor: o fantasma anda um passo sem teclas; se levou golpe, a velocidade sai para o cliente
        passo = F.passo_fantasma(fantasma, alvo["chao"])
        if marcado:
            entregas[t + F.ATRASO_EMPURRAO] = F.quantiza(passo)
            marcado = False
        fantasma = passo
        # 5. root motion da animação, freio do bote mirado e o andar do mob
        if golpe.raiz:
            mob_x += (golpe.raiz_ate(t) - golpe.raiz_ate(t - 1)) * math.cos(math.radians(yaw))
        if t in freios:
            mob_v *= LUNGE_BRAKE
        atrito_mob = F.atrito_chao() if mob_chao else F.ARRASTO_AR     # LivingEntity.travel: o estado de antes
        mob_x += mob_v
        if mob_sobe > 0 or not mob_chao:
            mob_alt += mob_sobe
            if mob_alt <= 0:
                mob_alt, mob_chao, mob_sobe = 0.0, True, 0.0
            else:
                mob_chao = False
                mob_sobe = (mob_sobe - 0.08) * 0.98
        mob_v *= atrito_mob
    gap_fim = max(0.0, abs(alvo["x"] - mob_x) - meia_mob - MEIA_LARGURA_ALVO)
    # onde o alvo para, se não fizer nada
    resto = F.voo(alvo["v"], ticks=80, no_chao=alvo["chao"])
    rx = alvo["x"] + resto.h[-1]
    ry = alvo["y"] + resto.l[-1]
    gap_rep = max(0.0, math.hypot(rx - mob_x, ry) - meia_mob - MEIA_LARGURA_ALVO)
    for imp in golpe.impactos:
        if imp.indice not in {e.impacto.indice for e in eventos}:
            eventos.append(EventoImpacto(imp, imp.tick, False, "alcance", gap_fim, 0.0))
    eventos.sort(key=lambda e: (e.impacto.indice, e.tick))
    return SimGolpe(eventos, gap_fim, gap_rep, alvo["v"], alvo["chao"], mob_x)


def _avanco_ate(golpe: Q.Golpe, imp: Q.Impacto) -> float:
    """O que a ficha somou ao alcance do impacto pelos botes sem mira (a simulação já move o mob de verdade)."""
    total = 0.0
    for lg in golpe.avancos:
        n = imp.tick + imp.janela - lg.get("tick", 0)
        if n > 0 and not lg.get("aim"):
            total += F.avanco_lunge(lg.get("forward", 0.0), lg.get("up", 0.0), n)
    return total


# --- amostras ------------------------------------------------------------------------------------------------------
def amostras_gap(golpe: Q.Golpe, f: Q.Ficha, n: int = 5) -> list[float]:
    """Distâncias (borda a borda) em que o golpe pode começar: a faixa dele; no slam, a distância de gatilho."""
    lo, hi = golpe.faixa
    if golpe.origem == "ground_slam":
        lo, hi = 0.0, max(0.0, hi - f.largura / 2.0 - MEIA_LARGURA_ALVO)
    if hi <= lo:
        return [lo]
    return [lo + (hi - lo) * i / (n - 1) for i in range(n)]


# --- C1 emendas ----------------------------------------------------------------------------------------------------
def emendas(f: Q.Ficha, regras: F.RegrasEsquiva, contrato: K.Contrato) -> tuple[list[Achado], list[dict]]:
    achados, linhas = [], []
    minimo = contrato.n("emenda_min") or 0.9
    # (a) dentro do golpe: o impacto seguinte alcança quem levou o anterior?
    for g in f.golpes:
        if not g.geometrico:
            continue
        for a, b in g.pares_de_emenda():
            casos, fecham = 0, 0
            for gap in amostras_gap(g, f):
                s = simular_golpe(f, g, gap, regras=regras)
                if s.acertou(a.indice):
                    casos += 1
                    fecham += s.alcancou(b.indice)
            if not casos:
                continue
            taxa = fecham / casos
            linhas.append({"emenda": f"{g.nome} #{a.indice} → #{b.indice}", "taxa": taxa, "tipo": "no golpe"})
            if taxa < minimo:
                achados.append(Achado("C1", "aviso", g.nome,
                                      f"o impacto #{b.indice} de {g.nome} só alcança quem levou o #{a.indice} em "
                                      f"{taxa:.0%} dos casos (contrato: {minimo:.0%})", {"taxa": taxa}))
    # (b) spacing: depois de A o mob abre distância e tenta B
    sp = f.spacing
    if sp and sp.get("next"):
        b = f.golpe(sp["next"])
        for nome in sp.get("after", []):
            a = f.golpe(nome)
            if not a or not b:
                continue
            d = sp.get("distance", 3.0)
            casos, fecham, gaps = 0, 0, []
            for gap in amostras_gap(a, f):
                s = simular_golpe(f, a, gap, regras=regras)
                if not s.conectou:
                    continue
                casos += 1
                # TimedMeleeAttackGoal.tickSpacing: "chegou" se a distância >= distance - 0,4; senão anda até lá
                final = s.gap_repouso if s.gap_repouso >= d - 0.4 else d
                gaps.append(final)
                fecham += b.faixa[0] <= final <= b.faixa[1]
            if not casos:
                continue
            taxa = fecham / casos
            linhas.append({"emenda": f"{a.nome} → (abre distância) → {b.nome}", "taxa": taxa, "tipo": "spacing",
                           "gaps": gaps})
            if taxa < minimo:
                achados.append(Achado(
                    "C1", "aviso", f"{a.nome} → {b.nome}",
                    f"a emenda planejada {a.nome} → {b.nome} (spacing) fecha em {taxa:.0%} dos casos: o "
                    f"{a.nome} deixa o alvo a {min(gaps):.1f}–{max(gaps):.1f} blocos e o {b.nome} só sai de "
                    f"{b.faixa[0]:g} a {b.faixa[1]:g}", {"taxa": taxa, "gaps": gaps}))
    # (c) follow_up e cadeias de chefe: B logo depois de A
    pares = [(g.nome, g.follow_up) for g in f.golpes if g.follow_up]
    ai = ((f.dados.get("model") or {}).get("boss") or {}).get("ai") or {}
    for a_nome, nexts in ai.get("chains", {}).items():
        pares += [(a_nome, n) for n in nexts]
    for a_nome, b_nome in pares:
        a, b = f.golpe(a_nome), f.golpe(b_nome)
        if not a or not b or not a.geometrico or not b.geometrico:
            continue
        casos, fecham, gaps = 0, 0, []
        for gap in amostras_gap(a, f):
            s = simular_golpe(f, a, gap, regras=regras)
            if not any(e.acertou for e in s.eventos):
                continue
            casos += 1
            gaps.append(s.gap_fim)
            fecham += s.gap_fim <= b.faixa[1] + 1e-6
        if not casos:
            continue
        taxa = fecham / casos
        linhas.append({"emenda": f"{a_nome} → {b_nome}", "taxa": taxa, "tipo": "follow_up/cadeia", "gaps": gaps})
        if taxa < minimo:
            achados.append(Achado("C1", "aviso", f"{a_nome} → {b_nome}",
                                  f"a emenda {a_nome} → {b_nome} fecha em {taxa:.0%}: no fim de {a_nome} o alvo está "
                                  f"a {min(gaps):.1f}–{max(gaps):.1f} e o {b_nome} vai até {b.faixa[1]:g}",
                                  {"taxa": taxa}))
    return achados, linhas


# --- C2 ejeção -----------------------------------------------------------------------------------------------------
def ejecoes(f: Q.Ficha, regras: F.RegrasEsquiva) -> tuple[list[Achado], list[dict]]:
    achados, linhas = [], []
    for fase in range(1, f.n_fases + 1):
        disponiveis = [g for g in f.golpes_da_fase(fase) if g.origem == "ataque"]
        if not disponiveis:
            continue
        alcance_max = max(g.faixa[1] for g in disponiveis)
        for g in f.golpes_da_fase(fase):
            if not g.geometrico:
                continue
            amostras = amostras_gap(g, f, 3)
            meio = amostras[len(amostras) // 2]
            s = simular_golpe(f, g, meio, regras=regras)
            if not any(e.acertou for e in s.eventos):
                continue
            pousa = s.gap_repouso
            alcancam = [x.nome for x in disponiveis if x.faixa[0] <= pousa <= x.faixa[1]]
            andar = F.tempo_para_andar(pousa - alcance_max, f.perseguicao) if pousa > alcance_max else 0
            extra = max(0, andar - g.recarga_global)
            linhas.append({"fase": fase, "golpe": g.nome, "gap_inicio": meio, "gap_repouso": pousa,
                           "alcancam": alcancam, "andar_ticks": andar, "ar_morto_extra": extra,
                           "recuperacao": g.recuperacao, "recarga": g.recarga_global})
            if not alcancam and pousa > alcance_max:
                achados.append(Achado(
                    "C2", "aviso", g.nome,
                    f"fase {fase}: o {g.nome} joga o alvo parado para {pousa:.1f} blocos, fora de todos os golpes "
                    f"(o maior vai até {alcance_max:g}); o mob anda {andar / 20:.1f} s para voltar, "
                    f"{extra / 20:.1f} s além da recarga",
                    {"gap": pousa, "andar_ticks": andar, "extra": extra}))
    return achados, linhas


# --- C3 perseguição ------------------------------------------------------------------------------------------------
def perseguicao(f: Q.Ficha) -> list[Achado]:
    mob = F.blocos_por_segundo(f.perseguicao)
    andar = F.blocos_por_segundo(F.velocidade_jogador())
    correr = F.blocos_por_segundo(F.velocidade_jogador(True))
    conjurando = andar * (1.0 - 0.5)        # StatFormulas.CASTING_SLOWDOWN
    base = {"mob_bs": mob, "andar_bs": andar, "correr_bs": correr, "conjurando_bs": conjurando}
    if f.voa or f.nada:
        return [Achado("C3", "info", "mob", f"{'voa' if f.voa else 'nada'}: perseguição fora do chão fica para a "
                                             f"arena (no chão: {mob:.2f} b/s)", base)]
    if not f.golpes and not f.dados.get("model", {}).get("attacks"):
        pass
    fecham = [g for g in f.golpes if g.origem == "ataque" and g.faixa[1] >= 3.0]
    texto_fecham = ", ".join(f"{g.nome} (sai de {g.faixa[0]:g} a {g.faixa[1]:g}, recarga "
                             f"{max(g.recarga_propria, g.recarga_global + g.duracao) / 20:.1f} s)" for g in fecham)
    if mob < andar:
        nivel = "aviso" if not fecham else "info"
        txt = (f"persegue a {mob:.2f} b/s, abaixo do jogador andando ({andar:.2f}); quem anda para longe só é "
               f"alcançado por: {texto_fecham}" if fecham else
               f"persegue a {mob:.2f} b/s, abaixo do jogador andando ({andar:.2f}), e não tem golpe que feche "
               f"distância: fugir andando não custa nada")
        return [Achado("C3", nivel, "mob", txt, base)]
    if mob < correr:
        return [Achado("C3", "info", "mob", f"persegue a {mob:.2f} b/s: alcança quem anda ({andar:.2f}), não quem "
                                             f"corre ({correr:.2f})", base)]
    return [Achado("C3", "info", "mob", f"persegue a {mob:.2f} b/s: alcança até quem corre ({correr:.2f})", base)]


# --- C4/C5 preparo, reação e escapabilidade -----------------------------------------------------------------------
RESPOSTAS = {
    "esquiva para trás": ("esquiva", (1.0, 0.0)),
    "esquiva de lado": ("esquiva", (0.0, 1.0)),
    "anda para trás": ("anda", (1.0, 0.0)),
}


def janelas_de_escape(f: Q.Ficha, g: Q.Golpe, gap: float, regras: F.RegrasEsquiva) -> dict[str, list[tuple[int, int]]]:
    """Para cada resposta, os ticks (do começo do golpe) em que começar faz o PRIMEIRO impacto errar."""
    grupo = g.grupo_inicial
    fim = max(i.tick + i.janela for i in g.impactos if i.indice in grupo)
    out: dict[str, list[tuple[int, int]]] = {}
    for nome, (tipo, direcao) in RESPOSTAS.items():
        ok = []
        for p in range(0, fim + 1):
            s = simular_golpe(f, g, gap, Resposta(tipo, p, direcao), regras)
            if not any(s.acertou(i) for i in grupo):
                ok.append(p)
        out[nome] = intervalos(ok)
    return out


def golpe_inteiro_escapavel(f: Q.Ficha, g: Q.Golpe, gap: float, regras: F.RegrasEsquiva) -> tuple[bool, str]:
    """Existe um jeito de não levar NENHUM impacto do golpe com até duas esquivas (recarga e stamina respeitadas) ou
    andando? Devolve (sim/não, como)."""
    ultimo = max(i.tick + i.janela for i in g.impactos)
    custos = F.custo_esquivas(regras, [regras.recarga])
    for nome, (tipo, direcao) in RESPOSTAS.items():
        for p in range(0, ultimo + 1):
            s = simular_golpe(f, g, gap, Resposta(tipo, p, direcao), regras)
            if not any(e.acertou for e in s.eventos):
                return True, f"{nome} no tick {p}"
    if sum(custos) <= 100.0:
        for direcao in ((1.0, 0.0), (0.0, 1.0)):
            for p1 in range(0, ultimo + 1):
                for p2 in range(p1 + regras.recarga, ultimo + 1):
                    s = simular_golpe(f, g, gap, Resposta("esquiva", p1, direcao, p2), regras)
                    if not any(e.acertou for e in s.eventos):
                        return True, f"duas esquivas (ticks {p1} e {p2})"
    return False, ""


def reacao(f: Q.Ficha, regras: F.RegrasEsquiva, contrato: K.Contrato, vida_ref: float,
           geometria: bool = True) -> tuple[list[Achado], list[dict]]:
    """C4 (preparo contra o mínimo do contrato) e, com `geometria`, C5 (janelas de escape e golpe inteiro)."""
    achados, linhas = [], []
    minimo = contrato.n("preparo_minimo_ticks") or 8
    rapido_max = contrato.n("golpe_rapido_dano_max") or 0.1
    for g in f.golpes:
        if not g.impactos:
            continue
        dano_frac = g.impactos[0].dano / vida_ref
        if g.preparo < minimo and dano_frac > rapido_max:
            achados.append(Achado("C4", "aviso", g.nome,
                                  f"preparo de {g.preparo} ticks ({g.preparo * 50} ms), abaixo do mínimo do contrato "
                                  f"({minimo}), com {dano_frac:.0%} da vida de referência no primeiro impacto "
                                  f"(limite {rapido_max:.0%})", {"preparo": g.preparo, "dano": dano_frac}))
        if not geometria or not g.geometrico:
            linhas.append({"golpe": g.nome, "preparo": g.preparo, "gap": None, "janelas": {}, "p": {},
                           "inteiro": None, "como": "", "melhor": ""})
            continue
        gaps = amostras_gap(g, f, 3)
        perto = gaps[0]
        jan = janelas_de_escape(f, g, perto, regras)
        todas = intervalos([t for iv in jan.values() for a, b in iv for t in range(a, b + 1)])
        p = {n: (p_janelas(n, todas, False), p_janelas(n, todas, True)) for n in FAIXAS_REACAO_MS}
        inteiro, como = golpe_inteiro_escapavel(f, g, perto, regras)
        melhor = max(jan, key=lambda k: sum(b - a + 1 for a, b in jan[k])) if any(jan.values()) else "nenhuma"
        linhas.append({"golpe": g.nome, "preparo": g.preparo, "gap": perto, "janelas": jan, "p": p,
                       "inteiro": inteiro, "como": como, "melhor": melhor})
        if not any(jan.values()):
            achados.append(Achado("C5", "aviso", g.nome,
                                  f"quem está colado ({perto:.1f} blocos) não escapa do primeiro impacto de {g.nome} "
                                  f"com nenhuma resposta (esquiva para trás, de lado ou andar)", {}))
        elif p["médio"][0] < 0.5 and p["bom"][1] < 0.9:
            achados.append(Achado("C5", "aviso", g.nome,
                                  f"{g.nome}: reagindo na hora, o médio escapa do primeiro impacto em "
                                  f"{p['médio'][0]:.0%} e o bom que sabe o tempo em {p['bom'][1]:.0%}", {}))
        if not inteiro:
            achados.append(Achado("C5", "aviso", g.nome,
                                  f"{g.nome} é inescapável inteiro para quem está a {perto:.1f} blocos: nenhuma "
                                  f"esquiva (até duas, com recarga e stamina) nem andar evita todos os impactos", {}))
    return achados, linhas


# --- C7 faixa contra alcance real ----------------------------------------------------------------------------------
def maior_gap_que_acerta(f: Q.Ficha, g: Q.Golpe, regras: F.RegrasEsquiva) -> float | None:
    """A maior distância (borda a borda) da faixa do golpe em que o primeiro impacto ainda acerta o alvo parado, com
    os botes (inclusive os mirados) andando de verdade. None se não acerta nem na borda de dentro."""
    lo, hi = g.faixa
    if simular_golpe(f, g, hi, regras=regras).conectou:
        return hi
    if not simular_golpe(f, g, lo, regras=regras).conectou:
        return None
    for _ in range(30):
        meio = (lo + hi) / 2.0
        if simular_golpe(f, g, meio, regras=regras).conectou:
            lo = meio
        else:
            hi = meio
    return lo


def faixas(f: Q.Ficha, regras: F.RegrasEsquiva) -> tuple[list[Achado], list[dict]]:
    """O golpe sai em [min_range, max_range] (MobAttack.inRange); se o impacto não alcança a borda de fora, o mob começa
    o golpe e erra quem está ali. Estende o aviso do mobcheck aos golpes com bote mirado."""
    achados, linhas = [], []
    for g in f.golpes:
        if g.origem != "ataque" or not g.impactos or not g.geometrico or g.so_reacao:
            continue
        real = maior_gap_que_acerta(f, g, regras)
        linhas.append({"golpe": g.nome, "faixa": g.faixa, "real": real})
        if real is None:
            achados.append(Achado("C7", "aviso", g.nome,
                                  f"{g.nome} sai de {g.faixa[0]:g} a {g.faixa[1]:g} blocos, mas nenhum impacto acerta "
                                  f"o alvo parado em nenhuma distância da faixa", {}))
        elif real < g.faixa[1] - 0.05:
            achados.append(Achado("C7", "aviso", g.nome,
                                  f"{g.nome} sai até {g.faixa[1]:g} blocos, mas só acerta o alvo parado até "
                                  f"{real:.1f}: de {real:.1f} a {g.faixa[1]:g} ele começa o golpe e erra",
                                  {"real": real}))
    return achados, linhas


# --- C6/C7 simulação de bolso: o mob contra um alvo parado ---------------------------------------------------------
@dataclass
class Bolso:
    fase: int
    segundos: float
    morreu_em: float | None         # segundos até matar o alvo parado
    uso: dict                       # golpe -> vezes
    ar_morto_s: float               # tempo andando de volta depois de jogar o alvo longe (além da recarga)
    maior_intervalo_s: float        # maior intervalo entre um golpe começar e o próximo
    ameacas_min: float              # golpes que começaram por minuto
    dano_por_min: float
    errou: dict = field(default_factory=dict)       # golpe -> vezes que saiu e nenhum impacto acertou


def _avancar_alvo(gap: float, v: tuple, chao: bool, ticks: int) -> tuple[float, tuple, bool]:
    """O alvo parado (sem tecla) continua o voo ou o deslize por `ticks` ticks."""
    e = {"h": 0.0, "l": 0.0, "y": 0.0, "v": v, "chao": chao}
    for _ in range(max(0, ticks)):
        F.passo(e)
    return max(0.0, gap + e["h"]), e["v"], e["chao"]


def bolso(f: Q.Ficha, fase: int, vida_ref: float, regras: F.RegrasEsquiva, segundos: float = 120.0,
          seed: int = 1) -> Bolso:
    """O mob luta contra um jogador que não se mexe nem se defende (o bot inerte em conta): persegue, sorteia o golpe
    por peso entre os que alcançam, respeita recargas, a abertura de distância (spacing) e o slam."""
    rng = random.Random(seed)
    golpes = [g for g in f.golpes_da_fase(fase) if g.geometrico and not g.so_reacao]
    if not golpes:
        return Bolso(fase, segundos, None, {}, 0.0, segundos, 0.0, 0.0)
    mul = 1.0
    if fase >= 2 and f.fases:
        mul = f.fases[0].get("cooldown_mul", 1.0)
    pronto_em = {g.nome: 0 for g in golpes}
    gap = 0.0
    alvo_v, alvo_chao = (0.0, 0.0, F.Y_PARADO), True
    vida = vida_ref
    t, total = 0, int(segundos * 20)
    recarga = 0
    ultimo = None
    uso: dict = {}
    errou: dict = {}
    inicios: list[int] = []
    ar_morto = 0
    vel_mob = 0.0
    sp = f.spacing or {}
    dano_total = 0.0
    morreu = None
    while t < total:
        # o alvo parado continua o voo de antes
        if alvo_v != (0.0, 0.0, F.Y_PARADO) or not alvo_chao:
            e = {"h": 0.0, "l": 0.0, "y": 0.0, "v": alvo_v, "chao": alvo_chao}
            F.passo(e)
            gap = max(0.0, gap + e["h"])
            alvo_v, alvo_chao = e["v"], e["chao"]
            if alvo_chao and abs(alvo_v[0]) < F.VELOCIDADE_MINIMA:
                alvo_v = (0.0, 0.0, F.Y_PARADO)
        candidatos = [g for g in golpes if t >= pronto_em[g.nome]
                      and (g.faixa[0] <= gap <= g.faixa[1] if g.origem == "ataque"
                           else gap + f.largura / 2 + MEIA_LARGURA_ALVO <= g.faixa[1])]
        slam = [g for g in candidatos if g.origem != "ataque"]
        ataques = [g for g in candidatos if g.origem == "ataque"]
        escolha = None
        if slam and recarga <= 0:
            escolha = slam[0]
        elif ataques and recarga <= 0:
            pool = [g for g in ataques if g.nome != ultimo] if len(ataques) > 1 else ataques
            soma = sum(g.peso for g in pool)
            r = rng.random() * soma
            for g in pool:
                r -= g.peso
                if r <= 0:
                    escolha = g
                    break
            escolha = escolha or pool[-1]
        if escolha is not None:
            inicios.append(t)
            uso[escolha.nome] = uso.get(escolha.nome, 0) + 1
            s = simular_golpe(f, escolha, gap, regras=regras, alvo_v=alvo_v, alvo_chao=alvo_chao)
            if not any(ev.acertou for ev in s.eventos):
                errou[escolha.nome] = errou.get(escolha.nome, 0) + 1
            for ev in s.eventos:
                if ev.acertou:
                    vida -= ev.dano
                    dano_total += ev.dano
                    if vida <= 0 and morreu is None:
                        morreu = (t + ev.tick) / 20.0
            gap, alvo_v, alvo_chao = s.gap_fim, s.alvo_v_fim, s.alvo_chao_fim
            t += escolha.duracao
            if escolha.origem == "ataque":
                recarga = round(escolha.recarga_global * mul)
                ultimo = escolha.nome
                if escolha.recarga_propria:
                    pronto_em[escolha.nome] = t + escolha.recarga_propria
            else:
                pronto_em[escolha.nome] = t + escolha.recarga_propria
            vel_mob = 0.0
            if morreu is not None:
                break
            # abertura de distância (TimedMeleeAttackGoal.tickSpacing); o alvo continua o voo enquanto isso
            if escolha.nome in sp.get("after", []) and sp.get("next") and rng.random() < sp.get("chance", 1.0):
                d = sp.get("distance", 3.0)
                espera = sp.get("min_ticks", 20)
                gap, alvo_v, alvo_chao = _avancar_alvo(gap, alvo_v, alvo_chao, espera)
                if gap < d - 0.4:
                    andar = F.tempo_para_andar(d - gap, F.velocidade_mob(f.velocidade, sp.get("speed", 1.15)))
                    extra = max(0, min(sp.get("max_ticks", 40), andar) - espera)
                    gap, alvo_v, alvo_chao = _avancar_alvo(gap, alvo_v, alvo_chao, extra)
                    espera += extra
                    gap = max(gap, d)
                t += espera
                recarga -= espera
                nxt = f.golpe(sp["next"])
                if nxt and nxt.faixa[0] <= gap <= nxt.faixa[1] and t >= pronto_em.get(nxt.nome, 0):
                    recarga = 0
            continue
        # sem golpe agora: o MeleeAttackGoal segue andando até o alvo (o caminho termina colado nele) e o golpe sai
        # assim que a recarga acaba com algum golpe ao alcance; pronto para golpear e sem alcance = ar morto do mob
        if gap > PARADA_GAP:
            a = F.FATOR_ENTRADA * (f.velocidade * f.chase) ** 2
            vel_mob += a
            gap = max(PARADA_GAP, gap - vel_mob)
            vel_mob *= F.atrito_chao()
        else:
            vel_mob = 0.0
        if recarga <= 0 and not ataques:
            ar_morto += 1
        recarga -= 1
        t += 1
    dur = min(t, total) / 20.0
    intervalos_s = [(b - a) / 20.0 for a, b in zip(inicios, inicios[1:])]
    return Bolso(fase, dur, morreu, uso, ar_morto / 20.0, max(intervalos_s, default=dur),
                 len(inicios) / dur * 60.0 if dur else 0.0, dano_total / dur * 60.0 if dur else 0.0, errou)


# --- C8 caixa contra vão; C9 lição; D10 cliente -------------------------------------------------------------------
def caixa(f: Q.Ficha) -> list[Achado]:
    alto = math.ceil(f.altura - 1e-6)
    largo = math.ceil(f.largura - 1e-6)
    nivel = "aviso" if f.altura > 2.0 or f.largura > 1.0 else "info"
    txt = (f"caixa {f.largura:g} × {f.altura:g}: precisa de vão de {alto} bloco(s) de altura e {largo} de largura "
           f"para passar")
    if f.altura > 2.0:
        txt += "; não passa por porta (2 de altura) nem sob copa ou teto baixo de 2 blocos"
    if f.largura > 1.0:
        txt += "; não passa por corredor de 1 bloco"
    return [Achado("C8", nivel, "mob", txt + " (o recorte do relevo na F3 confirma onde ele nasce)",
                   {"altura": f.altura, "largura": f.largura})]


def licao(f: Q.Ficha, contrato: K.Contrato) -> list[Achado]:
    if not contrato.hipoteses:
        if contrato.licao:
            return [Achado("C9", "info", "mob", f"lição \"{contrato.licao}\" sem hipótese estruturada no contrato: "
                                                 f"a arena (F4) testa pelo bot", {})]
        return []
    out = []
    for h in contrato.hipoteses:
        fase = h.get("fase", 1)
        golpes = f.golpes_da_fase(fase)
        if h.get("tipo") == "lugar_seguro" and h.get("onde") == "atras":
            cobrem = [f"{g.nome} ({max(i.arco for i in g.impactos):g}°)" for g in golpes
                      if any(i.arco >= 300.0 for i in g.impactos)]
            if cobrem:
                out.append(Achado("C9", "aviso", f"fase {fase}",
                                  f"lição \"atrás dele na fase {fase}\": as costas não são seguras contra "
                                  + ", ".join(cobrem) + "; e ele gira para o alvo durante a armação, então quem fica "
                                  "atrás tem de rodear", {}))
            else:
                giros = ", ".join(f"{g.nome} {g.giro:g}°/tick" for g in golpes if g.origem == "ataque")
                out.append(Achado("C9", "info", f"fase {fase}",
                                  f"lição \"atrás dele na fase {fase}\": nenhum golpe pega as costas; ele gira para o "
                                  f"alvo na armação ({giros}), então o lugar seguro exige rodear", {}))
        elif h.get("tipo") == "lugar_seguro" and h.get("onde") == "fora_do_alcance":
            maior = max((max(i.alcance for i in g.impactos) for g in golpes if g.impactos and g.origem == "ataque"),
                        default=0.0)
            fechadores = [g.nome for g in golpes if g.origem == "ataque" and g.faixa[1] >= 3.0]
            txt = (f"lição \"fora do alcance na fase {fase}\": o golpe mais longo alcança {maior:.1f} blocos "
                   f"(borda a borda)")
            if fechadores:
                txt += f", e {', '.join(fechadores)} sai de longe: fora do alcance quer dizer além de " \
                       f"{max(f.golpe(n).faixa[1] for n in fechadores):g}"
            out.append(Achado("C9", "info", f"fase {fase}", txt, {"alcance": maior}))
        elif h.get("tipo") == "fase_mais_perigosa":
            out.append(Achado("C9", "info", "mob", f"hipótese \"fase {h.get('fase')} a mais perigosa\": a arena (F4) "
                                                    f"mede o dano por fase", {}))
    return out


def vigia_cliente(raiz=None) -> list[Achado]:
    """D10: código do pacote client que mexe no movimento ou no combate do jogador fora do código comum (o bot do
    laboratório não roda o cliente e ficaria cego para isso). Aplicar o `moveFactor()` ou o `rooted()` de um movimento
    comum (DashMotion, LeapMotion, WindupMotion) pode: a regra é a do código comum, e o BotPlayer aplica a mesma."""
    raiz = raiz or (Q.REPO / "src/main/java/com/oldstories/client")
    out = []
    padroes = [(re.compile(r"\bsetDeltaMovement\s*\("), "muda a velocidade do jogador no cliente"),
               (re.compile(r"\binput\.(forwardImpulse|leftImpulse|jumping|shiftKeyDown)\s*[*+\-]?="),
                "mexe na entrada do jogador no cliente")]
    for p in sorted(raiz.rglob("*.java")):
        linhas = p.read_text(encoding="utf-8").splitlines()
        for n, linha in enumerate(linhas, 1):
            s = linha.strip()
            if s.startswith("//") or s.startswith("*"):
                continue
            if "moveFactor()" in linha or any("if (m.rooted())" in x for x in linhas[max(0, n - 4):n - 1]):
                continue
            for rx, oque in padroes:
                if rx.search(linha):
                    rel = p.relative_to(Q.REPO).as_posix()
                    out.append(Achado("D10", "aviso", f"{rel}:{n}", f"{oque}: `{s[:90]}` (mover para código comum, "
                                                                     f"chamado pelo cliente e pelo bot)", {}))
    return out


# --- tudo junto ----------------------------------------------------------------------------------------------------
@dataclass
class Resultado:
    ficha: Q.Ficha
    contrato: K.Contrato
    vida_ref: float
    achados: list[Achado]
    emendas: list[dict]
    ejecoes: list[dict]
    reacao: list[dict]
    bolsos: list[Bolso]
    faixas: list[dict] = field(default_factory=list)

    @property
    def avisos(self) -> list[Achado]:
        return [a for a in self.achados if a.nivel == "aviso"]


def vida_referencia(nivel: int) -> float:
    """O personagem de referência provisório (o de verdade vem na F3): vida base + por nível, sem VIT nem defesa."""
    regras = Q.regras_combate()
    base = regras.get("base", {}).get("max_health", 100.0)
    por = regras.get("per_level", {}).get("max_health", 0.0)
    return base + por * max(0, nivel - 1)


def contar(mob: str) -> Resultado:
    f = Q.ficha(mob)
    c = K.carregar(mob)
    regras = Q.regras_esquiva()
    vida = vida_referencia(f.nivel)
    achados: list[Achado] = []
    # o empurrão do dano e a invulnerabilidade do motor, golpe a golpe
    for g in f.golpes:
        for a, b in g.pares_de_emenda():
            if b.tick - a.tick < F.JANELA_INVULNERAVEL:
                achados.append(Achado("C0", "aviso", g.nome,
                                      f"{g.nome}: o impacto #{b.indice} cai {b.tick - a.tick} ticks depois do #{a.indice}, "
                                      f"dentro da invulnerabilidade do motor (10 ticks): só entra o dano que passa do "
                                      f"anterior ({max(0.0, b.dano - a.dano):.1f} de {b.dano:.1f}) e o empurrão do dano "
                                      f"não vem", {}))
    if any(g.impactos for g in f.golpes if g.origem == "ataque"):
        achados.append(Achado("C0", "info", "mob", "todo impacto leva o empurrão do dano do motor (0,4, no hurt()): no "
                                                    "servidor a velocidade vira 0,2 + o knockback do JSON, mas o corpo "
                                                    "do jogador só a recebe 2 ticks depois, já com um passo de atrito "
                                                    "(0,546 no chão): voa cerca de metade do que a conta crua dava "
                                                    "(conferido no jogo, F2)", {}))
    # voador e nadador: a geometria de chão não vale (mergulho, voo, água); fica para a arena
    geometria = not (f.voa or f.nada)
    em_a, em_l = emendas(f, regras, c) if geometria else ([], [])
    ej_a, ej_l = ejecoes(f, regras) if geometria else ([], [])
    re_a, re_l = reacao(f, regras, c, vida, geometria)
    fx_a, fx_l = faixas(f, regras) if geometria else ([], [])
    achados += em_a + ej_a + perseguicao(f) + re_a + fx_a + caixa(f) + licao(f, c)
    fora = [g.nome for g in f.golpes if not g.geometrico]
    if fora and geometria:
        achados.append(Achado("C1", "info", "mob", "golpes de chefe com passo, salto, pilar, projétil, fenda ou Iai ficam "
                                                    "para a arena: " + ", ".join(fora), {}))
    if not geometria:
        achados.append(Achado("C1", "info", "mob", f"{'voador' if f.voa else 'nadador'}: emendas, ejeção, janelas de "
                                                    f"escape, alcance real e a simulação contra o alvo parado ficam "
                                                    f"para a arena (F3); a conta mostra os quadros e o preparo", {}))
    bolsos = []
    for fase in range(1, f.n_fases + 1):
        if geometria and any(f.golpes_da_fase(fase)):
            bolsos.append(bolso(f, fase, vida, regras))
    limite = c.n("ameaca_minima_s")
    for b in bolsos:
        if limite and (b.morreu_em is None or b.morreu_em > limite):
            quando = f"{b.morreu_em:.0f} s" if b.morreu_em else f"mais de {b.segundos:.0f} s"
            achados.append(Achado("C6", "aviso", f"fase {b.fase}",
                                  f"fase {b.fase}: contra um alvo parado ({vida:.0f} de vida), o mob leva {quando} para "
                                  f"matar (contrato: até {limite} s)", {"morreu_em": b.morreu_em}))
        usados = set(b.uso)
        nunca = [g.nome for g in f.golpes_da_fase(b.fase) if g.nome not in usados and g.geometrico
                 and not g.so_reacao]
        if nunca:
            achados.append(Achado("C7", "info", f"fase {b.fase}",
                                  f"fase {b.fase}: contra o alvo parado, nunca saiu: {', '.join(nunca)}", {}))
        if b.ar_morto_s > 0:
            achados.append(Achado("C2", "info", f"fase {b.fase}",
                                  f"fase {b.fase}: contra o alvo parado, {b.ar_morto_s:.1f} s de {b.segundos:.0f} s "
                                  f"pronto para golpear mas sem golpe ao alcance (andando de volta)", {}))
        for nome, n in sorted(b.errou.items()):
            achados.append(Achado("C7", "aviso", f"fase {b.fase}",
                                  f"fase {b.fase}: contra o alvo parado, {n} de {b.uso.get(nome, n)} {nome} saíram e "
                                  f"não acertaram nada", {"golpe": nome, "erros": n}))
    for g in f.golpes:
        if not g.fases:
            achados.append(Achado("C7", "aviso", g.nome, f"{g.nome} está trancado na fase 1 e aposentado na 2: "
                                                         f"nunca sai", {}))
    return Resultado(f, c, vida, achados, em_l, ej_l, re_l, bolsos, fx_l)
