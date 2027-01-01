package com.oldstories.network;

import com.oldstories.client.ClientDamageNumbers;
import com.oldstories.client.ClientSkillState;
import com.oldstories.client.ClientProfessions;
import com.oldstories.client.ClientQuestLog;
import com.oldstories.client.ClientStatsCache;
import com.oldstories.client.ClientSmithing;
import com.oldstories.client.ClientWorkshop;
import com.oldstories.combat.CombatMode;
import com.oldstories.dialogue.DialogueManager;
import com.oldstories.poster.PosterViews;
import com.oldstories.player.PlayerStatsManager;
import com.oldstories.shop.ShopManager;
import com.oldstories.skill.SkillManager;
import com.oldstories.smithing.Forging;
import com.oldstories.smithing.Quenching;
import com.oldstories.smithing.Sharpening;
import com.oldstories.smithing.WorkshopSessions;

import net.minecraft.server.level.ServerPlayer;
import net.neoforged.neoforge.network.event.RegisterPayloadHandlersEvent;
import net.neoforged.neoforge.network.registration.PayloadRegistrar;

/** Registra os pacotes trocados entre cliente e servidor. */
public final class ModNetwork {
    private ModNetwork() {}

    /** Mude quando o formato dos pacotes mudar, para clientes desatualizados não conectarem. */
    private static final String PROTOCOL_VERSION = "33";

