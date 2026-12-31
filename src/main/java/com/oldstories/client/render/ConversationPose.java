package com.oldstories.client.render;

import java.io.Reader;
import java.util.HashMap;
import java.util.Map;

import com.google.gson.Gson;
import com.google.gson.JsonArray;
import com.google.gson.JsonObject;
import com.oldstories.OldStories;
import com.oldstories.client.camera.ConversationCamera;

import net.minecraft.client.model.PlayerModel;
import net.minecraft.client.model.geom.ModelPart;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.packs.resources.ResourceManager;
import net.minecraft.util.Mth;
import net.minecraft.world.entity.LivingEntity;

/**
 * O corpo de quem fala na conversa (docs/CONVERSA.md): o gesto da fala, as mãos que se mexem enquanto o texto sai e a respiração. Os
 * gestos são quadros-chave em {@code assets/oldstories/interface/gestures.json}, relidos com F3+T, somados à pose parada.
 *
 * <p>Só na tela de quem conversa: cada um vê o NPC virado para si.
 */
public final class ConversationPose {
    private ConversationPose() {}

    private static final ResourceLocation FILE = ResourceLocation.fromNamespaceAndPath(OldStories.MODID, "interface/gestures.json");
    private static final String[] PARTS = {"head", "torso", "right_arm", "left_arm"};
    private static final int HEAD = 0, TORSO = 3, RIGHT = 6, LEFT = 9, SIZE = 12;
    /** Quanto o corpo corre atrás do gesto: alto = seco, baixo = mole. Emenda um gesto no outro sozinho. */
    private static final float FOLLOW = 13F;
    /** O quadril, em px do modelo: o tronco se inclina em volta dele. */
    private static final float HIP = 12F;

    /** Quadros-chave de uma parte: {segundo, x, y, z} em graus. */
    private record Gesture(float length, boolean hold, boolean still, float[][][] parts) {}

    private static final Map<String, Gesture> GESTURES = new HashMap<>();

    private static String gesture = "";
    private static float seconds;
    private static float clock;
    private static float talking;
    private static boolean speaking;
    private static final float[] POSE = new float[SIZE];

    public static void reload(ResourceManager manager) {
        GESTURES.clear();
        try (Reader reader = manager.getResourceOrThrow(FILE).openAsReader()) {
            JsonObject root = new Gson().fromJson(reader, JsonObject.class);
            for (String name : root.keySet()) {
                if (name.startsWith("_")) {
                    continue;
                }
                JsonObject o = root.getAsJsonObject(name);
                float[][][] parts = new float[PARTS.length][][];
                float length = 0F;
                for (int p = 0; p < PARTS.length; p++) {
                    JsonArray keys = o.has(PARTS[p]) ? o.getAsJsonArray(PARTS[p]) : new JsonArray();
                    parts[p] = new float[keys.size()][4];
                    for (int k = 0; k < keys.size(); k++) {
                        for (int i = 0; i < 4; i++) {
                            parts[p][k][i] = keys.get(k).getAsJsonArray().get(i).getAsFloat();
                        }
                        length = Math.max(length, parts[p][k][0]);
                    }
                }
                GESTURES.put(name, new Gesture(length, o.has("hold") && o.get("hold").getAsBoolean(),
                        o.has("still") && o.get("still").getAsBoolean(), parts));
            }
        } catch (Exception e) {
            OldStories.LOGGER.error("Falha lendo {}: {}", FILE, e.toString());
        }
    }

    /** A fala nova: o gesto dela, ou só as mãos de quem conversa. */
    public static void play(String name) {
        if (!name.isEmpty() && !GESTURES.containsKey(name)) {
            OldStories.LOGGER.warn("gesto de conversa desconhecido: {} (ver {})", name, FILE);
        }
        gesture = name;
        seconds = 0F;
    }

    /** O texto ainda está saindo. */
    public static void speaking(boolean now) {
        speaking = now;
    }

    public static void reset() {
        gesture = "";
        speaking = false;
        talking = 0F;
        java.util.Arrays.fill(POSE, 0F);
    }

