package com.oldstories.player;

/**
 * Fórmulas de progressão do personagem. Valores provisórios para o protótipo 1.
 * No futuro devem ir para arquivos de dados, para balancear sem recompilar.
 */
public final class StatFormulas {
    private StatFormulas() {}

    public static final int MAX_LEVEL = 50;
    public static final int BASE_ATTRIBUTE = 1;
    public static final int POINTS_PER_LEVEL = 3;

    /** Ticks sem levar dano antes de a vida começar a regenerar (20 ticks = 1 segundo). */
    public static final int HEALTH_REGEN_DELAY_TICKS = 100;
    /** Fração da vida máxima regenerada por segundo, fora de combate. */
    public static final float HEALTH_REGEN_PER_SECOND = 0.02F;
    /** Fração da mana máxima regenerada por segundo. */
    public static final float MANA_REGEN_PER_SECOND = 0.03F;
    /** Stamina regenerada por segundo (valor absoluto). */
    public static final float STAMINA_REGEN_PER_SECOND = 25.0F;

    /** VIT aumenta a vida. */
    public static float maxHealth(int level, int vitality) {
        return 100 + 10 * vitality + 5 * (level - 1);
    }

    /** INT aumenta a mana (e, a partir do M2, o dano mágico). */
    public static float maxMana(int level, int intelligence) {
        return 50 + 8 * intelligence + 3 * (level - 1);
    }

    /** AGI aumenta a stamina (e, a partir do M2, a velocidade de conjuração). */
    public static float maxStamina(int agility) {
        return 100 + 2 * agility;
    }

    /** Tempo mínimo entre duas skills quaisquer (recarga global), em ticks. */
    public static final int GLOBAL_COOLDOWN_TICKS = 12;
    /**
     * Dano mínimo, num único golpe, que interrompe uma conjuração.
     * Zero = qualquer golpe que chegue na vida interrompe. Dano absorvido inteiro pelo escudo não conta.
     * (Um limite por fração da vida máxima não funcionava: os mobs vanilla batem pouco demais.)
     */
    public static final float CAST_INTERRUPT_MIN_DAMAGE = 0.0F;
    /** Redução de velocidade de movimento enquanto conjura (0,5 = metade). */
    public static final float CASTING_SLOWDOWN = 0.5F;

    /** Stamina gasta por esquiva. */
    public static final float DODGE_STAMINA_COST = 30F;
    /** Tempo mínimo entre duas esquivas, em ticks. */
    public static final int DODGE_COOLDOWN_TICKS = 12;
    /** Janela de invulnerabilidade no começo da esquiva, em ticks (6 = 0,3 s). */
    public static final int DODGE_INVULNERABLE_TICKS = 6;
    /** Força do impulso horizontal da esquiva. */
    public static final double DODGE_SPEED = 1.1;

    /** INT aumenta o dano mágico. */
    public static float magicDamage(float base, float perIntelligence, int intelligence) {
        return base + perIntelligence * intelligence;
    }

    /** AGI encurta o tempo de conjuração. Sem cast continua sem cast. */
    public static int castTicks(int baseTicks, int agility) {
        if (baseTicks <= 0) {
            return 0;
        }
        return Math.max(5, Math.round(baseTicks * 100F / (100F + 3F * agility)));
    }

    /** XP necessária para sair do nível atual. Zero no nível máximo. */
    public static int xpToNextLevel(int level) {
        if (level >= MAX_LEVEL) {
            return 0;
        }
        return Math.round((float) (100 * Math.pow(level, 1.5)));
    }
}
