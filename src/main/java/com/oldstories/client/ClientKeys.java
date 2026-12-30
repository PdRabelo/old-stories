package com.oldstories.client;

import com.mojang.blaze3d.platform.InputConstants;
import com.oldstories.client.camera.ShoulderCamera;
import com.oldstories.client.notebook.NotebookPage;
import com.oldstories.combat.CombatMode;
import com.oldstories.combat.DodgeImpulse;
import com.oldstories.network.DodgePayload;
import com.oldstories.network.SetCombatModePayload;
import com.oldstories.network.ToggleWorkshopPayload;
import com.oldstories.network.UseSkillPayload;
import com.oldstories.player.ClassDefinition;

import net.minecraft.client.KeyMapping;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.screens.inventory.InventoryScreen;
import net.minecraft.client.player.LocalPlayer;
import net.neoforged.neoforge.client.event.ClientTickEvent;
import net.neoforged.neoforge.client.event.RegisterKeyMappingsEvent;
import net.neoforged.neoforge.network.PacketDistributor;

/** Teclas do mod. Podem ser trocadas em Opções > Controles. As de luta (skills, itens rápidos, usar) estão em {@link FightKeys}. */
public final class ClientKeys {
    private ClientKeys() {}

    public static final String CATEGORY = "key.categories.oldstories";

    /** O caderno, na última página aberta. A lista de jogadores do Minecraft sai do caminho ({@link #hidesPlayerList}). */
    public static final KeyMapping NOTEBOOK =
            new KeyMapping("key.oldstories.notebook", InputConstants.KEY_TAB, CATEGORY);
    public static final KeyMapping SKILLS =
            new KeyMapping("key.oldstories.skills", InputConstants.KEY_K, CATEGORY);
    /** A página das teclas direto: sem tecla de fábrica, abre pela fita. */
    public static final KeyMapping KEYS =
            new KeyMapping("key.oldstories.keys", InputConstants.UNKNOWN.getValue(), CATEGORY);
    /** O R virou tecla de skill. O nome é novo de propósito: o antigo guardaria o R no options.txt de quem já jogava. */
    public static final KeyMapping TOGGLE_COMBAT =
            new KeyMapping("key.oldstories.toggle_combat", InputConstants.KEY_H, CATEGORY);
    public static final KeyMapping DODGE =
            new KeyMapping("key.oldstories.dodge", InputConstants.KEY_LALT, CATEGORY);
    public static final KeyMapping QUEST_JOURNAL =
            new KeyMapping("key.oldstories.quest_journal", InputConstants.KEY_J, CATEGORY);
    public static final KeyMapping CRAFTS =
            new KeyMapping("key.oldstories.crafts", InputConstants.KEY_O, CATEGORY);
    /** Sai do modo oficina, ou entra na oficina mais perto (docs/OFICIOS_FERRARIA.md 6.4). */
    public static final KeyMapping WORKSHOP =
            new KeyMapping("key.oldstories.workshop", InputConstants.KEY_G, CATEGORY);
    /** A página do personagem, com a mochila. O E, que no Minecraft abre o inventário, é uma skill. */
    public static final KeyMapping BAG =
            new KeyMapping("key.oldstories.bag", InputConstants.KEY_I, CATEGORY);

    /** Último tick de jogo em que o jogador esquivou (para respeitar a recarga sem esperar o servidor). */
    private static final DodgeImpulse.Gate DODGE_GATE = new DodgeImpulse.Gate();

    /** Modo de combate do jogador local (estado guardado em {@link CombatMode}). */
    public static boolean isCombatMode() {
        return CombatMode.isLocalActive();
    }

    public static void register(RegisterKeyMappingsEvent event) {
        event.register(NOTEBOOK);
        event.register(SKILLS);
        event.register(KEYS);
        event.register(TOGGLE_COMBAT);
        event.register(DODGE);
        event.register(QUEST_JOURNAL);
        event.register(CRAFTS);
        event.register(WORKSHOP);
        event.register(BAG);
        FightKeys.register(event);
    }

    /**
     * Esquiva: impulso na direção em que o jogador está andando (para trás, se estiver parado).
     * O movimento do jogador é controlado pelo cliente, então o impulso é aplicado aqui (código comum em
     * {@link DodgeImpulse}, o mesmo do jogador falso do laboratório); o servidor cobra a stamina e dá a
     * invulnerabilidade.
     */
    private static void tryDodge(Minecraft mc) {
        LocalPlayer player = mc.player;
        // corpo a corpo: a esquiva cancela o golpe no preparo e na recuperação, não no ativo (melee_rules → cancel)
        if (player == null || !com.oldstories.client.melee.ClientMelee.canDodge()) {
            return;
        }
        if (!FightKeys.canDodge()) {
            return;                                   // a esquiva é da classe (class/*.json, "stats"): sem ela, a tecla é da 10ª skill
        }
        if (DodgeImpulse.tryApply(player, DODGE_GATE, player.input.forwardImpulse, player.input.leftImpulse,
                ShoulderCamera.moveYaw(player, player.getYRot()), ClientStatsCache.stamina(), ClientStatsCache.stat("dodge_distance"),
                ClientStatsCache.stat("dodge_cost_reduction"))) {
            ClientQuickUse.takeWeapon(player);
            ClientQuickUse.cancel(mc);                // larga a poção e a arma volta à mão antes da esquiva
            com.oldstories.client.melee.ClientMelee.dodged();
            PacketDistributor.sendToServer(DodgePayload.INSTANCE);
        }
    }

