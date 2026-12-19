"""O motor do jogo em conta (laboratório de combate, F1; docs/LAB_COMBATE.md seção 3.1).

Cada função reproduz um pedaço do que o motor do Minecraft (NeoForge 21.1, MC 1.21.1) faz com os números do mod,
conferido nos fontes decompilados (o zip sourcesWithNeoForge no cache do Gradle; a classe e o método estão no
comentário de cada constante). A régua do laboratório não é o vanilla, é o mod coerente consigo mesmo (D3): esta conta
só precisa PREVER o que o jogo faz, e o juiz é o próprio jogo (a F2 confere estas funções contra o motor rodando).

Convenções: velocidades em blocos por tick (20 ticks = 1 s); no plano, "h" é o eixo do empurrão (positivo = para
longe do mob), "l" o lado e "y" a altura. Chão plano de atrito 0,6 (grama, terra, pedra), salvo quando dito.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

# --- constantes do motor -------------------------------------------------------------------------------------------
GRAVIDADE = 0.08                    # LivingEntity.getGravity (atributo gravity, padrão 0,08)
ARRASTO_VERTICAL = 0.98             # LivingEntity.travel: v.y = (v.y - gravidade) * 0,98
ARRASTO_AR = 0.91                   # LivingEntity.travel: no ar, v.x e v.z * 0,91
ATRITO_PADRAO = 0.6                 # Block.getFriction da maioria dos blocos (gelo 0,98, slime 0,8)
VELOCIDADE_MINIMA = 0.003           # LivingEntity.aiStep: componente abaixo disso vira 0 antes do travel
INFLA_ATAQUE = 2.04 ** 0.5 - 0.6    # Mob.getAttackBoundingBox: a caixa do mob cresce isso na horizontal
EMPURRAO_DO_DANO = 0.4              # LivingEntity.hurt: knockback(0.4) do atacante, sem a tag minecraft:no_knockback
INVULNERAVEL_POS_DANO = 20          # LivingEntity.hurt: invulnerableTime depois de um dano (padrão do NeoForge)
JANELA_INVULNERAVEL = 10            # LivingEntity.hurt: com invulnerableTime > 10, só entra o dano que passa do último
Y_PARADO = (0.0 - GRAVIDADE) * ARRASTO_VERTICAL   # v.y de quem está parado no chão, visto pelo servidor (-0,0784)

LARGURA_JOGADOR = 0.6               # Player: dimensões de pé
ALTURA_JOGADOR = 1.8
VELOCIDADE_JOGADOR = 0.1            # atributo movement_speed do jogador
CORRIDA = 1.3                       # Player: corrida soma 30% (modificador do sprint)
ACELERACAO_AR = 0.02                # Player.getFlyingSpeed (no ar, sem voo)
ACELERACAO_AR_CORRENDO = 0.026
FORCA_PULO = 0.42                   # atributo jump_strength
IMPULSO_PULO_CORRENDO = 0.2         # LivingEntity.jumpFromGround: correndo, +0,2 na direção do olhar
DEGRAU_JOGADOR = 0.6                # atributo step_height
FATOR_ENTRADA = 0.98                # LivingEntity.aiStep: xxa e zza * 0,98 antes do travel


def atrito_chao(atrito: float = ATRITO_PADRAO) -> float:
    """O fator por tick no chão: atrito do bloco * 0,91 (0,546 na grama)."""
    return atrito * 0.91


def blocos_por_segundo(v_tick: float) -> float:
    return v_tick * 20.0


# --- empurrão ------------------------------------------------------------------------------------------------------
def knockback(v: tuple[float, float, float], forca: float, direcao: tuple[float, float] = (1.0, 0.0),
              no_chao: bool = True, resistencia: float = 0.0) -> tuple[float, float, float]:
    """LivingEntity.knockback: força * (1 - resistência); a velocidade horizontal cai pela METADE e soma a força na
    direção; no chão, o y vira min(0,4; y/2 + força). `v` = (h, l, y)."""
    s = forca * (1.0 - resistencia)
    if s <= 0:
        return v
    h, l, y = v
    dh, dl = direcao
    n = math.hypot(dh, dl) or 1.0
    h = h / 2.0 + dh / n * s
    l = l / 2.0 + dl / n * s
    if no_chao:
        y = min(0.4, y / 2.0 + s)
    return (h, l, y)


def direcao_push(push: str) -> tuple[float, float]:
    """Para onde o applyPush do mod joga, no plano (h = para longe do mob). "forward" (padrão) vai para onde o mob
    olha, que é para longe quando o alvo está à frente dele; "out" é para longe; "side" é para o lado."""
    return (0.0, 1.0) if push == "side" else (1.0, 0.0)


def impacto(knock: float = 0.0, lift: float = 0.0, push: str = "forward", resistencia: float = 0.0,
            empurrao_do_dano: bool = True, y_antes: float = Y_PARADO) -> tuple[float, float, float]:
    """A velocidade do alvo logo depois de um impacto de golpe de mob da forja (GeoRpgMob.strike -> victim.hurt ->
    applyPush), saindo de parado no chão.

    1. `hurt()` aplica o empurrão do dano (0,4, a partir do atacante) quando a fonte não tem `no_knockback` e o alvo
       não está na janela de invulnerabilidade do motor (`empurrao_do_dano=False` nesse caso).
    2. `applyPush` chama `knockback(knock)` na direção do `push` (o alvo ainda conta como no chão no servidor).
    3. `lift` soma direto no y (sem resistência).
    """
    v = (0.0, 0.0, y_antes)
    if empurrao_do_dano:
        v = knockback(v, EMPURRAO_DO_DANO, (1.0, 0.0), True, resistencia)
    if knock > 0:
        v = knockback(v, knock, direcao_push(push), True, resistencia)
    if lift > 0:
        v = (v[0], v[1], v[2] + lift)
    return v


# --- o fantasma do servidor (conferido no jogo na F2, docs/LAB_COMBATE.md 4.1) ---------------------------------------
ATRASO_EMPURRAO = 2     # o golpe na fase dos mobs do tick t chega ao corpo do cliente no tick t + 2
RESISTENCIA_REF = 0.01  # personagem base: VIT 1 x 1% de resistência a empurrão (attribute/vitality.json)


def passo_fantasma(v: tuple[float, float, float], no_chao: bool = True) -> tuple[float, float, float]:
    """Um passo do fantasma: o ServerPlayer.doTick com entrada zero (o servidor não tem as teclas). Zera o que é
    menor que 0,003, aplica o atrito pelo estado de antes (chão 0,546, ar 0,91) e a gravidade; no chão, quem desce
    bate no chão e fica com o y de parado."""
    vh, vl, vy = (0.0 if abs(c) < VELOCIDADE_MINIMA else c for c in v)
    f = atrito_chao() if no_chao else ARRASTO_AR
    if no_chao and vy <= 0.0:
        vy = 0.0
    return (vh * f, vl * f, (vy - GRAVIDADE) * ARRASTO_VERTICAL)


def recebido(v_fantasma: tuple[float, float, float], no_chao: bool = True) -> tuple[float, float, float]:
    """A velocidade que o corpo do cliente recebe depois de um golpe.

    O golpe mexe na velocidade do fantasma (a do servidor, ~0 na horizontal, porque o fantasma não anda); o fantasma
    roda um passo de física no fim do tick; o ServerEntity manda essa velocidade no tick seguinte e ela SUBSTITUI a
    do corpo, que a usa a partir do tick t + 2. Na horizontal, o corpo recebe 0,546 do empurrão (no chão) e perde o
    primeiro tick de voo que a conta antiga dava. O pacote leva a velocidade em 1/8000 (truncada, até ±3,9)."""
    return quantiza(passo_fantasma(v_fantasma, no_chao))


def quantiza(v: tuple[float, float, float]) -> tuple[float, float, float]:
    """ClientboundSetEntityMotionPacket: (int)(v * 8000), com v limitado a ±3,9."""
    return tuple(int(max(-3.9, min(3.9, c)) * 8000.0) / 8000.0 for c in v)


# --- passo de física -----------------------------------------------------------------------------------------------
@dataclass
class Trajetoria:
    """Posição ao fim de cada tick (índice 0 = a posição de partida)."""
    h: list[float] = field(default_factory=list)
    l: list[float] = field(default_factory=list)
    y: list[float] = field(default_factory=list)
    chao: list[bool] = field(default_factory=list)
    pouso: int | None = None            # primeiro tick em que volta ao chão depois de sair dele
    parada: int | None = None           # primeiro tick parado no chão

    def distancia(self, tick: int) -> float:
        """Quanto andou no plano até o tick (o último, se passar do fim)."""
        i = min(tick, len(self.h) - 1)
        return math.hypot(self.h[i], self.l[i])

    @property
    def final(self) -> float:
        return self.distancia(len(self.h) - 1)

    @property
    def altura_max(self) -> float:
        return max(self.y)


def passo(estado: dict, entrada: tuple[float, float] = (0.0, 0.0), correndo: bool = False,
          velocidade: float = VELOCIDADE_JOGADOR, atrito: float = ATRITO_PADRAO) -> None:
    """Um tick de LivingEntity.aiStep + travel de um jogador em chão plano, sem colisão lateral.

    `entrada` = as teclas no plano (h, l), cada uma em [-1, 1]; o motor multiplica por 0,98, normaliza se passar de
    1 e escala pela aceleração (no chão: velocidade * 0,216 / atrito^3; no ar: 0,02 ou 0,026 correndo). O atrito do
    tick é decidido com o estado de ANTES do passo (no chão ou no ar)."""
    vh, vl, vy = estado["v"]
    # aiStep: zera o que é pequeno
    vh = 0.0 if abs(vh) < VELOCIDADE_MINIMA else vh
    vl = 0.0 if abs(vl) < VELOCIDADE_MINIMA else vl
    vy = 0.0 if abs(vy) < VELOCIDADE_MINIMA else vy
    no_chao = estado["chao"]
    f = atrito_chao(atrito) if no_chao else ARRASTO_AR
    eh, el = entrada[0] * FATOR_ENTRADA, entrada[1] * FATOR_ENTRADA
    if eh or el:
        n2 = eh * eh + el * el
        if n2 > 1.0:
            n = math.sqrt(n2)
            eh, el = eh / n, el / n
        if no_chao:
            amount = velocidade * (CORRIDA if correndo else 1.0) * (0.21600002 / atrito ** 3)
        else:
            amount = ACELERACAO_AR_CORRENDO if correndo else ACELERACAO_AR
        vh += eh * amount
        vl += el * amount
    # move
    estado["h"] += vh
    estado["l"] += vl
    estado["y"] += vy
    if estado["y"] <= 0.0 and vy <= 0.0:
        estado["y"] = 0.0
        vy = 0.0
        estado["chao"] = True
    else:
        estado["chao"] = False
    # atrito e gravidade
    vh *= f
    vl *= f
    vy = (vy - GRAVIDADE) * ARRASTO_VERTICAL
    estado["v"] = (vh, vl, vy)


def voo(v: tuple[float, float, float], ticks: int = 100, entrada: tuple[float, float] = (0.0, 0.0),
        correndo: bool = False, velocidade: float = VELOCIDADE_JOGADOR, atrito: float = ATRITO_PADRAO,
        no_chao: bool = True) -> Trajetoria:
    """Simula o jogador a partir da velocidade `v` (h, l, y), segurando `entrada` o tempo todo."""
    e = {"h": 0.0, "l": 0.0, "y": 0.0, "v": v, "chao": no_chao}
    t = Trajetoria(h=[0.0], l=[0.0], y=[0.0], chao=[no_chao])
    saiu = not no_chao
    for i in range(1, ticks + 1):
        passo(e, entrada, correndo, velocidade, atrito)
        t.h.append(e["h"])
        t.l.append(e["l"])
        t.y.append(e["y"])
        t.chao.append(e["chao"])
        if not e["chao"]:
            saiu = True
        elif saiu and t.pouso is None:
            t.pouso = i
        if t.parada is None and e["chao"] and (t.pouso is not None or not saiu):
            vh, vl, _ = e["v"]
            if abs(vh) < VELOCIDADE_MINIMA and abs(vl) < VELOCIDADE_MINIMA and entrada == (0.0, 0.0):
                t.parada = i
    return t


# --- andar ---------------------------------------------------------------------------------------------------------
def velocidade_mob(atributo: float, modificador: float = 1.0, atrito: float = ATRITO_PADRAO) -> float:
    """Velocidade final de um mob andando no chão (blocos/tick). Mob.setSpeed põe zza = speed (atributo *
    modificador); o aiStep multiplica por 0,98; o moveRelative escala pela própria speed: aceleração 0,98 * speed^2 *
    0,216/atrito^3. Final = aceleração / (1 - atrito * 0,91): ~43,2 * speed^2 blocos/s na grama."""
    s = atributo * modificador
    a = FATOR_ENTRADA * s * s * (0.21600002 / atrito ** 3)
    return a / (1.0 - atrito_chao(atrito))


def velocidade_jogador(correndo: bool = False, atributo: float = VELOCIDADE_JOGADOR,
                       atrito: float = ATRITO_PADRAO) -> float:
    """Velocidade final do jogador andando (4,317 b/s) ou correndo (5,612 b/s) com uma tecla (blocos/tick)."""
    a = FATOR_ENTRADA * atributo * (CORRIDA if correndo else 1.0) * (0.21600002 / atrito ** 3)
    return a / (1.0 - atrito_chao(atrito))


def pulo(forca: float = FORCA_PULO) -> tuple[float, int]:
    """(altura máxima, ticks no ar) de um pulo parado."""
    t = voo((0.0, 0.0, forca), ticks=60)
    return t.altura_max, t.pouso or 0


def avanco_lunge(forward: float, up: float, ticks: int) -> float:
    """GeoRpgMob.groundTravel * forward: quanto um bote ("lunges") anda em `ticks` ticks, em chão plano."""
    distancia, vel, altura, subida, no_chao = 0.0, 1.0, 0.0, up - 0.0784, True
    for _ in range(max(0, ticks)):
        distancia += vel
        vel *= 0.546 if no_chao else 0.91
        altura += subida
        no_chao = altura <= 0
        subida = -0.0784 if no_chao else (subida - 0.08) * 0.98
        altura = max(0.0, altura)
    return forward * distancia


# --- esquiva -------------------------------------------------------------------------------------------------------
@dataclass(frozen=True)
class RegrasEsquiva:
    """`dodge` do combat/default.json."""
    custo: float = 30.0
    recarga: int = 12
    invulneravel: int = 6
    velocidade: float = 1.1
    janela_fadiga: int = 30
    passo_fadiga: float = 50.0

    @classmethod
    def de_json(cls, d: dict) -> "RegrasEsquiva":
        return cls(custo=d.get("cost", 30), recarga=d.get("cooldown_ticks", 12),
                   invulneravel=d.get("invulnerable_ticks", 6), velocidade=d.get("speed", 1.1),
                   janela_fadiga=d.get("fatigue_window_ticks", 30), passo_fadiga=d.get("fatigue_step", 50))


def esquiva(regras: RegrasEsquiva, direcao: tuple[float, float] = (1.0, 0.0), dodge_distance: float = 0.0,
            segurando: bool = True, ticks: int = 40) -> Trajetoria:
    """ClientKeys.tryDodge: a velocidade vira direção * velocidade * (1 + dodge_distance/100), com y = 0,15 no chão
    (ela SUBSTITUI a velocidade, não soma). Sem tecla, a esquiva vai para trás. `segurando` = o jogador continua com
    as teclas da direção apertadas (o normal: a esquiva sai da tecla que ele já segura)."""
    n = math.hypot(*direcao) or 1.0
    s = regras.velocidade * (1.0 + dodge_distance / 100.0)
    v = (direcao[0] / n * s, direcao[1] / n * s, 0.15)
    entrada = (direcao[0] / n, direcao[1] / n) if segurando else (0.0, 0.0)
    return voo(v, ticks=ticks, entrada=entrada)


def custo_esquivas(regras: RegrasEsquiva, intervalos: list[int], reducao_fadiga: float = 0.0) -> list[float]:
    """Stamina de cada esquiva de uma sequência (SkillManager.dodgeCost): a base mais passo_fadiga% por esquiva
    colada na anterior (dentro da janela), menos a parte que a AGI tira. `intervalos[i]` = ticks entre a esquiva i e
    a i+1."""
    custos = [regras.custo]
    cadeia = 0
    for gap in intervalos:
        cadeia = cadeia + 1 if gap <= regras.janela_fadiga else 0
        extra = cadeia * regras.passo_fadiga / 100.0 * (1.0 - reducao_fadiga / 100.0)
        custos.append(regras.custo * (1.0 + max(0.0, extra)))
    return custos


# --- alcance -------------------------------------------------------------------------------------------------------
def alcance_impacto(reach: float, avanco: float = 0.0) -> float:
    """Distância máxima entre as bordas das caixas (no eixo) em que o impacto acerta: a caixa de ataque do motor
    cresce INFLA_ATAQUE + reach, mais o que o mob já andou para a frente até o impacto (bote)."""
    return INFLA_ATAQUE + reach + avanco


def tempo_para_andar(distancia: float, v_final: float, a: float | None = None) -> int:
    """Ticks para cobrir `distancia` saindo de parado até a velocidade final `v_final` (aceleração com o atrito do
    chão: v_{n+1} = (v_n + a) * 0,546)."""
    if distancia <= 0:
        return 0
    if v_final <= 0:
        return 10 ** 6
    f = atrito_chao()
    a = a if a is not None else v_final * (1.0 - f)
    v, x, t = 0.0, 0.0, 0
    while x < distancia and t < 10 ** 5:
        v += a
        x += v
        v *= f
        t += 1
    return t
