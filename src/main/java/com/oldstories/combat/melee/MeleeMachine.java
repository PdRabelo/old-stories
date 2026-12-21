package com.oldstories.combat.melee;

import java.util.ArrayDeque;
import java.util.Objects;

import javax.annotation.Nullable;

import net.minecraft.resources.ResourceLocation;
import net.minecraft.util.Mth;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.phys.Vec3;

/**
 * A máquina de estados do golpe (docs/COMBATE_CORPO_A_CORPO.md 4.3), em código comum (D10 do docs/LAB_COMBATE.md):
 * o cliente roda uma para a animação sair na hora, o servidor roda outra para o acerto e o dano, e o jogador falso do
 * laboratório manda as mesmas entradas. As duas recebem a mesma sequência de "apertou" e "soltou" e andam um tick de
 * cada vez, então chegam aos mesmos golpes.
 *
 * <ul>
 * <li><b>Clique</b> (soltar antes do {@code charge_ticks} da família): o próximo golpe da sequência.
 * <li><b>Segurar e soltar</b> depois do {@code charge_ticks}: o golpe pesado. A carga conta desde o aperto.
 * <li><b>Fila:</b> o clique dado na recuperação, ou até {@code buffer_ticks} antes do fim, sai quando o golpe acaba.
 * <li><b>Sequência:</b> parado mais que {@code combo_reset_ticks} depois de um golpe, volta ao primeiro. O pesado
 * também volta ao primeiro.
 * <li><b>Velocidade de ataque:</b> divide o preparo e a recuperação por {@code 1 + attack_speed/100} (mínimo 1 tick
 * cada); o ativo não muda.
 * <li><b>Esquiva:</b> cancela o golpe no preparo e na recuperação (regras {@code cancel}), nunca no ativo; durante a carga,
 * perde a carga.
 * </ul>
 */
public final class MeleeMachine {

    public enum Phase { IDLE, CHARGING, WINDUP, ACTIVE, RECOVER }

    /** O grupo de acerto da mão secundária (adagas duplas). */
    public static final int OFFHAND = -1;

    /** O que a máquina precisa saber do mundo neste tick. */
    public interface Context {
        /** A família em uso (null: sem arma de corpo a corpo). */
        @Nullable
        ResourceLocation familyId();

        /** Velocidade de ataque em % (a geral mais a da maestria da família). */
        float attackSpeed();

        /** Pode golpear agora (vivo, não atordoado, não bloqueando). */
        boolean canAct();
    }

    /** O que aconteceu no tick (o servidor resolve os acertos, o cliente anima). */
    public interface Listener {
        default void started(Swing swing) {}

        /** Um tick ativo: {@code group} é o acerto ({@code 0..strikes-1}) ou {@link #OFFHAND}; {@code tick} dentro dele. */
        default void activeTick(Swing swing, int group, int tick) {}

        default void ended(Swing swing, boolean canceled) {}

        /** A carga apareceu (passou da tolerância do clique) ou sumiu sem golpe. */
        default void charging(boolean on) {}
    }

    /** Listener que não faz nada. */
    public static final Listener NONE = new Listener() {};

    /** Um golpe em andamento, com os ticks já ajustados pela velocidade de ataque. */
    public record Swing(ResourceLocation familyId, WeaponFamily family, int index, WeaponFamily.Move move, int windup,
                        int active, int recover, int cancelAt, int serial) {
        public boolean heavy() {
            return index < 0;
        }

        public int length() {
            return windup + active + recover;
        }
    }

    private final ArrayDeque<Boolean> inputs = new ArrayDeque<>();

    private Phase phase = Phase.IDLE;
    /** Ticks já passados na fase atual. */
    private int phaseTick;
    /** Ticks desde o começo do ativo (a mão secundária bate depois dele); -1 antes do ativo. */
    private int sinceActive = -1;
    private boolean held;
    /** Ticks segurando o botão, desde o aperto. */
    private int heldTicks;
    /** Perdeu a carga (esquivou carregando): o botão não vale até ser solto. */
    private boolean suppressed;
    /** Clique guardado para quando o golpe acabar. */
    private boolean buffered;
    private boolean bufferedReleased;
    /** A carga já foi anunciada (passou da tolerância). */
    private boolean announced;
    private int combo;
    private int idleTicks = 1000;
    @Nullable
    private Swing swing;
    private int serial;
    @Nullable
    private ResourceLocation familyId;

    // --- Entradas (chegam a qualquer hora; valem no próximo tick) ---

    public void press() {
        inputs.add(Boolean.TRUE);
    }

    public void release() {
        inputs.add(Boolean.FALSE);
    }

    // --- O tick ---

