package com.oldstories.client.camera;

import net.minecraft.network.chat.Component;
import net.neoforged.fml.event.config.ModConfigEvent;
import net.neoforged.neoforge.common.ModConfigSpec;
import net.neoforged.neoforge.common.TranslatableEnum;

/**
 * Configuração da câmera de ombro (docs/CAMERA_OMBRO.md): arquivo {@code config/oldstories-camera-client.toml},
 * editável também em Mods → Old Stories → Configurar. Só cliente. Os valores são copiados para os campos daqui ao
 * carregar e a cada mudança do arquivo; a câmera lê os campos a cada quadro.
 */
public final class CameraConfig {
    private CameraConfig() {}

    /** O ombro por cima do qual a câmera olha. */
    public enum Side implements TranslatableEnum {
        DIREITO(1), ESQUERDO(-1);

        final int sign;

        Side(int sign) {
            this.sign = sign;
        }

        @Override
        public Component getTranslatedName() {
            return Component.translatable("oldstories.configuration.camera_side." + name().toLowerCase(java.util.Locale.ROOT));
        }
    }

    public static final ModConfigSpec SPEC;
    private static final ModConfigSpec.BooleanValue ENABLED;
    private static final ModConfigSpec.EnumValue<Side> SIDE;
    private static final ModConfigSpec.DoubleValue DISTANCE;
    private static final ModConfigSpec.DoubleValue SHIFT;
    private static final ModConfigSpec.DoubleValue HEIGHT;

    private static final ModConfigSpec.BooleanValue TALK_CAMERA;
    private static final ModConfigSpec.DoubleValue TALK_BLUR;

    static boolean enabled = true;
    static Side side = Side.DIREITO;
    static float distance = 3.6F;
    static float shift = 0.85F;
    static float height = 0.15F;
    /** A conversa (docs/CONVERSA.md): a câmera vai até quem fala, e quanto o fundo sai de foco. */
    public static boolean talkCamera = true;
    public static float talkBlur = 1F;

    static {
        ModConfigSpec.Builder b = new ModConfigSpec.Builder();
        ENABLED = b.comment("A terceira pessoa (F5) por cima do ombro, com a mira no meio da tela. Desligado: a do jogo.")
                .translation("oldstories.configuration.camera_enabled")
                .define("camera_de_ombro", enabled);
        SIDE = b.comment("O ombro: DIREITO ou ESQUERDO.")
                .translation("oldstories.configuration.camera_side")
                .defineEnum("ombro", side);
        DISTANCE = b.comment("Distância atrás do jogador, em blocos (a do jogo é 4).")
                .translation("oldstories.configuration.camera_distance")
                .defineInRange("distancia", 3.6, 1.5, 8.0);
        SHIFT = b.comment("Quanto a câmera vai para o lado, em blocos.")
                .translation("oldstories.configuration.camera_shift")
                .defineInRange("deslocamento", 0.85, 0.0, 2.0);
        HEIGHT = b.comment("Quanto a câmera sobe acima dos olhos, em blocos.")
                .translation("oldstories.configuration.camera_height")
                .defineInRange("altura", 0.15, -0.5, 1.5);
        TALK_CAMERA = b.comment("Ao falar com alguém, a câmera vai até a pessoa. Desligado: a vista fica onde está.")
                .translation("oldstories.configuration.talk_camera")
                .define("camera_na_conversa", talkCamera);
        TALK_BLUR = b.comment("Quanto o fundo sai de foco na conversa: 0 desliga, 1 é o normal.")
                .translation("oldstories.configuration.talk_blur")
                .defineInRange("desfoque_na_conversa", 1.0, 0.0, 2.0);
        SPEC = b.build();
    }

    /** {@code ModConfigEvent.Loading} e {@code Reloading} (barramento do mod). */
    public static void onConfig(ModConfigEvent event) {
        if (event.getConfig().getSpec() == SPEC) {
            enabled = ENABLED.get();
            side = SIDE.get();
            distance = DISTANCE.get().floatValue();
            shift = SHIFT.get().floatValue();
            height = HEIGHT.get().floatValue();
            talkCamera = TALK_CAMERA.get();
            talkBlur = TALK_BLUR.get().floatValue();
        }
    }
}
