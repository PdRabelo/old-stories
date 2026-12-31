package com.oldstories.client.screen;

import java.util.ArrayList;
import java.util.HashSet;
import java.util.List;
import java.util.Set;

import org.joml.Matrix4f;
import org.lwjgl.glfw.GLFW;

import com.mojang.blaze3d.vertex.VertexConsumer;
import com.oldstories.client.camera.CameraConfig;
import com.oldstories.client.camera.ConversationCamera;
import com.oldstories.client.render.ConversationPose;
import com.oldstories.client.ui.InterfaceArt;
import com.oldstories.client.ui.InterfaceLayout;
import com.oldstories.client.ui.SheetScreen;
import com.oldstories.network.ChooseDialogueOptionPayload;
import com.oldstories.network.OpenDialoguePayload;

import net.minecraft.Util;
import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.client.renderer.RenderType;
import net.minecraft.network.chat.Component;
import net.minecraft.network.chat.Style;
import net.minecraft.util.Mth;
import net.neoforged.neoforge.network.PacketDistributor;

/**
 * A conversa com um NPC (docs/CONVERSA.md): ele de verdade à esquerda ({@link ConversationCamera}), e à direita, soltos num escurecido,
 * o nome, a fala que vai saindo e as respostas (mouse, 1 a 9, ou setas e Enter). O servidor manda cada fala; escolher só avisa qual foi.
 */
public final class DialogueScreen extends SheetScreen {
    private static final int LINE = 17, LONG_ANSWER = 15;
    /** ms por letra, e o fôlego da pontuação. */
    private static final int LETTER = 17, COMMA = 90, STOP = 210;
    /** ms entre uma resposta e outra, e quanto cada uma leva para aparecer. */
    private static final int ANSWER_STEP = 55, ANSWER_FADE = 170;
    private static final int SHADE_STEPS = 16;
    private static final float SHADE = 0.76F;
    private static final int MAX_REMEMBERED = 400;

    /** Com quem já se falou e o que já se leu desde que o jogo abriu: não se repete a cena nem se espera o texto de novo. */
    private static final Set<String> KNOWN = new HashSet<>();

    private record Answer(List<String> lines, int height) {}

    private final OpenDialoguePayload dialogue;
    private final boolean read;
    private List<String> speech = List.of();
    /** O instante, em ms desde o começo da fala, em que cada letra aparece. */
    private int[] letterAt = new int[0];
    private final List<Answer> answers = new ArrayList<>();
    /** Quando a fala começou a sair e quando acabou; 0 = ainda não. */
    private long startedAt, doneAt;
    private int first, shown;
    /** A resposta das setas, ou -1 com o mouse mandando. */
    private int picked = -1;
    private double lastMouseX, lastMouseY;
    /** Já avisou o servidor que saiu (ou ele encerrou): não avisa de novo. */
    private boolean left;
    /** A resposta escolhida, à espera da próxima fala; -1 = nenhuma. */
    private int chosen = -1;

    public DialogueScreen(OpenDialoguePayload dialogue) {
        super(Component.literal(dialogue.npcName()), frame());
        this.dialogue = dialogue;
        if (KNOWN.size() > MAX_REMEMBERED) {
            KNOWN.clear();
        }
        boolean again = !KNOWN.add(dialogue.npcName());
        read = !KNOWN.add(dialogue.npcName() + "\n" + dialogue.text());
        ConversationCamera.open(dialogue, again);
        ConversationPose.play(dialogue.gesture());
    }

    private static Frame frame() {
        int[] at = InterfaceLayout.ints("dialogo.folha");
        return new Frame(at[0], at[1], at[2], at[3]);
    }

    @Override
    protected double anchorX() {
        return 1;
    }

