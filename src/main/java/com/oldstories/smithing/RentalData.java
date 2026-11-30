package com.oldstories.smithing;

import java.util.ArrayList;
import java.util.HashMap;
import java.util.LinkedHashMap;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.UUID;

import org.jetbrains.annotations.Nullable;

import net.minecraft.core.BlockPos;
import net.minecraft.core.GlobalPos;
import net.minecraft.core.HolderLookup;
import net.minecraft.core.registries.Registries;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.nbt.ListTag;
import net.minecraft.nbt.NbtUtils;
import net.minecraft.nbt.Tag;
import net.minecraft.resources.ResourceKey;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.MinecraftServer;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.saveddata.SavedData;

/**
 * O que o aluguel de oficina guarda no mundo ({@code data/oldstories_forge_rentals.dat}, na dimensão principal,
 * docs/OFICIOS_FERRARIA.md seção 10):
 * <ul>
 * <li>as <b>oficinas de cada NPC</b> (a posição do núcleo, que o GM liga);
 * <li>os <b>contratos</b> ativos, um por jogador, com o fim no relógio do servidor (milissegundos de verdade: lag não
 * come tempo e o relógio não para com o jogador fora do jogo);
 * <li>o <b>penhor</b> de cada jogador: as peças que ficaram na oficina quando o tempo acabou, com o NPC que as guarda.
 * Fica aqui, e não no anexo do jogador, porque o contrato pode vencer com ele deslogado.
 * </ul>
 */
public final class RentalData extends SavedData {
    private static final String NAME = "oldstories_forge_rentals";

    public static final class Contract {
        public final UUID player;
        public final String playerName;
        public final ResourceLocation npc;
        public final GlobalPos core;
        public long endsAt;
        public int extensions;
        /** O último aviso já dado (segundos que faltavam), para não repetir. */
        public int lastWarning = Integer.MAX_VALUE;

        Contract(UUID player, String playerName, ResourceLocation npc, GlobalPos core, long endsAt, int extensions) {
            this.player = player;
            this.playerName = playerName;
            this.npc = npc;
            this.core = core;
            this.endsAt = endsAt;
            this.extensions = extensions;
        }

        public long remainingMs(long now) {
            return Math.max(0L, endsAt - now);
        }
    }

    public record Pawned(ResourceLocation npc, ItemStack stack) {}

    private final Map<ResourceLocation, Set<GlobalPos>> workshops = new LinkedHashMap<>();
    private final Map<UUID, Contract> contracts = new LinkedHashMap<>();
    private final Map<UUID, List<Pawned>> pawns = new HashMap<>();

    public static RentalData get(MinecraftServer server) {
        return server.overworld().getDataStorage()
                .computeIfAbsent(new SavedData.Factory<>(RentalData::new, RentalData::load), NAME);
    }

    // --- oficinas

    public Set<GlobalPos> workshops(ResourceLocation npc) {
        return workshops.getOrDefault(npc, Set.of());
    }

    /** O NPC que aluga a oficina deste núcleo, ou null (não é de aluguel). */
    @Nullable
    public ResourceLocation rentalOf(GlobalPos core) {
        for (Map.Entry<ResourceLocation, Set<GlobalPos>> e : workshops.entrySet()) {
            if (e.getValue().contains(core)) {
                return e.getKey();
            }
        }
        return null;
    }

    /** Liga o núcleo ao NPC (null = deixa de ser de aluguel). */
    public void setRental(GlobalPos core, @Nullable ResourceLocation npc) {
        workshops.values().forEach(set -> set.remove(core));
        workshops.values().removeIf(Set::isEmpty);
        if (npc != null) {
            workshops.computeIfAbsent(npc, k -> new LinkedHashSet<>()).add(core);
        }
        setDirty();
    }

    // --- contratos

    @Nullable
    public Contract contract(UUID player) {
        return contracts.get(player);
    }

    @Nullable
    public Contract contractAt(GlobalPos core) {
        for (Contract c : contracts.values()) {
            if (c.core.equals(core)) {
                return c;
            }
        }
        return null;
    }

    public List<Contract> contracts() {
        return List.copyOf(contracts.values());
    }

    public Contract open(UUID player, String name, ResourceLocation npc, GlobalPos core, long endsAt) {
        Contract c = new Contract(player, name, npc, core, endsAt, 0);
        contracts.put(player, c);
        setDirty();
        return c;
    }

    public void close(UUID player) {
        if (contracts.remove(player) != null) {
            setDirty();
        }
    }

    // --- penhor

    public List<Pawned> pawn(UUID player) {
        return pawns.getOrDefault(player, List.of());
    }

    public List<ItemStack> pawnFrom(UUID player, ResourceLocation npc) {
        List<ItemStack> out = new ArrayList<>();
        for (Pawned p : pawn(player)) {
            if (p.npc().equals(npc)) {
                out.add(p.stack());
            }
        }
        return out;
    }

