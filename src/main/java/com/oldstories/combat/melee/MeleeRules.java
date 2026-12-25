package com.oldstories.combat.melee;

import java.util.List;
import java.util.Map;

import com.mojang.serialization.Codec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import com.oldstories.OldStories;
import com.oldstories.data.DataDefinitions;

import net.minecraft.resources.ResourceLocation;

/**
 * As regras gerais do corpo a corpo (docs/COMBATE_CORPO_A_CORPO.md seções 4.3, 7 e 10), em
 * {@code data/oldstories/oldstories/melee_rules/default.json}. O que é de uma arma fica na família dela
 * ({@link WeaponFamily}); aqui, só o que vale para todas.
 *
 * <ul>
 * <li>{@code buffer_ticks}: o clique dado até tantos ticks antes do fim do golpe fica guardado (4.3).
 * <li>{@code combo_reset_ticks}: parado mais que isso depois do golpe, a sequência volta ao primeiro.
 * <li>{@code charge_grace_ticks}: segurando há menos que isso, ainda é clique (não anda devagar, não mostra a carga).
 * <li>{@code charge_move}, {@code swing_move}, {@code block_move}: fração da velocidade de andar carregando,
 * golpeando e bloqueando.
 * <li>{@code reach_up}: quanto o arco pega acima da cabeça (4.2).
 * <li>{@code hitstop_light}, {@code hitstop_heavy}: ticks de animação congelada no cliente de quem bateu (10).
 * <li>{@code stamina_pause_ticks}: a stamina para de regenerar depois de esquivar, bloquear ou usar skill (7.3).
 * <li>{@code block}: o bloqueio de escudo (7.2).
 * <li>{@code stun_returns}: retornos decrescentes do atordoamento (6): a janela e os fatores da 1ª, 2ª, 3ª vez; e o prazo em
 * que um chefe não atordoa de novo.
 * <li>{@code size_stun}: fração do atordoamento por porte do mob ({@code large}, {@code boss}).
 * <li>{@code nature_resist}: por natureza, contra que efeito e quanto fica (0,5 = metade da chance e da duração).
 * <li>{@code lunge}: o puxão até o alvo (4.2): o golpe que começa com um mob à frente, um pouco além do alcance da
 * arma, leva o jogador até ele.
 * <li>{@code cancel}: quando a esquiva (e o escudo) cancelam o golpe e quanto se anda na recuperação (8).
 * </ul>
 */
