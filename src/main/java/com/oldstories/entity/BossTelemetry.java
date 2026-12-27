package com.oldstories.entity;

import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.time.LocalDateTime;
import java.time.format.DateTimeFormatter;
import java.util.ArrayList;
import java.util.EnumMap;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;

import com.oldstories.OldStories;

import net.minecraft.ChatFormatting;
import net.minecraft.network.chat.Component;
import net.minecraft.network.chat.HoverEvent;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;

/**
 * Telemetria de uma luta de chefe (R0 da reforma do Campeão Caído, docs/CAMPEAO_REFORMA.md): quantas vezes cada golpe
 * saiu, o que aconteceu em cada impacto contra o alvo (acertou ou por que errou), notas da IA (pilar não achado, guarda
 * aparou ou quebrou) e o tempo e o dano de cada fase. Sem isso, "agora acerta" é palpite.
 *
 * Um registro por chefe; a sombra solta e os lacaios gravam no do dono, com prefixo ("sombra:"). O relatório sai no fim
 * da luta (ajoelhado, morte, desistência) ou pelo /oldstories boss report: no chat de quem tem op por perto e num
 * arquivo em {@code <servidor>/oldstories/boss_reports/}.
 */
public class BossTelemetry {
    /** O que aconteceu num impacto, do ponto de vista do alvo. */
    public enum Outcome {
        HIT("acertou"),
        REACH("fora do alcance"),
        ARC("fora do arco"),
        SIGHT("sem visão"),
        SAFE("zona segura"),
        BLOCKED("esquiva/invulnerável"),
        LINE("fora da linha"),
        HEIGHT("altura"),
        NO_TARGET("sem alvo");

        final String label;

        Outcome(String label) {
            this.label = label;
        }
    }

    /** Contagem de um impacto (golpe + índice do impacto, ou a linha, a onda, a cicatriz de um golpe). */
    private static final class Strike {
        final EnumMap<Outcome, Integer> counts = new EnumMap<>(Outcome.class);
        double reachExcess;     // soma de quanto faltou de alcance (blocos), nos erros por alcance
        double arcExcess;       // soma de quanto passou do arco (graus), nos erros por arco
        int total;

        void add(Outcome o, double excess) {
            counts.merge(o, 1, Integer::sum);
            total++;
            if (o == Outcome.REACH) {
                reachExcess += excess;
            } else if (o == Outcome.ARC) {
                arcExcess += excess;
            }
        }

        int hits() {
            return counts.getOrDefault(Outcome.HIT, 0);
        }
    }

    private static final class PhaseStat {
        final int phase;
        final long startTick;
        float taken;
        float dealt;
        /** A parte do "dealt" que veio da sombra solta (R4: ela tem de causar uma fração real do dano da fase 3). */
        float shadeDealt;

        PhaseStat(int phase, long startTick) {
            this.phase = phase;
            this.startTick = startTick;
        }
    }

    private final GeoRpgMob mob;
    private final Map<String, Integer> started = new LinkedHashMap<>();
    private final Map<String, Strike> strikes = new LinkedHashMap<>();
    private final Map<String, Integer> notes = new LinkedHashMap<>();
    private final List<PhaseStat> phases = new ArrayList<>();
    private long startTick = -1;

    public BossTelemetry(GeoRpgMob mob) {
        this.mob = mob;
    }

    public boolean isEmpty() {
        return startTick < 0;
    }

    private void touch() {
        if (startTick < 0) {
            startTick = mob.level().getGameTime();
            phases.add(new PhaseStat(Math.max(1, mob.shownPhase()), startTick));
        }
    }

    /** Um golpe começou ("prefixo" = "sombra:" para a sombra). */
    public void started(String anim) {
        touch();
        started.merge(anim, 1, Integer::sum);
    }

    /** O desfecho de um impacto contra o alvo; "excess" = quanto faltou (alcance, blocos) ou passou (arco, graus). */
    public void strike(String key, Outcome outcome, double excess) {
        touch();
        strikes.computeIfAbsent(key, k -> new Strike()).add(outcome, Math.max(0, excess));
    }

