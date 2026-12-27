package com.oldstories.entity.goal;

import java.util.ArrayList;
import java.util.EnumSet;
import java.util.List;

import com.oldstories.entity.GeoRpgMob;
import com.oldstories.entity.PlayerRead;
import com.oldstories.entity.control.DuelMoveControl;
import com.oldstories.mob.BossAi;
import com.oldstories.mob.BossKit;
import com.oldstories.mob.MobAttack;

import net.minecraft.util.Mth;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.level.pathfinder.Path;
import net.minecraft.world.phys.Vec3;

/**
 * Luta de duelista no chão (kit de chefe, "boss.duel"). Fora do golpe ele não vem em linha reta: mantém de
 * min_distance a max_distance blocos do alvo andando de lado, sempre de frente para ele, e troca de lado de tempos
 * em tempos. Quando a recarga acaba, escolhe o golpe (o primeiro da fase nova vem antes do sorteio) e fecha a
 * distância até ele alcançar. Apanhou várias vezes seguidas: salta para trás.
 *
 * O golpe em si (telegrafia, passos-relâmpago, cortes) é do {@link GeoRpgMob}; aqui só se decide quando e onde.
 *
 * Com "boss.ai" (R3 da reforma do Campeão Caído, {@link BossAi}): lê o jogador ({@link PlayerRead}: de lado, foge,
 * colado, pula, cura) e o sorteio pesa os golpes que punem o hábito dominante (com a mira adiantada da punição);
 * espera "patience" ticks de rodeio antes de escolher (menos numa fase mais agressiva, nada quando pune); depois de um
 * golpe que acertou, às vezes emenda ("chains"); depois de um erro, às vezes o próximo começa como finta ("feints") ou
 * ele se reposiciona; às vezes trava no meio do gesto ("hitches"); quem fica colado leva o salto para trás com
 * contra-ataque ("counters"). Alvo num desnível maior que {@link #HEIGHT_GAP} que ele não alcança andando: só golpes de
 * altura e, sem eles, rodeia de longe em vez de ficar parado embaixo.
 */
public class DuelistCombatGoal extends LeashedMeleeAttackGoal {
    /** Muito longe: corre até o alvo em vez de rodear. */
    private static final double CHASE_EXTRA = 4.0;
    /** Desiste de fechar a distância para um golpe depois disto (o alvo fugiu, o caminho não existe). */
    private static final int APPROACH_TIMEOUT = 80;
    /** Rodeio: a cada quantos ticks escolhe o próximo ponto, e quantos blocos de arco ele fica adiante. */
    private static final int REPATH_TICKS = 10;
    private static final double ORBIT_ARC = 2.5;
    /** Quanto o raio do rodeio muda na segunda e na terceira tentativa (blocos). */
    private static final double ORBIT_TRY = 1.25;
    /** Preso: andou menos que isto (blocos) por tick durante STUCK_TICKS ticks (1 s). */
    private static final double STUCK_STEP = 0.02;
    private static final int STUCK_TICKS = 20;
    /** Preso de novo dentro disto (ticks) depois de trocar de lado: pula. */
    private static final int STUCK_MEMORY = 60;
    /** O pulo para sair de onde prendeu: para cima e para o lado (blocos/tick). */
    private static final double HOP_UP = 0.5;
    private static final double HOP_SIDE = 0.25;
    /** A emenda: a recarga depois de um golpe que acertou cai para isto (ticks). */
    private static final int CHAIN_COOLDOWN = 4;
    /** A emenda de um golpe que fechou a distância sem acertar respira um pouco mais: o jogador vê que ele chegou. */
    private static final int PRESS_COOLDOWN = 8;
    /** Desnível (blocos) a partir do qual o alvo pede golpe de altura, se não dá para chegar andando. */
    private static final double HEIGHT_GAP = 1.5;
    /** Colado nele: recarga do salto para trás com contra-ataque (ticks). */
    private static final int HUG_BACKSTEP_COOLDOWN = 100;
    /** Quanto a punição pesa no sorteio, por ponto de leitura (vezes o "punish" da fase). */
    private static final double PUNISH_WEIGHT = 4.0;
    /** Depois de um erro sem finta: chance de se reposicionar (troca de lado no rodeio). */
    private static final float REPOSITION_CHANCE = 0.5F;
    /** O peso de um golpe que pede distância quando o alvo está perto (ele salta para trás antes). */
    private static final double OPEN_SPACE_WEIGHT = 0.6;
    /** Quanto (blocos) o salto para trás abre: um golpe que pede mais espaço que isto além do que há nem entra na conta. */
    private static final double OPEN_SPACE_REACH = 2.0;
    /** O peso de um golpe curto cai com a distância que falta: a esta distância chega ao mínimo. */
    private static final double FAR_WEIGHT_BLOCKS = 4.0;
    private static final double FAR_WEIGHT_MIN = 0.12;
    /** Quanto espera para procurar pilar de novo, de perto, depois de não achar nenhum. */
    private static final int PILLAR_RETRY_TICKS = 100;

