package com.oldstories.zone;

import java.util.HashMap;
import java.util.Map;
import java.util.UUID;

import net.minecraft.ChatFormatting;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.decoration.ArmorStand;
import net.minecraft.world.entity.decoration.HangingEntity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.GameType;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.EntityHitResult;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.neoforge.common.util.TriState;
import net.neoforged.neoforge.event.entity.ProjectileImpactEvent;
import net.neoforged.neoforge.event.entity.player.AttackEntityEvent;
import net.neoforged.neoforge.event.entity.player.PlayerEvent;
import net.neoforged.neoforge.event.entity.player.PlayerInteractEvent;
import net.neoforged.neoforge.event.level.BlockEvent;
import net.neoforged.neoforge.event.level.ExplosionEvent;
import net.neoforged.neoforge.event.server.ServerStoppedEvent;
import net.neoforged.neoforge.event.tick.PlayerTickEvent;
import net.neoforged.neoforge.event.tick.ServerTickEvent;

/**
 * Proteção do mundo e regiões. Lado do servidor.
 *
 * Onde a região não permite construir (o padrão no mapa todo), quem não é GM no criativo não pode:
 *   começar a quebrar nem quebrar blocos, colocar blocos, usar item em bloco (balde, isqueiro, enxada,
 *   pá, machado...), pisotear plantação, nem quebrar/girar molduras, quadros e suportes de armadura.
 * Explosões e entidades (ex.: enderman) também não mexem nesses blocos. Molduras, quadros e suportes de
 * armadura não quebram por soco, projétil (magia, flecha) nem explosão.
 * Portas, baús, botões, NPCs e lojas continuam funcionando.
 * Ao entrar e sair de uma região, aparece o nome dela na barra de ação.
 *
 * Para o cliente nem tentar quebrar (sem o bloco "sumir e voltar"), o jogador fica no modo aventura
 * onde não pode construir e no sobrevivência onde pode (ex.: no lote em que é morador). A troca é automática;
 * GMs no criativo e espectadores não são tocados. Os eventos abaixo continuam como garantia no servidor
 * (ex.: mirando um bloco do lado de fora da borda do lote).
 */
public final class RegionEvents {
    private RegionEvents() {}

    private static final int REGION_CHECK_TICKS = 5;

    /** Região em que cada jogador estava na última checagem (para avisar ao entrar e sair). */
    private static final Map<UUID, String> CURRENT_REGION = new HashMap<>();

    @SubscribeEvent
    public static void onServerTick(ServerTickEvent.Post event) {
        RegionManager.tick(event.getServer());
    }

    @SubscribeEvent
    public static void onServerStopped(ServerStoppedEvent event) {
        RegionManager.clear();
        CURRENT_REGION.clear();
    }

    // --- Blocos ---

    /** Começar a quebrar: barra já no primeiro golpe (não deixa nem a animação de rachadura progredir). */
    @SubscribeEvent
    public static void onLeftClickBlock(PlayerInteractEvent.LeftClickBlock event) {
        if (event.getLevel().isClientSide()) {
            return;
        }
        if (!RegionManager.canBuild(event.getEntity(), event.getPos())) {
            event.setCanceled(true);
        }
    }

    @SubscribeEvent
    public static void onBreak(BlockEvent.BreakEvent event) {
        if (!RegionManager.canBuild(event.getPlayer(), event.getPos())) {
            event.setCanceled(true);
            warn(event.getPlayer());
        }
    }

    @SubscribeEvent
    public static void onPlace(BlockEvent.EntityPlaceEvent event) {
        if (!(event.getLevel() instanceof Level level)) {
            return;
        }
        Entity entity = event.getEntity();
        boolean allowed = entity instanceof Player player
                ? RegionManager.canBuild(player, event.getPos())
                : RegionManager.allowsBuild(level, event.getPos());
        if (!allowed) {
            event.setCanceled(true);
            if (entity instanceof Player player) {
                warn(player);
            }
        }
    }

    /** Usar item em bloco (balde, isqueiro, ferramentas que mudam o bloco). A interação com o bloco continua. */
    @SubscribeEvent
    public static void onRightClickBlock(PlayerInteractEvent.RightClickBlock event) {
        if (event.getLevel().isClientSide()) {
            return;
        }
        Player player = event.getEntity();
        // Confere o bloco clicado e o vizinho onde algo seria colocado (ex.: água de balde).
        Direction face = event.getFace() != null ? event.getFace() : Direction.UP;
        BlockPos pos = event.getPos();
        if (!RegionManager.canBuild(player, pos) || !RegionManager.canBuild(player, pos.relative(face))) {
            event.setUseItem(TriState.FALSE);
        }
    }

