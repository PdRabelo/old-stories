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
    /** A skill apertada um pouco cedo demais: sai assim que der ({@code SkillManager}), ou null. */
    @javax.annotation.Nullable
    Queued queued;

    /** @param until depois deste tick o pedido se perde; {@code released} = a tecla já foi solta */
    record Queued(int slot, int forward, int left, boolean held, boolean released, long until) {}

    Skill castingSkill;
    long castStart;
    long castEnd;
    /** Skill V2 em conjuração (a linha do tempo começou: alvo fixado, telegrafia no chão). */
    SkillRun run;

    /** A conjuração em curso é de graça (o Golpe de Escudo do fim do Avanço): não cobra nem gasta recarga. */
    boolean castFree;
    /** Skills que podem sair de novo sem recarga, só pelo custo, até este tick (o segundo Salto Esmagador). */
    final Map<String, Long> repeatUntil = new HashMap<>();
    /** Skills com alguém preso agora: usar de novo estoura ({@code spell.Captures}). */
    final java.util.Set<String> recastReady = new java.util.HashSet<>();

    /** Conjuração de segurar ({@code spell.CastCharge}): em quantos ticks enche (0 = não é), o mínimo e a tecla já solta. */
    int chargeFull;
    int chargeMin;
    boolean chargeReleased;
    /** Quem conjura não segura tecla (laboratório): solta sozinho quando enche. */
    boolean chargeAuto;
    /** O slot da conjuração de segurar: só a tecla dele a solta. */
    int castingSlot = -1;
    /** Quantas interrupções desta conjuração já foram perdoadas ({@code cast_forgive}). */
    int castForgiven;
    /** O tick da última conjuração (começo ou saída). */
    long lastCast = Long.MIN_VALUE / 2;
    /** Quantas magias já saíram: os gestos de soltar se alternam ({@link CastStyle}). */
    int gestures;
    /** As teclas de andar do último pedido de skill (-1, 0 ou 1). */
    private int moveForward;
    private int moveLeft;

    /** A última skill que saiu, se foi repetição (não abre outra janela). */
    String repeated;

    float shield;
    float shieldMax;
    long shieldUntil;
    /** Casca e quebra do escudo V2 (null: escudo antigo, sem casca). */
    ShieldFx shieldFx;
    /** A casca que está no corpo agora (troca com o que falta do escudo). */
    ShieldFx.Worn shieldWorn;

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

    /** A tecla deixou o jogador fora do normal dele ({@code CombatMode}): construindo, ou lutando no criativo. */
    private boolean flipped;
    @javax.annotation.Nullable
    private net.minecraft.world.level.GameType gameType;
    /** O que a construção tirou do cinto, para devolver. */
    private java.util.List<com.oldstories.player.Places.Swap> buildBelt = java.util.List.of();

    public boolean isFlipped() {
        return flipped;
    }

    public void setFlipped(boolean flipped) {
        this.flipped = flipped;
    }

    /** Guarda o modo de jogo; verdadeiro se mudou desde a última vez. */
    public boolean sawGameType(net.minecraft.world.level.GameType now) {
        boolean changed = gameType != null && gameType != now;
        gameType = now;
        return changed;
    }

    public void setBuildBelt(java.util.List<com.oldstories.player.Places.Swap> swaps) {
        buildBelt = swaps;
    }

    public java.util.List<com.oldstories.player.Places.Swap> takeBuildBelt() {
        java.util.List<com.oldstories.player.Places.Swap> swaps = buildBelt;
        buildBelt = java.util.List.of();
        return swaps;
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
        castFree = false;
        chargeFull = 0;
        chargeMin = 0;
        chargeReleased = false;
        castingSlot = -1;
        castForgiven = 0;
    }

    void setMove(int forward, int left) {
        moveForward = Integer.signum(forward);
        moveLeft = Integer.signum(left);
    }

    public int moveForward() {
        return moveForward;
    }

    public int moveLeft() {
        return moveLeft;
    }

    /** Em quantos ticks a conjuração em curso enche; 0 = não é de segurar. */
    public int chargeFull() {
        return chargeFull;
    }

    /** Ticks desde a última conjuração. */
    public long sinceCast(long now) {
        return isCasting() ? 0 : now - lastCast;
    }

    /** Usar a skill agora estoura quem ela prendeu. */
    public boolean canRecast(Skill skill) {
        return recastReady.contains(skill.id().toString());
    }

    /** A skill pode repetir agora, só pelo custo? */
    public boolean canRepeat(Skill skill, long now) {
        return now < repeatUntil.getOrDefault(skill.id().toString(), 0L);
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