    public void note(String text) {
        touch();
        notes.merge(text, 1, Integer::sum);
        com.oldstories.lab.LabTap.note(mob, text);
    }

    public void phase(int phase) {
        touch();
        phases.add(new PhaseStat(phase, mob.level().getGameTime()));
    }

    public void damageTaken(float amount) {
        touch();
        phases.get(phases.size() - 1).taken += amount;
    }

    public void damageDealt(float amount) {
        damageDealt(amount, "");
    }

    /** Dano causado; {@code prefix} "sombra:" conta também na parte da sombra. */
    public void damageDealt(float amount, String prefix) {
        touch();
        PhaseStat p = phases.get(phases.size() - 1);
        p.dealt += amount;
        if (prefix.startsWith("sombra")) {
            p.shadeDealt += amount;
        }
    }

    /** Resumo de uma linha para o modo de depuração: "impactos 12/40 (30%)". */
    public String summary() {
        int hits = 0;
        int total = 0;
        for (Strike s : strikes.values()) {
            hits += s.hits();
            total += s.total;
        }
        return total == 0 ? "sem impactos ainda" : "impactos " + hits + "/" + total + " (" + pct(hits, total) + ")";
    }

    public void reset() {
        started.clear();
        strikes.clear();
        notes.clear();
        phases.clear();
        startTick = -1;
    }

    // --- relatório ---

    private static String time(long ticks) {
        long s = ticks / 20;
        return String.format(Locale.ROOT, "%d:%02d", s / 60, s % 60);
    }

    private static String pct(int a, int b) {
        return b == 0 ? "-" : Math.round(100.0 * a / b) + "%";
    }

    /** O golpe de uma chave ("combo_thrust#2" → "combo_thrust", "sombra:shade_cleave/linha" → "sombra:shade_cleave"). */
    private static String anim(String key) {
        int cut = key.length();
        for (char c : new char[] {'#', '/'}) {
            int i = key.indexOf(c);
            if (i >= 0) {
                cut = Math.min(cut, i);
            }
        }
        return key.substring(0, cut);
    }

    private String misses(Strike s) {
        StringBuilder out = new StringBuilder();
        for (Map.Entry<Outcome, Integer> e : s.counts.entrySet()) {
            if (e.getKey() == Outcome.HIT) {
                continue;
            }
            if (out.length() > 0) {
                out.append(", ");
            }
            out.append(e.getKey().label).append(' ').append(e.getValue());
        }
        return out.length() == 0 ? "-" : out.toString();
    }

