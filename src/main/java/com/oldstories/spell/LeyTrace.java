package com.oldstories.spell;

import java.util.ArrayList;
import java.util.Arrays;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

import javax.annotation.Nullable;

import com.mojang.serialization.Codec;
import com.mojang.serialization.MapCodec;
import com.mojang.serialization.codecs.RecordCodecBuilder;

import net.minecraft.network.FriendlyByteBuf;
import net.minecraft.util.Mth;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.level.ClipContext;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.HitResult;
import net.minecraft.world.phys.Vec3;

/**
 * A conta do risco da Linha de Ley: das direções do olhar para a linha no mundo e os mobs que ela cruza. Serve aos dois
 * lados: o cliente risca com ela e o servidor a usa no corte de câmera parada quando o risco do cliente não chega. Espelho de
 * {@code trace()} em {@code art/forge/fx/skills/ley_line.py}.
 *
 * <ol>
 *   <li>Cada direção que cruza um mob ganha a distância dele, a mesma no corpo inteiro (a linha não serrilha).</li>
 *   <li>Entre dois mobs a distância liga um ao outro, em curva; antes do primeiro e depois do último é a deles. Um mob a mais
 *       de {@code jump} blocos do anterior é cortado, mas não puxa a linha até ele. Sem mob, vale o ponto mirado no começo.</li>
 *   <li>Parede e chão limitam a linha.</li>
 *   <li>Ela acaba quando a tinta ({@code length}) acaba; só o que anda de lado gasta.</li>
 * </ol>
 */
public final class LeyTrace {
    private LeyTrace() {}

    /** Amostras por tick: a mesma conta com qualquer taxa de quadros. */
    public static final int RATE = 8;
    /** Quantas amostras a curva entre dois mobs olha. */
    private static final int WINDOW = 13;
    /** Folga entre a linha e a parede ou o chão. */
    private static final double OFF_WALL = 0.08;
    /** A linha passa um pouco à frente do corpo. */
    private static final double FRONT = 0.12;
    /** Olhar mais inclinado que isto (cosseno): a distância no plano não serve. */
    private static final double STEEP = 0.5;
    private static final int STILL_SAMPLES = 81;
    /** Inclinação do corte de câmera parada, em graus de ponta a ponta. */
    private static final double STILL_TILT = 6;

    /**
     * Os números do risco (blocos e ticks). {@code mark}: ticks da runa antes de a pena descer. {@code tap_under}: risco menor que
     * isto conta como câmera parada, e o corte sai com {@code tap_length}. {@code depth_min} e {@code depth_max}: a que distância
     * a linha é escrita quando não há mob.
     */
    public record Spec(float range, float length, float margin, int mark, float tapUnder, float tapLength, float jump,
                       float near, float far) {
        public static final MapCodec<Spec> CODEC = RecordCodecBuilder.mapCodec(instance -> instance.group(
                Codec.floatRange(1F, 32F).fieldOf("range").forGetter(Spec::range),
                Codec.floatRange(1F, 32F).fieldOf("length").forGetter(Spec::length),
                Codec.floatRange(0F, 2F).optionalFieldOf("margin", 0.3F).forGetter(Spec::margin),
                Codec.intRange(0, 40).optionalFieldOf("mark", 0).forGetter(Spec::mark),
                Codec.floatRange(0F, 8F).optionalFieldOf("tap_under", 1F).forGetter(Spec::tapUnder),
                Codec.floatRange(1F, 16F).optionalFieldOf("tap_length", 4F).forGetter(Spec::tapLength),
                Codec.floatRange(0F, 32F).optionalFieldOf("jump", 2.5F).forGetter(Spec::jump),
                Codec.floatRange(1F, 32F).optionalFieldOf("depth_min", 3F).forGetter(Spec::near),
                Codec.floatRange(1F, 32F).optionalFieldOf("depth_max", 10F).forGetter(Spec::far)
        ).apply(instance, Spec::new));

        public void write(FriendlyByteBuf buf) {
            buf.writeFloat(range);
            buf.writeFloat(length);
            buf.writeFloat(margin);
            buf.writeVarInt(mark);
            buf.writeFloat(tapUnder);
            buf.writeFloat(tapLength);
            buf.writeFloat(jump);
            buf.writeFloat(near);
            buf.writeFloat(far);
        }

        public static Spec read(FriendlyByteBuf buf) {
            return new Spec(buf.readFloat(), buf.readFloat(), buf.readFloat(), buf.readVarInt(), buf.readFloat(),
                    buf.readFloat(), buf.readFloat(), buf.readFloat(), buf.readFloat());
        }

        /** Sem limite de tinta (o corte de câmera parada já nasce do tamanho certo). */
        Spec endless() {
            return new Spec(range, 99F, margin, mark, tapUnder, tapLength, jump, near, far);
        }
    }

