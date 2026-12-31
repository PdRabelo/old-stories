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
import net.minecraft.util.FormattedCharSequence;
import net.minecraft.util.Mth;
import net.minecraft.util.RandomSource;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.neoforged.neoforge.network.PacketDistributor;

/**
 * A bancada do ferreiro (docs/REFINO.md): à esquerda a peça em cima da bigorna, a correia com os dez rebites e as peças de quem joga; à
 * direita o que muda, o que gasta, a chance e o que a falha faz.
 *
 * <p>O servidor decide na hora em que o botão é apertado; a tela segura a notícia até a terceira martelada. Enquanto bate, mostra a peça e
 * as contas de antes ({@link Work}).
 */
public final class RefineScreen extends SheetScreen {
    private static final int FIRST_STRIKE = 220, STRIKE_EVERY = 380, STRIKES = 3;
    private static final int WORD_MS = 2400, READY_AFTER = 450, GIVE_UP = 5000;
    /** Quanto se segura o botão quando a falha quebra a peça e não há proteção. */
    private static final int HOLD_MS = 900;
    private static final int STRAW = 0xFFF4E2A0, BRONZE = 0xFFE0A860, STEEL = 0xFFD8DCE0;
    private static final int LINE = 15;
    /** O martelo erguido, em graus (45 = deitado na peça): mais que isso cobre o título. */
    private static final float RAISED = 27F;

    /** Uma batida em andamento: o que se vê é o de antes, até ela acabar. */
    private static final class Work {
        final ItemStack before;
        final int ore, guards, coins;
        final long start = Util.getMillis();
        int struck;
        @Nullable
        RefineResultPayload result;
        long shownAt;

        Work(ItemStack before, int ore, int guards, int coins) {
            this.before = before;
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
    private long heldSince;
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
        return work != null && (work.hides() || work.since() < READY_AFTER);
    }

    private int count(Item item, RefineRules rules) {
        if (work != null && work.hides()) {
            return item == rules.oreItem() ? work.ore : work.guards;
        }
        return MainInventory.count(player().getInventory(), item);
    }

    private int coins() {
        return work != null && work.hides() ? work.coins : ClientStatsCache.coins();
    }

    // --- Bater ---

    private void send(ItemStack stack, boolean mend, boolean protect) {
        RefineRules rules = RefineRules.of(stack);
        Item guard = rules.protection().map(p -> BuiltInRegistries.ITEM.get(p.item())).orElse(null);
        work = new Work(stack.copy(), MainInventory.count(player().getInventory(), rules.oreItem()),
                guard == null ? 0 : MainInventory.count(player().getInventory(), guard), ClientStatsCache.coins());
        heldSince = 0;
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
        sway = Mth.clamp(sway + (work != null && work.hides() ? -8F : 1.2F) * dt, 0F, 1F);
        if (work == null) {
            return;
        }
        if (!work.hides()) {
            if (work.since() > WORD_MS) {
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
        guarded = false;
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
            case BROKE -> burst(38, 240, STEEL, 0xFF6A6E78);
            case SAVED -> burst(34, 170, 0xFFB8B8B0, BRONZE);
            default -> burst(8, 90, 0xFF8A7C6C, 0xFF5C5048);
        }
    }

    private void burst(int count, float force, int one, int other) {
        int[] at = InterfaceLayout.ints("refino.peca");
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
        return !"refinar".equals(id);                             // o som dele é o martelo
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
            nothing(g);
        } else if (EquipmentState.of(stack).broken()) {
            broken(g, stack);
        } else {
            order(g, stack);
        }
    }

    // --- A bigorna ---

