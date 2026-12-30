package com.oldstories.network;

import java.util.ArrayList;
import java.util.List;

import com.oldstories.OldStories;
import com.oldstories.player.ClassDefinition;
import com.oldstories.player.PlayerStats;
import com.oldstories.skill.Skill;
import com.oldstories.skill.SkillState;
import com.oldstories.skill.SkillTrees;

import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.network.FriendlyByteBuf;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.network.protocol.common.custom.CustomPacketPayload;
import net.minecraft.resources.ResourceLocation;

/**
 * Servidor → cliente: barra de skills (com o que a tela precisa de cada skill: nome, ícone, custo, recarga),
 * recargas restantes, conjuração e escudo. O cliente não lê os JSONs de skill: tudo vem daqui.
 * Os tempos vão como "ticks restantes"; o cliente conta para baixo sozinho até o próximo envio. {@code castFull} > 0: a
 * conjuração é de segurar e enche nesse tempo ({@code castTotal} é quando ela sai sozinha).
 *
 * <p>As listas têm um item por lugar da barra ({@link ClassDefinition#SKILL_PLACES}): as primeiras de cada tecla e depois as
 * segundas. {@code castingPlace}: o lugar da skill que está sendo conjurada (-1 = nenhum). {@code recast}: um bit por lugar;
 * usar aquela skill de novo estoura quem ela prendeu.
 */
public record SyncSkillStatePayload(List<Slot> slots, int[] cooldownRemaining, int[] charges,
                                    int globalCooldownRemaining, String castingName, int castTotal, int castRemaining,
                                    int castFull, float shield, float shieldMax, int castingPlace, int recast)
        implements CustomPacketPayload {

    /**
     * O que a barra mostra de uma skill. {@link #EMPTY} = slot vazio. {@code maxCharges} > 1: a skill guarda cargas
     * (o número aparece no ícone; {@code cooldownRemaining} é o tempo até a próxima carga). {@code fresh}: a tecla apertada não
     * repete o pedido e soltá-la avisa o servidor (skill de segurar, ou que estoura ao ser usada de novo). {@code exploits}: os
     * estados do alvo que ela aproveita ({@code skill.SkillTraits}); com um deles na mira, a tecla acende.
     */
    public record Slot(String name, ResourceLocation icon, float manaCost, float staminaCost, int cooldownTicks,
                       int maxCharges, boolean fresh, List<ResourceLocation> exploits) {
        public static final Slot EMPTY = new Slot("", BuiltInRegistries.ITEM.getDefaultKey(), 0, 0, 0, 1, false, List.of());

        public boolean isEmpty() {
            return name.isEmpty();
        }
    }

    public static final Type<SyncSkillStatePayload> TYPE =
            new Type<>(ResourceLocation.fromNamespaceAndPath(OldStories.MODID, "sync_skill_state"));
    public static final StreamCodec<FriendlyByteBuf, SyncSkillStatePayload> STREAM_CODEC =
            StreamCodec.ofMember(SyncSkillStatePayload::write, SyncSkillStatePayload::read);

    public static SyncSkillStatePayload from(PlayerStats stats, SkillState state, long now) {
        List<Slot> slots = new ArrayList<>();
        int[] cooldowns = new int[ClassDefinition.SKILL_PLACES];
        int[] charges = new int[ClassDefinition.SKILL_PLACES];
        int castingPlace = -1;
        int recast = 0;
        for (int i = 0; i < ClassDefinition.SKILL_PLACES; i++) {
            Skill skill = SkillTrees.skillInSlot(stats, i);
            if (skill == null) {
                slots.add(Slot.EMPTY);
                continue;
            }
            slots.add(new Slot(skill.definition().name(), BuiltInRegistries.ITEM.getKey(skill.definition().icon()),
                    skill.manaCost(), skill.definition().cost().stamina(), skill.cooldownTicks(), skill.charges(),
                    skill.definition().timeline().map(com.oldstories.spell.SkillTimeline.Spec::freshPress).orElse(false),
                    List.copyOf(skill.definition().traits().exploits().keySet())));
            cooldowns[i] = state.canRepeat(skill, now) || state.canRecast(skill) ? 0 : state.nextChargeIn(skill, now);     // sem cargas: o que falta da recarga
            charges[i] = state.charges(skill, now);
            if (state.isCasting() && state.castingSkill().id().equals(skill.id())) {
                castingPlace = i;
            }
            if (state.canRecast(skill)) {
                recast |= 1 << i;
            }
        }
        int gcd = (int) Math.max(0, state.globalCooldownUntil() - now);
        String casting = "";
        int castTotal = 0;
        int castRemaining = 0;
        if (state.isCasting()) {
            casting = state.castingSkill().definition().name();
            castTotal = (int) (state.castEnd() - state.castStart());
            castRemaining = (int) Math.max(0, state.castEnd() - now);
        }
        return new SyncSkillStatePayload(slots, cooldowns, charges, gcd, casting, castTotal, castRemaining,
                state.isCasting() ? state.chargeFull() : 0, state.shield(), state.shieldMax(), castingPlace, recast);
    }

    private void write(FriendlyByteBuf buf) {
        buf.writeVarInt(slots.size());
        for (Slot slot : slots) {
            buf.writeUtf(slot.name());
            buf.writeResourceLocation(slot.icon());
            buf.writeFloat(slot.manaCost());
            buf.writeFloat(slot.staminaCost());
            buf.writeVarInt(slot.cooldownTicks());
            buf.writeVarInt(slot.maxCharges());
            buf.writeBoolean(slot.fresh());
            buf.writeCollection(slot.exploits(), FriendlyByteBuf::writeResourceLocation);
        }
        buf.writeVarIntArray(cooldownRemaining);
        buf.writeVarIntArray(charges);
        buf.writeVarInt(globalCooldownRemaining);
        buf.writeUtf(castingName);
        buf.writeVarInt(castTotal);
        buf.writeVarInt(castRemaining);
        buf.writeVarInt(castFull);
        buf.writeFloat(shield);
        buf.writeFloat(shieldMax);
        buf.writeByte(castingPlace);
        buf.writeVarInt(recast);
    }

    private static SyncSkillStatePayload read(FriendlyByteBuf buf) {
        int size = Math.min(buf.readVarInt(), ClassDefinition.SKILL_PLACES);
        List<Slot> slots = new ArrayList<>(size);
        for (int i = 0; i < size; i++) {
            slots.add(new Slot(buf.readUtf(), buf.readResourceLocation(), buf.readFloat(), buf.readFloat(),
                    buf.readVarInt(), buf.readVarInt(), buf.readBoolean(),
                    buf.readList(FriendlyByteBuf::readResourceLocation)));
        }
        return new SyncSkillStatePayload(slots, buf.readVarIntArray(), buf.readVarIntArray(), buf.readVarInt(),
                buf.readUtf(), buf.readVarInt(), buf.readVarInt(), buf.readVarInt(), buf.readFloat(), buf.readFloat(),
                buf.readByte(), buf.readVarInt());
    }

    @Override
    public Type<? extends CustomPacketPayload> type() {
        return TYPE;
    }
}
