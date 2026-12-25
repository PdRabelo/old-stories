package com.oldstories.combat.melee;

import java.util.Map;
import java.util.UUID;
import java.util.concurrent.ConcurrentHashMap;

import javax.annotation.Nullable;

import com.oldstories.equipment.Equipment;
import com.oldstories.equipment.EquipmentDefinition;
import com.oldstories.network.MeleeAnimPayload;
import com.oldstories.network.SyncMeleePayload;
import com.oldstories.player.PlayerStatsManager;
import com.oldstories.skill.SkillManager;

import net.minecraft.ChatFormatting;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.entity.player.Player;
import net.neoforged.bus.api.EventPriority;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.neoforge.common.util.TriState;
import net.neoforged.neoforge.event.OnDatapackSyncEvent;
import net.neoforged.neoforge.event.entity.player.AttackEntityEvent;
import net.neoforged.neoforge.event.entity.player.PlayerEvent;
import net.neoforged.neoforge.event.entity.player.PlayerInteractEvent;
import net.neoforged.neoforge.event.tick.PlayerTickEvent;
import net.neoforged.neoforge.network.PacketDistributor;

/**
 * O corpo a corpo no servidor (docs/COMBATE_CORPO_A_CORPO.md): uma {@link MeleeMachine} por jogador, alimentada pelos
 * "apertou" e "soltou" que o cliente manda ({@code MeleeInputPayload}; o jogador falso do laboratório manda os mesmos).
 * No tick do jogador a máquina anda e o acerto sai ({@link MeleeStrike}); quem está vendo recebe o começo de cada golpe
 * e a carga, para animar ({@link MeleeAnimPayload}).
 *
 * <p>O clique do jogo em mob, com arma de corpo a corpo na mão, é cancelado sempre (4.5): o golpe é o daqui.
 */
public final class MeleeServer {
    private MeleeServer() {}

    /** Folga da esquiva antes do {@code cancel_at} (o pedido de esquiva e as entradas chegam pela rede). */
    private static final int DODGE_SLACK = 2;

    private static final class Entry {
        final MeleeMachine machine = new MeleeMachine();
        final MeleeStrike.Run run = new MeleeStrike.Run();
        /** A última recarga global vista (skill usada = pausa da stamina). */
        long lastGlobalCooldown;
    }

    private static final Map<UUID, Entry> ENTRIES = new ConcurrentHashMap<>();

    private static Entry entry(Player player) {
        return ENTRIES.computeIfAbsent(player.getUUID(), k -> new Entry());
    }

    // --- Entradas ---

    /** O botão de ataque do jogador desceu ({@code down}) ou subiu. */
    public static void input(ServerPlayer player, boolean down) {
        if (down) {
            ResourceLocation family = WeaponFamilies.current(player);
            if (family != null && missingRequirement(player)) {
                return;
            }
            entry(player).machine.press();
        } else {
            entry(player).machine.release();
        }
    }

    /** Skill de arma: precisa de arma de corpo a corpo na mão, com o requisito cumprido (aviso na tela). */
    public static boolean weaponReady(ServerPlayer player) {
        if (!WeaponFamilies.holdsMelee(player)) {
            player.displayClientMessage(Component.translatable("message.oldstories.skill.needs_weapon")
                    .withStyle(ChatFormatting.RED), true);
            return false;
        }
        return !missingRequirement(player);
    }

    /** Sem o requisito da arma, não golpeia (aviso na tela). */
    private static boolean missingRequirement(ServerPlayer player) {
        EquipmentDefinition def = EquipmentDefinition.of(player.getMainHandItem());
        if (def == null) {
            return false;
        }
        var missing = Equipment.missing(player, def);
        if (missing.isEmpty()) {
            return false;
        }
        player.displayClientMessage(Equipment.describe(missing.get(0)).copy().withStyle(ChatFormatting.RED), true);
        return true;
    }

    // --- Esquiva ---

    /** A esquiva pode sair agora (seção 8: só a partir do {@code cancel_at} da recuperação, nunca atordoado). */
    public static boolean canDodge(ServerPlayer player) {
        if (WeaponEffects.isStunned(player) || !DashServer.canDodge(player)
                || !WindupServer.canDodge(player) || !GestureServer.canDodge(player)
                || !HurlServer.canDodge(player) || !LeapServer.canDodge(player)) {
            return false;
        }
        Entry e = ENTRIES.get(player.getUUID());
        return e == null || e.machine.canDodge(DODGE_SLACK);
    }

