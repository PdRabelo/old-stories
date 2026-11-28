package com.oldstories.spell;

import com.mojang.serialization.Codec;
import com.mojang.serialization.MapCodec;
import com.mojang.serialization.codecs.RecordCodecBuilder;

/**
 * Um evento da linha do tempo: quando (fase e tick) e o quê ({@link SpellAction}, escolhida pelo "type").
 *
 * <pre>
 * { "tick": 0, "phase": "active", "type": "fx", ... }                     uma vez, no tick 0 da fase ativa
 * { "every": 4, "phase": "active", "type": "damage", ... }                ticks 0, 4, 8... da fase
 * { "every": 4, "tick": 10, "until": 60, "phase": "active", ... }         ticks 10, 14 ... 58
 * </pre>
 * Os ticks contam do começo da fase. Na conjuração (fase "cast") os eventos tocam enquanto ela durar (o tempo de
 * conjuração muda com a AGI; o que passar do fim não toca).
 */
public record TimelineEvent(SpellPhase phase, int tick, int every, int until, SpellAction action) {

    public static final Codec<TimelineEvent> CODEC = RecordCodecBuilder.create(instance -> instance.group(
            SpellPhase.CODEC.optionalFieldOf("phase", SpellPhase.ACTIVE).forGetter(TimelineEvent::phase),
            Codec.intRange(0, 72_000).optionalFieldOf("tick", 0).forGetter(TimelineEvent::tick),
            Codec.intRange(0, 72_000).optionalFieldOf("every", 0).forGetter(TimelineEvent::every),
            Codec.intRange(-1, 72_000).optionalFieldOf("until", -1).forGetter(TimelineEvent::until),
            MapCodec.assumeMapUnsafe(SpellActions.CODEC).forGetter(TimelineEvent::action)
    ).apply(instance, TimelineEvent::new));

    /** O evento toca neste tick desta fase? */
    public boolean fires(SpellPhase now, int phaseTick) {
        if (now != phase || phaseTick < tick) {
            return false;
        }
        if (every <= 0) {
            return phaseTick == tick;
        }
        return (until < 0 || phaseTick <= until) && (phaseTick - tick) % every == 0;
    }
}
