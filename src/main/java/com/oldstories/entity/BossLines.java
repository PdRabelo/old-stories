package com.oldstories.entity;

import java.util.ArrayList;
import java.util.HashMap;
import java.util.HashSet;
import java.util.Iterator;
import java.util.List;
import java.util.Map;
import java.util.Set;

import com.oldstories.mob.BossKit;

import net.minecraft.ChatFormatting;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.chat.Component;
import net.minecraft.network.chat.Style;
import net.minecraft.network.chat.TextColor;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.Display;
import net.minecraft.world.entity.EntityType;

/**
 * As falas flutuantes do chefe ({@link BossKit.Line}): um text_display do próprio jogo acima da cabeça dele, que o
 * acompanha. Duas vozes: a dele ("champion", branco-osso, parada) e a da entidade ("entity", violeta e itálica, que
 * treme e toca o som dela). Só no servidor; o mob avisa os eventos e chama {@link #tick}.
 */
public class BossLines {
    private static final double HEIGHT = 0.45;
    private static final int CHAMPION_COLOR = 0xE8E0D0;
    private static final int ENTITY_COLOR = 0xC060B0;

    private record Pending(long at, BossKit.Line line) {}

    private static final class Shown {
        final Display.TextDisplay display;
        final BossKit.Line line;
        int left;

        Shown(Display.TextDisplay display, BossKit.Line line, int left) {
            this.display = display;
            this.line = line;
            this.left = left;
        }
    }

    private final GeoRpgMob mob;
    private List<BossKit.Line> lines = List.of();
    private final List<Pending> pending = new ArrayList<>();
    private final List<Shown> shown = new ArrayList<>();
    private final Set<BossKit.Line> used = new HashSet<>();
    private final Map<String, Integer> rotation = new HashMap<>();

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
    }

    public void tick(ServerLevel level) {
        long now = level.getGameTime();
        for (Iterator<Pending> it = pending.iterator(); it.hasNext(); ) {
            Pending p = it.next();
            if (now >= p.at()) {
                it.remove();
                show(level, p.line());
            }
        }
        for (Iterator<Shown> it = shown.iterator(); it.hasNext(); ) {
            Shown s = it.next();
            if (--s.left <= 0 || !mob.isAlive() || s.display.isRemoved()) {
                s.display.discard();
                it.remove();
                continue;
            }
            follow(s);
        }
    }

    public void clearShown() {
        for (Shown s : shown) {
            s.display.discard();
        }
        shown.clear();
    }

    private void show(ServerLevel level, BossKit.Line line) {
        Display.TextDisplay display = EntityType.TEXT_DISPLAY.create(level);
        if (display == null) {
            return;
        }
        boolean entity = "entity".equals(line.voice());
        // uma fala por vez em cada voz: a nova empurra a velha para cima
        for (Shown s : shown) {
            s.left = Math.min(s.left, 25);
        }
        Style style = Style.EMPTY.withColor(TextColor.fromRgb(entity ? ENTITY_COLOR : CHAMPION_COLOR))
                .withItalic(entity);
        Component text = Component.translatable(line.key()).withStyle(style);
        if (entity) {
            text = Component.literal("").append(text).withStyle(ChatFormatting.ITALIC);
        }
        CompoundTag tag = new CompoundTag();
        tag.putString("text", Component.Serializer.toJson(text, level.registryAccess()));
        tag.putString("billboard", "center");
        tag.putInt("background", 0x40000000);
        tag.putBoolean("shadow", true);
        tag.putInt("line_width", 200);
        display.load(tag);
        Shown s = new Shown(display, line, line.ticks());
        follow(s);
        level.addFreshEntity(display);
        shown.add(s);
        line.sound().ifPresent(sound -> sound.play(level, mob));
    }

    private void follow(Shown s) {
        double jitter = "entity".equals(s.line.voice()) ? 0.035 : 0.0;
        double up = 0.32 * (shown.size() - 1 - shown.indexOf(s));
        double x = mob.getX() + (jitter > 0 ? (mob.getRandom().nextDouble() * 2 - 1) * jitter : 0);
        double y = mob.getY() + mob.getBbHeight() + HEIGHT + Math.max(0, up)
                + (jitter > 0 ? (mob.getRandom().nextDouble() * 2 - 1) * jitter : 0);
        s.display.setPos(x, y, mob.getZ());
    }
}
