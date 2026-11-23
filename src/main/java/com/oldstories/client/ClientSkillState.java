package com.oldstories.client;

import java.util.Arrays;

import com.oldstories.network.SyncSkillStatePayload;
import com.oldstories.player.ClassDefinition;
import com.oldstories.player.StatFormulas;

/**
 * Cópia no cliente do estado de skills, recebida do servidor e contada para baixo a cada tick.
 * Só guarda dados (sem classes exclusivas do cliente), então é seguro ser referenciada pelo registro de pacotes.
 */
public final class ClientSkillState {
    private ClientSkillState() {}

    private static final int SLOTS = ClassDefinition.SKILL_BAR_SIZE;

    private static final SyncSkillStatePayload.Slot[] slots = new SyncSkillStatePayload.Slot[SLOTS];
    private static final int[] cooldownRemaining = new int[SLOTS];
    private static int globalCooldownRemaining;
    private static String castingName = "";
    private static int castTotal;
    private static int castRemaining;
    private static float shield;
    private static float shieldMax;

    static {
        reset();
    }

    public static void update(SyncSkillStatePayload payload) {
        for (int i = 0; i < SLOTS; i++) {
            slots[i] = i < payload.slots().size() ? payload.slots().get(i) : SyncSkillStatePayload.Slot.EMPTY;
            cooldownRemaining[i] = i < payload.cooldownRemaining().length ? payload.cooldownRemaining()[i] : 0;
        }
        globalCooldownRemaining = payload.globalCooldownRemaining();
        castingName = payload.castingName();
        castTotal = payload.castTotal();
        castRemaining = payload.castRemaining();
        shield = payload.shield();
        shieldMax = payload.shieldMax();
    }

    /** Conta os tempos para baixo entre um envio do servidor e outro. */
    public static void tick() {
        for (int i = 0; i < SLOTS; i++) {
            if (cooldownRemaining[i] > 0) {
                cooldownRemaining[i]--;
            }
        }
        if (globalCooldownRemaining > 0) {
            globalCooldownRemaining--;
        }
        if (castRemaining > 0) {
            castRemaining--;
        }
    }

    public static void reset() {
        Arrays.fill(slots, SyncSkillStatePayload.Slot.EMPTY);
        Arrays.fill(cooldownRemaining, 0);
        globalCooldownRemaining = 0;
        castingName = "";
        castTotal = 0;
        castRemaining = 0;
        shield = 0;
        shieldMax = 0;
    }

    /** A skill no slot, ou null se vazio. */
    public static SyncSkillStatePayload.Slot skillInSlot(int slot) {
        SyncSkillStatePayload.Slot info = slots[slot];
        return info.isEmpty() ? null : info;
    }

    /** Fração da recarga que falta (0 = pronta, 1 = acabou de usar), já considerando a recarga global. */
    public static float cooldownFraction(int slot) {
        SyncSkillStatePayload.Slot skill = skillInSlot(slot);
        if (skill == null) {
            return 0;
        }
        float own = skill.cooldownTicks() > 0 ? cooldownRemaining[slot] / (float) skill.cooldownTicks() : 0;
        float global = globalCooldownRemaining / (float) StatFormulas.GLOBAL_COOLDOWN_TICKS;
        return Math.min(1, Math.max(own, global));
    }

    /** Ticks de recarga própria que faltam (sem a global). */
    public static int cooldownRemaining(int slot) {
        return cooldownRemaining[slot];
    }

    public static boolean isCasting() {
        return !castingName.isEmpty() && castTotal > 0;
    }

    public static String castingName() {
        return castingName;
    }

    /** Progresso da conjuração de 0 a 1. */
    public static float castProgress() {
        if (castTotal <= 0) {
            return 0;
        }
        return 1F - castRemaining / (float) castTotal;
    }

    public static float shield() {
        return shield;
    }

    public static float shieldMax() {
        return shieldMax;
    }
}
