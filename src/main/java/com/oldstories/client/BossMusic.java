package com.oldstories.client;

import java.util.List;
import java.util.concurrent.CompletableFuture;

import javax.annotation.Nullable;

import org.slf4j.Logger;

import com.mojang.logging.LogUtils;
import com.oldstories.entity.GeoRpgMob;
import com.oldstories.mob.BossKit;

import net.minecraft.Util;
import net.minecraft.client.Minecraft;
import net.minecraft.client.resources.sounds.AbstractTickableSoundInstance;
import net.minecraft.client.resources.sounds.SimpleSoundInstance;
import net.minecraft.client.resources.sounds.Sound;
import net.minecraft.client.resources.sounds.SoundInstance;
import net.minecraft.client.sounds.AudioStream;
import net.minecraft.client.sounds.SoundBufferLibrary;
import net.minecraft.client.sounds.WeighedSoundEvents;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.sounds.SoundSource;
import net.minecraft.util.RandomSource;
import net.minecraft.world.phys.AABB;
import net.neoforged.neoforge.client.event.ClientTickEvent;

/**
 * A trilha do chefe (kit de chefe, "boss.music"), no cliente: com um chefe lutando a até o alcance dele, toca o laço da fase atual no volume de
 * música, sem atenuação. Com os campos opcionais, a luta abre com a vinheta de entrada, cada troca de fase começa a vinheta na hora e o laço novo
 * entra no compasso em que ela termina, a camada de tensão sobe com a queda da vida, e depois do silêncio do Iai a música volta no começo de uma
 * seção. No fim ajoelhado toca a frase final uma vez. A música do vanilla para enquanto isso.
 */
public final class BossMusic {
    private static final Logger LOGGER = LogUtils.getLogger();
    private static final int CUT_TICKS = 6;
    private static final int LEAVE_TICKS = 25;
    /** Depois do silêncio, se a seção mal tinha começado (até 5 s), ela recomeça; senão vem a próxima. */
    private static final int BARELY_HEARD = 100;

    @Nullable
    private static Score playing;
    /** A volta do silêncio, já aberta e no ponto. */
    @Nullable
    private static Score waiting;
    private static int phase;
    private static int bossId = -1;
    private static boolean finalePlayed;
    private static String specText = "";
    @Nullable
    private static BossKit.Music spec;
    /** Já avisou nesta sessão que a música do jogo está em 0 (a trilha do chefe toca nesse canal). */
    private static boolean mutedWarned;

    private BossMusic() {
    }

    public static void onClientTick(ClientTickEvent.Post event) {
        Minecraft mc = Minecraft.getInstance();
        if (mc.player == null || mc.level == null) {
            drop(0);
            bossId = -1;
            return;
        }
        GeoRpgMob boss = findBoss(mc);
        BossKit.Music music = boss == null ? null : read(boss.getMusicSpec());
        if (music == null) {
            drop(LEAVE_TICKS);
            return;
        }
        if (boss.getId() != bossId) {
            drop(LEAVE_TICKS);
            bossId = boss.getId();
            finalePlayed = false;
            phase = 0;
        }
        mc.getMusicManager().stopPlaying();
        if (boss.isDefeated()) {
            drop(CUT_TICKS * 2);
            if (!finalePlayed) {
                finalePlayed = true;
                music.finale().ifPresent(id -> mc.getSoundManager().play(SimpleSoundInstance.forMusic(sound(id))));
            }
            return;
        }
        if (mc.options.getSoundSourceVolume(SoundSource.MUSIC) <= 0F) {
            if (!mutedWarned) {
                mutedWarned = true;
                mc.player.displayClientMessage(Component.translatable("message.oldstories.boss_music_muted"), false);
            }
            drop(0);
            phase = Math.max(1, boss.shownPhase());                  // se o jogador ligar a música no meio, entra no laço, sem vinheta
            return;
        }
        play(mc, boss, music);
    }

