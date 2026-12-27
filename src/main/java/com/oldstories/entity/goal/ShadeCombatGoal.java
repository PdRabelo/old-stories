package com.oldstories.entity.goal;

import java.util.EnumSet;

import com.oldstories.entity.GeoRpgMob;
import com.oldstories.entity.PlayerRead;
import com.oldstories.mob.BossAi;
import com.oldstories.mob.BossKit;
import com.oldstories.mob.MobAttack;
import com.oldstories.mob.MobDefinition;

import net.minecraft.util.Mth;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.goal.Goal;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.phys.Vec3;

/**
 * A sombra solta da fase 3 do Campeão Caído como parceira do dono (R4 da reforma, docs/CAMPEAO_REFORMA.md;
 * "boss.partner" no JSON dela, {@link BossKit.Partner}). Voa, não alterna a vez com ele e tem papéis:
 * <ul>
 * <li><b>Sanduíche</b>: fora de golpe, rodeia o jogador do lado oposto ao dono; o jogador fica entre os dois.</li>
 * <li><b>Cortar a rota</b>: enquanto ele arma ou golpeia, ela fica atrás do jogador, do lado oposto a ele, adiantada
 * pelo passo do jogador (para onde ele fugiria). Com "press", ela não espera ali: se tem golpe pronto, investe também
 * com ele em golpe, e a regra de justiça separa os perigos.</li>
 * <li><b>Dupla</b>: quando ele começa um golpe com dupla ("duos"), ela responde com o golpe dela de modo que o primeiro
 * perigo dela caia "after" ticks depois do último dele. Ele avisa, ela fecha o lado.</li>
 * <li><b>Pressão</b>: com ele livre, escolhe pelo hábito do jogador (lido em relação ao DONO: quem foge dele leva a
 * garra que puxa de volta, quem anda de lado o mergulho, quem se cura a mordida da memória).</li>
 * <li><b>Grito</b> ("repel"): quem chega colado nela é empurrado de volta para ele.</li>
 * <li><b>Quieta</b> nos golpes "quiet" dele (o Iai): se afasta e não ataca.</li>
 * </ul>
 * A regra de justiça (perigos dela e dele nunca a menos de "gap_ticks") é do {@link GeoRpgMob#partnerConflict}: vale
 * em todo começo de golpe, dos dois lados. Atordoada (D2), não decide nada: o empurrão leva o corpo.
 */
public class ShadeCombatGoal extends Goal {
    private enum Phase { PRESS, RECOVER }

    private static final int PATH_RECALC_TICKS = 10;
    /** Desiste de investir para o golpe planejado depois disto (ticks). */
    private static final int APPROACH_TIMEOUT = 60;
    /** Peso da punição no sorteio, por ponto de leitura (vezes o "punish" da curva dela). */
    private static final double PUNISH_WEIGHT = 4.0;
    /** Sanduíche: quanto o ponto do rodeio oscila em volta do lado oposto ao dono (graus) e a que ritmo. */
    private static final double SANDWICH_SWAY = 55.0;
    private static final double SANDWICH_RATE = 0.045;
    /** Golpe quieto dele: quanto mais longe que o rodeio ela fica (blocos). */
    private static final double QUIET_EXTRA = 4.0;
    /** Dono mais longe que isto do jogador: o sanduíche vira rodeio comum. */
    private static final double SANDWICH_MAX = 12.0;
    /** Faltando isto (ticks) para a resposta da dupla, ela sai do corte de rota e vai para o alcance do golpe. */
    private static final int DUO_CLOSE_TICKS = 12;

    private final GeoRpgMob mob;
    private final MobDefinition.Flight.Combat combat;
    private final BossKit.Partner partner;
    private final PlayerRead read = new PlayerRead();
    private Phase phase = Phase.PRESS;
    private int planned = -1;
    private int approachTicks;
    private int patience = -1;
    private int phaseTicks;
    private Vec3 recoverPoint;
    private int seenEnded;
    private PlayerRead.Habit punishing;
    // a dupla: o golpe do dono que ela viu começar e a resposta marcada
    private MobAttack ownerAttack;
    private int ownerTick;
    private int duoIndex = -1;
    private long duoFireAt;
    private String duoOwnerAnim = "";

    public ShadeCombatGoal(GeoRpgMob mob, MobDefinition.Flight.Combat combat, BossKit.Partner partner) {
        this.mob = mob;
        this.combat = combat;
        this.partner = partner;
        setFlags(EnumSet.of(Flag.MOVE, Flag.LOOK));
    }

