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
    /** Cargas disponíveis (skill com {@code maxCharges} > 1); o relógio enche uma a cada recarga. */
    private static final int[] charges = new int[SLOTS];
    private static int globalCooldownRemaining;
    private static String castingName = "";
    private static int castTotal;
    private static int castRemaining;
    /** Conjuração de segurar: ticks até encher (0 = não é). */
    private static int castFull;
    private static float shield;
    private static float shieldMax;

    static {
        reset();
    }

    public static void update(SyncSkillStatePayload payload) {
        for (int i = 0; i < SLOTS; i++) {
            slots[i] = i < payload.slots().size() ? payload.slots().get(i) : SyncSkillStatePayload.Slot.EMPTY;
            cooldownRemaining[i] = i < payload.cooldownRemaining().length ? payload.cooldownRemaining()[i] : 0;
            charges[i] = i < payload.charges().length ? payload.charges()[i] : 0;
        }
        globalCooldownRemaining = payload.globalCooldownRemaining();
        castingName = payload.castingName();
        castTotal = payload.castTotal();
        castRemaining = payload.castRemaining();
        castFull = payload.castFull();
        shield = payload.shield();
        shieldMax = payload.shieldMax();
    }

    /** Conta os tempos para baixo entre um envio do servidor e outro. */
    public static void tick() {
        for (int i = 0; i < SLOTS; i++) {
            if (cooldownRemaining[i] > 0) {
                cooldownRemaining[i]--;
                SyncSkillStatePayload.Slot slot = slots[i];
                if (cooldownRemaining[i] == 0 && slot.maxCharges() > 1 && charges[i] < slot.maxCharges()) {
                    charges[i]++;                               // uma carga encheu; a próxima começa a contar
                    if (charges[i] < slot.maxCharges()) {
                        cooldownRemaining[i] = slot.cooldownTicks();
                    }
                }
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
        Arrays.fill(charges, 0);
        globalCooldownRemaining = 0;
        castingName = "";
        castTotal = 0;
        castRemaining = 0;
        castFull = 0;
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
        boolean hasCharge = skill.maxCharges() > 1 && charges[slot] > 0;     // com carga guardada, está pronta
        float own = !hasCharge && skill.cooldownTicks() > 0 ? cooldownRemaining[slot] / (float) skill.cooldownTicks() : 0;
        float global = globalCooldownRemaining / (float) StatFormulas.GLOBAL_COOLDOWN_TICKS;
        return Math.min(1, Math.max(own, global));
    }

    /** Ticks de recarga própria que faltam (sem a global); com carga guardada, 0 (a skill está pronta). */
    public static int cooldownRemaining(int slot) {
        SyncSkillStatePayload.Slot skill = slots[slot];
        return skill.maxCharges() > 1 && charges[slot] > 0 ? 0 : cooldownRemaining[slot];
    }

    /** A skill do slot sairia agora: recarregada, com mana e stamina para pagar. */
    public static boolean isReady(int slot) {
        SyncSkillStatePayload.Slot skill = skillInSlot(slot);
        return skill != null && cooldownFraction(slot) <= 0F && ClientStatsCache.mana() >= skill.manaCost()
                && ClientStatsCache.stamina() >= skill.staminaCost();
    }

    /** Cargas disponíveis no slot (só faz sentido com {@code maxCharges} > 1). */
    public static int charges(int slot) {
        return charges[slot];
    }

    /** Fração da carga que está enchendo (0 a 1), com cargas guardadas e abaixo do máximo; 0 se não há. */
    public static float chargeRefill(int slot) {
        SyncSkillStatePayload.Slot skill = slots[slot];
        if (skill.maxCharges() <= 1 || charges[slot] >= skill.maxCharges() || skill.cooldownTicks() <= 0) {
            return 0;
        }
        return 1F - cooldownRemaining[slot] / (float) skill.cooldownTicks();
    }

    public static boolean isCasting() {
        return !castingName.isEmpty() && castTotal > 0;
    }

    /** A conjuração em curso é de segurar a tecla. */
    public static boolean isCharging() {
        return isCasting() && castFull > 0;
    }

    /** Quanto a carga encheu (0 a 1). */
    public static float charge(float partialTick) {
        return castFull <= 0 ? 0 : Math.min(1F, (castTotal - castRemaining + partialTick) / castFull);
    }

    /** Cheia: a fração do tempo que ainda dá para segurar. */
    public static float holdLeft(float partialTick) {
        int hold = castTotal - castFull;
        return hold <= 0 ? 0 : Math.max(0F, Math.min(1F, (castRemaining - partialTick) / hold));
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