    private final GeoRpgMob mob;
    private final BossKit.Duel duel;
    private final double chaseSpeed;
    private int planned = -1;
    private int approachTicks;
    private int strafeTicks;
    private int strafeLeft;
    private float strafeSide = 1F;
    private int backstepTicks;
    private int strafeAnimTicks;
    private String strafeAnim = "";
    private PillarRoutine routine;
    private boolean orbiting;
    private int repathTicks;
    private int stillTicks;
    private Vec3 lastPos;
    private int stuckCount;
    private long lastStuckAt;
    private int hopTicks;
    // R3
    private final PlayerRead read = new PlayerRead();
    /** Ticks de rodeio que ainda faltam antes de escolher o golpe; -1 = ainda não sorteado. */
    private int patience = -1;
    private int seenEnded;
    private boolean feintNext;
    private int counterAfterBackstep = -1;
    private long hugBackstepReadyAt;
    /** Quando pode abrir distância de novo para um golpe que pede espaço. */
    private long openSpaceReadyAt;
    private long pillarTryAt;
    /** O hábito que o golpe planejado pune (null = sorteio comum). */
    private PlayerRead.Habit punishing;
    /** O alvo está num desnível que ele não alcança andando (recalculado a cada escolha e a cada segundo). */
    private boolean uneven;
    private int unevenCheck;

    public DuelistCombatGoal(GeoRpgMob mob, double chaseSpeed, BossKit.Duel duel) {
        super(mob, chaseSpeed);
        this.mob = mob;
        this.duel = duel;
        this.chaseSpeed = chaseSpeed;
        setFlags(EnumSet.of(Flag.MOVE, Flag.LOOK));
    }

    @Override
    public void start() {
        super.start();
        planned = -1;
        strafeLeft = 0;
        backstepTicks = 0;
        patience = -1;
        feintNext = false;
        counterAfterBackstep = -1;
        punishing = null;
        seenEnded = mob.attacksEnded();
    }

    @Override
    public void stop() {
        super.stop();
        stopStrafe();
        routine = null;
    }

    @Override
    public boolean canContinueToUse() {
        return mob.isAttacking() || super.canContinueToUse();
    }

    @Override
    public boolean requiresUpdateEveryTick() {
        return true;
    }

