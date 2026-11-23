package com.oldstories.mob;

import java.util.List;
import java.util.Optional;

import com.mojang.serialization.Codec;
import com.mojang.serialization.MapCodec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import com.oldstories.mob.ability.MobAbilities;
import com.oldstories.mob.ability.MobAbility;

import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.item.Item;

/**
 * Definição de um mob, lida de data/&lt;namespace&gt;/oldstories/mob/&lt;id&gt;.json.
 * Recarregável com /reload.
 *
 * Os campos de ataque à distância e de recompensa são agrupados em {@link Ranged} e {@link Rewards}
 * só no código (o JSON continua "plano", com todos os campos no mesmo nível). Isso porque o
 * construtor de codecs do Minecraft aceita no máximo 16 campos por record.
 */
public record MobDefinition(
        String name,
        int level,
        MobBehavior behavior,
        ResourceLocation texture,
        float scale,
        Optional<Item> mainHand,
        float health,
        float damage,
        float defense,
        float speed,
        float followRange,
        Ranged ranged,
        Rewards rewards,
        List<MobAbility> abilities) {

    public static final Codec<MobDefinition> CODEC = RecordCodecBuilder.create(instance -> instance.group(
            Codec.STRING.fieldOf("name").forGetter(MobDefinition::name),
            Codec.INT.optionalFieldOf("level", 1).forGetter(MobDefinition::level),
            MobBehavior.CODEC.fieldOf("behavior").forGetter(MobDefinition::behavior),
            ResourceLocation.CODEC.fieldOf("texture").forGetter(MobDefinition::texture),
            Codec.FLOAT.optionalFieldOf("scale", 1.0F).forGetter(MobDefinition::scale),
            BuiltInRegistries.ITEM.byNameCodec().optionalFieldOf("main_hand").forGetter(MobDefinition::mainHand),
            Codec.FLOAT.fieldOf("health").forGetter(MobDefinition::health),
            Codec.FLOAT.fieldOf("damage").forGetter(MobDefinition::damage),
            Codec.FLOAT.optionalFieldOf("defense", 0F).forGetter(MobDefinition::defense),
            Codec.FLOAT.optionalFieldOf("speed", 0.25F).forGetter(MobDefinition::speed),
            Codec.FLOAT.optionalFieldOf("follow_range", 16F).forGetter(MobDefinition::followRange),
            Ranged.CODEC.forGetter(MobDefinition::ranged),
            Rewards.CODEC.forGetter(MobDefinition::rewards),
            MobAbilities.CODEC.listOf().optionalFieldOf("abilities", List.of()).forGetter(MobDefinition::abilities)
    ).apply(instance, MobDefinition::new));

    /** Campos do comportamento "ranged": "attack_interval_ticks" e "attack_range". */
    public record Ranged(int attackIntervalTicks, float attackRange) {
        public static final MapCodec<Ranged> CODEC = RecordCodecBuilder.mapCodec(instance -> instance.group(
                Codec.INT.optionalFieldOf("attack_interval_ticks", 40).forGetter(Ranged::attackIntervalTicks),
                Codec.FLOAT.optionalFieldOf("attack_range", 14F).forGetter(Ranged::attackRange)
        ).apply(instance, Ranged::new));
    }

    /** Recompensas: "xp", "coins_min", "coins_max" e "drops". */
    public record Rewards(int xp, int coinsMin, int coinsMax, List<Drop> drops) {
        public static final MapCodec<Rewards> CODEC = RecordCodecBuilder.mapCodec(instance -> instance.group(
                Codec.INT.optionalFieldOf("xp", 0).forGetter(Rewards::xp),
                Codec.INT.optionalFieldOf("coins_min", 0).forGetter(Rewards::coinsMin),
                Codec.INT.optionalFieldOf("coins_max", 0).forGetter(Rewards::coinsMax),
                Drop.CODEC.listOf().optionalFieldOf("drops", List.of()).forGetter(Rewards::drops)
        ).apply(instance, Rewards::new));
    }

    /** Um item que pode cair: chance de 0 a 1 e quantidade entre min e max. */
    public record Drop(Item item, float chance, int min, int max) {
        public static final Codec<Drop> CODEC = RecordCodecBuilder.create(instance -> instance.group(
                BuiltInRegistries.ITEM.byNameCodec().fieldOf("item").forGetter(Drop::item),
                Codec.floatRange(0F, 1F).optionalFieldOf("chance", 1F).forGetter(Drop::chance),
                Codec.INT.optionalFieldOf("min", 1).forGetter(Drop::min),
                Codec.INT.optionalFieldOf("max", 1).forGetter(Drop::max)
        ).apply(instance, Drop::new));
    }

    // Atalhos para não espalhar ".rewards()" e ".ranged()" pelo código.

    public int xp() {
        return rewards.xp();
    }

    public List<Drop> drops() {
        return rewards.drops();
    }

    public int attackIntervalTicks() {
        return ranged.attackIntervalTicks();
    }

    public float attackRange() {
        return ranged.attackRange();
    }
}
