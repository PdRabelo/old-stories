package com.oldstories.client.render;

import javax.annotation.Nullable;

import com.mojang.blaze3d.vertex.PoseStack;
import com.oldstories.registry.WornArmorItem;

import net.minecraft.client.Minecraft;
import net.minecraft.client.model.HumanoidModel;
import net.minecraft.client.model.PlayerModel;
import net.minecraft.client.model.geom.ModelPart;
import net.minecraft.client.player.AbstractClientPlayer;
import net.minecraft.client.renderer.entity.player.PlayerRenderer;
import net.minecraft.client.renderer.texture.OverlayTexture;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.entity.EquipmentSlot;
import net.minecraft.world.entity.HumanoidArm;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.item.ItemStack;
import net.neoforged.neoforge.client.event.RenderArmEvent;
import software.bernie.geckolib.animatable.client.GeoRenderProvider;
import software.bernie.geckolib.model.GeoModel;
import software.bernie.geckolib.renderer.GeoArmorRenderer;

/**
 * A armadura da forja no corpo de quem veste: {@code geo/armor/<item>.geo.json} e {@code textures/armor/<item>.png}. A GeckoLib encaixa cada osso
 * na parte do corpo já animada (andar, golpe, agachar). A roupa que cobre o braço aparece também na mão vazia da 1ª pessoa, que o jogo desenha
 * sem armadura.
 */
public final class WornArmorRenderer extends GeoArmorRenderer<WornArmorItem> {
    /** O quanto o jogo abre o braço da mão vazia (o balanço do braço com a idade zero). */
    private static final float BARE_ARM_TILT = 0.1F;

    private WornArmorRenderer() {
        super(new Files());
    }

    private static final class Files extends GeoModel<WornArmorItem> {
        private static ResourceLocation file(WornArmorItem item, String folder, String end) {
            return BuiltInRegistries.ITEM.getKey(item).withPath(path -> folder + "/armor/" + path + end);
        }

        @Override
        public ResourceLocation getModelResource(WornArmorItem item) {
            return file(item, "geo", ".geo.json");
        }

        @Override
        public ResourceLocation getTextureResource(WornArmorItem item) {
            return file(item, "textures", ".png");
        }

        @Override
        public ResourceLocation getAnimationResource(WornArmorItem item) {
            return file(item, "animations", ".animation.json");             // nenhuma por enquanto: só é lida se houver controlador
        }
    }

    public static final class Provider implements GeoRenderProvider {
        private WornArmorRenderer renderer;

        @Nullable
        @Override
        public <T extends LivingEntity> HumanoidModel<?> getGeoArmorRenderer(@Nullable T entity, ItemStack stack, @Nullable EquipmentSlot slot,
                                                                             @Nullable HumanoidModel<T> original) {
            if (renderer == null) {
                renderer = new WornArmorRenderer();
            }
            return renderer;
        }
    }

    /** A mão vazia em 1ª pessoa: a manga, na mesma pose em que o jogo vai desenhar o braço logo depois. */
    public static void onRenderArm(RenderArmEvent event) {
        AbstractClientPlayer player = event.getPlayer();
        ItemStack stack = player.getItemBySlot(EquipmentSlot.CHEST);
        Minecraft game = Minecraft.getInstance();
        if (!(stack.getItem() instanceof WornArmorItem) || !(game.getEntityRenderDispatcher().getRenderer(player) instanceof PlayerRenderer renderer)) {
            return;
        }
        PlayerModel<AbstractClientPlayer> body = renderer.getModel();
        boolean right = event.getArm() == HumanoidArm.RIGHT;
        ModelPart arm = right ? body.rightArm : body.leftArm;
        arm.resetPose();
        arm.zRot = right ? BARE_ARM_TILT : -BARE_ARM_TILT;
        body.setAllVisible(false);                                           // o jogo acerta tudo de novo antes de desenhar o braço
        arm.visible = true;
        if (GeoRenderProvider.of(stack).getGeoArmorRenderer(player, stack, EquipmentSlot.CHEST, body) instanceof WornArmorRenderer armor) {
            float partial = game.getTimer().getGameTimeDeltaPartialTick(true);
            PoseStack pose = event.getPoseStack();
            armor.prepForRender(player, stack, EquipmentSlot.CHEST, body, event.getMultiBufferSource(), partial, 0F, 0F, 0F, 0F);
            body.copyPropertiesTo(armor);
            armor.renderToBuffer(pose, null, event.getPackedLight(), OverlayTexture.NO_OVERLAY, -1);
        }
    }
}