    @Override
    public void tick() {
        LivingEntity target = mob.getTarget();
        if (target == null) {
            return;
        }
        BossAi ai = mob.bossAi();
        if (ai != null) {
            read.tick(mob, target, ai.read());
        }
        if (mob.attacksEnded() != seenEnded) {
            seenEnded = mob.attacksEnded();
            afterAttack(target, ai);
        }
        if (mob.isAttacking()) {
            stopStrafe();
            mob.getNavigation().stop();
            if (mob.isWindingUp() && !mob.isDashing()) {
                mob.faceAim(target);
            }
            return;
        }
        if (mob.isTransitioning() || mob.isHoldingStill() || mob.isArcing() || mob.isGuardBroken()) {
            stopStrafe();
            mob.getNavigation().stop();
            return;
        }
        mob.getLookControl().setLookAt(target, 30F, 30F);
        if (mob.isGuarding()) {
            stopStrafe();
            mob.getNavigation().stop();
            mob.turnTowards(target, 25F);
            return;
        }
        if (routine != null) {
            state("rotina de pilar");
            if (!routine.tick(target)) {
                routine = null;
                planned = -1;
            }
            return;
        }
        if (backstepTicks > 0) {
            backstepTicks--;
            state("salto para trás");
            if (backstepTicks == 0 && counterAfterBackstep < 0 && ai != null
                    && mob.getRandom().nextFloat() < mob.aiCurve().backstepCounter()) {
                // o salto para trás é o começo de um ataque, não uma pausa
                counterAfterBackstep = choose(target, ai);
            }
            if (backstepTicks == 0 && counterAfterBackstep >= 0) {
                // o contra-ataque de quem estava colado: sai logo depois do salto
                planned = counterAfterBackstep;
                counterAfterBackstep = -1;
                patience = 0;
                approachTicks = 0;
                mob.shortenCooldown(0);
            }
            return;
        }
        double dist = horizontalDistance(target);
        if (dist < duel.minDistance() + 1.5 && mob.consumeBackstep(duel)) {
            mob.telemetry().note("salto para trás");
            backstep(target);
            return;
        }
        if (ai != null && punishHug(target, ai)) {
            return;
        }
        if (ai != null && --unevenCheck <= 0) {
            unevenCheck = 20;
            uneven = isUneven(target);
        }
        // entre um golpe e outro, perto: às vezes entra na guarda
        if (!mob.canStartAttack() && dist < guardRange() && mob.canGuard()
                && mob.getRandom().nextFloat() < guardChance() / 20F) {
            stopStrafe();
            mob.startGuard();
            return;
        }
        if (mob.canStartAttack()) {
            // R4: a garra da sombra trouxe o jogador até ele: emenda na hora (o golpe vem da lista "after_pull" dela)
            List<String> pulled = mob.takePartnerChain();
            if (!pulled.isEmpty()) {
                int next = firstReachable(pulled, target);
                if (next >= 0) {
                    planned = next;
                    patience = 0;
                    approachTicks = 0;
                    routine = null;
                    punishing = null;
                    mob.telemetry().note("emenda do puxão: " + mob.attackAt(next).anim());
                }
            }
            if (planned < 0 && ai != null) {
                // a paciência da fase: rodeia um pouco antes de escolher (punindo um hábito, não espera)
                if (patience < 0) {
                    patience = rollPatience(ai);
                }
                if (patience > 0) {
                    patience--;
                }
            }
            if (planned < 0 && (ai == null || patience == 0)) {
                planned = choose(target, ai);
                patience = -1;
                approachTicks = 0;
                if (planned >= 0) {
                    routine = PillarRoutine.plan(mob, planned, target);
                    if (routine != null) {
                        stopStrafe();
                        return;
                    }
                    if (tooClose(planned, target) && canOpenSpace()) {
                        openSpace(target);
                        return;
                    }
                }
            }
            if (planned >= 0 && tooClose(planned, target)) {
                // o alvo entrou na distância mínima do golpe: troca de golpe já, em vez de rodear à espera de espaço
                mob.telemetry().note("sem espaço para " + mob.attackAt(planned).anim());
                pillarTryAt = mob.level().getGameTime() + PILLAR_RETRY_TICKS;
                planned = -1;
                punishing = null;
                patience = 0;
            }
            if (planned >= 0) {
                if (mob.attackAt(planned).inRange(mob.attackGap(target)) && mob.getSensing().hasLineOfSight(target)) {
                    stopStrafe();
                    mob.getNavigation().stop();
                    begin(target, ai);
                    return;
                }
                if (++approachTicks > APPROACH_TIMEOUT) {
                    mob.telemetry().note("desistiu de fechar para " + mob.attackAt(planned).anim());
                    planned = -1;
                    punishing = null;
                } else if (mob.attackGap(target) > mob.attackAt(planned).maxRange() && !uneven) {
                    // longe demais para este golpe: fecha a distância correndo; se o alvo não deixa, um que alcança
                    if (ai != null && approachTicks >= mob.aiCurve().approach()) {
                        int reaching = reachingAttack(target, ai);
                        if (reaching >= 0) {
                            mob.telemetry().note("alvo recua: troca " + mob.attackAt(planned).anim() + " por "
                                    + mob.attackAt(reaching).anim());
                            planned = reaching;
                            punishing = null;
                            approachTicks = 0;
                            return;
                        }
                    }
                    stopStrafe();
                    state("fechando para " + mob.attackAt(planned).anim());
                    mob.getNavigation().moveTo(target, chaseSpeed);
                    return;
                }
            }
        }
        if (!uneven && (dist > duel.maxDistance() + CHASE_EXTRA || !mob.getSensing().hasLineOfSight(target))) {
            stopStrafe();
            if (mob.stepIntoSight(target, chaseSpeed)) {
                state("dobrando a quina");
                return;
            }
            state(mob.getSensing().hasLineOfSight(target) ? "perseguindo" : "perseguindo (sem visão)");
            mob.getNavigation().moveTo(target, chaseSpeed);
            return;
        }
        String what = planned >= 0 ? "rodeando, quer " + mob.attackAt(planned).anim() : "rodeando";
        if (patience > 0) {
            what += " (paciência " + patience + ")";
        }
        state(uneven ? "desnível: " + what : what);
        strafe(target, dist);
    }

