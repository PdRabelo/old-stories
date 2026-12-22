package com.oldstories.fx.client;

import java.util.ArrayList;
import java.util.HashMap;
import java.util.HashSet;
import java.util.Iterator;
import java.util.List;
import java.util.Map;
import java.util.Set;

import com.mojang.blaze3d.vertex.PoseStack;
import com.oldstories.OldStories;
import com.oldstories.effect.StatusVisuals;
import com.oldstories.entity.SpellProjectile;
import com.oldstories.entity.SpellZone;
import com.oldstories.fx.FxRandom;
import com.oldstories.network.FxPlayPayload;
import com.oldstories.registry.ModAttachments;

import net.minecraft.client.Minecraft;
import net.minecraft.client.multiplayer.ClientLevel;
import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.client.renderer.RenderType;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.phys.Vec3;
import net.minecraft.client.DeltaTracker;
import net.minecraft.client.gui.GuiGraphics;
import net.neoforged.neoforge.client.event.ClientTickEvent;
import net.neoforged.neoforge.client.event.RenderLevelStageEvent;
import net.neoforged.neoforge.client.event.ViewportEvent;

import com.mojang.blaze3d.systems.RenderSystem;

/**
 * O motor de efeitos V2 no cliente (docs/FORJA_EFEITOS_V2.md, seção 3): guarda as instâncias vivas e as avança
 * no fim de cada tick do cliente. As partículas vivem no {@code ParticleEngine} do jogo; as camadas desenhadas
 * por nós (decalque; depois malha, raio...) são desenhadas em {@code RenderLevelStageEvent}, depois das entidades
 * sólidas e antes dos blocos translúcidos (a água cobre a lama).
 *
 * <p>Também cria os efeitos de status no corpo (seção 7): a cada tick, quem tem o anexo {@code STATUS_VISUALS}
 * com um status que tem {@code fx} ganha uma instância presa a si, segurada enquanto o status valer.
 */
public final class FxClient {
    private FxClient() {}

    /** Teto de instâncias vivas, só por segurança contra pacote em laço (decisão 7: o visual reduz, o jogo não). */
    private static final int MAX_INSTANCES = 512;

    private static final List<FxInstance> INSTANCES = new ArrayList<>();
    private static final Set<ResourceLocation> MISSING = new HashSet<>();
    /** Efeito de status de cada (entidade, status). */
    private static final Map<StatusKey, FxInstance> STATUS = new HashMap<>();
    /** Ticks do cliente (não pausados): relógio dos laços de som. */
    private static long ticks;

    private record StatusKey(int entity, ResourceLocation status) {}

    static long ticks() {
        return ticks;
    }

    /** Pacote do servidor. */
    public static void play(FxPlayPayload payload) {
        Minecraft mc = Minecraft.getInstance();
        ClientLevel level = mc.level;
        if (level == null) {
            return;
        }
        Entity attached = payload.entity() >= 0 ? level.getEntity(payload.entity()) : null;
        add(payload.fx(), level, payload.origin(), payload.forward(), payload.seed(),
                payload.start(), payload.radius(), attached, payload.owner(), payload.sources(), false, 1F,
                payload.bone().isEmpty() || attached == null ? null : payload.bone(), payload.boneOffset());
    }

    /** Pacote do servidor: soltar (saída) ou parar o efeito preso à entidade. */
    public static void release(com.oldstories.network.FxReleasePayload payload) {
        for (FxInstance instance : INSTANCES) {
            Entity attached = instance.attached();
            if (attached != null && attached.getId() == payload.entity() && instance.def.id.equals(payload.fx())) {
                if (payload.stop()) {
                    instance.stop();
                } else {
                    instance.release();
                }
            }
        }
    }

    /**
     * Toca só neste cliente, preso a um osso de uma entidade (o rastro do golpe do próprio jogador, no tempo da
     * animação dele). O dono é a entidade (efeito "meu", sem a redução dos efeitos dos outros).
     */
    public static void playOnBoneLocal(ResourceLocation id, Entity entity, String bone, Vec3 boneOffset,
                                       Vec3 forward) {
        playOnBoneLocal(id, entity, bone, boneOffset, forward, false);
    }