    @Override
    protected void init() {
        super.init();
        int[] text = InterfaceLayout.ints("dialogo.texto");
        speech = split(dialogue.text(), text[2]);
        letterAt = new int[speech.stream().mapToInt(String::length).sum()];
        int at = 0, i = 0;
        for (String line : speech) {
            for (char c : line.toCharArray()) {
                letterAt[i++] = at;
                at += LETTER + (".!?…".indexOf(c) >= 0 ? STOP : ",;:".indexOf(c) >= 0 ? COMMA : 0);
            }
        }
        answers.clear();
        List<String> said = new ArrayList<>(dialogue.options());
        if (said.isEmpty()) {
            said.add(Component.translatable("screen.oldstories.dialogue.leave").getString());
        }
        for (String option : said) {
            List<String> lines = split(option, text[2] - InterfaceLayout.number("dialogo.recuo"));
            answers.add(new Answer(lines, InterfaceLayout.number("dialogo.opcao") + (lines.size() - 1) * LONG_ANSWER));
        }
        first = 0;
        ConversationCamera.freeSpace(guiX(text[0]) / (float) Math.max(1, width));
    }

    private List<String> split(String text, int max) {
        List<String> out = new ArrayList<>();
        font.getSplitter().splitLines(InterfaceArt.body(Component.literal(text)), max, Style.EMPTY).forEach(line -> out.add(line.getString()));
        return out;
    }

    // --- O texto que sai ---

    /** O texto espera a câmera quase chegar. */
    private int revealed(long now) {
        if (startedAt == 0 && (ConversationCamera.strength() > 0.55F || !ConversationCamera.isActive() || !CameraConfig.talkCamera)) {
            startedAt = now;
        }
        if (startedAt == 0) {
            return 0;
        }
        int count = letterAt.length;
        if (doneAt == 0 && !read) {
            long passed = now - startedAt;
            count = 0;
            while (count < letterAt.length && letterAt[count] <= passed) {
                count++;
            }
        }
        if (count == letterAt.length && doneAt == 0) {
            doneAt = now;
        }
        return count;
    }

    private boolean ready() {
        return doneAt != 0;
    }

    private boolean finishSpeech() {
        if (ready()) {
            return false;
        }
        startedAt = doneAt = Util.getMillis();
        return true;
    }

    // --- Desenho ---

    /** O mundo fica à vista; só o lado do texto escurece, aos poucos, para se ler em cima da neve e da noite. */
    @Override
    public void renderBackground(GuiGraphics g, int mx, int my, float partialTick) {
        float s = ConversationCamera.isActive() ? ConversationCamera.strength() : 1F;
        int column = guiX(InterfaceLayout.ints("dialogo.texto")[0]);
        int from = column - (width - column) / 2, solid = column + (width - column) / 2;
        // em tiras, com a subida macia: de uma vez só, o começo do escuro vira um risco no céu claro
        for (int i = 0; i < SHADE_STEPS; i++) {
            int x0 = from + (solid - from) * i / SHADE_STEPS, x1 = from + (solid - from) * (i + 1) / SHADE_STEPS;
            sideways(g, x0, 0, x1, height, shade(i, s), shade(i + 1, s));
        }
        g.fill(solid, 0, width, height, shade(SHADE_STEPS, s));
    }

    private static int shade(int step, float s) {
        float t = step / (float) SHADE_STEPS;
        return alpha(InterfaceArt.NIGHT, t * t * (3F - 2F * t) * SHADE * s);
    }

    private static void sideways(GuiGraphics g, int x0, int y0, int x1, int y1, int left, int right) {
        VertexConsumer to = g.bufferSource().getBuffer(RenderType.gui());
        Matrix4f pose = g.pose().last().pose();
        to.addVertex(pose, x0, y0, 0).setColor(left);
        to.addVertex(pose, x0, y1, 0).setColor(left);
        to.addVertex(pose, x1, y1, 0).setColor(right);
        to.addVertex(pose, x1, y0, 0).setColor(right);
        g.flush();
    }

    private static int alpha(int color, float a) {
        return Mth.clamp(Math.round((color >>> 24) * a), 0, 255) << 24 | color & 0xFFFFFF;
    }