    private static void play(Minecraft mc, GeoRpgMob boss, BossKit.Music music) {
        int now = Math.max(1, boss.shownPhase());
        float life = boss.getHealth() / Math.max(1F, boss.getMaxHealth());
        float tension = music.tensionAt(now, life);
        if (now != phase || playing == null && waiting == null) {
            String lead = null;
            int ticks = 0;
            if (phase == 0 && now == 1 && life > 0.98F && music.intro().isPresent()) {
                lead = music.intro().get();
                ticks = music.introTicks();
            } else if (now == phase + 1 && phase > 0 && phase <= music.transitions().size()) {
                lead = music.transitions().get(phase - 1);
                ticks = at(music.transitionTicks(), phase - 1, 0);
            }
            drop(CUT_TICKS);
            phase = now;
            playing = Score.open(mc, music, now, lead, ticks, 0, tension, lead == null ? 10 : 0);
            start(mc, playing);
        }
        List<Integer> sections = now <= music.sectionTicks().size() ? music.sectionTicks().get(now - 1) : List.of();
        if (boss.isSilenced()) {
            if (playing != null) {
                playing.fade(0F, CUT_TICKS);
                if (!sections.isEmpty() && waiting == null) {
                    waiting = Score.open(mc, music, now, null, 0, resumeAt(sections, playing.heardTicks()), tension, 2);
                    playing.dropWhenSilent = true;
                    playing = null;
                }
            }
        } else if (waiting != null) {
            playing = waiting;
            waiting = null;
            start(mc, playing);
        } else if (playing != null) {
            playing.fade(1F, playing.fadeIn);
            if (playing.age > 60 && !mc.getSoundManager().isActive(playing)) {           // o canal caiu (engasgo longo, F3+T): volta na seção
                playing = Score.open(mc, music, now, null, 0, sections.isEmpty() ? 0 : resumeAt(sections, playing.heardTicks()), tension, 10);
                start(mc, playing);
            }
        }
        if (playing != null) {
            playing.tension(tension);
        }
    }

    /** A seção em que a música volta: a mesma, se mal foi ouvida; senão a próxima (depois da última, a primeira). */
    static int resumeAt(List<Integer> sections, int heard) {
        int i = 0;
        while (i + 1 < sections.size() && sections.get(i + 1) <= heard) {
            i++;
        }
        return heard - sections.get(i) < BARELY_HEARD ? sections.get(i) : sections.get((i + 1) % sections.size());
    }

    private static void start(Minecraft mc, @Nullable Score score) {
        if (score != null) {
            mc.getSoundManager().play(score);
        }
    }

    /** O chefe mais perto que tem trilha, está acordado, vivo e ao alcance. */
    @Nullable
    private static GeoRpgMob findBoss(Minecraft mc) {
        GeoRpgMob best = null;
        double bestD = Double.MAX_VALUE;
        for (GeoRpgMob mob : mc.level.getEntitiesOfClass(GeoRpgMob.class, new AABB(mc.player.blockPosition()).inflate(64),
                m -> !m.getMusicSpec().isEmpty() && m.isAlive() && !m.isDormantClient())) {
            BossKit.Music music = read(mob.getMusicSpec());
            double d = mob.distanceTo(mc.player);
            if (music != null && d <= music.range() && d < bestD) {
                best = mob;
                bestD = d;
            }
        }
        return best;
    }

    /** A ficha da trilha, lida uma vez por texto. */
    @Nullable
    private static BossKit.Music read(String text) {
        if (!text.equals(specText)) {
            specText = text;
            spec = BossKit.Music.decode(text).orElse(null);
        }
        return spec;
    }

    private static void drop(int ticks) {
        if (playing != null) {
            playing.fade(0F, ticks);
            playing.dropWhenSilent = true;
            if (ticks <= 0) {
                playing.end();
            }
            playing = null;
        }
        if (waiting != null) {
            waiting.discard();
            waiting = null;
        }
    }

    private static int at(List<Integer> list, int i, int fallback) {
        return i >= 0 && i < list.size() ? list.get(i) : fallback;
    }

    private static SoundEvent sound(String id) {
        return SoundEvent.createVariableRangeEvent(id(id));
    }

    private static ResourceLocation id(String id) {
        return ResourceLocation.parse(id.contains(":") ? id : "oldstories:" + id);
    }

    /** Uma fase tocando: o som do jogo (volume, pausa, categoria) em volta da {@link ScoreStream}. */
    private static final class Score extends AbstractTickableSoundInstance {
        final int fadeIn;
        private final CompletableFuture<ScoreStream> stream;
        private final float full;
        private final int leadTicks;
        private final int fromTick;
        private final int loopTicks;
        private float target = 1F;
        private float level;
        private float step = 1F;
        boolean dropWhenSilent;
        int age;

