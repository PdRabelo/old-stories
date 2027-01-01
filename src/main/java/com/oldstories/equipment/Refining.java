package com.oldstories.equipment;

import java.util.HashMap;
import java.util.Map;
import java.util.UUID;

import com.oldstories.entity.NpcEntity;
import com.oldstories.network.OpenRefinePayload;
import com.oldstories.network.RefineActionPayload;
import com.oldstories.network.RefineResultPayload;
import com.oldstories.player.MainInventory;
import com.oldstories.player.Places;
import com.oldstories.player.PlayerStats;
import com.oldstories.player.PlayerStatsManager;
import com.oldstories.registry.ModDataComponents;

import net.minecraft.ChatFormatting;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.entity.player.Inventory;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.neoforged.neoforge.network.PacketDistributor;

/**
 * O refino e o conserto no ferreiro, no servidor (docs/REFINO.md).
 *
 * <p>O cliente só diz "a peça do lugar N, que está em +L, com ou sem proteção"; a regra, a chance, o custo e o sorteio são daqui. O
 * jogador precisa continuar perto de quem abriu a bancada. Tudo é conferido antes de gastar: ou acontece inteiro, ou nada muda.
 */
public final class Refining {
    private Refining() {}

    private static final double MAX_DISTANCE = 8.0;
    /** Sem NPC (aberta por comando). */
    public static final int NO_NPC = -1;

    /** Quem está com a bancada aberta, e o ferreiro dela. */
    private static final Map<UUID, Integer> OPEN = new HashMap<>();
    /** O laboratório decide o próximo sorteio (0 a 100), para fotografar cada resultado. */
    private static final Map<UUID, Float> LOADED = new HashMap<>();

    public enum Outcome {
        /** Subiu um nível. */ UP,
        /** Falhou e nada aconteceu. */ KEPT,
        /** Falhou e desceu um nível. */ DROPPED,
        /** Falhou e a peça partiu. */ BROKE,
        /** Falharia partindo, e a proteção segurou. */ SAVED,
        /** A quebrada voltou inteira. */ MENDED
    }

    public static void open(ServerPlayer player, NpcEntity npc) {
        OPEN.put(player.getUUID(), npc == null ? NO_NPC : npc.getId());
        PacketDistributor.sendToPlayer(player, new OpenRefinePayload(npc == null ? NO_NPC : npc.getId()));
    }

    /** A peça do lugar {@code index} entra na bancada: tem regra de refino (inteira ou quebrada). */
    public static boolean fits(ItemStack stack) {
        return RefineRules.of(stack) != null;
    }

    /**
     * A peça que o conserto da do lugar {@code broken} gasta: outra igual e inteira, a menos refinada e a de qualidade mais baixa. Nunca a
     * que está na mão ou no corpo. Devolve -1 se não há.
     */
    public static int spare(Player player, int broken) {
        Inventory inventory = player.getInventory();
        ItemStack piece = inventory.getItem(broken);
        int best = -1;
        for (int i = 0; i < inventory.items.size(); i++) {
            ItemStack stack = inventory.items.get(i);
            if (i == broken || !stack.is(piece.getItem()) || !Places.spendable(player, i) || EquipmentState.of(stack).broken()) {
                continue;
            }
            if (best < 0 || worth(stack) < worth(inventory.items.get(best))) {
                best = i;
            }
        }
        return best;
    }

    private static float worth(ItemStack stack) {
        EquipmentState state = EquipmentState.of(stack);
        return state.refine() * 10F + state.statBonus() + state.bonuses().size() * 0.01F;
    }

    // --- Agir ---

    public static void act(ServerPlayer player, RefineActionPayload action) {
        if (!stillThere(player) || action.slot() < 0 || action.slot() > Places.OFF_HAND || player.isUsingItem()) {
            return;
        }
        ItemStack stack = player.getInventory().getItem(action.slot());
        EquipmentState state = EquipmentState.of(stack);
        RefineRules rules = RefineRules.of(stack);
        if (rules == null || state.refine() != action.level() || state.broken() != action.mend()) {
            return;                                               // a peça mudou desde que o cliente a mostrou
        }
        if (action.mend()) {
            mend(player, action.slot(), stack, state);
        } else {
            refine(player, action, stack, state, rules);
        }
    }

