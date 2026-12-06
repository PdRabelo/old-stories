package com.oldstories.smithing;

import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.UUID;
import java.util.concurrent.ConcurrentHashMap;

import org.jetbrains.annotations.Nullable;

import com.oldstories.block.ForgeHearthBlock;
import com.oldstories.block.ForgeHearthBlockEntity;
import com.oldstories.combat.CombatMode;
import com.oldstories.network.SyncWorkshopPayload;
import com.oldstories.profession.ProfessionManager;

import net.minecraft.ChatFormatting;
import net.minecraft.core.BlockPos;
import net.minecraft.network.chat.Component;
import net.minecraft.network.chat.MutableComponent;
import net.minecraft.resources.ResourceKey;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.tags.TagKey;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.entity.player.Inventory;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.Level;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.neoforge.common.util.TriState;
import net.neoforged.neoforge.event.entity.living.LivingDeathEvent;
import net.neoforged.neoforge.event.entity.player.PlayerEvent;
import net.neoforged.neoforge.event.entity.player.PlayerInteractEvent;
import net.neoforged.neoforge.event.server.ServerStoppingEvent;
import net.neoforged.neoforge.event.tick.PlayerTickEvent;
import net.neoforged.neoforge.network.PacketDistributor;

/**
 * O modo oficina (docs/OFICIOS_FERRARIA.md 6.4), no servidor.
 *
 * <ul>
 * <li><b>Entra</b> sozinho ao chegar a {@code enter_radius} blocos de um braseiro que o jogador pode usar (tem o
 * ofício, a oficina não é de outro dono e ninguém está nela), ou ao usar um bloco da oficina. Fora do modo de
 * combate: entrar desliga o combate, e ligar o combate sai da oficina.
 * <li><b>Sai</b> ao passar de {@code exit_radius} blocos da fileira, ao morrer, ao trocar de dimensão, ao deslogar
 * ou pela tecla. Saída pela tecla não volta sozinha enquanto o jogador não se afasta daquela oficina.
 * <li><b>A hotbar vira ferramentas</b>: os slots 1 a 4 recebem, nesta ordem, tenaz, martelo, peça e carvão,
 * cada um o primeiro do inventário (a tenaz que já segura uma peça vem antes). É troca de lugar, nunca cópia:
 * o que estava no slot vai para onde a ferramenta estava, e volta ao sair (se a ferramenta ainda estiver lá). A
 * melhor ferramenta por tier entra junto com o tier (17); as ferramentas da casa da oficina alugada vêm de
 * {@link Rentals#lendTools} (O7).
 * </ul>
 *
 * <p>A sessão não é salva: ao reiniciar o servidor ninguém está em oficina nenhuma.
 */
public final class WorkshopSessions {
    private WorkshopSessions() {}

    /** O papel de cada um dos primeiros slots da hotbar no modo oficina (o raspador saiu na revisão O5b). */
    public enum Role {
        TONGS(Workshop.TONGS), HAMMER(Workshop.HAMMERS), PIECE(Workshop.NESTABLE), FUEL(Workshop.FUEL);

        public final TagKey<Item> tag;

        Role(TagKey<Item> tag) {
            this.tag = tag;
        }
    }

    private record Swap(int hotbar, int from) {}

    private static final class Session {
        final ResourceKey<Level> dimension;
        final BlockPos core;
        final List<Swap> swaps;
        Map<Station, BlockPos> positions;
        int stations;

        Session(ResourceKey<Level> dimension, BlockPos core, List<Swap> swaps, Map<Station, BlockPos> positions) {
            this.dimension = dimension;
            this.core = core;
            this.swaps = swaps;
            this.positions = positions;
            this.stations = Workshop.bits(positions);
        }
    }

    private static final Map<UUID, Session> SESSIONS = new ConcurrentHashMap<>();
    /** Quem saiu pela tecla, e de qual núcleo: não entra de novo sozinho até se afastar. */
    private static final Map<UUID, BlockPos> DISMISSED = new HashMap<>();
    /** O último núcleo sobre o qual o jogador já foi avisado de que não pode entrar (para não repetir o aviso). */
    private static final Map<UUID, BlockPos> WARNED = new HashMap<>();

