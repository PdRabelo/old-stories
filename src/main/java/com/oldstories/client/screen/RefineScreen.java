package com.oldstories.client.screen;

import java.util.ArrayList;
import java.util.Iterator;
import java.util.List;

import javax.annotation.Nullable;

import com.mojang.blaze3d.systems.RenderSystem;
import com.mojang.math.Axis;
import com.oldstories.client.ClientStatsCache;
import com.oldstories.client.CoinIcon;
import com.oldstories.client.ItemCard;
import com.oldstories.client.notebook.ItemNote;
import com.oldstories.client.render.ItemStage;
import com.oldstories.client.ui.InterfaceArt;
import com.oldstories.client.ui.InterfaceArt.Align;
import com.oldstories.client.ui.InterfaceLayout;
import com.oldstories.client.ui.SheetScreen;
import com.oldstories.equipment.Equipment;
import com.oldstories.equipment.EquipmentDefinition;
import com.oldstories.equipment.EquipmentState;
import com.oldstories.equipment.RefineRules;
import com.oldstories.equipment.Refining;
import com.oldstories.network.RefineActionPayload;
import com.oldstories.network.RefineResultPayload;
import com.oldstories.player.MainInventory;
import com.oldstories.player.Places;
import com.oldstories.registry.ModDataComponents;

import net.minecraft.Util;
import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.client.player.LocalPlayer;
import net.minecraft.client.resources.sounds.SimpleSoundInstance;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.network.chat.Component;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.util.Mth;
import net.minecraft.util.RandomSource;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.neoforged.neoforge.network.PacketDistributor;

/**
 * A bancada do ferreiro (docs/REFINO.md). Nenhuma frase: tudo se diz pelo desenho.
 *
 * <ul>
 * <li>a correia guarda os rebites já batidos; o couro gasto é onde o rebite escorrega de volta, o queimado é onde a peça parte;
 * <li>a faixa da sorte tem de um lado a peça que sai se pegar e do outro a que sai se não pegar, cada uma como ela fica;
 * <li>o escudo é onde o Fragmento se encaixa; com ele, a peça em pedaços some da faixa;
 * <li>o pavio em volta do martelo só existe quando a peça pode partir: queima enquanto se segura, e aí ela apanha.
 * </ul>
 *
 * <p>O servidor decide na hora em que o botão é apertado; o ponteiro corre a faixa e para no sorteio
 * dele, na terceira martelada. Enquanto bate, mostra a peça e
 * as contas de antes ({@link Work}).
 */
public final class RefineScreen extends SheetScreen {
    private static final int FIRST_STRIKE = 220, STRIKE_EVERY = 380, STRIKES = 3;
    private static final int NEWS_MS = 2400, VERDICT_MS = 1000, GIVE_UP = 5000;
    /** Quanto o pavio leva para queimar, quando a falha quebra a peça e não há proteção. */
    private static final int HOLD_MS = 900;
    private static final int STRAW = 0xFFF4E2A0, BRONZE = 0xFFE0A860, STEEL = 0xFFD8DCE0;
    /** O martelo erguido, em graus (45 = deitado na peça). */
    private static final float RAISED = 14F;

    /** Uma batida em andamento: o que se vê é o de antes, até ela acabar. */
    private static final class Work {
        final ItemStack before;
        final int ore, guards, coins;
        final boolean guarded;
        final long start = Util.getMillis();
        int struck;
        @Nullable
        RefineResultPayload result;
        long shownAt;

        Work(ItemStack before, boolean guarded, int ore, int guards, int coins) {
            this.before = before;
            this.guarded = guarded;
            this.ore = ore;
            this.guards = guards;
            this.coins = coins;
        }

        boolean hides() {
            return shownAt == 0;
        }

        long since() {
            return Util.getMillis() - shownAt;
        }
    }

    private static final class Spark {
        float x, y, vx, vy, life;
        final float full;
        final int color, size;

        Spark(float x, float y, float vx, float vy, float life, int color, int size) {
            this.x = x;
            this.y = y;
            this.vx = vx;
            this.vy = vy;
            this.life = life;
            this.full = life;
            this.color = color;
            this.size = size;
        }
    }

    private final RandomSource random = RandomSource.create();
    private final List<Spark> sparks = new ArrayList<>();
    private int selected = -1;
    private int scroll;
    private boolean guarded;
    /** Quanto o pavio já queimou, de 0 a 1. Solto, apaga e volta. */
    private float fuse;
    /** O último clique no martelo sem ter com que pagar: o que falta treme. */
    private long refused;
    @Nullable
    private Work work;
    private long lastFrame = Util.getMillis();
    /** 0 = parada para apanhar, 1 = balançando à vista. */
    private float sway = 1F;

    public RefineScreen() {
        super(Component.translatable("screen.oldstories.refine.title"), frame());
        ItemStage.forget();
    }

    private static Frame frame() {
        int[] book = InterfaceLayout.ints("caderno.livro");
        return new Frame(book[0] - 2, book[1] - 2, book[2] + 4, book[3] + 4);
    }

