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
    /**
     * Por skill, o tick em que a recarga acaba de vez (com cargas: em que todas estarão cheias; cada carga enche
     * depois da outra). Com 1 carga é a recarga de sempre. Ver {@link #cooldownUntil}, {@link #charges}.
     */
    final Map<String, Long> cooldownUntil = new HashMap<>();
    /** Skills com o efeito de carga cheia ({@code charge_fx}) tocando agora no jogador. */
    final java.util.Set<String> chargeFxOn = new java.util.HashSet<>();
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

    /** O tick em que dá para usar a skill de novo (com cargas: em que volta a haver pelo menos uma). */
    public long cooldownUntil(Skill skill) {
        long end = rechargeEnd(skill);
        int cd = skill.cooldownTicks();
        int n = skill.charges();
        return n <= 1 || cd <= 0 ? end : end - (long) (n - 1) * cd;
    }

    /** Cargas disponíveis agora (sem cargas: 1 pronta ou 0 na recarga). */
    public int charges(Skill skill, long now) {
        int n = skill.charges();
        int cd = skill.cooldownTicks();
        long left = rechargeEnd(skill) - now;
        if (cd <= 0 || left <= 0) {
            return n;
        }
        return Math.max(0, n - (int) Math.ceil(left / (double) cd));
    }

    /** Ticks até a próxima carga encher (sem cargas: o que falta da recarga); 0 = cheio. */
    public int nextChargeIn(Skill skill, long now) {
        int cd = skill.cooldownTicks();
        long left = rechargeEnd(skill) - now;
        if (cd <= 0 || left <= 0) {
            return 0;
        }
        long r = left % cd;
        return (int) (r == 0 ? cd : r);
    }

    /** A skill saiu: gasta uma carga (a recarga dela entra na fila, depois das que já estão enchendo). */
    void spendCharge(Skill skill, long now) {
        int cd = skill.cooldownTicks();
        if (cd > 0) {
            cooldownUntil.put(skill.id().toString(), Math.max(rechargeEnd(skill), now) + cd);
        }
    }

    private long rechargeEnd(Skill skill) {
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
