package com.oldstories.smithing;

import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.UUID;

import org.jetbrains.annotations.Nullable;

import com.oldstories.block.AnvilBlockEntity;
import com.oldstories.block.AssemblyBenchBlockEntity;
import com.oldstories.block.ForgeHearthBlockEntity;
import com.oldstories.block.IngotMoldBlockEntity;
import com.oldstories.entity.NpcEntity;
import com.oldstories.network.SyncRentalPayload;
import com.oldstories.player.PlayerStatsManager;
import com.oldstories.registry.ModDataComponents;

import net.minecraft.ChatFormatting;
import net.minecraft.core.BlockPos;
import net.minecraft.core.GlobalPos;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.item.component.ItemLore;
import net.minecraft.world.level.Level;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.neoforge.event.entity.item.ItemTossEvent;
import net.neoforged.neoforge.event.entity.player.PlayerEvent;
import net.neoforged.neoforge.event.tick.ServerTickEvent;
import net.neoforged.neoforge.network.PacketDistributor;

/**
 * O aluguel de oficina (docs/OFICIOS_FERRARIA.md seção 10, etapa O7). O ferreiro NPC tem oficinas registradas pelo
 * GM; no diálogo o jogador aluga, prorroga e tira do penhor ({@code forge_rent}, {@code forge_extend},
 * {@code forge_redeem}). O que está salvo mora em {@link RentalData}.
 *
 * <ul>
 * <li><b>Contrato:</b> um por jogador, numa oficina livre do NPC, pelo tempo do JSON contado no relógio do servidor.
 * Só ele usa a oficina enquanto o contrato vale, mesmo deslogado; os outros veem "Em uso por Fulano (faltam ~N
 * min)".
 * <li><b>Preço por ocupação:</b> o preço do JSON sobe com as oficinas do NPC que já estão alugadas. O tier do material
 * ainda não entra (o NPC não sabe o que a pessoa vai forjar).
 * <li><b>Ferramentas da casa:</b> ao entrar no modo oficina alugada, quem não tem tenaz ou martelo recebe os da casa
 * (componente {@code house_tool}); somem quando o contrato acaba, e jogadas fora somem na hora.
 * <li><b>Fim:</b> o que está na oficina (ninhos, bigorna, lingoteira, bancada, e a tenaz da casa) esfria na hora e
 * vai para o penhor; a oficina fica limpa e livre. O carvão fica com a casa.
 * <li><b>Penhor:</b> sai pagando a taxa ao NPC, ou volta sozinho ao alugar de novo com ele (a peça em obra direto
 * na bigorna, o cadinho no ninho, o resto no inventário).
 * </ul>
 */
public final class Rentals {
    private Rentals() {}

    private static final int TICK_EVERY = 20;

    // --- consultas

    public static GlobalPos where(Level level, BlockPos core) {
        return GlobalPos.of(level.dimension(), core.immutable());
    }

    /** O NPC que aluga esta oficina, ou null se ela não é de aluguel. */
    @Nullable
    public static ResourceLocation rentalOf(ServerLevel level, BlockPos core) {
        return RentalData.get(level.getServer()).rentalOf(where(level, core));
    }

    /** O contrato ativo do jogador (pode estar vencido há menos de um segundo, até o próximo tick). */
    @Nullable
    public static RentalData.Contract contract(ServerPlayer player) {
        return RentalData.get(player.server).contract(player.getUUID());
    }

    public static boolean hasContract(ServerPlayer player, @Nullable ResourceLocation npc) {
        RentalData.Contract c = contract(player);
        return c != null && (npc == null || c.npc.equals(npc));
    }

    public static boolean hasPawn(ServerPlayer player, ResourceLocation npc) {
        return !RentalData.get(player.server).pawnFrom(player.getUUID(), npc).isEmpty();
    }