    // --- O que se sabe ---

    private LocalPlayer player() {
        return minecraft.player;
    }

    /** Os lugares com peça que se refina: a da mão, a da outra, o corpo e depois a mochila. */
    private List<Integer> pieces() {
        List<Integer> out = new ArrayList<>();
        int size = player().getInventory().getContainerSize();
        out.add(Places.HAND);
        out.add(Places.OFF_HAND);
        for (int i = size - 1; i >= player().getInventory().items.size(); i--) {
            if (i != Places.OFF_HAND) {
                out.add(i);
            }
        }
        for (int i = 0; i < player().getInventory().items.size(); i++) {
            if (i != Places.HAND) {
                out.add(i);
            }
        }
        // a da mão que quebrou já está na mochila: só aparece lá quando a tela contar
        int moved = work != null && work.hides() && work.result != null && work.result.slot() != selected ? work.result.slot() : -1;
        out.removeIf(i -> i == moved || !Refining.fits(shownAt(i)));
        return out;
    }

    /** O item do lugar como a tela o mostra: a peça que está apanhando ainda é a de antes. */
    private ItemStack shownAt(int slot) {
        return work != null && work.hides() && slot == selected ? work.before : player().getInventory().getItem(slot);
    }

    private boolean busy() {
        return work != null && (work.hides() || work.since() < VERDICT_MS);
    }

    /** A página da direita ainda é a da batida: o ponteiro correndo, ou parado em cima do que saiu. */
    private boolean telling() {
        return busy();
    }

    private int count(Item item, RefineRules rules) {
        if (telling()) {
            return item == rules.oreItem() ? work.ore : work.guards;
        }
        return MainInventory.count(player().getInventory(), item);
    }

    private int coins() {
        return telling() ? work.coins : ClientStatsCache.coins();
    }

    // --- Bater ---

    private void send(ItemStack stack, boolean mend, boolean protect) {
        RefineRules rules = RefineRules.of(stack);
        Item guard = rules.protection().map(p -> BuiltInRegistries.ITEM.get(p.item())).orElse(null);
        work = new Work(stack.copy(), protect, MainInventory.count(player().getInventory(), rules.oreItem()),
                guard == null ? 0 : MainInventory.count(player().getInventory(), guard), ClientStatsCache.coins());
        fuse = 0F;
        PacketDistributor.sendToServer(new RefineActionPayload(selected, EquipmentState.of(stack).refine(), mend, protect));
    }

    /** O servidor respondeu: a tela conta na próxima martelada. */
    public void answer(RefineResultPayload result) {
        if (work != null) {
            work.result = result;
        }
    }

    private void advance() {
        long now = Util.getMillis();
        float dt = Math.min(0.05F, (now - lastFrame) / 1000F);
        lastFrame = now;
        for (Iterator<Spark> it = sparks.iterator(); it.hasNext();) {
            Spark s = it.next();
            s.life -= dt;
            s.vy += 520F * dt;
            s.x += s.vx * dt;
            s.y += s.vy * dt;
            if (s.life <= 0) {
                it.remove();
            }
        }
        fuse = Mth.clamp(fuse + (holding("refinar") ? dt * 1000F / HOLD_MS : -3F * dt), 0F, 1F);
        sway = Mth.clamp(sway + (work != null && work.hides() ? -8F : 1.2F) * dt, 0F, 1F);
        if (work == null) {
            return;
        }
        if (!work.hides()) {
            if (work.since() > NEWS_MS) {
                work = null;
            }
            return;
        }
        long t = now - work.start;
        if (t > GIVE_UP && work.result == null) {
            work = null;                                          // o servidor recusou (longe, ou a peça mudou): nada foi gasto
            return;
        }
        if (t < FIRST_STRIKE + (long) work.struck * STRIKE_EVERY) {
            return;
        }
        work.struck++;
        if (work.struck < STRIKES || work.result == null) {
            hit("strike", 0.92F + random.nextFloat() * 0.14F);
            burst(9 + work.struck * 4, 150, BRONZE, STRAW);
            return;
        }
        reveal(work.result);
    }

    private void reveal(RefineResultPayload result) {
        work.shownAt = Util.getMillis();
        selected = result.slot();
        guarded &= result.outcome() == Refining.Outcome.UP;       // subiu: o próximo passo também pede escudo, se houver outro
        hit(switch (result.outcome()) {
            case UP -> "up";
            case KEPT -> "fail";
            case DROPPED -> "drop";
            case BROKE -> "break";
            case SAVED -> "saved";
            case MENDED -> "mend";
        }, 1F);
        switch (result.outcome()) {
            case UP, MENDED -> burst(46, 260, STRAW, 0xFFFFFFFF);
            case BROKE -> burst(60, 300, STEEL, 0xFFB03A24);
            case SAVED -> burst("refino.fragmento", 54, 200, 0xFFD8D4C8, BRONZE);
            default -> burst(8, 90, 0xFF8A7C6C, 0xFF5C5048);
        }
    }

