package com.lontrus.fantasy.client.model;

import com.lontrus.fantasy.LontrusFantasy;

import net.minecraft.client.animation.KeyframeAnimation;
import net.minecraft.client.model.EntityModel;
import net.minecraft.client.model.geom.ModelLayerLocation;
import net.minecraft.client.model.geom.ModelPart;
import net.minecraft.util.Mth;

/**
 * Wendigo model. Geometry comes from {@link WendigoMesh} and keyframes from {@link WendigoAnimations}, both generated
 * by tools/wendigo/gen.py (which also renders previews of these exact animations).
 *
 * <p>Every animation is additive, so they are layered with weights: idle (always, faded while moving), the upright
 * stalking walk, the all-fours gallop (pose + cycle, weighted by {@link WendigoRenderState#runAmount}), and the
 * one-shot bite / swipes / scream on top. The head then tracks the look direction.
 */
public class WendigoModel extends EntityModel<WendigoRenderState> {
    public static final ModelLayerLocation LAYER = new ModelLayerLocation(LontrusFantasy.id("wendigo"), "main");

    /** The mesh is emitted at this many units per pixel (2 texels per pixel); the renderer scales by its inverse. */
    public static final float MESH_SCALE = 2.0F;

    /** Animation milliseconds per unit of walkAnimationPos (tunes cadence vs ground speed). */
    private static final float WALK_SPEED = 3.0F;
    private static final float RUN_SPEED = 1.6F;

    private final KeyframeAnimation idle;
    private final KeyframeAnimation walk;
    private final KeyframeAnimation runPose;
    private final KeyframeAnimation run;
    private final KeyframeAnimation bite;
    private final KeyframeAnimation swipeRight;
    private final KeyframeAnimation swipeLeft;
    private final KeyframeAnimation scream;
    private final ModelPart neck;
    private final ModelPart head;

    public WendigoModel(ModelPart root) {
        super(root);
        idle = WendigoAnimations.IDLE.bake(root);
        walk = WendigoAnimations.WALK.bake(root);
        runPose = WendigoAnimations.RUN_POSE.bake(root);
        run = WendigoAnimations.RUN.bake(root);
        bite = WendigoAnimations.BITE.bake(root);
        swipeRight = WendigoAnimations.SWIPE_RIGHT.bake(root);
        swipeLeft = WendigoAnimations.SWIPE_LEFT.bake(root);
        scream = WendigoAnimations.SCREAM.bake(root);
        ModelPart chest = root.getChild("body").getChild("pelvis").getChild("abdomen").getChild("chest");
        neck = chest.getChild("neck");
        head = neck.getChild("head");
    }

    @Override
    public void setupAnim(WendigoRenderState state) {
        super.setupAnim(state); // resets every part to its mesh pose

        float run = state.runAmount;
        float moving = Math.min(1.0F, state.walkAnimationSpeed * 1.6F);
        float walkWeight = (1.0F - run) * moving;

        // Breathing and twitches never fully stop; they just calm down while moving.
        idle.apply((long) ((state.ageInTicks + state.idleOffset) * 50.0F), 1.0F - 0.65F * Math.max(walkWeight, run));
        if (walkWeight > 0.001F) {
            walk.apply((long) (state.walkAnimationPos * 50.0F * WALK_SPEED), walkWeight);
        }
        if (run > 0.001F) {
            runPose.apply(0L, run);
            this.run.apply((long) (state.walkAnimationPos * 50.0F * RUN_SPEED), run * Math.max(moving, 0.25F));
        }

        bite.apply(state.biteAnimationState, state.ageInTicks);
        swipeRight.apply(state.swipeRightAnimationState, state.ageInTicks);
        swipeLeft.apply(state.swipeLeftAnimationState, state.ageInTicks);
        scream.apply(state.screamAnimationState, state.ageInTicks);

        // Look direction, split between neck and skull (less while galloping: the head is locked on the prey).
        float look = 1.0F - 0.5F * run;
        float yaw = Mth.clamp(state.yRot, -70.0F, 70.0F) * Mth.DEG_TO_RAD * look;
        float pitch = Mth.clamp(state.xRot, -40.0F, 40.0F) * Mth.DEG_TO_RAD * look;
        neck.yRot += yaw * 0.45F;
        head.yRot += yaw * 0.55F;
        neck.xRot += pitch * 0.4F;
        head.xRot += pitch * 0.6F;
    }
}
