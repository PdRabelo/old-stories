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
 * Um feixe contínuo dentro de um ataque (campo "beam" do {@link MobAttack}).
 *
 * De "aim_tick" até "start_tick" um fio de mira segue o alvo e trava um pouco antes do início. De "start_tick" a
 * "end_tick" o feixe fica ligado e gira atrás do alvo a no máximo "turn_speed" graus por segundo: dá para correr
 * de lado (de perto) ou se esconder atrás de um bloco. O mob vira junto e não sai do lugar. A cada
 * "interval_ticks" quem está no feixe leva "damage" (multiplicador do dano do mob) e os "effects".
 */
public record MobBeam(int aimTick, int startTick, int endTick, Vec3 origin, List<Integer> color, float range,
                      float width, float turnSpeed, int intervalTicks, float damage, List<MobEffectInstance> effects,
                      Optional<SoundSpec> startSound, Optional<SoundSpec> loopSound, Optional<SoundSpec> endSound,
                      List<Burst> particles) {

    public static final Codec<MobBeam> CODEC = RecordCodecBuilder.create(instance -> instance.group(
            Codec.intRange(0, 400).optionalFieldOf("aim_tick", 0).forGetter(MobBeam::aimTick),
            Codec.intRange(0, 400).fieldOf("start_tick").forGetter(MobBeam::startTick),
            Codec.intRange(1, 400).fieldOf("end_tick").forGetter(MobBeam::endTick),
            Vec3.CODEC.fieldOf("origin").forGetter(MobBeam::origin),
            Codec.intRange(0, 255).listOf().fieldOf("color").forGetter(MobBeam::color),
            Codec.floatRange(1F, 64F).optionalFieldOf("range", 24F).forGetter(MobBeam::range),
            Codec.floatRange(0.05F, 3F).optionalFieldOf("width", 0.5F).forGetter(MobBeam::width),
            Codec.floatRange(0F, 360F).optionalFieldOf("turn_speed", 30F).forGetter(MobBeam::turnSpeed),
            Codec.intRange(1, 100).optionalFieldOf("interval_ticks", 10).forGetter(MobBeam::intervalTicks),
            Codec.floatRange(0F, 10F).optionalFieldOf("damage", 0.5F).forGetter(MobBeam::damage),
            MobEffectInstance.CODEC.listOf().optionalFieldOf("effects", List.of()).forGetter(MobBeam::effects),
            SoundSpec.CODEC.optionalFieldOf("start_sound").forGetter(MobBeam::startSound),
            SoundSpec.CODEC.optionalFieldOf("loop_sound").forGetter(MobBeam::loopSound),
            SoundSpec.CODEC.optionalFieldOf("end_sound").forGetter(MobBeam::endSound),
            Burst.CODEC.listOf().optionalFieldOf("particles", List.of()).forGetter(MobBeam::particles)
    ).apply(instance, MobBeam::new));

    public int rgb() {
        return rgb(color);
    }

    static int rgb(List<Integer> color) {
        if (color.size() < 3) {
            return 0xFFFFFF;
        }
        return (color.get(0) << 16) | (color.get(1) << 8) | color.get(2);
    }
}