    /** @param mute sem as camadas de som */
    public static void playOnBoneLocal(ResourceLocation id, Entity entity, String bone, Vec3 boneOffset,
                                       Vec3 forward, boolean mute) {
        Minecraft mc = Minecraft.getInstance();
        if (mc.level == null || FxDefinitions.get(id) == null) {
            return;
        }
        add(id, mc.level, entity.position(), forward, mc.level.getRandom().nextLong(), mc.level.getGameTime(), 0F,
                entity, entity.getId(), List.of(), false, 1F, bone, boneOffset, mute);
    }

    /** Toca só neste cliente (comando de depuração). Devolve false se o efeito não existe. */
    public static boolean playLocal(ResourceLocation id, Vec3 origin, Vec3 forward, float radius, boolean loop,
                                    float slow, long seed) {
        Minecraft mc = Minecraft.getInstance();
        if (mc.level == null || FxDefinitions.get(id) == null) {
            return false;
        }
        int owner = mc.player == null ? -1 : mc.player.getId();
        add(id, mc.level, origin, forward, seed, mc.level.getGameTime(), radius, null, owner, List.of(), loop, slow,
                null, Vec3.ZERO);
        return true;
    }

    /**
     * Tick de uma zona de skill (chamado pela própria entidade no cliente): na primeira vez, cria o visual dela,
     * preso à zona e segurado enquanto ela existir (sustentação, {@link FxInstance}).
     */
    public static void zoneTick(SpellZone zone) {
        if (zone.clientFx != null) {
            return;
        }
        Minecraft mc = Minecraft.getInstance();
        ResourceLocation id = zone.getFx();
        if (id == null || mc.level == null || zone.level() != mc.level) {
            return;
        }
        FxDefinition def = FxDefinitions.get(id);
        if (def == null) {
            if (MISSING.add(id)) {
                OldStories.LOGGER.error("efeito V2 {} da zona não existe (assets/{}/fx/{}.json)", id,
                        id.getNamespace(), id.getPath());
            }
            zone.clientFx = Boolean.FALSE;
            return;
        }
        if (INSTANCES.size() >= MAX_INSTANCES) {
            return;
        }
        FxInstance instance = new FxInstance(def, mc.level, zone.position(), zone.forward(), zone.getSeed(),
                zone.getStart(), zone.getRadius(), zone, zone.getOwnerId(), List.of(), false, 1F, null);
        INSTANCES.add(instance);
        zone.clientFx = instance;
        instance.tick();
    }

    /**
     * Tick de um projétil de skill (chamado por ele no cliente): na primeira vez, cria o visual de voo, preso ao
     * projétil e segurado enquanto ele existir; quando ele some (acertou, venceu), o efeito toca a saída.
     */
    public static void projectileTick(SpellProjectile projectile) {
        if (projectile.clientFx != null) {
            return;
        }
        Minecraft mc = Minecraft.getInstance();
        ResourceLocation id = projectile.getFlightFx();
        if (id == null || mc.level == null || projectile.level() != mc.level) {
            return;
        }
        FxDefinition def = FxDefinitions.get(id);
        if (def == null) {
            if (MISSING.add(id)) {
                OldStories.LOGGER.error("efeito V2 {} do projétil não existe (assets/{}/fx/{}.json)", id,
                        id.getNamespace(), id.getPath());
            }
            projectile.clientFx = Boolean.FALSE;
            return;
        }
        if (INSTANCES.size() >= MAX_INSTANCES) {
            return;
        }
        Entity owner = projectile.getOwner();
        FxInstance instance = new FxInstance(def, mc.level, projectile.position(), projectile.getDeltaMovement(),
                projectile.getSeed(), projectile.getStart(), 0F, projectile, owner == null ? -1 : owner.getId(),
                List.of(), false, 1F, () -> !projectile.isRemoved());
        INSTANCES.add(instance);
        projectile.clientFx = instance;
        instance.tick();
    }