    private void burst(int count, float force, int one, int other) {
        burst("refino.peca", count, force, one, other);
    }

    private void burst(String from, int count, float force, int one, int other) {
        int[] at = InterfaceLayout.ints(from);
        for (int i = 0; i < count; i++) {
            float angle = (float) (-Math.PI * (0.08F + 0.84F * random.nextFloat()));
            float speed = force * (0.35F + random.nextFloat());
            sparks.add(new Spark(at[0] + random.nextInt(21) - 10, at[1] + random.nextInt(9) - 4, Mth.cos(angle) * speed, Mth.sin(angle) * speed,
                    0.25F + random.nextFloat() * 0.55F, random.nextBoolean() ? one : other, random.nextInt(4) == 0 ? 3 : 2));
        }
    }

    private void hit(String kind, float pitch) {
        minecraft.getSoundManager().play(SimpleSoundInstance.forUI(
                SoundEvent.createVariableRangeEvent(InterfaceArt.id("fx.refine_" + kind)), pitch, 0.9F));
    }

    @Override
    protected boolean clicks(String id) {
        return !"refinar".equals(id) && !"falta".equals(id);        // o som é o martelo
    }

    // --- Desenho ---

    @Override
    protected void renderSheet(GuiGraphics g) {
        advance();
        int[] book = InterfaceLayout.ints("caderno.livro");
        InterfaceArt.blend();
        g.blit(InterfaceArt.id("textures/gui/livro_ferreiro.png"), book[0], book[1], 0, 0, book[2], book[3], book[2], book[3]);
        List<Integer> pieces = pieces();
        if (!pieces.contains(selected)) {
            selected = pieces.isEmpty() ? -1 : pieces.get(0);
            guarded = false;
        }
        ItemStack stack = selected < 0 ? ItemStack.EMPTY : shownAt(selected);
        bench(g, stack);
        belt(g, stack);
        shelf(g, pieces);
        if (stack.isEmpty()) {
            return;
        }
        ItemStack told = telling() ? work.before : stack;
        InterfaceArt.title(g, told.getHoverName(), middle(), InterfaceLayout.number("caderno.titulo_y"), InterfaceLayout.ints("caderno.direita")[2]);
        if (EquipmentState.of(told).broken()) {
            broken(g, told);
        } else {
            order(g, told);
        }
    }

    // --- A bigorna ---

    private void bench(GuiGraphics g, ItemStack stack) {
        int[] anvil = InterfaceLayout.ints("refino.bigorna"), at = InterfaceLayout.ints("refino.peca");
        InterfaceArt.sprite(g, "caderno/bigorna", anvil[0], anvil[1]);
        if (stack.isEmpty()) {
            InterfaceArt.symbol(g, "luta_golpe", at[0], at[1] + 18, InterfaceArt.GHOST);
            return;
        }
        float glow = fuse * 0.7F;                                         // o metal esquenta batendo e esfria depois
        float jolt = 0F;
        if (work != null) {
            long t = Util.getMillis() - work.start;
            if (work.hides()) {
                glow = Math.min(1F, work.struck / (float) STRIKES);
                float since = t - FIRST_STRIKE - (work.struck - 1) * (float) STRIKE_EVERY;
                jolt = work.struck > 0 ? Math.max(0F, 1F - since / 110F) : 0F;
            } else {
                boolean good = work.result.outcome() == Refining.Outcome.UP || work.result.outcome() == Refining.Outcome.MENDED;
                glow = Math.max(0F, 1F - work.since() / (good ? 1300F : 260F));
                jolt = Math.max(0F, 1F - work.since() / 140F);
                halo(g, at, work.result.outcome(), work.since());
            }
        }
        float x = at[0] + fuse * 3F * Mth.sin(Util.getMillis() / 17F), y = at[1] + jolt * 5F;
        float roll = Mth.sin(Util.getMillis() / 1500F) * 34F * sway * sway * (1F - fuse);
        RenderSystem.setShaderColor(1F + glow * 0.55F, 1F + glow * 0.18F, 1F - glow * 0.25F, 1F);
        if (EquipmentState.of(stack).broken()) {
            halves(g, stack, at);
        } else {
            ItemStage.draw(g, stack, x, y, at[2], at[3], roll, 0F);
        }
        RenderSystem.setShaderColor(1F, 1F, 1F, 1F);
        g.pose().pushPose();
        g.pose().translate(0, 0, 400);
        if (fuse > 0F) {                                          // a peça vai abrindo enquanto se segura
            InterfaceArt.blend();
            g.setColor(1F, 1F, 1F, fuse);
            InterfaceArt.sprite(g, "caderno/trinca", (int) x - 75, (int) y - 30);
            g.setColor(1F, 1F, 1F, 1F);
        }
        fragment(g, stack);
        hammer(g);
        for (Spark s : sparks) {
            int alpha = (int) (255 * Math.min(1F, s.life / s.full * 1.8F));
            g.fill((int) s.x, (int) s.y, (int) s.x + s.size, (int) s.y + s.size, alpha << 24 | s.color & 0xFFFFFF);
        }
        news(g, at);
        g.pose().popPose();
    }

