package com.oldstories.client.render;

import java.util.List;
import java.util.function.Function;

import com.oldstories.entity.GeoRpgMob;
import com.oldstories.mob.MobDangle;

import net.minecraft.util.Mth;
import net.minecraft.world.phys.Vec3;
import software.bernie.geckolib.animation.state.BoneSnapshot;
import software.bernie.geckolib.cache.object.GeoBone;

/**
 * Balanço de correntes, hastes e do corpo de UM mob, guiado pelo movimento real dele (ver {@link MobDangle}). Cada
 * elo é uma mola amortecida em três eixos que persegue o ângulo de arrasto; os de baixo são mais moles e chegam
 * depois, o que dá o efeito de pêndulo.
 *
 * Os ossos que ele mexe não aparecem em nenhuma animação, então a rotação é ESCRITA a partir do repouso (não
 * somada): chamar várias vezes no mesmo quadro não acumula.
 */
final class DanglePhysics {
    private static final float MAX_STEP = 1F / 90F;
    /** Quadro mais longo que isto (travada, mob que voltou à tela) não é simulado por inteiro. */
    private static final float MAX_FRAME = 0.1F;
    /** Suavização da velocidade medida (por segundo). */
    private static final float SPEED_SMOOTHING = 9F;
    /** Quanto a ponta é mais mole que a raiz (0..1). */
    private static final float TIP_SOFTNESS = 0.45F;
    /** Parte do ângulo total que fica no primeiro elo de uma cadeia. */
    private static final float ROOT_SHARE = 0.55F;

    private String source = "";
    private List<MobDangle> entries = List.of();
    private float[][][] angle = new float[0][][];
    private float[][][] speed = new float[0][][];
    private float lastTime = Float.NaN;
    private Vec3 velocity = Vec3.ZERO;
    private float turnRate;

    private void configure(String wanted) {
        if (wanted.equals(source)) {
            return;
        }
        source = wanted;
        entries = MobDangle.decode(wanted);
        angle = new float[entries.size()][][];
        speed = new float[entries.size()][][];
        for (int i = 0; i < entries.size(); i++) {
            angle[i] = new float[entries.get(i).bones().size()][3];
            speed[i] = new float[entries.get(i).bones().size()][3];
        }
        lastTime = Float.NaN;
    }

    void apply(GeoRpgMob mob, float partialTick, Function<String, GeoBone> bones) {
        configure(mob.getDangleSource());
        if (entries.isEmpty()) {
            return;
        }
        float time = (mob.tickCount + partialTick) / 20F;
        float dt = Float.isNaN(lastTime) ? 0F : Mth.clamp(time - lastTime, 0F, MAX_FRAME);
        lastTime = time;
        if (dt > 0) {
            measure(mob, dt);
            simulate(dt);
        }
        for (int i = 0; i < entries.size(); i++) {
            List<String> names = entries.get(i).bones();
            for (int j = 0; j < names.size(); j++) {
                GeoBone bone = bones.apply(names.get(j));
                if (bone == null) {
                    continue;
                }
                BoneSnapshot rest = bone.getInitialSnapshot();
                bone.setRotX(rest.getRotX() + angle[i][j][0] * Mth.DEG_TO_RAD);
                bone.setRotY(rest.getRotY() + angle[i][j][1] * Mth.DEG_TO_RAD);
                bone.setRotZ(rest.getRotZ() + angle[i][j][2] * Mth.DEG_TO_RAD);
            }
        }
    }

    private void measure(GeoRpgMob mob, float dt) {
        Vec3 raw = new Vec3(mob.getX() - mob.xo, mob.getY() - mob.yo, mob.getZ() - mob.zo).scale(20);
        if (raw.lengthSqr() > 900) {
            raw = Vec3.ZERO; // teleporte, não movimento
        }
        float blend = Math.min(1F, dt * SPEED_SMOOTHING);
        velocity = velocity.lerp(raw, blend);
        float turn = Mth.wrapDegrees(mob.yBodyRot - mob.yBodyRotO) * Mth.DEG_TO_RAD * 20F;
        turnRate = Mth.lerp(blend, turnRate, Mth.clamp(turn, -8F, 8F));
        // a velocidade em [direita, cima, frente] do mob
        float yaw = mob.yBodyRot * Mth.DEG_TO_RAD;
        localRight = (float) (velocity.x * -Mth.cos(yaw) + velocity.z * -Mth.sin(yaw));
        localUp = (float) velocity.y;
        localForward = (float) (velocity.x * -Mth.sin(yaw) + velocity.z * Mth.cos(yaw));
    }

    private float localRight;
    private float localUp;
    private float localForward;

    private void simulate(float dt) {
        int steps = Math.max(1, Mth.ceil(dt / MAX_STEP));
        float step = dt / steps;
        for (int i = 0; i < entries.size(); i++) {
            MobDangle entry = entries.get(i);
            double atRight = entry.at().size() > 0 ? entry.at().get(0) : 0;
            double atForward = entry.at().size() > 1 ? entry.at().get(1) : 0;
            // velocidade do ponto onde a cadeia nasce: a do mob mais a do giro (virar para a direita joga o que
            // está à frente para a direita e o que está à direita para trás)
            double right = localRight + turnRate * atForward;
            double forward = localForward - turnRate * atRight;
            // referencial do modelo: +X direita, +Y cima, -Z frente; o arrasto é o contrário da velocidade
            Vec3 drag = new Vec3(-right, -localUp, forward);
            Vec3 swing = entry.dir().cross(drag).scale(entry.gain());
            double length = swing.length();
            if (length > 1.0E-4 && entry.maxDeg() > 0) {
                swing = swing.scale(entry.maxDeg() * Math.tanh(length / entry.maxDeg()) / length);
            } else if (entry.maxDeg() <= 0) {
                swing = Vec3.ZERO;
            }
            int n = entry.bones().size();
            for (int j = 0; j < n; j++) {
                float share = n == 1 ? 1F : (j == 0 ? ROOT_SHARE : (1F - ROOT_SHARE) / (n - 1));
                float stiffness = entry.stiffness() * (1F - TIP_SOFTNESS * j / n);
                double[] target = { swing.x * share, swing.y * share, swing.z * share };
                for (int s = 0; s < steps; s++) {
                    for (int axis = 0; axis < 3; axis++) {
                        float acceleration = (float) (stiffness * (target[axis] - angle[i][j][axis])
                                - entry.damping() * speed[i][j][axis]);
                        speed[i][j][axis] += acceleration * step;
                        angle[i][j][axis] += speed[i][j][axis] * step;
                    }
                }
            }
        }
    }
}
