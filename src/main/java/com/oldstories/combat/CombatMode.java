package com.oldstories.combat;

import java.util.List;
import java.util.Set;
import java.util.concurrent.ConcurrentHashMap;

import com.oldstories.lab.Lab;
import com.oldstories.lab.corpo.BotPlayer;
import com.oldstories.network.SyncCombatModePayload;
import com.oldstories.player.Places;
import com.oldstories.skill.SkillManager;
import com.oldstories.skill.SkillState;
import com.oldstories.smithing.WorkshopSessions;

import net.minecraft.ChatFormatting;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.UseAnim;
import net.minecraft.world.level.GameType;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.neoforge.common.util.TriState;
import net.neoforged.neoforge.event.entity.player.PlayerEvent;
import net.neoforged.neoforge.event.entity.player.PlayerInteractEvent;
import net.neoforged.neoforge.event.level.BlockEvent;
import net.neoforged.neoforge.event.tick.PlayerTickEvent;
import net.neoforged.neoforge.network.PacketDistributor;

/**
 * Pronto para lutar (docs/INTERFACE_COMBATE.md 3): as teclas de luta usam skills e itens rápidos ({@code client.FightKeys}), cada
 * lugar do inventário tem o seu papel ({@link Places}), o item da mão não pode ser usado (menos o que se bebe ou come) e blocos
 * não podem ser quebrados. Interagir com portas, baús e NPCs continua liberado.
 *
 * <p>É o normal de quem joga: o servidor liga sozinho ({@link #onPlayerTick}). Desliga na oficina, no criativo e, pela tecla,
 * para construir no próprio lote. O cliente só pede ({@link #request}); os outros jogadores são avisados.
 * Esta classe não usa nada exclusivo do cliente, então pode ser carregada no servidor.
 */
public final class CombatMode {
    private CombatMode() {}

    // --- Estado no cliente ---

    /** Modo de combate do jogador local. */
    private static volatile boolean localActive;
    /** Ids de entidade de outros jogadores em modo de combate (para esconder o item da mão deles). */
    private static final Set<Integer> REMOTE_ACTIVE = ConcurrentHashMap.newKeySet();

    public static boolean isLocalActive() {
        return localActive;
    }

    public static void setLocalActive(boolean active) {
        localActive = active;
    }

    public static boolean isRemoteActive(int entityId) {
        return REMOTE_ACTIVE.contains(entityId);
    }

    public static void applySync(SyncCombatModePayload payload) {
        if (payload.self()) {
            localActive = payload.active();
        } else if (payload.active()) {
            REMOTE_ACTIVE.add(payload.entityId());
        } else {
            REMOTE_ACTIVE.remove(payload.entityId());
        }
    }

    public static void resetClient() {
        localActive = false;
        REMOTE_ACTIVE.clear();
    }

    // --- Estado no servidor ---

    public static boolean isActive(Player player) {
        if (player.level().isClientSide()) {
            return localActive;
        }
        return SkillManager.state(player).isCombatMode();
    }

    public static void setActive(ServerPlayer player, boolean active) {
        if (active) {
            WorkshopSessions.leave(player, true);           // combate e oficina não andam juntos
        }
        SkillState state = SkillManager.state(player);
        state.setCombatMode(active);
        if (active) {
            List<Places.Swap> swaps = state.takeBuildBelt();
            for (int i = swaps.size() - 1; i >= 0; i--) {
                swaps.get(i).undo(player.getInventory());
            }
            if (Places.managed(player)) {
                Places.tidy(player);
            }
        }
        broadcast(player);
    }

    /** O normal deste jogador: no criativo as mãos são livres. */
    private static boolean byDefault(ServerPlayer player) {
        return !player.isCreative() && !player.isSpectator();
    }

    /** Onde a tecla vale: no criativo (para testar a luta), no lote onde dá para construir e no laboratório. */
    private static boolean mayFlip(ServerPlayer player) {
        return player.isCreative() || player.gameMode.getGameModeForPlayer() == GameType.SURVIVAL || Lab.enabled();
    }

    /** O jogador apertou a tecla: constrói ou volta a lutar. */
    public static void request(ServerPlayer player, boolean active) {
        SkillState state = SkillManager.state(player);
        if (active == state.isCombatMode() || player.isSpectator() || WorkshopSessions.isActive(player)
                || active != byDefault(player) && !mayFlip(player)) {
            return;
        }
        state.setFlipped(active != byDefault(player));
        setActive(player, active);
        if (!active && byDefault(player)) {
            state.setBuildBelt(Places.openBuildBelt(player));
            player.displayClientMessage(Component.translatable("message.oldstories.build_mode")
                    .withStyle(ChatFormatting.GOLD), true);
        }
    }

