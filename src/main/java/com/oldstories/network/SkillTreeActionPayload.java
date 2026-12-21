package com.oldstories.network;

import java.util.Optional;

import com.oldstories.OldStories;
import com.oldstories.player.ClassDefinition;

import io.netty.handler.codec.DecoderException;
import net.minecraft.network.FriendlyByteBuf;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.network.protocol.common.custom.CustomPacketPayload;
import net.minecraft.resources.ResourceLocation;

/**
 * Cliente → servidor: o que a tela da árvore pede (docs/CLASSES_MAGO.md seção 8). O servidor confere tudo
 * ({@code SkillTrees.learn}, {@code SkillTrees.setBarSlot}) e responde com a árvore nova.
 * <ul>
 * <li>{@link Action#LEARN}: gastar um ponto em {@code skill}.
 * <li>{@link Action#SET_BAR}: pôr {@code skill} no {@code slot} da barra (vazio = tirar).
 * <li>{@link Action#REQUEST}: a tela abriu; mande a árvore de agora (uma flag de quest pode ter destrancado um nó).
 * </ul>
 */
public record SkillTreeActionPayload(Action action, Optional<ResourceLocation> skill, int slot)
        implements CustomPacketPayload {

    public enum Action { LEARN, SET_BAR, REQUEST }

    public static final SkillTreeActionPayload REQUEST = new SkillTreeActionPayload(Action.REQUEST, Optional.empty(), 0);

    public static SkillTreeActionPayload learn(ResourceLocation skill) {
        return new SkillTreeActionPayload(Action.LEARN, Optional.of(skill), 0);
    }

    public static SkillTreeActionPayload setBar(int slot, ResourceLocation skillOrNull) {
        return new SkillTreeActionPayload(Action.SET_BAR, Optional.ofNullable(skillOrNull), slot);
    }

    public static final Type<SkillTreeActionPayload> TYPE =
            new Type<>(ResourceLocation.fromNamespaceAndPath(OldStories.MODID, "skill_tree_action"));
    public static final StreamCodec<FriendlyByteBuf, SkillTreeActionPayload> STREAM_CODEC =
            StreamCodec.ofMember(SkillTreeActionPayload::write, SkillTreeActionPayload::read);

    private void write(FriendlyByteBuf buf) {
        buf.writeEnum(action);
        buf.writeUtf(skill.map(ResourceLocation::toString).orElse(""));
        buf.writeVarInt(slot);
    }

    private static SkillTreeActionPayload read(FriendlyByteBuf buf) {
        Action action = buf.readEnum(Action.class);
        String id = buf.readUtf();
        int slot = buf.readVarInt();
        if (slot < 0 || slot >= ClassDefinition.SKILL_BAR_SIZE) {
            throw new DecoderException("Slot de skill inválido");
        }
        Optional<ResourceLocation> skill = id.isEmpty() ? Optional.empty() : Optional.ofNullable(ResourceLocation.tryParse(id));
        if (!id.isEmpty() && skill.isEmpty()) {
            throw new DecoderException("Id de skill inválido: " + id);
        }
        return new SkillTreeActionPayload(action, skill, slot);
    }

    @Override
    public Type<? extends CustomPacketPayload> type() {
        return TYPE;
    }
}
