package com.oldstories.client.screen;

import java.util.ArrayList;
import java.util.Iterator;
import java.util.List;

import javax.annotation.Nullable;

import com.mojang.blaze3d.platform.InputConstants;
import com.mojang.blaze3d.systems.RenderSystem;
import com.mojang.math.Axis;
import com.oldstories.block.AnvilBlockEntity;
import com.oldstories.client.ClientProfessions;
import com.oldstories.client.ClientStatsCache;
import com.oldstories.client.CoinIcon;
import com.oldstories.client.ItemCard;
import com.oldstories.client.hud.SmithingHud;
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
import com.oldstories.network.AnvilBenchPayload;
import com.oldstories.network.OpenRefinePayload;
import com.oldstories.network.RefineActionPayload;
import com.oldstories.network.RefineResultPayload;
import com.oldstories.network.StrikePayload;
import com.oldstories.network.SyncProfessionsPayload;
import com.oldstories.player.MainInventory;
import com.oldstories.player.Places;
import com.oldstories.registry.ModDataComponents;

import net.minecraft.Util;
import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.client.player.LocalPlayer;
import net.minecraft.client.resources.sounds.SimpleSoundInstance;
import net.minecraft.core.BlockPos;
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
 *
 * <p><b>Na bigorna da oficina</b> ({@code anvil}) quem bate é o jogador: o corisco faísca em três pontos da peça e um anel se fecha em cada um. Cada
 * batida certa empurra o verde da faixa para dentro do tracejado, que é até onde o nível de ferraria dele alcança; depois da terceira o
 * ponteiro corre. Não há moedas, os rebites que ele não alcança ficam na sombra, e o nível que falta aparece em cima do martelo.
 */
public final class RefineScreen extends SheetScreen {
    private static final int FIRST_STRIKE = 220, STRIKE_EVERY = 380, STRIKES = 3;
    private static final int NEWS_MS = 2400, VERDICT_MS = 1000, GIVE_UP = 5000;
    /** Quanto o pavio leva para queimar, quando a falha quebra a peça e não há proteção. */
    private static final int HOLD_MS = 900;
    private static final int STRAW = 0xFFF4E2A0, BRONZE = 0xFFE0A860, STEEL = 0xFFD8DCE0;
    /** Na bigorna, quanto o ponteiro corre depois da última batida. */
    private static final int SETTLE_MS = 900, MARK_MS = 420;
    private static final int NONE = -1, MISSED = 3;
    private static final float[] SCORES = {1F, 0.75F, 0.35F, 0F};
    private static final int CORISCO = 0xFFBFE6FF, CORISCO_DEEP = 0xFF5B93C8;
    /** O martelo erguido, em graus (45 = deitado na peça). */
    private static final float RAISED = 14F;

    /** Uma batida em andamento: o que se vê é o de antes, até ela acabar. */
    private static final class Work {
        final ItemStack before;
        final int ore, guards, coins;
        final boolean guarded;
        final long start = Util.getMillis();
        int struck;
        /** Na bigorna: as batidas do jogador, com a nota de cada uma (-1 = ainda não) e quando veio. Null com o NPC. */
        @Nullable
        final Beats beats;
        @Nullable
        RefineResultPayload result;
        long shownAt;