    /** Uma linha com sombra. Quase transparente não se desenha: o jogo lê alfa perto de zero como opaco. */
    private static void line(GuiGraphics g, String text, int x, int y, int color, float a) {
        if (a > 0.04F) {
            Component styled = InterfaceArt.body(Component.literal(text));
            InterfaceArt.styled(g, styled, x + 1, y + 1, alpha(InterfaceArt.NIGHT, a * 0.8F), InterfaceArt.Align.LEFT);
            InterfaceArt.styled(g, styled, x, y, alpha(color, a), InterfaceArt.Align.LEFT);
        }
    }

    @Override
    protected void renderSheet(GuiGraphics g) {
        long now = Util.getMillis();
        int letters = revealed(now);
        ConversationPose.speaking(startedAt != 0 && !ready());
        float s = ConversationCamera.isActive() ? Mth.clamp(ConversationCamera.strength() * 2F - 0.6F, 0F, 1F) : 1F;
        if (mouseX != lastMouseX || mouseY != lastMouseY) {
            picked = -1;
            lastMouseX = mouseX;
            lastMouseY = mouseY;
        }

        int[] text = InterfaceLayout.ints("dialogo.texto");
        int[] page = InterfaceLayout.ints("dialogo.folha");
        int x = text[0], w = text[2], bottom = page[1] + page[3] - InterfaceLayout.number("dialogo.margem");
        int head = InterfaceLayout.number("dialogo.nome") + speech.size() * LINE + InterfaceLayout.number("dialogo.respiro");
        int all = answers.stream().mapToInt(Answer::height).sum();
        int y = Math.max(page[1] + InterfaceLayout.number("dialogo.margem"), Math.min(text[1], bottom - head - all));

        String name = getTitle().getString();
        int size = InterfaceArt.signWidth(name) * 2 <= w ? 2 : 1;
        if (s > 0.04F) {
            InterfaceArt.sign(g, name, x + size, y + size, alpha(InterfaceArt.NIGHT, s * 0.8F), size, InterfaceArt.Align.LEFT);
            InterfaceArt.sign(g, name, x, y, alpha(InterfaceArt.BRASS, s), size, InterfaceArt.Align.LEFT);
        }
        line(g, dialogue.npcTitle(), x, y + 25, InterfaceArt.CREAM, s * 0.75F);
        sideways(g, x, y + 42, x + w, y + 43, alpha(InterfaceArt.BRASS, s * 0.7F), alpha(InterfaceArt.BRASS, 0F));
        y += InterfaceLayout.number("dialogo.nome");

        for (String said : speech) {
            line(g, said.substring(0, Mth.clamp(letters, 0, said.length())), x, y, InterfaceArt.LIGHT, s);
            letters -= said.length();
            y += LINE;
        }
        if (ready()) {
            answers(g, x, y + InterfaceLayout.number("dialogo.respiro"), w, bottom, now, s);
        }
    }