    private static final int CHECK_TICKS = 10;
    private static final int STATIONS_TICKS = 40;

    // --- consultas

    /** O jogador está no modo oficina do núcleo em {@code core}, nessa dimensão. */
    public static boolean isUsing(UUID player, Level level, BlockPos core) {
        Session s = SESSIONS.get(player);
        return s != null && s.core.equals(core) && s.dimension.equals(level.dimension());
    }

    public static boolean isActive(ServerPlayer player) {
        return SESSIONS.containsKey(player.getUUID());
    }

    // --- entrar e sair

    public static void enter(ServerPlayer player, ForgeHearthBlockEntity core) {
        Session old = SESSIONS.get(player.getUUID());
        if (old != null) {
            if (old.core.equals(core.getBlockPos()) && old.dimension.equals(player.level().dimension())) {
                return;
            }
            leave(player, false);
        }
        if (CombatMode.isActive(player)) {
            CombatMode.setActive(player, false);
        }
        core.setUser(player.getUUID(), player.getGameProfile().getName());
        Rentals.lendTools(player, core);                     // oficina alugada: tenaz e martelo da casa (O7)
        List<Swap> swaps = arrangeTools(player);
        Session session = new Session(player.level().dimension(), core.getBlockPos().immutable(), swaps,
                Workshop.stationPositions(core));
        SESSIONS.put(player.getUUID(), session);
        DISMISSED.remove(player.getUUID());
        WARNED.remove(player.getUUID());
        announce(player, session);
        sync(player, session, core);
    }

    /** Sai do modo oficina; {@code byKey}: saiu pela tecla (não volta sozinho até se afastar). */
    public static void leave(ServerPlayer player, boolean byKey) {
        Session session = SESSIONS.remove(player.getUUID());
        if (session == null) {
            return;
        }
        restoreTools(player, session.swaps);
        if (player.server.getLevel(session.dimension) instanceof Level level
                && level.getBlockEntity(session.core) instanceof ForgeHearthBlockEntity core
                && player.getUUID().equals(core.user())) {
            core.setUser(null, "");
        }
        if (byKey) {
            DISMISSED.put(player.getUUID(), session.core);
        }
        PacketDistributor.sendToPlayer(player, SyncWorkshopPayload.INACTIVE);
        player.displayClientMessage(Component.translatable("oldstories.workshop.leave")
                .withStyle(ChatFormatting.GRAY), true);
    }

    /** A tecla do modo oficina: sai, ou entra na oficina mais perto. */
    public static void toggle(ServerPlayer player) {
        if (isActive(player)) {
            leave(player, true);
            return;
        }
        ForgeHearthBlockEntity core = nearestCore(player, WorkshopConfig.get().exitRadius());
        if (core == null) {
            WorkshopActions.say(player, "oldstories.workshop.none_near", ChatFormatting.GRAY);
            return;
        }
        Workshop.claim(player, core);
    }

    private static void announce(ServerPlayer player, Session session) {
        MutableComponent missing = Component.empty();
        boolean any = false;
        for (Station station : Station.values()) {
            if ((session.stations & station.bit()) == 0) {
                missing.append(any ? Component.literal(", ") : Component.empty())
                        .append(Component.translatable(station.langKey()));
                any = true;
            }
        }
        Component message = any ? Component.translatable("oldstories.workshop.enter_missing", missing)
                : Component.translatable("oldstories.workshop.enter");
        player.displayClientMessage(message.copy().withStyle(ChatFormatting.GOLD), true);
    }

    // --- a hotbar de ferramentas

