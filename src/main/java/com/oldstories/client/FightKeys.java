package com.oldstories.client;

import java.util.ArrayList;
import java.util.Arrays;
import java.util.List;

import javax.annotation.Nullable;

import com.mojang.blaze3d.platform.InputConstants;
import com.oldstories.combat.CombatMode;
import com.oldstories.combat.melee.ShieldBlock;
import com.oldstories.mixin.client.MinecraftAccessor;
import com.oldstories.player.ClassDefinition;

import net.minecraft.client.KeyMapping;
import net.minecraft.client.Minecraft;
import net.minecraft.client.player.LocalPlayer;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.phys.HitResult;
import net.neoforged.neoforge.client.event.InputEvent;
import net.neoforged.neoforge.client.event.RegisterKeyMappingsEvent;
import net.neoforged.neoforge.client.settings.KeyConflictContext;

/**
 * As teclas de luta (docs/INTERFACE_COMBATE.md 3): um lugar de skill por tecla em volta do WASD, os itens rápidos e o usar.
 * Construindo, na oficina e no criativo as mesmas teclas são as do Minecraft ({@link CombatMode}).
 *
 * <p>O conjunto de fábrica está completo num mouse comum. Os botões laterais são um segundo jeito de soltar as skills 2 e 3:
 * quem não tem não perde nada. Todas se trocam em Opções > Controles, inclusive por botões do mouse.
 */
public final class FightKeys {
    private FightKeys() {}

    public static final String CATEGORY = "key.categories.oldstories.fight";

    /**
     * A skill de cada lugar da barra, na ordem da barra. O nono é o botão direito: com escudo, ele continua sendo o escudo. O décimo é
     * a tecla da esquiva, nas classes que não esquivam ({@link #count}).
     */
    private static final KeyMapping[] SKILL = {
            skill(1, InputConstants.KEY_1), skill(2, InputConstants.KEY_2), skill(3, InputConstants.KEY_3),
            skill(4, InputConstants.KEY_Q), skill(5, InputConstants.KEY_E), skill(6, InputConstants.KEY_R),
            skill(7, InputConstants.KEY_C), skill(8, InputConstants.KEY_V),
            mouse("key.oldstories.skill_9", InputConstants.MOUSE_BUTTON_RIGHT),
            skill(10, InputConstants.KEY_LALT)};

    /** O segundo jeito de soltar a skill do lugar (null = não tem). Os botões 4 e 5 do mouse são o 3 e o 4 do GLFW. */
    private static final KeyMapping[] SIDE = new KeyMapping[SKILL.length];

    static {
        if (SKILL.length != ClassDefinition.SKILL_BAR_SIZE) {
            throw new IllegalStateException("Cada lugar da barra de skills precisa de uma tecla");
        }
        SIDE[1] = mouse("key.oldstories.skill_2_side", 3);
        SIDE[2] = mouse("key.oldstories.skill_3_side", 4);
    }

    /** Os itens rápidos: os quatro primeiros lugares do cinto ({@link ClientQuickUse}). */
    public static final KeyMapping[] QUICK = {
            key("key.oldstories.quick_1", InputConstants.KEY_Z), key("key.oldstories.quick_2", InputConstants.KEY_X),
            key("key.oldstories.quick_3", InputConstants.KEY_4), key("key.oldstories.quick_4", InputConstants.KEY_5)};

    /** Falar, abrir e colher: o que o botão direito fazia, agora que ele pode ser uma skill. */
    public static final KeyMapping USE = key("key.oldstories.use", InputConstants.KEY_F);

    /** Uma tecla de mouse não se repete sozinha como a do teclado: segurada, conta de novo depois deste tempo, neste passo. */
    private static final int REPEAT_AFTER = 10;
    private static final int REPEAT_EVERY = 2;
    private static final int[] HELD = new int[SKILL.length];

    /** O clique de usar que está saindo é o da tecla {@link #USE}, não o do botão direito. */
    private static boolean using;

    private static KeyMapping skill(int number, int key) {
        return key("key.oldstories.skill_" + number, key);
    }

    private static KeyMapping key(String name, int key) {
        return new KeyMapping(name, KeyConflictContext.IN_GAME, InputConstants.Type.KEYSYM, key, CATEGORY);
    }

    private static KeyMapping mouse(String name, int button) {
        return new KeyMapping(name, KeyConflictContext.IN_GAME, InputConstants.Type.MOUSE, button, CATEGORY);
    }

    public static void register(RegisterKeyMappingsEvent event) {
        for (KeyMapping key : SKILL) {
            event.register(key);
        }
        for (KeyMapping key : SIDE) {
            if (key != null) {
                event.register(key);
            }
        }
        for (KeyMapping key : QUICK) {
            event.register(key);
        }
        event.register(USE);
    }

