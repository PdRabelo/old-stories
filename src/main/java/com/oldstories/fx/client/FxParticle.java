package com.oldstories.fx.client;

import com.oldstories.fx.FxRandom;

import net.minecraft.client.multiplayer.ClientLevel;
import net.minecraft.client.particle.ParticleRenderType;
import net.minecraft.client.particle.TextureSheetParticle;
import net.minecraft.client.renderer.LightTexture;
import net.minecraft.client.renderer.texture.TextureAtlasSprite;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;

/**
 * A partícula do motor V2: textura do atlas de partículas, curvas de tamanho, cor e alfa por vida, e a física da
 * camada (gravidade, arrasto, vórtice, atração, turbulência, colisão opcional).
 *
 * <p>Não passa por {@code ParticleType}: o cliente cria e entrega direto ao {@code ParticleEngine}
 * ({@code add}, público). Por isso o servidor nunca manda partícula; manda o efeito (um pacote).
 *
 * <p>Idade em ponto flutuante: a câmera lenta de depuração ({@code /osfx play ... slow 4}) avança o tempo da
 * partícula em frações de tick, e a física escala junto.
 */
final class FxParticle extends TextureSheetParticle {
    /** Partículas vivas contadas no tick anterior, e as criadas neste: a conta se corrige sozinha. */
    private static int liveLastTick;
    private static int liveThisTick;
    private static int spawnedThisTick;

    private final FxInstance instance;
    private final FxParticleLayer layer;
    private final TextureAtlasSprite[] frames;
    private final float life;
    private final float sizeScale;
    private final float spinSpeed;
    private final int randomFrame;
    private final long noiseSeed;
    private float ageF;
    private float size;
    private float oSize;
    private final float[] rgb = new float[3];
    /**
     * Soma de verdade, ou o desvio translúcido com brilho cheio ({@link FxSettings#additiveParticles}, passo 8). Fixo
     * ao nascer: o motor de partículas agrupa pelo tipo de desenho na entrada.
     */
    private final boolean additive = FxSettings.additiveParticles;
    /** Cor do chão misturada pelo {@code ground_tint} (multiplica a cor da camada); null = sem tinta. */
    private final float[] tint;

    FxParticle(FxInstance instance, FxParticleLayer layer, FxRandom rnd, Vec3 pos, Vec3 velocity) {
        super((ClientLevel) instance.level, pos.x, pos.y, pos.z);
        this.instance = instance;
        this.layer = layer;
        this.frames = FxSprites.get(layer.sprites);
        this.life = (float) rnd.range(layer.life[0], layer.life[1] + 1.0E-3);
        this.sizeScale = (1F + layer.sizeVar * (float) (rnd.nextDouble() * 2 - 1)) * (layer.usesBody() ? instance.bodyScale() : 1F)
                * (layer.ownScale < 1F && instance.throughOwnEyes() ? layer.ownScale : 1F);
        this.spinSpeed = (float) rnd.range(layer.spin[0], layer.spin[1]);
        this.randomFrame = rnd.nextInt(frames.length);
        this.noiseSeed = rnd.nextLong();
        this.roll = layer.roll ? (float) (rnd.nextDouble() * Math.PI * 2) : 0F;
        if (layer.groundTint > 0) {
            float[] g = instance.groundColor();
            float k = layer.groundTint;
            this.tint = new float[] {1 + (g[0] - 1) * k, 1 + (g[1] - 1) * k, 1 + (g[2] - 1) * k};
        } else {
            this.tint = null;
        }
        this.oRoll = roll;
        this.xd = velocity.x;
        this.yd = velocity.y;
        this.zd = velocity.z;
        this.hasPhysics = layer.collide;
        this.gravity = 0F;
        this.friction = 1F;
        this.lifetime = (int) Math.ceil(life);
        this.setSize(0.1F, 0.1F);
        spawnedThisTick++;
        updateLook();
        this.oSize = size;
    }

    /** Ainda cabe partícula não essencial? */
    static boolean hasRoom() {
        return liveLastTick + spawnedThisTick < FxSettings.maxParticles;
    }

    /** Chamado pelo {@link FxClient} no fim de cada tick do cliente. */
    static void endTick() {
        liveLastTick = liveThisTick;
        liveThisTick = 0;
        spawnedThisTick = 0;
    }

    static int live() {
        return liveLastTick;
    }

    /** Nasce já com {@code ticks} de idade (instância atrasada). */
    void fastForward(int ticks) {
        for (int i = 0; i < ticks && !removed; i++) {
            step();
        }
        xo = x;
        yo = y;
        zo = z;
        oRoll = roll;
        oSize = size;
    }

    @Override
    public void tick() {
        if (FxDebug.enabled) {
            long t0 = System.nanoTime();
            step();
            FxDebug.particle(instance, layer, System.nanoTime() - t0);
        } else {
            step();
        }
    }