    /** O estado para a depuração, com a leitura do jogador quando há IA. */
    private void state(String what) {
        String habits = read.describe();
        mob.setAiState(habits.isEmpty() ? what : what + " | " + habits);
    }

    // --- R3: escolha, punição, emenda, finta, contra-ataque, desnível ---

    /** Começa o golpe planejado, com a mira da punição, e arma a finta ou a trava se a fase pedir. */
    private void begin(LivingEntity target, BossAi ai) {
        int index = planned;
        String anim = mob.attackAt(index).anim();
        BossAi.Tactic tactic = ai == null ? BossAi.Tactic.NONE : ai.tactic(anim);
        if (punishing != null) {
            mob.setNextLead(tactic.lead());
        }
        planned = -1;
        if (!mob.startAttack(target, index)) {
            mob.setNextLead(0F);
            punishing = null;
            return;
        }
        if (punishing != null) {
            mob.telemetry().note("puniu " + punishing.label + " com " + anim);
            punishing = null;
        }
        if (ai == null) {
            return;
        }
        BossAi.Curve curve = mob.aiCurve();
        Integer feintTick = ai.feints().get(anim);
        if (feintNext && feintTick != null) {
            int into = feintTarget(target, index, ai);
            if (into >= 0) {
                mob.armFeint(feintTick, into);
            }
        }
        feintNext = false;
        BossAi.Hitch hitch = ai.hitches().get(anim);
        if (hitch != null && mob.getRandom().nextFloat() < curve.hitch()) {
            mob.armHitch(hitch.tick(), hitch.ticks());
        }
    }

    /**
     * O sorteio da IA: o peso de cada golpe vezes a punição do hábito dominante; golpes "reactive" só como punição ou
     * contra desnível; com o alvo num desnível que ele não alcança, só os golpes de altura (se houver algum).
     */
    private int choose(LivingEntity target, BossAi ai) {
        punishing = null;
        if (ai == null) {
            return mob.planAttack();
        }
        uneven = isUneven(target);
        BossAi.Curve curve = mob.aiCurve();
        PlayerRead.Habit habit = curve.punish() > 0 ? read.dominant(ai.read().threshold()) : null;
        boolean anyHeight = false;
        if (uneven) {
            for (int i = 0; i < mob.attackCount(); i++) {
                if (mob.attackAvailable(i) && ai.tactic(mob.attackAt(i).anim()).height()) {
                    anyHeight = true;
                    break;
                }
            }
        }
        final boolean heightOnly = anyHeight;
        final boolean mayOpen = canOpenSpace();
        int index = mob.planAttack(i -> {
            BossAi.Tactic t = ai.tactic(mob.attackAt(i).anim());
            boolean punishes = habit != null && t.punish().contains(habit.key);
            if (heightOnly && !t.height()) {
                return 0;
            }
            if (t.reactive() && !punishes && !(uneven && t.height())) {
                return 0;
            }
            double w = 1;
            if (tooClose(i, target) && !mayTryPillar(i)) {
                // golpe de longe com o alvo perto: só vale se ele puder abrir a distância com um salto para trás
                if (!mayOpen || mob.attackAt(i).minRange() - mob.attackGap(target) > OPEN_SPACE_REACH) {
                    return 0;
                }
                w *= OPEN_SPACE_WEIGHT;
            }
            double far = mob.attackGap(target) - mob.attackAt(i).maxRange();
            if (far > 0 && !uneven) {
                // de longe, o golpe que já alcança (ou que fecha a distância) vale mais que correr atrás para o curto
                w *= Math.max(FAR_WEIGHT_MIN, 1 - far / FAR_WEIGHT_BLOCKS);
            }
            if (punishes) {
                w *= 1 + PUNISH_WEIGHT * curve.punish() * read.score(habit);
            }
            return w * mob.freshness(i);
        });
        if (index >= 0 && habit != null && ai.tactic(mob.attackAt(index).anim()).punish().contains(habit.key)) {
            punishing = habit;
        }
        return index;
    }

