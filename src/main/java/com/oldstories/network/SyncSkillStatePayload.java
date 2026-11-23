package com.oldstories.network;

import java.util.ArrayList;
import java.util.List;

import com.oldstories.OldStories;
import com.oldstories.player.PlayerClass;
import com.oldstories.skill.Skill;
import com.oldstories.skill.SkillState;
import com.oldstories.skill.Skills;

import net.minecraft.network.FriendlyByteBuf;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.network.protocol.common.custom.CustomPacketPayload;
import net.minecraft.resources.ResourceLocation;

/**
 * Servidor → cliente: barra de skills, recargas restantes, conjuração e escudo.
 * Os tempos vão como "ticks restantes"; o cliente conta para baixo sozinho até o próximo envio.
 */
public record SyncSkillStatePayload(List<String> slots, int[] cooldownRemaining, int globalCooldownRemaining,
                                    String castingSkill, int castTotal, int castRemaining,
                                    float shield, float shieldMax) implements CustomPacketPayload {

    public static final Type<SyncSkillStatePayload> TYPE =
            new Type<>(ResourceLocation.fromNamespaceAndPath(OldStories.MODID, "sync_skill_state"));
    public static final StreamCodec<FriendlyByteBuf, SyncSkillStatePayload> STREAM_CODEC =
            StreamCodec.ofMember(SyncSkillStatePayload::write, SyncSkillStatePayload::read);

    public static SyncSkillStatePayload from(PlayerClass playerClass, SkillState state, long now) {
        List<String> slots = new ArrayList<>();
        int[] cooldowns = new int[PlayerClass.SKILL_BAR_SIZE];
        for (int i = 0; i < PlayerClass.SKILL_BAR_SIZE; i++) {
            String id = playerClass.skillInSlot(i);
            slots.add(id == null ? "" : id);
            Skill skill = Skills.get(id);
            cooldowns[i] = skill == null ? 0 : (int) Math.max(0, state.cooldownUntil(skill) - now);
        }
        int gcd = (int) Math.max(0, state.globalCooldownUntil() - now);
        String casting = "";
        int castTotal = 0;
        int castRemaining = 0;
        if (state.isCasting()) {
            casting = state.castingSkill().id();
            castTotal = (int) (state.castEnd() - state.castStart());
            castRemaining = (int) Math.max(0, state.castEnd() - now);
        }
        return new SyncSkillStatePayload(slots, cooldowns, gcd, casting, castTotal, castRemaining,
                state.shield(), state.shieldMax());
    }

    private void write(FriendlyByteBuf buf) {
        buf.writeVarInt(slots.size());
        for (String slot : slots) {
            buf.writeUtf(slot);
        }
        buf.writeVarIntArray(cooldownRemaining);
        buf.writeVarInt(globalCooldownRemaining);
        buf.writeUtf(castingSkill);
        buf.writeVarInt(castTotal);
        buf.writeVarInt(castRemaining);
        buf.writeFloat(shield);
        buf.writeFloat(shieldMax);
    }

    private static SyncSkillStatePayload read(FriendlyByteBuf buf) {
        int size = Math.min(buf.readVarInt(), PlayerClass.SKILL_BAR_SIZE);
        List<String> slots = new ArrayList<>(size);
        for (int i = 0; i < size; i++) {
            slots.add(buf.readUtf());
        }
        return new SyncSkillStatePayload(slots, buf.readVarIntArray(), buf.readVarInt(), buf.readUtf(),
                buf.readVarInt(), buf.readVarInt(), buf.readFloat(), buf.readFloat());
    }

    @Override
    public Type<? extends CustomPacketPayload> type() {
        return TYPE;
    }
}