    /** A esquiva saiu: o golpe é cancelado (ou a carga perdida) e a stamina pausa. */
    public static void dodged(ServerPlayer player) {
        Entry e = ENTRIES.get(player.getUUID());
        if (e != null) {
            e.machine.dodged(listener(player, e));
        }
        DashServer.cancel(player);
        WindupServer.cancel(player);
        GestureServer.cancel(player);
        HurlServer.cancel(player);
        LeapServer.cancel(player);
        ShieldBlock.Stamina.pause(player);
    }

    /**
     * O pedido de esquiva do cliente (o pacote, ou o jogador falso do laboratório pelo mesmo caminho): só sai do
     * {@code cancel_at} do golpe em diante e nunca atordoado; saindo, cancela o golpe e pausa a stamina.
     */
    public static void handleDodge(ServerPlayer player) {
        if (!canDodge(player)) {
            return;
        }
        SkillManager.tryDodge(player);
        if (SkillManager.isDodging(player)) {
            dodged(player);
        }
    }

    // --- O tick ---

    @SubscribeEvent
    public static void onPlayerTick(PlayerTickEvent.Post event) {
        if (!(event.getEntity() instanceof ServerPlayer player)) {
            return;
        }
        Entry e = ENTRIES.get(player.getUUID());
        long gcd = SkillManager.state(player).globalCooldownUntil();
        if (e == null) {
            if (!WeaponFamilies.holdsMelee(player)) {
                return;
            }
            e = entry(player);
            e.lastGlobalCooldown = gcd;
        }
        if (gcd > e.lastGlobalCooldown) {
            ShieldBlock.Stamina.pause(player);                 // usou skill
        }
        e.lastGlobalCooldown = gcd;
        Entry entry = e;
        e.machine.tick(new MeleeMachine.Context() {
            @Override
            public ResourceLocation familyId() {
                return WeaponFamilies.current(player);
            }

            @Override
            public float attackSpeed() {
                return attackSpeedOf(player, familyId());
            }

            @Override
            public boolean canAct() {
                return MeleeServer.canAct(player) && !locked(player);
            }
        }, listener(player, entry));
    }

    /** O corpo está numa skill (corrida, golpe carregado, gesto): nem golpe comum nem outra skill. */
    public static boolean locked(Player player) {
        return DashServer.locked(player) || WindupServer.locked(player) || GestureServer.locked(player)
                || HurlServer.locked(player) || LeapServer.locked(player);
    }

    /**
     * O corpo não aceita outra skill agora. Difere de {@link #locked} no fim da recuperação: depois que o golpe saiu e o corpo
     * descravou, outra skill corta o resto (o golpe comum não), e uma emenda na outra.
     */
    public static boolean blocksSkill(Player player) {
        return DashServer.blocksSkill(player) || WindupServer.blocksSkill(player) || GestureServer.blocksSkill(player)
                || HurlServer.blocksSkill(player) || LeapServer.blocksSkill(player);
    }

    /** Uma skill de corpo vai começar: solta a recuperação da anterior. */
    public static void yieldBody(ServerPlayer player) {
        DashServer.yield(player);
        WindupServer.yield(player);
        GestureServer.yield(player);
        HurlServer.yield(player);
        LeapServer.yield(player);
    }

    /** Pode golpear: vivo, não atordoado, sem o escudo levantado. */
    public static boolean canAct(Player player) {
        return player.isAlive() && !player.isSpectator() && !WeaponEffects.isStunned(player)
                && !ShieldBlock.isBlocking(player);
    }

    /** Velocidade de ataque em %: a geral mais a maestria da família ({@code attack_speed_<família>}). */
    public static float attackSpeedOf(ServerPlayer player, @Nullable ResourceLocation family) {
        var stats = PlayerStatsManager.get(player).stats();
        return stats.get("attack_speed") + (family == null ? 0F : stats.get("attack_speed_" + family.getPath()));
    }