    /** O alvo está perto demais para o golpe {@code index}? */
    private boolean tooClose(int index, LivingEntity target) {
        return mob.attackGap(target) < mob.attackAt(index).minRange();
    }

    /** O golpe pode sair de um pilar ou parede (a corrida até lá abre a distância)? De tempos em tempos, que a busca custa. */
    private boolean mayTryPillar(int index) {
        BossKit.Move move = mob.getBossKit() == null ? null : mob.getBossKit().moves().get(mob.attackAt(index).anim());
        return move != null && move.pillar().isPresent() && mob.level().getGameTime() >= pillarTryAt;
    }

    private boolean canOpenSpace() {
        return !uneven && !duel.backstepAnim().isEmpty() && mob.onGround()
                && mob.level().getGameTime() >= openSpaceReadyAt;
    }

    /** Salta para trás e emenda o golpe planejado, que pede distância. */
    private void openSpace(LivingEntity target) {
        int next = planned;
        PlayerRead.Habit why = punishing;
        openSpaceReadyAt = mob.level().getGameTime() + duel.backstepCooldownTicks();
        mob.telemetry().note("abre distância para " + mob.attackAt(next).anim());
        backstep(target);
        counterAfterBackstep = next;
        punishing = why;
    }

    /** Ticks de rodeio antes de escolher: entre patience_min e max da fase; zero quando há hábito para punir. */
    private int rollPatience(BossAi ai) {
        BossAi.Curve curve = mob.aiCurve();
        if (curve.punish() > 0 && read.dominant(ai.read().threshold()) != null) {
            return 0;
        }
        int lo = Math.min(curve.patienceMin(), curve.patienceMax());
        int hi = Math.max(curve.patienceMin(), curve.patienceMax());
        return lo + (hi > lo ? mob.getRandom().nextInt(hi - lo + 1) : 0);
    }

    /**
     * Um golpe terminou: acertou → às vezes emenda (o primeiro de "chains" que alcança, com a recarga curta); errou →
     * às vezes o próximo começa como finta, senão às vezes ele se reposiciona (troca de lado).
     */
    private void afterAttack(LivingEntity target, BossAi ai) {
        if (ai == null) {
            return;
        }
        BossAi.Curve curve = mob.aiCurve();
        String last = mob.lastEndedAnim();
        if (mob.lastAttackConnected()) {
            if (mob.getRandom().nextFloat() < curve.chain()) {
                int next = firstReachable(ai.chains().getOrDefault(last, List.of()), target);
                if (next >= 0) {
                    planned = next;
                    patience = 0;
                    approachTicks = 0;
                    routine = null;
                    mob.shortenCooldown(CHAIN_COOLDOWN);
                    mob.telemetry().note("emenda: " + last + " -> " + mob.attackAt(next).anim());
                }
            }
            return;
        }
        if (ai.tactic(last).closer() && mob.getRandom().nextFloat() < curve.press()) {
            // errou, mas chegou: quem só saiu da linha ainda tem de lidar com ele em cima
            int next = firstReachable(ai.chains().getOrDefault(last, List.of()), target);
            if (next >= 0) {
                planned = next;
                patience = 0;
                approachTicks = 0;
                routine = null;
                mob.shortenCooldown(PRESS_COOLDOWN);
                mob.telemetry().note("aperta: " + last + " -> " + mob.attackAt(next).anim());
                return;
            }
        }
        if (mob.getRandom().nextFloat() < curve.feint()) {
            feintNext = true;
            mob.telemetry().note("errou " + last + ": o próximo vem com finta");
        } else if (mob.getRandom().nextFloat() < REPOSITION_CHANCE) {
            strafeSide = -strafeSide;
            strafeLeft = Math.min(strafeLeft, 15);
            repathTicks = 0;
            mob.telemetry().note("errou " + last + ": reposiciona");
        }
    }