public record MeleeRules(int bufferTicks, int comboResetTicks, int chargeGraceTicks, float chargeMove, float swingMove,
                         float blockMove, float reachUp, int hitstopLight, int hitstopHeavy, int staminaPauseTicks,
                         Block block, StunReturns stunReturns, Map<String, Float> sizeStun,
                         Map<String, Map<String, Float>> natureResist, Lunge lunge, Cancel cancel) {

    /**
     * Cancelar o golpe (seção 8, revista em 2026-12-21: preso na animação era ruim): a esquiva sai no preparo
     * ({@code windup}, um golpe que não sai), no ativo só com {@code active}, e na recuperação a partir do tick
     * {@code recover_from} (o {@code cancel_at} do golpe, quando existe, vale por cima). {@code recover_move}: fração
     * da velocidade de andar na recuperação (no preparo e no ativo vale o {@code swing_move}). {@code skill_from}: quantos
     * ticks depois de descravar do impacto uma skill pode ser cortada por outra skill (docs/BALANCO_COMBATE.md 8).
     */
    public record Cancel(boolean windup, boolean active, int recoverFrom, float recoverMove, int skillFrom) {
        public static final Cancel DEFAULT = new Cancel(true, false, 0, 0.85F, 3);
        public static final Codec<Cancel> CODEC = RecordCodecBuilder.create(i -> i.group(
                Codec.BOOL.optionalFieldOf("windup", DEFAULT.windup).forGetter(Cancel::windup),
                Codec.BOOL.optionalFieldOf("active", DEFAULT.active).forGetter(Cancel::active),
                Codec.intRange(0, 100).optionalFieldOf("recover_from", DEFAULT.recoverFrom).forGetter(Cancel::recoverFrom),
                Codec.floatRange(0F, 1F).optionalFieldOf("recover_move", DEFAULT.recoverMove)
                        .forGetter(Cancel::recoverMove),
                Codec.intRange(0, 100).optionalFieldOf("skill_from", DEFAULT.skillFrom).forGetter(Cancel::skillFrom)
        ).apply(i, Cancel::new));
    }

    /**
     * O puxão: um mob até {@code reach} blocos além do alcance do golpe, dentro de {@code angle}° para cada lado do
     * olhar, puxa o jogador até ficar {@code margin} blocos para dentro do alcance; o passo nunca passa de
     * {@code max_step} blocos.
     */
    public record Lunge(float reach, float angle, float maxStep, float margin) {
        public static final Lunge DEFAULT = new Lunge(2.5F, 50F, 2.5F, 0.8F);
        public static final Codec<Lunge> CODEC = RecordCodecBuilder.create(i -> i.group(
                Codec.floatRange(0F, 8F).optionalFieldOf("reach", DEFAULT.reach).forGetter(Lunge::reach),
                Codec.floatRange(0F, 180F).optionalFieldOf("angle", DEFAULT.angle).forGetter(Lunge::angle),
                Codec.floatRange(0F, 8F).optionalFieldOf("max_step", DEFAULT.maxStep).forGetter(Lunge::maxStep),
                Codec.floatRange(0F, 4F).optionalFieldOf("margin", DEFAULT.margin).forGetter(Lunge::margin)
        ).apply(i, Lunge::new));
    }

    /** O bloqueio: custo {@code base_cost + per_damage × dano}, vezes o {@code block_cost}% do escudo. */
    public record Block(float baseCost, float perDamage, int guardBreakTicks, float defaultArc, float defaultBlock,
                        int raiseCooldownTicks) {
        public static final Block DEFAULT = new Block(5F, 0.5F, 20, 120F, 75F, 20);
        public static final Codec<Block> CODEC = RecordCodecBuilder.create(i -> i.group(
                Codec.floatRange(0F, 1000F).optionalFieldOf("base_cost", DEFAULT.baseCost).forGetter(Block::baseCost),
                Codec.floatRange(0F, 100F).optionalFieldOf("per_damage", DEFAULT.perDamage).forGetter(Block::perDamage),
                Codec.intRange(0, 200).optionalFieldOf("guard_break_ticks", DEFAULT.guardBreakTicks)
                        .forGetter(Block::guardBreakTicks),
                Codec.floatRange(1F, 360F).optionalFieldOf("default_arc", DEFAULT.defaultArc).forGetter(Block::defaultArc),
                Codec.floatRange(0F, 100F).optionalFieldOf("default_block", DEFAULT.defaultBlock)
                        .forGetter(Block::defaultBlock),
                Codec.intRange(0, 200).optionalFieldOf("raise_cooldown_ticks", DEFAULT.raiseCooldownTicks)
                        .forGetter(Block::raiseCooldownTicks)
        ).apply(i, Block::new));
    }

    /**
     * O mesmo alvo atordoado de novo dentro de {@code window_ticks}: a duração vezes o próximo fator. Chefe
     * ({@link BossStun}: porte {@code boss}, kit de chefe ou um dos {@code boss_mobs}) fica imune por
     * {@code boss_immunity_ticks} depois do fim do último. {@code boss_mobs} só dá essa imunidade; os de {@code unmovable_mobs}
     * também não são carregados, agarrados nem arrastados, como um chefe.
     */
    public record StunReturns(int windowTicks, List<Float> factors, int bossImmunityTicks,
                              List<ResourceLocation> bossMobs, List<ResourceLocation> unmovableMobs) {
        public static final StunReturns DEFAULT = new StunReturns(100, List.of(1F, 0.5F, 0.25F), 200, List.of(), List.of());
        public static final Codec<StunReturns> CODEC = RecordCodecBuilder.create(i -> i.group(
                Codec.intRange(0, 2400).optionalFieldOf("window_ticks", DEFAULT.windowTicks)
                        .forGetter(StunReturns::windowTicks),
                Codec.floatRange(0F, 1F).listOf().optionalFieldOf("factors", DEFAULT.factors)
                        .forGetter(StunReturns::factors),
                Codec.intRange(0, 72_000).optionalFieldOf("boss_immunity_ticks", DEFAULT.bossImmunityTicks)
                        .forGetter(StunReturns::bossImmunityTicks),
                ResourceLocation.CODEC.listOf().optionalFieldOf("boss_mobs", DEFAULT.bossMobs)
                        .forGetter(StunReturns::bossMobs),
                ResourceLocation.CODEC.listOf().optionalFieldOf("unmovable_mobs", DEFAULT.unmovableMobs)
                        .forGetter(StunReturns::unmovableMobs)
        ).apply(i, StunReturns::new));
    }

    public static final MeleeRules DEFAULT = new MeleeRules(5, 10, 4, 0.4F, 0.5F, 0.5F, 1.5F, 2, 3, 10, Block.DEFAULT,
            StunReturns.DEFAULT, Map.of("large", 0.5F, "boss", 0.5F),
            Map.of("construct", Map.of("bleed", 0.5F)), Lunge.DEFAULT, Cancel.DEFAULT);

    public static final Codec<MeleeRules> CODEC = RecordCodecBuilder.create(i -> i.group(
            Codec.intRange(0, 40).optionalFieldOf("buffer_ticks", DEFAULT.bufferTicks).forGetter(MeleeRules::bufferTicks),
            Codec.intRange(0, 200).optionalFieldOf("combo_reset_ticks", DEFAULT.comboResetTicks)
                    .forGetter(MeleeRules::comboResetTicks),
            Codec.intRange(0, 40).optionalFieldOf("charge_grace_ticks", DEFAULT.chargeGraceTicks)
                    .forGetter(MeleeRules::chargeGraceTicks),
            Codec.floatRange(0F, 1F).optionalFieldOf("charge_move", DEFAULT.chargeMove).forGetter(MeleeRules::chargeMove),
            Codec.floatRange(0F, 1F).optionalFieldOf("swing_move", DEFAULT.swingMove).forGetter(MeleeRules::swingMove),
            Codec.floatRange(0F, 1F).optionalFieldOf("block_move", DEFAULT.blockMove).forGetter(MeleeRules::blockMove),
            Codec.floatRange(0F, 8F).optionalFieldOf("reach_up", DEFAULT.reachUp).forGetter(MeleeRules::reachUp),
            Codec.intRange(0, 20).optionalFieldOf("hitstop_light", DEFAULT.hitstopLight).forGetter(MeleeRules::hitstopLight),
            Codec.intRange(0, 20).optionalFieldOf("hitstop_heavy", DEFAULT.hitstopHeavy).forGetter(MeleeRules::hitstopHeavy),
            Codec.intRange(0, 200).optionalFieldOf("stamina_pause_ticks", DEFAULT.staminaPauseTicks)
                    .forGetter(MeleeRules::staminaPauseTicks),
            Block.CODEC.optionalFieldOf("block", Block.DEFAULT).forGetter(MeleeRules::block),
            StunReturns.CODEC.optionalFieldOf("stun_returns", StunReturns.DEFAULT).forGetter(MeleeRules::stunReturns),
            Codec.unboundedMap(Codec.STRING, Codec.FLOAT).optionalFieldOf("size_stun", DEFAULT.sizeStun)
                    .forGetter(MeleeRules::sizeStun),
            Codec.unboundedMap(Codec.STRING, Codec.unboundedMap(Codec.STRING, Codec.FLOAT))
                    .optionalFieldOf("nature_resist", DEFAULT.natureResist).forGetter(MeleeRules::natureResist),
            Lunge.CODEC.optionalFieldOf("lunge", Lunge.DEFAULT).forGetter(MeleeRules::lunge),
            Cancel.CODEC.optionalFieldOf("cancel", Cancel.DEFAULT).forGetter(MeleeRules::cancel)
    ).apply(i, MeleeRules::new));

    public static final DataDefinitions<MeleeRules> RULES =
            new DataDefinitions<>("oldstories/melee_rules", CODEC, "regra do corpo a corpo");

    private static final ResourceLocation DEFAULT_ID = ResourceLocation.fromNamespaceAndPath(OldStories.MODID, "default");

    /** O que o cliente recebeu do servidor (num servidor dedicado o datapack não existe no cliente). */
    private static volatile MeleeRules client;

    public static void setClient(MeleeRules rules) {
        client = rules;
    }

    /** As regras deste lado: as do datapack, se houver; senão as que o cliente recebeu; senão as padrão. */
    public static MeleeRules get() {
        MeleeRules r = RULES.get(DEFAULT_ID);
        if (r != null) {
            return r;
        }
        MeleeRules c = client;
        return c != null ? c : DEFAULT;
    }

    /** Fração da resistência da natureza ao efeito (1 = nenhuma). */
    public float natureFactor(String nature, String effect) {
        if (nature == null || nature.isEmpty()) {
            return 1F;
        }
        Map<String, Float> m = natureResist.get(nature);
        return m == null ? 1F : m.getOrDefault(effect, 1F);
    }
}