    /**
     * A parte do aluguel no direito de uso (6.2): numa oficina de aluguel só entra quem tem o contrato dela. Null =
     * pode (ou a oficina não é de aluguel).
     */
    @Nullable
    public static Component denial(ServerPlayer player, ForgeHearthBlockEntity core) {
        ServerLevel level = (ServerLevel) core.getLevel();
        if (level == null) {
            return null;
        }
        RentalData data = RentalData.get(level.getServer());
        GlobalPos at = where(level, core.getBlockPos());
        if (data.rentalOf(at) == null) {
            return null;
        }
        RentalData.Contract here = data.contractAt(at);
        if (here == null) {
            return Component.translatable("oldstories.rental.need_contract");
        }
        if (!here.player.equals(player.getUUID())) {
            return Component.translatable("oldstories.rental.busy", here.playerName,
                    minutesLeft(here.remainingMs(System.currentTimeMillis())));
        }
        return null;
    }

    private static int minutesLeft(long ms) {
        return (int) Math.max(1L, (ms + 59_999L) / 60_000L);
    }

    private record Status(int total, int busy, @Nullable GlobalPos free, long soonestMs) {}

    private static Status status(MinecraftServer server, ResourceLocation npc) {
        RentalData data = RentalData.get(server);
        long now = System.currentTimeMillis();
        int busy = 0;
        GlobalPos free = null;
        long soonest = Long.MAX_VALUE;
        for (GlobalPos pos : data.workshops(npc)) {
            RentalData.Contract c = data.contractAt(pos);
            if (c != null) {
                busy++;
                soonest = Math.min(soonest, c.remainingMs(now));
            } else if (free == null) {
                free = pos;
            }
        }
        return new Status(data.workshops(npc).size(), busy, free, soonest);
    }

    /** O preço de agora do aluguel com o NPC (sobe com a ocupação). */
    public static int price(MinecraftServer server, ResourceLocation npc) {
        RentalDefinition def = RentalDefinition.get(npc);
        if (def == null) {
            return 0;
        }
        Status s = status(server, npc);
        return def.priceWith(s.busy(), s.total());
    }

    // --- o diálogo (placeholders)

    /**
     * Troca os marcadores do aluguel no texto de um diálogo com {@code npc}: {@code %rent_price%},
     * {@code %rent_minutes%}, {@code %rent_free%} (oficinas livres), {@code %rent_wait%} (minutos até vagar a
     * próxima), {@code %rent_left%} (minutos do contrato do jogador), {@code %extend_price%},
     * {@code %extend_minutes%}, {@code %pawn_fee%} e {@code %pawn_count%}.
     */
    public static String placeholders(String text, ServerPlayer player, NpcEntity npc) {
        if (!text.contains("%rent_") && !text.contains("%extend_") && !text.contains("%pawn_")) {
            return text;
        }
        ResourceLocation id = npc.getNpcId();
        RentalDefinition def = id == null ? null : RentalDefinition.get(id);
        if (def == null) {
            return text;
        }
        Status s = status(player.server, id);
        RentalData.Contract c = contract(player);
        long now = System.currentTimeMillis();
        return text.replace("%rent_price%", Integer.toString(def.priceWith(s.busy(), s.total())))
                .replace("%rent_minutes%", Integer.toString(Math.round(def.seconds() / 60F)))
                .replace("%rent_free%", Integer.toString(s.total() - s.busy()))
                .replace("%rent_wait%", Integer.toString(s.soonestMs() == Long.MAX_VALUE ? 0
                        : minutesLeft(s.soonestMs())))
                .replace("%rent_left%", Integer.toString(c == null ? 0 : minutesLeft(c.remainingMs(now))))
                .replace("%extend_price%", Integer.toString(def.extendPriceAt(c == null ? 0 : c.extensions)))
                .replace("%extend_minutes%", Integer.toString(Math.round(def.extendSeconds() / 60F)))
                .replace("%pawn_fee%", Integer.toString(def.pawnFee()))
                .replace("%pawn_count%", Integer.toString(
                        RentalData.get(player.server).pawnFrom(player.getUUID(), id).size()));
    }

    // --- alugar, prorrogar, tirar do penhor

