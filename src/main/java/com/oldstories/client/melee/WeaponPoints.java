package com.oldstories.client.melee;

import java.io.Reader;
import java.util.HashMap;
import java.util.Map;

import org.joml.Vector3f;

import com.google.gson.JsonArray;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;
import com.mojang.blaze3d.vertex.PoseStack;
import com.oldstories.OldStories;
import com.oldstories.combat.melee.BoneFx;
import com.oldstories.combat.melee.WeaponFamilies;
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
import net.minecraft.world.entity.HumanoidArm;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemDisplayContext;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.phys.Vec3;

/**
 * Onde ficam a arma e o gume no modelo dela, para o que se prende a {@code player:blade} e {@code player:edge}:
 * {@code assets/<ns>/weapon_points/<item>.json}, ou o da família ({@code oldstories:axe}); sem nenhum, o {@code oldstories:default}.
 *
 * <pre>
 * {"blade": [[8.0, 1.9], [8.0, 26.2]], "edge": [[8.0, 8.0], [8.0, 26.2]]}
 * </pre>
 *
 * Cada um: x e y do começo (o punho) e do fim (a ponta), em pixels do arquivo do modelo, no meio da espessura (z = 8). No
 * machado e no espadão o gume não está na linha do cabo.
 */
public final class WeaponPoints implements ResourceManagerReloadListener {
    public static final WeaponPoints INSTANCE = new WeaponPoints();
    private static final FileToIdConverter LISTER = FileToIdConverter.json("weapon_points");
    private static final ResourceLocation DEFAULT = ResourceLocation.fromNamespaceAndPath(OldStories.MODID, "default");

    private record Line(Vec3 from, Vec3 to) {}

    private record Points(Line blade, Line edge) {}

    private static final Points PLAIN = new Points(new Line(new Vec3(8, 2, 8), new Vec3(8, 24, 8)),
            new Line(new Vec3(8, 8, 8), new Vec3(8, 24, 8)));

    private volatile Map<ResourceLocation, Points> values = Map.of();

    private WeaponPoints() {}

    @Override
    public void onResourceManagerReload(ResourceManager manager) {
        Map<ResourceLocation, Points> loaded = new HashMap<>();
        for (Map.Entry<ResourceLocation, Resource> file : LISTER.listMatchingResources(manager).entrySet()) {
            ResourceLocation id = LISTER.fileToId(file.getKey());
            try (Reader reader = file.getValue().openAsReader()) {
                JsonObject json = JsonParser.parseReader(reader).getAsJsonObject();
                loaded.put(id, new Points(line(json.getAsJsonArray("blade")), line(json.getAsJsonArray("edge"))));
            } catch (Exception e) {
                OldStories.LOGGER.error("pontos da arma {} inválidos: {}", id, e.getMessage());
            }
        }
        values = Map.copyOf(loaded);
    }

    private static Line line(JsonArray json) {
        return new Line(point(json.get(0).getAsJsonArray()), point(json.get(1).getAsJsonArray()));
    }

    private static Vec3 point(JsonArray json) {
        return new Vec3(json.get(0).getAsDouble(), json.get(1).getAsDouble(), 8.0);
    }

    /** O ponto a {@code share} do punho à ponta (ou do começo ao fim do gume), em pixels do arquivo do modelo. */
    static Vec3 at(Player player, ItemStack weapon, boolean edge, double share) {
        Map<ResourceLocation, Points> all = INSTANCE.values;
        Points p = all.get(BuiltInRegistries.ITEM.getKey(weapon.getItem()));
        ResourceLocation family = p == null ? WeaponFamilies.current(player) : null;
        p = p == null && family != null ? all.get(family) : p;
        p = p == null ? all.getOrDefault(DEFAULT, PLAIN) : p;
        Line line = edge ? p.edge : p.blade;
        return line.from.lerp(line.to, share);
    }

    /**
     * Logo depois de o jogo desenhar a arma na mão da primeira pessoa: as tiras presas ao gume ou à lâmina, com a matriz dela.
     * No mundo elas sairiam com outro FOV e por baixo da mão.
     */
    public static void draw(LivingEntity entity, ItemStack stack, ItemDisplayContext ctx, boolean leftHand, PoseStack pose,
                            MultiBufferSource buffers) {
        if (!ctx.firstPerson() || !(entity instanceof Player player) || WeaponFamilies.familyOf(stack) == null) {
            return;
        }
        boolean off = leftHand != (player.getMainArm() == HumanoidArm.LEFT);
        if (!FxClient.hasLineInHand(player, off)) {
            return;
        }
        Minecraft mc = Minecraft.getInstance();
        BakedModel model = mc.getItemRenderer().getModel(stack, mc.level, entity, entity.getId());
        PoseStack item = new PoseStack();
        item.last().pose().set(pose.last().pose());
        model.applyTransform(ctx, item, leftHand);
        item.translate(-0.5F, -0.5F, -0.5F);
        FxClient.renderLinesInHand(player, off, (bone, share) -> {
            Vec3 p = at(player, stack, bone.startsWith(BoneFx.EDGE), share);
            Vector3f v = item.last().pose().transformPosition(
                    new Vector3f((float) p.x, (float) p.y, (float) p.z).div(16F));
            return new Vec3(v.x, v.y, v.z);
        }, buffers);
    }
}
