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
    private static final ModConfigSpec.DoubleValue COMBAT_DISTANCE;
    private static final ModConfigSpec.DoubleValue SHIFT;
    private static final ModConfigSpec.DoubleValue HEIGHT;

    static boolean enabled = true;
    static Side side = Side.DIREITO;
    static float distance = 3.0F;
    static float combatDistance = 3.6F;
    static float shift = 0.85F;
    static float height = 0.15F;

    static {
        ModConfigSpec.Builder b = new ModConfigSpec.Builder();
        ENABLED = b.comment("A terceira pessoa (F5) por cima do ombro, com a mira no meio da tela. Desligado: a do jogo.")
                .translation("oldstories.configuration.camera_enabled")
                .define("camera_de_ombro", enabled);
        SIDE = b.comment("O ombro: DIREITO ou ESQUERDO. A tecla de trocar de ombro grava aqui.")
                .translation("oldstories.configuration.camera_side")
                .defineEnum("ombro", side);
        DISTANCE = b.comment("Distância atrás do jogador, em blocos (a do jogo é 4).")
                .translation("oldstories.configuration.camera_distance")
                .defineInRange("distancia", 3.0, 1.5, 8.0);
        COMBAT_DISTANCE = b.comment("Distância no modo de combate ou com arma de corpo a corpo na mão.")
                .translation("oldstories.configuration.camera_combat_distance")
                .defineInRange("distancia_combate", 3.6, 1.5, 8.0);
        SHIFT = b.comment("Quanto a câmera vai para o lado, em blocos.")
                .translation("oldstories.configuration.camera_shift")
                .defineInRange("deslocamento", 0.85, 0.0, 2.0);
        HEIGHT = b.comment("Quanto a câmera sobe acima dos olhos, em blocos.")
                .translation("oldstories.configuration.camera_height")
                .defineInRange("altura", 0.15, -0.5, 1.5);
        SPEC = b.build();
    }

    /** {@code ModConfigEvent.Loading} e {@code Reloading} (barramento do mod). */
    public static void onConfig(ModConfigEvent event) {
        if (event.getConfig().getSpec() == SPEC) {
            enabled = ENABLED.get();
            side = SIDE.get();
            distance = DISTANCE.get().floatValue();
            combatDistance = COMBAT_DISTANCE.get().floatValue();
            shift = SHIFT.get().floatValue();
            height = HEIGHT.get().floatValue();
        }
    }

    /** Troca de ombro e grava. */
    static void swapSide() {
        side = side == Side.DIREITO ? Side.ESQUERDO : Side.DIREITO;
        if (SPEC.isLoaded()) {
            SIDE.set(side);
            SPEC.save();
        }
    }
}