    private void bench(GuiGraphics g, ItemStack stack) {
        int[] page = InterfaceLayout.ints("caderno.esquerda");
        InterfaceArt.title(g, getTitle(), page[0] + page[2] / 2, InterfaceLayout.number("caderno.titulo_y"), page[2]);
        int[] anvil = InterfaceLayout.ints("refino.bigorna"), at = InterfaceLayout.ints("refino.peca");
        InterfaceArt.sprite(g, "caderno/bigorna", anvil[0], anvil[1]);
        if (stack.isEmpty()) {
            return;
        }
        float glow = 0F;                                          // o metal esquenta batendo e esfria depois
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
        float x = at[0], y = at[1] + jolt * 5F;
        float roll = Mth.sin(Util.getMillis() / 1500F) * 34F * sway * sway;
        RenderSystem.setShaderColor(1F + glow * 0.55F, 1F + glow * 0.18F, 1F - glow * 0.25F, 1F);
        if (EquipmentState.of(stack).broken()) {
            halves(g, stack, at);
        } else {
            ItemStage.draw(g, stack, x, y, at[2], at[3], roll, 0F);
        }
        RenderSystem.setShaderColor(1F, 1F, 1F, 1F);
        g.pose().pushPose();
        g.pose().translate(0, 0, 400);
        hammer(g);
        for (Spark s : sparks) {
            int alpha = (int) (255 * Math.min(1F, s.life / s.full * 1.8F));
            g.fill((int) s.x, (int) s.y, (int) s.x + s.size, (int) s.y + s.size, alpha << 24 | s.color & 0xFFFFFF);
        }
        word(g, at[0]);
        g.pose().popPose();
    }