    private static void halo(GuiGraphics g, int[] at, Refining.Outcome outcome, long since) {
        int color = switch (outcome) {
            case UP, MENDED -> STRAW;
            case SAVED -> BRONZE;
            case BROKE -> 0xFFB03A24;
            default -> 0;
        };
        float part = since / 700F;
        if (color == 0 || part >= 1F) {
            return;
        }
        float size = 176F * (0.55F + 0.75F * (float) Math.sqrt(part));
        g.pose().pushPose();
        g.pose().translate(at[0], at[1], 0);
        g.pose().scale(size / 176F, size / 176F, 1F);
        InterfaceArt.blend();
        g.setColor((color >> 16 & 255) / 255F, (color >> 8 & 255) / 255F, (color & 255) / 255F, 1F - part);
        InterfaceArt.sprite(g, "caderno/clarao", -88, -88);
        g.setColor(1F, 1F, 1F, 1F);
        g.pose().popPose();
    }

    /** A peça quebrada: o mesmo modelo desenhado duas vezes, cada metade cortada em dente de serra na tela. */
    private void halves(GuiGraphics g, ItemStack stack, int[] at) {
        ItemStack whole = stack.copy();
        whole.set(ModDataComponents.EQUIPMENT_STATE.get(), EquipmentState.of(stack).mended());
        boolean now = work != null && !work.hides() && work.result.outcome() == Refining.Outcome.BROKE;
        float apart = now ? Math.min(1F, work.since() / 240F) : 1F;
        apart = 1F - (1F - apart) * (1F - apart);
        float drawn = ItemStage.height(whole, at[2], at[3]);
        int step = 5, top = at[1] - (int) (drawn / 2) - 4, rows = (int) (drawn + 34) / step + 1;
        for (int row = 0; row < rows; row++) {
            int y = top + row * step;
            int cut = at[0] + 10 + (row % 2 == 0 ? 5 : -4) + (row % 3 == 0 ? 3 : 0);
            float open = apart;
            clipped(g, at[0] - at[2], y, cut - (at[0] - at[2]), step, () ->
                    ItemStage.draw(g, whole, at[0] - 8 * open, at[1] + 2 * open, at[2], at[3], 0F, 5F * open));
            clipped(g, cut + (int) (6 * open), y, at[2], step, () ->
                    ItemStage.draw(g, whole, at[0] + 14 * open, at[1] + 12 * open, at[2], at[3], 0F, -11F * open));
        }
    }

    private void hammer(GuiGraphics g) {
        if (work == null) {
            return;
        }
        long t = Util.getMillis() - work.start;
        float angle;
        float alpha = 1F;
        if (work.hides()) {
            float next = FIRST_STRIKE + work.struck * (float) STRIKE_EVERY - t;            // ms até a próxima
            float down = Mth.clamp(1F - next / 90F, 0F, 1F);
            float since = work.struck == 0 ? 999F : t - FIRST_STRIKE - (work.struck - 1) * (float) STRIKE_EVERY;
            float up = Mth.clamp(since / 170F, 0F, 1F);
            angle = Mth.lerp(down * down, Mth.lerp(up, 45F, RAISED), 45F);
            alpha = Math.min(1F, t / 120F);
        } else {
            angle = Mth.lerp(Mth.clamp(work.since() / 260F, 0F, 1F), 45F, RAISED);
            alpha = 1F - Mth.clamp(work.since() / 150F, 0F, 1F);
        }
        if (alpha <= 0.02F) {
            return;
        }
        int[] at = InterfaceLayout.ints("refino.martelo");         // o fim do cabo e o tamanho
        ItemStack hammer = new ItemStack(BuiltInRegistries.ITEM.get(InterfaceArt.id("smith_hammer")));
        g.pose().pushPose();
        g.pose().translate(at[0], at[1], 0);
        g.pose().mulPose(Axis.ZP.rotationDegrees(angle));
        float scale = at[2] / 32F;
        g.pose().scale(scale, scale, 1F);
        RenderSystem.setShaderColor(1F, 1F, 1F, alpha);
        InterfaceArt.icon(g, hammer, -3, -29, 32, false);
        g.flush();
        RenderSystem.setShaderColor(1F, 1F, 1F, 1F);
        g.pose().popPose();
    }

    /** O Fragmento encostado na peça, até virar pó no lugar dela. */
    private void fragment(GuiGraphics g, ItemStack stack) {
        boolean there = work != null && work.hides() ? work.guarded : work == null && guarded;
        RefineRules rules = RefineRules.of(stack);
        if (there && rules != null && rules.protection().isPresent()) {
            int[] at = InterfaceLayout.ints("refino.fragmento");
            InterfaceArt.icon(g, new ItemStack(BuiltInRegistries.ITEM.get(rules.protection().get().item())), at[0] - 16, at[1] - 16, 32, false);
        }
    }