    /** Aluga uma oficina livre do NPC. Avisa o motivo se não der; nada é cobrado nesse caso. */
    public static boolean rent(ServerPlayer player, ResourceLocation npc) {
        RentalDefinition def = RentalDefinition.get(npc);
        if (def == null) {
            say(player, "oldstories.rental.no_rental", ChatFormatting.RED);
            return false;
        }
        if (!com.oldstories.profession.ProfessionManager.has(player, WorkshopConfig.get().profession())) {
            say(player, "oldstories.workshop.need_profession", ChatFormatting.RED);
            return false;
        }
        RentalData data = RentalData.get(player.server);
        if (data.contract(player.getUUID()) != null) {
            say(player, "oldstories.rental.already", ChatFormatting.GOLD);
            return false;
        }
        Status s = status(player.server, npc);
        if (s.total() == 0) {
            say(player, "oldstories.rental.no_rental", ChatFormatting.RED);
            return false;
        }
        if (s.free() == null) {
            player.sendSystemMessage(Component.translatable("oldstories.rental.full", minutesLeft(s.soonestMs()))
                    .withStyle(ChatFormatting.GOLD));
            return false;
        }
        int price = def.priceWith(s.busy(), s.total());
        if (!PlayerStatsManager.spendCoins(player, price)) {
            player.sendSystemMessage(Component.translatable("oldstories.rental.no_money", price)
                    .withStyle(ChatFormatting.RED));
            return false;
        }
        GlobalPos at = s.free();
        data.open(player.getUUID(), player.getGameProfile().getName(), npc, at,
                System.currentTimeMillis() + def.seconds() * 1000L);
        BlockPos p = at.pos();
        player.sendSystemMessage(Component.translatable("oldstories.rental.rented", Math.round(def.seconds() / 60F),
                p.getX() + " " + p.getY() + " " + p.getZ(), price).withStyle(ChatFormatting.GREEN));
        returnPawn(player, npc, at);
        sync(player);
        return true;
    }

    /** Compra mais tempo no contrato ativo com este NPC (cada prorrogação custa mais que a anterior). */
    public static boolean extend(ServerPlayer player, ResourceLocation npc) {
        RentalDefinition def = RentalDefinition.get(npc);
        RentalData data = RentalData.get(player.server);
        RentalData.Contract c = data.contract(player.getUUID());
        if (def == null || c == null || !c.npc.equals(npc)) {
            say(player, "oldstories.rental.no_contract", ChatFormatting.RED);
            return false;
        }
        int price = def.extendPriceAt(c.extensions);
        if (!PlayerStatsManager.spendCoins(player, price)) {
            player.sendSystemMessage(Component.translatable("oldstories.rental.no_money", price)
                    .withStyle(ChatFormatting.RED));
            return false;
        }
        c.endsAt = Math.max(c.endsAt, System.currentTimeMillis()) + def.extendSeconds() * 1000L;
        c.extensions++;
        c.lastWarning = Integer.MAX_VALUE;
        data.markChanged();
        player.sendSystemMessage(Component.translatable("oldstories.rental.extended",
                Math.round(def.extendSeconds() / 60F), price,
                minutesLeft(c.remainingMs(System.currentTimeMillis()))).withStyle(ChatFormatting.GREEN));
        sync(player);
        return true;
    }

    /** Paga a taxa e leva o que o NPC guarda no penhor para o inventário. */
    public static boolean redeem(ServerPlayer player, ResourceLocation npc) {
        RentalDefinition def = RentalDefinition.get(npc);
        RentalData data = RentalData.get(player.server);
        if (def == null || data.pawnFrom(player.getUUID(), npc).isEmpty()) {
            say(player, "oldstories.rental.no_pawn", ChatFormatting.GRAY);
            return false;
        }
        if (!com.oldstories.profession.ProfessionManager.has(player, WorkshopConfig.get().profession())) {
            say(player, "oldstories.rental.pawn_need_profession", ChatFormatting.RED);   // 14: só com o ofício
            return false;
        }
        if (!PlayerStatsManager.spendCoins(player, def.pawnFee())) {
            player.sendSystemMessage(Component.translatable("oldstories.rental.no_money", def.pawnFee())
                    .withStyle(ChatFormatting.RED));
            return false;
        }
        List<ItemStack> items = data.takePawn(player.getUUID(), npc);
        for (ItemStack stack : items) {
            give(player, stack);
        }
        player.sendSystemMessage(Component.translatable("oldstories.rental.redeemed", items.size(), def.pawnFee())
                .withStyle(ChatFormatting.GREEN));
        return true;
    }