    @javax.annotation.Nullable
    private static FxInstance add(ResourceLocation id, ClientLevel level, Vec3 origin, Vec3 forward, long seed,
                                  long start, float radius, Entity attached, int owner, List<Vec3> sources,
                                  boolean loop, float slow, @javax.annotation.Nullable String bone, Vec3 boneOffset) {
        return add(id, level, origin, forward, seed, start, radius, attached, owner, sources, loop, slow, bone,
                boneOffset, false);
    }

    @javax.annotation.Nullable
    private static FxInstance add(ResourceLocation id, ClientLevel level, Vec3 origin, Vec3 forward, long seed,
                                  long start, float radius, Entity attached, int owner, List<Vec3> sources,
                                  boolean loop, float slow, @javax.annotation.Nullable String bone, Vec3 boneOffset,
                                  boolean mute) {
        FxDefinition def = FxDefinitions.get(id);
        if (def == null) {
            if (MISSING.add(id)) {
                OldStories.LOGGER.error("efeito V2 {} não existe (assets/{}/fx/{}.json)", id, id.getNamespace(),
                        id.getPath());
            }
            return null;
        }
        if (INSTANCES.size() >= MAX_INSTANCES) {
            return null;
        }
        FxInstance instance = new FxInstance(def, level, origin, forward, seed, start, radius, attached, owner,
                sources, loop, slow, null);
        instance.mute = mute;
        if (bone != null) {
            instance.attachBone(bone, boneOffset);
        }
        INSTANCES.add(instance);
        //  o primeiro tick sai já, no mesmo quadro em que o pacote chegou
        instance.tick();
        return instance;
    }

    public static void onClientTick(ClientTickEvent.Post event) {
        Minecraft mc = Minecraft.getInstance();
        if (mc.level == null) {
            INSTANCES.clear();
            STATUS.clear();
            com.oldstories.client.render.BoneAnchors.clear();
            com.oldstories.client.render.BodySkin.clear();
        } else if (!mc.isPaused()) {
            ticks++;
            com.oldstories.client.render.BoneAnchors.prune();
            com.oldstories.client.render.BodySkin.prune();
            statusTick(mc.level);
            Iterator<FxInstance> it = INSTANCES.iterator();
            while (it.hasNext()) {
                FxInstance instance = it.next();
                if (instance.level != mc.level) {
                    it.remove();
                    continue;
                }
                instance.tick();
                if (instance.finished()) {
                    it.remove();
                }
            }
            STATUS.values().removeIf(FxInstance::finished);
        }
        FxParticle.endTick();
        FxDebug.endTick(INSTANCES);
    }

    /** Efeitos de status no corpo: cria os que faltam (os que existem soltam sozinhos quando o status acaba). */
    private static void statusTick(ClientLevel level) {
        long now = level.getGameTime();
        for (Entity entity : level.entitiesForRendering()) {
            if (!(entity instanceof LivingEntity living) || !living.isAlive()) {
                continue;
            }
            StatusVisuals visuals = living.getExistingData(ModAttachments.STATUS_VISUALS).orElse(null);
            if (visuals == null || visuals.isEmpty()) {
                continue;
            }
            for (StatusVisuals.Entry entry : visuals.entries()) {
                ResourceLocation id = entry.id();
                if (!visuals.has(id, now - StatusTintLayer.GRACE_TICKS)) {
                    continue;
                }
                StatusFxDefinitions.StatusFx sfx = StatusFxDefinitions.get(id);
                if (sfx == null || sfx.fx() == null) {
                    continue;
                }
                StatusKey key = new StatusKey(living.getId(), id);
                FxInstance old = STATUS.get(key);
                if (old != null && !old.finished() && old.held()) {
                    continue;
                }
                FxDefinition def = FxDefinitions.get(sfx.fx());
                if (def == null) {
                    if (MISSING.add(sfx.fx())) {
                        OldStories.LOGGER.error("efeito V2 {} do status {} não existe", sfx.fx(), id);
                    }
                    continue;
                }
                if (INSTANCES.size() >= MAX_INSTANCES) {
                    return;
                }
                float radius = def.radius * Math.max(0.2F, living.getBbHeight()) / 1.8F;
                FxInstance instance = new FxInstance(def, level, living.position(), living.getLookAngle(),
                        FxRandom.mix(living.getId() ^ FxRandom.hash(id.toString())), now, radius, living, -1,
                        List.of(), false, 1F, () -> statusHeld(living, id));
                INSTANCES.add(instance);
                STATUS.put(key, instance);
            }
        }
    }

