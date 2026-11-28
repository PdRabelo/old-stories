package com.oldstories.story;

import java.util.Collections;
import java.util.Map;
import java.util.Set;
import java.util.TreeMap;
import java.util.TreeSet;

import net.minecraft.core.HolderLookup;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.nbt.ListTag;
import net.minecraft.nbt.StringTag;
import net.minecraft.nbt.Tag;
import net.minecraft.server.MinecraftServer;
import net.minecraft.world.level.saveddata.SavedData;

/**
 * Fatos globais da história (HISTORIA_MODELO.md seção 3.1 e 7), iguais para todos os jogadores e salvos no mundo
 * ({@code data/oldstories_world_facts.dat}, na dimensão principal):
 * <ul>
 * <li><b>eventos</b> ligados ("feira_de_outono");</li>
 * <li><b>estado de cada região</b> (sem registro = próspera).</li>
 * </ul>
 * Só mudam por GM, pelo diretor (depois) ou por quest marcada {@code global} na história; o verificador garante
 * que uma escolha pessoal nunca mexe aqui (H14).
 */
public final class WorldFacts extends SavedData {
    private static final String NAME = "oldstories_world_facts";

    private final Set<String> events = new TreeSet<>();
    private final Map<String, RegionState> regions = new TreeMap<>();

    public static WorldFacts get(MinecraftServer server) {
        return server.overworld().getDataStorage()
                .computeIfAbsent(new SavedData.Factory<>(WorldFacts::new, WorldFacts::load), NAME);
    }

    public boolean hasEvent(String event) {
        return events.contains(event);
    }

    /** Liga ou desliga um evento. Retorna true se mudou. */
    public boolean setEvent(String event, boolean on) {
        boolean changed = on ? events.add(event) : events.remove(event);
        if (changed) {
            setDirty();
        }
        return changed;
    }

    public RegionState region(String region) {
        return regions.getOrDefault(region, RegionState.PROSPERA);
    }

    public void setRegion(String region, RegionState state) {
        if (state == RegionState.PROSPERA) {
            regions.remove(region);
        } else {
            regions.put(region, state);
        }
        setDirty();
    }

    public Set<String> events() {
        return Collections.unmodifiableSet(events);
    }

    public Map<String, RegionState> regions() {
        return Collections.unmodifiableMap(regions);
    }

    @Override
    public CompoundTag save(CompoundTag tag, HolderLookup.Provider registries) {
        ListTag list = new ListTag();
        for (String event : events) {
            list.add(StringTag.valueOf(event));
        }
        tag.put("events", list);
        CompoundTag regionTag = new CompoundTag();
        regions.forEach((region, state) -> regionTag.putString(region, state.getSerializedName()));
        tag.put("regions", regionTag);
        return tag;
    }

    private static WorldFacts load(CompoundTag tag, HolderLookup.Provider registries) {
        WorldFacts facts = new WorldFacts();
        for (Tag t : tag.getList("events", Tag.TAG_STRING)) {
            facts.events.add(t.getAsString());
        }
        CompoundTag regionTag = tag.getCompound("regions");
        for (String region : regionTag.getAllKeys()) {
            RegionState state = RegionState.byName(regionTag.getString(region));
            if (state != null && state != RegionState.PROSPERA) {
                facts.regions.put(region, state);
            }
        }
        return facts;
    }
}
