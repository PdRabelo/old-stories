package com.oldstories.fx.client;

import java.util.List;

import com.google.gson.JsonObject;
import com.oldstories.fx.FxRandom;

import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.phys.Vec3;

/**
 * Camada {@code particle}: partículas com textura nossa e física local (3.2).
 *
 * <pre>
 * {"type": "particle", "name": "faiscas", "from": 0, "to": 10, "essential": false,
 *  "sprite": "oldstories:veil_spark", "frames": "life", "frame_ticks": 2,
 *  "blend": "additive", "bright": true,
 *  "rate": [[0, 6], [1, 0]], "burst": 12,
 *  "shape": {"kind": "ring", "radius": 1.2}, "offset": [0, 0.1, 0],
 *  "life": [10, 16], "speed": [0.05, 0.12], "dir": "out", "spread": 0.02,
 *  "gravity": 0.0, "drag": 0.96, "collide": false,
 *  "vortex": {"spin": 0.15, "pull": 0.0, "lift": 0.0},
 *  "attract": {"point": [0, 1, 0], "strength": 0.02},
 *  "turbulence": {"strength": 0.01, "scale": 1.5, "speed": 0.05},
 *  "size": [[0, 0.1], [0.2, 0.25], [1, 0]], "size_var": 0.2,
 *  "color": [[0, "#ffffff"], [1, "#3fa0ff"]], "alpha": [[0, 1], [1, 0]],
 *  "spin": [-0.2, 0.2], "roll": true, "ground_tint": 0, "along_path": false, "inherit": 0}
 * </pre>
 *
 * <ul>
 *   <li>{@code rate}: partículas por tick, curva no tempo da camada; a parte fracionária sai por sorteio
 *       determinístico do tick. {@code burst}: extras no tick {@code from}.</li>
 *   <li>{@code frames}: {@code life} (a folha anda ao longo da vida), {@code loop} (a cada {@code frame_ticks}),
 *       {@code random} (um quadro sorteado, parado).</li>
 *   <li>{@code dir}: none, out, in, up, down, forward, back, away (como no V1). {@code speed} em blocos/tick.</li>
 *   <li>{@code gravity} em blocos/tick² (positivo cai), {@code drag} multiplica a velocidade por tick.</li>
 *   <li>{@code vortex}: gira em volta do eixo vertical da origem ({@code spin} rad/tick), puxa para o eixo
 *       ({@code pull} blocos/tick) e sobe ({@code lift} blocos/tick). {@code attract}: aceleração rumo a um ponto
 *       local. {@code turbulence}: ruído suave somado à velocidade.</li>
 *   <li>{@code size} em blocos (meia largura do quadrado, como o {@code quadSize} do jogo), {@code color} em
 *       OKLab, {@code alpha} 0..1, todos por vida da partícula. {@code spin}: giro na tela, rad/tick.</li>
 *   <li>{@code blend}: {@code additive} (luz somada; {@code alpha} vira intensidade) ou {@code translucent}.</li>
 *   <li>{@code ground_tint} (0..1, passo 6): a cor multiplica a do chão embaixo do efeito
 *       ({@link FxInstance#groundColor()}), lida quando a partícula nasce: a poeira do furacão sai da cor da terra,
 *       da areia ou da neve por onde ele passa. 0 = só a cor da camada.</li>
 *   <li>{@code along_path} (migração do Jato d'Água): as partículas do tick nascem repartidas no caminho que a
 *       instância andou nesse tick ({@link FxInstance#moved()}), não só na posição de agora: atrás de um projétil a
 *       1,8 bloco/tick não ficam buracos. {@code inherit}: fração desse movimento somada à velocidade (gota que
 *       sai do jato ainda vai um pouco para a frente).</li>
 *   <li>{@code own_view: false}: quem carrega o efeito não a vê em primeira pessoa (o vapor dos próprios ombros
 *       taparia a tela); os outros veem, e ele também em terceira. {@code own_scale}: ali ela nasce, mas do tamanho
 *       vezes isto.</li>
 * </ul>
 */
final class FxParticleLayer extends FxLayer {
    final List<ResourceLocation> sprites;
    final String frameMode;
    final float frameTicks;
    final boolean additive;
    final boolean bright;
    final FxCurve rate;
    final int burst;
    final FxShape shape;
    final Vec3 offset;
    /** Altura em blocos somada ao "offset", que não cresce com o raio. */
    final float lift;
    final float[] life;
    final float[] speed;
    final String dir;
    final float spread;
    final float gravity;
    final float drag;
    final boolean collide;
    final float vortexSpin;
    final float vortexPull;
    final float vortexLift;
    final Vec3 attractPoint;
    final float attractStrength;
    final float turbulence;
    final float turbulenceScale;
    final float turbulenceSpeed;
    final FxCurve size;
    final float sizeVar;
    final FxColorCurve color;
    final FxCurve alpha;
    final float[] spin;
    final boolean roll;
    final float groundTint;
    final boolean alongPath;
    final float inherit;
    final boolean ownView;
    final float ownScale;

