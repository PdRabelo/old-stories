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

    /** Um item por lugar da barra: a primeira skill de cada tecla e depois a segunda. */
    private static final int SLOTS = ClassDefinition.SKILL_PLACES;
    private static final int KEYS = ClassDefinition.SKILL_BAR_SIZE;

    /** Skill com cargas de primeira: gasta uma, a tecla fica na segunda por este tempo (o do Desequilibrado). */
    private static final int SECOND_AFTER_CHARGE = 60;
    /** Quanto esperar entre o toque e a carga gasta (o pedido guardado e a conjuração). */
    private static final int CHARGE_WAIT = 40;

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
    /** O lugar que está sendo conjurado (-1 = nenhum) e, em bits, os que estouram ao usar de novo. */
    private static int castingPlace = -1;
    private static int recast;
    /** Por tecla: o que falta da espera pela carga gasta, e do tempo na segunda depois dela. */
    private static final int[] chargeWait = new int[KEYS];
    private static final int[] secondFor = new int[KEYS];
    private static float shield;
    private static float shieldMax;

    static {
        reset();
    }

    public static void update(SyncSkillStatePayload payload) {
        for (int key = 0; key < KEYS; key++) {
            boolean spent = chargeWait[key] > 0 && slots[key].maxCharges() > 1 && key < payload.charges().length
                    && payload.charges()[key] < charges[key];
            if (spent) {
                chargeWait[key] = 0;
                secondFor[key] = SECOND_AFTER_CHARGE;
            }
        }
        castingPlace = payload.castingPlace();
        recast = payload.recast();
        for (int i = 0; i < SLOTS; i++) {
            slots[i] = i < payload.slots().size() ? payload.slots().get(i) : SyncSkillStatePayload.Slot.EMPTY;
            cooldownRemaining[i] = i < payload.cooldownRemaining().length ? payload.cooldownRemaining()[i] : 0;
            charges[i] = i < payload.charges().length ? payload.charges()[i] : 0;
        }
        for (int key = 0; key < KEYS; key++) {
            if (isSpent(second(key))) {
                secondFor[key] = 0;                             // saiu mesmo (o toque sem mana não conta): volta para a primeira
            }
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
        for (int key = 0; key < KEYS; key++) {
            chargeWait[key] = Math.max(0, chargeWait[key] - 1);
            secondFor[key] = Math.max(0, secondFor[key] - 1);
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
        Arrays.fill(chargeWait, 0);
        Arrays.fill(secondFor, 0);
        castingPlace = -1;
        recast = 0;
        globalCooldownRemaining = 0;
        castingName = "";
        castTotal = 0;
        castRemaining = 0;
        castFull = 0;
        shield = 0;
        shieldMax = 0;
    }

    // --- A tecla com duas skills (docs/INTERFACE_COMBATE.md 3.2) ---

    /** O lugar da segunda skill da tecla. */
    public static int second(int key) {
        return key + KEYS;
    }

    /** A tecla tem alguma skill. */
    public static boolean hasSkill(int key) {
        return !slots[key].isEmpty() || !slots[second(key)].isEmpty();
    }

    /** A tecla tem duas skills. */
    public static boolean hasPair(int key) {
        return !slots[key].isEmpty() && !slots[second(key)].isEmpty();
    }

    /**
     * O lugar que a tecla solta agora: a primeira; enquanto ela recarrega, a segunda. Só muda pelo que o jogador fez nela,
     * nunca pelo estado do alvo. Com as duas recarregando mostra a primeira, a menos que a segunda ainda possa estourar quem
     * prendeu.
     */
    public static int shown(int key) {
        int second = second(key);
        if (slots[second].isEmpty()) {
            return key;
        }
        if (slots[key].isEmpty() || isCharging() && castingPlace == second) {
            return second;                                    // a de segurar fica na tecla até sair
        }
        if (isCharging() && castingPlace == key || !isSpent(key) && secondFor[key] <= 0) {
            return key;
        }
        return !isSpent(second) || canRecast(second) && !canRecast(key) ? second : key;
    }

    /** A do lugar já foi: saindo agora, na recarga, ou com alguém preso por ela. */
    private static boolean isSpent(int place) {
        return castingPlace == place || canRecast(place) || cooldownRemaining(place) > 0;
    }

    /** A skill do lugar está sendo conjurada agora. */
    public static boolean isCastingFrom(int place) {
        return castingPlace == place;
    }

    private static boolean canRecast(int place) {
        return (recast & 1 << place) != 0;
    }

    /** O jogador pediu a skill do lugar. */
    public static void pressed(int place) {
        if (place < KEYS && slots[place].maxCharges() > 1) {
            chargeWait[place] = CHARGE_WAIT;
        }
    }

    /** A skill do lugar sairia agora, fora a recarga global: não foi usada e dá para pagar. */
    public static boolean isWaiting(int place) {
        SyncSkillStatePayload.Slot skill = skillInSlot(place);
        return skill != null && !isSpent(place) && canPay(skill);
    }

    /** A skill no lugar, ou null se vazio. */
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
        float own = skill.cooldownTicks() > 0 ? cooldownRemaining(slot) / (float) skill.cooldownTicks() : 0;
        return Math.min(1, Math.max(own, globalFraction()));
    }

    /** Fração que falta da recarga global, a pausa curta entre uma skill e outra. */
    public static float globalFraction() {
        return globalCooldownRemaining / (float) StatFormulas.GLOBAL_COOLDOWN_TICKS;
    }

    /** Ticks de recarga própria que faltam (sem a global); com carga guardada, 0 (a skill está pronta). */
    public static int cooldownRemaining(int slot) {
        SyncSkillStatePayload.Slot skill = slots[slot];
        return skill.maxCharges() > 1 && charges[slot] > 0 ? 0 : cooldownRemaining[slot];
    }

    /** A skill do slot sairia agora: recarregada, com mana e stamina para pagar. */
    public static boolean isReady(int slot) {
        SyncSkillStatePayload.Slot skill = skillInSlot(slot);
        return skill != null && cooldownFraction(slot) <= 0F && canPay(skill);
    }

    private static boolean canPay(SyncSkillStatePayload.Slot skill) {
        return ClientStatsCache.mana() >= skill.manaCost() && ClientStatsCache.stamina() >= skill.staminaCost();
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