    /**
     * Um golpe da lista, liberado e que alcança o alvo daqui: sorteado pelo que cada um vale na memória dos últimos
     * golpes (era o primeiro da lista, e a emenda caía sempre no mesmo).
     */
    private int firstReachable(List<String> names, LivingEntity target) {
        double gap = mob.attackGap(target);
        List<Integer> pool = new ArrayList<>();
        for (String name : names) {
            int i = mob.attackIndex(name);
            // o alcance inteiro: o golpe que pede distância, com o alvo perto, só gastava a emenda
            if (i >= 0 && mob.attackAvailable(i) && mob.attackAt(i).inRange(gap)) {
                pool.add(i);
            }
        }
        return byFreshness(pool);
    }

    /** Um golpe liberado que alcança o alvo daqui, com ele à vista (fora os que só saem como reação); -1 = nenhum. */
    private int reachingAttack(LivingEntity target, BossAi ai) {
        if (!mob.getSensing().hasLineOfSight(target)) {
            return -1;
        }
        double gap = mob.attackGap(target);
        List<Integer> pool = new ArrayList<>();
        for (int i = 0; i < mob.attackCount(); i++) {
            MobAttack a = mob.attackAt(i);
            if (i != planned && mob.attackAvailable(i) && a.inRange(gap) && !ai.tactic(a.anim()).reactive()
                    && mob.getBossKit().guard().map(g -> !g.riposte().equals(a.anim())).orElse(true)) {
                pool.add(i);
            }
        }
        return byFreshness(pool);
    }

    private int byFreshness(List<Integer> pool) {
        double total = 0;
        for (int i : pool) {
            total += mob.freshness(i);
        }
        if (total <= 0) {
            return pool.isEmpty() ? -1 : pool.get(mob.getRandom().nextInt(pool.size()));
        }
        double roll = mob.getRandom().nextDouble() * total;
        for (int i : pool) {
            roll -= mob.freshness(i);
            if (roll <= 0) {
                return i;
            }
        }
        return pool.get(pool.size() - 1);
    }

    /**
     * Para onde a finta vira: um golpe liberado, outro, que alcança o alvo daqui; de preferência um que pune o hábito
     * dominante. -1 = nenhum (o golpe sai sem finta).
     */
    private int feintTarget(LivingEntity target, int from, BossAi ai) {
        double gap = mob.attackGap(target);
        PlayerRead.Habit habit = read.dominant(ai.read().threshold());
        List<Integer> pool = new ArrayList<>();
        List<Integer> punishers = new ArrayList<>();
        for (int i = 0; i < mob.attackCount(); i++) {
            MobAttack a = mob.attackAt(i);
            BossAi.Tactic t = ai.tactic(a.anim());
            if (i == from || !mob.attackAvailable(i) || !a.inRange(gap) || t.reactive()
                    || mob.getBossKit().guard().map(g -> g.riposte().equals(a.anim())).orElse(false)) {
                continue;
            }
            pool.add(i);
            if (habit != null && t.punish().contains(habit.key)) {
                punishers.add(i);
            }
        }
        return byFreshness(punishers.isEmpty() ? pool : punishers);
    }

    /**
     * Quem fica colado nele ("close" dominante, a menos de "close_gap"): salta para trás e o contra-ataque ("counters",
     * o primeiro liberado) sai logo depois. true = saltou.
     */
    private boolean punishHug(LivingEntity target, BossAi ai) {
        if (ai.counters().isEmpty() || mob.isAttacking() || mob.level().getGameTime() < hugBackstepReadyAt
                || read.dominant(ai.read().threshold()) != PlayerRead.Habit.CLOSE
                || mob.attackGap(target) > ai.read().closeGap()) {
            return false;
        }
        List<Integer> pool = new ArrayList<>();
        for (String name : ai.counters()) {
            int i = mob.attackIndex(name);
            if (i >= 0 && mob.attackAvailable(i)) {
                pool.add(i);
            }
        }
        int counter = byFreshness(pool);
        if (counter < 0) {
            return false;
        }
        hugBackstepReadyAt = mob.level().getGameTime() + HUG_BACKSTEP_COOLDOWN;
        mob.telemetry().note("puniu colado: salto para trás e " + mob.attackAt(counter).anim());
        backstep(target);
        counterAfterBackstep = counter;
        punishing = PlayerRead.Habit.CLOSE;
        return true;
    }

