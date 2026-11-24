package com.oldstories.zone;

import java.util.HashMap;
import java.util.Map;
import java.util.UUID;

import net.minecraft.ChatFormatting;
import net.minecraft.core.Direction;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.decoration.ArmorStand;
import net.minecraft.world.entity.decoration.HangingEntity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.Level;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.neoforge.common.util.TriState;
import net.neoforged.neoforge.event.entity.player.AttackEntityEvent;
import net.neoforged.neoforge.event.entity.player.PlayerEvent;
import net.neoforged.neoforge.event.entity.player.PlayerInteractEvent;
import net.neoforged.neoforge.event.level.BlockEvent;
import net.neoforged.neoforge.event.level.ExplosionEvent;
import net.neoforged.neoforge.event.server.ServerStoppedEvent;
import net.neoforged.neoforge.event.tick.PlayerTickEvent;
import net.neoforged.neoforge.event.tick.ServerTickEvent;

/**
 * Regras das áreas protegidas (ver {@link ProtectedArea}). Lado do servidor.
 *
 * Dentro de uma área, quem não é GM no criativo não pode:
 *   quebrar ou colocar blocos, usar item em bloco (balde, isqueiro, enxada, pá, machado...),
 *   pisotear plantação, nem quebrar/girar molduras, quadros e suportes de armadura.
 * Explosões não destroem blocos dentro da área. Portas, baús, botões, NPCs e lojas continuam funcionando.
 * Ao entrar e sair de uma área, aparece o nome dela na barra de ação.
 */
public final class ProtectionEvents {
    private ProtectionEvents() {}

    private static final int AREA_CHECK_TICKS = 10;

    /** Área em que cada jogador estava na última checagem (para avisar ao entrar e sair). */
    private static final Map<UUID, String> CURRENT_AREA = new HashMap<>();

    @SubscribeEvent
    public static void onServerTick(ServerTickEvent.Post event) {
        ProtectedAreaManager.tick(event.getServer());
    }

    @SubscribeEvent
    public static void onServerStopped(ServerStoppedEvent event) {
        ProtectedAreaManager.clear();
        CURRENT_AREA.clear();
    }

    // --- Blocos ---

    @SubscribeEvent
    public static void onBreak(BlockEvent.BreakEvent event) {
        if (ProtectedAreaManager.isBlocked(event.getPlayer(), event.getPos())) {
            event.setCanceled(true);
            warn(event.getPlayer());
        }
    }

    @SubscribeEvent
    public static void onPlace(BlockEvent.EntityPlaceEvent event) {
        if (!(event.getLevel() instanceof Level level) || !ProtectedAreaManager.isProtected(level, event.getPos())) {
            return;
        }
        Entity entity = event.getEntity();
        // Jogadores comuns e entidades não-jogador (ex.: enderman) não colocam blocos aqui.
        if (!(entity instanceof Player player) || !ProtectedAreaManager.canBypass(player)) {
            event.setCanceled(true);
            if (entity instanceof Player player) {
                warn(player);
            }
        }
    }

    /** Usar item em bloco (balde, isqueiro, ferramentas que mudam o bloco). A interação com o bloco continua. */
    @SubscribeEvent
    public static void onRightClickBlock(PlayerInteractEvent.RightClickBlock event) {
        // Confere o bloco clicado e o vizinho onde algo seria colocado (ex.: água de balde na borda da área).
        Direction face = event.getFace() != null ? event.getFace() : Direction.UP;
        if (ProtectedAreaManager.isBlocked(event.getEntity(), event.getPos())
                || ProtectedAreaManager.isBlocked(event.getEntity(), event.getPos().relative(face))) {
            event.setUseItem(TriState.FALSE);
        }
    }

    @SubscribeEvent
    public static void onTrample(BlockEvent.FarmlandTrampleEvent event) {
        if (event.getLevel() instanceof Level level && ProtectedAreaManager.isProtected(level, event.getPos())) {
            event.setCanceled(true);
        }
    }

    @SubscribeEvent
    public static void onExplosion(ExplosionEvent.Detonate event) {
        Level level = event.getLevel();
        event.getAffectedBlocks().removeIf(pos -> ProtectedAreaManager.isProtected(level, pos));
    }

    // --- Decorações (molduras, quadros, suportes de armadura) ---

    @SubscribeEvent
    public static void onAttackEntity(AttackEntityEvent event) {
        Entity target = event.getTarget();
        if (isDecoration(target) && ProtectedAreaManager.isBlocked(event.getEntity(), target.blockPosition())) {
            event.setCanceled(true);
            warn(event.getEntity());
        }
    }

    @SubscribeEvent
    public static void onInteractEntity(PlayerInteractEvent.EntityInteract event) {
        Entity target = event.getTarget();
        if (isDecoration(target) && ProtectedAreaManager.isBlocked(event.getEntity(), target.blockPosition())) {
            event.setCanceled(true);
        }
    }

    private static boolean isDecoration(Entity entity) {
        return entity instanceof HangingEntity || entity instanceof ArmorStand;
    }

    private static void warn(Player player) {
        player.displayClientMessage(Component.translatable("message.oldstories.area.protected")
                .withStyle(ChatFormatting.RED), true);
    }

    // --- Entrar e sair ---

    @SubscribeEvent
    public static void onPlayerTick(PlayerTickEvent.Post event) {
        if (!(event.getEntity() instanceof ServerPlayer player) || player.tickCount % AREA_CHECK_TICKS != 0) {
            return;
        }
        Map.Entry<String, ProtectedArea> area = ProtectedAreaManager.areaAt(player.level().dimension(),
                player.blockPosition());
        String now = area != null ? area.getKey() : null;
        String before = CURRENT_AREA.get(player.getUUID());
        if (now == null ? before == null : now.equals(before)) {
            return;
        }
        if (now != null) {
            CURRENT_AREA.put(player.getUUID(), now);
            player.displayClientMessage(Component.translatable("message.oldstories.area.enter", area.getValue().name())
                    .withStyle(ChatFormatting.GOLD), true);
        } else {
            CURRENT_AREA.remove(player.getUUID());
            ProtectedArea left = ProtectedAreaManager.areas().stream()
                    .filter(entry -> entry.getKey().equals(before)).map(Map.Entry::getValue).findFirst().orElse(null);
            if (left != null) {
                player.displayClientMessage(Component.translatable("message.oldstories.area.leave", left.name())
                        .withStyle(ChatFormatting.GRAY), true);
            }
        }
    }

    @SubscribeEvent
    public static void onLogout(PlayerEvent.PlayerLoggedOutEvent event) {
        CURRENT_AREA.remove(event.getEntity().getUUID());
    }
}
