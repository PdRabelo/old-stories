package com.lontrus.fantasy.client.model;

import net.minecraft.client.renderer.entity.state.LivingEntityRenderState;
import net.minecraft.world.entity.AnimationState;

public class WendigoRenderState extends LivingEntityRenderState {
    /** 0 = upright stalking, 1 = galloping on all fours (smoothly blended). */
    public float runAmount;
    /** Per-entity phase offset (ticks) so a pack of wendigos never twitches in sync. */
    public float idleOffset;
    public final AnimationState biteAnimationState = new AnimationState();
    public final AnimationState swipeRightAnimationState = new AnimationState();
    public final AnimationState swipeLeftAnimationState = new AnimationState();
    public final AnimationState screamAnimationState = new AnimationState();
}
