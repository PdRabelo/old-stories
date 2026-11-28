package com.oldstories.fx.client;

import java.util.ArrayList;
import java.util.Comparator;
import java.util.HashMap;
import java.util.IdentityHashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;

import net.minecraft.client.DeltaTracker;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.Font;
import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.resources.ResourceLocation;

/**
 * Sobreposição de depuração dos efeitos V2 (3.6; passo 9), ligada por {@code /osfx debug}: instâncias vivas,
 * partículas e custo por efeito e por camada. Desligada, não mede nada (cada ponto de medida olha
 * {@link #enabled} antes de chamar {@link System#nanoTime()}).
 *
 * <p>O que cada coluna mede (tempo de CPU do cliente, média da última janela de 1 s):
 * <ul>
 *   <li><b>tick</b>: µs por tick em {@link FxLayer#tick} (nascimento de partículas, sons, sorteios) mais a física das
 *       partículas da camada ({@link FxParticle#tick});</li>
 *   <li><b>quadro</b>: µs por quadro montando vértices em {@link FxLayer#render} (malha, decalque, raio, luz,
 *       destroços). O desenho das partículas e o envio à placa de vídeo não entram: são do jogo e dos lotes;</li>
 *   <li><b>lotes</b> (linha de cima): µs por quadro fechando os lotes do motor ({@code endBatch}), onde a placa recebe
 *       os vértices.</li>
 * </ul>
 */
public final class FxDebug {
    private FxDebug() {}

    /** Ligado pelo comando; não é salvo (só depuração). */
    static boolean enabled;

    public static final ResourceLocation LAYER = ResourceLocation.fromNamespaceAndPath("oldstories", "fx_debug");

    private static final int WINDOW = 20;
    private static final int ROWS = 8;

    /** Acumulado de um efeito ou de uma camada na janela atual. */
    private static final class Stat {
        final String label;
        long tickNs;
        long renderNs;
        int particles;          // partículas vivas no último tick
        int particlesNext;      // contando neste tick
        int instances;
        // última janela fechada
        float tickUs;
        float renderUs;

        Stat(String label) {
            this.label = label;
        }
    }

    private static final Map<ResourceLocation, Stat> BY_FX = new HashMap<>();
    private static final Map<FxLayer, Stat> BY_LAYER = new IdentityHashMap<>();
    private static long batchNs;
    private static float batchUs;
    private static int frames;
    private static int ticks;

    private static Stat fx(FxInstance instance) {
        return BY_FX.computeIfAbsent(instance.def.id, id -> new Stat(id.toString()));
    }

    private static Stat layer(FxInstance instance, FxLayer layer) {
        return BY_LAYER.computeIfAbsent(layer, l -> new Stat(instance.def.id.getPath() + "/" + l.name + " ("
                + l.getClass().getSimpleName().replace("Fx", "").replace("Layer", "").toLowerCase(Locale.ROOT) + ")"));
    }

    static void layerTick(FxInstance instance, FxLayer layer, long ns) {
        fx(instance).tickNs += ns;
        layer(instance, layer).tickNs += ns;
    }

    static void layerRender(FxInstance instance, FxLayer layer, long ns) {
        fx(instance).renderNs += ns;
        layer(instance, layer).renderNs += ns;
    }

    static void particle(FxInstance instance, FxLayer layer, long ns) {
        Stat f = fx(instance);
        f.tickNs += ns;
        f.particlesNext++;
        Stat l = layer(instance, layer);
        l.tickNs += ns;
        l.particlesNext++;
    }

    static void batches(long ns) {
        batchNs += ns;
    }

    static void frame() {
        frames++;
    }

    /** Fim do tick do cliente ({@link FxClient#onClientTick}): fecha a contagem de partículas e, a cada 1 s, a janela. */
    static void endTick(List<FxInstance> instances) {
        if (!enabled) {
            if (!BY_FX.isEmpty() || !BY_LAYER.isEmpty()) {
                BY_FX.clear();
                BY_LAYER.clear();
            }
            return;
        }
        for (Stat s : BY_FX.values()) {
            s.particles = s.particlesNext;
            s.particlesNext = 0;
            s.instances = 0;
        }
        for (Stat s : BY_LAYER.values()) {
            s.particles = s.particlesNext;
            s.particlesNext = 0;
        }
        for (FxInstance instance : instances) {
            if (!instance.finished()) {
                fx(instance).instances++;
            }
        }
        if (++ticks < WINDOW) {
            return;
        }
        int f = Math.max(1, frames);
        close(BY_FX.values(), f);
        close(BY_LAYER.values(), f);
        batchUs = batchNs / 1000F / f;
        batchNs = 0;
        frames = 0;
        ticks = 0;
        //  esquece o que parou de custar (efeito que acabou, camada de definição relida)
        BY_FX.values().removeIf(FxDebug::idle);
        BY_LAYER.values().removeIf(FxDebug::idle);
    }

