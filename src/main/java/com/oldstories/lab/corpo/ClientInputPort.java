package com.oldstories.lab.corpo;

import com.oldstories.lab.InputFrame;

import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.Pose;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.player.Abilities;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;

/**
 * Porta da parte de entrada do cliente (docs/LAB_COMBATE.md 4.1 e 4.3): {@code KeyboardInput.tick} e o começo de
 * {@code LocalPlayer.aiStep} até antes da física (agachar, impulso das teclas, lentidão de usar item, empurrão para
 * fora do bloco, regras de começar e parar de correr, afundar na água agachado). Conferido com o código do
 * Minecraft 1.21.1 / NeoForge 21.1; os nomes das variáveis seguem os de lá para facilitar a comparação.
 *
 * <p>Fora da porta, de propósito: voo (o bot não voa), élitro, montaria, portal e o pulo automático (opção do bot,
 * desligada; o padrão do jogo é ligado, mas o jogador de combate costuma desligar).
 */
public final class ClientInputPort {
    // Campos do Input do cliente
    /** Multiplica a entrada de movimento antes do 0,2 do item (corpo a corpo; o {@code BotPlayer} põe). */
    public float meleeFactor = 1F;
    /** Numa corrida de skill: não pula nem agacha (o {@code BotPlayer} põe; no cliente, {@code ClientDash.onInput}). */
    public boolean rooted;
    public float leftImpulse;
    public float forwardImpulse;
    public boolean up;
    public boolean down;
    public boolean left;
    public boolean right;
    public boolean jumping;
    public boolean shiftKeyDown;

    // Campos do LocalPlayer
    private int sprintTriggerTime;
    private boolean crouching;

    public boolean isCrouching() {
        return crouching;
    }

    /** {@code LocalPlayer.isMovingSlowly}: agachado ou rastejando. */
    private boolean isMovingSlowly(BotPlayer p) {
        return crouching || p.isVisuallyCrawling();
    }

    /** A parte de entrada de {@code LocalPlayer.aiStep}, na mesma ordem. */
    public void aiStepInput(BotPlayer p, InputFrame f) {
        if (sprintTriggerTime > 0) {
            sprintTriggerTime--;
        }
        boolean flag1 = this.shiftKeyDown;                    // agachar do tick anterior
        boolean flag2 = hasEnoughImpulseToStartSprinting(p);  // com o impulso do tick anterior
        Abilities abilities = p.getAbilities();
        this.crouching = !abilities.flying
                && !p.isSwimming()
                && !p.isPassenger()
                && p.canFitWhen(Pose.CROUCHING)
                && (this.shiftKeyDown || !p.isSleeping() && !p.canFitWhen(Pose.STANDING));
        float sneak = (float) p.getAttributeValue(Attributes.SNEAKING_SPEED);
        keyboardTick(f, isMovingSlowly(p), sneak);
        // o MovementInputUpdateEvent do cliente (ClientMelee.onMovementInput): golpe, carga e escudo
        if (meleeFactor != 1F) {
            this.leftImpulse *= meleeFactor;
            this.forwardImpulse *= meleeFactor;
        }
        if (rooted) {
            this.jumping = false;
            this.shiftKeyDown = false;
        }
        if (p.isUsingItem() && !p.isPassenger()) {
            this.leftImpulse *= 0.2F;
            this.forwardImpulse *= 0.2F;
            this.sprintTriggerTime = 0;
        }

        if (!p.noPhysics) {
            double w = p.getBbWidth() * 0.35;
            moveTowardsClosestSpace(p, p.getX() - w, p.getZ() + w);
            moveTowardsClosestSpace(p, p.getX() - w, p.getZ() - w);
            moveTowardsClosestSpace(p, p.getX() + w, p.getZ() - w);
            moveTowardsClosestSpace(p, p.getX() + w, p.getZ() + w);
        }

        if (flag1) {
            this.sprintTriggerTime = 0;
        }

        boolean flag4 = canStartSprinting(p);
        boolean flag5 = p.isPassenger() ? p.getVehicle().onGround() : p.onGround();
        boolean flag6 = !flag1 && !flag2;
        if ((flag5 || p.isUnderWater() || p.canStartSwimming()) && flag6 && flag4) {
            // tocar duas vezes para a frente: o bot não usa, mas a regra fica igual à do cliente
            if (this.sprintTriggerTime <= 0 && !f.sprint()) {
                this.sprintTriggerTime = 7;
            } else {
                p.setSprinting(true);
            }
        }

        boolean inFluid = p.isInWater() || p.inSwimmableFluid();
        if (!p.isSprinting() && (!inFluid || (p.isUnderWater() || p.canStartSwimming()))
                && hasEnoughImpulseToStartSprinting(p) && flag4 && !p.isUsingItem()
                && !p.hasEffect(MobEffects.BLINDNESS) && f.sprint()) {
            p.setSprinting(true);
        }

        if (p.isSprinting()) {
            boolean flag7 = !hasForwardImpulse() || !hasEnoughFoodToStartSprinting(p);
            boolean flag8 = flag7 || p.horizontalCollision && !p.minorHorizontalCollision
                    || p.isInWater() && !p.isUnderWater()
                    || (p.inSwimmableFluid() && !p.canStartSwimming());
            if (p.isSwimming()) {
                if (!p.onGround() && !this.shiftKeyDown && flag7 || !inFluid) {
                    p.setSprinting(false);
                }
            } else if (flag8) {
                p.setSprinting(false);
            }
        }

        // voo, élitro e pulo de montaria: fora da porta (o bot não voa nem monta)
        if (inFluid && this.shiftKeyDown && p.affectedByFluids()) {
            p.sinkInCurrentFluid();
        }
        p.setShiftKeyDown(this.shiftKeyDown);   // o mesmo que o cliente usa em isShiftKeyDown()
    }

