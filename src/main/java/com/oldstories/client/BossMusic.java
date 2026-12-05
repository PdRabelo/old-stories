package com.oldstories.client;

import com.oldstories.entity.GeoRpgMob;

import net.minecraft.client.Minecraft;
import net.minecraft.client.resources.sounds.AbstractTickableSoundInstance;
import net.minecraft.client.resources.sounds.SimpleSoundInstance;
import net.minecraft.client.resources.sounds.SoundInstance;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.sounds.SoundSource;
import net.minecraft.util.RandomSource;
import net.minecraft.world.phys.AABB;
import net.neoforged.neoforge.client.event.ClientTickEvent;

/**
 * A trilha do chefe (kit de chefe, "boss.music"), no cliente: com um chefe lutando a até o alcance dele, toca o laço
 * da fase atual (sem atenuação, no volume de música), troca suave quando a fase muda, cai a zero no silêncio do Iai,
 * e no fim ajoelhado toca a frase final uma vez. A música do vanilla para enquanto isso.
 */
public final class BossMusic {
    private static final float FADE_PER_TICK = 0.04F;

    private static Loop playing;
    private static String playingTrack = "";
    private static int bossId = -1;
    private static boolean finalePlayed;
    /** Já avisou nesta sessão que a música do jogo está em 0 (a trilha do chefe toca nesse canal). */
    private static boolean mutedWarned;

    private BossMusic() {
    }

    public static void onClientTick(ClientTickEvent.Post event) {
        Minecraft mc = Minecraft.getInstance();
        if (mc.player == null || mc.level == null) {
            stopAll();
            return;
        }
        GeoRpgMob boss = findBoss(mc);
        if (boss == null) {
            fadeOut();
            return;
        }
        String[] spec = boss.getMusicSpec().split("\\|", -1);
        String[] tracks = spec[0].split(";");
        if (boss.getId() != bossId) {
            bossId = boss.getId();
            finalePlayed = false;
        }
        if (boss.isDefeated()) {
            fadeOut();
            if (!finalePlayed && spec.length > 2 && !spec[2].isEmpty()) {
                finalePlayed = true;
                mc.getSoundManager().play(SimpleSoundInstance.forMusic(event(spec[2])));
            }
            return;
        }
        int phase = Math.max(1, boss.shownPhase());
        String track = tracks[Math.min(phase, tracks.length) - 1];
        if (!track.equals(playingTrack)) {
            if (!mutedWarned && mc.options.getSoundSourceVolume(SoundSource.MUSIC) <= 0F) {
                mutedWarned = true;
                mc.player.displayClientMessage(net.minecraft.network.chat.Component.translatable(
                        "message.oldstories.boss_music_muted"), false);
            }
            fadeOut();
            playingTrack = track;
            playing = new Loop(event(track));
            mc.getSoundManager().play(playing);
        }
        if (playing != null) {
            playing.target = boss.isSilenced() ? 0F : 1F;
        }
        mc.getMusicManager().stopPlaying();
    }

    /** O chefe mais perto que tem trilha, está acordado, vivo e ao alcance. */
    private static GeoRpgMob findBoss(Minecraft mc) {
        GeoRpgMob best = null;
        double bestD = Double.MAX_VALUE;
        for (GeoRpgMob mob : mc.level.getEntitiesOfClass(GeoRpgMob.class, new AABB(mc.player.blockPosition()).inflate(64),
                m -> !m.getMusicSpec().isEmpty() && m.isAlive() && !m.isDormantClient())) {
            String[] spec = mob.getMusicSpec().split("\\|", -1);
            double range = spec.length > 1 ? parse(spec[1], 40) : 40;
            double d = mob.distanceTo(mc.player);
            if (d <= range && d < bestD) {
                best = mob;
                bestD = d;
            }
        }
        return best;
    }

    private static void fadeOut() {
        if (playing != null) {
            playing.target = 0F;
            playing.dropWhenSilent = true;
        }
        playing = null;
        playingTrack = "";
    }

    private static void stopAll() {
        if (playing != null) {
            playing.forceStop();
        }
        playing = null;
        playingTrack = "";
        bossId = -1;
    }

    private static SoundEvent event(String id) {
        return SoundEvent.createVariableRangeEvent(ResourceLocation.parse(id.contains(":") ? id : "oldstories:" + id));
    }

    private static double parse(String s, double fallback) {
        try {
            return Double.parseDouble(s);
        } catch (NumberFormatException e) {
            return fallback;
        }
    }

    /** Um laço da trilha que sobe e desce de volume devagar. */
    private static final class Loop extends AbstractTickableSoundInstance {
        float target = 1F;
        boolean dropWhenSilent;

        Loop(SoundEvent sound) {
            super(sound, SoundSource.MUSIC, RandomSource.create());
            this.looping = true;
            this.delay = 0;
            this.volume = 0.01F;
            this.relative = true;
            this.attenuation = SoundInstance.Attenuation.NONE;
        }

        @Override
        public void tick() {
            if (volume < target) {
                volume = Math.min(target, volume + FADE_PER_TICK);
            } else if (volume > target) {
                volume = Math.max(target, volume - FADE_PER_TICK * 2);
            }
            if (dropWhenSilent && volume <= 0.01F) {
                stop();
            }
        }

        void forceStop() {
            stop();
        }
    }
}
