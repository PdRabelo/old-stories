package com.oldstories.block;

import java.util.ArrayList;
import java.util.List;
import java.util.Locale;

import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.oldstories.OldStories;

import net.minecraft.resources.ResourceLocation;
import net.minecraft.sounds.SoundEvent;

/**
 * O giro a pedal (o rebolo), lido do campo {@code motion} com {@code "type": "spin"} de
 * {@code oldstories_blocks.json} (escrito pela forja de blocos, {@code art/forge/block/motion.py}): uma roda no eixo X
 * com manivela, uma biela e um pedal em charneira. Cada pedalada soma velocidade; a roda perde força e para onde
 * estiver. O pedal e a biela saem do ângulo da roda pela conta do mecanismo de quatro barras, então nunca se soltam.
 *
 * <p>Medidas em px do bloco, com a peça virada para o norte. Ângulo da roda: 0 = pino no alto; positivo leva o topo
 * para a frente (-Z). Velocidades em graus por tick.
 *
 * <p>Só dados e contas: serve ao servidor e ao cliente. {@link #pose} é a mesma conta de {@code motion.linkage}.
 */
public record SpinMotion(float axleY, float axleZ, float crank, float hingeY, float hingeZ, float reach, float rod,
        float rest, float kick, float maxSpeed, float drag, float friction, float stop, PieceMotion.Sound sound,
        List<Part> parts) {

    /** O que uma parte acompanha. */
    public enum Follow { WHEEL, ROD, PEDAL }

    public record Part(ResourceLocation model, Follow follow) {}

    /** Ângulos do pedal e da biela (radianos) e o pino de baixo da biela (px), para um ângulo da roda. */
    public record Pose(float pedal, float rod, float pinY, float pinZ) {}

    /** A roda parada ou em movimento: ângulo (graus, 0 a 360) e velocidade. */
    public record Wheel(float angle, float speed) {}

    /** Trava da simulação: com atrito, a roda para muito antes disso. */
    private static final int MAX_TICKS = 600;

    public static boolean isSpin(JsonObject json) {
        return json.has("type") && json.get("type").getAsString().equals("spin");
    }

    public static SpinMotion read(JsonObject json) {
        var axle = json.getAsJsonArray("axle");
        var hinge = json.getAsJsonArray("hinge");
        List<Part> parts = new ArrayList<>();
        for (JsonElement element : json.getAsJsonArray("parts")) {
            JsonObject part = element.getAsJsonObject();
            ResourceLocation model = ResourceLocation.tryParse(part.get("model").getAsString());
            if (model == null) {
                OldStories.LOGGER.error("motion: modelo inválido {}", part.get("model"));
                continue;
            }
            parts.add(new Part(model, Follow.valueOf(part.get("follow").getAsString().toUpperCase(Locale.ROOT))));
        }
        return new SpinMotion(axle.get(1).getAsFloat(), axle.get(2).getAsFloat(), json.get("crank").getAsFloat(),
                hinge.get(1).getAsFloat(), hinge.get(2).getAsFloat(), json.get("reach").getAsFloat(),
                json.get("rod").getAsFloat(), json.get("rest").getAsFloat(), json.get("kick").getAsFloat(),
                json.get("max_speed").getAsFloat(), json.get("drag").getAsFloat(), json.get("friction").getAsFloat(),
                json.get("stop").getAsFloat(), PieceMotion.readSound(json), List.copyOf(parts));
    }

    /** A roda {@code ticks} depois de estar em {@code from} (a fração do último tick é interpolada). */
    public Wheel after(Wheel from, float ticks) {
        float angle = from.angle();
        float speed = from.speed();
        float left = Math.max(0F, ticks);
        for (int i = 0; i < MAX_TICKS && left > 0F && speed > 0F; i++) {
            float step = Math.min(1F, left);
            angle += speed * step;
            left -= step;
            if (step >= 1F) {
                speed = speed * drag - friction;
                if (speed < stop) {
                    speed = 0F;
                }
            }
        }
        return new Wheel(angle % 360F, speed);
    }

    /** A velocidade logo depois de uma pedalada. */
    public float kicked(float speed) {
        return Math.min(maxSpeed, speed + kick);
    }

    public Pose pose(float wheelDegrees) {
        double turn = Math.toRadians(wheelDegrees);
        double crankY = axleY + crank * Math.cos(turn);
        double crankZ = axleZ - crank * Math.sin(turn);
        double vy = crankY - hingeY, vz = crankZ - hingeZ;
        double k = (vy * vy + vz * vz + reach * reach - rod * rod) / (2 * reach);   // vy sen(f) - vz cos(f) = k
        double amplitude = Math.hypot(vy, vz);
        double pedal = Math.asin(Math.max(-1, Math.min(1, k / amplitude))) - Math.atan2(-vz, vy);
        double pinY = hingeY + reach * Math.sin(pedal);
        double pinZ = hingeZ - reach * Math.cos(pedal);
        double lean = Math.atan2(-(crankZ - pinZ), crankY - pinY);                  // da vertical para -Z
        return new Pose((float) pedal, (float) lean, (float) pinY, (float) pinZ);
    }
}