    private static void halo(GuiGraphics g, int[] at, Refining.Outcome outcome, long since) {
        int color = switch (outcome) {
            case UP, MENDED -> STRAW;
            case SAVED -> BRONZE;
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

    private void word(GuiGraphics g, int cx) {
        if (work == null || work.hides()) {
            return;
        }
        Refining.Outcome outcome = work.result.outcome();
        String text = Component.translatable("screen.oldstories.refine.result." + outcome.name().toLowerCase(java.util.Locale.ROOT)).getString();
        int color = switch (outcome) {
            case UP, MENDED -> InterfaceArt.GREEN;
            case KEPT -> InterfaceArt.INK_SOFT;
            case DROPPED, SAVED -> InterfaceArt.OCHRE;
            case BROKE -> InterfaceArt.RED;
        };
        if (outcome == Refining.Outcome.UP) {
            text = "+" + work.result.to() + "  " + text;
        }
        long since = work.since();
        int rise = (int) (6 * Math.max(0F, 1F - since / 160F));
        InterfaceArt.outlinedSign(g, text, cx, InterfaceLayout.number("refino.palavra_y") + rise, color, InterfaceArt.PAPER, 2, Align.CENTER);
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
            InterfaceArt.sprite(g, "caderno/rebite" + (fresh ? "_quente" : in ? "" : k == state.refine() && !state.broken() ? "_proximo" : "_furo"), x, y);
            if (hovers(x - 6, at[1], 30, at[3])) {
                RefineRules.Step step = rules.steps().get(k);
                setTip(Component.translatable("screen.oldstories.refine.step", k + 1, percent(step.chance()), gain(rules, k + 1)));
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
        sections(g, rules, rivet[0], pace, InterfaceLayout.number("refino.trechos_y"));
    }

    /** O que a falha faz em cada trecho da correia. */
    private void sections(GuiGraphics g, RefineRules rules, int x, int pace, int y) {
        int start = 0;
        for (int k = 1; k <= rules.steps().size(); k++) {
            RefineRules.Fail fail = rules.steps().get(start).fail();
            if (k == rules.steps().size() || rules.steps().get(k).fail() != fail) {
                InterfaceArt.text(g, Component.translatable("screen.oldstories.refine.section." + fail.getSerializedName()),
                        x + (start + k - 1) * pace / 2, y, tone(fail), Align.CENTER);
                start = k;
            }
        }
    }

    private static int tone(RefineRules.Fail fail) {
        return switch (fail) {
            case KEEP -> InterfaceArt.INK_SOFT;
            case DROP -> InterfaceArt.OCHRE;
            case BREAK -> InterfaceArt.RED;
        };
    }

    // --- As peças ---

    private void shelf(GuiGraphics g, List<Integer> pieces) {
        int[] page = InterfaceLayout.ints("caderno.esquerda"), at = InterfaceLayout.ints("refino.lugares");
        int columns = InterfaceLayout.number("refino.colunas"), rows = InterfaceLayout.number("refino.linhas");
        InterfaceArt.rule(g, page[0], page[0] + page[2], InterfaceLayout.number("refino.pecas_y"),
                Component.translatable("screen.oldstories.refine.pieces").getString());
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

    private void nothing(GuiGraphics g) {
        int[] page = InterfaceLayout.ints("caderno.direita");
        paragraph(g, Component.translatable("screen.oldstories.refine.empty"), page[0] + 60, page[1] + 170, page[2] - 120, InterfaceArt.INK_SOFT);
    }

    private void order(GuiGraphics g, ItemStack stack) {
        int[] page = InterfaceLayout.ints("caderno.direita");
        int left = page[0], right = page[0] + page[2], middle = left + page[2] / 2;
        RefineRules rules = RefineRules.of(stack);
        int level = EquipmentState.of(stack).refine();
        RefineRules.Step step = rules.next(level);
        InterfaceArt.title(g, stack.getHoverName(), middle, InterfaceLayout.number("caderno.titulo_y"), page[2]);
        int levelY = InterfaceLayout.number("refino.nivel_y");
        if (step == null) {
            InterfaceArt.sign(g, "+" + level, middle, levelY, InterfaceArt.GREEN, 2, Align.CENTER);
            numbers(g, stack, rules, level, level, left, right);
            paragraph(g, Component.translatable("screen.oldstories.refine.max"), left + 40, InterfaceLayout.number("refino.gasta_y") + 40, page[2] - 80,
                    InterfaceArt.INK_SOFT);
            return;
        }
        InterfaceArt.sign(g, "+" + level, middle - 18, levelY, InterfaceArt.INK_PALE, 2, Align.RIGHT);
        InterfaceArt.symbol(g, "miudo_direita", middle, levelY + 9, InterfaceArt.INK_SOFT);
        InterfaceArt.sign(g, "+" + (level + 1), middle + 18, levelY, InterfaceArt.INK, 2, Align.LEFT);
        numbers(g, stack, rules, level, level + 1, left, right);

        InterfaceArt.rule(g, left, right, InterfaceLayout.number("refino.gasta_y"), Component.translatable("screen.oldstories.refine.cost").getString());
        int y = InterfaceLayout.number("refino.custo_y");
        boolean ore = cost(g, new ItemStack(rules.oreItem()), rules.oreItem().getDescription(), step.ore(), count(rules.oreItem(), rules), left, right, y);
        boolean paid = cost(g, ItemStack.EMPTY, Component.translatable("screen.oldstories.refine.coins"), step.coins(), coins(), left, right, y + 36);

        Item guard = rules.protectionFor(level + 1);
        boolean held = guard == null || count(guard, rules) > 0;
        guarded &= guard != null && held;
        guard(g, rules, guard, held, left, right);

        InterfaceArt.rule(g, left, right, InterfaceLayout.number("refino.regua_y"), null);
        int[] chance = InterfaceLayout.ints("refino.chance"), fail = InterfaceLayout.ints("refino.falha");
        InterfaceArt.sign(g, percent(step.chance()), chance[0], chance[1], step.chance() >= 80 ? InterfaceArt.GREEN
                : step.chance() >= 50 ? InterfaceArt.OCHRE : InterfaceArt.RED, 3, Align.LEFT);
        InterfaceArt.text(g, Component.translatable("screen.oldstories.refine.chance"), chance[0], chance[1] + 36, InterfaceArt.INK_SOFT);
        String way = step.chance() >= 100 ? "sure" : guarded ? "guarded" : step.fail().getSerializedName();
        paragraph(g, Component.translatable("screen.oldstories.refine.fail." + way, level - 1), fail[0], fail[1] + 2, fail[2],
                guarded || step.chance() >= 100 ? InterfaceArt.INK_SOFT : tone(step.fail()));

        boolean ready = ore && paid && !busy();
        boolean danger = step.fail() == RefineRules.Fail.BREAK && !guarded && step.chance() < 100;
        int[] at = InterfaceLayout.ints("refino.botao");
        button(g, "refinar", at, Component.translatable("screen.oldstories.refine." + (danger ? "hold" : "go")), false, ready, () -> {
            if (danger) {
                heldSince = Util.getMillis();
            } else {
                send(stack, false, guarded);
            }
        });
        if (!holding("refinar") || !ready) {
            heldSince = 0;
        }
        if (heldSince > 0) {
            float part = Math.min(1F, (Util.getMillis() - heldSince) / (float) HOLD_MS);
            InterfaceArt.sprite(g, "caderno/medidor", at[0], at[1] - 13, at[2], 9);
            InterfaceArt.sprite(g, "caderno/medidor_cheio", at[0] + 2, at[1] - 11, (int) ((at[2] - 4) * part), 5);
            if (part >= 1F) {
                send(stack, false, false);
            }
        }
        if (!busy() && !(ore && paid)) {
            int[] why = InterfaceLayout.ints("refino.porque");
            InterfaceArt.text(g, Component.translatable("screen.oldstories.refine.missing." + (ore ? "coins" : "ore"), rules.oreItem().getDescription()),
                    why[0], why[1], InterfaceArt.RED);
        }
    }

    /** Os números que o refino mexe, antes e depois. */
    private void numbers(GuiGraphics g, ItemStack stack, RefineRules rules, int from, int to, int left, int right) {
        InterfaceArt.rule(g, left, right, InterfaceLayout.number("refino.muda_y"),
                Component.translatable("screen.oldstories.refine." + (from == to ? "numbers" : "changes")).getString());
        EquipmentDefinition def = EquipmentDefinition.of(stack);
        ItemStack after = stack.copy();
        after.set(ModDataComponents.EQUIPMENT_STATE.get(), EquipmentState.of(stack).withRefine(to));
        int y = InterfaceLayout.number("refino.numeros_y");
        for (String key : rules.stats()) {
            if (!def.stats().containsKey(key)) {
                continue;
            }
            InterfaceArt.text(g, Component.literal(ItemNote.statName(key)), left + 8, y, InterfaceArt.INK);
            InterfaceArt.sign(g, ItemCard.shown(key, Equipment.stat(after, def, key)), right - 8, y, InterfaceArt.GREEN, 1, Align.RIGHT);
            if (from != to) {
                InterfaceArt.symbol(g, "miudo_direita", right - 66, y + 4, InterfaceArt.INK_PALE);
                InterfaceArt.sign(g, ItemCard.shown(key, Equipment.stat(stack, def, key)), right - 80, y, InterfaceArt.INK_SOFT, 1, Align.RIGHT);
            }
            y += 18;
        }
    }

    /** Uma linha da conta: o desenho, o nome, quanto pede e quanto há. Devolve se dá. */
    private boolean cost(GuiGraphics g, ItemStack icon, Component name, int need, int have, int left, int right, int y) {
        if (icon.isEmpty()) {
            CoinIcon.draw(g, left + 12, y + 8, 16);
        } else {
            InterfaceArt.icon(g, icon, left + 4, y, 32, false);
        }
        InterfaceArt.sign(g, String.valueOf(need), left + 44, y + 12, have >= need ? InterfaceArt.INK : InterfaceArt.RED, 1, Align.LEFT);
        InterfaceArt.text(g, name, left + 52 + InterfaceArt.signWidth(String.valueOf(need)), y + 12, InterfaceArt.INK);
        InterfaceArt.text(g, Component.translatable("screen.oldstories.refine.have", have), right - 8, y + 12,
                have >= need ? InterfaceArt.INK_SOFT : InterfaceArt.RED, Align.RIGHT);
        return have >= need;
    }

    private void guard(GuiGraphics g, RefineRules rules, @Nullable Item guard, boolean held, int left, int right) {
        RefineRules.Protection protection = rules.protection().orElse(null);
        if (protection == null) {
            return;
        }
        InterfaceArt.rule(g, left, right, InterfaceLayout.number("refino.protecao_y"),
                Component.translatable("screen.oldstories.refine.guard").getString());
        int y = InterfaceLayout.number("refino.guarda_y");
        Item item = BuiltInRegistries.ITEM.get(protection.item());
        if (guard == null) {
            paragraph(g, Component.translatable("screen.oldstories.refine.guard.later", item.getDescription(), protection.from()), left + 8, y + 6,
                    right - left - 16, InterfaceArt.INK_PALE);
            return;
        }
        if (held && !busy() && hot("guarda", left, y, right - left, 34, () -> guarded = !guarded)) {
            InterfaceArt.sprite(g, "caderno/realce", left, y, right - left, 34);
        }
        InterfaceArt.icon(g, new ItemStack(item), left + 4, y + 1, 32, false);
        InterfaceArt.sprite(g, guarded ? "caderno/caixa_marcada" : "caderno/caixa", left + 44, y + 11);
        InterfaceArt.text(g, item.getDescription(), left + 64, y + 13, held ? InterfaceArt.INK : InterfaceArt.INK_PALE);
        InterfaceArt.text(g, Component.translatable("screen.oldstories.refine.have", count(item, rules)), right - 8, y + 13,
                held ? InterfaceArt.INK_SOFT : InterfaceArt.INK_PALE, Align.RIGHT);
    }

    private void broken(GuiGraphics g, ItemStack stack) {
        int[] page = InterfaceLayout.ints("caderno.direita");
        int left = page[0], right = page[0] + page[2], middle = left + page[2] / 2;
        InterfaceArt.title(g, stack.getHoverName(), middle, InterfaceLayout.number("caderno.titulo_y"), page[2]);
        InterfaceArt.sign(g, Component.translatable("screen.oldstories.refine.broken").getString(), middle, InterfaceLayout.number("refino.nivel_y"),
                InterfaceArt.RED, 2, Align.CENTER);
        paragraph(g, Component.translatable("screen.oldstories.refine.broken.about"), left + 20, InterfaceLayout.number("refino.muda_y") + 6, page[2] - 40,
                InterfaceArt.INK_SOFT);
        InterfaceArt.rule(g, left, right, InterfaceLayout.number("refino.gasta_y"), Component.translatable("screen.oldstories.refine.cost").getString());
        int spare = Refining.spare(player(), selected);
        int y = InterfaceLayout.number("refino.custo_y") + 6;
        if (spare >= 0) {
            ItemStack other = player().getInventory().getItem(spare);
            int refine = EquipmentState.of(other).refine();
            InterfaceArt.sprite(g, "caderno/lugar", left + 8, y, 40, 40);
            InterfaceArt.item(g, other, left + 8, y, 40);
            InterfaceArt.text(g, Component.literal(refine > 0 ? "+" + refine + " " : "").append(other.getHoverName()), left + 60, y + 8, InterfaceArt.INK);
            InterfaceArt.text(g, Component.translatable("screen.oldstories.refine.broken.spare"), left + 60, y + 24, InterfaceArt.INK_SOFT);
        } else {
            paragraph(g, Component.translatable("screen.oldstories.refine.broken.none"), left + 20, y + 8, page[2] - 40, InterfaceArt.RED);
        }
        button(g, "consertar", InterfaceLayout.ints("refino.botao"), Component.translatable("screen.oldstories.refine.mend"), false,
                spare >= 0 && !busy(), () -> send(stack, true, false));
    }

    private void paragraph(GuiGraphics g, Component text, int x, int y, int room, int color) {
        for (FormattedCharSequence line : font.split(InterfaceArt.body(text), room)) {
            InterfaceArt.sequence(g, line, x, y, color);
            y += LINE;
        }
    }

    private static String percent(float chance) {
        return (chance == Math.round(chance) ? String.valueOf(Math.round(chance)) : String.valueOf(chance)) + "%";
    }

    private static String gain(RefineRules rules, int level) {
        return "+" + Math.round((rules.growth(level) - 1F) * 100F) + "%";
    }
}