    public void addPawn(UUID player, ResourceLocation npc, ItemStack stack) {
        if (stack.isEmpty()) {
            return;
        }
        pawns.computeIfAbsent(player, k -> new ArrayList<>()).add(new Pawned(npc, stack.copy()));
        setDirty();
    }

    /** Tira do penhor tudo o que o NPC guarda para o jogador e devolve. */
    public List<ItemStack> takePawn(UUID player, ResourceLocation npc) {
        List<Pawned> list = pawns.get(player);
        List<ItemStack> out = new ArrayList<>();
        if (list == null) {
            return out;
        }
        list.removeIf(p -> {
            if (p.npc().equals(npc)) {
                out.add(p.stack());
                return true;
            }
            return false;
        });
        if (list.isEmpty()) {
            pawns.remove(player);
        }
        setDirty();
        return out;
    }

    public void markChanged() {
        setDirty();
    }

    // --- salvar

    @Override
    public CompoundTag save(CompoundTag tag, HolderLookup.Provider registries) {
        CompoundTag shops = new CompoundTag();
        workshops.forEach((npc, set) -> {
            ListTag list = new ListTag();
            set.forEach(pos -> list.add(writePos(pos)));
            shops.put(npc.toString(), list);
        });
        tag.put("workshops", shops);

        ListTag contractList = new ListTag();
        for (Contract c : contracts.values()) {
            CompoundTag t = new CompoundTag();
            t.putUUID("player", c.player);
            t.putString("name", c.playerName);
            t.putString("npc", c.npc.toString());
            t.put("core", writePos(c.core));
            t.putLong("ends_at", c.endsAt);
            t.putInt("extensions", c.extensions);
            contractList.add(t);
        }
        tag.put("contracts", contractList);

        CompoundTag pawnTag = new CompoundTag();
        pawns.forEach((player, list) -> {
            ListTag items = new ListTag();
            for (Pawned p : list) {
                CompoundTag t = new CompoundTag();
                t.putString("npc", p.npc().toString());
                t.put("item", p.stack().save(registries));
                items.add(t);
            }
            pawnTag.put(player.toString(), items);
        });
        tag.put("pawns", pawnTag);
        return tag;
    }

    private static RentalData load(CompoundTag tag, HolderLookup.Provider registries) {
        RentalData data = new RentalData();
        CompoundTag shops = tag.getCompound("workshops");
        for (String key : shops.getAllKeys()) {
            ResourceLocation npc = ResourceLocation.tryParse(key);
            if (npc == null) {
                continue;
            }
            Set<GlobalPos> set = new LinkedHashSet<>();
            for (Tag t : shops.getList(key, Tag.TAG_COMPOUND)) {
                GlobalPos pos = readPos((CompoundTag) t);
                if (pos != null) {
                    set.add(pos);
                }
            }
            if (!set.isEmpty()) {
                data.workshops.put(npc, set);
            }
        }
        for (Tag raw : tag.getList("contracts", Tag.TAG_COMPOUND)) {
            CompoundTag t = (CompoundTag) raw;
            ResourceLocation npc = ResourceLocation.tryParse(t.getString("npc"));
            GlobalPos core = readPos(t.getCompound("core"));
            if (npc == null || core == null || !t.hasUUID("player")) {
                continue;
            }
            UUID player = t.getUUID("player");
            data.contracts.put(player, new Contract(player, t.getString("name"), npc, core, t.getLong("ends_at"),
                    t.getInt("extensions")));
        }
        CompoundTag pawnTag = tag.getCompound("pawns");
        for (String key : pawnTag.getAllKeys()) {
            UUID player;
            try {
                player = UUID.fromString(key);
            } catch (IllegalArgumentException e) {
                continue;
            }
            List<Pawned> list = new ArrayList<>();
            for (Tag raw : pawnTag.getList(key, Tag.TAG_COMPOUND)) {
                CompoundTag t = (CompoundTag) raw;
                ResourceLocation npc = ResourceLocation.tryParse(t.getString("npc"));
                ItemStack stack = ItemStack.parseOptional(registries, t.getCompound("item"));
                if (npc != null && !stack.isEmpty()) {
                    list.add(new Pawned(npc, stack));
                }
            }
            if (!list.isEmpty()) {
                data.pawns.put(player, list);
            }
        }
        return data;
    }

    private static CompoundTag writePos(GlobalPos pos) {
        CompoundTag t = new CompoundTag();
        t.putString("dimension", pos.dimension().location().toString());
        t.put("pos", NbtUtils.writeBlockPos(pos.pos()));
        return t;
    }

    @Nullable
    private static GlobalPos readPos(CompoundTag t) {
        ResourceLocation dimension = ResourceLocation.tryParse(t.getString("dimension"));
        BlockPos pos = NbtUtils.readBlockPos(t, "pos").orElse(null);
        if (dimension == null || pos == null) {
            return null;
        }
        return GlobalPos.of(ResourceKey.create(Registries.DIMENSION, dimension), pos);
    }
}
