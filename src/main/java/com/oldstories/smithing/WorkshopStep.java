package com.oldstories.smithing;

import java.util.List;
import java.util.Optional;

import net.minecraft.core.BlockPos;
import net.minecraft.network.RegistryFriendlyByteBuf;
import net.minecraft.network.codec.ByteBufCodecs;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.world.item.ItemStack;

/**
 * O próximo passo da peça, em dados: a HUD o desenha em cima do bloco onde é o próximo clique, sem frase
 * (docs/OFICIOS_FERRARIA.md 6.5). {@link WorkshopSteps} o calcula no servidor.
 *
 * @param gesture o que se faz ali: é o movimento do desenho
 * @param at      o bloco do clique; vazio sem passo nenhum
 * @param tools   o que se leva ao clique; mais de um: qualquer um serve, e o desenho alterna
 * @param needs   os ingredientes do lugar, com quantos já entraram
 * @param piece   a peça de que a temperatura conta; vazia: conta a do fogo (bombear)
 * @param from    a faixa boa de temperatura deste passo, de 0 a 100
 * @param to      o fim da faixa; 0: a temperatura não importa aqui
 * @param goal    o que a peça vai ser, ou vazio
 * @param form    quanto da forma já saiu, de 0 a 1
 * @param sneak   o clique é agachado
 * @param denied  não dá para seguir: {@code tools} é o que falta
 * @param level   o nível de ofício que falta, ou 0
 */
public record WorkshopStep(Gesture gesture, Optional<BlockPos> at, List<ItemStack> tools, List<Need> needs,
                           ItemStack piece, float from, float to, ItemStack goal, float form, boolean sneak, boolean denied,
                           int level) {

    /** O movimento: pôr, pegar com a tenaz, bater, bombear, mergulhar, amolar, despejar, esperar. */
    public enum Gesture { PUT, TAKE, STRIKE, PUMP, DIP, GRIND, POUR, WAIT }

    public record Need(ItemStack item, int have, int count) {
        static final StreamCodec<RegistryFriendlyByteBuf, Need> STREAM_CODEC = StreamCodec.composite(
                ItemStack.OPTIONAL_STREAM_CODEC, Need::item, ByteBufCodecs.VAR_INT, Need::have, ByteBufCodecs.VAR_INT, Need::count,
                Need::new);
    }

    public static final WorkshopStep NONE = new WorkshopStep(Gesture.WAIT, Optional.empty(), List.of(), List.of(), ItemStack.EMPTY,
            0F, 0F, ItemStack.EMPTY, 0F, false, false, 0);

    public static WorkshopStep of(Gesture gesture, BlockPos at, ItemStack... tools) {
        return new WorkshopStep(gesture, Optional.of(at), List.of(tools), List.of(), ItemStack.EMPTY, 0F, 0F, ItemStack.EMPTY, 0F,
                false, false, 0);
    }

    public WorkshopStep needing(List<Need> all) {
        return new WorkshopStep(gesture, at, tools, all, piece, from, to, goal, form, sneak, denied, level);
    }

    public WorkshopStep heat(ItemStack of, float min, float max) {
        return new WorkshopStep(gesture, at, tools, needs, of, min, max, goal, form, sneak, denied, level);
    }

    public WorkshopStep towards(ItemStack result, float part) {
        return new WorkshopStep(gesture, at, tools, needs, piece, from, to, result, part, sneak, denied, level);
    }

    public WorkshopStep crouched() {
        return new WorkshopStep(gesture, at, tools, needs, piece, from, to, goal, form, true, denied, level);
    }

    public WorkshopStep blocked(int byLevel) {
        return new WorkshopStep(gesture, at, tools, needs, piece, from, to, goal, form, sneak, true, byLevel);
    }

    private static final StreamCodec<RegistryFriendlyByteBuf, List<ItemStack>> STACKS =
            ItemStack.OPTIONAL_STREAM_CODEC.apply(ByteBufCodecs.list());
    private static final StreamCodec<RegistryFriendlyByteBuf, List<Need>> NEEDS = Need.STREAM_CODEC.apply(ByteBufCodecs.list());

    public static final StreamCodec<RegistryFriendlyByteBuf, WorkshopStep> STREAM_CODEC =
            StreamCodec.ofMember(WorkshopStep::write, WorkshopStep::read);

    private void write(RegistryFriendlyByteBuf buf) {
        buf.writeEnum(gesture);
        buf.writeOptional(at, (b, p) -> b.writeBlockPos(p));
        STACKS.encode(buf, tools);
        NEEDS.encode(buf, needs);
        ItemStack.OPTIONAL_STREAM_CODEC.encode(buf, piece);
        buf.writeFloat(from);
        buf.writeFloat(to);
        ItemStack.OPTIONAL_STREAM_CODEC.encode(buf, goal);
        buf.writeFloat(form);
        buf.writeBoolean(sneak);
        buf.writeBoolean(denied);
        buf.writeVarInt(level);
    }

    private static WorkshopStep read(RegistryFriendlyByteBuf buf) {
        return new WorkshopStep(buf.readEnum(Gesture.class), buf.readOptional(b -> b.readBlockPos()), STACKS.decode(buf),
                NEEDS.decode(buf), ItemStack.OPTIONAL_STREAM_CODEC.decode(buf), buf.readFloat(), buf.readFloat(),
                ItemStack.OPTIONAL_STREAM_CODEC.decode(buf), buf.readFloat(), buf.readBoolean(), buf.readBoolean(), buf.readVarInt());
    }
}