    /** O nível novo salta da peça: para cima se pegou, para baixo se escorregou. O resto a própria peça conta. */
    private void news(GuiGraphics g, int[] at) {
        if (work == null || work.hides() || work.result.from() == work.result.to() || work.result.outcome() == Refining.Outcome.BROKE) {
            return;
        }
        boolean up = work.result.outcome() == Refining.Outcome.UP;
        float part = Math.min(1F, work.since() / 260F);
        int travel = (int) (26 * (1F - (1F - part) * (1F - part)));
        InterfaceArt.outlinedSign(g, "+" + work.result.to(), at[0], at[1] - 66 + (up ? 26 - travel : travel - 26), up ? InterfaceArt.GREEN : InterfaceArt.OCHRE,
                InterfaceArt.PAPER, 4, Align.CENTER);
    }

    // --- A correia ---

    private void belt(GuiGraphics g, ItemStack stack) {
        int[] at = InterfaceLayout.ints("refino.correia"), rivet = InterfaceLayout.ints("refino.rebite");
        InterfaceArt.sprite(g, "caderno/correia", at[0], at[1], at[2], at[3]);
        RefineRules rules = RefineRules.of(stack);
        if (rules == null) {
            return;
        }
        int steps = rules.steps().size(), y = at[1] + at[3] / 2 - 9;
        int pace = steps == 10 ? rivet[1] : (at[2] - 52) / Math.max(1, steps - 1);
        EquipmentState state = EquipmentState.of(stack);
        boolean news = work != null && !work.hides();
        for (int k = 0; k < steps; k++) {
            boolean in = k < state.refine();
            boolean fresh = news && work.result.outcome() == Refining.Outcome.UP && k == work.result.to() - 1 && work.since() < 900;
            int x = rivet[0] + k * pace - 9;
            RefineRules.Fail fail = rules.steps().get(k).fail();
            if (fail == RefineRules.Fail.DROP) {
                InterfaceArt.sprite(g, "caderno/trecho_desce", x - 9, at[1] + 3);
            } else if (fail == RefineRules.Fail.BREAK) {
                InterfaceArt.sprite(g, "caderno/trecho_quebra_" + k % 3, x - 9, at[1] + 3);
            }
            if (fresh || in) {
                InterfaceArt.sprite(g, "caderno/rebite" + (fresh ? "_quente" : ""), x, y);
            } else {
                InterfaceArt.sprite(g, fail == RefineRules.Fail.KEEP ? "caderno/rebite_furo" : fail == RefineRules.Fail.DROP ? "caderno/furo_desce" : "caderno/furo_quebra", x, y);
                if (k == state.refine() && !state.broken()) {
                    InterfaceArt.sprite(g, "caderno/rebite_proximo", x, y);
                }
            }
            if (hovers(x - 6, at[1], 30, at[3])) {
                setTip(Component.literal("+" + (k + 1) + "   " + percent(rules.steps().get(k).chance())));
            }
        }
        if (news && work.since() < 900) {                          // o que se perdeu salta da correia
            int from = work.result.from(), to = work.result.outcome() == Refining.Outcome.DROPPED ? from - 1
                    : work.result.outcome() == Refining.Outcome.BROKE ? 0 : from;
            float t = work.since() / 1000F;
            for (int k = to; k < from; k++) {
                float vx = (k * 53 % 7 - 3) * 14F;
                InterfaceArt.sprite(g, "caderno/rebite", (int) (rivet[0] + k * pace - 9 + vx * t), (int) (y - 120 * t + 520 * t * t));
            }
        }
    }

    // --- As peças ---

    private void shelf(GuiGraphics g, List<Integer> pieces) {
        int[] page = InterfaceLayout.ints("caderno.esquerda"), at = InterfaceLayout.ints("refino.lugares");
        int columns = InterfaceLayout.number("refino.colunas"), rows = InterfaceLayout.number("refino.linhas");
        int all = (pieces.size() + columns - 1) / columns;
        scroll = Mth.clamp(scroll, 0, Math.max(0, all - rows));
        for (int place = 0; place < columns * rows; place++) {
            int x = at[0] + place % columns * at[2], y = at[1] + place / columns * at[2];
            int i = place + scroll * columns;
            if (i >= pieces.size()) {
                InterfaceArt.sprite(g, "caderno/lugar", x, y, 40, 40);
                continue;
            }
            int slot = pieces.get(i);
            ItemStack stack = shownAt(slot);
            boolean over = busy() ? false : hot("peca_" + slot, x, y, 40, 40, () -> {
                selected = slot;
                guarded = false;
                work = null;
            });
            InterfaceArt.sprite(g, "caderno/lugar" + (slot == selected ? "_escolhido" : over ? "_mouse" : ""), x, y, 40, 40);
            InterfaceArt.item(g, stack, x, y, 40);
            if (over) {
                setTip(stack.getHoverName());
            }
        }
        scrollbar(g, page[0] + page[2] + 1, at[1], rows * at[2], scroll, all - rows, rows);
    }

    @Override
    protected boolean pageScrolled(int by) {
        scroll += by;
        return true;
    }