    /** {@code KeyboardInput.tick}. */
    private void keyboardTick(InputFrame f, boolean isSneaking, float sneakingSpeedMultiplier) {
        this.up = f.up();
        this.down = f.down();
        this.left = f.left();
        this.right = f.right();
        this.forwardImpulse = calculateImpulse(this.up, this.down);
        this.leftImpulse = calculateImpulse(this.left, this.right);
        this.jumping = f.jump();
        this.shiftKeyDown = f.sneak();
        if (isSneaking) {
            this.leftImpulse *= sneakingSpeedMultiplier;
            this.forwardImpulse *= sneakingSpeedMultiplier;
        }
    }

    private static float calculateImpulse(boolean input, boolean otherInput) {
        if (input == otherInput) {
            return 0.0F;
        }
        return input ? 1.0F : -1.0F;
    }

    public boolean hasForwardImpulse() {
        return this.forwardImpulse > 1.0E-5F;
    }

    private boolean hasEnoughImpulseToStartSprinting(BotPlayer p) {
        return p.isUnderWater() ? hasForwardImpulse() : (double) this.forwardImpulse >= 0.8;
    }

    private static boolean hasEnoughFoodToStartSprinting(BotPlayer p) {
        return p.isPassenger() || (float) p.getFoodData().getFoodLevel() > 6.0F || p.getAbilities().mayfly;
    }

    private boolean canStartSprinting(BotPlayer p) {
        return !p.isSprinting()
                && hasEnoughImpulseToStartSprinting(p)
                && hasEnoughFoodToStartSprinting(p)
                && !p.isUsingItem()
                && !p.hasEffect(MobEffects.BLINDNESS)
                && !p.isPassenger()
                && !p.isFallFlying();
    }

    /** {@code LocalPlayer.moveTowardsClosestSpace}: empurra para fora de um bloco que sufoca. */
    private static void moveTowardsClosestSpace(BotPlayer p, double x, double z) {
        BlockPos blockpos = BlockPos.containing(x, p.getY(), z);
        if (suffocatesAt(p, blockpos)) {
            double d0 = x - (double) blockpos.getX();
            double d1 = z - (double) blockpos.getZ();
            Direction direction = null;
            double d2 = Double.MAX_VALUE;
            Direction[] adirection = new Direction[] {Direction.WEST, Direction.EAST, Direction.NORTH, Direction.SOUTH};
            for (Direction direction1 : adirection) {
                double d3 = direction1.getAxis().choose(d0, 0.0, d1);
                double d4 = direction1.getAxisDirection() == Direction.AxisDirection.POSITIVE ? 1.0 - d3 : d3;
                if (d4 < d2 && !suffocatesAt(p, blockpos.relative(direction1))) {
                    d2 = d4;
                    direction = direction1;
                }
            }
            if (direction != null) {
                Vec3 vec3 = p.getDeltaMovement();
                if (direction.getAxis() == Direction.Axis.X) {
                    p.setDeltaMovement(0.1 * (double) direction.getStepX(), vec3.y, vec3.z);
                } else {
                    p.setDeltaMovement(vec3.x, vec3.y, 0.1 * (double) direction.getStepZ());
                }
            }
        }
    }

    private static boolean suffocatesAt(BotPlayer p, BlockPos pos) {
        AABB aabb = p.getBoundingBox();
        AABB aabb1 = new AABB(pos.getX(), aabb.minY, pos.getZ(), pos.getX() + 1.0, aabb.maxY, pos.getZ() + 1.0)
                .deflate(1.0E-7);
        return p.level().collidesWithSuffocatingBlock(p, aabb1);
    }
}
