package com.oldstories.smithing;

import java.util.List;

import org.jetbrains.annotations.Nullable;

import com.oldstories.player.Cues;
import com.oldstories.OldStories;
import com.oldstories.block.ForgeHearthBlock;
import com.oldstories.block.ForgeHearthBlockEntity;
import com.oldstories.profession.ProfessionManager;
import com.oldstories.registry.ModDataComponents;

import net.minecraft.core.BlockPos;
import net.minecraft.core.registries.Registries;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.tags.TagKey;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.component.ItemContainerContents;
import net.minecraft.world.level.Level;

/**
 * As regras comuns da oficina (docs/OFICIOS_FERRARIA.md seções 6 e 7): de qual núcleo um bloco é, quem pode usar,
 * a peça quente e a tenaz. Os blocos chamam daqui; o modo oficina mora em {@link WorkshopSessions}.
 */
public final class Workshop {
    private Workshop() {}

    // --- tags de item (data/oldstories/tags/item/)

    public static final TagKey<Item> TONGS = itemTag("forge_tongs");
    public static final TagKey<Item> HAMMERS = itemTag("forge_hammers");
    /** O que abastece o braseiro (carvão, carvão vegetal). */
    public static final TagKey<Item> FUEL = itemTag("forge_fuel");
    /** O que acende o braseiro (isqueiro, bola de fogo). */
    public static final TagKey<Item> IGNITERS = itemTag("forge_igniters");
    /** O que pousa no ninho do braseiro: a peça, o lingote, o cadinho. */
    public static final TagKey<Item> NESTABLE = itemTag("hearth_nestable");

    private static TagKey<Item> itemTag(String name) {
        return TagKey.create(Registries.ITEM, ResourceLocation.fromNamespaceAndPath(OldStories.MODID, name));
    }

    // --- de qual núcleo

    /**
     * O núcleo a que o bloco em {@code pos} está ligado: o da fileira de braseiro mais próxima, contando até
     * {@code link_radius} blocos (em cubo) de qualquer bloco da fileira. Null se não há braseiro por perto. Para um
     * braseiro, é o da própria fileira.
     */
    @Nullable
    public static ForgeHearthBlockEntity coreFor(Level level, BlockPos pos) {
        if (level.getBlockState(pos).getBlock() instanceof ForgeHearthBlock) {
            return ForgeHearthBlockEntity.core(level, pos);
        }
        int r = WorkshopConfig.get().linkRadius();
        BlockPos best = null;
        int bestDistance = Integer.MAX_VALUE;
        for (BlockPos p : BlockPos.betweenClosed(pos.offset(-r, -r, -r), pos.offset(r, r, r))) {
            if (level.getBlockState(p).getBlock() instanceof ForgeHearthBlock) {
                int d = (int) p.distSqr(pos);
                if (d < bestDistance) {
                    bestDistance = d;
                    best = p.immutable();
                }
            }
        }
        return best == null ? null : ForgeHearthBlockEntity.core(level, best);
    }

    /** Os blocos de oficina ligados a {@code core} (sem contar o braseiro), como bits de {@link Station}. */
    public static int stations(ForgeHearthBlockEntity core) {
        return bits(stationPositions(core));
    }

    /** Os bits de {@link Station} de um mapa de posições (o braseiro sempre conta). */
    public static int bits(java.util.Map<Station, BlockPos> positions) {
        int found = Station.HEARTH.bit();
        for (Station station : positions.keySet()) {
            found |= station.bit();
        }
        return found;
    }

    /** Onde está cada estação ligada a {@code core} (a primeira achada de cada tipo; sem o braseiro). */
    public static java.util.Map<Station, BlockPos> stationPositions(ForgeHearthBlockEntity core) {
        java.util.Map<Station, BlockPos> found = new java.util.EnumMap<>(Station.class);
        Level level = core.getLevel();
        if (level == null) {
            return found;
        }
        int r = WorkshopConfig.get().linkRadius();
        List<BlockPos> row = core.row();
        java.util.Set<BlockPos> seen = new java.util.HashSet<>();
        for (BlockPos hearth : row) {
            for (BlockPos p : BlockPos.betweenClosed(hearth.offset(-r, -r, -r), hearth.offset(r, r, r))) {
                Station station = Station.of(level.getBlockState(p));
                if (station == null || station == Station.HEARTH || found.containsKey(station)
                        || !seen.add(p.immutable())) {
                    continue;
                }
                ForgeHearthBlockEntity linked = coreFor(level, p);
                if (linked == core) {
                    found.put(station, p.immutable());
                }
            }
        }
        return found;
    }

    // --- quem pode usar (6.2)

    /** Por que não pode: o que falta ({@code shown}), ou um cadeado e o nome de quem manda ali ({@code label}). */
    public record Denial(ItemStack shown, Component label) {
        static Denial locked(Component who) {
            return new Denial(ItemStack.EMPTY, who);
        }

        void tell(ServerPlayer player, BlockPos at) {
            Cues.refuse(player, at, shown, label);
        }
    }

    /** Por que o jogador não pode usar a oficina agora, ou null se pode. */
    @Nullable
    public static Denial denial(ServerPlayer player, ForgeHearthBlockEntity core) {
        WorkshopConfig config = WorkshopConfig.get();
        if (!ProfessionManager.has(player, config.profession())) {
            return new Denial(new ItemStack(Smithing.item("smith_hammer")), Component.empty());
        }
        if (core.owner() != null && !core.owner().equals(player.getUUID())) {
            return Denial.locked(Component.literal(core.ownerName()));
        }
        Denial rental = Rentals.denial(player, core);     // oficina de aluguel: só quem tem o contrato (O7)
        if (rental != null) {
            return rental;
        }
        if (core.user() != null && !core.user().equals(player.getUUID())) {
            return Denial.locked(Component.literal(core.userName()));
        }
        return null;
    }