    /**
     * Um instante do olhar. {@code mob}: o primeiro que ele cruza (-1 = nenhum), {@code hit} a distância no raio e {@code spot} o
     * ponto do corpo em relação aos pés dele, que segue o mob se ele andar. {@code wall}: até onde o olhar vai sem bater.
     */
    public record Sample(Vec3 eye, Vec3 look, int mob, double hit, Vec3 spot, double wall) {}

    /** Onde a linha cruzou um mob: a fração dela (0 a 1) e o ponto, em relação aos pés dele. */
    public record Cross(int mob, float at, Vec3 spot) {}

    public record Line(List<Vec3> points, List<Cross> crossed) {
        public double length() {
            double sum = 0;
            for (int i = 1; i < points.size(); i++) {
                sum += points.get(i).distanceTo(points.get(i - 1));
            }
            return sum;
        }

        /** O mesmo caminho em até {@code n} pontos igualmente espaçados. */
        public List<Vec3> resampled(int n) {
            if (points.size() <= n) {
                return List.copyOf(points);
            }
            double total = length();
            List<Vec3> out = new ArrayList<>(n);
            int seg = 1;
            double run = 0;
            double step = points.get(1).distanceTo(points.get(0));
            for (int i = 0; i < n; i++) {
                double s = total * i / (n - 1);
                while (seg < points.size() - 1 && run + step < s) {
                    run += step;
                    seg++;
                    step = points.get(seg).distanceTo(points.get(seg - 1));
                }
                out.add(points.get(seg - 1).lerp(points.get(seg), step < 1.0E-9 ? 1 : Mth.clamp((s - run) / step, 0.0, 1.0)));
            }
            return out;
        }
    }

    /** Quem a linha pode cortar perto de {@code who}. */
    public static List<LivingEntity> targets(LivingEntity who, float range) {
        return who.level().getEntitiesOfClass(LivingEntity.class, who.getBoundingBox().inflate(range + 2),
                e -> e != who && AffectRule.canAffect(who, e, AffectKind.DAMAGE));
    }

    /** O que o olhar {@code look} de {@code who} cruza. {@code partial}: a que altura do tick os mobs são vistos. */
    public static Sample look(LivingEntity who, Vec3 eye, Vec3 look, List<LivingEntity> mobs, Spec spec, float partial) {
        Vec3 end = eye.add(look.scale(spec.range));
        HitResult block = who.level().clip(new ClipContext(eye, end, ClipContext.Block.COLLIDER, ClipContext.Fluid.NONE, who));
        double wall = block.getType() == HitResult.Type.MISS ? spec.range : block.getLocation().distanceTo(eye);
        LivingEntity best = null;
        double near = wall;
        for (LivingEntity mob : mobs) {
            AABB box = mob.getBoundingBox().move(mob.getPosition(partial).subtract(mob.position())).inflate(spec.margin);
            double at = box.contains(eye) ? 0 : box.clip(eye, end).map(p -> p.distanceTo(eye)).orElse(Double.MAX_VALUE);
            if (at < near) {
                near = at;
                best = mob;
            }
        }
        if (best == null) {
            return new Sample(eye, look, -1, 0, Vec3.ZERO, wall);
        }
        //  um pouco para dentro da folga: o talho aparece no corpo, e não some nele
        Vec3 spot = eye.add(look.scale(Math.min(near + spec.margin, wall)));
        return new Sample(eye, look, best.getId(), near, spot.subtract(best.getPosition(partial)), wall);
    }