    /** O alvo está mais alto ou mais baixo que {@link #HEIGHT_GAP} e o caminho andando não chega até ele. */
    private boolean isUneven(LivingEntity target) {
        if (Math.abs(target.getY() - mob.getY()) <= HEIGHT_GAP) {
            return false;
        }
        Path path = mob.getNavigation().createPath(target, 0);
        return path == null || !path.canReach();
    }

    /** Rodeia o alvo de lado, corrigindo a distância. */
    private void strafe(LivingEntity target, double dist) {
        if (--strafeLeft <= 0) {
            strafeSide = mob.getRandom().nextBoolean() ? 1F : -1F;
            strafeLeft = duel.strafeTicksMin()
                    + mob.getRandom().nextInt(Math.max(1, duel.strafeTicksMax() - duel.strafeTicksMin() + 1));
            repathTicks = 0;
        }
        if (mob.getMoveControl() instanceof DuelMoveControl duelMove && mob.hasSideGaits()) {
            orbit(target, dist, duelMove);
            return;
        }
        // modelo sem marchas de lado: o passo lateral cego do vanilla, com a animação tocada como ação
        mob.getNavigation().stop();
        float forward = dist > duel.maxDistance() ? 0.6F : dist < duel.minDistance() ? -0.6F : 0F;
        if (mob.getMoveControl() instanceof DuelMoveControl duelMove) {
            duelMove.strafe(forward, strafeSide * 0.8F, duel.strafeSpeed());
        } else {
            mob.getMoveControl().strafe(forward, strafeSide * 0.8F);
        }
        mob.turnTowards(target, 20F);
        String anim = strafeSide > 0 ? duel.strafeRight() : duel.strafeLeft();
        if (!anim.equals(strafeAnim) || --strafeAnimTicks <= 0) {
            strafeAnim = anim;
            strafeAnimTicks = 20;
            mob.playAction(anim, 22);
        }
    }

    /**
     * O rodeio por pontos de navegação: a cada {@link #REPATH_TICKS} (ou ao chegar) escolhe um ponto num círculo em
     * volta do alvo, um arco de {@link #ORBIT_ARC} blocos adiante no lado da vez, no raio que devolve a distância à
     * faixa min..max, e segue o caminho até lá encarando o alvo (DuelMoveControl em modo de encarar). Contorna
     * obstáculos e sobe degrau como qualquer caminho; a marcha (lado, frente, trás) vem da velocidade real no cliente.
     * Preso {@link #STUCK_TICKS} ticks: troca de lado; preso de novo logo depois: pula ("hop_anim").
     */
    private void orbit(LivingEntity target, double dist, DuelMoveControl duelMove) {
        duelMove.faceWhileMoving(target);
        orbiting = true;
        mob.turnTowards(target, 20F);
        trackStuck();
        if (hopTicks > 0) {
            hopTicks--;
            return;
        }
        if (--repathTicks > 0 && !mob.getNavigation().isDone()) {
            return;
        }
        repathTicks = REPATH_TICKS;
        double band = Math.max(0.5, (duel.maxDistance() - duel.minDistance()) * 0.25);
        double radius = Mth.clamp(dist, duel.minDistance() + band, duel.maxDistance() - band);
        double bearing = Math.atan2(mob.getZ() - target.getZ(), mob.getX() - target.getX());
        // o ponto do círculo pode cair numa parede, num pilar ou num degrau: antes de desistir, tenta o mesmo lado mais
        // perto e mais longe, e depois o outro lado (perto da parede do salão ele trocava de lado e pulava sem motivo)
        for (float side : new float[] {strafeSide, -strafeSide}) {
            for (double r : new double[] {radius, Math.max(duel.minDistance() * 0.7, radius - ORBIT_TRY), radius + ORBIT_TRY}) {
                double next = bearing + side * ORBIT_ARC / Math.max(1.5, r);
                double x = target.getX() + Math.cos(next) * r;
                double z = target.getZ() + Math.sin(next) * r;
                // num desnível, o círculo fica na altura dele (não procura caminho até o alto onde o alvo está)
                Path path = mob.getNavigation().createPath(x, uneven ? mob.getY() : target.getY(), z, 0);
                if (path != null && path.canReach() && mob.getNavigation().moveTo(path, duel.strafeSpeed())) {
                    strafeSide = side;
                    return;
                }
            }
        }
        stuck();
    }