    // --- A página da direita ---

    private static int middle() {
        int[] page = InterfaceLayout.ints("caderno.direita");
        return page[0] + page[2] / 2;
    }

    private void order(GuiGraphics g, ItemStack stack) {
        RefineRules rules = RefineRules.of(stack);
        int level = EquipmentState.of(stack).refine(), middle = middle(), levelY = InterfaceLayout.number("refino.nivel_y");
        RefineRules.Step step = rules.next(level);
        if (step == null) {                                       // bateu tudo: só a peça e o que ela vale
            InterfaceArt.sign(g, "+" + level, middle, levelY, InterfaceArt.GREEN, 3, Align.CENTER);
            numbers(g, stack, rules, level, level, middle);
            return;
        }
        InterfaceArt.sign(g, "+" + level, middle - 24, levelY, InterfaceArt.INK_PALE, 3, Align.RIGHT);
        InterfaceArt.symbol(g, "miudo_direita", middle, levelY + 13, InterfaceArt.INK_SOFT);
        InterfaceArt.sign(g, "+" + (level + 1), middle + 24, levelY, InterfaceArt.GREEN, 3, Align.LEFT);
        numbers(g, stack, rules, level, level + 1, middle);

        Item guard = rules.protectionFor(level + 1);
        int guards = guard == null ? 0 : count(guard, rules);
        boolean shield = telling() ? work.guarded : guarded && guards > 0;
        if (!telling()) {
            guarded = shield;
        }
        int[] at = InterfaceLayout.ints("refino.custos"), size = InterfaceLayout.ints("refino.escudo");
        int x = middle - (at[2] * 2 + at[3] + (guard == null ? 0 : at[3] + size[0])) / 2;
        boolean ore = cost(g, new ItemStack(rules.oreItem()), step.ore(), count(rules.oreItem(), rules), x, at[1], at[2]);
        boolean paid = cost(g, ItemStack.EMPTY, step.coins(), coins(), x + at[2] + at[3], at[1], at[2]);
        if (guard != null) {
            shield(g, guard, guards, shield, x + (at[2] + at[3]) * 2, at[1] + (at[2] - size[1]) / 2, size);
        }

        ItemStack won = with(stack, EquipmentState.of(stack).withRefine(level + 1)), lost;
        String way;
        if (step.fail() == RefineRules.Fail.KEEP) {
            way = "fica";
            lost = stack;
        } else if (shield) {
            way = "segura";
            lost = stack;
        } else if (step.fail() == RefineRules.Fail.DROP) {
            way = "desce";
            lost = with(stack, EquipmentState.of(stack).withRefine(level - 1));
        } else {
            way = "quebra";
            lost = with(stack, EquipmentState.of(stack).shattered());
        }
        luck(g, step.chance(), won, lost, way);
        strike(g, stack, false, ore && paid, shield, way.equals("quebra") && step.chance() < 100);
    }

    /** A peça em pedaços: gasta outra igual e sai inteira. A mesma página, com a outra peça no lugar do minério. */
    private void broken(GuiGraphics g, ItemStack stack) {
        int[] at = InterfaceLayout.ints("refino.custos");
        int spare = telling() ? -1 : Refining.spare(player(), selected);
        boolean there = telling() || spare >= 0;
        ItemStack whole = with(stack, EquipmentState.of(stack).mended());
        cost(g, spare >= 0 ? player().getInventory().getItem(spare) : whole, 1, there ? 1 : 0, middle() - at[2] / 2, at[1], at[2]);
        luck(g, 100F, whole, stack, "quebra");
        strike(g, stack, true, there, false, false);
    }

    private static ItemStack with(ItemStack stack, EquipmentState state) {
        ItemStack out = stack.copy();
        out.set(ModDataComponents.EQUIPMENT_STATE.get(), state);
        return out;
    }

    /** Os números que o refino mexe, antes e depois. */
    private void numbers(GuiGraphics g, ItemStack stack, RefineRules rules, int from, int to, int middle) {
        EquipmentDefinition def = EquipmentDefinition.of(stack);
        ItemStack after = with(stack, EquipmentState.of(stack).withRefine(to));
        int y = InterfaceLayout.number("refino.numeros_y");
        for (String key : rules.stats()) {
            if (!def.stats().containsKey(key)) {
                continue;
            }
            String was = ItemCard.shown(key, Equipment.stat(stack, def, key)), now = ItemCard.shown(key, Equipment.stat(after, def, key));
            if (from == to) {
                InterfaceArt.symbol(g, symbol(key), middle - 24, y + 9, InterfaceArt.INK_SOFT);
                InterfaceArt.sign(g, now, middle - 4, y, InterfaceArt.INK, 2, Align.LEFT);
            } else {
                InterfaceArt.symbol(g, symbol(key), middle - 40 - InterfaceArt.signWidth(was) * 2, y + 9, InterfaceArt.INK_SOFT);
                InterfaceArt.sign(g, was, middle - 24, y, InterfaceArt.INK_PALE, 2, Align.RIGHT);
                InterfaceArt.symbol(g, "miudo_direita", middle, y + 9, InterfaceArt.INK_PALE);
                InterfaceArt.sign(g, now, middle + 24, y, InterfaceArt.GREEN, 2, Align.LEFT);
            }
            if (hovers(middle - 110, y - 2, 220, 22)) {
                setTip(Component.literal(ItemNote.statName(key)));
            }
            y += 24;
        }
    }

