package com.oldstories.equipment;

import java.util.List;
import java.util.Map;

import com.mojang.serialization.Codec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import com.oldstories.data.DataDefinitions;

import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.entity.EquipmentSlot;
import net.minecraft.world.item.ItemStack;

/**
 * Um equipamento (docs/EQUIPAMENTO.md), lido de {@code data/<ns>/oldstories/equipment/<item>.json}: o id do arquivo é o
 * id do item ({@code data/oldstories/oldstories/equipment/guild_sword.json} = {@code oldstories:guild_sword}; um item
 * vanilla vai em {@code data/minecraft/oldstories/equipment/}).
 *
 * <pre>
 * {"type": "weapon", "slot": "mainhand", "family": "sword", "tier": 1,
 *  "stats": {"physical_attack": 6, "attack_speed": 0},
 *  "requires": {"attributes": {"strength": 3}, "any": {"agility": 3, "dexterity": 3}, "classes": ["oldstories:paladin"]},
 *  "durability": 250, "rune_slots": 0}
 * </pre>
 *
 * <ul>
 * <li>{@code type}: {@code weapon}, {@code focus} (cajado, orbe), {@code armor}, {@code shield}: só muda a ficha.
 * <li>{@code slot}: onde vale ({@code mainhand}, {@code offhand}, {@code head}, {@code chest}, {@code legs},
 * {@code feet}). Fora desse lugar o item não soma nada.
 * <li>{@code stats}: as chaves de {@code CharacterStats} que o item soma enquanto está ativo.
 * <li>{@code requires}: atributos mínimos ({@code attributes}: todos; {@code any}: basta um deles) e classes; tudo opcional
 * (sem = 0 e todas as classes). Sem o requisito
 * o item não é usado: a arma não ataca, a armadura não veste, e nada soma.
 * <li>{@code durability}: 0 = não gasta. Gasta tudo = danificado (não quebra; para de somar até o reparo).
 * <li>{@code rune_slots}: reservado (as runas vêm depois).
 * </ul>
 */
public record EquipmentDefinition(String type, String slot, String family, int tier, Map<String, Float> stats,
                                  Requirements requires, int durability, int runeSlots) {

    public record Requirements(Map<String, Integer> attributes, Map<String, Integer> any, List<ResourceLocation> classes) {
        public static final Requirements NONE = new Requirements(Map.of(), Map.of(), List.of());
        public static final Codec<Requirements> CODEC = RecordCodecBuilder.create(i -> i.group(
                Codec.unboundedMap(Codec.STRING, Codec.INT).optionalFieldOf("attributes", Map.of())
                        .forGetter(Requirements::attributes),
                Codec.unboundedMap(Codec.STRING, Codec.INT).optionalFieldOf("any", Map.of()).forGetter(Requirements::any),
                ResourceLocation.CODEC.listOf().optionalFieldOf("classes", List.of()).forGetter(Requirements::classes)
        ).apply(i, Requirements::new));
    }

    public static final Codec<EquipmentDefinition> CODEC = RecordCodecBuilder.create(i -> i.group(
            Codec.STRING.optionalFieldOf("type", "weapon").forGetter(EquipmentDefinition::type),
            Codec.STRING.optionalFieldOf("slot", "mainhand").forGetter(EquipmentDefinition::slot),
            Codec.STRING.optionalFieldOf("family", "").forGetter(EquipmentDefinition::family),
            Codec.intRange(0, 100).optionalFieldOf("tier", 1).forGetter(EquipmentDefinition::tier),
            Codec.unboundedMap(Codec.STRING, Codec.FLOAT).optionalFieldOf("stats", Map.of())
                    .forGetter(EquipmentDefinition::stats),
            Requirements.CODEC.optionalFieldOf("requires", Requirements.NONE).forGetter(EquipmentDefinition::requires),
            Codec.intRange(0, 100000).optionalFieldOf("durability", 0).forGetter(EquipmentDefinition::durability),
            Codec.intRange(0, 8).optionalFieldOf("rune_slots", 0).forGetter(EquipmentDefinition::runeSlots)
    ).apply(i, EquipmentDefinition::new));

    public static final Codec<Map<ResourceLocation, EquipmentDefinition>> MAP_CODEC =
            Codec.unboundedMap(ResourceLocation.CODEC, CODEC);

    public static final DataDefinitions<EquipmentDefinition> DEFINITIONS =
            new DataDefinitions<>("oldstories/equipment", CODEC, "equipamento");

    /** O que o cliente recebeu do servidor (o datapack não existe no cliente de um servidor dedicado). */
    private static volatile Map<ResourceLocation, EquipmentDefinition> client = Map.of();

    public static void setClient(Map<ResourceLocation, EquipmentDefinition> definitions) {
        client = Map.copyOf(definitions);
    }

    /** Todas as definições: as do servidor, se existirem neste lado; senão as que o cliente recebeu. */
    public static Map<ResourceLocation, EquipmentDefinition> all() {
        if (!DEFINITIONS.ids().isEmpty()) {
            Map<ResourceLocation, EquipmentDefinition> map = new java.util.HashMap<>();
            for (ResourceLocation id : DEFINITIONS.ids()) {
                map.put(id, DEFINITIONS.get(id));
            }
            return map;
        }
        return client;
    }

    /** A definição do item, ou null se ele não é equipamento. */
    public static EquipmentDefinition of(ItemStack stack) {
        if (stack.isEmpty()) {
            return null;
        }
        ResourceLocation id = BuiltInRegistries.ITEM.getKey(stack.getItem());
        EquipmentDefinition server = DEFINITIONS.get(id);
        return server != null ? server : client.get(id);
    }

    public EquipmentSlot equipmentSlot() {
        try {
            return EquipmentSlot.byName(slot);
        } catch (IllegalArgumentException e) {
            return EquipmentSlot.MAINHAND;
        }
    }
}
