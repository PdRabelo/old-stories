package com.oldstories.mob;

import java.util.List;
import java.util.Optional;

import com.mojang.serialization.Codec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import com.oldstories.mob.fx.Burst;
import com.oldstories.mob.fx.SoundSpec;

import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.phys.Vec3;

/**
 * Um raio disparado dentro de um ataque (campo "rays" do {@link MobAttack}), com linha de mira que avisa.
 *
 * Linha do tempo (ticks do ataque): em "aim_tick" toca "aim_sound" e um fio fraco sai de "origin" e segue o alvo;
 * em "lock_tick" a mira TRAVA no ponto onde o alvo está (o fio clareia, toca "lock_sound"); em "tick" o raio sai
 * pela linha travada. Quem se mexe entre a trava e o disparo escapa. Bloco corta o raio.
 *
 * - origin: ponto de saída relativo aos pés do mob, em blocos [lado direito, cima, frente]; gira com o mob.
 * - color: [r, g, b] de 0 a 255, da linha e do raio.
 * - width: espessura do raio em blocos (também vale como folga do acerto).
 * - damage: multiplicador do dano do mob.
 * - knockback / lift: empurrão na direção do raio e para cima.
 * - lead: quanto a mira se adianta ao passo do alvo (0 = nele; 1 = onde ele vai estar no disparo). O fio mostra: ele
 *   corre na frente de quem anda em linha, e quem escapa é quem muda o passo na trava, não quem só anda de lado.
 * - particles: saem no ponto onde o raio termina.
 */
public record MobRay(int aimTick, int lockTick, int tick, Vec3 origin, List<Integer> color, float range, float width,
                     float damage, float knockback, float lift, List<MobEffectInstance> effects,
                     Optional<SoundSpec> aimSound, Optional<SoundSpec> lockSound, Optional<SoundSpec> fireSound,
                     List<Burst> particles, float lead) {

    public static final Codec<MobRay> CODEC = RecordCodecBuilder.create(instance -> instance.group(
            Codec.intRange(0, 400).optionalFieldOf("aim_tick", 0).forGetter(MobRay::aimTick),
            Codec.intRange(0, 400).fieldOf("lock_tick").forGetter(MobRay::lockTick),
            Codec.intRange(0, 400).fieldOf("tick").forGetter(MobRay::tick),
            Vec3.CODEC.fieldOf("origin").forGetter(MobRay::origin),
            Codec.intRange(0, 255).listOf().fieldOf("color").forGetter(MobRay::color),
            Codec.floatRange(1F, 64F).optionalFieldOf("range", 20F).forGetter(MobRay::range),
            Codec.floatRange(0.02F, 2F).optionalFieldOf("width", 0.14F).forGetter(MobRay::width),
            Codec.floatRange(0F, 10F).optionalFieldOf("damage", 1F).forGetter(MobRay::damage),
            Codec.floatRange(0F, 5F).optionalFieldOf("knockback", 0F).forGetter(MobRay::knockback),
            Codec.floatRange(0F, 3F).optionalFieldOf("lift", 0F).forGetter(MobRay::lift),
            MobEffectInstance.CODEC.listOf().optionalFieldOf("effects", List.of()).forGetter(MobRay::effects),
            SoundSpec.CODEC.optionalFieldOf("aim_sound").forGetter(MobRay::aimSound),
            SoundSpec.CODEC.optionalFieldOf("lock_sound").forGetter(MobRay::lockSound),
            SoundSpec.CODEC.optionalFieldOf("fire_sound").forGetter(MobRay::fireSound),
            Burst.CODEC.listOf().optionalFieldOf("particles", List.of()).forGetter(MobRay::particles),
            Codec.floatRange(0F, 1.5F).optionalFieldOf("lead", 0F).forGetter(MobRay::lead)
    ).apply(instance, MobRay::new));

    public int rgb() {
        return MobBeam.rgb(color);
    }
}
