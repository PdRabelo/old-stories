package com.oldstories.fx.client;

import java.util.List;
import java.util.Locale;

import com.google.gson.JsonObject;
import com.oldstories.fx.FxRandom;

import javax.annotation.Nullable;

import net.minecraft.client.Minecraft;
import net.minecraft.client.multiplayer.ClientLevel;
import net.minecraft.client.resources.sounds.AbstractTickableSoundInstance;
import net.minecraft.client.resources.sounds.SimpleSoundInstance;
import net.minecraft.client.resources.sounds.SoundInstance;
import net.minecraft.core.BlockPos;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.sounds.SoundSource;
import net.minecraft.util.RandomSource;
import net.minecraft.world.level.block.SoundType;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.phys.Vec3;

/**
 * Camada {@code sound}: toca um evento de som na posição do efeito (3.2, seção 8).
 *
 * <pre>
 * {"type": "sound", "name": "estalo", "from": 0, "to": 0, "every": 0,
 *  "sound": "minecraft:block.amethyst_block.chime", "volume": 0.8, "pitch": 1.2, "pitch_var": 0.1,
 *  "source": "player", "offset": [0, 0, 0], "loop": false, "trigger": "time"}
 * </pre>
 *
 * <p>Toca no {@code from}; com {@code every > 0}, repete a cada {@code every} ticks até o {@code to}. O som é
 * achado pelo id no {@code sounds.json} (do vanilla ou nosso), sem {@code SoundEvent} registrado: o
 * {@code SimpleSoundInstance} resolve pelo id. Tom sorteado com a semente do efeito, igual em todos os
 * clientes. Som que chegaria mais de 3 ticks atrasado (instância adiantada) não toca.
 *
 * <ul>
 *   <li>{@code "loop": true}: laço de sustentação (passo 5). Começa quando a camada fica ativa e repete o arquivo
 *       sem intervalo enquanto ela continuar ativa (o trecho de sustentação de uma zona viva); quando a camada
 *       sai da janela ou o efeito acaba, some em 6 ticks. Segue a origem do efeito (zona que anda, corpo).
 *       {@code every} não vale aqui. O arquivo precisa emendar (a forja de som gera laços com {@code stream:
 *       false}).</li>
 *   <li>{@code "trigger": "steps"}: toca um som em cada passo de quem anda dentro do efeito
 *       ({@link FxInstance#steps()}; até 4 por tick), no pé, com tom sorteado por passo.</li>
 *   <li>{@code "surface": "step"} (ou {@code "break"}): toca o som do bloco pisado (passo ou quebra: grama, pedra,
 *       areia), com o tom do próprio bloco vezes o da camada. {@code sound} fica para a prévia da forja e para quando
 *       não há chão até 2 blocos abaixo. Não vale em laço.</li>
 * </ul>
 */
final class FxSoundLayer extends FxLayer {
    private static final int MAX_LATE = 3;
    private static final int MAX_STEPS = 4;
    private static final int FADE_TICKS = 6;

    final ResourceLocation sound;
    final int every;
    final float volume;
    final float pitch;
    final float pitchVar;
    final SoundSource source;
    final Vec3 offset;
    final boolean loop;
    final boolean onSteps;
    /** "" = o {@code sound} da camada; "step" ou "break" = o som do bloco pisado. */
    final String surface;

    FxSoundLayer(JsonObject json, int index) {
        super(json, index);
        this.sound = ResourceLocation.parse(FxJson.string(json, "sound", "minecraft:ui.button.click"));
        this.every = Math.max(0, FxJson.integer(json, "every", 0));
        this.volume = Math.max(0, FxJson.number(json, "volume", 1));
        this.pitch = Math.max(0.5F, Math.min(2F, FxJson.number(json, "pitch", 1)));
        this.pitchVar = Math.max(0, FxJson.number(json, "pitch_var", 0));
        this.source = source(FxJson.string(json, "source", "player"));
        this.offset = FxJson.vec(json, "offset", Vec3.ZERO);
        this.loop = FxJson.bool(json, "loop", false);
        String trigger = FxJson.string(json, "trigger", "time");
        if (!List.of("time", "steps").contains(trigger)) {
            throw new IllegalArgumentException("trigger desconhecido: " + trigger);
        }
        this.onSteps = trigger.equals("steps");
        if (loop && onSteps) {
            throw new IllegalArgumentException("som em laço não toca por passo");
        }
        this.surface = FxJson.string(json, "surface", "");
        if (!List.of("", "step", "break").contains(surface)) {
            throw new IllegalArgumentException("surface desconhecida: " + surface);
        }
        if (loop && !surface.isEmpty()) {
            throw new IllegalArgumentException("som em laço não usa o som do bloco");
        }
    }