    /**
     * Roda antes do Minecraft processar as teclas no tick. Assim, no modo de combate, as teclas de luta são consumidas aqui,
     * e as do jogo que dividem a mesma tecla ({@link FightKeys#silenceSharedKeys}) não fazem nada.
     */
    public static void onClientTickPre(ClientTickEvent.Pre event) {
        Minecraft mc = Minecraft.getInstance();
        releaseSkillKeys(mc);
        ClientQuickUse.tick(mc);
        if (mc.player == null || mc.screen != null) {
            return;
        }
        while (TOGGLE_COMBAT.consumeClick()) {
            ClientQuickUse.cancel(mc);
            PacketDistributor.sendToServer(new SetCombatModePayload(!CombatMode.isLocalActive()));   // o servidor decide
        }
        while (DODGE.consumeClick()) {
            tryDodge(mc);
        }
        while (WORKSHOP.consumeClick()) {
            PacketDistributor.sendToServer(ToggleWorkshopPayload.INSTANCE);
        }
        if (!CombatMode.isLocalActive()) {
            FightKeys.forgetPresses();
            return;
        }
        FightKeys.silenceSharedKeys(mc);
        for (int slot = 0; slot < ClassDefinition.SKILL_BAR_SIZE; slot++) {
            for (int presses = FightKeys.takePresses(mc, slot); presses > 0; presses--) {
                pressSkill(mc, slot);
            }
        }
        for (int index = 0; index < ClientQuickUse.COUNT; index++) {
            while (FightKeys.QUICK[index].consumeClick()) {
                ClientQuickUse.press(mc, index);
            }
        }
        while (FightKeys.USE.consumeClick()) {
            FightKeys.use(mc);
        }
    }

    /** Por tecla, o lugar da barra pedido por ela enquanto continua apertada (-1 = solta). */
    private static final int[] HELD_PLACE = new int[ClassDefinition.SKILL_BAR_SIZE];

    static {
        java.util.Arrays.fill(HELD_PLACE, -1);
    }

    /**
     * Pede a skill que a tecla mostra ({@link ClientSkillState#shown}), com as teclas de andar de agora. A tecla apertada repete o
     * clique sozinha: na skill que se segura, na que faz outra coisa ao ser usada de novo ({@code Slot.fresh}) e na tecla com
     * duas skills (segurar gastaria as duas), só um aperto novo conta.
     */
    private static void pressSkill(Minecraft mc, int key) {
        int place = ClientSkillState.shown(key);
        com.oldstories.network.SyncSkillStatePayload.Slot skill = ClientSkillState.skillInSlot(place);
        boolean fresh = skill != null && (skill.fresh() || ClientSkillState.hasPair(key));
        if (fresh && HELD_PLACE[key] >= 0) {
            return;
        }
        if (ClientQuickUse.isHolding()) {
            if (skill == null || !ClientSkillState.isReady(place)) {
                return;                                           // não perde a poção por uma skill que não sairia
            }
            ClientQuickUse.cancel(mc);
        }
        ClientQuickUse.takeWeapon(mc.player);
        HELD_PLACE[key] = place;
        ClientSkillState.pressed(place);
        PacketDistributor.sendToServer(new UseSkillPayload(place, (int) Math.signum(mc.player.input.forwardImpulse),
                (int) Math.signum(mc.player.input.leftImpulse)));
        if (fresh && !FightKeys.isSkillDown(mc, key)) {
            releaseSkillKeys(mc);                                 // apertou e soltou dentro do mesmo tick
        }
    }

    /** Avisa o servidor das teclas de skill que subiram (abrir uma tela ou sair do modo de combate também solta). */
    private static void releaseSkillKeys(Minecraft mc) {
        for (int key = 0; key < HELD_PLACE.length; key++) {
            int place = HELD_PLACE[key];
            if (place >= 0 && (mc.player == null || mc.screen != null || !CombatMode.isLocalActive()
                    || !FightKeys.isSkillDown(mc, key))) {
                HELD_PLACE[key] = -1;
                com.oldstories.network.SyncSkillStatePayload.Slot skill = ClientSkillState.skillInSlot(place);
                if (mc.player != null && skill != null && skill.fresh()) {
                    PacketDistributor.sendToServer(new com.oldstories.network.ReleaseSkillPayload(place));
                }
            }
        }
    }

    public static void onClientTickPost(ClientTickEvent.Post event) {
        Minecraft mc = Minecraft.getInstance();
        ClientSkillState.tick();
        ClientDamageNumbers.tick();
        ClientTarget.tick(mc);
        boolean free = mc.player != null && mc.screen == null && mc.gameMode != null;
        while (NOTEBOOK.consumeClick()) {
            if (free && mc.screen == null) {
                NotebookPage.openLast();
            }
        }
        openWith(mc, SKILLS, NotebookPage.SKILLS, free);
        openWith(mc, KEYS, NotebookPage.KEYS, free);
        openWith(mc, BAG, NotebookPage.CHARACTER, free);
        openWith(mc, QUEST_JOURNAL, NotebookPage.DIARY, free);
        openWith(mc, CRAFTS, NotebookPage.CRAFTS, free);
    }

    private static void openWith(Minecraft mc, KeyMapping key, NotebookPage page, boolean free) {
        while (key.consumeClick()) {
            if (free && mc.screen == null) {
                page.open();
            }
        }
    }

    /** A lista de jogadores do Minecraft mora na mesma tecla do caderno: não aparece, a menos que mude de tecla. */
    public static boolean hidesPlayerList(Minecraft mc) {
        return mc.options.keyPlayerList.getKey().equals(NOTEBOOK.getKey());
    }

    /** Como o E do jogo: montado, quem abre é o servidor. */
    public static void openInventory(Minecraft mc) {
        if (mc.gameMode.isServerControlledInventory()) {
            mc.player.sendOpenInventory();
        } else {
            mc.setScreen(new InventoryScreen(mc.player));
        }
    }
}
