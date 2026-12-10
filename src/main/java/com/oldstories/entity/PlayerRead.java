package com.oldstories.entity;

import java.util.ArrayDeque;
import java.util.EnumMap;
import java.util.Locale;

import com.oldstories.mob.BossAi;

import net.minecraft.core.component.DataComponents;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.PotionItem;
import net.minecraft.world.phys.Vec3;

/**
 * A leitura do jogador pelo duelista (R3 da reforma do Campeão Caído): a cada tick, quanto o alvo anda de lado em volta
 * dele, foge, fica colado, pula e se cura, em média móvel (0..1 por hábito). A IA usa o hábito dominante para escolher
 * o golpe que o pune ({@link BossAi.Tactic#punish}).
 *
 * Tudo medido pela posição (o servidor não tem a velocidade real do jogador): "de lado" é a velocidade perpendicular à
 * linha entre os dois, "foge" é a velocidade para longe dele.
 */
public final class PlayerRead {
    public enum Habit {
        STRAFE("strafe", "de lado"),
        FLEE("flee", "foge"),
        CLOSE("close", "colado"),
        JUMP("jump", "pula"),
        HEAL("heal", "cura");

        public final String key;
        public final String label;

        Habit(String key, String label) {
            this.key = key;
            this.label = label;
        }
    }

    /** Pulos contam nesta janela (ticks); três ou mais = hábito cheio. */
    private static final int JUMP_WINDOW = 100;
    private static final int JUMPS_FULL = 3;
    /** Subida mínima (blocos/tick) que conta como começo de pulo. */
    private static final double JUMP_RISE = 0.2;
    /** Vida que sobe de uma vez (pontos) e conta como cura (poção, skill). */
    private static final float HEAL_JUMP = 2F;
    /** Longe disto (blocos) o "de lado" não conta: não está rodeando, está noutro lugar. */
    private static final double STRAFE_RANGE = 12;
    /** Mais perto que isto (blocos entre as caixas) o "foge" não conta (recuar um passo não é fugir). */
    private static final double FLEE_MIN_GAP = 2.5;

    private final EnumMap<Habit, Double> score = new EnumMap<>(Habit.class);
    private final ArrayDeque<Long> jumps = new ArrayDeque<>();
    private LivingEntity target;
    private Vec3 lastPos;
    private boolean wasOnGround = true;
    private float lastHealth;

    public PlayerRead() {
        reset(null);
    }

    private void reset(LivingEntity target) {
        this.target = target;
        for (Habit h : Habit.values()) {
            score.put(h, 0.0);
        }
        jumps.clear();
        lastPos = target == null ? null : target.position();
        wasOnGround = target == null || target.onGround();
        lastHealth = target == null ? 0F : target.getHealth();
    }

    /** Um tick de leitura do alvo, visto de {@code mob}. */
    public void tick(GeoRpgMob mob, LivingEntity target, BossAi.Read cfg) {
        if (target != this.target) {
            reset(target);
            return;
        }
        if (target == null) {
            return;
        }
        double k = 1.0 / cfg.windowTicks();
        Vec3 now = target.position();
        Vec3 step = now.subtract(lastPos);
        lastPos = now;
        if (step.lengthSqr() > 4) {
            step = Vec3.ZERO;                           // teleporte, não movimento
        }
        Vec3 bearing = now.subtract(mob.position()).multiply(1, 0, 1);
        double dist = bearing.length();
        double lateral = 0;
        double radial = 0;
        if (dist > 1.0E-3) {
            Vec3 b = bearing.scale(1.0 / dist);
            radial = step.x * b.x + step.z * b.z;
            lateral = Math.abs(step.x * b.z - step.z * b.x);
        }
        double gap = mob.attackGap(target);
        blend(Habit.STRAFE, dist < STRAFE_RANGE ? clamp(lateral / cfg.strafeSpeed()) : 0, k);
        blend(Habit.FLEE, gap > FLEE_MIN_GAP ? clamp(radial / cfg.fleeSpeed()) : 0, k);
        blend(Habit.CLOSE, gap < cfg.closeGap() ? 1 : 0, k);

        long time = mob.level().getGameTime();
        boolean onGround = target.onGround();
        if (wasOnGround && !onGround && step.y > JUMP_RISE) {
            jumps.addLast(time);
        }
        wasOnGround = onGround;
        while (!jumps.isEmpty() && time - jumps.peekFirst() > JUMP_WINDOW) {
            jumps.pollFirst();
        }
        score.put(Habit.JUMP, clamp(jumps.size() / (double) JUMPS_FULL));

        // cura: comendo ou bebendo poção agora, ou a vida subindo de uma vez; some depressa (meia janela)
        float health = target.getHealth();
        boolean healing = health - lastHealth >= HEAL_JUMP || usingHeal(target);
        lastHealth = health;
        blend(Habit.HEAL, healing ? 1 : 0, Math.min(1.0, k * 2));
    }

    private static boolean usingHeal(LivingEntity target) {
        if (!target.isUsingItem()) {
            return false;
        }
        ItemStack use = target.getUseItem();
        return use.has(DataComponents.FOOD) || use.getItem() instanceof PotionItem;
    }

    private void blend(Habit h, double value, double k) {
        score.put(h, score.get(h) + (value - score.get(h)) * k);
    }

    private static double clamp(double v) {
        return Math.max(0, Math.min(1, v));
    }

    public double score(Habit h) {
        return score.get(h);
    }

    /** O hábito mais forte acima do limiar, ou null. */
    public Habit dominant(float threshold) {
        Habit best = null;
        double top = threshold;
        for (Habit h : Habit.values()) {
            if (score.get(h) >= top) {
                top = score.get(h);
                best = h;
            }
        }
        return best;
    }

    /** "de lado 0.62, foge 0.10..." só com os que passam de 0,15 (para a depuração). */
    public String describe() {
        StringBuilder out = new StringBuilder();
        for (Habit h : Habit.values()) {
            double v = score.get(h);
            if (v >= 0.15) {
                if (!out.isEmpty()) {
                    out.append(", ");
                }
                out.append(h.label).append(' ').append(String.format(Locale.ROOT, "%.2f", v));
            }
        }
        return out.toString();
    }

    public static Habit byKey(String key) {
        for (Habit h : Habit.values()) {
            if (h.key.equals(key)) {
                return h;
            }
        }
        return null;
    }
}
