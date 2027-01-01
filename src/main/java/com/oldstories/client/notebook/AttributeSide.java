package com.oldstories.client.notebook;

import java.util.Arrays;
import java.util.Comparator;
import java.util.List;
import java.util.Map;
import java.util.TreeMap;

import com.oldstories.client.ClientStatsCache;
import com.oldstories.client.ItemCard;
import com.oldstories.client.ui.InterfaceArt;
import com.oldstories.client.ui.InterfaceLayout;
import com.oldstories.network.SpendAttributePointPayload;
import com.oldstories.player.RpgAttribute;

import net.minecraft.Util;
import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.network.chat.Component;
import net.neoforged.neoforge.network.PacketDistributor;

/** A página dos atributos: a teia de seis pontas, o + de cada um e o que o próximo ponto muda. */
final class AttributeSide {
    private static final int SIDES = 6;
    private static final int FILL = 0x688C2218;

    /** O que a teia mostra agora: corre até o valor de verdade. */
    private final float[] shown = new float[SIDES];
    private float full;
    private long last = Util.getMillis();
    private RpgAttribute chosen = RpgAttribute.STRENGTH;
    private boolean overview;
    private int firstRow;
    private static final int VISIBLE_ROWS = 21;

    void render(GuiGraphics g, NotebookScreen screen, boolean note) {
        int center = InterfaceLayout.ints("atributos.centro")[0];
        int middle = InterfaceLayout.ints("atributos.centro")[1];
        int radius = InterfaceLayout.number("atributos.raio");
        List<String> order = InterfaceLayout.names("atributos.ordem");
        int points = ClientStatsCache.unspentPoints();
        InterfaceArt.title(g, Component.translatable("screen.oldstories.notebook.attributes"), center,
                InterfaceLayout.number("caderno.titulo_y"), 380);
        int[] page = InterfaceLayout.ints("caderno.direita");
        screen.button(g, "valores", page[0] + page[2] - 97, 75, 97, 20,
                Component.translatable(overview ? "screen.oldstories.notebook.distribute" : "screen.oldstories.notebook.stats_overview"),
                null, true, true, false, () -> overview = !overview);
        if (overview) {
            overview(g, page);
            return;
        }
        InterfaceArt.text(g, Component.translatable(points == 1 ? "screen.oldstories.notebook.point"
                : "screen.oldstories.notebook.points", points), center, InterfaceLayout.number("caderno.subtitulo_y"),
                points > 0 ? InterfaceArt.RED : InterfaceArt.INK_SOFT, InterfaceArt.Align.CENTER);

        RpgAttribute[] attributes = order.stream().map(RpgAttribute::byId).toArray(RpgAttribute[]::new);
        animate(attributes);
        InterfaceArt.sprite(g, "caderno/hexagono", center - 86, middle - 98);
        web(g, center, middle, radius);
        for (int k = 0; k < SIDES; k++) {
            label(g, screen, attributes[k], k, center, middle, radius, points > 0);
        }
        if (note) {
            note(g);
        }
    }

    private void overview(GuiGraphics g, int[] page) {
        Map<String, Float> stats = ClientStatsCache.stats();
        List<String> keys = stats.keySet().stream()
                .filter(AttributeSide::listed)
                .sorted(Comparator.comparingInt((String key) -> key.equals("physical_max") ? -1 : ItemCard.rank(key))
                        .thenComparing(ItemNote::statName)).toList();
        int max = Math.max(0, keys.size() - VISIBLE_ROWS);
        firstRow = Math.min(firstRow, max);
        InterfaceArt.rule(g, page[0], page[0] + page[2], 98, null);
        int y = 112;
        int right = page[0] + page[2] - 12;
        for (String key : keys.subList(firstRow, Math.min(keys.size(), firstRow + VISIBLE_ROWS))) {
            float value = stats.get(key);
            if (key.equals("physical_max")) {
                value += ClientStatsCache.stat("physical_attack");
            }
            InterfaceArt.text(g, ItemNote.statName(key), page[0] + 10, y, InterfaceArt.INK_SOFT, InterfaceArt.Align.LEFT);
            Component shown = switch (key) {
                case "can_dodge" -> Component.translatable(value > 0 ? "gui.yes" : "gui.no");
                case "mana_calm_ticks" -> Component.literal(ItemCard.shown(key, value / 20F) + " s");
                default -> Component.literal(ItemCard.shown(key, value));
            };
            InterfaceArt.text(g, shown, right, y, InterfaceArt.INK, InterfaceArt.Align.RIGHT);
            y += 16;
        }
        if (max > 0) {
            InterfaceArt.text(g, Component.translatable("screen.oldstories.notebook.stats_scroll",
                    firstRow + 1, Math.min(keys.size(), firstRow + VISIBLE_ROWS), keys.size()),
                    right, y + 7, InterfaceArt.INK_PALE, InterfaceArt.Align.RIGHT);
        }
    }

