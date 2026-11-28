package com.oldstories.fx.client;

import net.minecraft.network.chat.Component;
import net.neoforged.fml.event.config.ModConfigEvent;
import net.neoforged.neoforge.common.ModConfigSpec;
import net.neoforged.neoforge.common.TranslatableEnum;

/**
 * Configuração do cliente dos efeitos V2 (docs/FORJA_EFEITOS_V2.md, 3.5; passo 9): arquivo
 * {@code config/oldstories-fx-client.toml}, editável também em Mods → Old Stories → Configurar (tela do NeoForge).
 * <b>Só cliente</b>: o servidor nunca lê nada disto (decisão 7).
 *
 * <p>As três opções de jogador ficam no topo (qualidade, tremor, reduzir clarões); o resto fica na seção
 * {@code avancado} (multiplicadores de outros jogadores e de distância, teto de partículas e de tremor, desenho das
 * partículas somadas para pacotes de shaders). Os valores entram em {@link FxSettings} ao carregar e a cada mudança do
 * arquivo; o {@code /osfx} grava aqui também.
 */
public final class FxConfig {
    private FxConfig() {}

    /** Opção "Qualidade dos efeitos". */
    public enum Quality implements TranslatableEnum {
        ALTA(1.0F), MEDIA(0.6F), BAIXA(0.3F);

        public final float factor;

        Quality(float factor) {
            this.factor = factor;
        }

        @Override
        public Component getTranslatedName() {
            return Component.translatable("oldstories.configuration.fx_quality." + name().toLowerCase());
        }
    }

    public static final ModConfigSpec SPEC;
    static final ModConfigSpec.EnumValue<Quality> QUALITY;
    static final ModConfigSpec.IntValue SHAKE;
    static final ModConfigSpec.BooleanValue REDUCE_FLASHES;
    static final ModConfigSpec.IntValue OTHER_PLAYERS;
    static final ModConfigSpec.IntValue FAR;
    static final ModConfigSpec.IntValue FAR_DISTANCE;
    static final ModConfigSpec.IntValue MAX_PARTICLES;
    static final ModConfigSpec.DoubleValue MAX_SHAKE;
    static final ModConfigSpec.BooleanValue ADDITIVE_PARTICLES;

    static {
        ModConfigSpec.Builder b = new ModConfigSpec.Builder();
        QUALITY = b.comment("Qualidade dos efeitos: ALTA (1,0), MEDIA (0,6), BAIXA (0,3). Multiplica partículas,",
                        "segmentos de malha, raios e destroços. Camadas essenciais (lama do Lamaçal, funil do Furacão) nunca somem.")
                .translation("oldstories.configuration.fx_quality")
                .defineEnum("qualidade", Quality.ALTA);
        SHAKE = b.comment("Tremor de câmera, em % (0 = desligado).")
                .translation("oldstories.configuration.fx_shake")
                .defineInRange("tremor", 100, 0, 100);
        REDUCE_FLASHES = b.comment("Reduzir clarões (acessibilidade): sem clarão branco na tela, luzes até 50%,",
                        "sem piscar de luzes, raios e chão aceso.")
                .translation("oldstories.configuration.fx_reduce_flashes")
                .define("reduzir_claroes", false);

        b.comment("Ajustes finos. Os padrões vêm da especificação (3.5).")
                .translation("oldstories.configuration.fx_advanced")
                .push("avancado");
        OTHER_PLAYERS = b.comment("Quantidade dos efeitos lançados por outros jogadores, em %.")
                .translation("oldstories.configuration.fx_other_players")
                .defineInRange("outros_jogadores", 60, 0, 100);
        FAR = b.comment("Quantidade dos efeitos longe da câmera, em %.")
                .translation("oldstories.configuration.fx_far")
                .defineInRange("longe", 40, 0, 100);
        FAR_DISTANCE = b.comment("A partir de quantos blocos da câmera um efeito conta como longe.")
                .translation("oldstories.configuration.fx_far_distance")
                .defineInRange("distancia_longe", 32, 8, 256);
        MAX_PARTICLES = b.comment("Teto de partículas V2 vivas (as não essenciais deixam de nascer acima dele).")
                .translation("oldstories.configuration.fx_max_particles")
                .defineInRange("teto_particulas", 6000, 500, 30000);
        MAX_SHAKE = b.comment("Teto do tremor somado de todos os efeitos, em graus (antes da opção de tremor).")
                .translation("oldstories.configuration.fx_max_shake")
                .defineInRange("teto_tremor", 6.0, 0.0, 20.0);
        ADDITIVE_PARTICLES = b.comment("Partículas somadas com a soma própria (padrão). Desligado: translúcidas com brilho",
                        "cheio, para pacotes de shaders que apagam ou deixam opaca a soma. Vale para as que nascem depois.")
                .translation("oldstories.configuration.fx_additive_particles")
                .define("particulas_somadas", true);
        b.pop();
        SPEC = b.build();
    }

    /** {@code ModConfigEvent.Loading} e {@code Reloading} (barramento do mod). */
    public static void onConfig(ModConfigEvent event) {
        if (event.getConfig().getSpec() == SPEC) {
            apply();
        }
    }

    /** Copia os valores para {@link FxSettings}, que é o que o motor lê a cada quadro. */
    static void apply() {
        FxSettings.quality = QUALITY.get().factor;
        FxSettings.shake = SHAKE.get() / 100F;
        FxSettings.reduceFlashes = REDUCE_FLASHES.get();
        FxSettings.otherPlayers = OTHER_PLAYERS.get() / 100F;
        FxSettings.far = FAR.get() / 100F;
        FxSettings.FAR_DISTANCE = FAR_DISTANCE.get();
        FxSettings.maxParticles = MAX_PARTICLES.get();
        FxSettings.MAX_SHAKE = MAX_SHAKE.get().floatValue();
        FxSettings.additiveParticles = ADDITIVE_PARTICLES.get();
    }

    /** Muda um valor pelo comando, grava o arquivo e aplica na hora (o vigia do arquivo reaplica depois, igual). */
    static <T> void set(ModConfigSpec.ConfigValue<T> value, T v) {
        value.set(v);
        if (SPEC.isLoaded()) {
            SPEC.save();
        }
        apply();
    }
}
