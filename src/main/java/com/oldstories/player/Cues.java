package com.oldstories.player;

import java.util.Optional;

import org.jetbrains.annotations.Nullable;

import com.oldstories.network.CuePayload;

import net.minecraft.core.BlockPos;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.neoforged.neoforge.network.PacketDistributor;

/**
 * O que o clique responde, sem frase (CLAUDE.md, "Telas do jogo"): o que faltava treme em vermelho no bloco clicado, e o que
 * ficou pronto aparece com a barra da nota. O texto, quando há, é só nome ou número.
 */
public final class Cues {
    private Cues() {}

    /** Não dá: {@code shown} é o que faltava, ou o que não cabe ali. */
    public static void refuse(ServerPlayer player, @Nullable BlockPos at, ItemStack shown) {
        refuse(player, at, shown, Component.empty());
    }

    public static void refuse(ServerPlayer player, @Nullable BlockPos at, Item shown) {
        refuse(player, at, new ItemStack(shown), Component.empty());
    }

    /** {@code shown} vazio: um cadeado (o lugar é de outra pessoa). */
    public static void refuse(ServerPlayer player, @Nullable BlockPos at, ItemStack shown, Component label) {
        player.playNotifySound(SoundEvents.CHAIN_HIT, SoundSource.PLAYERS, 0.5F, 0.6F);
        send(player, new CuePayload(false, Optional.ofNullable(at), one(shown), -1F, label));
    }

    /** Ficou pronto; {@code score} de 0 a 1, ou negativa quando não há nota. */
    public static void done(ServerPlayer player, ItemStack shown, float score, Component label) {
        send(player, new CuePayload(true, Optional.empty(), one(shown), score, label));
    }

    private static ItemStack one(ItemStack stack) {
        return stack.isEmpty() ? ItemStack.EMPTY : stack.copyWithCount(1);
    }

    private static void send(ServerPlayer player, CuePayload payload) {
        PacketDistributor.sendToPlayer(player, payload);
    }
}