    /** A tecla do lugar da barra, para escrever na tela. */
    public static KeyMapping skill(int slot) {
        return SKILL[slot];
    }

    // --- A página das teclas ---

    public static boolean canDodge() {
        return ClientStatsCache.stat("can_dodge") > 0F;
    }

    /** Quantos lugares da barra têm tecla: o da esquiva só vira skill em quem não esquiva. */
    public static int count() {
        return canDodge() ? ClassDefinition.SKILL_BAR_SIZE - 1 : ClassDefinition.SKILL_BAR_SIZE;
    }

    /** As teclas de luta deste personagem: skills, itens rápidos, usar e, se ele esquiva, a esquiva. */
    public static List<KeyMapping> shown() {
        List<KeyMapping> keys = new ArrayList<>(List.of(SKILL).subList(0, count()));
        keys.addAll(List.of(QUICK));
        keys.add(USE);
        if (canDodge()) {
            keys.add(ClientKeys.DODGE);
        }
        return keys;
    }

    /** O lugar da barra desta tecla, ou -1. */
    public static int slotOf(KeyMapping key) {
        return List.of(SKILL).indexOf(key);
    }

    /** O item rápido desta tecla, ou -1. */
    public static int quickOf(KeyMapping key) {
        return List.of(QUICK).indexOf(key);
    }

    /** O segundo jeito de soltar a skill do lugar (o botão lateral), ou null. */
    @Nullable
    public static KeyMapping side(int slot) {
        return SIDE[slot];
    }

    public static boolean sideButtons() {
        return Arrays.stream(SIDE).anyMatch(key -> key != null && !key.isUnbound());
    }

    public static void setSideButtons(Minecraft mc, boolean on) {
        for (KeyMapping key : SIDE) {
            if (key != null) {
                mc.options.setKey(key, on ? key.getDefaultKey() : InputConstants.UNKNOWN);
            }
        }
        KeyMapping.resetMapping();
    }

    private static boolean ours(KeyMapping key) {
        return CATEGORY.equals(key.getCategory()) || ClientKeys.CATEGORY.equals(key.getCategory());
    }

    /** Põe a tecla nova; quem estava nela (entre as do mod) fica com a antiga. */
    public static void bind(Minecraft mc, KeyMapping mapping, InputConstants.Key key) {
        InputConstants.Key old = mapping.getKey();
        for (KeyMapping other : mc.options.keyMappings) {
            if (ours(other) && other != mapping && other.getKey().equals(key)) {
                boolean side = Arrays.asList(SIDE).contains(other);
                boolean twin = other == ClientKeys.DODGE && mapping == SKILL[SKILL.length - 1];   // a mesma tecla, em classes diferentes
                mc.options.setKey(other, side ? InputConstants.UNKNOWN : twin ? key : old);
            }
        }
        mc.options.setKey(mapping, key);
        KeyMapping.resetMapping();
    }

    /** As teclas do mod voltam às de fábrica: todas, porque uma troca pode ter mexido em qualquer uma ({@link #bind}). */
    public static void restore(Minecraft mc) {
        for (KeyMapping key : mc.options.keyMappings) {
            if (ours(key)) {
                mc.options.setKey(key, key.getDefaultKey());
            }
        }
        KeyMapping.resetMapping();
    }

    // --- Skills ---

    /** O lugar está na tecla de usar do jogo (de fábrica, o botão direito). */
    private static boolean onUseButton(Minecraft mc, int slot) {
        return !SKILL[slot].isUnbound() && SKILL[slot].getKey().equals(mc.options.keyUse.getKey());
    }

    /** O escudo está pronto na outra mão e o botão deste lugar é o dele: o escudo ganha. */
    public static boolean yieldsToShield(Minecraft mc, int slot) {
        return mc.player != null && onUseButton(mc, slot) && ShieldBlock.canRaise(mc.player);
    }

    /** A tecla principal do lugar solta a skill dele agora (o botão direito só com skill no lugar e sem escudo). */
    private static boolean mainWorks(Minecraft mc, int slot) {
        return slot < count() && (!onUseButton(mc, slot) || ClientSkillState.hasSkill(slot) && !yieldsToShield(mc, slot));
    }

    /** A tecla do lugar está apertada (qualquer uma das duas). */
    public static boolean isSkillDown(Minecraft mc, int slot) {
        return SKILL[slot].isDown() && mainWorks(mc, slot) || SIDE[slot] != null && SIDE[slot].isDown();
    }