    public void tick(Context ctx, Listener l) {
        MeleeRules rules = MeleeRules.get();
        ResourceLocation id = ctx.familyId();
        WeaponFamily family = WeaponFamilies.get(id);
        boolean can = family != null && ctx.canAct();
        if (!Objects.equals(id, familyId) || !can) {
            if (phase != Phase.IDLE) {
                cancel(l);                    // trocou de arma, atordoado, bloqueando, sem arma
            }
            familyId = id;
            if (!can) {
                while (!inputs.isEmpty()) {
                    held = inputs.poll();
                }
                heldTicks = 0;
                suppressed = held;            // o botão já estava apertado: precisa soltar e apertar de novo
                buffered = false;
                idleTicks++;
                return;
            }
        }
        while (!inputs.isEmpty()) {
            if (inputs.poll()) {
                onPress(rules);
            } else {
                onRelease(family, ctx, rules, l);
            }
        }
        switch (phase) {
            case IDLE -> {
                idleTicks++;
                if (idleTicks > rules.comboResetTicks()) {
                    combo = 0;
                }
            }
            case CHARGING -> {
                if (!announced && heldTicks >= rules.chargeGraceTicks()) {
                    announced = true;
                    l.charging(true);
                }
            }
            default -> advance(family, ctx, rules, l);
        }
        if (held && !suppressed) {
            heldTicks++;
        }
    }

    private void onPress(MeleeRules rules) {
        held = true;
        heldTicks = 0;
        suppressed = false;
        switch (phase) {
            case IDLE -> enterCharging(rules);
            case CHARGING -> { }
            default -> {
                if (phase == Phase.RECOVER || remaining() <= rules.bufferTicks()) {
                    buffered = true;
                    bufferedReleased = false;
                }
            }
        }
    }

    private void onRelease(WeaponFamily family, Context ctx, MeleeRules rules, Listener l) {
        held = false;
        if (suppressed) {
            suppressed = false;
            return;
        }
        if (phase == Phase.CHARGING) {
            boolean heavy = heldTicks >= family.chargeTicks();
            if (announced && !heavy) {
                l.charging(false);
            }
            announced = false;
            start(heavy ? -1 : nextLight(family), family, ctx, l);
        } else if (buffered) {
            bufferedReleased = true;
        }
    }

    private void advance(WeaponFamily family, Context ctx, MeleeRules rules, Listener l) {
        Swing s = swing;
        if (s == null) {
            phase = Phase.IDLE;
            return;
        }
        if (phase == Phase.ACTIVE) {
            int strikes = s.move().strikes();
            int group = strikes > 1 ? Math.min(strikes - 1, phaseTick * strikes / s.active()) : 0;
            l.activeTick(s, group, phaseTick);
        }
        if (sinceActive >= 0) {
            if (s.move().offhand().isPresent()) {
                int delay = s.move().offhand().get().delay();
                if (sinceActive >= delay && sinceActive < delay + s.active()) {
                    l.activeTick(s, OFFHAND, sinceActive - delay);
                }
            }
            sinceActive++;
        }
        if (swing != s) {
            return;                                   // o listener cancelou no meio
        }
        phaseTick++;
        if (phase == Phase.WINDUP && phaseTick >= s.windup()) {
            phase = Phase.ACTIVE;
            phaseTick = 0;
            sinceActive = 0;
        } else if (phase == Phase.ACTIVE && phaseTick >= s.active()) {
            phase = Phase.RECOVER;
            phaseTick = 0;
        } else if (phase == Phase.RECOVER && phaseTick >= s.recover()) {
            finish(family, ctx, rules, l);
        }
    }

    private void finish(WeaponFamily family, Context ctx, MeleeRules rules, Listener l) {
        Swing s = swing;
        swing = null;
        phase = Phase.IDLE;
        phaseTick = 0;
        sinceActive = -1;
        idleTicks = 0;
        if (s != null) {
            l.ended(s, false);
        }
        if (buffered) {
            buffered = false;
            if (bufferedReleased) {
                start(nextLight(family), family, ctx, l);
                return;
            }
        }
        if (held && !suppressed) {
            enterCharging(rules);
            if (heldTicks >= rules.chargeGraceTicks()) {
                announced = true;
                l.charging(true);
            }
        }
    }

    private void enterCharging(MeleeRules rules) {
        phase = Phase.CHARGING;
        phaseTick = 0;
        announced = false;
    }

    private int nextLight(WeaponFamily family) {
        int index = Math.floorMod(combo, family.combo().size());
        combo = (index + 1) % family.combo().size();
        return index;
    }

    private void start(int index, WeaponFamily family, Context ctx, Listener l) {
        if (index < 0) {
            combo = 0;                                // o pesado fecha a sequência
        }
        WeaponFamily.Move move = family.move(index);
        float speed = 1F + Math.max(-90F, ctx.attackSpeed()) / 100F;
        int windup = Math.max(1, Math.round(move.windup() / speed));
        int recover = Math.max(1, Math.round(move.recover() / speed));
        int cancelAt = Math.min(recover, Math.round(move.cancelTick() / speed));
        serial++;
        swing = new Swing(familyId, family, index, move, windup, move.active(), recover, cancelAt, serial);
        phase = Phase.WINDUP;
        phaseTick = 0;
        sinceActive = -1;
        buffered = false;
        idleTicks = 0;
        l.started(swing);
    }

