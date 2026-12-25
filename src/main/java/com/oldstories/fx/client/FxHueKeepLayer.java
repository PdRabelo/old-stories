package com.oldstories.fx.client;

import com.google.gson.JsonObject;

import net.minecraft.client.Minecraft;
import net.minecraft.util.Mth;
import net.minecraft.world.entity.Entity;

/**
 * Camada {@code hue_keep}: tira as cores da tela, menos as de uma faixa de matiz (o Último Suspiro). Pós-processamento
 * de verdade ({@link FxPost}), só na tela de quem carrega o efeito, em primeira ou terceira pessoa. Alcança o mundo e a
 * mão; a interface e as camadas {@code screen} são desenhadas depois e ficam com a cor.
 *
 * <pre>
 * {"type": "hue_keep", "name": "sem_cor", "from": 0, "to": 75,
 *  "strength": [[0, 0], [0.1, 1], [0.75, 1], [1, 0]],   quanto da cor sai, ao longo da camada (entrada e saída aqui)
 *  "hue": [255, 320],     faixa preservada, em graus (0 vermelho, 120 verde, 240 azul); pode cruzar o 360
 *  "soft": 18,            graus em que a cor some fora da faixa
 *  "min_sat": 0.12}       saturação abaixo da qual a cor sai mesmo dentro da faixa (0 = não olha)
 * </pre>
 *
 * <p>Com dois efeitos ao mesmo tempo, vale o mais forte.
 */
final class FxHueKeepLayer extends FxLayer {
    final FxCurve strength;
    /** Meio da faixa e metade dela, em graus. */
    final float center;
    final float half;
    final float soft;
    final float minSat;

    FxHueKeepLayer(JsonObject json, int index) {
        super(json, index);
        this.strength = FxCurve.parse(json.get("strength"), FxCurve.ONE);
        if (!json.has("hue")) {
            throw new IllegalArgumentException("hue_keep sem 'hue' (a faixa preservada)");
        }
        //  a ordem conta ([330, 20] cruza o vermelho), por isso não é FxJson.range
        var hue = json.getAsJsonArray("hue");
        float first = hue.get(0).getAsFloat();
        float span = hue.get(1).getAsFloat() - first;
        if (span < 0) {
            span += 360F;
        }
        this.half = Math.min(span, 360F) / 2F;
        this.center = Mth.positiveModulo(first + half, 360F);
        this.soft = Math.max(0.001F, FxJson.number(json, "soft", 15));
        this.minSat = Mth.clamp(FxJson.number(json, "min_sat", 0), 0F, 1F);
    }

    @Override
    void tick(FxInstance instance, int tick, int late) {
    }

    /** Quanto da cor sai agora na tela deste jogador (0 = a camada não é dele, ou não está ativa). */
    float strength(FxInstance instance, float partialTick) {
        Minecraft mc = Minecraft.getInstance();
        Entity eyes = mc.getCameraEntity();
        if (instance.level != mc.level || eyes == null || !eyes.isAlive() || !instance.ownBody()) {
            return 0;
        }
        //  quem renasce ou muda de dimensão é outra entidade com o mesmo id: o efeito da vida passada não vale nela
        if (instance.state.computeIfAbsent(this, k -> eyes) != eyes) {
            return 0;
        }
        float tick = instance.renderTick(partialTick);
        if (tick < from || tick > to + 1) {
            return 0;
        }
        return Mth.clamp(strength.at(Mth.clamp(to > from ? (tick - from) / (to - from) : 0F, 0F, 1F)), 0F, 1F);
    }
}