    /** A linha das amostras, com os mobs onde estão agora. */
    public static Line line(LivingEntity who, List<Sample> samples, Spec spec, float partial) {
        int n = samples.size();
        if (n == 0) {
            return new Line(List.of(), List.of());
        }
        List<double[]> keys = new ArrayList<>();                    // {amostra, distância}
        double flatBefore = 0;
        for (int i = 0; i < n; i++) {
            Sample s = samples.get(i);
            Entity mob = s.mob < 0 ? null : who.level().getEntity(s.mob);
            if (mob == null) {
                continue;
            }
            double flat = mob.getPosition(partial).subtract(s.eye).horizontalDistance();
            if (!keys.isEmpty() && Math.abs(flat - flatBefore) > spec.jump) {
                continue;
            }
            flatBefore = flat;
            double cos = Math.sqrt(s.look.x * s.look.x + s.look.z * s.look.z);
            double depth = cos < STEEP ? s.hit : Math.max(0.5, flat - mob.getBbWidth() / 2 - FRONT) / cos;
            keys.add(new double[] {i, depth});
        }
        double[] depth;
        if (keys.isEmpty()) {
            depth = new double[n];
            Arrays.fill(depth, Mth.clamp(samples.get(0).wall, spec.near, spec.far));
        } else {
            depth = curve(keys, n);
        }
        List<Vec3> points = new ArrayList<>(n);
        Map<Integer, List<Integer>> seen = new LinkedHashMap<>();
        double ink = 0;
        for (int i = 0; i < n; i++) {
            Sample s = samples.get(i);
            double d = Math.max(0.3, Math.min(depth[i], s.wall - OFF_WALL));
            if (i > 0) {
                ink += s.look.distanceTo(samples.get(i - 1).look) * d;
                if (ink > spec.length) {
                    break;
                }
            }
            points.add(s.eye.add(s.look.scale(d)));
            if (s.mob >= 0) {
                seen.computeIfAbsent(s.mob, k -> new ArrayList<>()).add(i);
            }
        }
        double[] run = new double[points.size()];
        for (int i = 1; i < run.length; i++) {
            run[i] = run[i - 1] + points.get(i).distanceTo(points.get(i - 1));
        }
        double total = Math.max(1.0E-6, run[run.length - 1]);
        List<Cross> crossed = new ArrayList<>();
        seen.forEach((mob, at) -> {
            int mid = at.get(at.size() / 2);
            crossed.add(new Cross(mob, (float) (run[mid] / total), samples.get(mid).spot));
        });
        return new Line(points, crossed);
    }

    /** Distância por amostra: reta entre os mobs, alisada (curva, não degrau, de um ao outro). */
    private static double[] curve(List<double[]> keys, int n) {
        double[] raw = new double[n];
        int k = 0;
        for (int i = 0; i < n; i++) {
            while (k < keys.size() - 1 && keys.get(k + 1)[0] <= i) {
                k++;
            }
            double[] a = keys.get(k);
            double[] b = keys.get(Math.min(k + 1, keys.size() - 1));
            raw[i] = i <= a[0] || b[0] <= a[0] ? a[1] : a[1] + (b[1] - a[1]) * (i - a[0]) / (b[0] - a[0]);
        }
        int half = Math.min(WINDOW, Math.max(1, n / 2 * 2 - 1)) / 2;
        double[] out = new double[n];
        for (int i = 0; i < n; i++) {
            double sum = 0;
            double weight = 0;
            for (int j = -half; j <= half; j++) {
                double w = 0.5 + 0.5 * Math.cos(Math.PI * j / (half + 1));
                sum += w * raw[Mth.clamp(i + j, 0, n - 1)];
                weight += w;
            }
            out[i] = sum / weight;
        }
        return out;
    }

    /**
     * O risco pronto: o que foi feito ou, com a câmera quase parada, um corte atravessado no ponto mirado.
     *
     * @param samples null = ninguém riscou (o corte de câmera parada)
     */
    public static Line finish(LivingEntity who, @Nullable List<Sample> samples, Spec spec, float partial) {
        if (samples != null && samples.size() > 1) {
            Line drawn = line(who, samples, spec, partial);
            if (drawn.length() >= spec.tapUnder) {
                return drawn;
            }
        }
        return still(who, spec, partial);
    }

    private static Line still(LivingEntity who, Spec spec, float partial) {
        List<LivingEntity> mobs = targets(who, spec.range);
        Vec3 eye = who.getEyePosition(partial);
        float yaw = who.getViewYRot(partial);
        float pitch = who.getViewXRot(partial);
        Sample middle = look(who, eye, Vec3.directionFromRotation(pitch, yaw), mobs, spec, partial);
        double far = middle.mob >= 0 ? Math.max(1, middle.hit) : Mth.clamp(middle.wall, spec.near, spec.far);
        if (middle.mob < 0) {
            for (LivingEntity mob : mobs) {                         // o mob ao lado da mira dá a distância
                Vec3 to = mob.getPosition(partial).subtract(eye);
                double side = Math.abs(Mth.wrapDegrees(Math.toDegrees(Math.atan2(-to.x, to.z)) - yaw));
                double flat = to.horizontalDistance() - mob.getBbWidth() / 2 - FRONT;
                if (side < 20 && flat < far && flat > 0.5) {
                    far = flat;
                }
            }
        }
        double half = Math.min(75, Math.toDegrees(spec.tapLength / 2 / far));
        List<Sample> across = new ArrayList<>(STILL_SAMPLES);
        for (int i = 0; i < STILL_SAMPLES; i++) {
            double u = i * 2.0 / (STILL_SAMPLES - 1) - 1;
            Vec3 look = Vec3.directionFromRotation((float) Mth.clamp(pitch + u * STILL_TILT / 2, -89.0, 89.0), (float) (yaw + half * u));
            across.add(look(who, eye, look, mobs, spec, partial));
        }
        return line(who, across, spec.endless(), partial);
    }
}