    private static String symbol(String stat) {
        return switch (stat) {
            case "magic_power" -> "fita_skills";
            case "block" -> "luta_guarda";
            case "defense" -> "lugar_peito";
            case "resistance" -> "lugar_amuleto";
            default -> "luta_golpe";
        };
    }

    /** Um lugar com o que se gasta e quanto há dele: "28/4". O que falta fica vermelho, e treme se o martelo for apertado assim mesmo. */
    private boolean cost(GuiGraphics g, ItemStack icon, int need, int have, int x, int y, int side) {
        boolean enough = have >= need;
        long since = Util.getMillis() - refused;
        if (!enough && since < 420) {
            x += (int) (5 * Mth.sin(since / 22F) * (1F - since / 420F));
        }
        InterfaceArt.sprite(g, enough ? "caderno/lugar" : "caderno/lugar_fechado", x, y, side, side);
        if (icon.isEmpty()) {
            CoinIcon.draw(g, x + (side - 24) / 2, y + (side - 24) / 2, 24);
        } else {
            InterfaceArt.item(g, icon, x, y, side);
            if (hovers(x, y, side, side)) {
                setTip(icon.getHoverName());
            }
        }
        InterfaceArt.sign(g, have + "/" + need, x + side / 2, y + side + 7, enough ? InterfaceArt.INK : InterfaceArt.RED, 1, Align.CENTER);
        return enough;
    }

    /** O encaixe do Fragmento: um escudo só tracejado, que vira bronze com a pedra dentro. Não é custo: é de quem joga pôr ou não. */
    private void shield(GuiGraphics g, Item guard, int have, boolean in, int x, int y, int[] size) {
        boolean over = have > 0 && !busy() && hot("guarda", x, y, size[0], size[1], () -> guarded = !guarded);
        InterfaceArt.sprite(g, in ? "caderno/escudo_cheio" : over ? "caderno/escudo_mouse" : "caderno/escudo", x, y);
        ItemStack icon = new ItemStack(guard);
        int ix = x + (size[0] - 32) / 2, iy = y + (size[1] - 32) / 2 - 3;
        faded(g, icon, ix, iy, in ? 1F : over ? 0.7F : 0.35F);     // fora do encaixe, só o vulto
        InterfaceArt.sign(g, String.valueOf(have), x + size[0] / 2, y + size[1] + 1, have > 0 ? InterfaceArt.INK : InterfaceArt.INK_PALE, 1, Align.CENTER);
        if (hovers(x, y, size[0], size[1])) {
            setTip(icon.getHoverName());
        }
    }

    private static void faded(GuiGraphics g, ItemStack icon, int x, int y, float alpha) {
        g.flush();
        RenderSystem.setShaderColor(1F, 1F, 1F, alpha);
        InterfaceArt.icon(g, icon, x, y, 32, false);
        g.flush();
        RenderSystem.setShaderColor(1F, 1F, 1F, 1F);
    }

    /** Apaga o que está embaixo para a cor da folha. */
    private static void veil(GuiGraphics g, int x, int y, int w, int h, int alpha) {
        g.pose().pushPose();
        g.pose().translate(0, 0, 250);
        g.fill(x, y, x + w, y + h, alpha << 24 | 0xE8DAB6);
        g.pose().popPose();
    }

    /** A faixa da sorte: o tamanho de cada lado é a chance dele, e em cima está a peça como ela sai dali. */
    private void luck(GuiGraphics g, float chance, ItemStack won, ItemStack lost, String way) {
        int[] at = InterfaceLayout.ints("refino.faixa"), card = InterfaceLayout.ints("refino.cartas");
        int cut = Math.round(at[2] * chance / 100F);
        InterfaceArt.sprite(g, "caderno/faixa_certa", at[0] + 3, at[1] + 3, Math.max(0, cut - (chance >= 100 ? 6 : 3)), at[3] - 6);
        if (chance < 100) {
            InterfaceArt.sprite(g, "caderno/faixa_" + way, at[0] + cut, at[1] + 3, at[2] - cut - 3, at[3] - 6);
        }
        InterfaceArt.sprite(g, "caderno/faixa_moldura", at[0], at[1], at[2], at[3]);
        boolean told = work != null && !work.hides() && telling();
        boolean good = told && (work.result.outcome() == Refining.Outcome.UP || work.result.outcome() == Refining.Outcome.MENDED);
        int half = card[1] / 2, last = at[0] + at[2] - half;
        int wonX = Mth.clamp(at[0] + cut / 2, at[0] + half, last);
        int lostX = Mth.clamp(at[0] + (cut + at[2]) / 2, Math.min(last, wonX + card[1] + 8), last);
        if (chance < 100) {
            wonX = Math.min(wonX, lostX - card[1] - 8);
            card(g, lost, way, lostX - half, card[0], card[1], told ? !good : null);
        }
        card(g, won, "certa", wonX - half, card[0], card[1], told ? good : null);
        InterfaceArt.sign(g, percent(chance), wonX, InterfaceLayout.number("refino.chance_y"), InterfaceArt.GREEN, 3, Align.CENTER);
        needle(g, at, cut, chance);
    }

