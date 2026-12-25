package com.oldstories.client.melee;

import java.io.Reader;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;

import com.google.gson.JsonArray;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;
import com.mojang.blaze3d.vertex.PoseStack;
import com.oldstories.OldStories;
import com.oldstories.combat.melee.BoneFx;
import com.oldstories.combat.melee.ShieldBlock;
import com.oldstories.fx.client.FxClient;

import net.minecraft.client.Minecraft;
import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.client.resources.model.BakedModel;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.resources.FileToIdConverter;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.packs.resources.Resource;
import net.minecraft.server.packs.resources.ResourceManager;
import net.minecraft.server.packs.resources.ResourceManagerReloadListener;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemDisplayContext;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.phys.Vec3;

/**
 * Onde ficam os rebites de cada escudo, para as cargas do Revide: {@code assets/<ns>/shield_points/<item>.json}; escudo sem
 * arquivo usa o {@code oldstories:default}.
 *
 * <pre>
 * {"points": [[-4.0, 8.0], [-1.0, 8.4], [2.1, 7.7]], "faces": [2.2, -0.35]}
 * </pre>
 *
 * {@code points}: x e y de cada um, em pixels do arquivo do modelo; {@code faces}: o z da frente e o das costas (a que o dono
 * vê em primeira pessoa).
 */
public final class ShieldPoints implements ResourceManagerReloadListener {
    public static final ShieldPoints INSTANCE = new ShieldPoints();
    private static final FileToIdConverter LISTER = FileToIdConverter.json("shield_points");
    private static final ResourceLocation DEFAULT = ResourceLocation.fromNamespaceAndPath(OldStories.MODID, "default");

    private record Points(List<double[]> at, List<Double> faces) {}

    private volatile Map<ResourceLocation, Points> values = Map.of();

    private ShieldPoints() {}

    @Override
    public void onResourceManagerReload(ResourceManager manager) {
        Map<ResourceLocation, Points> loaded = new HashMap<>();
        for (Map.Entry<ResourceLocation, Resource> file : LISTER.listMatchingResources(manager).entrySet()) {
            ResourceLocation id = LISTER.fileToId(file.getKey());
            try (Reader reader = file.getValue().openAsReader()) {
                JsonObject json = JsonParser.parseReader(reader).getAsJsonObject();
                List<double[]> at = new ArrayList<>();
                for (JsonElement e : json.getAsJsonArray("points")) {
                    JsonArray p = e.getAsJsonArray();
                    at.add(new double[] {p.get(0).getAsDouble(), p.get(1).getAsDouble()});
                }
                List<Double> faces = new ArrayList<>();
                json.getAsJsonArray("faces").forEach(f -> faces.add(f.getAsDouble()));
                loaded.put(id, new Points(at, faces));
            } catch (Exception e) {
                OldStories.LOGGER.error("pontos do escudo {} inválidos: {}", id, e.getMessage());
            }
        }
        values = Map.copyOf(loaded);
    }

    /** O rebite de {@code bone} neste escudo, um ponto por face, em pixels do modelo; vazio = não há. */
    static List<Vec3> of(ItemStack shield, String bone) {
        Map<ResourceLocation, Points> all = INSTANCE.values;
        Points points = all.getOrDefault(BuiltInRegistries.ITEM.getKey(shield.getItem()), all.get(DEFAULT));
        int i;
        try {
            i = Integer.parseInt(bone.substring(BoneFx.RIVET.length())) - 1;
        } catch (NumberFormatException e) {
            return List.of();
        }
        if (points == null || i < 0 || i >= points.at.size()) {
            return List.of();
        }
        double[] at = points.at.get(i);
        return points.faces.stream().map(z -> new Vec3(at[0], at[1], z)).toList();
    }

    /** Logo depois de o jogo desenhar o escudo na mão: as luzes presas aos rebites, com a matriz dele. */
    public static void draw(LivingEntity entity, ItemStack stack, ItemDisplayContext ctx, boolean leftHand, PoseStack pose,
                            MultiBufferSource buffers) {
        if (!(entity instanceof Player player) || ShieldBlock.shieldOf(stack) == null || !FxClient.hasInHand(player)
                || !MeleeHandFrames.inWorld(player, ctx)) {
            return;
        }
        Minecraft mc = Minecraft.getInstance();
        BakedModel model = mc.getItemRenderer().getModel(stack, mc.level, entity, entity.getId());
        pose.pushPose();
        model.applyTransform(ctx, pose, leftHand);
        pose.translate(-0.5F, -0.5F, -0.5F);
        FxClient.renderInHand(player, bone -> of(stack, bone), pose.last().pose(), buffers);
        pose.popPose();
    }
}
