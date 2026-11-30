package com.oldstories.player;

/**
 * Fórmulas de progressão do personagem que ainda não foram para o JSON (nível, XP, regeneração, recarga global). Vida,
 * mana, stamina, dano físico, crítico, esquiva e o resto estão em {@link CombatRules} e {@link CharacterStats}.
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
    /**
     * Versão das regras de combate (sobe a cada /reload): os números guardados no {@link PlayerStats} são recalculados
     * quando ela muda. Vida, mana, stamina e o resto vêm de {@link CharacterStats} (JSON), não mais daqui.
     */
    private static volatile int rulesVersion;

    public static int rulesVersion() {
        return rulesVersion;
    }

    public static void bumpRulesVersion() {
        rulesVersion++;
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

    /** INT aumenta o dano mágico. */
    public static float magicDamage(float base, float perIntelligence, int intelligence) {
        return base + perIntelligence * intelligence;
    }

    /**
     * A velocidade de conjuração ({@code cast_speed}, hoje da DES; docs/EQUIPAMENTO.md 3.4) encurta o tempo de
     * conjuração. Sem cast continua sem cast.
     */
    public static int castTicks(int baseTicks, float castSpeed) {
        if (baseTicks <= 0) {
            return 0;
        }
        return Math.max(5, Math.round(baseTicks * 100F / (100F + Math.max(0F, castSpeed))));
    }

    /** XP necessária para sair do nível atual. Zero no nível máximo. */
    public static int xpToNextLevel(int level) {
        if (level >= MAX_LEVEL) {
            return 0;
        }
        return Math.round((float) (100 * Math.pow(level, 1.5)));
    }
}
