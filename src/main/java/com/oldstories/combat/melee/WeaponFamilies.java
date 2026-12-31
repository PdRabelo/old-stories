package com.oldstories.combat.melee;

import java.util.HashMap;
import java.util.Map;

import javax.annotation.Nullable;

import com.oldstories.OldStories;
import com.oldstories.equipment.EquipmentDefinition;
import com.oldstories.equipment.EquipmentState;

import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;

/**
 * Qual família de arma o jogador está usando agora (código comum: cliente, servidor e jogador falso do laboratório
 * chegam à mesma resposta). A arma da mão principal manda; adaga + adaga vira a família {@code dual} da adaga.
 */
public final class WeaponFamilies {
    private WeaponFamilies() {}

    /** O que o cliente recebeu do servidor (o datapack não existe no cliente de um servidor dedicado). */
    private static volatile Map<ResourceLocation, WeaponFamily> client = Map.of();

    public static void setClient(Map<ResourceLocation, WeaponFamily> families) {
        client = Map.copyOf(families);
    }

    /** Todas as famílias deste lado (as do datapack, ou as recebidas). */
    public static Map<ResourceLocation, WeaponFamily> all() {
        if (!WeaponFamily.DEFINITIONS.ids().isEmpty()) {
            Map<ResourceLocation, WeaponFamily> map = new HashMap<>();
            for (ResourceLocation id : WeaponFamily.DEFINITIONS.ids()) {
                map.put(id, WeaponFamily.DEFINITIONS.get(id));
            }
            return map;
        }
        return client;
    }

    @Nullable
    public static WeaponFamily get(@Nullable ResourceLocation id) {
        if (id == null) {
            return null;
        }
        WeaponFamily server = WeaponFamily.DEFINITIONS.get(id);
        return server != null ? server : client.get(id);
    }

    /** O id da família de um item ({@code "family": "sword"} = {@code oldstories:sword}), ou null. */
    @Nullable
    public static ResourceLocation familyOf(ItemStack stack) {
        EquipmentDefinition def = EquipmentDefinition.of(stack);
        if (def == null || def.family().isEmpty() || !"weapon".equals(def.type()) || EquipmentState.of(stack).broken()) {
            return null;
        }
        ResourceLocation id = def.family().contains(":") ? ResourceLocation.tryParse(def.family())
                : ResourceLocation.fromNamespaceAndPath(OldStories.MODID, def.family());
        return id != null && get(id) != null ? id : null;
    }

    /** A família em uso pelo jogador agora (mão principal, ou a dupla), ou null (sem arma de corpo a corpo). */
    @Nullable
    public static ResourceLocation current(Player player) {
        ResourceLocation main = familyOf(player.getMainHandItem());
        if (main == null) {
            return null;
        }
        WeaponFamily family = get(main);
        if (family != null && family.dual().isPresent() && main.equals(familyOf(player.getOffhandItem()))
                && get(family.dual().get()) != null) {
            return family.dual().get();
        }
        return main;
    }

    /** A arma da mão principal é um par num item só (katar): a mão secundária está ocupada por ela. */
    public static boolean holdsPair(Player player) {
        WeaponFamily family = get(familyOf(player.getMainHandItem()));
        return family != null && family.paired();
    }

    /** O jogador está com uma arma de corpo a corpo na mão (o clique é o golpe novo, não o do jogo). */
    public static boolean holdsMelee(Player player) {
        return familyOf(player.getMainHandItem()) != null;
    }
}