    /** Uma vez por quadro, antes de o mundo ser desenhado. */
    public static void frame(float dt, boolean leaving) {
        clock += dt;
        seconds += dt;
        talking += ((speaking && !leaving ? 1F : 0F) - talking) * (1F - (float) Math.exp(-6F * dt));
        float[] wanted = new float[SIZE];
        Gesture now = leaving ? null : GESTURES.get(gesture);
        boolean over = now == null || !now.hold && seconds > now.length;
        if (!over) {
            for (int p = 0; p < PARTS.length; p++) {
                sample(now.parts[p], seconds, wanted, p * 3);
            }
        }
        boolean still = now != null && now.still;
        if (!still) {
            // a fala: a cabeça marca as sílabas fortes, e as mãos soltas sobem um pouco, desencontradas
            wanted[HEAD] += talking * (Mth.sin(clock * 5.1F) * 1.8F + Mth.sin(clock * 2.3F) * 1.6F);
            wanted[HEAD + 1] += talking * Mth.sin(clock * 1.7F) * 2.5F;
            wanted[HEAD + 2] += talking * Mth.sin(clock * 1.3F + 1F) * 1.5F;
            if (over) {
                float right = Math.max(0F, Mth.sin(clock * 1.9F)), left = Math.max(0F, Mth.sin(clock * 1.9F + 2.4F));
                wanted[RIGHT] -= talking * right * 34F;
                wanted[RIGHT + 1] -= talking * right * 16F;
                wanted[LEFT] -= talking * left * 28F;
                wanted[LEFT + 1] += talking * left * 16F;
            }
        }
        wanted[TORSO] += Mth.sin(clock * 1.5F) * 0.6F;
        float k = 1F - (float) Math.exp(-FOLLOW * dt);
        for (int i = 0; i < SIZE; i++) {
            POSE[i] += (wanted[i] - POSE[i]) * k;
        }
    }

    private static void sample(float[][] keys, float at, float[] out, int offset) {
        if (keys.length == 0) {
            return;
        }
        int next = 0;
        while (next < keys.length && keys[next][0] <= at) {
            next++;
        }
        float[] b = keys[Math.min(next, keys.length - 1)];
        float[] a = next == 0 ? new float[4] : keys[next - 1];
        float t = b[0] <= a[0] ? 1F : Mth.clamp((at - a[0]) / (b[0] - a[0]), 0F, 1F);
        t = t * t * (3F - 2F * t);
        for (int i = 0; i < 3; i++) {
            out[offset + i] += Mth.lerp(t, a[i + 1], b[i + 1]);
        }
    }

    /** Soma o gesto à pose que o jogo acabou de montar. */
    private static void apply(PlayerModel<?> m) {
        float s = ConversationCamera.strength() * Mth.DEG_TO_RAD;
        turn(m.rightArm, RIGHT, s);
        turn(m.leftArm, LEFT, s);
        turn(m.head, HEAD, s);
        float lean = POSE[TORSO] * s, twist = POSE[TORSO + 1] * s;
        m.body.xRot += lean;
        m.body.yRot += twist;
        for (ModelPart part : new ModelPart[] {m.head, m.body, m.rightArm, m.leftArm}) {
            // gira o ombro em volta do pescoço e depois tudo em volta do quadril
            float x = part.x * Mth.cos(twist) + part.z * Mth.sin(twist);
            float z = part.z * Mth.cos(twist) - part.x * Mth.sin(twist);
            float y = part.y - HIP;
            part.x = x;
            part.y = HIP + y * Mth.cos(lean) - z * Mth.sin(lean);
            part.z = y * Mth.sin(lean) + z * Mth.cos(lean);
        }
        m.rightArm.yRot += twist;
        m.leftArm.yRot += twist;
        m.rightArm.xRot += lean;
        m.leftArm.xRot += lean;
    }

    private static void turn(ModelPart part, int at, float s) {
        part.xRot += POSE[at] * s;
        part.yRot += POSE[at + 1] * s;
        part.zRot += POSE[at + 2] * s;
    }

    /** O modelo dos NPCs: o do jogador, com o gesto de quem está falando com quem olha. */
    static final class Model<T extends LivingEntity> extends PlayerModel<T> {
        Model(ModelPart root) {
            super(root, false);
        }

        @Override
        public void setupAnim(T entity, float limbSwing, float limbSwingAmount, float ageInTicks, float netHeadYaw, float headPitch) {
            // o modelo é um só para todos: o que a pose do jogo não zera, a última conversa deixou
            head.x = head.z = head.zRot = 0F;
            body.x = body.z = body.zRot = 0F;
            super.setupAnim(entity, limbSwing, limbSwingAmount, ageInTicks, netHeadYaw, headPitch);
            if (ConversationCamera.isSpeaker(entity)) {
                apply(this);
            }
            hat.copyFrom(head);
            jacket.copyFrom(body);
            rightSleeve.copyFrom(rightArm);
            leftSleeve.copyFrom(leftArm);
        }
    }
}