    @Override
    public boolean canUse() {
        LivingEntity target = mob.getTarget();
        if (target == null || !target.isAlive() || mob.isReturningHome() || mob.isReturningToPerch()) {
            return false;
        }
        return !(target instanceof Player player) || (!player.isCreative() && !player.isSpectator());
    }

    @Override
    public boolean canContinueToUse() {
        return mob.isAttacking() || canUse();
    }

    @Override
    public boolean requiresUpdateEveryTick() {
        return true;
    }

    @Override
    public void start() {
        phase = Phase.PRESS;
        planned = -1;
        patience = -1;
        duoIndex = -1;
        ownerAttack = null;
        seenEnded = mob.attacksEnded();
        mob.setAggressive(true);
    }

    @Override
    public void stop() {
        mob.getNavigation().stop();
        mob.setAggressive(false);
        planned = -1;
        duoIndex = -1;
    }

    @Override
    public void tick() {
        LivingEntity target = mob.getTarget();
        if (target == null) {
            return;
        }
        GeoRpgMob owner = mob.owner();
        BossAi ai = mob.bossAi();
        if (ai != null && owner != null) {
            read.tick(owner, target, ai.read());           // os hábitos em relação a ELE (foge dele, colado nele)
        }
        long now = mob.level().getGameTime();
        watchOwner(owner, now);
        if (mob.attacksEnded() != seenEnded) {
            seenEnded = mob.attacksEnded();
            enterRecover(target);
        }
        if (mob.isStunned()) {
            planned = -1;
            state("atordoada");
            return;                                         // o empurrão leva o corpo (movimento roteirizado)
        }
        mob.getLookControl().setLookAt(target, 30F, 30F);
        if (mob.isAttacking()) {
            if (mob.isWindingUp() && !mob.isDashing()) {
                mob.faceAim(target);
                if (mob.isTrackingWindup()) {
                    int index = mob.attackIndex(mob.currentAttack().anim());
                    flyTo(target, strikePoint(target, index), combat.engageSpeed());
                }
            }
            return;
        }
        phaseTicks++;
        // a resposta da dupla, na hora marcada
        if (duoIndex >= 0 && now >= duoFireAt) {
            fireDuo(target);
            if (mob.isAttacking()) {
                return;
            }
        }
        // o golpe quieto dele (o Iai): longe, sem atacar
        if (owner != null && owner.isAttacking() && owner.currentAttack() != null
                && partner.quiet().contains(owner.currentAttack().anim())) {
            planned = -1;
            state("afastada (" + owner.currentAttack().anim() + " dele)");
            flyTo(target, sandwichPoint(target, owner, combat.orbitHeight() + 1.0, partner.orbitRadius() + QUIET_EXTRA),
                    combat.engageSpeed());
            return;
        }
        // quem chega colado nela leva o grito (de volta para ele)
        if (repel(target)) {
            return;
        }
        // enquanto a dupla está marcada (ou ele golpeia, se ela não aperta junto): corta a rota de fuga
        boolean ownerBusy = owner != null && owner.isAttacking();
        if (owner != null && (duoIndex >= 0 || ownerBusy && !partner.press())) {
            state(duoIndex >= 0 ? "cortando a rota (dupla: " + duoOwnerAnim + " + "
                    + mob.attackAt(duoIndex).anim() + ")" : "cortando a rota");
            // perto da hora da resposta, e ela não alcança dali: vai para onde a resposta alcança
            boolean closing = duoIndex >= 0 && duoFireAt - now <= DUO_CLOSE_TICKS
                    && !mob.attackAt(duoIndex).inRange(mob.attackGap(target));
            flyTo(target, closing ? strikePoint(target, duoIndex) : cutPoint(target, owner), combat.engageSpeed());
            return;
        }
        if (phase == Phase.RECOVER) {
            if (phaseTicks < combat.recoverTicks()) {
                state("recuando");
                flyTo(target, recoverPoint, combat.engageSpeed());
                return;
            }
            phase = Phase.PRESS;
            phaseTicks = 0;
        }
        if (mob.canStartAttack()) {
            if (planned < 0) {
                if (patience < 0) {
                    patience = rollPatience(ai);
                }
                if (patience > 0) {
                    patience--;
                } else {
                    planned = choose(ai);
                    patience = -1;
                    approachTicks = 0;
                }
            }
            if (planned >= 0) {
                MobAttack a = mob.attackAt(planned);
                if (a.inRange(mob.attackGap(target)) && mob.getSensing().hasLineOfSight(target)) {
                    begin(target, ai);
                    if (mob.isAttacking()) {
                        return;
                    }
                }
                if (++approachTicks > APPROACH_TIMEOUT) {
                    mob.telemetry().note("sombra: desistiu de " + a.anim());
                    planned = -1;
                    punishing = null;
                } else if (planned >= 0) {
                    state("investindo: " + a.anim());
                    flyTo(target, strikePoint(target, planned), combat.engageSpeed());
                    return;
                }
            }
        }
        if (ownerBusy) {
            state("cortando a rota");
            flyTo(target, cutPoint(target, owner), combat.engageSpeed());
            return;
        }
        String what = owner != null && owner.distanceTo(target) < SANDWICH_MAX ? "sanduíche" : "rodeando";
        if (patience > 0) {
            what += " (paciência " + patience + ")";
        }
        state(what);
        flyTo(target, sandwichPoint(target, owner, partner.orbitHeight(), partner.orbitRadius()),
                combat.orbitSpeed() * 1.4);
    }