    /** Mantém cada um no estado normal dele: ao entrar, renascer, mudar de modo de jogo ou sair da oficina e do lote. */
    @SubscribeEvent
    public static void onPlayerTick(PlayerTickEvent.Post event) {
        if (!(event.getEntity() instanceof ServerPlayer player) || player instanceof BotPlayer || player.isDeadOrDying()) {
            return;
        }
        SkillState state = SkillManager.state(player);
        if (state.sawGameType(player.gameMode.getGameModeForPlayer())) {
            state.setFlipped(false);
        }
        boolean want = !player.isSpectator() && !WorkshopSessions.isActive(player)
                && byDefault(player) != state.isFlipped();
        if (want != state.isCombatMode()) {
            setActive(player, want);
        } else if (want && player.tickCount % SWEEP_TICKS == 0 && Places.managed(player)) {
            Places.sweep(player);                           // o que chegou por fora das telas (troca de mãos, comando)
        }
    }

    private static final int SWEEP_TICKS = 20;

    /** Envia o estado ao próprio jogador e a quem está vendo ele. */
    public static void broadcast(ServerPlayer player) {
        boolean active = SkillManager.state(player).isCombatMode();
        PacketDistributor.sendToPlayer(player, new SyncCombatModePayload(player.getId(), active, true));
        PacketDistributor.sendToPlayersTrackingEntity(player, new SyncCombatModePayload(player.getId(), active, false));
    }

    // --- Eventos ---

    /** Quem começa a ver um jogador recebe o estado de combate dele. */
    @SubscribeEvent
    public static void onStartTracking(PlayerEvent.StartTracking event) {
        if (event.getTarget() instanceof ServerPlayer target && event.getEntity() instanceof ServerPlayer viewer) {
            PacketDistributor.sendToPlayer(viewer, new SyncCombatModePayload(target.getId(),
                    SkillManager.state(target).isCombatMode(), false));
        }
    }

    /** Ao morrer, o estado de skills zera; o cliente é avisado de que saiu do modo de combate. */
    @SubscribeEvent
    public static void onRespawn(PlayerEvent.PlayerRespawnEvent event) {
        if (event.getEntity() instanceof ServerPlayer player) {
            broadcast(player);
        }
    }

    // --- O que o modo de combate bloqueia ---
    // Bloqueado: usar o item da mão (no ar ou em um bloco), menos beber e comer, e quebrar blocos.
    // Liberado: interagir com blocos (portas, baús, alavancas) e com entidades (NPCs).

    /** O que um toque pode usar no meio da luta (docs/INTERFACE_COMBATE.md 3.1): o que se bebe ou se come. */
    public static boolean isQuickItem(ItemStack stack) {
        UseAnim use = stack.getUseAnimation();
        return !stack.isEmpty() && (use == UseAnim.DRINK || use == UseAnim.EAT);
    }

    /**
     * Usar o item da mão no ar (atirar com arco, lançar...). Duas exceções: o escudo da mão secundária, porque levantar o
     * escudo é bloquear (docs/COMBATE_CORPO_A_CORPO.md 7.2), e o item rápido na mão principal.
     */
    @SubscribeEvent
    public static void onRightClickItem(PlayerInteractEvent.RightClickItem event) {
        boolean allowed = event.getHand() == InteractionHand.OFF_HAND
                ? com.oldstories.combat.melee.ShieldBlock.shieldOf(event.getItemStack()) != null
                : isQuickItem(event.getItemStack()) || event.getItemStack().is(Places.MAIN_HAND);   // o arco atira
        if (!allowed && isActive(event.getEntity())) {
            event.setCancellationResult(InteractionResult.FAIL);
            event.setCanceled(true);
        }
    }

    /** Clique direito em bloco: a interação do bloco acontece, mas o item da mão não é usado (ex.: não coloca blocos). */
    @SubscribeEvent
    public static void onRightClickBlock(PlayerInteractEvent.RightClickBlock event) {
        if (isActive(event.getEntity())) {
            event.setUseItem(TriState.FALSE);
        }
    }

    /** Começar a quebrar um bloco. */
    @SubscribeEvent
    public static void onLeftClickBlock(PlayerInteractEvent.LeftClickBlock event) {
        if (isActive(event.getEntity())) {
            event.setCanceled(true);
        }
    }

    /** Quebrar um bloco (checagem final no servidor). */
    @SubscribeEvent
    public static void onBreakBlock(BlockEvent.BreakEvent event) {
        if (isActive(event.getPlayer())) {
            event.setCanceled(true);
        }
    }
}
