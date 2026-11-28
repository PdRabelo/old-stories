package com.oldstories.fx.client;

import net.minecraft.client.Minecraft;
import net.minecraft.world.entity.player.Player;

/**
 * Qualidade dos efeitos no cliente (docs/FORJA_EFEITOS_V2.md, 3.5). <b>Nada disso existe no servidor</b>: o
 * servidor nunca recusa uma skill por causa de visual (decisão 7).
 *
 * <p>Os valores vêm da configuração do cliente ({@link FxConfig}, {@code config/oldstories-fx-client.toml}, passo 9):
 * copiados para cá ao carregar e a cada mudança, porque o motor lê a cada quadro e por partícula. Os padrões abaixo
 * valem até a configuração carregar.
 */
final class FxSettings {
    private FxSettings() {}

    /** Opção "Qualidade dos efeitos" (alta). */
    static float quality = 1.0F;
    /** Efeitos lançados por outros jogadores. */
    static float otherPlayers = 0.6F;
    /** Efeitos a mais de {@link #FAR_DISTANCE} blocos da câmera. */
    static float far = 0.4F;
    static double FAR_DISTANCE = 32;
    /** Opção "tremor de câmera" (0 = desligado, 1 = 100%). Comando {@code /osfx tremor}. */
    static float shake = 1.0F;
    /**
     * Opção "reduzir clarões" (acessibilidade): corta as camadas {@code screen} marcadas como {@code flash}, limita as
     * luzes ({@code light}) a 50% e tira o piscar das luzes e dos raios. Comando {@code /osfx claroes}.
     */
    static boolean reduceFlashes = false;
    /**
     * Partículas {@code "additive"} desenhadas com a soma própria ({@link FxRenderTypes#ADDITIVE}). Desligado, elas
     * caem para a translúcida do jogo com brilho cheio, o desvio da seção 3.4 para pacotes de shaders que apagam ou
     * deixam opaca a soma. Comando {@code /osfx particulas} (passo 8, teste com shaders); vale para as que nascem depois.
     */
    static boolean additiveParticles = true;
    /** Tremor somado de todos os efeitos, em graus, nunca passa disto (antes da opção). */
    static float MAX_SHAKE = 6F;
    /** Teto de partículas V2 vivas (3.5); acima dele as não essenciais deixam de nascer. */
    static int maxParticles = 6000;

    /** Teto de alfa das camadas {@code light}. */
    static float flashCap() {
        return reduceFlashes ? 0.5F : 1F;
    }

    /** Multiplica o "flicker" das luzes e dos raios. */
    static float flickerScale() {
        return reduceFlashes ? 0F : 1F;
    }

    /** Fator de quantidade de partículas desta instância agora (camadas {@code essential} ignoram). */
    static float instanceQuality(FxInstance instance) {
        Minecraft mc = Minecraft.getInstance();
        float q = quality;
        Player self = mc.player;
        if (instance.owner >= 0 && self != null && instance.owner != self.getId()) {
            var owner = instance.level.getEntity(instance.owner);
            if (owner instanceof Player) {
                q *= otherPlayers;
            }
        }
        var camera = mc.gameRenderer.getMainCamera();
        if (camera.isInitialized()
                && camera.getPosition().distanceToSqr(instance.origin()) > FAR_DISTANCE * FAR_DISTANCE) {
            q *= far;
        }
        return q;
    }
}
