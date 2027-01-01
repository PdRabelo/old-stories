package com.oldstories.network;

import java.util.function.Consumer;

import com.oldstories.entity.SpellProjectile;
import com.oldstories.entity.SpellZone;

/**
 * Ponte para ações que precisam de classes exclusivas do cliente (abrir telas, por exemplo).
 * O registro de pacotes roda nos dois lados e não pode citar essas classes diretamente;
 * então ele chama estes "ganchos", que o lado do cliente preenche ao iniciar.
 * No servidor dedicado eles ficam vazios e nunca são chamados.
 */
public final class ClientBridge {
    private ClientBridge() {}

    public static volatile Consumer<OpenDialoguePayload> openDialogue = payload -> {};
    public static volatile Runnable closeDialogue = () -> {};
    public static volatile Consumer<OpenShopPayload> openShop = payload -> {};
    /** A bancada de refino do ferreiro, e o que cada tentativa deu. */
    public static volatile Consumer<OpenRefinePayload> openRefine = payload -> {};
    public static volatile Consumer<RefineResultPayload> refineResult = payload -> {};
    /** Cartaz ampliado (clique no cartaz da parede ou num contrato do diário). */
    public static volatile Consumer<OpenPosterPayload> openPoster = payload -> {};
    /** Efeito V2 (docs/FORJA_EFEITOS_V2.md): o cliente desenha. */
    public static volatile Consumer<FxPlayPayload> playFx = payload -> {};
    /** Soltar ou parar um efeito V2 preso a uma entidade (brilho do conjurador). */
    public static volatile Consumer<FxReleasePayload> releaseFx = payload -> {};
    /** Linha de Ley: a câmera começa (ou para) de riscar. */
    public static volatile Consumer<LeyLinePayload> leyLine = payload -> {};
    /** Estado de um chefe para o modo de depuração (/oldstories boss debug). */
    public static volatile Consumer<BossDebugPayload> bossDebug = payload -> {};
    /** Fala de um chefe: o cliente desenha, presa a quem fala. */
    public static volatile Consumer<BossLinePayload> bossLine = payload -> {};
    public static volatile Consumer<CuePayload> cue = payload -> {};
    /** Tick de uma zona de skill no cliente: o cliente cria e mantém o visual dela. */
    public static volatile Consumer<SpellZone> zoneTick = zone -> {};
    /** Tick de um projétil de skill no cliente: o cliente cria e mantém o visual de voo dele. */
    public static volatile Consumer<SpellProjectile> projectileTick = projectile -> {};
    /** Corpo a corpo: o golpe ou a carga de outro jogador começou ou parou (o cliente anima). */
    public static volatile Consumer<MeleeAnimPayload> meleeAnim = payload -> {};
    /** Skill corporal: a corrida do próprio jogador começa (o movimento é do cliente). */
    public static volatile Consumer<DashPayload> dash = payload -> {};
    /** Skill corporal: a animação de outro jogador começou ou parou. */
    public static volatile Consumer<SkillAnimPayload> skillAnim = payload -> {};
    /** Skill corporal: um golpe carregado começou, seu ou de outro jogador. */
    public static volatile Consumer<WindupPayload> windup = payload -> {};
    /** Skill corporal: o servidor parou a corrida do próprio jogador. */
    public static volatile Consumer<DashStopPayload> dashStop = payload -> {};
    /** Cargas do Revide no escudo de um jogador. */
    public static volatile Consumer<HeldFxPayload> heldFx = payload -> {};
    /** Um mob agarrado, voando ou solto (Arremesso). */
    /** Um salto de skill começou. */
    public static volatile Consumer<LeapPayload> leap = payload -> {};
    public static volatile Consumer<GripPayload> grip = payload -> {};
    /** Corpo a corpo: o seu golpe acertou (pausa no impacto). */
    public static volatile Consumer<MeleeHitPayload> meleeHit = payload -> {};
}