    // --- a dupla ---

    /**
     * Olha o golpe do dono: um golpe novo (ou a finta que virou outro) desmarca a resposta anterior e, se tiver dupla,
     * marca a dela para o primeiro perigo dela cair "after" ticks depois do último dele.
     */
    private void watchOwner(GeoRpgMob owner, long now) {
        MobAttack oa = owner == null ? null : owner.currentAttack();
        if (oa == null) {
            ownerAttack = null;
            return;
        }
        int ot = owner.currentAttackTick();
        if (oa == ownerAttack && ot >= ownerTick) {
            ownerTick = ot;
            return;
        }
        ownerAttack = oa;
        ownerTick = ot;
        duoIndex = -1;
        BossKit.Duo duo = partner.duoFor(oa.anim());
        if (duo == null) {
            return;
        }
        int index = mob.attackIndex(duo.answer());
        if (index < 0 || !mob.attackAvailable(index)) {
            mob.telemetry().note("sombra: dupla de " + oa.anim() + " sem resposta (" + duo.answer() + " em recarga)");
            return;
        }
        int lastEnd = 0;
        for (int[] d : owner.dangerAhead()) {
            lastEnd = Math.max(lastEnd, d[1]);
        }
        int firstDanger = Integer.MAX_VALUE;
        for (int[] d : mob.dangersOf(index)) {
            firstDanger = Math.min(firstDanger, d[0]);
        }
        if (firstDanger == Integer.MAX_VALUE) {
            firstDanger = 0;
        }
        duoIndex = index;
        duoFireAt = now + Math.max(0, lastEnd + duo.after() - firstDanger);
        duoOwnerAnim = oa.anim();
        planned = -1;
    }

    private void fireDuo(LivingEntity target) {
        int index = duoIndex;
        duoIndex = -1;
        String anim = mob.attackAt(index).anim();
        String why;
        if (!mob.canStartAttack()) {
            why = "ocupada";
        } else if (!mob.attackAt(index).inRange(mob.attackGap(target))) {
            why = "fora do alcance";
        } else if (mob.partnerConflict(index)) {
            why = "a vez dele";
        } else {
            mob.setNextLead(mob.bossAi() == null ? 0F : mob.bossAi().tactic(anim).lead());
            if (mob.startAttack(target, index)) {
                mob.telemetry().note("dupla: " + duoOwnerAnim + " + " + anim);
                planned = -1;
                return;
            }
            mob.setNextLead(0F);
            why = "não começou";
        }
        mob.telemetry().note("sombra: dupla perdida (" + duoOwnerAnim + " + " + anim + ", " + why + ")");
    }

    // --- pressão e grito ---

    private boolean repel(LivingEntity target) {
        if (partner.repel().isEmpty() || !mob.canStartAttack()) {
            return false;
        }
        int index = mob.attackIndex(partner.repel().get());
        if (index < 0 || !mob.attackAvailable(index) || mob.attackGap(target) > partner.repelRange()) {
            return false;
        }
        if (mob.startAttack(target, index)) {
            mob.telemetry().note("sombra: grito em quem chegou perto");
            planned = -1;
            return true;
        }
        return false;
    }

