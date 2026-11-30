package com.oldstories.skill;

import java.util.HashMap;
import java.util.Map;

import com.oldstories.spell.ShieldFx;
import com.oldstories.spell.SkillRun;

/**
 * Estado de combate de um jogador: recargas, conjuração em andamento e escudo.
 * Temporário: não é salvo e zera ao morrer ou relogar.
 * Os tempos são em "game time" do mundo (ticks).
 */
public class SkillState {
    final Map<String, Long> cooldownUntil = new HashMap<>();
    long globalCooldownUntil;

    Skill castingSkill;
    long castStart;
    long castEnd;
    /** Skill V2 em conjuração (a linha do tempo começou: alvo fixado, telegrafia no chão). */
    SkillRun run;

    float shield;
    float shieldMax;
    long shieldUntil;
    /** Casca e quebra do escudo V2 (null: escudo antigo, sem casca). */
    ShieldFx shieldFx;

    private boolean combatMode;

    long dodgeInvulnerableUntil;
    long dodgeCooldownUntil;
    /** A última esquiva e quantas vieram coladas (fadiga, docs/EQUIPAMENTO.md 3.4). */
    long lastDodge = Long.MIN_VALUE / 2;
    int dodgeChain;

    public boolean isCombatMode() {
        return combatMode;
    }

    public void setCombatMode(boolean combatMode) {
        this.combatMode = combatMode;
    }

    public boolean isCasting() {
        return castingSkill != null;
    }

    void startCast(Skill skill, long start, long end) {
        castingSkill = skill;
        castStart = start;
        castEnd = end;
    }

    /** Interrompe a skill V2 em conjuração, se houver (a telegrafia some). */
    void cancelRun() {
        if (run != null) {
            run.cancel();
            run = null;
        }
    }

    void clearCast() {
        castingSkill = null;
        castStart = 0;
        castEnd = 0;
    }

    public long cooldownUntil(Skill skill) {
        return cooldownUntil.getOrDefault(skill.id().toString(), 0L);
    }

    public long globalCooldownUntil() {
        return globalCooldownUntil;
    }

    public Skill castingSkill() {
        return castingSkill;
    }

    public long castStart() {
        return castStart;
    }

    public long castEnd() {
        return castEnd;
    }

    public float shield() {
        return shield;
    }

    public float shieldMax() {
        return shieldMax;
    }
}