        private Score(SoundEvent sound, CompletableFuture<ScoreStream> stream, float full, int leadTicks, int fromTick, int loopTicks, int fadeIn) {
            super(sound, SoundSource.MUSIC, RandomSource.create());
            this.stream = stream;
            this.full = full;
            this.leadTicks = leadTicks;
            this.fromTick = fromTick;
            this.loopTicks = loopTicks;
            this.fadeIn = fadeIn;
            this.level = fadeIn <= 0 ? 1F : 0.05F;
            this.looping = false;                                   // quem dá a volta é a ScoreStream
            this.delay = 0;
            this.volume = full * level;
            this.relative = true;
            this.attenuation = SoundInstance.Attenuation.NONE;
            fade(1F, fadeIn);
        }

        /** Abre os arquivos e anda até o ponto pedido fora da linha do jogo: no Iai, isso acontece durante o silêncio. */
        static Score open(Minecraft mc, BossKit.Music music, int phase, @Nullable String lead, int leadTicks, int fromTick, float tension, int fadeIn) {
            int i = Math.min(phase, music.tracks().size()) - 1;
            ScoreStream.Source body = source(mc, music.tracks().get(i));
            ScoreStream.Source tense = i < music.tension().size() ? source(mc, music.tension().get(i)) : null;
            ScoreStream.Source first = lead == null ? null : source(mc, lead);
            int wait = first == null ? 0 : leadTicks;
            CompletableFuture<ScoreStream> stream = CompletableFuture.supplyAsync(() -> {
                try {
                    if (body == null) {
                        throw new java.io.IOException("faixa sem arquivo: " + music.tracks().get(i));
                    }
                    return new ScoreStream(first, wait * (long) ScoreStream.RATE / 20, body, tense, fromTick * (long) ScoreStream.RATE / 20, tension);
                } catch (java.io.IOException e) {
                    throw new java.util.concurrent.CompletionException(e);
                }
            }, Util.nonCriticalIoPool());
            return new Score(sound(music.tracks().get(i)), stream, music.volume(), wait, fromTick, at(music.loopTicks(), i, 0), fadeIn);
        }

        @Nullable
        private static ScoreStream.Source source(Minecraft mc, String name) {
            WeighedSoundEvents events = mc.getSoundManager().getSoundEvent(id(name));
            if (events == null) {
                LOGGER.warn("trilha de chefe: o som {} não existe", name);
                return null;
            }
            ResourceLocation path = events.getSound(RandomSource.create()).getPath();
            return () -> mc.getResourceManager().open(path);
        }

        @Override
        public CompletableFuture<AudioStream> getStream(SoundBufferLibrary buffers, Sound sound, boolean looping) {
            return stream.<CompletableFuture<AudioStream>>handle((s, error) -> {
                if (s != null) {
                    return CompletableFuture.completedFuture(s);
                }
                LOGGER.warn("trilha de chefe: a mesa não abriu, toca só o laço", error);
                return buffers.getStream(sound.getPath(), true);
            }).thenCompose(f -> f);
        }

        void tension(float value) {
            ScoreStream s = stream.isDone() && !stream.isCompletedExceptionally() ? stream.join() : null;
            if (s != null) {
                s.tension(value);
            }
        }

        /** Em que tique do laço a música está. */
        int heardTicks() {
            int t = fromTick + Math.max(0, age - leadTicks);
            return loopTicks > 0 ? t % loopTicks : t;
        }

        void fade(float to, int ticks) {
            target = to;
            step = 1F / Math.max(1, ticks);
        }

        void end() {
            stop();
        }

        /** Nunca chegou a tocar: fecha os arquivos. */
        void discard() {
            stream.whenComplete((s, error) -> {
                if (s != null) {
                    try {
                        s.close();
                    } catch (java.io.IOException e) {
                        LOGGER.debug("trilha de chefe: erro ao fechar", e);
                    }
                }
            });
        }

        @Override
        public boolean canStartSilent() {
            return true;
        }

        @Override
        public void tick() {
            age++;
            level = level < target ? Math.min(target, level + step) : Math.max(target, level - step);
            volume = full * level;
            if (dropWhenSilent && level <= 0.01F) {
                stop();
            }
        }
    }
}