    private static boolean statusHeld(LivingEntity living, ResourceLocation id) {
        return living.isAlive() && living.getExistingData(ModAttachments.STATUS_VISUALS)
                .map(v -> v.has(id, living.level().getGameTime() - StatusTintLayer.GRACE_TICKS)).orElse(false);
    }

    /** Camadas desenhadas ({@link FxLayer#render}): depois das entidades sólidas, antes da água. */
    public static void onRenderLevel(RenderLevelStageEvent event) {
        if (event.getStage() != RenderLevelStageEvent.Stage.AFTER_ENTITIES) {
            return;
        }
        if (FxDebug.enabled) {
            FxDebug.frame();
        }
        if (INSTANCES.isEmpty()) {
            return;
        }
        PoseStack pose = event.getPoseStack();
        if (pose == null) {
            return;
        }
        MultiBufferSource.BufferSource buffers = Minecraft.getInstance().renderBuffers().bufferSource();
        FxRender ctx = new FxRender(pose, buffers, event.getCamera().getPosition(),
                event.getPartialTick().getGameTimeDeltaPartialTick(false), new HashSet<>());
        boolean debug = FxDebug.enabled;
        for (FxInstance instance : INSTANCES) {
            if (instance.finished()) {
                continue;
            }
            for (FxLayer layer : instance.def.layers) {
                if (!layer.drawn()) {
                    continue;
                }
                if (debug) {
                    long t0 = System.nanoTime();
                    layer.render(instance, ctx);
                    FxDebug.layerRender(instance, layer, System.nanoTime() - t0);
                } else {
                    layer.render(instance, ctx);
                }
            }
        }
        long b0 = debug ? System.nanoTime() : 0;
        //  translúcidos primeiro (a nuvem escreve profundidade e esconde a raiz do raio), a soma depois
        for (RenderType type : ctx.used()) {
            if (!FxRenderTypes.additive(type)) {
                buffers.endBatch(type);
            }
        }
        for (RenderType type : ctx.used()) {
            if (FxRenderTypes.additive(type)) {
                buffers.endBatch(type);
            }
        }
        if (debug) {
            FxDebug.batches(System.nanoTime() - b0);
        }
    }

    /** Id da camada de GUI das sobreposições de tela ({@link FxScreenLayer}). */
    public static final ResourceLocation SCREEN_LAYER = ResourceLocation.fromNamespaceAndPath("oldstories", "fx_screen");

    /**
     * Camadas {@code screen} (sobreposição na tela de quem está perto): registrada acima das sobreposições de câmera do
     * jogo (abóbora, neve), abaixo da mira e da barra. Cada camada ativa pinta a cor com o alfa dela; a parte
     * {@code vignette} vai na textura esticada (escura no meio, a cor só nas bordas).
     */
    public static void renderScreen(GuiGraphics graphics, DeltaTracker delta) {
        Minecraft mc = Minecraft.getInstance();
        if (INSTANCES.isEmpty() || mc.level == null) {
            return;
        }
        var camera = mc.gameRenderer.getMainCamera();
        if (!camera.isInitialized()) {
            return;
        }
        float partial = delta.getGameTimeDeltaPartialTick(false);
        Vec3 cam = camera.getPosition();
        int w = graphics.guiWidth();
        int h = graphics.guiHeight();
        float[] rgb = new float[3];
        for (FxInstance instance : INSTANCES) {
            if (instance.finished()) {
                continue;
            }
            for (FxLayer layer : instance.def.layers) {
                if (!(layer instanceof FxScreenLayer screen)) {
                    continue;
                }
                float a = screen.alpha(instance, partial, cam, rgb);
                if (a <= 0.003F) {
                    continue;
                }
                float flat = screen.texture == null ? a : a * (1 - screen.vignette);
                if (flat > 0.003F) {
                    int argb = (Math.round(flat * 255) << 24) | (Math.round(rgb[0] * 255) << 16)
                            | (Math.round(rgb[1] * 255) << 8) | Math.round(rgb[2] * 255);
                    graphics.fill(0, 0, w, h, argb);
                }
                if (screen.texture != null && screen.vignette > 0) {
                    RenderSystem.enableBlend();
                    graphics.setColor(rgb[0], rgb[1], rgb[2], a * screen.vignette);
                    graphics.blit(screen.texture, 0, 0, 0F, 0F, w, h, w, h);
                    graphics.setColor(1F, 1F, 1F, 1F);
                    RenderSystem.disableBlend();
                }
            }
        }
    }