    /** Um tick da partícula (vida, física, aparência). */
    private void step() {
        liveThisTick++;
        xo = x;
        yo = y;
        zo = z;
        oRoll = roll;
        oSize = size;
        float dt = instance.timeScale;
        ageF += dt;
        age = (int) ageF;
        if (ageF >= life) {
            remove();
            return;
        }
        //  forças
        yd -= layer.gravity * dt;
        if (layer.attractStrength != 0) {
            Vec3 target = instance.toWorld(layer.attractPoint.scale(instance.scale));
            Vec3 to = target.subtract(x, y, z);
            double n = to.length();
            if (n > 1.0E-4) {
                double k = layer.attractStrength * dt / n;
                xd += to.x * k;
                yd += to.y * k;
                zd += to.z * k;
            }
        }
        if (layer.turbulence != 0) {
            double s = 1.0 / layer.turbulenceScale;
            double w = ageF * layer.turbulenceSpeed;
            double k = layer.turbulence * dt;
            xd += FxNoise.sample(noiseSeed, x * s + w, y * s, z * s) * k;
            yd += FxNoise.sample(noiseSeed + 1, x * s, y * s + w, z * s) * k;
            zd += FxNoise.sample(noiseSeed + 2, x * s, y * s, z * s + w) * k;
        }
        double drag = layer.drag >= 1F ? 1 : Math.pow(layer.drag, dt);
        xd *= drag;
        yd *= drag;
        zd *= drag;
        double mx = xd * dt;
        double my = yd * dt;
        double mz = zd * dt;
        //  vórtice: deslocamento cinemático em volta do eixo vertical da origem (estável, não acumula erro)
        if (layer.vortexSpin != 0 || layer.vortexPull != 0 || layer.vortexLift != 0) {
            Vec3 c = instance.origin();
            double rx = x - c.x;
            double rz = z - c.z;
            double r = Math.sqrt(rx * rx + rz * rz);
            if (r > 1.0E-4) {
                double a = layer.vortexSpin * dt;
                double cos = Math.cos(a);
                double sin = Math.sin(a);
                double nx = rx * cos - rz * sin;
                double nz = rx * sin + rz * cos;
                double pull = Math.min(r, layer.vortexPull * dt);
                nx -= nx / r * pull;
                nz -= nz / r * pull;
                mx += nx - rx;
                mz += nz - rz;
            }
            my += layer.vortexLift * dt;
        }
        if (instance.aims() && layer.dir.equals("forward")) {
            //  o alvo anda durante o voo (a lâmina no fim do golpe): corrige aos poucos, e chega nele
            Vec3 d = instance.aimMoved().scale(Math.min(1F, ageF / life) * dt);
            mx += d.x;
            my += d.y;
            mz += d.z;
        }
        move(mx, my, mz);
        if (onGround && layer.collide) {
            xd *= 0.7;
            zd *= 0.7;
        }
        roll += spinSpeed * dt;
        updateLook();
    }

    /** Tamanho, cor, alfa e quadro na idade atual. */
    private void updateLook() {
        float t = Math.min(1F, ageF / life);
        size = Math.max(0F, layer.size.at(t) * sizeScale);
        layer.color.at(t, rgb);
        if (tint != null) {
            rgb[0] *= tint[0];
            rgb[1] *= tint[1];
            rgb[2] *= tint[2];
        }
        float a = Math.max(0F, Math.min(1F, layer.alpha.at(t)));
        if (layer.additive && additive) {
            //  aditivo: a luz somada é cor × alfa; o vértice fica opaco para o "discard" do shader (alfa < 0,1)
            //  só cortar o que a textura já tem de transparente
            setColor(rgb[0] * a, rgb[1] * a, rgb[2] * a);
            setAlpha(1F);
        } else {
            setColor(rgb[0], rgb[1], rgb[2]);
            setAlpha(a);
        }
        int frame = switch (layer.frameMode) {
            case "loop" -> (int) (ageF / layer.frameTicks) % frames.length;
            case "random" -> randomFrame;
            default -> Math.min(frames.length - 1, (int) (t * frames.length));
        };
        setSprite(frames[frame]);
    }

    @Override
    public float getQuadSize(float partialTicks) {
        return oSize + (size - oSize) * partialTicks;
    }

    @Override
    public AABB getRenderBoundingBox(float partialTicks) {
        float s = Math.max(size, oSize);
        return new AABB(x - s, y - s, z - s, x + s, y + s, z + s);
    }

    @Override
    protected int getLightColor(float partialTick) {
        return layer.bright || (layer.additive && !additive) ? LightTexture.FULL_BRIGHT : super.getLightColor(partialTick);
    }

    @Override
    public ParticleRenderType getRenderType() {
        return layer.additive && additive ? FxRenderTypes.ADDITIVE : ParticleRenderType.PARTICLE_SHEET_TRANSLUCENT;
    }
}