    /** Quantos apertos o lugar recebeu desde o último tick. Gasta os cliques. */
    static int takePresses(Minecraft mc, int slot) {
        boolean main = mainWorks(mc, slot);
        int presses = 0;
        while (SKILL[slot].consumeClick()) {
            presses += main ? 1 : 0;
        }
        if (SIDE[slot] != null) {
            while (SIDE[slot].consumeClick()) {
                presses++;
            }
        }
        boolean mouseDown = main && isMouseDown(SKILL[slot]) || SIDE[slot] != null && isMouseDown(SIDE[slot]);
        HELD[slot] = mouseDown ? HELD[slot] + 1 : 0;
        if (presses == 0 && HELD[slot] >= REPEAT_AFTER && HELD[slot] % REPEAT_EVERY == 0) {
            presses = 1;
        }
        return presses;
    }

    private static boolean isMouseDown(KeyMapping key) {
        return key.getKey().getType() == InputConstants.Type.MOUSE && key.isDown();
    }

    /** Fora do modo de combate: os cliques destas teclas são do Minecraft, e não podem ficar guardados para depois. */
    static void forgetPresses() {
        for (int slot = 0; slot < SKILL.length; slot++) {
            drain(SKILL[slot]);
            drain(SIDE[slot]);
            HELD[slot] = 0;
        }
        for (KeyMapping key : QUICK) {
            drain(key);
        }
        drain(USE);
    }

    // --- As teclas do Minecraft ---

    /**
     * No modo de combate, cala as teclas do jogo (e de outros mods) que dividem a tecla com uma de luta: o Q não larga a
     * arma e o E não abre o inventário. Os números não trocam o item da mão. Usar e atacar têm regra própria.
     */
    static void silenceSharedKeys(Minecraft mc) {
        for (KeyMapping other : mc.options.keyMappings) {
            if (other != mc.options.keyUse && other != mc.options.keyAttack && !CATEGORY.equals(other.getCategory())
                    && !ClientKeys.CATEGORY.equals(other.getCategory()) && isFightKey(other.getKey())) {
                drain(other);
            }
        }
        for (KeyMapping hotbar : mc.options.keyHotbarSlots) {
            drain(hotbar);
        }
    }

    private static boolean isFightKey(InputConstants.Key key) {
        if (key.equals(InputConstants.UNKNOWN)) {
            return false;
        }
        for (int slot = 0; slot < SKILL.length; slot++) {
            if (SKILL[slot].getKey().equals(key) || SIDE[slot] != null && SIDE[slot].getKey().equals(key)) {
                return true;
            }
        }
        for (KeyMapping quick : QUICK) {
            if (quick.getKey().equals(key)) {
                return true;
            }
        }
        return USE.getKey().equals(key);
    }

    private static void drain(@Nullable KeyMapping key) {
        while (key != null && key.consumeClick()) {
            // só gasta o clique
        }
    }

    /** A roda do mouse trocaria a arma sem querer no meio da luta. */
    public static void onScroll(InputEvent.MouseScrollingEvent event) {
        LocalPlayer player = Minecraft.getInstance().player;
        if (player != null && !player.isSpectator() && CombatMode.isLocalActive()) {
            event.setCanceled(true);
        }
    }

    // --- Usar ---

    /** A tecla de usar: o clique direito do jogo no que está na mira (bloco ou alguém), nunca no ar. */
    static void use(Minecraft mc) {
        if (mc.player == null || mc.player.isUsingItem() || mc.hitResult == null
                || mc.hitResult.getType() == HitResult.Type.MISS) {
            return;
        }
        using = true;
        try {
            ((MinecraftAccessor) mc).oldstories$startUseItem();
        } finally {
            using = false;
        }
    }

    /** O botão direito com uma skill no lugar dele não usa nada do jogo; a tecla de usar não levanta o escudo. */
    public static void onInteractionKey(InputEvent.InteractionKeyMappingTriggered event) {
        Minecraft mc = Minecraft.getInstance();
        if (event.isPickBlock() && CombatMode.isLocalActive()) {
            event.setCanceled(true);                                  // trocaria a arma da mão
            return;
        }
        if (!event.isUseItem() || mc.player == null) {
            return;
        }
        boolean stop = using ? event.getHand() == InteractionHand.OFF_HAND
                : CombatMode.isLocalActive() && skillOnUseButton(mc);
        if (stop) {
            event.setSwingHand(false);
            event.setCanceled(true);
        }
    }

    private static boolean skillOnUseButton(Minecraft mc) {
        for (int slot = 0; slot < SKILL.length; slot++) {
            if (onUseButton(mc, slot) && mainWorks(mc, slot)) {
                return true;
            }
        }
        return false;
    }
}