    private void answers(GuiGraphics g, int x, int top, int w, int bottom, long now, float s) {
        int recess = InterfaceLayout.number("dialogo.recuo");
        int y = top;
        shown = 0;
        for (int i = first; i < answers.size() && y + answers.get(i).height <= bottom; i++, shown++) {
            Answer answer = answers.get(i);
            float in = Mth.clamp((now - doneAt - (read ? 0 : (i - first) * ANSWER_STEP)) / (float) ANSWER_FADE, 0F, 1F);
            in = 1F - (1F - in) * (1F - in);
            int choice = i;
            boolean open = chosen < 0 && !left;
            boolean over = open && hot("opcao_" + (i + 1), x - 8, y, w + 16, answer.height, () -> choose(choice)) && picked < 0
                    || open && picked == i || chosen == i;
            float a = s * in * (chosen >= 0 && chosen != i ? 0.35F : 1F);
            int slide = Math.round((1F - in) * 10F) + (over ? 3 : 0);
            if (over) {
                sideways(g, x - 8, y, x + w + 8, y + answer.height - 1, alpha(InterfaceArt.BRASS, 0.30F * a), alpha(InterfaceArt.BRASS, 0F));
                g.fill(x - 8, y, x - 6, y + answer.height - 1, alpha(InterfaceArt.BRASS, a));
            }
            if (i < 9 && a > 0.04F) {
                InterfaceArt.sign(g, String.valueOf(i + 1), x + slide + 6, y + 8, alpha(over ? InterfaceArt.GOLD : InterfaceArt.BRASS, a * (over ? 1F : 0.7F)),
                        1, InterfaceArt.Align.CENTER);
            }
            for (int j = 0; j < answer.lines.size(); j++) {
                line(g, answer.lines.get(j), x + slide + recess, y + 8 + j * LONG_ANSWER, over ? InterfaceArt.GOLD : InterfaceArt.CREAM, a);
            }
            y += answer.height;
        }
        scrollbar(g, x + w + 14, top, y - top, first, answers.size() - shown, shown);
    }

    // --- Escolher e sair ---

    private void choose(int choice) {
        if (!ready()) {
            return;
        }
        if (dialogue.options().isEmpty() && choice == 0) {
            onClose();
        } else if (chosen < 0 && !left && choice >= 0 && choice < dialogue.options().size()) {
            chosen = choice;
            PacketDistributor.sendToServer(new ChooseDialogueOptionPayload(dialogue.npcEntityId(), choice));
        }
    }

    /** Quem fala sumiu (o mundo mudou, foi tirado): a conversa acaba. */
    @Override
    public void tick() {
        super.tick();
        if (!left && minecraft.level != null && minecraft.level.getEntity(dialogue.npcEntityId()) == null) {
            onClose();
        }
    }

    /** Esc ou encerrar: o servidor fica sabendo. */
    @Override
    public void onClose() {
        if (!left) {
            left = true;
            PacketDistributor.sendToServer(new ChooseDialogueOptionPayload(dialogue.npcEntityId(), ChooseDialogueOptionPayload.LEAVE));
        }
        minecraft.setScreen(null);
    }

    /** O servidor encerrou a conversa. */
    public void closeFromServer() {
        left = true;
        minecraft.setScreen(null);
    }

    @Override
    protected boolean pageClicked(int button) {
        return finishSpeech();
    }

    @Override
    protected boolean pageScrolled(int by) {
        first = Mth.clamp(first + by, 0, Math.max(0, answers.size() - Math.max(1, shown)));
        return true;
    }

    @Override
    public boolean keyPressed(int keyCode, int scanCode, int modifiers) {
        boolean go = keyCode == GLFW.GLFW_KEY_ENTER || keyCode == GLFW.GLFW_KEY_KP_ENTER || keyCode == GLFW.GLFW_KEY_SPACE;
        boolean number = keyCode >= GLFW.GLFW_KEY_1 && keyCode <= GLFW.GLFW_KEY_9;
        if ((go || number) && finishSpeech()) {
            return true;
        }
        if (number) {
            choose(keyCode - GLFW.GLFW_KEY_1);
            return true;
        }
        if (go) {
            choose(picked >= 0 ? picked : answers.size() == 1 ? 0 : -1);
            return true;
        }
        if (ready() && (keyCode == GLFW.GLFW_KEY_DOWN || keyCode == GLFW.GLFW_KEY_UP)) {
            int by = keyCode == GLFW.GLFW_KEY_DOWN ? 1 : -1;
            picked = picked < 0 ? (by > 0 ? 0 : answers.size() - 1) : Math.floorMod(picked + by, answers.size());
            first = picked < first ? picked : picked >= first + shown ? picked - shown + 1 : first;
            return true;
        }
        return super.keyPressed(keyCode, scanCode, modifiers);
    }
}