    private static void close(Iterable<Stat> stats, int f) {
        for (Stat s : stats) {
            s.tickUs = s.tickNs / 1000F / WINDOW;
            s.renderUs = s.renderNs / 1000F / f;
            s.tickNs = 0;
            s.renderNs = 0;
        }
    }

    private static boolean idle(Stat s) {
        return s.instances == 0 && s.particles == 0 && s.tickUs == 0 && s.renderUs == 0;
    }

    private static float cost(Stat s) {
        return s.tickUs + s.renderUs;
    }

    /** Camada de GUI (acima de tudo). Duas linhas de resumo e duas tabelas em colunas (a fonte é proporcional). */
    public static void render(GuiGraphics g, DeltaTracker delta) {
        Minecraft mc = Minecraft.getInstance();
        if (!enabled || mc.level == null || mc.getDebugOverlay().showDebugScreen()) {
            return;
        }
        Font font = mc.font;
        List<String[]> rows = new ArrayList<>();
        rows.add(new String[] {String.format(Locale.ROOT, "FX V2   %d instâncias   %d/%d partículas   lotes %.0f µs/quadro",
                FxClient.instances(), FxClient.particles(), FxSettings.maxParticles, batchUs)});
        rows.add(new String[] {String.format(Locale.ROOT,
                "qualidade %.1f   outros %.1f   longe %.1f (>%.0f)   tremor %d%%   clarões %s   partículas %s",
                FxSettings.quality, FxSettings.otherPlayers, FxSettings.far, FxSettings.FAR_DISTANCE,
                Math.round(FxSettings.shake * 100), FxSettings.reduceFlashes ? "reduzidos" : "normais",
                FxSettings.additiveParticles ? "soma" : "translúcidas")});
        rows.add(new String[] {""});
        rows.add(new String[] {"§7efeito", "§7inst", "§7part", "§7tick µs", "§7quadro µs"});
        table(rows, BY_FX.values(), true);
        rows.add(new String[] {""});
        rows.add(new String[] {"§7camada (tipo)", "", "§7part", "§7tick µs", "§7quadro µs"});
        table(rows, BY_LAYER.values(), false);

        //  largura de cada coluna; linhas de uma célula só (resumo) ocupam a largura que quiserem
        int[] col = new int[5];
        int single = 0;
        for (String[] row : rows) {
            if (row.length == 1) {
                single = Math.max(single, font.width(row[0]));
                continue;
            }
            for (int i = 0; i < row.length; i++) {
                col[i] = Math.max(col[i], font.width(row[i]));
            }
        }
        int gap = 8;
        int tableW = col[0] + (col[1] + col[2] + col[3] + col[4]) + gap * 4;
        int w = Math.max(single, tableW);
        int x = g.guiWidth() - w - 6;
        int y = 4;
        g.fill(x - 3, y - 2, x + w + 3, y + rows.size() * 9 + 1, 0x90000000);
        for (String[] row : rows) {
            if (row.length == 1) {
                g.drawString(font, row[0], x, y, 0xFFE0E0E0, false);
            } else {
                g.drawString(font, row[0], x, y, 0xFFE0E0E0, false);
                int cx = x + col[0];
                for (int i = 1; i < row.length; i++) {
                    cx += gap + col[i];
                    g.drawString(font, row[i], cx - font.width(row[i]), y, 0xFFE0E0E0, false);   // números à direita
                }
            }
            y += 9;
        }
    }

    private static void table(List<String[]> rows, Iterable<Stat> stats, boolean fx) {
        List<Stat> sorted = new ArrayList<>();
        stats.forEach(sorted::add);
        sorted.sort(Comparator.comparingDouble(FxDebug::cost).reversed()
                .thenComparing(Comparator.comparingInt((Stat s) -> s.particles).reversed()));
        if (sorted.isEmpty()) {
            rows.add(new String[] {"§8(nada)"});
            return;
        }
        for (int i = 0; i < Math.min(ROWS, sorted.size()); i++) {
            Stat s = sorted.get(i);
            String label = s.label.length() > 40 ? s.label.substring(0, 39) + "…" : s.label;
            rows.add(new String[] {label, fx ? Integer.toString(s.instances) : "", Integer.toString(s.particles),
                    String.format(Locale.ROOT, "%.0f", s.tickUs), String.format(Locale.ROOT, "%.0f", s.renderUs)});
        }
        if (sorted.size() > ROWS) {
            rows.add(new String[] {"§8+" + (sorted.size() - ROWS) + " mais"});
        }
    }
}