    FxParticleLayer(JsonObject json, int index, FxSprites.Resolver resolver) {
        super(json, index);
        this.sprites = resolver.frames(FxJson.string(json, "sprite", "oldstories:fx_glow"));
        this.frameMode = FxJson.string(json, "frames", "life");
        if (!List.of("life", "loop", "random").contains(frameMode)) {
            throw new IllegalArgumentException("frames desconhecido: " + frameMode);
        }
        this.frameTicks = Math.max(0.1F, FxJson.number(json, "frame_ticks", 2));
        String blend = FxJson.string(json, "blend", "translucent");
        if (!blend.equals("additive") && !blend.equals("translucent")) {
            throw new IllegalArgumentException("blend desconhecido: " + blend);
        }
        this.additive = blend.equals("additive");
        this.bright = FxJson.bool(json, "bright", additive);
        this.rate = FxCurve.parse(json.get("rate"), FxCurve.ZERO);
        this.burst = Math.max(0, FxJson.integer(json, "burst", 0));
        this.shape = FxShape.parse(FxJson.object(json, "shape"));
        this.offset = FxJson.vec(json, "offset", Vec3.ZERO);
        this.lift = FxJson.number(json, "lift", 0);
        this.life = FxJson.range(json, "life", 20);
        this.life[0] = Math.max(1, life[0]);
        this.life[1] = Math.max(life[0], life[1]);
        this.speed = FxJson.range(json, "speed", 0);
        this.dir = FxJson.string(json, "dir", "none");
        if (!List.of("none", "out", "in", "up", "down", "forward", "back", "away").contains(dir)) {
            throw new IllegalArgumentException("dir desconhecido: " + dir);
        }
        this.spread = FxJson.number(json, "spread", 0);
        this.gravity = FxJson.number(json, "gravity", 0);
        this.drag = Math.max(0, Math.min(1, FxJson.number(json, "drag", 1)));
        this.collide = FxJson.bool(json, "collide", false);
        JsonObject vortex = FxJson.object(json, "vortex");
        this.vortexSpin = vortex == null ? 0 : FxJson.number(vortex, "spin", 0);
        this.vortexPull = vortex == null ? 0 : FxJson.number(vortex, "pull", 0);
        this.vortexLift = vortex == null ? 0 : FxJson.number(vortex, "lift", 0);
        JsonObject attract = FxJson.object(json, "attract");
        this.attractPoint = attract == null ? Vec3.ZERO : FxJson.vec(attract, "point", Vec3.ZERO);
        this.attractStrength = attract == null ? 0 : FxJson.number(attract, "strength", 0);
        JsonObject turb = FxJson.object(json, "turbulence");
        this.turbulence = turb == null ? 0 : FxJson.number(turb, "strength", 0);
        this.turbulenceScale = turb == null ? 1 : Math.max(0.05F, FxJson.number(turb, "scale", 1.5F));
        this.turbulenceSpeed = turb == null ? 0 : FxJson.number(turb, "speed", 0.05F);
        this.size = FxCurve.parse(json.get("size"), FxCurve.constant(0.1F));
        this.sizeVar = Math.max(0, Math.min(1, FxJson.number(json, "size_var", 0)));
        this.color = FxColorCurve.parse(json.get("color"), FxColorCurve.WHITE);
        this.alpha = FxCurve.parse(json.get("alpha"), FxCurve.ONE);
        this.spin = FxJson.range(json, "spin", 0);
        this.roll = FxJson.bool(json, "roll", true);
        this.groundTint = Math.max(0, Math.min(1, FxJson.number(json, "ground_tint", 0)));
        this.alongPath = FxJson.bool(json, "along_path", false);
        this.inherit = FxJson.number(json, "inherit", 0);
        this.ownView = FxJson.bool(json, "own_view", true);
        this.ownScale = Math.max(0, Math.min(1, FxJson.number(json, "own_scale", 1)));
    }

    @Override
    int tail() {
        return (int) Math.ceil(life[1]);
    }

    @Override
    boolean usesSteps() {
        return shape.kind().equals("steps");
    }