    /**
     * Ao alugar de novo com o mesmo NPC, o penhor volta sozinho: a primeira peça em obra vai para a bigorna, cadinhos
     * vão para os ninhos vazios, e o resto (ou o que não couber) para o inventário.
     */
    private static void returnPawn(ServerPlayer player, ResourceLocation npc, GlobalPos at) {
        RentalData data = RentalData.get(player.server);
        if (data.pawnFrom(player.getUUID(), npc).isEmpty()) {
            return;
        }
        List<ItemStack> items = data.takePawn(player.getUUID(), npc);
        ServerLevel level = player.server.getLevel(at.dimension());
        ForgeHearthBlockEntity core = level == null ? null : ForgeHearthBlockEntity.core(level, at.pos());
        Map<Station, BlockPos> positions = core == null ? Map.of() : Workshop.stationPositions(core);
        List<BlockPos> nests = core == null ? List.of() : core.row();
        int nestIndex = 0;
        for (ItemStack stack : items) {
            boolean placed = false;
            if (Workpiece.of(stack) != null && positions.containsKey(Station.ANVIL)
                    && level.getBlockEntity(positions.get(Station.ANVIL)) instanceof AnvilBlockEntity anvil
                    && anvil.piece().isEmpty()) {
                anvil.setPiece(stack);
                placed = true;
            } else if (CrucibleContents.of(stack) != null && level != null) {
                while (!placed && nestIndex < nests.size()) {
                    if (level.getBlockEntity(nests.get(nestIndex++)) instanceof ForgeHearthBlockEntity block
                            && block.nest().isEmpty()) {
                        block.setNest(stack);
                        placed = true;
                    }
                }
            }
            if (!placed) {
                give(player, stack);
            }
        }
        player.sendSystemMessage(Component.translatable("oldstories.rental.pawn_back", items.size())
                .withStyle(ChatFormatting.GRAY));
    }

    // --- o fim do contrato

    /** O contrato acabou (tempo ou comando de GM): tudo esfria e vai para o penhor, e a oficina fica livre. */
    public static void expire(MinecraftServer server, RentalData.Contract c) {
        RentalData data = RentalData.get(server);
        data.close(c.player);
        int pawned = 0;
        ServerLevel level = server.getLevel(c.core.dimension());
        ForgeHearthBlockEntity core = level == null ? null : ForgeHearthBlockEntity.core(level, c.core.pos());
        if (core != null) {
            for (BlockPos p : core.row()) {
                if (level.getBlockEntity(p) instanceof ForgeHearthBlockEntity block && !block.nest().isEmpty()) {
                    pawned += pawn(data, c, level, block.nest());
                    block.setNest(ItemStack.EMPTY);
                }
            }
            for (Map.Entry<Station, BlockPos> e : Workshop.stationPositions(core).entrySet()) {
                switch (e.getKey()) {
                    case ANVIL -> {
                        if (level.getBlockEntity(e.getValue()) instanceof AnvilBlockEntity anvil
                                && !anvil.piece().isEmpty()) {
                            pawned += pawn(data, c, level, anvil.piece());
                            anvil.setPiece(ItemStack.EMPTY);
                        }
                    }
                    case MOLD -> {
                        if (level.getBlockEntity(e.getValue()) instanceof IngotMoldBlockEntity mold && !mold.isEmpty()) {
                            pawned += pawn(data, c, level, mold.take());
                        }
                    }
                    case BENCH -> {
                        if (level.getBlockEntity(e.getValue()) instanceof AssemblyBenchBlockEntity bench) {
                            for (int i = 0; i < AssemblyBenchBlockEntity.SLOTS; i++) {
                                if (!bench.get(i).isEmpty()) {
                                    pawned += pawn(data, c, level, bench.get(i));
                                    bench.set(i, ItemStack.EMPTY);
                                }
                            }
                        }
                    }
                    default -> { }
                }
            }
            if (core.user() != null && core.user().equals(c.player)) {
                core.setUser(null, "");
            }
        }
        ServerPlayer player = server.getPlayerList().getPlayer(c.player);
        if (player != null) {
            if (core != null && WorkshopSessions.isUsing(player.getUUID(), core.getLevel(), core.getBlockPos())) {
                WorkshopSessions.leave(player, false);
            }
            pawned += takeHouseTools(player, data);
            player.level().playSound(null, player.blockPosition(), SoundEvents.BELL_BLOCK, SoundSource.PLAYERS,
                    0.8F, 0.8F);
            player.sendSystemMessage((pawned > 0
                    ? Component.translatable("oldstories.rental.expired_pawn", pawned)
                    : Component.translatable("oldstories.rental.expired")).withStyle(ChatFormatting.GOLD));
            sync(player);
        }
    }

