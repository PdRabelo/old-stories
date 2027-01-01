package com.oldstories.client;

import java.util.HashMap;
import java.util.Iterator;
import java.util.Map;

import com.oldstories.OldStories;
import com.oldstories.equipment.EquipmentState;
import com.oldstories.fx.client.FxClient;

import net.minecraft.client.Minecraft;
import net.minecraft.client.multiplayer.ClientLevel;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.item.ItemEntity;
import net.minecraft.world.phys.Vec3;
import net.neoforged.neoforge.client.event.ClientTickEvent;

/** A luz da peça boa caída no chão (docs/REFINO.md 6.1): acende na cor da qualidade, acompanha a peça e apaga quando alguém pega. */
public final class LootLight {
    private LootLight() {}

    private static final double REACH = 40;
    /** Ticks de vida em que a peça ainda conta como "caiu agora" (o clarão e o som). */
    private static final int FRESH = 15;

    private static final Map<Integer, FxClient.Held> LIT = new HashMap<>();
    private static ClientLevel level;

    public static void onClientTick(ClientTickEvent.Post event) {
        Minecraft mc = Minecraft.getInstance();
        if (mc.level != level) {
            level = mc.level;
            LIT.clear();
        }
        if (level == null || mc.player == null || mc.isPaused()) {
            return;
        }
        for (Iterator<Map.Entry<Integer, FxClient.Held>> it = LIT.entrySet().iterator(); it.hasNext();) {
            Map.Entry<Integer, FxClient.Held> lit = it.next();
            Entity item = level.getEntity(lit.getKey());
            if (item == null || !item.isAlive() || item.distanceToSqr(mc.player) > (REACH + 4) * (REACH + 4)) {
                lit.getValue().release();
                it.remove();
            } else {
                lit.getValue().move(item.position(), new Vec3(0, 0, 1));
            }
        }
        if (mc.player.tickCount % 3 != 0) {
            return;
        }
        for (ItemEntity item : level.getEntitiesOfClass(ItemEntity.class, mc.player.getBoundingBox().inflate(REACH))) {
            String quality = EquipmentState.of(item.getItem()).quality();
            if (LIT.containsKey(item.getId()) || !quality.equals("fine") && !quality.equals("excellent") && !quality.equals("masterwork")) {
                continue;
            }
            FxClient.Held light = FxClient.playHeld(id("loot_" + quality), item.position(), new Vec3(0, 0, 1));
            if (light == null) {
                continue;
            }
            LIT.put(item.getId(), light);
            if (item.tickCount <= FRESH && !quality.equals("fine")) {
                FxClient.playLocal(id("loot_" + quality + "_drop"), item.position(), new Vec3(0, 0, 1), 0F, false, 1F, item.getId());
            }
        }
    }

    private static ResourceLocation id(String path) {
        return ResourceLocation.fromNamespaceAndPath(OldStories.MODID, path);
    }
}
