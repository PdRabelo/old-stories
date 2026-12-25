package com.oldstories.network;

import com.oldstories.OldStories;
import com.oldstories.player.PlayerStats;
import com.oldstories.player.RpgAttribute;

import net.minecraft.network.FriendlyByteBuf;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.network.protocol.common.custom.CustomPacketPayload;
import net.minecraft.resources.ResourceLocation;

/** Servidor → cliente: o estado do personagem, para a HUD e as telas. */
public record SyncStatsPayload(int level, int xp, int xpToNextLevel, int unspentPoints, int[] attributes,
                               float mana, float maxMana, float stamina, float maxStamina, int coins,
                               String classId, java.util.Map<String, Float> stats)
        implements CustomPacketPayload {

    public static final Type<SyncStatsPayload> TYPE =
            new Type<>(ResourceLocation.fromNamespaceAndPath(OldStories.MODID, "sync_stats"));
    public static final StreamCodec<FriendlyByteBuf, SyncStatsPayload> STREAM_CODEC =
            StreamCodec.ofMember(SyncStatsPayload::write, SyncStatsPayload::read);

    public static SyncStatsPayload from(PlayerStats stats) {
        RpgAttribute[] all = RpgAttribute.values();
        int[] attributes = new int[all.length];
        for (int i = 0; i < all.length; i++) {
            attributes[i] = stats.getAttribute(all[i]);
        }
        return new SyncStatsPayload(stats.getLevel(), stats.getXp(), stats.getXpToNextLevel(),
                stats.getUnspentPoints(), attributes, stats.getMana(), stats.getMaxMana(),
                stats.getStamina(), stats.getMaxStamina(), stats.getCoins(), stats.getClassId().toString(),
                withPotion(stats.stats().values()));
    }

    /** Os números do personagem mais a regra da poção de cura, que a dica do item mostra (o cliente não lê datapack). */
    private static java.util.Map<String, Float> withPotion(java.util.Map<String, Float> values) {
        com.oldstories.player.CombatRules.Potion potion = com.oldstories.player.CombatRules.rules().potion();
        if (potion.healPercent().isEmpty()) {
            return values;
        }
        java.util.Map<String, Float> out = new java.util.HashMap<>(values);
        out.put("potion_heal_0", potion.percent(0));
        out.put("potion_heal_1", potion.percent(1));
        out.put("potion_seconds", potion.healTicks() / 20F);
        out.put("potion_cooldown", potion.cooldownTicks() / 20F);
        return out;
    }

    private void write(FriendlyByteBuf buf) {
        buf.writeVarInt(level);
        buf.writeVarInt(xp);
        buf.writeVarInt(xpToNextLevel);
        buf.writeVarInt(unspentPoints);
        buf.writeVarIntArray(attributes);
        buf.writeFloat(mana);
        buf.writeFloat(maxMana);
        buf.writeFloat(stamina);
        buf.writeFloat(maxStamina);
        buf.writeVarInt(coins);
        buf.writeUtf(classId);
        buf.writeVarInt(stats.size());
        stats.forEach((k, v) -> {
            buf.writeUtf(k);
            buf.writeFloat(v);
        });
    }

    private static SyncStatsPayload read(FriendlyByteBuf buf) {
        int level = buf.readVarInt(), xp = buf.readVarInt(), toNext = buf.readVarInt(), points = buf.readVarInt();
        int[] attributes = buf.readVarIntArray();
        float mana = buf.readFloat(), maxMana = buf.readFloat(), stamina = buf.readFloat(), maxStamina = buf.readFloat();
        int coins = buf.readVarInt();
        String classId = buf.readUtf();
        int n = buf.readVarInt();
        java.util.Map<String, Float> stats = new java.util.HashMap<>();
        for (int i = 0; i < n; i++) {
            stats.put(buf.readUtf(), buf.readFloat());
        }
        return new SyncStatsPayload(level, xp, toNext, points, attributes, mana, maxMana, stamina, maxStamina, coins,
                classId, stats);
    }

    public int attribute(RpgAttribute attribute) {
        int index = attribute.ordinal();
        return index < attributes.length ? attributes[index] : 0;
    }

    @Override
    public Type<? extends CustomPacketPayload> type() {
        return TYPE;
    }
}