    private static SoundSource source(String name) {
        for (SoundSource s : SoundSource.values()) {
            if (s.getName().equals(name.toLowerCase(Locale.ROOT))) {
                return s;
            }
        }
        throw new IllegalArgumentException("source de som desconhecida: " + name);
    }

    @Override
    boolean usesSteps() {
        return onSteps;
    }

    private float pitch(FxRandom rnd) {
        float p = pitch * (1F + pitchVar * (float) (rnd.nextDouble() * 2 - 1));
        return Math.max(0.5F, Math.min(2F, p));
    }

    @Override
    void tick(FxInstance instance, int tick, int late) {
        if (instance.mute || !active(tick)) {
            return;
        }
        if (loop) {
            loop(instance, tick);
            return;
        }
        if (late > MAX_LATE) {
            return;
        }
        if (onSteps) {
            List<FxInstance.Step> steps = instance.steps();
            for (int i = 0; i < Math.min(MAX_STEPS, steps.size()); i++) {
                FxRandom rnd = FxRandom.of(instance.tickSeed(), hash, tick, i);
                play(steps.get(i).pos(), pitch(rnd), rnd.nextLong());
            }
            return;
        }
        boolean fires = tick == from || (every > 0 && (tick - from) % every == 0);
        if (!fires) {
            return;
        }
        FxRandom rnd = FxRandom.of(instance.tickSeed(), hash, tick);
        float p = pitch(rnd);
        play(instance.toWorld(offset.scale(instance.scale)), p, rnd.nextLong());
    }

    private void play(Vec3 pos, float p, long seed) {
        ResourceLocation id = sound;
        SoundType ground = surface.isEmpty() ? null : ground(pos);
        if (ground != null) {
            id = (surface.equals("step") ? ground.getStepSound() : ground.getBreakSound()).getLocation();
            p = Math.max(0.5F, Math.min(2F, p * ground.getPitch()));
        }
        Minecraft.getInstance().getSoundManager().play(new SimpleSoundInstance(id, source, volume, p,
                RandomSource.create(seed), false, 0, SoundInstance.Attenuation.LINEAR, pos.x, pos.y, pos.z, false));
    }

    /** O som do bloco pisado: o primeiro não vazio, de um pouco acima do ponto até 2 blocos abaixo. */
    @Nullable
    private static SoundType ground(Vec3 pos) {
        ClientLevel level = Minecraft.getInstance().level;
        if (level == null) {
            return null;
        }
        BlockPos at = BlockPos.containing(pos.x, pos.y - 0.05, pos.z);
        for (int i = 0; i < 3; i++) {
            BlockPos below = at.below(i);
            BlockState state = level.getBlockState(below);
            if (!state.getCollisionShape(level, below).isEmpty()) {
                return state.getSoundType(level, below, null);
            }
        }
        return null;
    }

    // --------------------------------------------------------------------------------------------- laço

    private static final class LoopState {
        long lastActive;
        Loop playing;
    }

    private void loop(FxInstance instance, int tick) {
        LoopState st = (LoopState) instance.state.computeIfAbsent(this, k -> new LoopState());
        st.lastActive = FxClient.ticks();
        if (st.playing == null || st.playing.isStopped()) {
            FxRandom rnd = FxRandom.of(instance.seed, hash);
            st.playing = new Loop(instance, st, pitch(rnd), rnd.nextLong());
            Minecraft.getInstance().getSoundManager().play(st.playing);
        }
    }

    /** O laço tocando: acompanha a origem do efeito e some aos poucos quando a camada para. */
    private final class Loop extends AbstractTickableSoundInstance {
        private final FxInstance instance;
        private final LoopState st;

        Loop(FxInstance instance, LoopState st, float p, long seed) {
            //  sound, source e volume do AbstractSoundInstance escondem os da camada: nomes completos
            super(SoundEvent.createVariableRangeEvent(FxSoundLayer.this.sound), FxSoundLayer.this.source,
                    RandomSource.create(seed));
            this.instance = instance;
            this.st = st;
            this.looping = true;
            this.delay = 0;
            this.pitch = p;
            this.volume = FxSoundLayer.this.volume / FADE_TICKS;
            this.attenuation = SoundInstance.Attenuation.LINEAR;
            follow();
        }

        private void follow() {
            Vec3 pos = instance.toWorld(offset.scale(instance.scale));
            this.x = pos.x;
            this.y = pos.y;
            this.z = pos.z;
        }

        @Override
        public boolean canStartSilent() {
            return true;
        }

        @Override
        public void tick() {
            follow();
            boolean on = !instance.finished() && FxClient.ticks() - st.lastActive <= 2;
            float target = FxSoundLayer.this.volume;
            if (on) {
                this.volume = Math.min(target, this.volume + target / FADE_TICKS);
            } else {
                this.volume -= target / FADE_TICKS;
                if (this.volume <= 0) {
                    stop();
                }
            }
        }
    }
}