    private static void refine(ServerPlayer player, RefineActionPayload action, ItemStack stack, EquipmentState state, RefineRules rules) {
        int level = state.refine();
        RefineRules.Step step = rules.next(level);
        if (step == null) {
            return;
        }
        Inventory inventory = player.getInventory();
        PlayerStats stats = PlayerStatsManager.get(player);
        Item guard = action.protect() ? rules.protectionFor(level + 1) : null;
        if (action.protect() && guard == null || stats.getCoins() < step.coins()
                || MainInventory.count(inventory, rules.oreItem()) < step.ore()
                || guard != null && MainInventory.count(inventory, guard) < 1) {
            return;                                               // a tela já não deixa: quem chega aqui está atrasado ou trapaceando
        }
        MainInventory.remove(inventory, rules.oreItem(), step.ore());
        if (guard != null) {
            MainInventory.remove(inventory, guard, 1);
        }
        stats.setCoins(stats.getCoins() - step.coins());

        float roll = roll(player);
        Outcome outcome = outcome(roll, step, guard != null);
        EquipmentState next = switch (outcome) {
            case UP -> state.withRefine(level + 1);
            case DROPPED -> state.withRefine(level - 1);
            case BROKE -> state.shattered();
            default -> state;
        };
        finish(player, action.slot(), stack, state, next, outcome, roll);
    }

    static Outcome outcome(float roll, RefineRules.Step step, boolean guarded) {
        if (roll < step.chance()) {
            return Outcome.UP;
        }
        if (step.fail() == RefineRules.Fail.KEEP) {
            return Outcome.KEPT;
        }
        return guarded ? Outcome.SAVED : step.fail() == RefineRules.Fail.DROP ? Outcome.DROPPED : Outcome.BROKE;
    }

    private static float roll(ServerPlayer player) {
        Float loaded = LOADED.remove(player.getUUID());
        return loaded != null ? loaded : player.getRandom().nextFloat() * 100F;
    }

    /** O próximo sorteio deste jogador já sai decidido (só o laboratório chama). */
    public static void load(ServerPlayer player, float roll) {
        LOADED.put(player.getUUID(), roll);
    }

    private static void mend(ServerPlayer player, int slot, ItemStack stack, EquipmentState state) {
        int spare = spare(player, slot);
        if (spare < 0) {
            return;
        }
        player.getInventory().setItem(spare, ItemStack.EMPTY);
        finish(player, slot, stack, state, state.mended(), Outcome.MENDED, 50F);
    }

    private static void finish(ServerPlayer player, int slot, ItemStack stack, EquipmentState before, EquipmentState after, Outcome outcome,
                               float roll) {
        stack.set(ModDataComponents.EQUIPMENT_STATE.get(), after);
        player.getInventory().setChanged();
        if (after.broken() && Places.managed(player)) {
            Places.sweep(player);                                 // quebrou na mão ou no corpo: vai para a mochila
        }
        PlayerStatsManager.refresh(player);
        PlayerStatsManager.sync(player);
        int now = slot;                                           // onde a peça foi parar
        for (int i = 0; i <= Places.OFF_HAND; i++) {
            if (player.getInventory().getItem(i) == stack) {
                now = i;
            }
        }
        PacketDistributor.sendToPlayer(player, new RefineResultPayload(now, outcome, roll, before.refine(), after.refine()));
    }

    private static boolean stillThere(ServerPlayer player) {
        Integer npc = OPEN.get(player.getUUID());
        if (npc == null || !player.isAlive()) {
            return false;
        }
        if (npc == NO_NPC || player.level().getEntity(npc) instanceof NpcEntity smith && smith.isAlive()
                && player.distanceToSqr(smith) <= MAX_DISTANCE * MAX_DISTANCE) {
            return true;
        }
        OPEN.remove(player.getUUID());
        player.displayClientMessage(Component.translatable("message.oldstories.refine.far").withStyle(ChatFormatting.RED), true);
        return false;
    }

    // --- Limpeza ---

    public static void forget(ServerPlayer player) {
        OPEN.remove(player.getUUID());
        LOADED.remove(player.getUUID());
    }

    public static void clear() {
        OPEN.clear();
        LOADED.clear();
    }
}
