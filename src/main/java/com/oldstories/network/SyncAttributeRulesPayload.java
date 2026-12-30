package com.oldstories.network;

import java.util.HashMap;
import java.util.Map;

import com.mojang.serialization.Codec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import com.oldstories.OldStories;
import com.oldstories.player.CombatRules;
import com.oldstories.player.RpgAttribute;

import net.minecraft.network.FriendlyByteBuf;
import net.minecraft.network.codec.ByteBufCodecs;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.network.protocol.common.custom.CustomPacketPayload;
import net.minecraft.resources.ResourceLocation;

/**
 * Servidor → cliente: o que cada ponto de atributo soma e os tetos ({@link CombatRules}), ao entrar e a cada /reload. A página
 * dos atributos mostra com isto o antes e o depois de gastar um ponto.
 */
public record SyncAttributeRulesPayload(Map<String, Map<String, Float>> perPoint, Map<String, Float> caps)
        implements CustomPacketPayload {
    public static final SyncAttributeRulesPayload EMPTY = new SyncAttributeRulesPayload(Map.of(), Map.of());

    public static final Type<SyncAttributeRulesPayload> TYPE =
            new Type<>(ResourceLocation.fromNamespaceAndPath(OldStories.MODID, "sync_attribute_rules"));

    private static final Codec<Map<String, Float>> NUMBERS = Codec.unboundedMap(Codec.STRING, Codec.FLOAT);
    private static final Codec<SyncAttributeRulesPayload> CODEC = RecordCodecBuilder.create(i -> i.group(
            Codec.unboundedMap(Codec.STRING, NUMBERS).fieldOf("per_point").forGetter(SyncAttributeRulesPayload::perPoint),
            NUMBERS.fieldOf("caps").forGetter(SyncAttributeRulesPayload::caps)
    ).apply(i, SyncAttributeRulesPayload::new));
    public static final StreamCodec<FriendlyByteBuf, SyncAttributeRulesPayload> STREAM_CODEC =
            ByteBufCodecs.fromCodec(CODEC).cast();

    public static SyncAttributeRulesPayload current() {
        Map<String, Map<String, Float>> perPoint = new HashMap<>();
        for (RpgAttribute attribute : RpgAttribute.values()) {
            CombatRules.AttributeRule rule = CombatRules.attribute(attribute);
            if (rule != null) {
                perPoint.put(attribute.id(), rule.perPoint());
            }
        }
        return new SyncAttributeRulesPayload(perPoint, CombatRules.rules().caps());
    }

    @Override
    public Type<? extends CustomPacketPayload> type() {
        return TYPE;
    }
}