    private void begin(LivingEntity target, BossAi ai) {
        int index = planned;
        String anim = mob.attackAt(index).anim();
        if (punishing != null && ai != null) {
            mob.setNextLead(ai.tactic(anim).lead());
        }
        if (!mob.startAttack(target, index)) {
            mob.setNextLead(0F);
            state("esperando a vez para " + anim);    // a regra de justiça segurou: segue perto, tenta de novo
            return;
        }
        if (punishing != null) {
            mob.telemetry().note("sombra: puniu " + punishing.label + " com " + anim);
        }
        punishing = null;
        planned = -1;
    }

    /** O sorteio: peso vezes a punição do hábito dominante; "reactive" (o grito) só como punição. */
    private int choose(BossAi ai) {
        punishing = null;
        if (ai == null) {
            return mob.planAttack();
        }
        BossAi.Curve curve = mob.aiCurve();
        PlayerRead.Habit habit = curve.punish() > 0 ? read.dominant(ai.read().threshold()) : null;
        int index = mob.planAttack(i -> {
            BossAi.Tactic t = ai.tactic(mob.attackAt(i).anim());
            boolean punishes = habit != null && t.punish().contains(habit.key);
            if (t.reactive() && !punishes) {
                return 0;
            }
            return mob.freshness(i) * (punishes ? 1 + PUNISH_WEIGHT * curve.punish() * read.score(habit) : 1);
        });
        if (index >= 0 && habit != null && ai.tactic(mob.attackAt(index).anim()).punish().contains(habit.key)) {
            punishing = habit;
        }
        return index;
    }

    private int rollPatience(BossAi ai) {
        if (ai == null) {
            return combat.orbitMinTicks();
        }
        BossAi.Curve curve = mob.aiCurve();
        if (curve.punish() > 0 && read.dominant(ai.read().threshold()) != null) {
            return 0;
        }
        int lo = Math.min(curve.patienceMin(), curve.patienceMax());
        int hi = Math.max(curve.patienceMin(), curve.patienceMax());
        return lo + (hi > lo ? mob.getRandom().nextInt(hi - lo + 1) : 0);
    }

    private void enterRecover(LivingEntity target) {
        phase = Phase.RECOVER;
        phaseTicks = 0;
        planned = -1;
        Vec3 away = new Vec3(mob.getX() - target.getX(), 0, mob.getZ() - target.getZ());
        if (away.lengthSqr() < 1.0E-4) {
            float yaw = mob.getYRot() * Mth.DEG_TO_RAD;
            away = new Vec3(Mth.sin(yaw), 0, -Mth.cos(yaw));
        }
        recoverPoint = mob.position().add(away.normalize().scale(combat.recoverDistance()))
                .add(0, combat.recoverHeight(), 0);
    }

    // --- onde ficar ---

    /** Do dono para o jogador (horizontal, unitário); sem dono, do jogador para ela. */
    private Vec3 beyond(LivingEntity target, GeoRpgMob owner) {
        Vec3 d = owner != null ? new Vec3(target.getX() - owner.getX(), 0, target.getZ() - owner.getZ())
                : new Vec3(mob.getX() - target.getX(), 0, mob.getZ() - target.getZ());
        if (d.lengthSqr() < 1.0E-4) {
            float yaw = mob.getYRot() * Mth.DEG_TO_RAD;
            d = new Vec3(-Mth.sin(yaw), 0, Mth.cos(yaw));
        }
        return d.normalize();
    }

    /** Cortar a rota: atrás do jogador, do lado oposto ao dono, adiantada pelo passo dele. */
    private Vec3 cutPoint(LivingEntity target, GeoRpgMob owner) {
        Vec3 p = target.position();
        Vec3 shift = mob.predictPosition(target, Math.round(partner.cutLead() * 20)).subtract(p);
        Vec3 at = p.add(beyond(target, owner).scale(partner.cutDistance())).add(shift.x, 0, shift.z);
        return new Vec3(at.x, target.getY() + partner.cutHeight(), at.z);
    }

