package com.oldstories.client.screen;

import java.util.ArrayList;
import java.util.List;

import org.joml.Quaternionf;
import org.joml.Vector3f;
import org.lwjgl.glfw.GLFW;

import com.oldstories.client.ui.InterfaceArt;
import com.oldstories.client.ui.InterfaceLayout;
import com.oldstories.client.ui.SheetScreen;
import com.oldstories.network.ChooseDialogueOptionPayload;
import com.oldstories.network.OpenDialoguePayload;

import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.client.gui.screens.inventory.InventoryScreen;
import net.minecraft.network.chat.Component;
import net.minecraft.util.FormattedCharSequence;
import net.minecraft.world.entity.LivingEntity;
import net.neoforged.neoforge.network.PacketDistributor;

/**
 * A conversa com um NPC: uma tira de papel no pé da tela, com o retrato de quem fala, a fala e as respostas (mouse ou 1 a 9). O mundo
 * continua à vista. O servidor manda cada fala; escolher só avisa qual foi.
 */
public final class DialogueScreen extends SheetScreen {
    private static final int LINE = 17, LONG_ANSWER = 15;
    private static final int PORTRAIT_Z = 250;
    /** A borda do quadro do retrato, e quanto do corpo aparece nele: px por bloco, e o vão em cima da cabeça. */
    private static final int BORDER = 6, BLOCK = 86, HEADROOM = 12;

    private record Answer(List<FormattedCharSequence> lines, int height) {}

    private final OpenDialoguePayload dialogue;
    private List<FormattedCharSequence> speech = List.of();
    private final List<Answer> answers = new ArrayList<>();
    private int top;
    /** Já avisou o servidor que saiu (ou ele encerrou): não avisa de novo. */
    private boolean left;
    /** Escolheu e espera a próxima fala. */
    private boolean waiting;

    public DialogueScreen(OpenDialoguePayload dialogue) {
        super(Component.literal(dialogue.npcName()), frame());
        this.dialogue = dialogue;
    }

    private static Frame frame() {
        int[] strip = InterfaceLayout.ints("dialogo.folha");
        return new Frame(strip[0], 36, strip[1], 504);
    }

    @Override
    protected double anchor() {
        return 1;
    }

    @Override
    protected void init() {
        super.init();
        int[] text = InterfaceLayout.ints("dialogo.texto");
        speech = font.split(InterfaceArt.body(Component.literal(dialogue.text())), text[2]);
        answers.clear();
        List<Component> said = new ArrayList<>();
        dialogue.options().forEach(option -> said.add(Component.literal(option)));
        if (said.isEmpty()) {
            said.add(Component.translatable("screen.oldstories.dialogue.leave"));
        }
        int height = text[1] + InterfaceLayout.number("dialogo.nome") + speech.size() * LINE + 10 + InterfaceLayout.number("dialogo.margem");
        for (Component option : said) {
            List<FormattedCharSequence> lines = font.split(InterfaceArt.body(option), text[2] - 40);
            answers.add(new Answer(lines, InterfaceLayout.number("dialogo.opcao") + (lines.size() - 1) * LONG_ANSWER));
            height += answers.getLast().height;
        }
        top = InterfaceLayout.number("dialogo.pe") - Math.max(height, InterfaceLayout.number("dialogo.minimo"));
    }

    /** Até onde o chat desce, em px da interface do Minecraft: ele fica em cima da tira. */
    public int chatFloor() {
        return guiY(top) - 10;
    }

    /** O mundo fica à vista: quem fala está nele. */
    @Override
    public void renderBackground(GuiGraphics g, int mx, int my, float partialTick) {}

