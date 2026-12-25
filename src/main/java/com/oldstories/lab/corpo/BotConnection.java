package com.oldstories.lab.corpo;

import java.util.ArrayList;
import java.util.List;
import java.util.Set;

import javax.annotation.Nullable;

import com.oldstories.network.DashPayload;
import com.oldstories.network.DashStopPayload;
import com.oldstories.network.LeapPayload;
import com.oldstories.network.LeyLinePayload;
import com.oldstories.network.SkillAnimPayload;
import com.oldstories.network.SyncStatsPayload;
import com.oldstories.network.WindupPayload;

import net.minecraft.network.Connection;
import net.minecraft.network.PacketSendListener;
import net.minecraft.network.protocol.BundlePacket;
import net.minecraft.network.protocol.Packet;
import net.minecraft.network.protocol.PacketFlow;
import net.minecraft.network.protocol.common.ClientboundCustomPayloadPacket;
import net.minecraft.network.protocol.common.ClientboundKeepAlivePacket;
import net.minecraft.network.protocol.common.custom.CustomPacketPayload;
import net.minecraft.network.protocol.game.ClientboundExplodePacket;
import net.minecraft.network.protocol.game.ClientboundPlayerPositionPacket;
import net.minecraft.network.protocol.game.ClientboundSetEntityMotionPacket;
import net.minecraft.network.protocol.game.ClientboundUpdateAttributesPacket;

/**
 * A conexão falsa do jogador do laboratório (docs/LAB_COMBATE.md 4.2). Fica sobre um {@code EmbeddedChannel} (o
 * mesmo arranjo do GameTest), e nenhum {@code ServerConnectionListener} a tica: o tick de rede do jogador falso é
 * chamado pelo laboratório, na mesma fase do jogo real.
 *
 * <p>Os pacotes que o servidor manda ao "cliente" não vão para rede nenhuma: os que mexem no corpo do cliente
 * (velocidade, teleporte, explosão, atributos), o keep-alive e a sincronia de stats ficam na caixa de entrada, para o
 * {@link BotPlayer} tratar no tick de cliente dele, como o cliente real trataria. O resto é descartado.
 */
public final class BotConnection extends Connection {
    private final List<Packet<?>> inbox = new ArrayList<>();
    private int sent;

    public BotConnection() {
        super(PacketFlow.SERVERBOUND);
    }

    @Override
    public void send(Packet<?> packet, @Nullable PacketSendListener listener, boolean flush) {
        if (packet instanceof BundlePacket<?> bundle) {
            for (Packet<?> sub : bundle.subPackets()) {
                keep(sub);
            }
        } else {
            keep(packet);
        }
        sent++;
        if (listener != null) {
            listener.onSuccess();
        }
    }

    /** Os avisos do mod que mudam o corpo do jogador: a skill de corpo é movida pelo cliente, e o bot é o cliente. */
    private static final Set<CustomPacketPayload.Type<?>> MOVES = Set.of(SyncStatsPayload.TYPE, DashPayload.TYPE,
            DashStopPayload.TYPE, WindupPayload.TYPE, SkillAnimPayload.TYPE, LeapPayload.TYPE, LeyLinePayload.TYPE);

    private void keep(Packet<?> packet) {
        if (packet instanceof ClientboundSetEntityMotionPacket
                || packet instanceof ClientboundPlayerPositionPacket
                || packet instanceof ClientboundExplodePacket
                || packet instanceof ClientboundKeepAlivePacket
                || packet instanceof ClientboundUpdateAttributesPacket
                || packet instanceof ClientboundCustomPayloadPacket custom && MOVES.contains(custom.payload().type())) {
            inbox.add(packet);
        }
    }

    /** Tira da caixa de entrada tudo o que chegou até agora, na ordem. */
    public List<Packet<?>> drain() {
        List<Packet<?>> out = new ArrayList<>(inbox);
        inbox.clear();
        return out;
    }

    /** Quantos pacotes o servidor mandou (para medir o custo do bot). */
    public int sentCount() {
        return sent;
    }
}
