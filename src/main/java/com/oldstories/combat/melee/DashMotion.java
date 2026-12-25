package com.oldstories.combat.melee;

import javax.annotation.Nullable;

import com.oldstories.OldStories;
import com.oldstories.network.DashPayload;

import net.minecraft.resources.ResourceLocation;
import net.minecraft.util.Mth;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.attributes.AttributeInstance;
import net.minecraft.world.entity.ai.attributes.AttributeModifier;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;

/**
 * A corrida de uma skill ({@link DashSpec}) do lado de quem controla o movimento, em código comum como a esquiva
 * ({@code DodgeImpulse}): o cliente e o jogador falso do laboratório rodam o mesmo {@link #tick}, uma vez por tick,
 * antes da física do corpo.
 *
 * <p>Arranque parado, depois {@code speed} blocos por tick na direção fixada, até a distância acabar, um mob parar a
 * corrida ou a parede não deixar andar. Depois de parar conta o golpe e a recuperação, para travar as outras ações.
 */
public final class DashMotion {
    private static final ResourceLocation STEP_ID =
            ResourceLocation.fromNamespaceAndPath(OldStories.MODID, "dash_step");
    /** Somado à altura de degrau do jogador (0,6): sobe um bloco inteiro. */
    private static final double STEP_BONUS = 0.45;
    /** Andou menos que esta parte do passo: bateu na parede. */
    private static final double BLOCKED = 0.7;
    private static final double ARRIVED = 0.02;

    private final DashPayload plan;
    private final Vec3 dir;
    private int ticks;
    private double left;
    private double lastStep;
    @Nullable
    private Vec3 lastPos;
    private int target = -1;
    /** Já está atravessando o mob: a corrida acaba num ponto marcado e não procura outro. */
    private boolean passing;
    /** Ticks desde a parada (-1 = ainda não parou). */
    private int after = -1;
    private boolean canceled;
    /** Ticks travado a mais depois do golpe (a prensa; o servidor diz). */
    private int freeze;

    public DashMotion(DashPayload plan) {
        this.plan = plan;
        this.dir = plan.dir();
        this.left = plan.distance();
    }

    /**
     * Um tick, antes da física do corpo.
     *
     * @return verdadeiro no tick em que a corrida parou (o cliente avisa o servidor)
     */
    public boolean tick(Player player) {
        if (finished()) {
            return false;
        }
        if (!player.isAlive() || player.isPassenger() || WeaponEffects.isStunned(player)) {
            canceled = true;
            return false;
        }
        if (after >= 0) {
            after++;
            return false;
        }
        muteSteps(player);
        if (ticks++ < plan.delay()) {
            push(player, 0);
            return false;
        }
        if (lastPos != null) {
            double done = player.position().subtract(lastPos).dot(dir);
            left -= done;
            if (done < lastStep * BLOCKED) {
                return arrive(player);
            }
        }
        double go = passing || plan.stop().equals("none") ? left : towardsMob(player);
        if (go <= ARRIVED) {
            return arrive(player);
        }
        lastStep = Math.min(plan.speed(), go);
        if (plan.grounded() && player.onGround() && !hasGround(player, lastStep)) {
            return arrive(player);
        }
        lastPos = player.position();
        push(player, lastStep);
        return false;
    }

    /** Até onde dá para ir por causa do primeiro mob no caminho (sem mob, o que falta da distância). */
    private double towardsMob(Player player) {
        boolean behind = plan.stop().equals("behind");
        double gap = behind ? 0.0 : plan.gap();
        double half = player.getBbWidth() / 2.0;
        AABB box = player.getBoundingBox().expandTowards(dir.scale(left + gap)).inflate(2.0, 1.0, 2.0);
        LivingEntity first = null;
        double firstAlong = Double.MAX_VALUE;
        for (LivingEntity e : player.level().getEntitiesOfClass(LivingEntity.class, box,
                e -> MeleeStrike.isTarget(player, e))) {
            Vec3 to = e.position().subtract(player.position());
            double along = to.dot(dir);
            double side = Math.abs(to.x * dir.z - to.z * dir.x);
            double mobHalf = e.getBbWidth() / 2.0;
            if (along <= 0 || along >= firstAlong || side > mobHalf + half || along - mobHalf - half - gap > left) {
                continue;
            }
            first = e;
            firstAlong = along;
        }
        if (first == null) {
            target = -1;
            return left;
        }
        target = first.getId();
        double free = firstAlong - first.getBbWidth() / 2.0 - half - gap;
        if (!behind) {
            return Math.max(0.0, free);
        }
        if (free <= plan.speed()) {
            passing = true;
            left = firstAlong + first.getBbWidth() / 2.0 + half + plan.behind();
        }
        return left;
    }

    /** Há chão para o próximo passo, a até um bloco de altura: parede e buraco não. */
    private boolean hasGround(Player player, double step) {
        Vec3 at = player.position().add(dir.scale(step + player.getBbWidth() / 2.0));
        return !Double.isNaN(WindupServer.ground(player.level(), player, at, 1.05, 1.05));
    }

    /** O servidor parou a corrida (prensa, mob grande demais). */
    public void stop(Player player, int freeze) {
        this.freeze = freeze;
        if (after < 0) {
            arrive(player);
        }
    }

    private boolean arrive(Player player) {
        push(player, 0);
        after = 0;
        return true;
    }

    private void push(Player player, double step) {
        player.setDeltaMovement(dir.x * step, player.getDeltaMovement().y, dir.z * step);
    }

    /**
     * O passo automático do jogo fica calado: o efeito da corrida toca os dele. O jogo toca um passo quando
     * {@code moveDist} passa do próximo inteiro; voltando ao inteiro de baixo a cada tick, nunca passa.
     */
    static void muteSteps(Player player) {
        player.moveDist = Mth.floor(player.moveDist);
    }

    /** Liga ou desliga a subida de degrau inteiro (servidor e cliente: o servidor refaz o movimento para conferir). */
    public static void stepUp(Player player, boolean on) {
        AttributeInstance step = player.getAttribute(Attributes.STEP_HEIGHT);
        if (step == null) {
            return;
        }
        step.removeModifier(STEP_ID);
        if (on) {
            step.addTransientModifier(new AttributeModifier(STEP_ID, STEP_BONUS, AttributeModifier.Operation.ADD_VALUE));
        }
    }

    // --- Leitura ---

    public DashPayload plan() {
        return plan;
    }

    /** Ticks desde o começo do arranque. */
    public int ticks() {
        return ticks;
    }

    /** Ticks desde a parada, ou -1 correndo. */
    public int after() {
        return after;
    }

    /** O mob em que a corrida parou (ou que ela atravessou), ou -1. */
    public int target() {
        return target;
    }

    public boolean finished() {
        return canceled || after > plan.strikeDelay() + freeze + plan.recover();
    }

    /** O golpe ainda não saiu: não anda, não pula, não agacha. */
    public boolean rooted() {
        return !finished() && after <= plan.strikeDelay() + freeze;
    }

    /** A esquiva corta a recuperação, nunca a corrida nem o golpe. */
    public boolean canDodge() {
        return finished() || after > plan.strikeDelay() + freeze;
    }

    /** Fração da velocidade de andar agora. */
    public float moveFactor() {
        return finished() ? 1F : rooted() ? 0F : MeleeRules.get().cancel().recoverMove();
    }
}
