package com.oldstories.entity;

import software.bernie.geckolib.animatable.GeoAnimatable;
import software.bernie.geckolib.animation.AnimationController;

/**
 * Controlador do GeckoLib que INTEGRA o tempo da animação em vez de multiplicá-lo.
 *
 * O GeckoLib 4.9.3 calcula {@code tempo = velocidade * (tick - tickOffset)}: mudar a velocidade no meio
 * da animação reescala todo o tempo já decorrido e a animação pula de quadro. Aqui o tempo é a soma de
 * {@code velocidade * (tick - último tick)}, então a velocidade pode mudar a cada quadro (a caminhada
 * acompanha a velocidade real do mob) sem pulo.
 *
 * Mesmas regras de reinício do original: quando o GeckoLib pede o reinício do tempo (troca de animação,
 * fim da transição, volta do loop) o acumulador zera junto com o {@code tickOffset}.
 */
public class PhasedAnimationController<T extends GeoAnimatable> extends AnimationController<T> {
    /** Tempo da animação já integrado (ticks de animação). */
    private double accumulated;
    /** Último tick visto; NaN antes do primeiro. */
    private double lastTick = Double.NaN;

    public PhasedAnimationController(T animatable, String name, int transitionTicks,
                                     AnimationStateHandler<T> handler) {
        super(animatable, name, transitionTicks, handler);
    }

    @Override
    protected double adjustTick(double tick) {
        if (this.shouldResetTick) {
            if (getAnimationState() != State.STOPPED) {
                this.tickOffset = tick;
                this.accumulated = 0;
            } else {
                // Como no original: parado, o offset antigo continua valendo (o tempo segue dele).
                this.accumulated = getAnimationSpeed() * Math.max(tick - this.tickOffset, 0);
            }
            this.lastTick = tick;
            this.shouldResetTick = false;
            return 0;
        }
        if (Double.isNaN(this.lastTick)) {
            // Primeira chamada: equivale ao original (tempo desde o offset, na velocidade de agora).
            this.accumulated = getAnimationSpeed() * Math.max(tick - this.tickOffset, 0);
            this.lastTick = tick;
            return this.accumulated;
        }
        double dt = tick - this.lastTick;
        if (dt > 0) {
            // A mesma chamada se repete com o mesmo tick dentro de um quadro: dt = 0 não soma nada.
            this.accumulated += getAnimationSpeed() * dt;
            this.lastTick = tick;
        }
        return this.accumulated;
    }
}