    /** Forma {@code strikes}: nasce onde os raios ({@code bolt}) tocaram neste tick, {@code rate} por ponto. */
    boolean usesStrikes() {
        return shape.kind().equals("strikes");
    }

    /** Forma {@code body}: nasce na pele da entidade seguida, com tamanho e velocidade na medida do corpo. */
    boolean usesBody() {
        return shape.kind().equals("body");
    }

    /**
     * Quantas partículas o tick pede (sem a redução de qualidade). Determinístico. Na forma {@code steps}, a conta
     * é por passo: {@code rate} partículas para cada passo deste tick.
     */
    int count(FxInstance instance, int tick) {
        float r = Math.max(0, rate.at(progress(tick)));
        int n = (int) r;
        if (FxRandom.of(instance.tickSeed(), hash, tick).nextDouble() < r - n) {
            n++;
        }
        if (tick == from) {
            n += burst;
        }
        if (usesStrikes()) {
            return n * instance.localStrikes().length;
        }
        return usesSteps() ? n * instance.localSteps().length : n;
    }

    @Override
    void tick(FxInstance instance, int tick, int late) {
        if (!active(tick) || !ownView && instance.throughOwnEyes()) {
            return;
        }
        int n = count(instance, tick);
        if (n == 0) {
            return;
        }
        float quality = essential ? 1F : instance.quality();
        for (int i = 0; i < n; i++) {
            FxRandom rnd = FxRandom.of(instance.tickSeed(), hash, tick, i);
            //  o sorteio de "fica" vem primeiro e sempre: com qualidade menor some um subconjunto das MESMAS
            //  partículas, e as que ficam são idênticas às da qualidade alta.
            boolean keep = rnd.nextDouble() < quality;
            if (!keep || (!essential && !FxParticle.hasRoom())) {
                continue;
            }
            FxShape.Local local = shape.sample(i, n, rnd, instance.scale,
                    usesStrikes() ? instance.localStrikes()
                            : usesSteps() ? instance.localSteps() : instance.localSources());
            Vec3 pos;
            float unit = 1F;
            if (usesBody()) {
                //  o ponto e a direção vêm do modelo desenhado; mob ainda não desenhado: nada a pôr em cima
                var skin = instance.bodyPoint(rnd, shape.height());
                if (skin == null) {
                    continue;
                }
                unit = instance.bodyScale();
                pos = skin.pos().add(instance.toWorldDir(offset.scale(unit)));
                local = new FxShape.Local(Vec3.ZERO, instance.toLocalDir(skin.normal()));
            } else {
                pos = instance.toWorld(local.pos().add(offset.scale(instance.scale)).add(0, lift, 0));
            }
            Vec3 velocity = velocity(local, rnd);
            if (spread > 0) {
                velocity = velocity.add(rnd.nextGaussian() * spread, rnd.nextGaussian() * spread,
                        rnd.nextGaussian() * spread);
            }
            if (unit != 1F) {
                velocity = velocity.scale(unit);
            }
            if (instance.aims() && dir.equals("forward")) {
                velocity = velocity.scale(instance.scale);      // o voo cobre a distância até o alvo no mesmo tempo
            }
            Vec3 vel = instance.toWorldDir(velocity);
            if (alongPath) {
                //  a partícula i de n nasce no ponto (i + 0,5)/n do caminho do tick (a última, perto da cabeça)
                pos = pos.subtract(instance.moved().scale(1 - (i + 0.5) / n));
            }
            if (inherit != 0) {
                vel = vel.add(instance.moved().scale(inherit));
            }
            FxParticle particle = new FxParticle(instance, this, rnd, pos, vel);
            particle.fastForward(late);
            instance.spawn(particle);
        }
    }

    private Vec3 velocity(FxShape.Local local, FxRandom rnd) {
        double s = speed[0] + (speed[1] - speed[0]) * rnd.nextDouble();
        if (s == 0) {
            return Vec3.ZERO;
        }
        Vec3 d = local.dir();
        Vec3 v = switch (dir) {
            case "out" -> new Vec3(d.x, 0, d.z);
            case "in" -> new Vec3(-d.x, 0, -d.z);
            case "up" -> new Vec3(0, 1, 0);
            case "down" -> new Vec3(0, -1, 0);
            case "forward" -> new Vec3(1, 0, 0);
            case "back" -> new Vec3(-1, 0, 0);
            case "away" -> d;
            default -> Vec3.ZERO;
        };
        double n = v.length();
        return n < 1.0E-9 ? Vec3.ZERO : v.scale(s / n);
    }
}