    /** Ticks até o fim do golpe atual (0 sem golpe). */
    private int remaining() {
        Swing s = swing;
        if (s == null) {
            return 0;
        }
        return switch (phase) {
            case WINDUP -> s.windup() - phaseTick + s.active() + s.recover();
            case ACTIVE -> s.active() - phaseTick + s.recover();
            case RECOVER -> s.recover() - phaseTick;
            default -> 0;
        };
    }

    /** Interrompe tudo (troca de arma, atordoamento, morte). */
    public void cancel(Listener l) {
        Swing s = swing;
        swing = null;
        if (announced) {
            l.charging(false);
        }
        announced = false;
        phase = Phase.IDLE;
        phaseTick = 0;
        sinceActive = -1;
        buffered = false;
        if (s != null) {
            l.ended(s, true);
        }
    }

    // --- Esquiva (seção 8) ---

    /** A esquiva pode sair agora? {@code slack}: ticks de folga antes do {@code cancel_at} (o servidor, pela rede). */
    public boolean canDodge(int slack) {
        MeleeRules.Cancel c = MeleeRules.get().cancel();
        return switch (phase) {
            case IDLE, CHARGING -> true;
            case WINDUP -> c.windup();
            case ACTIVE -> c.active() || (slack > 0 && swing != null && phaseTick >= swing.active() - slack);
            case RECOVER -> swing == null || phaseTick >= swing.cancelAt() - slack;
        };
    }

    /** O índice do próximo golpe leve da sequência (sem mexer nela), ou -1 se a carga já encheu (sai o pesado). */
    public int peekNext() {
        WeaponFamily f = WeaponFamilies.get(familyId);
        if (f == null) {
            return 0;
        }
        if (phase == Phase.CHARGING && heldTicks >= f.chargeTicks()) {
            return -1;
        }
        return Math.floorMod(combo, f.combo().size());
    }

    /** A esquiva saiu: cancela a recuperação, ou perde a carga. */
    public void dodged(Listener l) {
        if (phase == Phase.CHARGING) {
            if (announced) {
                l.charging(false);
            }
            announced = false;
            phase = Phase.IDLE;
            suppressed = held;
            heldTicks = 0;
        } else if (phase != Phase.IDLE) {
            cancel(l);
        }
        buffered = false;
    }

    // --- Leitura (animação, HUD, movimento) ---

    public Phase phase() {
        return phase;
    }

    public int phaseTick() {
        return phaseTick;
    }

    @Nullable
    public Swing swing() {
        return swing;
    }

    /** Ticks de carga (só vale na fase {@link Phase#CHARGING}). */
    public int heldTicks() {
        return heldTicks;
    }

    /** A carga passou da tolerância do clique (mostra a pose e anda devagar). */
    public boolean chargeShown() {
        return phase == Phase.CHARGING && announced;
    }

    /** Fração da carga do pesado (0 a 1). */
    public float chargeProgress() {
        WeaponFamily f = WeaponFamilies.get(familyId);
        return phase != Phase.CHARGING || f == null ? 0F : Mth.clamp(heldTicks / (float) f.chargeTicks(), 0F, 1F);
    }

    /** Ticks desde o começo do golpe atual (0 sem golpe). */
    public int swingElapsed() {
        Swing s = swing;
        if (s == null) {
            return 0;
        }
        return switch (phase) {
            case WINDUP -> phaseTick;
            case ACTIVE -> s.windup() + phaseTick;
            case RECOVER -> s.windup() + s.active() + phaseTick;
            default -> 0;
        };
    }

    public boolean busy() {
        return phase != Phase.IDLE;
    }

    /**
     * Fração da velocidade de andar agora (4.3): carregando (passada a tolerância) {@code charge_move}, golpeando
     * {@code swing_move}. Quem controla o movimento (o cliente, o jogador falso) multiplica a entrada por isso.
     */
    public float moveFactor() {
        MeleeRules rules = MeleeRules.get();
        return switch (phase) {
            case CHARGING -> announced ? rules.chargeMove() : 1F;
            case WINDUP, ACTIVE -> rules.swingMove();
            case RECOVER -> rules.cancel().recoverMove();
            default -> 1F;
        };
    }

    /**
     * O passo do golpe ({@code step}, em blocos), do lado de quem controla o movimento: no começo do ativo, um impulso
     * na direção do olhar (no chão o atrito come ~45% por tick, então a velocidade é a distância × 0,45).
     */
    public static void applyStep(Player player, float step) {
        if (step <= 0F || player.isSpectator() || player.getAbilities().flying) {
            return;
        }
        float yaw = player.getYRot() * Mth.DEG_TO_RAD;
        Vec3 forward = new Vec3(-Mth.sin(yaw), 0, Mth.cos(yaw));
        double speed = step * (player.onGround() ? 0.45 : 0.09);
        Vec3 motion = player.getDeltaMovement();
        player.setDeltaMovement(forward.x * speed, motion.y, forward.z * speed);
    }
}