    /** Uma peça vai para o penhor: esfria na hora (fica com a forma e a tensão que tinha). Devolve 1. */
    private static int pawn(RentalData data, RentalData.Contract c, Level level, ItemStack stack) {
        ItemStack cold = stack.copy();
        cold.remove(ModDataComponents.TEMPERATURE.get());
        ItemStack held = Workshop.held(cold);
        if (!held.isEmpty()) {                               // tenaz com peça: as duas coisas separadas
            Workshop.hold(cold, ItemStack.EMPTY);
            pawn(data, c, level, held);
        }
        data.addPawn(c.player, c.npc, cold);
        return 1;
    }

    // --- ferramentas da casa

    /**
     * Ao entrar no modo oficina de uma oficina alugada: quem não tem tenaz ou martelo recebe os da casa. Chamado por
     * {@link WorkshopSessions#enter} antes de arrumar a hotbar.
     */
    public static void lendTools(ServerPlayer player, ForgeHearthBlockEntity core) {
        RentalData.Contract c = contract(player);
        if (c == null || core.getLevel() == null || !c.core.equals(where(core.getLevel(), core.getBlockPos()))) {
            return;
        }
        RentalDefinition def = RentalDefinition.get(c.npc);
        if (def == null) {
            return;
        }
        boolean lent = false;
        for (ResourceLocation id : def.houseTools()) {
            Item item = BuiltInRegistries.ITEM.get(id);
            if (item == Items.AIR) {
                continue;
            }
            ItemStack tool = new ItemStack(item);
            boolean has = player.getInventory().items.stream().anyMatch(s -> !s.isEmpty()
                    && ((tool.is(Workshop.TONGS) && s.is(Workshop.TONGS))
                    || (tool.is(Workshop.HAMMERS) && s.is(Workshop.HAMMERS)) || s.is(item)));
            if (has) {
                continue;
            }
            tool.set(ModDataComponents.HOUSE_TOOL.get(), c.npc);
            tool.set(net.minecraft.core.component.DataComponents.LORE, new ItemLore(List.of(
                    Component.translatable("oldstories.rental.house_tool").withStyle(ChatFormatting.GRAY))));
            player.getInventory().add(tool);
            lent = true;
        }
        if (lent) {
            say(player, "oldstories.rental.lent", ChatFormatting.GRAY);
        }
    }

    /** Tira as ferramentas da casa do inventário; a peça que a tenaz da casa segurava vai para o penhor. */
    private static int takeHouseTools(ServerPlayer player, RentalData data) {
        int pawned = 0;
        var items = player.getInventory().items;
        for (int i = 0; i < items.size(); i++) {
            ItemStack stack = items.get(i);
            ResourceLocation npc = stack.get(ModDataComponents.HOUSE_TOOL.get());
            if (npc == null) {
                continue;
            }
            ItemStack held = Workshop.held(stack);
            if (!held.isEmpty()) {
                ItemStack cold = held.copy();
                cold.remove(ModDataComponents.TEMPERATURE.get());
                data.addPawn(player.getUUID(), npc, cold);
                pawned++;
            }
            items.set(i, ItemStack.EMPTY);
        }
        if (player.containerMenu != null) {
            ItemStack carried = player.containerMenu.getCarried();
            if (carried.has(ModDataComponents.HOUSE_TOOL.get())) {
                player.containerMenu.setCarried(ItemStack.EMPTY);
            }
        }
        player.getInventory().setChanged();
        return pawned;
    }

    // --- relógio e HUD

    public static void sync(ServerPlayer player) {
        RentalData.Contract c = contract(player);
        PacketDistributor.sendToPlayer(player, c == null ? SyncRentalPayload.NONE
                : new SyncRentalPayload(c.remainingMs(System.currentTimeMillis())));
    }