    /**
     * O sanduíche: um ponto a {@code radius} do jogador, do lado oposto ao dono, oscilando em volta dele (para não ficar
     * parada num lugar só). Dono longe ou ausente: o rodeio comum em volta do jogador.
     */
    private Vec3 sandwichPoint(LivingEntity target, GeoRpgMob owner, double height, double radius) {
        double base;
        if (owner != null && owner.distanceTo(target) < SANDWICH_MAX) {
            Vec3 b = beyond(target, owner);
            base = Math.atan2(b.z, b.x);
        } else {
            base = Math.atan2(mob.getZ() - target.getZ(), mob.getX() - target.getX());
        }
        double a = base + Math.toRadians(SANDWICH_SWAY) * Math.sin(mob.tickCount * SANDWICH_RATE);
        return new Vec3(target.getX() + Math.cos(a) * radius, target.getY() + height, target.getZ() + Math.sin(a) * radius);
    }

    /** De onde o golpe alcança o alvo (como o do voador): na linha até onde ele vai estar, no meio da faixa do golpe. */
    private Vec3 strikePoint(LivingEntity target, int index) {
        if (index < 0) {
            return mob.predictPosition(target, combat.leadTicks()).add(0, mob.getFlight().combatHeight(), 0);
        }
        MobAttack attack = mob.attackAt(index);
        Vec3 predicted = mob.predictPosition(target, Math.min(combat.leadTicks(), attack.firstHitTick()));
        Vec3 away = new Vec3(mob.getX() - predicted.x, 0, mob.getZ() - predicted.z);
        if (away.lengthSqr() < 1.0E-4) {
            away = new Vec3(1, 0, 0);
        }
        double gap = (attack.minRange() + attack.maxRange()) * 0.5;
        double centers = gap + (mob.getBbWidth() + target.getBbWidth()) * 0.5;
        Vec3 flat = away.normalize().scale(centers);
        return new Vec3(predicted.x + flat.x, target.getY() + mob.getFlight().combatHeight(), predicted.z + flat.z);
    }

    /** Encostada numa quina por isto (ticks): contorna. */
    private static final int STUCK_TICKS = 5;
    private static final int DETOUR_TICKS = 12;
    private Vec3 lastPos = Vec3.ZERO;
    private int stuckTicks;
    private int detourTicks;
    private int detourSide = 1;

    /**
     * Os olhos veem o alvo por cima do ombro da coluna, mas o corpo (1,2 de largura) fica preso na quina: anda de lado,
     * para o lado que tem espaço, até a coluna sair da frente.
     */
    private boolean detour(Vec3 point, double speed) {
        Vec3 pos = mob.position();
        double dx = point.x - pos.x;
        double dz = point.z - pos.z;
        double far = Math.sqrt(dx * dx + dz * dz);
        boolean still = pos.subtract(lastPos).horizontalDistanceSqr() < 4.0E-4;
        lastPos = pos;
        if (far < 1.0) {
            stuckTicks = 0;
            detourTicks = 0;
            return false;
        }
        Vec3 ahead = new Vec3(dx / far, 0, dz / far);
        Vec3 side = new Vec3(-ahead.z, 0, ahead.x);
        if (detourTicks <= 0) {
            stuckTicks = still ? stuckTicks + 1 : 0;
            if (stuckTicks < STUCK_TICKS) {
                return false;
            }
            stuckTicks = 0;
            detourTicks = DETOUR_TICKS;
            boolean left = mob.level().noCollision(mob, mob.getBoundingBox().move(side.scale(1.5)));
            boolean right = mob.level().noCollision(mob, mob.getBoundingBox().move(side.scale(-1.5)));
            detourSide = left == right ? -detourSide : left ? 1 : -1;
        }
        detourTicks--;
        mob.getNavigation().stop();
        Vec3 to = pos.add(side.scale(3.0 * detourSide)).add(ahead.scale(0.5));
        mob.getMoveControl().setWantedPosition(to.x, point.y, to.z, speed);
        return true;
    }

    /** Voa reto até o ponto com o alvo à vista (mais devagar se estiver lenta); sem visão, pelo navegador. */
    private void flyTo(LivingEntity target, Vec3 point, double speed) {
        double s = speed * mob.slowMul();
        if (detour(point, s)) {
            return;
        }
        if (mob.getSensing().hasLineOfSight(target)) {
            mob.getNavigation().stop();
            mob.getMoveControl().setWantedPosition(point.x, point.y, point.z, s);
        } else if (phaseTicks % PATH_RECALC_TICKS == 0 || mob.getNavigation().isDone()) {
            mob.getNavigation().moveTo(target, s);
        }
    }

    private void state(String what) {
        String habits = read.describe();
        mob.setAiState(habits.isEmpty() ? "sombra: " + what : "sombra: " + what + " | " + habits);
    }
}
