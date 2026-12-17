package com.oldstories.mob;

import java.util.Optional;

import com.mojang.serialization.Codec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import com.oldstories.mob.fx.SoundSpec;

/**
 * Defesa ativa de bicho de carapaça ("guard" no JSON do mob): ele se fecha, aguenta e responde. É resistência, nunca
 * imunidade (GDD 9.3). Não confundir com a guarda do duelista ("model.boss.guard"), que apara o golpe.
 * <ul>
 * <li>anim, ticks: a pose fechada e quanto dura. hit_anim: toca por cima a cada golpe que leva fechado.</li>
 * <li>melee_hits em melee_window_ticks: tantos golpes de perto nesse tempo fazem fechar (0 desliga). Golpe levado na
 *     recuperação de um ataque dele não conta: é a janela do jogador.</li>
 * <li>ranged_min_distance: quem acerta desta distância ou mais faz fechar na hora (0 desliga), e aquele golpe já passa
 *     só "trigger_damage_taken".</li>
 * <li>damage_taken: fração do dano que passa enquanto está fechado. knockback_immune: fechado, não é empurrado.</li>
 * <li>cooldown_ticks: recarga única dos dois gatilhos, contada de quando fechou.</li>
 * <li>follow_up: o golpe ("anim" de um dos "attacks") que sai ao abrir, contra o último que bateu, sem olhar o alcance.
 *     Ele fica fora do sorteio normal.</li>
 * </ul>
 * No meio de um golpe ele não se fecha: o gatilho de perto espera o golpe acabar, o de longe se perde.
 */
public record MobGuard(String anim, int ticks, Optional<String> hitAnim, int meleeHits, int meleeWindowTicks,
                       float rangedMinDistance, float damageTaken, float triggerDamageTaken, boolean knockbackImmune,
                       int cooldownTicks, Optional<SoundSpec> enterSound, Optional<SoundSpec> hitSound,
                       Optional<String> followUp) {

    public static final Codec<MobGuard> CODEC = RecordCodecBuilder.create(instance -> instance.group(
            Codec.STRING.fieldOf("anim").forGetter(MobGuard::anim),
            Codec.intRange(1, 400).fieldOf("ticks").forGetter(MobGuard::ticks),
            Codec.STRING.optionalFieldOf("hit_anim").forGetter(MobGuard::hitAnim),
            Codec.intRange(0, 100).optionalFieldOf("melee_hits", 3).forGetter(MobGuard::meleeHits),
            Codec.intRange(1, 1200).optionalFieldOf("melee_window_ticks", 60).forGetter(MobGuard::meleeWindowTicks),
            Codec.floatRange(0F, 64F).optionalFieldOf("ranged_min_distance", 0F).forGetter(MobGuard::rangedMinDistance),
            Codec.floatRange(0.05F, 1F).optionalFieldOf("damage_taken", 0.3F).forGetter(MobGuard::damageTaken),
            Codec.floatRange(0.05F, 1F).optionalFieldOf("trigger_damage_taken", 0.5F)
                    .forGetter(MobGuard::triggerDamageTaken),
            Codec.BOOL.optionalFieldOf("knockback_immune", true).forGetter(MobGuard::knockbackImmune),
            Codec.intRange(0, 72000).optionalFieldOf("cooldown_ticks", 160).forGetter(MobGuard::cooldownTicks),
            SoundSpec.CODEC.optionalFieldOf("enter_sound").forGetter(MobGuard::enterSound),
            SoundSpec.CODEC.optionalFieldOf("hit_sound").forGetter(MobGuard::hitSound),
            Codec.STRING.optionalFieldOf("follow_up").forGetter(MobGuard::followUp)
    ).apply(instance, MobGuard::new));
}
