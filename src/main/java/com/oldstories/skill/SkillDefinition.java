package com.oldstories.skill;

import java.util.List;
import java.util.Optional;

import com.mojang.serialization.Codec;
import com.mojang.serialization.DataResult;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import com.oldstories.spell.SkillCost;
import com.oldstories.spell.SkillTimeline;
import com.oldstories.spell.TimelineEvent;

import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.world.item.Item;

/**
 * Uma skill, lida de data/&lt;namespace&gt;/oldstories/skill/&lt;id&gt;.json, no formato de linha do tempo (escrito pela
 * forja, art/forge/fx/skills/&lt;id&gt;.py):
 *   {
 *     "name": "Ira de Thor", "icon": "...", "cost": { "mana": 90 }, "cooldown_ticks": 200,
 *     "target": {...}, "telegraph": {...}, "phases": {...}, "events": [...]     (ver spell.SkillTimeline)
 *   }
 * O tempo de conjuração é o "phases.cast.ticks" (AGI encurta). O formato antigo de um efeito só ("effect") foi
 * apagado depois que a última skill migrou para a V2.
 */
public record SkillDefinition(String name, Item icon, SkillCost cost, int cooldownTicks, int castTicks,
                              Optional<SkillTimeline.Spec> timeline) {

    private static final Codec<SkillDefinition> RAW = RecordCodecBuilder.create(instance -> instance.group(
            Codec.STRING.fieldOf("name").forGetter(SkillDefinition::name),
            BuiltInRegistries.ITEM.byNameCodec().fieldOf("icon").forGetter(SkillDefinition::icon),
            Codec.floatRange(0, 100_000).optionalFieldOf("mana", 0F).forGetter(d -> d.cost.mana()),
            SkillCost.CODEC.optionalFieldOf("cost").forGetter(d -> Optional.of(d.cost)),
            Codec.intRange(0, 72_000).optionalFieldOf("cooldown_ticks", 0).forGetter(SkillDefinition::cooldownTicks),
            Codec.intRange(0, 1200).optionalFieldOf("cast_ticks", 0).forGetter(SkillDefinition::castTicks),
            SkillTimeline.Target.CODEC.optionalFieldOf("target").forGetter(d -> d.timeline.map(SkillTimeline.Spec::target)),
            SkillTimeline.Telegraph.CODEC.optionalFieldOf("telegraph")
                    .forGetter(d -> d.timeline.flatMap(SkillTimeline.Spec::telegraph)),
            SkillTimeline.Phases.CODEC.optionalFieldOf("phases").forGetter(d -> d.timeline.map(SkillTimeline.Spec::phases)),
            TimelineEvent.CODEC.listOf().optionalFieldOf("events", List.of())
                    .forGetter(d -> d.timeline.map(SkillTimeline.Spec::events).orElse(List.of()))
    ).apply(instance, SkillDefinition::create));

    public static final Codec<SkillDefinition> CODEC = RAW.validate(def -> def.timeline.isEmpty()
            ? DataResult.error(() -> "skill precisa de \"phases\" (linha do tempo V2)")
            : DataResult.success(def));

    private static SkillDefinition create(String name, Item icon, float mana, Optional<SkillCost> cost, int cooldown,
                                          int castTicks,
                                          Optional<SkillTimeline.Target> target,
                                          Optional<SkillTimeline.Telegraph> telegraph,
                                          Optional<SkillTimeline.Phases> phases, List<TimelineEvent> events) {
        SkillCost finalCost = cost.orElse(new SkillCost(mana, 0F));
        Optional<SkillTimeline.Spec> spec = phases.map(p -> new SkillTimeline.Spec(
                target.orElse(SkillTimeline.Target.SELF), telegraph, p, List.copyOf(events)));
        int cast = spec.map(s -> s.phases().cast().ticks()).orElse(castTicks);
        return new SkillDefinition(name, icon, finalCost, cooldown, cast, spec);
    }

    /** Mana do custo (a barra de skills mostra só isto). */
    public float mana() {
        return cost.mana();
    }
}