    public static void register(RegisterPayloadHandlersEvent event) {
        PayloadRegistrar registrar = event.registrar(PROTOCOL_VERSION);

        registrar.playToClient(SyncStatsPayload.TYPE, SyncStatsPayload.STREAM_CODEC,
                (payload, context) -> context.enqueueWork(() -> ClientStatsCache.update(payload)));

        registrar.playToClient(SyncQuestLogPayload.TYPE, SyncQuestLogPayload.STREAM_CODEC,
                (payload, context) -> context.enqueueWork(() -> ClientQuestLog.update(payload)));

        registrar.playToClient(SyncProfessionsPayload.TYPE, SyncProfessionsPayload.STREAM_CODEC,
                (payload, context) -> context.enqueueWork(() -> ClientProfessions.update(payload)));

        registrar.playToClient(SyncSkillStatePayload.TYPE, SyncSkillStatePayload.STREAM_CODEC,
                (payload, context) -> context.enqueueWork(() -> ClientSkillState.update(payload)));

        // árvore de skills (docs/CLASSES_MAGO.md seção 8)
        registrar.playToClient(SyncSkillTreePayload.TYPE, SyncSkillTreePayload.STREAM_CODEC,
                (payload, context) -> context.enqueueWork(() -> com.oldstories.client.ClientSkillTree.update(payload)));
        registrar.playToServer(SkillTreeActionPayload.TYPE, SkillTreeActionPayload.STREAM_CODEC,
                (payload, context) -> context.enqueueWork(() -> {
                    if (context.player() instanceof ServerPlayer player) {
                        com.oldstories.skill.SkillTrees.handle(player, payload);
                    }
                }));

        registrar.playToServer(UseSkillPayload.TYPE, UseSkillPayload.STREAM_CODEC,
                (payload, context) -> context.enqueueWork(() -> {
                    if (context.player() instanceof ServerPlayer player) {
                        SkillManager.tryUse(player, payload.slot(), payload.forward(), payload.left(), true);
                    }
                }));
        registrar.playToServer(ReleaseSkillPayload.TYPE, ReleaseSkillPayload.STREAM_CODEC,
                (payload, context) -> context.enqueueWork(() -> {
                    if (context.player() instanceof ServerPlayer player) {
                        SkillManager.releaseKey(player, payload.slot());
                    }
                }));

        registrar.playToClient(SyncCombatModePayload.TYPE, SyncCombatModePayload.STREAM_CODEC,
                (payload, context) -> context.enqueueWork(() -> CombatMode.applySync(payload)));

        registrar.playToServer(SetCombatModePayload.TYPE, SetCombatModePayload.STREAM_CODEC,
                (payload, context) -> context.enqueueWork(() -> {
                    if (context.player() instanceof ServerPlayer player) {
                        CombatMode.request(player, payload.active());
                    }
                }));

        registrar.playToServer(BagActionPayload.TYPE, BagActionPayload.STREAM_CODEC,
                (payload, context) -> context.enqueueWork(() -> {
                    if (context.player() instanceof ServerPlayer player) {
                        switch (payload.action()) {
                            case BagActionPayload.EQUIP -> com.oldstories.player.Places.equip(player, payload.index());
                            case BagActionPayload.SORT -> com.oldstories.player.Places.sortBag(player);
                            case BagActionPayload.TAKE -> com.oldstories.player.Places.take(player, payload.index());
                            default -> { }
                        }
                    }
                }));

        registrar.playToClient(DamageNumberPayload.TYPE, DamageNumberPayload.STREAM_CODEC,
                (payload, context) -> context.enqueueWork(() -> ClientDamageNumbers.add(payload)));

        // modo de depuração dos chefes (R0 da reforma do Campeão Caído)
        registrar.playToClient(BossDebugPayload.TYPE, BossDebugPayload.STREAM_CODEC,
                (payload, context) -> context.enqueueWork(() -> ClientBridge.bossDebug.accept(payload)));
        // falas do chefe (R7): o cliente desenha, presas a quem fala
        registrar.playToClient(BossLinePayload.TYPE, BossLinePayload.STREAM_CODEC,
                (payload, context) -> context.enqueueWork(() -> ClientBridge.bossLine.accept(payload)));

        registrar.playToClient(FxPlayPayload.TYPE, FxPlayPayload.STREAM_CODEC,
                (payload, context) -> context.enqueueWork(() -> ClientBridge.playFx.accept(payload)));
        registrar.playToClient(FxReleasePayload.TYPE, FxReleasePayload.STREAM_CODEC,
                (payload, context) -> context.enqueueWork(() -> ClientBridge.releaseFx.accept(payload)));

        registrar.playToServer(DodgePayload.TYPE, DodgePayload.STREAM_CODEC,
                (payload, context) -> context.enqueueWork(() -> {
                    // corpo a corpo: a esquiva só sai do cancel_at do golpe em diante, e nunca atordoado
                    if (context.player() instanceof ServerPlayer player) {
                        com.oldstories.combat.melee.MeleeServer.handleDodge(player);
                    }
                }));

        // corpo a corpo (docs/COMBATE_CORPO_A_CORPO.md)
        registrar.playToServer(MeleeInputPayload.TYPE, MeleeInputPayload.STREAM_CODEC,
                (payload, context) -> context.enqueueWork(() -> {
                    if (context.player() instanceof ServerPlayer player) {
                        com.oldstories.combat.melee.MeleeServer.input(player, payload.down());
                    }
                }));
        registrar.playToClient(MeleeAnimPayload.TYPE, MeleeAnimPayload.STREAM_CODEC,
                (payload, context) -> context.enqueueWork(() -> ClientBridge.meleeAnim.accept(payload)));
        registrar.playToClient(MeleeHitPayload.TYPE, MeleeHitPayload.STREAM_CODEC,
                (payload, context) -> context.enqueueWork(() -> ClientBridge.meleeHit.accept(payload)));
        // corrida das skills (evento dash) e animação de skill dos outros jogadores
        registrar.playToClient(DashPayload.TYPE, DashPayload.STREAM_CODEC,
                (payload, context) -> context.enqueueWork(() -> ClientBridge.dash.accept(payload)));
        registrar.playToClient(SkillAnimPayload.TYPE, SkillAnimPayload.STREAM_CODEC,
                (payload, context) -> context.enqueueWork(() -> ClientBridge.skillAnim.accept(payload)));
        registrar.playToClient(WindupPayload.TYPE, WindupPayload.STREAM_CODEC,
                (payload, context) -> context.enqueueWork(() -> ClientBridge.windup.accept(payload)));
        registrar.playToClient(DashStopPayload.TYPE, DashStopPayload.STREAM_CODEC,
                (payload, context) -> context.enqueueWork(() -> ClientBridge.dashStop.accept(payload)));
        registrar.playToClient(HeldFxPayload.TYPE, HeldFxPayload.STREAM_CODEC,
                (payload, context) -> context.enqueueWork(() -> ClientBridge.heldFx.accept(payload)));
        registrar.playToClient(GripPayload.TYPE, GripPayload.STREAM_CODEC,
                (payload, context) -> context.enqueueWork(() -> ClientBridge.grip.accept(payload)));
        // Linha de Ley: o servidor abre o risco, o cliente o devolve pronto
        registrar.playToClient(LeyLinePayload.TYPE, LeyLinePayload.STREAM_CODEC,
                (payload, context) -> context.enqueueWork(() -> ClientBridge.leyLine.accept(payload)));
        registrar.playToServer(LeyDrawnPayload.TYPE, LeyDrawnPayload.STREAM_CODEC,
                (payload, context) -> context.enqueueWork(() -> {
                    if (context.player() instanceof ServerPlayer player) {
                        com.oldstories.spell.LeyLine.receive(player, payload);
                    }
                }));
        registrar.playToClient(LeapPayload.TYPE, LeapPayload.STREAM_CODEC,
                (payload, context) -> context.enqueueWork(() -> ClientBridge.leap.accept(payload)));
        registrar.playToServer(LeapLandPayload.TYPE, LeapLandPayload.STREAM_CODEC,
                (payload, context) -> context.enqueueWork(() -> {
                    if (context.player() instanceof ServerPlayer player) {
                        com.oldstories.combat.melee.LeapServer.landed(player);
                    }
                }));
        registrar.playToServer(DashArrivePayload.TYPE, DashArrivePayload.STREAM_CODEC,
                (payload, context) -> context.enqueueWork(() -> {
                    if (context.player() instanceof ServerPlayer player) {
                        com.oldstories.combat.melee.DashServer.arrived(player, payload.target());
                    }
                }));
        registrar.playToClient(SyncMeleePayload.TYPE, SyncMeleePayload.STREAM_CODEC,
                (payload, context) -> context.enqueueWork(() -> {
                    com.oldstories.combat.melee.WeaponFamilies.setClient(payload.families());
                    com.oldstories.combat.melee.MeleeRules.setClient(payload.rules());
                }));

        registrar.playToClient(OpenDialoguePayload.TYPE, OpenDialoguePayload.STREAM_CODEC,
                (payload, context) -> context.enqueueWork(() -> ClientBridge.openDialogue.accept(payload)));

        registrar.playToClient(CloseDialoguePayload.TYPE, CloseDialoguePayload.STREAM_CODEC,
                (payload, context) -> context.enqueueWork(() -> ClientBridge.closeDialogue.run()));

        registrar.playToServer(ChooseDialogueOptionPayload.TYPE, ChooseDialogueOptionPayload.STREAM_CODEC,
                (payload, context) -> context.enqueueWork(() -> {
                    if (context.player() instanceof ServerPlayer player) {
                        DialogueManager.choose(player, payload.npcEntityId(), payload.choice());
                    }
                }));

        registrar.playToClient(OpenShopPayload.TYPE, OpenShopPayload.STREAM_CODEC,
                (payload, context) -> context.enqueueWork(() -> ClientBridge.openShop.accept(payload)));

        registrar.playToServer(ShopCheckoutPayload.TYPE, ShopCheckoutPayload.STREAM_CODEC,
                (payload, context) -> context.enqueueWork(() -> {
                    if (context.player() instanceof ServerPlayer player) {
                        ShopManager.checkout(player, payload.lines());
                    }
                }));

        registrar.playToClient(OpenPosterPayload.TYPE, OpenPosterPayload.STREAM_CODEC,
                (payload, context) -> context.enqueueWork(() -> ClientBridge.openPoster.accept(payload)));

        registrar.playToServer(PosterActionPayload.TYPE, PosterActionPayload.STREAM_CODEC,
                (payload, context) -> context.enqueueWork(() -> {
                    if (!(context.player() instanceof ServerPlayer player)) {
                        return;
                    }
                    switch (payload.action()) {
                        case ACCEPT -> payload.pos().ifPresent(pos -> PosterViews.accept(player, pos));
                        case ABANDON -> payload.quest().ifPresent(quest -> PosterViews.abandon(player, quest));
                        case VIEW_CONTRACT -> payload.quest().ifPresent(quest -> PosterViews.openContract(player, quest));
                    }
                }));

        registrar.playToClient(SyncWorkshopPayload.TYPE, SyncWorkshopPayload.STREAM_CODEC,
                (payload, context) -> context.enqueueWork(() -> ClientWorkshop.update(payload)));

        // a resposta de um clique em desenho: o que faltava, ou o que ficou pronto
        registrar.playToClient(CuePayload.TYPE, CuePayload.STREAM_CODEC,
                (payload, context) -> context.enqueueWork(() -> ClientBridge.cue.accept(payload)));

        registrar.playToClient(SyncRentalPayload.TYPE, SyncRentalPayload.STREAM_CODEC,
                (payload, context) -> context.enqueueWork(() -> com.oldstories.client.ClientRental.update(payload)));

        // o que o jogador sabe da ferraria: receitas e ligas, conhecidas ou não (O8-4)
        registrar.playToClient(SyncSmithKnowledgePayload.TYPE, SyncSmithKnowledgePayload.STREAM_CODEC,
                (payload, context) -> context.enqueueWork(
                        () -> com.oldstories.client.ClientSmithKnowledge.update(payload)));

        registrar.playToServer(ToggleWorkshopPayload.TYPE, ToggleWorkshopPayload.STREAM_CODEC,
                (payload, context) -> context.enqueueWork(() -> {
                    if (context.player() instanceof ServerPlayer player) {
                        WorkshopSessions.toggle(player);
                    }
                }));

        // mini-jogos da ferraria (O5)
        registrar.playToClient(StartPassPayload.TYPE, StartPassPayload.STREAM_CODEC,
                (payload, context) -> context.enqueueWork(() -> ClientSmithing.startPass(payload)));
        registrar.playToClient(BeginQuenchPayload.TYPE, BeginQuenchPayload.STREAM_CODEC,
                (payload, context) -> context.enqueueWork(() -> ClientSmithing.beginQuench(payload)));
        registrar.playToClient(BeginSharpenPayload.TYPE, BeginSharpenPayload.STREAM_CODEC,
                (payload, context) -> context.enqueueWork(() -> ClientSmithing.beginSharpen(payload)));
        registrar.playToClient(EndSmithingPayload.TYPE, EndSmithingPayload.STREAM_CODEC,
                (payload, context) -> context.enqueueWork(ClientSmithing::end));
        registrar.playToServer(StrikePayload.TYPE, StrikePayload.STREAM_CODEC,
                (payload, context) -> context.enqueueWork(() -> {
                    if (context.player() instanceof ServerPlayer player) {
                        Forging.Judgment judgment = Forging.Judgment.of(payload.judgment());
                        if (!com.oldstories.smithing.Tempering.strike(player, payload.index(), judgment)) {
                            Forging.strike(player, payload.index(), judgment);
                        }
                    }
                }));
        registrar.playToServer(QuenchReleasePayload.TYPE, QuenchReleasePayload.STREAM_CODEC,
                (payload, context) -> context.enqueueWork(() -> {
                    if (context.player() instanceof ServerPlayer player) {
                        Quenching.release(player);
                    }
                }));
        registrar.playToServer(SharpenResultPayload.TYPE, SharpenResultPayload.STREAM_CODEC,
                (payload, context) -> context.enqueueWork(() -> {
                    if (context.player() instanceof ServerPlayer player) {
                        Sharpening.result(player, payload.inside());
                    }
                }));

        registrar.playToClient(SyncEquipmentPayload.TYPE, SyncEquipmentPayload.STREAM_CODEC,
                (payload, context) -> context.enqueueWork(
                        () -> com.oldstories.equipment.EquipmentDefinition.setClient(payload.definitions())));

        // o refino (docs/REFINO.md)
        registrar.playToClient(SyncRefineRulesPayload.TYPE, SyncRefineRulesPayload.STREAM_CODEC,
                (payload, context) -> context.enqueueWork(
                        () -> com.oldstories.equipment.RefineRules.setClient(payload.rules())));
        registrar.playToClient(SyncRollRulesPayload.TYPE, SyncRollRulesPayload.STREAM_CODEC,
                (payload, context) -> context.enqueueWork(
                        () -> com.oldstories.equipment.RollRules.setClient(payload.rules())));
        registrar.playToClient(OpenRefinePayload.TYPE, OpenRefinePayload.STREAM_CODEC,
                (payload, context) -> context.enqueueWork(() -> ClientBridge.openRefine.accept(payload)));
        registrar.playToClient(RefineResultPayload.TYPE, RefineResultPayload.STREAM_CODEC,
                (payload, context) -> context.enqueueWork(() -> ClientBridge.refineResult.accept(payload)));
        registrar.playToServer(RefineActionPayload.TYPE, RefineActionPayload.STREAM_CODEC,
                (payload, context) -> context.enqueueWork(() -> {
                    if (context.player() instanceof ServerPlayer player) {
                        com.oldstories.equipment.Refining.act(player, payload);
                    }
                }));
        registrar.playToServer(AnvilBenchPayload.TYPE, AnvilBenchPayload.STREAM_CODEC,
                (payload, context) -> context.enqueueWork(() -> {
                    if (context.player() instanceof ServerPlayer player) {
                        com.oldstories.smithing.Tempering.bench(player, payload.slot());
                    }
                }));

        registrar.playToClient(SyncAttributeRulesPayload.TYPE, SyncAttributeRulesPayload.STREAM_CODEC,
                (payload, context) -> context.enqueueWork(() -> ClientStatsCache.updateRules(payload)));

        registrar.playToServer(SpendAttributePointPayload.TYPE, SpendAttributePointPayload.STREAM_CODEC,
                (payload, context) -> context.enqueueWork(() -> {
                    if (context.player() instanceof ServerPlayer player) {
                        PlayerStatsManager.spendPoint(player, payload.attribute());
                    }
                }));
    }
}