    private static List<Swap> arrangeTools(ServerPlayer player) {
        Inventory inventory = player.getInventory();
        List<Swap> swaps = new ArrayList<>();
        Role[] roles = Role.values();
        for (int slot = 0; slot < roles.length; slot++) {
            Role role = roles[slot];
            if (inventory.items.get(slot).is(role.tag)) {
                continue;
            }
            int from = -1;
            for (int i = roles.length; i < inventory.items.size(); i++) {
                ItemStack stack = inventory.items.get(i);
                if (!stack.is(role.tag)) {
                    continue;
                }
                if (from < 0) {
                    from = i;
                }
                if (role != Role.TONGS || !Workshop.held(stack).isEmpty()) {
                    from = i;
                    break;
                }
            }
            if (from >= 0) {
                swap(inventory, slot, from);
                swaps.add(new Swap(slot, from));
            }
        }
        return swaps;
    }

    private static void restoreTools(ServerPlayer player, List<Swap> swaps) {
        Inventory inventory = player.getInventory();
        Role[] roles = Role.values();
        for (int i = swaps.size() - 1; i >= 0; i--) {
            Swap swap = swaps.get(i);
            if (inventory.items.get(swap.hotbar()).is(roles[swap.hotbar()].tag)) {
                swap(inventory, swap.hotbar(), swap.from());
            }
        }
    }

    private static void swap(Inventory inventory, int a, int b) {
        ItemStack first = inventory.items.get(a);
        inventory.items.set(a, inventory.items.get(b));
        inventory.items.set(b, first);
        inventory.setChanged();
    }

    // --- perto ou longe

    @Nullable
    private static ForgeHearthBlockEntity nearestCore(ServerPlayer player, int radius) {
        Level level = player.level();
        BlockPos at = player.blockPosition();
        BlockPos best = null;
        double bestDistance = Double.MAX_VALUE;
        for (BlockPos p : BlockPos.betweenClosed(at.offset(-radius, -radius, -radius), at.offset(radius, radius, radius))) {
            if (level.getBlockState(p).getBlock() instanceof ForgeHearthBlock) {
                double d = player.distanceToSqr(p.getX() + 0.5, p.getY() + 0.5, p.getZ() + 0.5);
                if (d < bestDistance) {
                    bestDistance = d;
                    best = p.immutable();
                }
            }
        }
        return best == null ? null : ForgeHearthBlockEntity.core(level, best);
    }

    private static boolean far(ServerPlayer player, ForgeHearthBlockEntity core) {
        double limit = WorkshopConfig.get().exitRadius() + 0.5;
        for (BlockPos p : core.row()) {
            if (player.distanceToSqr(p.getX() + 0.5, p.getY() + 0.5, p.getZ() + 0.5) <= limit * limit) {
                return false;
            }
        }
        return true;
    }

    private static boolean far(ServerPlayer player, BlockPos pos) {
        double limit = WorkshopConfig.get().exitRadius() + 0.5;
        return player.distanceToSqr(pos.getX() + 0.5, pos.getY() + 0.5, pos.getZ() + 0.5) > limit * limit;
    }

    private static void sync(ServerPlayer player, Session session, ForgeHearthBlockEntity core) {
        WorkshopConfig config = WorkshopConfig.get();
        PacketDistributor.sendToPlayer(player, new SyncWorkshopPayload(true, session.core, core.heat(), core.coal(),
                config.coal().max(), config.heat().hotFrom(), config.heat().whiteFrom(), config.piece().hotAbove(),
                session.stations, WorkshopHints.next(player, core, session.positions)));
    }

    // --- eventos