    @Override
    protected void renderSheet(GuiGraphics g) {
        int[] strip = InterfaceLayout.ints("dialogo.folha");
        InterfaceArt.sprite(g, "caderno/folha_solta", strip[0], top, strip[1], InterfaceLayout.number("dialogo.pe") - top);
        portrait(g, strip[0]);
        int[] text = InterfaceLayout.ints("dialogo.texto");
        int x = strip[0] + text[0], y = top + text[1];
        InterfaceArt.sign(g, getTitle().getString(), x, y, InterfaceArt.RED, 1, InterfaceArt.Align.LEFT);
        y += InterfaceLayout.number("dialogo.nome");
        for (FormattedCharSequence line : speech) {
            InterfaceArt.sequence(g, line, x, y, InterfaceArt.INK);
            y += LINE;
        }
        y += 10;
        for (int i = 0; i < answers.size(); i++) {
            Answer answer = answers.get(i);
            int choice = i;
            boolean over = !waiting && hot("opcao_" + (i + 1), x - 8, y, text[2] + 8, answer.height, () -> choose(choice));
            if (over) {
                InterfaceArt.sprite(g, "caderno/realce", x - 8, y, text[2] + 8, answer.height - 1);
            }
            if (i < 9) {
                InterfaceArt.chip(g, String.valueOf(i + 1), x + 5, y + 5);
            }
            for (int j = 0; j < answer.lines.size(); j++) {
                InterfaceArt.sequence(g, answer.lines.get(j), x + 24, y + 8 + j * LONG_ANSWER,
                        waiting ? InterfaceArt.INK_PALE : over ? InterfaceArt.RED : InterfaceArt.INK);
            }
            y += answer.height;
        }
    }

    /** O corpo de quem fala, dos ombros para cima, no quadro. */
    private void portrait(GuiGraphics g, int stripX) {
        int[] at = InterfaceLayout.ints("dialogo.retrato");
        int x = stripX + at[0], y = top + at[1], size = at[2];
        InterfaceArt.sprite(g, "caderno/retrato", x, y);
        if (minecraft.level == null || !(minecraft.level.getEntity(dialogue.npcEntityId()) instanceof LivingEntity npc)) {
            return;
        }
        float body = npc.yBodyRot, bodyO = npc.yBodyRotO, head = npc.yHeadRot, headO = npc.yHeadRotO;
        float yRot = npc.getYRot(), xRot = npc.getXRot(), xRotO = npc.xRotO;
        boolean named = npc.isCustomNameVisible();
        npc.yBodyRot = npc.yBodyRotO = 156F;
        npc.yHeadRot = npc.yHeadRotO = 164F;
        npc.setYRot(156F);
        npc.setXRot(0F);
        npc.xRotO = 0F;
        npc.setCustomNameVisible(false);
        try {
            clipped(g, x + BORDER, y + BORDER, size - BORDER * 2, size - BORDER * 2, () -> {
                g.pose().pushPose();
                g.pose().translate(0, 0, PORTRAIT_Z);
                InventoryScreen.renderEntityInInventory(g, x + size / 2F, y + BORDER + HEADROOM + npc.getBbHeight() * BLOCK, BLOCK,
                        new Vector3f(), new Quaternionf().rotateZ((float) Math.PI), null, npc);
                g.pose().popPose();
            });
        } finally {
            npc.yBodyRot = body;
            npc.yBodyRotO = bodyO;
            npc.yHeadRot = head;
            npc.yHeadRotO = headO;
            npc.setYRot(yRot);
            npc.setXRot(xRot);
            npc.xRotO = xRotO;
            npc.setCustomNameVisible(named);
        }
    }

    // --- Escolher e sair ---

    private void choose(int choice) {
        if (dialogue.options().isEmpty() && choice == 0) {
            onClose();
        } else if (!waiting && !left && choice >= 0 && choice < dialogue.options().size()) {
            waiting = true;
            PacketDistributor.sendToServer(new ChooseDialogueOptionPayload(dialogue.npcEntityId(), choice));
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
    public boolean keyPressed(int keyCode, int scanCode, int modifiers) {
        if (keyCode >= GLFW.GLFW_KEY_1 && keyCode <= GLFW.GLFW_KEY_9) {
            choose(keyCode - GLFW.GLFW_KEY_1);
            return true;
        }
        return super.keyPressed(keyCode, scanCode, modifiers);
    }
}