    /**
     * O jogador vai usar um bloco ligado a {@code core}: confere o direito de uso (o cadeado aparece se não pode) e põe
     * o jogador no modo oficina deste núcleo, se ainda não estiver. Uma oficina atende uma pessoa por vez.
     */
    public static boolean claim(ServerPlayer player, ForgeHearthBlockEntity core) {
        Denial denied = denial(player, core);
        if (denied != null) {
            denied.tell(player, core.getBlockPos());
            return false;
        }
        if (!WorkshopSessions.isUsing(player.getUUID(), player.level(), core.getBlockPos())) {
            WorkshopSessions.enter(player, core);
        }
        WorkshopSessions.touch(player);
        return true;
    }

    /** O núcleo do bloco em {@code pos} com o direito de uso já conferido, ou null (e o aviso já foi dado). */
    @Nullable
    public static ForgeHearthBlockEntity claimAt(ServerPlayer player, BlockPos pos) {
        ForgeHearthBlockEntity core = coreFor(player.level(), pos);
        if (core == null) {
            Cues.refuse(player, pos, Station.HEARTH.icon());
            return null;
        }
        return claim(player, core) ? core : null;
    }

    // --- a peça quente (7)

    public static boolean isHot(ItemStack stack, Level level) {
        return Temperature.of(stack, level) > WorkshopConfig.get().piece().hotAbove();
    }

    /** Pegou metal quente sem a tenaz: queima de leve, e a peça fica onde estava. */
    public static void burn(ServerPlayer player) {
        player.hurt(player.damageSources().hotFloor(), WorkshopConfig.get().piece().burnDamage());
        player.level().playSound(null, player.blockPosition(), SoundEvents.FIRE_EXTINGUISH, SoundSource.PLAYERS,
                0.4F, 1.6F);
        Cues.refuse(player, null, Smithing.item("smith_tongs"));
    }

    // --- a tenaz

    /** A peça presa na tenaz (cópia), ou vazio. */
    public static ItemStack held(ItemStack tongs) {
        ItemContainerContents contents = tongs.get(ModDataComponents.HELD_PIECE.get());
        if (contents == null) {
            return ItemStack.EMPTY;
        }
        return contents.stream().filter(s -> !s.isEmpty()).findFirst().orElse(ItemStack.EMPTY);
    }

    public static void hold(ItemStack tongs, ItemStack piece) {
        if (piece.isEmpty()) {
            tongs.remove(ModDataComponents.HELD_PIECE.get());
        } else {
            tongs.set(ModDataComponents.HELD_PIECE.get(), ItemContainerContents.fromItems(List.of(piece)));
        }
    }

    // --- a tenaz automática (revisão O5b)

    /** O slot da hotbar com a tenaz (a que segura uma peça vem antes), ou -1. */
    public static int hotbarTongsSlot(net.minecraft.world.entity.player.Player player) {
        int any = -1;
        for (int i = 0; i < net.minecraft.world.entity.player.Inventory.getSelectionSize(); i++) {
            ItemStack stack = player.getInventory().items.get(i);
            if (stack.is(TONGS)) {
                if (!held(stack).isEmpty()) {
                    return i;
                }
                if (any < 0) {
                    any = i;
                }
            }
        }
        return any;
    }

    /** A tenaz que o jogador tem no inventário (a que segura uma peça vem antes), ou vazio. Para o próximo passo. */
    public static ItemStack anyTongs(net.minecraft.world.entity.player.Player player) {
        ItemStack any = ItemStack.EMPTY;
        for (ItemStack stack : player.getInventory().items) {
            if (stack.is(TONGS)) {
                if (!held(stack).isEmpty()) {
                    return stack;
                }
                if (any.isEmpty()) {
                    any = stack;
                }
            }
        }
        return any;
    }

    /**
     * Tenaz automática: no modo oficina, com a mão vazia, a tenaz da hotbar vai para a mão quando o clique precisa
     * dela. {@code use(tenaz)} decide se precisa (ela segura algo para pousar, ou o lugar tem peça quente). Devolve a
     * tenaz já na mão (o slot escolhido muda e o cliente é avisado), ou vazio.
     */
    public static ItemStack autoTongs(ServerPlayer player, java.util.function.Predicate<ItemStack> use) {
        if (!WorkshopSessions.isActive(player) || !player.getMainHandItem().isEmpty()) {
            return ItemStack.EMPTY;
        }
        int slot = hotbarTongsSlot(player);
        if (slot < 0) {
            return ItemStack.EMPTY;
        }
        ItemStack tongs = player.getInventory().items.get(slot);
        if (!use.test(tongs)) {
            return ItemStack.EMPTY;
        }
        player.getInventory().selected = slot;
        player.connection.send(new net.minecraft.network.protocol.game.ClientboundSetCarriedItemPacket(slot));
        return tongs;
    }

    /**
     * A tenaz automática para pousar: se ela segura algo e o lugar está vazio. <b>Pegar</b> peça quente continua
     * pedindo a tenaz na mão: a mão vazia queima (pedido do usuário depois do teste da O5b).
     */
    public static ItemStack autoTongsFor(ServerPlayer player, ItemStack slot) {
        return autoTongs(player, tongs -> !held(tongs).isEmpty() && slot.isEmpty());
    }

    public static void tongsSound(Level level, BlockPos pos) {
        level.playSound(null, pos, SoundEvents.CHAIN_PLACE, SoundSource.BLOCKS, 0.5F, 1.4F);
    }
}