        Work(ItemStack before, boolean guarded, int ore, int guards, int coins, @Nullable Beats beats) {
            this.beats = beats;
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

    /** As três batidas: o ritmo, onde cada ponto está na peça e o que já se acertou. */
    private static final class Beats {
        final RefineRules.Smith smith;
        final float reach, widen;
        final int[] marks = {-1, -1, -1}, x = new int[3], y = new int[3];
        final long[] at = new long[3];

        Beats(RefineRules.Smith smith, float reach, float widen, RandomSource random) {
            this.smith = smith;
            this.reach = reach;
            this.widen = widen;
            int[] spread = InterfaceLayout.ints("refino.pontos");
            int first = random.nextInt(3), way = random.nextBoolean() ? 1 : 2;
            for (int i = 0; i < 3; i++) {
                x[i] = ((first + i * way) % 3 - 1) * spread[0] + random.nextInt(13) - 6;
                y[i] = random.nextInt(spread[1] * 2 + 1) - spread[1];
            }
        }

        int struck() {
            int count = 0;
            for (int mark : marks) {
                count += mark < 0 ? 0 : 1;
            }
            return count;
        }

        boolean done() {
            return struck() == marks.length;
        }

        long last() {
            return Math.max(at[0], Math.max(at[1], at[2]));
        }

        /** Os pontos já somados à chance, a última batida entrando aos poucos. */
        float gained() {
            float sum = 0F;
            for (int i = 0; i < marks.length; i++) {
                if (marks[i] >= 0) {
                    float in = Math.min(1F, (Util.getMillis() - at[i]) / 260F);
                    sum += SCORES[marks[i]] * (1F - (1F - in) * (1F - in));
                }
            }
            return reach * sum / marks.length;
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
    /** A bigorna da oficina em que o jogador refina, ou null com o NPC. */
    @Nullable
    private final BlockPos anvil;
    private final float widen;
    private int selected = NONE;
    private int scroll;
    private boolean guarded;
    /** Quanto o pavio já queimou, de 0 a 1. Solto, apaga e volta. */
    private float fuse;
    /** O último clique no martelo sem ter com que pagar: o que falta treme. */
    private long refused;
    @Nullable
    private Work work;
    private long lastFrame = Util.getMillis();
    /** O martelo vai até o ponto que ele vai bater: quanto falta do meio da peça. */
    private float hammerX, hammerY;
    /** 0 = parada para apanhar, 1 = balançando à vista. */
    private float sway = 1F;

    public RefineScreen(OpenRefinePayload open) {
        super(Component.translatable("screen.oldstories.refine.title"), frame());
        anvil = open.anvil().orElse(null);
        widen = open.widen();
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
        if (anvil != null) {
            out.add(Refining.ANVIL);
        }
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
        return work != null && work.hides() && slot == selected ? work.before : itemAt(slot);
    }

    private ItemStack itemAt(int slot) {
        if (slot == Refining.ANVIL) {
            return anvil != null && minecraft.level.getBlockEntity(anvil) instanceof AnvilBlockEntity block ? block.piece() : ItemStack.EMPTY;
        }
        return slot < 0 ? ItemStack.EMPTY : player().getInventory().getItem(slot);
    }

    /** O degrau do jogador na Têmpera de Corisco, ou null: com o NPC, ou abaixo do primeiro nível. */
    @Nullable
    private RefineRules.Rank rank(RefineRules rules) {
        SyncProfessionsPayload.Entry craft = ClientProfessions.slot(false);
        return anvil == null || craft == null ? null : rules.smith().map(smith -> smith.rank(craft.level())).orElse(null);
    }

    /** O nível de ferraria que falta para levar a peça a +{@code target}, ou 0 se não falta nada. */
    private int missing(RefineRules rules, int target) {
        RefineRules.Rank rank = rank(rules);
        return anvil == null || rank != null && rank.to() >= target ? 0 : rules.smith().map(smith -> smith.levelFor(target)).orElse(0);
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
                guard == null ? 0 : MainInventory.count(player().getInventory(), guard), ClientStatsCache.coins(),
                anvil == null || mend ? null : new Beats(rules.smith().orElseThrow(), rank(rules).bonus(), widen, random));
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
        if (work.beats != null) {
            beat(work.beats, t);
            follow(work.beats, now, dt);
            if (work.beats.done() && now - work.beats.last() >= SETTLE_MS && work.result != null) {
                reveal(work.result);
            } else if (work.beats.done() && now - work.beats.last() > GIVE_UP) {
                work = null;
            }
            return;
        }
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

    /** Depois da batida o martelo ainda fica um instante onde bateu. */
    private void follow(Beats beats, long now, float dt) {
        int next = beats.struck();
        if (next > 0 && (next == beats.marks.length || now - beats.last() < 110 && beats.marks[next - 1] != MISSED)) {
            next--;
        }
        float part = work.struck == 0 && next == 0 ? 1F : 1F - (float) Math.exp(-14F * dt);
        hammerX += (beats.x[next] - hammerX) * part;
        hammerY += (beats.y[next] - hammerY) * part;
    }

    /** O ponto que passou sem batida apaga. */
    private void beat(Beats beats, long t) {
        for (int i = 0; i < beats.marks.length; i++) {
            if (beats.marks[i] < 0 && t > beats.smith.beat(i) + beats.smith.badMs() * beats.widen) {
                mark(beats, i, MISSED);
            }
        }
    }

    /** A martelada do jogador: vale para o ponto mais perto do tempo dela; longe de todos, só bate na peça. */
    private void swing(Beats beats) {
        long t = Util.getMillis() - work.start;
        int best = -1;
        float off = beats.smith.badMs() * beats.widen;
        for (int i = 0; i < beats.marks.length; i++) {
            if (beats.marks[i] < 0 && Math.abs(t - beats.smith.beat(i)) <= off) {
                best = i;
                off = Math.abs(t - beats.smith.beat(i));
            }
        }
        if (best < 0) {
            return;
        }
        mark(beats, best, off <= beats.smith.perfectMs() * beats.widen ? 0 : off <= beats.smith.goodMs() * beats.widen ? 1 : 2);
    }

    /** O laboratório bate por quem joga: quantos ms antes (negativo) ou depois do tempo certo de cada ponto; acima da janela, deixa passar. */
    public void strikeForLab(int[] off) {
        if (work == null || work.beats == null || !work.hides()) {
            return;
        }
        long t = Util.getMillis() - work.start;
        for (int i = 0; i < off.length; i++) {
            if (work.beats.marks[i] < 0 && Math.abs(off[i]) < work.beats.smith.badMs() && t >= work.beats.smith.beat(i) + off[i]) {
                swing(work.beats);
            }
        }
    }

    private void mark(Beats beats, int i, int judgment) {
        beats.marks[i] = judgment;
        beats.at[i] = Util.getMillis();
        PacketDistributor.sendToServer(new StrikePayload(i, judgment));
        if (judgment == MISSED) {
            return;
        }
        work.struck++;
        hit("strike", judgment == 0 ? 1.16F : judgment == 1 ? 1F : 0.82F);
        int[] at = InterfaceLayout.ints("refino.peca");
        spray(at[0] + beats.x[i], at[1] + beats.y[i], judgment == 0 ? 34 : judgment == 1 ? 18 : 6, judgment == 0 ? 250 : 150, CORISCO,
                judgment == 2 ? BRONZE : 0xFFFFFFFF);
    }

    @Override
    public boolean mouseClicked(double x, double y, int button) {
        if (work != null && work.beats != null && work.hides()) {
            swing(work.beats);
            return true;
        }
        return super.mouseClicked(x, y, button);
    }

    @Override
    public boolean keyPressed(int key, int scan, int modifiers) {
        if (work != null && work.beats != null && work.hides() && key == InputConstants.KEY_SPACE) {
            swing(work.beats);
            return true;
        }
        return super.keyPressed(key, scan, modifiers);
    }

    /** Fechou no meio: o que faltava bater conta como errado, e a arma dele sai da bigorna. */
    @Override
    public void removed() {
        super.removed();
        if (anvil == null) {
            return;
        }
        if (work != null && work.beats != null) {
            for (int i = 0; i < work.beats.marks.length; i++) {
                if (work.beats.marks[i] < 0) {
                    work.beats.marks[i] = MISSED;
                    PacketDistributor.sendToServer(new StrikePayload(i, MISSED));
                }
            }
        }
        PacketDistributor.sendToServer(new AnvilBenchPayload(AnvilBenchPayload.CLOSED));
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
        spray(at[0], at[1], count, force, one, other);
    }

    private void spray(int x, int y, int count, float force, int one, int other) {
        for (int i = 0; i < count; i++) {
            float angle = (float) (-Math.PI * (0.08F + 0.84F * random.nextFloat()));
            float speed = force * (0.35F + random.nextFloat());
            sparks.add(new Spark(x + random.nextInt(21) - 10, y + random.nextInt(9) - 4, Mth.cos(angle) * speed, Mth.sin(angle) * speed,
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
            selected = anvil != null || pieces.isEmpty() ? NONE : pieces.get(0);
            if (anvil != null && pieces.contains(Refining.ANVIL)) {
                selected = Refining.ANVIL;
            }
            guarded = false;
        }
        ItemStack stack = shownAt(selected);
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
                float since = work.beats != null ? Util.getMillis() - work.beats.last() : t - FIRST_STRIKE - (work.struck - 1) * (float) STRIKE_EVERY;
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
        points(g, at);
        hammer(g);
        for (Spark s : sparks) {
            int alpha = (int) (255 * Math.min(1F, s.life / s.full * 1.8F));
            g.fill((int) s.x, (int) s.y, (int) s.x + s.size, (int) s.y + s.size, alpha << 24 | s.color & 0xFFFFFF);
        }
        news(g, at);
        g.pose().popPose();
    }

    /** O corisco faísca no ponto, o anel se fecha nele; a nota é o tamanho e a cor do clarão. */
    private void points(GuiGraphics g, int[] at) {
        if (work == null || work.beats == null || !work.hides()) {
            return;
        }
        Beats beats = work.beats;
        long now = Util.getMillis(), t = now - work.start;
        for (int i = 0; i < beats.marks.length; i++) {
            int x = at[0] + beats.x[i], y = at[1] + beats.y[i];
            if (beats.marks[i] < 0) {
                float left = (beats.smith.beat(i) - t) / (float) beats.smith.ringMs();
                if (left > 1F) {
                    continue;
                }
                float born = Math.min(1F, (1F - left) * 5F);
                float open = 12 + 44 * Math.max(0F, left);
                SmithingHud.ring(g, x, y, 12, CORISCO_DEEP);
                SmithingHud.ring(g, x, y, open + 1.5F, (int) (200 * born) << 24 | CORISCO_DEEP & 0xFFFFFF);
                SmithingHud.ring(g, x, y, open, (int) (255 * born) << 24 | 0xFFFFFF);
                bolt(g, x, y, Math.round(30 * born), now / 60 + i * 31L);
                continue;
            }
            float age = (now - beats.at[i]) / (float) MARK_MS;
            if (age >= 1F) {
                continue;
            }
            int alpha = Math.max(8, Math.round(255 * (1F - age))) << 24, mark = beats.marks[i];
            if (mark == MISSED) {
                SmithingHud.ring(g, x, y, 11 * (1F - age), alpha | 0x8A7C6C);
                continue;
            }
            int color = alpha | (mark == 0 ? InterfaceArt.GOLD : mark == 1 ? CORISCO : 0xE0A050) & 0xFFFFFF;
            SmithingHud.ring(g, x, y, 12 + (mark == 0 ? 46 : mark == 1 ? 28 : 10) * age, color);
            if (mark == 0) {
                SmithingHud.ring(g, x, y, 12 + 28 * age, color);
                SmithingHud.rays(g, x, y, 16 + 46 * age, 12F * (1F - age), color);
            }
        }
    }

    /** O corisco preso no metal: riscos quebrados que mudam de forma a toda hora, e o miolo aceso. */
    private static void bolt(GuiGraphics g, int x, int y, int size, long seed) {
        if (size < 4) {
            return;
        }
        RandomSource shape = RandomSource.create(seed * 7919L);
        g.drawManaged(() -> {
            for (int arm = 0; arm < 4; arm++) {
                double way = Math.PI * 2 * arm / 4 + shape.nextFloat() * 1.4;
                int px = x, py = y, reach = size / 2 + shape.nextInt(size / 2);
                for (int k = 1; k <= 3; k++) {
                    double turn = way + (shape.nextFloat() - 0.5) * 1.9;
                    int nx = px + (int) Math.round(Math.cos(turn) * reach / 2.6), ny = py + (int) Math.round(Math.sin(turn) * reach / 2.6);
                    for (int d = -1; d <= 2; d++) {
                        InterfaceArt.line(g, px + d, py - 1, nx + d, ny - 1, CORISCO_DEEP);
                        InterfaceArt.line(g, px + d, py + 2, nx + d, ny + 2, CORISCO_DEEP);
                    }
                    InterfaceArt.line(g, px, py, nx, ny, k < 3 ? 0xFFFFFFFF : CORISCO);
                    InterfaceArt.line(g, px + 1, py + 1, nx + 1, ny + 1, k < 3 ? 0xFFFFFFFF : CORISCO);
                    px = nx;
                    py = ny;
                }
            }
            g.fill(x - 2, y - 2, x + 4, y + 4, 0xFFFFFFFF);
        });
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
        if (work.beats != null && work.hides()) {                 // erguido à espera do clique; desce na hora dele
            float since = work.struck == 0 ? 999F : Util.getMillis() - work.beats.last();
            angle = Mth.lerp(Mth.clamp((since - 50F) / 170F, 0F, 1F), 45F, RAISED);
            alpha = Math.min(1F, t / 120F) * (work.beats.done() ? 1F - Mth.clamp((since - 220F) / 160F, 0F, 1F) : 1F);
        } else if (work.hides()) {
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
        g.pose().translate(at[0] + (work.beats == null ? 0F : hammerX), at[1] + (work.beats == null ? 0F : hammerY), 0);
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
        EquipmentState state = EquipmentState.of(stack);
        RefineRules.Rank rank = rank(rules);
        int reach = anvil == null ? steps : Math.max(state.refine(), rank == null ? 0 : rank.to());
        int pace = steps == 10 ? rivet[1] : (at[2] - 52) / Math.max(1, steps - 1);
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
        if (reach < steps) {                                       // até onde o nível dele chega: dali em diante, sombra
            int from = reach == 0 ? at[0] + 2 : rivet[0] + reach * pace - pace / 2;
            g.fill(from, at[1] + 2, at[0] + at[2] - 2, at[1] + at[3] - 2, 0xA0140E0A);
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
                guarded = false;
                work = null;
                if (anvil == null) {
                    selected = slot;
                } else if (slot != Refining.ANVIL) {               // vai para a bigorna; a que estava lá volta ao dono
                    PacketDistributor.sendToServer(new AnvilBenchPayload(slot));
                }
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
        int slots = anvil == null ? 2 : 1, missing = missing(rules, level + 1);
        int x = middle - (at[2] * slots + at[3] * (slots - 1) + (guard == null ? 0 : at[3] + size[0])) / 2;
        boolean ore = cost(g, new ItemStack(rules.oreItem()), step.ore(), count(rules.oreItem(), rules), x, at[1], at[2]);
        boolean paid = anvil != null || cost(g, ItemStack.EMPTY, step.coins(), coins(), x + at[2] + at[3], at[1], at[2]);
        if (guard != null) {
            shield(g, guard, guards, shield, x + (at[2] + at[3]) * slots, at[1] + (at[2] - size[1]) / 2, size);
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
        RefineRules.Rank rank = rank(rules);
        luck(g, step.chance(), missing > 0 || rank == null ? 0F : rank.bonus(), won, lost, way);
        strike(g, stack, false, ore && paid, shield, way.equals("quebra") && step.chance() < 100, missing);
    }

    /** A peça em pedaços: gasta outra igual e sai inteira. A mesma página, com a outra peça no lugar do minério. */
    private void broken(GuiGraphics g, ItemStack stack) {
        int[] at = InterfaceLayout.ints("refino.custos");
        int spare = telling() ? -1 : Refining.spare(player(), stack, selected);
        boolean there = telling() || spare >= 0;
        ItemStack whole = with(stack, EquipmentState.of(stack).mended());
        cost(g, spare >= 0 ? player().getInventory().getItem(spare) : whole, 1, there ? 1 : 0, middle() - at[2] / 2, at[1], at[2]);
        luck(g, 100F, 0F, whole, stack, "quebra");
        strike(g, stack, true, there, false, false, 0);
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
        InterfaceArt.tinted(g, icon, x, y, 32, Math.round(alpha * 255) << 24 | 0xFFFFFF);
    }

    /** Apaga o que está embaixo para a cor da folha. */
    private static void veil(GuiGraphics g, int x, int y, int w, int h, int alpha) {
        g.pose().pushPose();
        g.pose().translate(0, 0, 250);
        g.fill(x, y, x + w, y + h, alpha << 24 | 0xE8DAB6);
        g.pose().popPose();
    }

    /**
     * A faixa da sorte: o tamanho de cada lado é a chance dele, e em cima está a peça como ela sai dali. {@code reach}: os pontos que as batidas do
     * ferreiro ainda podem somar, tracejados depois do verde; os que ele já somou ficam dourados.
     */
    private void luck(GuiGraphics g, float base, float reach, ItemStack won, ItemStack lost, String way) {
        int[] at = InterfaceLayout.ints("refino.faixa"), card = InterfaceLayout.ints("refino.cartas");
        float chance = base;
        if (telling() && work.beats != null) {
            reach = work.beats.reach;
            chance = work.hides() ? Math.min(100F, base + work.beats.gained()) : work.result.chance();
        }
        int cut = Math.round(at[2] * chance / 100F), first = Math.round(at[2] * base / 100F);
        InterfaceArt.sprite(g, "caderno/faixa_certa", at[0] + 3, at[1] + 3, Math.max(0, cut - (chance >= 100 ? 6 : 3)), at[3] - 6);
        if (chance < 100) {
            InterfaceArt.sprite(g, "caderno/faixa_" + way, at[0] + cut, at[1] + 3, at[2] - cut - 3, at[3] - 6);
        }
        int inner = at[0] + at[2] - 3, far = Math.min(inner, at[0] + Math.round(at[2] * Math.min(100F, base + reach) / 100F));
        if (cut > first) {                                        // o que o martelo ganhou
            g.fill(at[0] + first, at[1] + 3, Math.min(inner, at[0] + cut), at[1] + at[3] - 3, 0xFFE8B83C);
            g.fill(at[0] + first, at[1] + 3, Math.min(inner, at[0] + cut), at[1] + 6, 0xFFFFE08A);
        }
        if (work == null || work.hides() && work.beats != null && !work.beats.done()) {
            for (int px = at[0] + cut + 1; px < far; px += 4) {   // o que ainda dá para ganhar
                g.fill(px, at[1] + 4, px + 2, at[1] + at[3] - 4, 0xFFF0C860);
            }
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
        if (!telling() || work.beats != null && !work.beats.done()) {
            return;
        }
        float end = work.beats != null ? SETTLE_MS - 60F : FIRST_STRIKE + (STRIKES - 1) * STRIKE_EVERY;
        float left = work.hides() ? Math.max(0F, 1F - (Util.getMillis() - (work.beats != null ? work.beats.last() : work.start)) / end) : 0F;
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
    private void strike(GuiGraphics g, ItemStack stack, boolean mend, boolean enough, boolean shield, boolean danger, int missing) {
        int[] at = InterfaceLayout.ints("refino.botao");
        enough &= missing == 0;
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
        if (missing > 0) {                                        // o nível de ferraria que falta, no lugar da conta
            long since = Util.getMillis() - refused;
            int shake = since < 420 ? (int) (5 * Mth.sin(since / 22F) * (1F - since / 420F)) : 0;
            g.pose().pushPose();
            g.pose().translate(0, 0, 260);
            InterfaceArt.outlinedSign(g, String.valueOf(missing), at[0] + at[2] / 2 + 14 + shake, at[1] + at[3] - 22, InterfaceArt.RED, InterfaceArt.PAPER, 2,
                    Align.LEFT);
            g.pose().popPose();
        }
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
        return Math.round(chance) + "%";
    }
}