    @SubscribeEvent
    public static void onPlayerTick(PlayerTickEvent.Post event) {
        if (!(event.getEntity() instanceof ServerPlayer player) || player.tickCount % CHECK_TICKS != 0) {
            return;
        }
        Session session = SESSIONS.get(player.getUUID());
        if (session != null) {
            ForgeHearthBlockEntity core = player.level().dimension().equals(session.dimension)
                    && player.level().getBlockEntity(session.core) instanceof ForgeHearthBlockEntity c && c.isHead()
                    ? c : null;
            if (core == null || far(player, core) || player.isSpectator()
                    || (core.user() != null && !core.user().equals(player.getUUID()))) {
                leave(player, false);
                return;
            }
            if (core.user() == null) {
                core.setUser(player.getUUID(), player.getGameProfile().getName());
            }
            if (player.tickCount % STATIONS_TICKS == 0) {
                session.positions = Workshop.stationPositions(core);
                session.stations = Workshop.bits(session.positions);
            }
            sync(player, session, core);
            return;
        }
        BlockPos dismissed = DISMISSED.get(player.getUUID());
        if (dismissed != null && far(player, dismissed)) {
            DISMISSED.remove(player.getUUID());
            dismissed = null;
        }
        WorkshopConfig config = WorkshopConfig.get();
        if (player.isSpectator() || CombatMode.isActive(player) || !ProfessionManager.has(player, config.profession())) {
            return;
        }
        ForgeHearthBlockEntity core = nearestCore(player, config.enterRadius());
        if (core == null) {
            WARNED.remove(player.getUUID());
            return;
        }
        if (core.getBlockPos().equals(dismissed)) {
            return;
        }
        Component denied = Workshop.denial(player, core);
        if (denied != null) {
            if (!core.getBlockPos().equals(WARNED.get(player.getUUID()))) {
                player.displayClientMessage(denied.copy().withStyle(ChatFormatting.RED), true);
                WARNED.put(player.getUUID(), core.getBlockPos().immutable());
            }
            return;
        }
        enter(player, core);
    }

    /**
     * Agachado com carvão, minério ou lingote na mão, o clique no braseiro vai para o bloco (a liga entra agachada no
     * cadinho, 5.2). Sem isso, agachar com item na mão pula o bloco e só usa o item. A tenaz fica de fora: agachado
     * com ela, a peça quente vai ao chão como antes.
     */
    @SubscribeEvent
    public static void onRightClickBlock(PlayerInteractEvent.RightClickBlock event) {
        net.minecraft.world.entity.player.Player player = event.getEntity();
        ItemStack stack = event.getItemStack();
        if (!player.isSecondaryUseActive() || stack.isEmpty() || stack.is(Workshop.TONGS)
                || !(event.getLevel().getBlockState(event.getPos()).getBlock() instanceof ForgeHearthBlock)) {
            return;
        }
        if (stack.is(Workshop.FUEL) || stack.is(Workshop.NESTABLE) || SmithMaterial.ofOre(stack) != null) {
            event.setUseBlock(TriState.TRUE);
        }
    }

    /**
     * Clique direito fora da oficina com a tenaz (no ar, ou num bloco que não é da oficina):
     * <ul>
     * <li>cheia e a peça fria: solta no inventário;
     * <li>cheia e quente, <b>agachado</b>: pousa no chão à frente, onde ela esfria sozinha (o cadinho não prende mais a
     * tenaz); quente, ninguém a pega pela mão ({@link #onPickup});
     * <li>vazia: pega a peça quente do chão para onde o jogador olha.
     * </ul>
     */
    @SubscribeEvent
    public static void onRightClickItem(PlayerInteractEvent.RightClickItem event) {
        ItemStack stack = event.getItemStack();
        if (!stack.is(Workshop.TONGS)) {
            return;
        }
        ItemStack piece = Workshop.held(stack);
        if (piece.isEmpty()) {
            if (event.getEntity() instanceof ServerPlayer player && pickFromGround(player, stack)) {
                event.setCanceled(true);
                event.setCancellationResult(InteractionResult.SUCCESS);
            }
            return;
        }
        event.setCanceled(true);
        event.setCancellationResult(InteractionResult.SUCCESS);
        if (!(event.getEntity() instanceof ServerPlayer player)) {
            return;
        }
        if (Workshop.isHot(piece, player.level())) {
            if (player.isShiftKeyDown()) {
                putOnGround(player, stack, piece);
            } else {
                WorkshopActions.say(player, "oldstories.workshop.still_hot", ChatFormatting.GOLD);
            }
            return;
        }
        Temperature.settle(piece, player.level());
        Workshop.hold(stack, ItemStack.EMPTY);
        player.getInventory().placeItemBackInInventory(piece);
    }