    boolean scroll(int by) {
        if (!overview) {
            return false;
        }
        long size = ClientStatsCache.stats().keySet().stream().filter(AttributeSide::listed).count();
        firstRow = Math.clamp(firstRow + by, 0, (int) Math.max(0, size - VISIBLE_ROWS));
        return true;
    }

    /** Os pontos que o equipamento dá já aparecem ao lado do atributo. */
    private static boolean listed(String key) {
        return !key.startsWith("potion_") && RpgAttribute.byId(key) == null;
    }

    boolean showingOverview() {
        return overview;
    }

    private void animate(RpgAttribute[] attributes) {
        long now = Util.getMillis();
        float follow = 1F - (float) Math.pow(0.002, Math.min(0.2F, (now - last) / 1000F));
        last = now;
        int top = InterfaceLayout.number("atributos.anel_minimo");
        for (RpgAttribute attribute : attributes) {
            top = Math.max(top, (ClientStatsCache.attribute(attribute) + 9) / 10 * 10);
        }
        boolean opening = full == 0F;                              // abre crescendo do meio
        full = opening ? top : full + (top - full) * follow;
        for (int k = 0; k < SIDES; k++) {
            shown[k] = opening ? 0F : shown[k] + (ClientStatsCache.attribute(attributes[k]) - shown[k]) * follow;
        }
    }

    private static int[] corner(int cx, int cy, int k, double radius) {
        double a = Math.toRadians(60 * k - 90);
        return new int[] {(int) Math.round(cx + radius * Math.cos(a)), (int) Math.round(cy + radius * Math.sin(a))};
    }

    /** O recheio, linha a linha, o contorno e um losango em cada ponta. */
    private void web(GuiGraphics g, int cx, int cy, int radius) {
        int[][] at = new int[SIDES][];
        for (int k = 0; k < SIDES; k++) {
            at[k] = corner(cx, cy, k, Math.max(4, radius * Math.min(1F, shown[k] / full)));
        }
        int top = Arrays.stream(at).mapToInt(p -> p[1]).min().orElse(cy);
        int bottom = Arrays.stream(at).mapToInt(p -> p[1]).max().orElse(cy);
        g.drawManaged(() -> {
            for (int y = top; y < bottom; y++) {
                double[] cross = new double[SIDES];
                int n = 0;
                for (int k = 0; k < SIDES; k++) {
                    int[] a = at[k];
                    int[] b = at[(k + 1) % SIDES];
                    if (a[1] <= y != b[1] <= y) {
                        cross[n++] = a[0] + (y + 0.5 - a[1]) * (b[0] - a[0]) / (double) (b[1] - a[1]);
                    }
                }
                Arrays.sort(cross, 0, n);
                for (int i = 0; i + 1 < n; i += 2) {
                    g.fill((int) Math.round(cross[i]), y, (int) Math.round(cross[i + 1]), y + 1, FILL);
                }
            }
            for (int k = 0; k < SIDES; k++) {
                int[] a = at[k];
                int[] b = at[(k + 1) % SIDES];
                InterfaceArt.line(g, a[0], a[1], b[0], b[1], InterfaceArt.RED);
                for (int r = -2; r <= 2; r++) {
                    int half = 2 - Math.abs(r);
                    g.fill(a[0] - half, a[1] + r, a[0] + half + 1, a[1] + r + 1, InterfaceArt.RED);
                }
            }
        });
    }

