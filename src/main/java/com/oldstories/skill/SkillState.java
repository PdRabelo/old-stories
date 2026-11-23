package com.oldstories.skill;

import java.util.HashMap;
import java.util.Map;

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

    float shield;
    float shieldMax;
    long shieldUntil;

    private boolean combatMode;

    long dodgeInvulnerableUntil;
    long dodgeCooldownUntil;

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