    @SubscribeEvent
    public static void onTrample(BlockEvent.FarmlandTrampleEvent event) {
        if (event.getLevel() instanceof Level level && !RegionManager.allowsBuild(level, event.getPos())) {
            event.setCanceled(true);
        }
    }

    @SubscribeEvent
    public static void onExplosion(ExplosionEvent.Detonate event) {
        Level level = event.getLevel();
        event.getAffectedBlocks().removeIf(pos -> !RegionManager.allowsBuild(level, pos));
        event.getAffectedEntities().removeIf(entity -> isDecoration(entity)
                && !RegionManager.allowsBuild(level, entity.blockPosition()));
    }

    // --- Decorações (molduras, quadros, suportes de armadura) ---

    @SubscribeEvent
    public static void onAttackEntity(AttackEntityEvent event) {
        Entity target = event.getTarget();
        if (isDecoration(target) && !RegionManager.canBuild(event.getEntity(), target.blockPosition())) {
            event.setCanceled(true);
            warn(event.getEntity());
        }
    }

    @SubscribeEvent
    public static void onInteractEntity(PlayerInteractEvent.EntityInteract event) {
        Entity target = event.getTarget();
        if (isDecoration(target) && !RegionManager.canBuild(event.getEntity(), target.blockPosition())) {
            event.setCanceled(true);
        }
    }

    /** Projétil (magia, flecha de mob...) acertando uma decoração protegida: atravessa sem quebrar. */
    @SubscribeEvent
    public static void onProjectileImpact(ProjectileImpactEvent event) {
        if (!(event.getRayTraceResult() instanceof EntityHitResult hit) || !isDecoration(hit.getEntity())) {
            return;
        }
        Entity target = hit.getEntity();
        boolean allowed = event.getProjectile().getOwner() instanceof Player player
                ? RegionManager.canBuild(player, target.blockPosition())
                : RegionManager.allowsBuild(target.level(), target.blockPosition());
        if (!allowed) {
            event.setCanceled(true);
        }
    }

    /** Molduras, quadros e suportes de armadura: entidades que fazem parte da decoração do mapa. */
    public static boolean isDecoration(Entity entity) {
        return entity instanceof HangingEntity || entity instanceof ArmorStand;
    }

    private static void warn(Player player) {
        player.displayClientMessage(Component.translatable("message.oldstories.region.protected")
                .withStyle(ChatFormatting.RED), true);
    }

    // --- Entrar e sair ---

    @SubscribeEvent
    public static void onPlayerTick(PlayerTickEvent.Post event) {
        if (!(event.getEntity() instanceof ServerPlayer player) || player.tickCount % REGION_CHECK_TICKS != 0) {
            return;
        }
        updateGameMode(player);
        Map.Entry<String, Region> region = RegionManager.regionAt(player.level().dimension(), player.blockPosition());
        String now = region != null ? region.getKey() : null;
        String before = CURRENT_REGION.get(player.getUUID());
        if (now == null ? before == null : now.equals(before)) {
            return;
        }
        if (now != null) {
            CURRENT_REGION.put(player.getUUID(), now);
            player.displayClientMessage(Component.translatable("message.oldstories.region.enter",
                    region.getValue().name()).withStyle(ChatFormatting.GOLD), true);
        } else {
            CURRENT_REGION.remove(player.getUUID());
            RegionManager.regions().stream().filter(entry -> entry.getKey().equals(before)).findFirst()
                    .ifPresent(entry -> player.displayClientMessage(Component.translatable(
                            "message.oldstories.region.leave", entry.getValue().name()).withStyle(ChatFormatting.GRAY),
                            true));
        }
    }

    /** Aventura onde o jogador não pode construir, sobrevivência onde pode. Criativo e espectador ficam como estão. */
    private static void updateGameMode(ServerPlayer player) {
        GameType current = player.gameMode.getGameModeForPlayer();
        if (current != GameType.SURVIVAL && current != GameType.ADVENTURE) {
            return;
        }
        GameType wanted = RegionManager.canBuild(player, player.blockPosition()) ? GameType.SURVIVAL : GameType.ADVENTURE;
        if (wanted != current) {
            player.setGameMode(wanted);
        }
    }

    @SubscribeEvent
    public static void onLogout(PlayerEvent.PlayerLoggedOutEvent event) {
        CURRENT_REGION.remove(event.getEntity().getUUID());
    }
}