    private void label(GuiGraphics g, NotebookScreen screen, RpgAttribute attribute, int k, int cx, int cy, int radius, boolean canSpend) {
        int[] plus = InterfaceLayout.ints("atributos.mais");
        String value = String.valueOf(ClientStatsCache.attribute(attribute));
        Component name = InterfaceArt.bold(Component.translatable(attribute.translationKey()));
        int wide = InterfaceArt.signWidth(value) * 2;
        int nameWide = InterfaceArt.width(name);
        int color = attribute == chosen ? InterfaceArt.RED : InterfaceArt.INK;
        int x, y;
        boolean over;
        if (k % 3 == 0) {                                          // em cima e embaixo: tudo numa linha
            y = InterfaceLayout.number(k == 0 ? "atributos.nome_topo" : "atributos.nome_pe");
            int w = nameWide + 10 + wide + 10 + plus[0];
            x = cx - w / 2;
            over = screen.hovers(x - 4, y - 2, w + 8, plus[1] + 4);
            InterfaceArt.styled(g, name, x, y + 8, color, InterfaceArt.Align.LEFT);
            x += nameWide + 10;
        } else {                                                   // dos lados: o nome em cima do número
            y = corner(cx, cy, k, radius)[1] - 5;
            int middle = cx + (k < 3 ? 1 : -1) * InterfaceLayout.number("atributos.nome_dx");
            int w = Math.max(nameWide, wide + 10 + plus[0]);
            over = screen.hovers(middle - w / 2 - 4, y - 20, w + 8, plus[1] + 24);
            InterfaceArt.styled(g, name, middle, y - 16, color, InterfaceArt.Align.CENTER);
            x = middle - (wide + 10 + plus[0]) / 2;
        }
        InterfaceArt.sign(g, value, x, y + 3, color, 2, InterfaceArt.Align.LEFT);
        int worn = Math.round(ClientStatsCache.stat(attribute.id()));
        if (worn > 0) {                                            // o que o equipamento soma, à parte: não conta para requisito
            InterfaceArt.sign(g, "+" + worn, x + wide + 10 + plus[0] + 6, y + 7, InterfaceArt.GREEN, 1, InterfaceArt.Align.LEFT);
        }
        if (over) {
            chosen = attribute;
        }
        screen.button(g, "mais_" + attribute.id(), x + wide + 10, y, plus[0], plus[1], null, "miudo_mais", false, canSpend, true,
                () -> {
                    if (ClientStatsCache.unspentPoints() > 0) {
                        PacketDistributor.sendToServer(new SpendAttributePointPayload(attribute));
                    }
                });
    }

    /** O que mais um ponto muda: o número de agora e o de depois. */
    private void note(GuiGraphics g) {
        int[] at = InterfaceLayout.ints("atributos.ficha");
        InterfaceArt.sprite(g, "caderno/ficha", at[0], at[1], at[2], at[3]);
        InterfaceArt.sign(g, Component.translatable(chosen.translationKey()).getString(), at[0] + 18, at[1] + 15, InterfaceArt.INK, 1,
                InterfaceArt.Align.LEFT);
        int y = at[1] + 33;
        Map<String, Float> perPoint = new TreeMap<>((a, b) -> ItemCard.rank(a) != ItemCard.rank(b)
                ? Integer.compare(ItemCard.rank(a), ItemCard.rank(b)) : a.compareTo(b));
        perPoint.putAll(ClientStatsCache.perPoint(chosen));
        for (Map.Entry<String, Float> entry : perPoint.entrySet()) {
            if (y > at[1] + at[3] - 17) {
                break;
            }
            String key = entry.getKey();
            // o dano que se lê é o da arma na mão, como no número embaixo do corpo
            float weapon = key.equals("physical_max") ? ClientStatsCache.stat("physical_attack") : 0F;
            float now = ClientStatsCache.stat(key);
            float after = ClientStatsCache.statAfter(key, entry.getValue());
            InterfaceArt.text(g, ItemNote.statName(key), at[0] + 18, y, InterfaceArt.INK_SOFT, InterfaceArt.Align.LEFT);
            InterfaceArt.text(g, ItemCard.shown(key, now + weapon), at[0] + 258, y, InterfaceArt.INK, InterfaceArt.Align.RIGHT);
            if (after > now) {
                InterfaceArt.text(g, "→", at[0] + 278, y, InterfaceArt.INK_PALE, InterfaceArt.Align.CENTER);
                InterfaceArt.text(g, ItemCard.shown(key, after + weapon), at[0] + 298, y, InterfaceArt.GREEN, InterfaceArt.Align.LEFT);
            }
            y += 15;
        }
    }
}