    /** Uma saída da faixa. {@code came}: null antes de saber, senão se foi esta que saiu. */
    private void card(GuiGraphics g, ItemStack stack, String way, int x, int y, int side, @Nullable Boolean came) {
        if (Boolean.TRUE.equals(came)) {
            y -= (int) (8 * Math.min(1F, work.since() / 140F));
        }
        InterfaceArt.sprite(g, "caderno/carta_" + way, x, y, side, side);
        InterfaceArt.icon(g, stack, x + (side - 48) / 2, y + (side - 48) / 2, 48, false);
        EquipmentState state = EquipmentState.of(stack);
        g.pose().pushPose();
        g.pose().translate(0, 0, 200);
        int color = switch (way) {
            case "certa" -> InterfaceArt.GREEN;
            case "fica" -> InterfaceArt.INK_SOFT;
            default -> InterfaceArt.OCHRE;
        };
        if (!state.broken()) {
            InterfaceArt.outlinedSign(g, "+" + state.refine(), x - 5, y - 7, color, InterfaceArt.PAPER, 2, Align.LEFT);
        }
        if (way.equals("desce")) {
            InterfaceArt.symbol(g, "miudo_baixo", x + side - 13, y + side - 13, color);
        } else if (way.equals("segura")) {
            InterfaceArt.symbol(g, "luta_guarda", x + side - 15, y + side - 15, color);
        }
        g.pose().popPose();
        if (Boolean.FALSE.equals(came)) {
            veil(g, x, y, side, side, 0xA0);
        }
    }

    /** O ponteiro corre a faixa com as marteladas e para no sorteio que o servidor fez. */
    private void needle(GuiGraphics g, int[] at, int cut, float chance) {
        if (!telling()) {
            return;
        }
        float end = FIRST_STRIKE + (STRIKES - 1) * STRIKE_EVERY;
        float left = work.hides() ? Math.max(0F, 1F - (Util.getMillis() - work.start) / end) : 0F;
        float roll = work.result == null ? 0.5F : work.result.roll() / 100F;
        float run = (roll + 6F * left * left) % 2F;
        int x = at[0] + Math.round(at[2] * (run > 1F ? 2F - run : run));
        if (left == 0F && chance < 100) {                         // na divisa, o px arredondado não pode cair do lado errado
            x = roll * 100F < chance ? Math.min(x, at[0] + cut - 3) : Math.max(x, at[0] + cut + 3);
        }
        x = Mth.clamp(x, at[0] + 6, at[0] + at[2] - 7);
        g.pose().pushPose();
        g.pose().translate(0, 0, 300);
        InterfaceArt.sprite(g, "caderno/ponteiro", x - 7, at[1] - 10);
        g.pose().popPose();
    }

    /** O martelo. Com a peça em risco, um pavio em volta dele: tem de queimar inteiro. */
    private void strike(GuiGraphics g, ItemStack stack, boolean mend, boolean enough, boolean shield, boolean danger) {
        int[] at = InterfaceLayout.ints("refino.botao");
        boolean ready = enough && !busy();
        button(g, mend ? "consertar" : "refinar", at[0], at[1], at[2], at[3], null, null, false, ready, false, () -> {
            if (!danger) {
                send(stack, mend, shield);
            }
        });
        if (!enough && !busy()) {
            hot("falta", at[0], at[1], at[2], at[3], () -> refused = Util.getMillis());
        }
        faded(g, new ItemStack(BuiltInRegistries.ITEM.get(InterfaceArt.id("smith_hammer"))), at[0] + (at[2] - 32) / 2, at[1] + (at[3] - 32) / 2,
                ready ? 1F : 0.4F);
        if (!danger || !ready) {
            fuse = 0F;
        }
        if (!danger) {
            return;
        }
        int x = at[0] - 6, y = at[1] - 6, w = at[2] + 12, h = at[3] + 12;
        InterfaceArt.sprite(g, "caderno/pavio", x, y, w, h);
        if (fuse > 0F) {                                          // queima do pé para o alto, dos dois lados
            int lit = Math.round(h * fuse);
            clipped(g, x, y + h - lit, w, lit, () -> InterfaceArt.sprite(g, "caderno/pavio_aceso", x, y, w, h));
        }
        if (fuse >= 1F) {
            send(stack, false, false);
        }
    }

    private static String percent(float chance) {
        return (chance == Math.round(chance) ? String.valueOf(Math.round(chance)) : String.valueOf(chance)) + "%";
    }
}
