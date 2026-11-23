package com.oldstories.skill;

import com.mojang.serialization.Codec;
import com.mojang.serialization.codecs.RecordCodecBuilder;

import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.world.item.Item;

/**
 * Uma skill, lida de data/&lt;namespace&gt;/oldstories/skill/&lt;id&gt;.json.
 *
 *   {
 *     "name": "Jato d'Água",
 *     "icon": "minecraft:heart_of_the_sea",        (ícone provisório: um item)
 *     "mana": 8,
 *     "cooldown_ticks": 60,                         (opcional; 20 ticks = 1 s)
 *     "cast_ticks": 0,                              (opcional; 0 = instantânea; AGI encurta)
 *     "effect": { "type": "projectile", ... }       (ver SkillEffects)
 *   }
 */
public record SkillDefinition(String name, Item icon, float mana, int cooldownTicks, int castTicks,
                              SkillEffect effect) {

    public static final Codec<SkillDefinition> CODEC = RecordCodecBuilder.create(instance -> instance.group(
            Codec.STRING.fieldOf("name").forGetter(SkillDefinition::name),
            BuiltInRegistries.ITEM.byNameCodec().fieldOf("icon").forGetter(SkillDefinition::icon),
            Codec.floatRange(0, 100_000).optionalFieldOf("mana", 0F).forGetter(SkillDefinition::mana),
            Codec.intRange(0, 72_000).optionalFieldOf("cooldown_ticks", 0).forGetter(SkillDefinition::cooldownTicks),
            Codec.intRange(0, 1200).optionalFieldOf("cast_ticks", 0).forGetter(SkillDefinition::castTicks),
            SkillEffects.CODEC.fieldOf("effect").forGetter(SkillDefinition::effect)
    ).apply(instance, SkillDefinition::new));
}