    /** Conta os ticks parado enquanto rodeia (andou menos que {@link #STUCK_STEP} desde o tick anterior). */
    private void trackStuck() {
        Vec3 now = mob.position();
        if (lastPos != null && now.subtract(lastPos).horizontalDistanceSqr() < STUCK_STEP * STUCK_STEP) {
            if (++stillTicks >= STUCK_TICKS) {
                stillTicks = 0;
                stuck();
            }
        } else {
            stillTicks = Math.max(0, stillTicks - 2);
        }
        lastPos = now;
        if (stuckCount > 0 && mob.level().getGameTime() - lastStuckAt > STUCK_MEMORY) {
            stuckCount = 0;
        }
    }

    /** Preso: a primeira vez troca de lado; de novo logo depois, pula para sair (o degrau alto, a quina). */
    private void stuck() {
        stuckCount++;
        lastStuckAt = mob.level().getGameTime();
        repathTicks = 0;
        if (stuckCount == 1) {
            strafeSide = -strafeSide;
            mob.telemetry().note("rodeio preso: troca de lado");
            return;
        }
        stuckCount = 0;
        mob.telemetry().note("rodeio preso de novo: pulo");
        if (mob.onGround()) {
            float yaw = mob.getYRot() * Mth.DEG_TO_RAD;
            // pula de lado, para onde rodeava (a direita de quem olha é (-cos, -sin); o lado -1 é a esquerda)
            double sx = -Mth.cos(yaw) * strafeSide;
            double sz = -Mth.sin(yaw) * strafeSide;
            mob.setDeltaMovement(sx * HOP_SIDE, HOP_UP, sz * HOP_SIDE);
            mob.hasImpulse = true;
            if (!duel.hopAnim().isEmpty()) {
                mob.playAction(duel.hopAnim(), duel.hopTicks());
            }
            hopTicks = duel.hopTicks();
            mob.getNavigation().stop();
        }
    }

    private void stopStrafe() {
        if (orbiting) {
            orbiting = false;
            if (mob.getMoveControl() instanceof DuelMoveControl duelMove) {
                duelMove.faceWhileMoving(null);
            }
            mob.getNavigation().stop();
            stillTicks = 0;
            lastPos = null;
        }
        if (!strafeAnim.isEmpty()) {
            mob.clearActionIf(strafeAnim);
            strafeAnim = "";
            mob.getMoveControl().strafe(0F, 0F);
            mob.setZza(0F);
            mob.setXxa(0F);
        }
    }

    private void backstep(LivingEntity target) {
        stopStrafe();
        mob.getNavigation().stop();
        if (!mob.hasRootMotion(duel.backstepAnim())) {
            // sem root motion na animação: o empurrão do JSON e um pulinho
            Vec3 away = mob.position().subtract(target.position()).multiply(1, 0, 1);
            away = away.lengthSqr() < 1.0E-4 ? new Vec3(1, 0, 0) : away.normalize();
            mob.setDeltaMovement(away.x * duel.backstepPush(), 0.28, away.z * duel.backstepPush());
            mob.hasImpulse = true;
        } else {
            // a animação leva o corpo para trás: de frente para o alvo, o "trás" dela é para longe dele
            mob.faceTarget(target);
        }
        mob.playAction(duel.backstepAnim(), duel.backstepTicks());
        backstepTicks = duel.backstepTicks();
        planned = -1;
        counterAfterBackstep = -1;
        punishing = null;
    }

    private float guardRange() {
        return mob.getBossKit() == null ? 0F : mob.getBossKit().guard().map(g -> g.range()).orElse(0F);
    }

    private float guardChance() {
        return mob.getBossKit() == null ? 0F : mob.getBossKit().guard().map(g -> g.chance()).orElse(0F);
    }

    private double horizontalDistance(LivingEntity target) {
        double dx = target.getX() - mob.getX();
        double dz = target.getZ() - mob.getZ();
        return Math.sqrt(dx * dx + dz * dz);
    }
}