    /** A peça quente vai ao chão, parada, um passo à frente; não some com o tempo enquanto esfria. */
    private static void putOnGround(ServerPlayer player, ItemStack tongs, ItemStack piece) {
        net.minecraft.world.phys.Vec3 look = player.getLookAngle().multiply(1, 0, 1);
        look = look.lengthSqr() < 1.0E-4 ? net.minecraft.world.phys.Vec3.ZERO : look.normalize();
        net.minecraft.world.phys.Vec3 at = player.position().add(look.scale(1.1)).add(0, 0.3, 0);
        net.minecraft.world.entity.item.ItemEntity entity = new net.minecraft.world.entity.item.ItemEntity(
                player.level(), at.x, at.y, at.z, piece, 0, 0, 0);
        entity.setUnlimitedLifetime();
        entity.setPickUpDelay(20);
        player.level().addFreshEntity(entity);
        Workshop.hold(tongs, ItemStack.EMPTY);
        Workshop.tongsSound(player.level(), player.blockPosition());
        WorkshopActions.say(player, "oldstories.workshop.on_ground", ChatFormatting.GRAY);
    }

    /** Tenaz vazia: pega a peça de ferraria do chão mais perto da mira, a até 4 blocos. */
    private static boolean pickFromGround(ServerPlayer player, ItemStack tongs) {
        net.minecraft.world.phys.Vec3 eye = player.getEyePosition();
        net.minecraft.world.phys.Vec3 look = player.getLookAngle();
        net.minecraft.world.entity.item.ItemEntity best = null;
        double bestDot = 0.93;                               // dentro de uns 20° da mira
        for (net.minecraft.world.entity.item.ItemEntity e : player.level().getEntitiesOfClass(
                net.minecraft.world.entity.item.ItemEntity.class, player.getBoundingBox().inflate(4.0))) {
            ItemStack item = e.getItem();
            if (!item.is(Workshop.NESTABLE) && SmithMaterial.of(item) == null) {
                continue;
            }
            net.minecraft.world.phys.Vec3 to = e.position().add(0, 0.15, 0).subtract(eye);
            double dot = to.normalize().dot(look);
            if (to.length() <= 4.5 && dot > bestDot) {
                bestDot = dot;
                best = e;
            }
        }
        if (best == null) {
            return false;
        }
        ItemStack item = best.getItem();
        Workshop.hold(tongs, item.copyWithCount(1));
        if (item.getCount() > 1) {
            best.setItem(item.copyWithCount(item.getCount() - 1));
        } else {
            best.discard();
        }
        Workshop.tongsSound(player.level(), best.blockPosition());
        return true;
    }

    /** Peça quente no chão: ninguém pega pela mão (passando por cima); com a tenaz, sim. */
    @SubscribeEvent
    public static void onPickup(net.neoforged.neoforge.event.entity.player.ItemEntityPickupEvent.Pre event) {
        if (Workshop.isHot(event.getItemEntity().getItem(), event.getItemEntity().level())) {
            event.setCanPickup(net.neoforged.neoforge.common.util.TriState.FALSE);
        }
    }

    @SubscribeEvent
    public static void onLogout(PlayerEvent.PlayerLoggedOutEvent event) {
        if (event.getEntity() instanceof ServerPlayer player) {
            leave(player, false);
            DISMISSED.remove(player.getUUID());
            WARNED.remove(player.getUUID());
        }
    }

    @SubscribeEvent
    public static void onDeath(LivingDeathEvent event) {
        if (event.getEntity() instanceof ServerPlayer player) {
            leave(player, false);
        }
    }

    @SubscribeEvent
    public static void onChangeDimension(PlayerEvent.PlayerChangedDimensionEvent event) {
        if (event.getEntity() instanceof ServerPlayer player) {
            leave(player, false);
        }
    }

    @SubscribeEvent
    public static void onServerStopping(ServerStoppingEvent event) {
        SESSIONS.clear();
        DISMISSED.clear();
        WARNED.clear();
    }
}