    /** As linhas do relatório: "full" = com cada impacto e as médias de quanto faltou (arquivo). */
    public List<String> lines(String reason, boolean full) {
        List<String> out = new ArrayList<>();
        long now = mob.level().getGameTime();
        out.add("Luta: " + mob.getMobId() + ", " + time(now - startTick) + " (" + reason + ")");
        StringBuilder ph = new StringBuilder("Fases:");
        for (int i = 0; i < phases.size(); i++) {
            PhaseStat p = phases.get(i);
            long end = i + 1 < phases.size() ? phases.get(i + 1).startTick : now;
            ph.append(String.format(Locale.ROOT, " [%d] %s, levou %.0f, causou %.0f", p.phase, time(end - p.startTick),
                    p.taken, p.dealt));
            if (p.shadeDealt > 0) {
                ph.append(String.format(Locale.ROOT, " (sombra %.0f, %s)", p.shadeDealt,
                        pct(Math.round(p.shadeDealt), Math.round(p.dealt))));
            }
        }
        out.add(ph.toString());
        // por golpe: quantas vezes saiu e os impactos somados
        Map<String, Strike> byAnim = new LinkedHashMap<>();
        for (String anim : started.keySet()) {
            byAnim.put(anim, new Strike());
        }
        for (Map.Entry<String, Strike> e : strikes.entrySet()) {
            Strike sum = byAnim.computeIfAbsent(anim(e.getKey()), k -> new Strike());
            e.getValue().counts.forEach((o, n) -> {
                sum.counts.merge(o, n, Integer::sum);
                sum.total += n;
            });
            sum.reachExcess += e.getValue().reachExcess;
            sum.arcExcess += e.getValue().arcExcess;
        }
        out.add("Golpes (saiu | impactos que acertaram | erros):");
        for (Map.Entry<String, Strike> e : byAnim.entrySet()) {
            Strike s = e.getValue();
            out.add(String.format(Locale.ROOT, " %s x%d | %d/%d (%s) | %s", e.getKey(),
                    started.getOrDefault(e.getKey(), 0), s.hits(), s.total, pct(s.hits(), s.total), misses(s)));
        }
        if (full) {
            out.add("Impactos:");
            for (Map.Entry<String, Strike> e : strikes.entrySet()) {
                Strike s = e.getValue();
                int reach = s.counts.getOrDefault(Outcome.REACH, 0);
                int arc = s.counts.getOrDefault(Outcome.ARC, 0);
                out.add(String.format(Locale.ROOT, " %s: %d/%d (%s) | %s%s%s", e.getKey(), s.hits(), s.total,
                        pct(s.hits(), s.total), misses(s),
                        reach > 0 ? String.format(Locale.ROOT, " | faltou %.2f bloco em média", s.reachExcess / reach) : "",
                        arc > 0 ? String.format(Locale.ROOT, " | passou %.0f° do arco em média", s.arcExcess / arc) : ""));
            }
        }
        if (!notes.isEmpty()) {
            StringBuilder n = new StringBuilder("Notas:");
            notes.forEach((text, count) -> n.append(" ").append(text).append(" x").append(count).append(";"));
            out.add(n.toString());
        }
        return out;
    }

    /** Mostra a quem tem op por perto, grava o arquivo e (se "clear") recomeça. */
    public void report(ServerLevel level, String reason, boolean clear) {
        if (isEmpty()) {
            return;
        }
        List<String> chat = lines(reason, false);
        List<ServerPlayer> ops = level.getEntitiesOfClass(ServerPlayer.class, mob.getBoundingBox().inflate(64),
                p -> p.hasPermissions(2));
        // pedido no comando: o relatório vai inteiro para o chat. No fim da luta cabe numa linha (o resto ao passar o
        // mouse): o bloco de texto cobria a queda do chefe, a fita e as últimas falas
        if (!clear) {
            for (ServerPlayer p : ops) {
                chat.forEach(line -> p.sendSystemMessage(Component.literal(line).withStyle(ChatFormatting.GRAY)));
            }
        }
        List<String> file = lines(reason, true);
        file.forEach(line -> OldStories.LOGGER.info("[boss] {}", line));
        try {
            Path dir = level.getServer().getServerDirectory().resolve("oldstories/boss_reports");
            Files.createDirectories(dir);
            String stamp = LocalDateTime.now().format(DateTimeFormatter.ofPattern("yyyyMMdd-HHmmss"));
            String name = (mob.getMobId() == null ? "boss" : mob.getMobId().getPath()) + "_" + stamp + ".txt";
            Files.write(dir.resolve(name), file, StandardCharsets.UTF_8);
            Component resumo = Component.literal(String.join("\n", chat));
            for (ServerPlayer p : ops) {
                p.sendSystemMessage(Component.literal("(relatório da luta: oldstories/boss_reports/" + name + ")")
                        .withStyle(style -> style.withColor(ChatFormatting.DARK_GRAY)
                                .withHoverEvent(new HoverEvent(HoverEvent.Action.SHOW_TEXT, resumo))));
            }
        } catch (IOException e) {
            OldStories.LOGGER.warn("relatório do chefe não gravado: {}", e.toString());
        }
        if (clear) {
            reset();
        }
    }
}