    private static MeleeMachine.Listener listener(ServerPlayer player, Entry e) {
        return new MeleeMachine.Listener() {
            @Override
            public void started(MeleeMachine.Swing swing) {
                broadcast(player, MeleeAnimPayload.swing(player.getId(), swing));
            }

            @Override
            public void activeTick(MeleeMachine.Swing swing, int group, int tick) {
                if (group != MeleeMachine.OFFHAND && tick == 0 && group == 0) {
                    MeleeTrails.play(player, swing, false);
                }
                if (group == MeleeMachine.OFFHAND && tick == 0) {
                    MeleeTrails.play(player, swing, true);
                }
                MeleeStrike.activeTick(player, swing, group, e.run);
            }

            @Override
            public void ended(MeleeMachine.Swing swing, boolean canceled) {
                if (canceled) {
                    broadcast(player, MeleeAnimPayload.stop(player.getId()));
                }
            }

            @Override
            public void charging(boolean on) {
                broadcast(player, on ? MeleeAnimPayload.charge(player.getId(), WeaponFamilies.current(player))
                        : MeleeAnimPayload.stop(player.getId()));
            }
        };
    }

    private static void broadcast(ServerPlayer player, MeleeAnimPayload payload) {
        PacketDistributor.sendToPlayersTrackingEntity(player, payload);
    }

    // --- O clique do jogo ---

    /** Com arma de corpo a corpo na mão, o clique do jogo em mob não sai (o golpe é o da máquina). */
    @SubscribeEvent(priority = EventPriority.HIGH)
    public static void onVanillaAttack(AttackEntityEvent event) {
        if (WeaponFamilies.holdsMelee(event.getEntity())) {
            event.setCanceled(true);
        }
    }

    /** O escudo não levanta com arma de duas mãos (espadão, katar) nem com a guarda quebrada. */
    @SubscribeEvent(priority = EventPriority.HIGH)
    public static void onUseItem(PlayerInteractEvent.RightClickItem event) {
        if (event.getHand() == InteractionHand.OFF_HAND && ShieldBlock.shieldOf(event.getItemStack()) != null
                && (!ShieldBlock.canRaise(event.getEntity()) || WeaponEffects.isStunned(event.getEntity()))) {
            event.setCancellationResult(InteractionResult.FAIL);
            event.setCanceled(true);
        }
    }

    /** Com um par num item só (katar) a mão secundária está ocupada: o que houver nela não é usado, no ar ou em bloco. */
    @SubscribeEvent(priority = EventPriority.HIGH)
    public static void onUseBusyHand(PlayerInteractEvent.RightClickItem event) {
        if (event.getHand() == InteractionHand.OFF_HAND && WeaponFamilies.holdsPair(event.getEntity())) {
            event.setCancellationResult(InteractionResult.FAIL);
            event.setCanceled(true);
        }
    }

    @SubscribeEvent(priority = EventPriority.HIGH)
    public static void onUseBusyHandOnBlock(PlayerInteractEvent.RightClickBlock event) {
        if (event.getHand() == InteractionHand.OFF_HAND && WeaponFamilies.holdsPair(event.getEntity())) {
            event.setUseItem(TriState.FALSE);
        }
    }

    // --- Sincronia ---

    /** Ao entrar e a cada /reload: as famílias e as regras vão para o cliente (a máquina dele usa os mesmos ticks). */
    @SubscribeEvent
    public static void onDatapackSync(OnDatapackSyncEvent event) {
        SyncMeleePayload payload = new SyncMeleePayload(WeaponFamilies.all(), MeleeRules.get());
        event.getRelevantPlayers().forEach(player -> PacketDistributor.sendToPlayer(player, payload));
    }

    // --- Limpeza ---

    @SubscribeEvent
    public static void onLogout(PlayerEvent.PlayerLoggedOutEvent event) {
        ENTRIES.remove(event.getEntity().getUUID());
        ShieldBlock.Stamina.forget(event.getEntity().getUUID());
    }

    @SubscribeEvent
    public static void onRespawn(PlayerEvent.PlayerRespawnEvent event) {
        ENTRIES.remove(event.getEntity().getUUID());
    }

    /** Laboratório de combate: o personagem começa todo roteiro parado, sem golpe nem carga. */
    public static void resetForLab(ServerPlayer player) {
        ENTRIES.remove(player.getUUID());
        DashServer.cancel(player);
        WindupServer.cancel(player);
        GestureServer.cancel(player);
        HurlServer.cancel(player);
        LeapServer.cancel(player);
        WarriorStates.reset(player);
        ShieldBlock.Stamina.forget(player.getUUID());
    }
}
