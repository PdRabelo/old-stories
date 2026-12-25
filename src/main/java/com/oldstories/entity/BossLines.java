package com.oldstories.entity;

import java.util.ArrayList;
import java.util.Comparator;
import java.util.HashMap;
import java.util.HashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;

import com.oldstories.mob.BossKit;
import com.oldstories.network.BossLinePayload;

import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.Entity;
import net.neoforged.neoforge.network.PacketDistributor;

/**
 * As falas do chefe ({@link BossKit.Line}) no servidor: que evento diz o quê, e quando. O desenho é do cliente
 * ({@code client.render.BossSpeech}): preso ao mob, palavra por palavra. Uma fala por vez: a próxima espera a que está no
 * ar, a não ser que seja "cut" (interrompe). A voz da entidade ("entity") sai da sombra solta quando ela existe; presa,
 * sai do osso "bone" do próprio chefe.
 */
public class BossLines {
    /** Quanto uma fala pode esperar a vez antes de ser engolida (a luta já passou do assunto). */
    private static final int MAX_WAIT_TICKS = 160;
    /** A próxima entra um pouco antes de a anterior sumir de todo. */
    private static final int OVERLAP_TICKS = 8;

    private record Pending(long at, BossKit.Line line) {}

    private final GeoRpgMob mob;
    private List<BossKit.Line> lines = List.of();
    private final List<Pending> pending = new ArrayList<>();
    private final Set<BossKit.Line> used = new HashSet<>();
    private final Map<String, Integer> rotation = new HashMap<>();
    private long busyUntil;
    /** A sombra solta, pelo id da rede: no fim ela ainda grita depois de o chefe já ter largado o vínculo. */
    private int shadeId = -1;

    public BossLines(GeoRpgMob mob) {
        this.mob = mob;
    }

    public void setLines(List<BossKit.Line> lines) {
        this.lines = lines;
    }

    /** Recomeça (a luta voltou ao começo): as falas "once" valem de novo. */
    public void reset() {
        used.clear();
        pending.clear();
        rotation.clear();
        clearShown();
    }

    /** Aconteceu um evento: agenda as falas dele. */
    public void event(String event) {
        if (lines.isEmpty()) {
            return;
        }
        long now = mob.level().getGameTime();
        // falas de grupo (> 0) alternam: uma por vez, em ordem
        Map<Integer, List<BossKit.Line>> groups = new HashMap<>();
        for (BossKit.Line line : lines) {
            if (!line.event().equals(event) || line.once() && used.contains(line)) {
                continue;
            }
            if (line.group() > 0) {
                groups.computeIfAbsent(line.group(), g -> new ArrayList<>()).add(line);
                continue;
            }
            used.add(line);
            pending.add(new Pending(now + line.delayTicks(), line));
        }
        for (Map.Entry<Integer, List<BossKit.Line>> e : groups.entrySet()) {
            String key = event + "#" + e.getKey();
            int i = rotation.getOrDefault(key, 0);
            BossKit.Line line = e.getValue().get(i % e.getValue().size());
            rotation.put(key, i + 1);
            pending.add(new Pending(now + line.delayTicks(), line));
        }
        if (event.equals("defeat")) {
            pending.removeIf(p -> !p.line().event().equals("defeat"));   // de joelhos, só o que é do fim
            busyUntil = 0;
        }
        pending.sort(Comparator.comparingLong(Pending::at));
    }

    public void tick(ServerLevel level) {
        Entity shade = mob.looseShade(level);
        if (shade != null) {
            shadeId = shade.getId();
        }
        if (pending.isEmpty() || !mob.isAlive()) {
            return;
        }
        long now = level.getGameTime();
        Pending next = pending.getFirst();
        if (now < next.at() || now < busyUntil && !next.line().cut()) {
            return;
        }
        pending.removeFirst();
        if (now - next.at() <= MAX_WAIT_TICKS) {
            say(level, next.line(), now);
        }
    }

    /** Cala na hora (morreu, ou a luta voltou ao começo). */
    public void clearShown() {
        busyUntil = 0;
        if (!lines.isEmpty() && mob.level() instanceof ServerLevel) {
            PacketDistributor.sendToPlayersTrackingEntity(mob, BossLinePayload.hush(mob.getId()));
        }
    }

    private void say(ServerLevel level, BossKit.Line line, long now) {
        boolean entity = "entity".equals(line.voice());
        Entity speaker = mob;
        if (entity && shadeId >= 0) {
            Entity shade = level.getEntity(shadeId);
            if (shade != null && !shade.isRemoved()) {
                speaker = shade;
            }
        }
        busyUntil = now + line.ticks() - OVERLAP_TICKS;
        PacketDistributor.sendToPlayersTrackingEntity(speaker, new BossLinePayload(speaker.getId(), line.key(), entity,
                line.ticks(), line.wordTicks(), line.bone(), line.cut()));
        Entity from = speaker;
        line.sound().ifPresent(sound -> sound.play(level, from));
    }
}
