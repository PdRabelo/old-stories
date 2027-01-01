package com.oldstories.smithing;

import java.util.Map;
import java.util.UUID;
import java.util.concurrent.ConcurrentHashMap;

import com.oldstories.network.EndSmithingPayload;

import net.minecraft.core.BlockPos;
import net.minecraft.resources.ResourceKey;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.level.Level;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.neoforge.event.entity.living.LivingDeathEvent;
import net.neoforged.neoforge.event.entity.player.PlayerEvent;
import net.neoforged.neoforge.event.server.ServerStoppingEvent;
import net.neoforged.neoforge.event.tick.PlayerTickEvent;
import net.neoforged.neoforge.network.PacketDistributor;

/**
 * Os mini-jogos em andamento, um por jogador (docs/OFICIOS_FERRARIA.md 8.2, 8.4 e 8.5): a passada na bigorna
 * ({@link Forging}), o mergulho no barril ({@link Quenching}) e a amolação ({@link Sharpening}). O cliente joga e manda
 * o resultado; o servidor guarda o começo, confere o bloco e a peça, e fecha sozinho o que o cliente não fechou.
 */
public final class SmithingSessions {
    private SmithingSessions() {}

    /** Um mini-jogo aberto: onde, desde quando e o que fazer a cada tick e ao acabar. */
    public abstract static class Session {
        public final ResourceKey<Level> dimension;
        public final BlockPos pos;
        public final long start;

        protected Session(ServerPlayer player, BlockPos pos) {
            this.dimension = player.level().dimension();
            this.pos = pos.immutable();
            this.start = player.level().getGameTime();
        }

        public long elapsed(ServerPlayer player) {
            return player.level().getGameTime() - start;
        }

        /** Um tick do servidor; devolve false para fechar a sessão. */
        protected abstract boolean tick(ServerPlayer player);

        /** A sessão foi fechada sem o resultado do cliente (saiu, morreu, passou do tempo). */
        protected void abandon(ServerPlayer player) {}
    }

    private static final Map<UUID, Session> SESSIONS = new ConcurrentHashMap<>();

    public static Session get(ServerPlayer player) {
        return SESSIONS.get(player.getUUID());
    }

    public static boolean busy(ServerPlayer player) {
        return SESSIONS.containsKey(player.getUUID());
    }

    /** Alguém está batendo na peça deste bloco. */
    public static boolean working(Level level, BlockPos pos) {
        return SESSIONS.values().stream().anyMatch(s -> s.pos.equals(pos) && s.dimension.equals(level.dimension()));
    }

    public static void open(ServerPlayer player, Session session) {
        Session old = SESSIONS.put(player.getUUID(), session);
        if (old != null) {
            old.abandon(player);
        }
    }

    /** Fecha o mini-jogo (o resultado já foi aplicado) e avisa o cliente. */
    public static void close(ServerPlayer player) {
        if (SESSIONS.remove(player.getUUID()) != null) {
            PacketDistributor.sendToPlayer(player, EndSmithingPayload.INSTANCE);
        }
    }

    static void abandon(ServerPlayer player) {
        Session session = SESSIONS.remove(player.getUUID());
        if (session != null) {
            session.abandon(player);
            PacketDistributor.sendToPlayer(player, EndSmithingPayload.INSTANCE);
        }
    }

    @SubscribeEvent
    public static void onPlayerTick(PlayerTickEvent.Post event) {
        if (!(event.getEntity() instanceof ServerPlayer player)) {
            return;
        }
        Session session = SESSIONS.get(player.getUUID());
        if (session == null) {
            return;
        }
        if (!player.level().dimension().equals(session.dimension)
                || player.distanceToSqr(session.pos.getX() + 0.5, session.pos.getY() + 0.5, session.pos.getZ() + 0.5)
                > 36.0) {
            abandon(player);
            return;
        }
        if (!session.tick(player) && SESSIONS.get(player.getUUID()) == session) {
            close(player);
        }
    }

    @SubscribeEvent
    public static void onLogout(PlayerEvent.PlayerLoggedOutEvent event) {
        if (event.getEntity() instanceof ServerPlayer player) {
            abandon(player);
        }
    }

    @SubscribeEvent
    public static void onDeath(LivingDeathEvent event) {
        if (event.getEntity() instanceof ServerPlayer player) {
            abandon(player);
        }
    }

    @SubscribeEvent
    public static void onServerStopping(ServerStoppingEvent event) {
        SESSIONS.clear();
    }
}