    /**
     * Tremor de câmera ({@link FxShakeLayer}): soma de todas as instâncias (com teto), vezes a opção do cliente;
     * ruído suave (senos de frequências que não se repetem juntas) em guinada, inclinação e rolagem.
     */
    public static void onCameraAngles(ViewportEvent.ComputeCameraAngles event) {
        if (INSTANCES.isEmpty() || FxSettings.shake <= 0) {
            return;
        }
        float partial = (float) event.getPartialTick();
        Vec3 cam = event.getCamera().getPosition();
        float total = 0;
        float freq = 0;
        float roll = 0;
        for (FxInstance instance : INSTANCES) {
            if (instance.finished()) {
                continue;
            }
            for (FxLayer layer : instance.def.layers) {
                if (layer instanceof FxShakeLayer shake) {
                    float a = shake.amount(instance, partial, cam);
                    if (a > 0) {
                        total += a;
                        freq += a * shake.freq;
                        roll += a * shake.roll;
                    }
                }
            }
        }
        if (total <= 0.001F) {
            return;
        }
        freq /= total;
        roll /= total;
        float amp = Math.min(total, FxSettings.MAX_SHAKE) * FxSettings.shake;
        double s = (ticks + partial) / 20.0 * freq * Math.PI * 2;
        double yaw = 0.62 * Math.sin(s * 1.00 + 0.3) + 0.38 * Math.sin(s * 2.31 + 1.9);
        double pitch = 0.6 * Math.sin(s * 1.13 + 2.2) + 0.4 * Math.sin(s * 2.73 + 0.7);
        double rl = 0.55 * Math.sin(s * 0.87 + 4.1) + 0.45 * Math.sin(s * 1.97 + 3.3);
        event.setYaw(event.getYaw() + (float) (yaw * amp));
        event.setPitch(event.getPitch() + (float) (pitch * amp * 0.8));
        event.setRoll(event.getRoll() + (float) (rl * amp * roll));
    }

    /** Para tudo (comando {@code /osfx stop}); partículas já soltas terminam a vida. */
    public static int stopAll() {
        int n = INSTANCES.size();
        INSTANCES.clear();
        STATUS.clear();
        return n;
    }

    public static int instances() {
        return INSTANCES.size();
    }

    public static int particles() {
        return FxParticle.live();
    }

    /** Efeitos relidos: as instâncias em laço (depuração) passam a usar a definição nova; as outras terminam. */
    static void onDefinitionsReloaded() {
        MISSING.clear();
        Minecraft.getInstance().execute(() -> {
            List<FxInstance> old = new ArrayList<>(INSTANCES);
            INSTANCES.clear();
            STATUS.clear();          // os status recriam o visual com a definição nova no próximo tick
            for (FxInstance instance : old) {
                if (instance.zone != null) {
                    // A zona recria o visual com a definição nova no próximo tick dela.
                    instance.zone.clientFx = null;
                    continue;
                }
                if (!instance.loop) {
                    continue;
                }
                FxDefinition def = FxDefinitions.get(instance.def.id);
                if (def != null) {
                    INSTANCES.add(new FxInstance(def, instance.level, instance.origin(), instance.forwardDir(),
                            instance.seed, instance.start, instance.scale * instance.def.radius, null, instance.owner,
                            List.of(), true, instance.timeScale < 1F ? 1F / instance.timeScale : 1F, null));
                }
            }
        });
    }

    /** Saindo do mundo. */
    public static void reset() {
        INSTANCES.clear();
        STATUS.clear();
        MISSING.clear();
    }
}