    @SubscribeEvent
    public static void onServerTick(ServerTickEvent.Post event) {
        MinecraftServer server = event.getServer();
        if (server.getTickCount() % TICK_EVERY != 0) {
            return;
        }
        RentalData data = RentalData.get(server);
        long now = System.currentTimeMillis();
        for (RentalData.Contract c : data.contracts()) {
            long left = c.remainingMs(now);
            if (left <= 0L) {
                expire(server, c);
                continue;
            }
            ServerPlayer player = server.getPlayerList().getPlayer(c.player);
            if (player == null) {
                continue;
            }
            warn(player, c, left);
            if (server.getTickCount() % (TICK_EVERY * 5) == 0) {
                sync(player);                                // o cliente conta sozinho; isto só acerta o relógio
            }
        }
    }

    private static void warn(ServerPlayer player, RentalData.Contract c, long leftMs) {
        RentalDefinition def = RentalDefinition.get(c.npc);
        if (def == null) {
            return;
        }
        int left = (int) (leftMs / 1000L);
        List<Integer> marks = new ArrayList<>(def.warnings());
        marks.add(def.bellAt());
        for (int mark : marks) {
            if (left <= mark && c.lastWarning > mark) {
                c.lastWarning = mark;
                boolean bell = mark == def.bellAt();
                player.level().playSound(null, player.blockPosition(),
                        bell ? SoundEvents.BELL_BLOCK : SoundEvents.NOTE_BLOCK_BELL.value(), SoundSource.PLAYERS,
                        bell ? 0.7F : 0.5F, bell ? 1.2F : 1.6F);
                Component text = mark >= 60
                        ? Component.translatable("oldstories.rental.warn_minutes", Math.round(mark / 60F))
                        : Component.translatable("oldstories.rental.warn_seconds", mark);
                player.displayClientMessage(text.copy().withStyle(mark <= 30 ? ChatFormatting.RED
                        : ChatFormatting.GOLD), true);
                sync(player);
            }
        }
    }

    @SubscribeEvent
    public static void onLogin(PlayerEvent.PlayerLoggedInEvent event) {
        if (!(event.getEntity() instanceof ServerPlayer player)) {
            return;
        }
        RentalData data = RentalData.get(player.server);
        if (data.contract(player.getUUID()) == null) {
            int pawned = takeHouseTools(player, data);        // venceu com ele fora do jogo
            if (pawned > 0 || !data.pawn(player.getUUID()).isEmpty()) {
                player.sendSystemMessage(Component.translatable("oldstories.rental.pawn_waiting",
                        data.pawn(player.getUUID()).size()).withStyle(ChatFormatting.GOLD));
            }
        }
        sync(player);
    }

    /** Ferramenta da casa não sai da oficina: jogada fora, some. */
    @SubscribeEvent
    public static void onToss(ItemTossEvent event) {
        if (event.getEntity().getItem().has(ModDataComponents.HOUSE_TOOL.get())) {
            event.setCanceled(true);                         // cancelado, o item não entra no mundo
        }
    }

    // --- GM

    /** GM: põe quanto falta no contrato do jogador (0 = vence no próximo segundo). */
    public static boolean setRemaining(ServerPlayer player, int seconds) {
        RentalData data = RentalData.get(player.server);
        RentalData.Contract c = data.contract(player.getUUID());
        if (c == null) {
            return false;
        }
        c.endsAt = System.currentTimeMillis() + seconds * 1000L;
        c.lastWarning = Integer.MAX_VALUE;
        data.markChanged();
        sync(player);
        return true;
    }

    @Nullable
    public static UUID renterAt(ServerLevel level, BlockPos core) {
        RentalData.Contract c = RentalData.get(level.getServer()).contractAt(where(level, core));
        return c == null ? null : c.player;
    }

    // --- uso interno

    private static void give(ServerPlayer player, ItemStack stack) {
        if (!player.getInventory().add(stack) && !stack.isEmpty()) {
            player.drop(stack, false);
        }
    }

    private static void say(ServerPlayer player, String key, ChatFormatting color) {
        player.displayClientMessage(Component.translatable(key).withStyle(color), true);
    }
}
