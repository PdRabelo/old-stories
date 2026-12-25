package com.oldstories.mob;

import java.util.List;
import java.util.Optional;

import com.mojang.serialization.Codec;
import com.mojang.serialization.DataResult;
import com.mojang.serialization.MapCodec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import com.oldstories.mob.fx.Burst;
import com.oldstories.mob.fx.SoundSpec;
import com.oldstories.mob.fx.TimedSound;

/**
 * Um golpe corpo a corpo do mob, com telegrafia. O mob tem uma <b>lista</b> deles (campo "attacks"
 * do modelo) e sorteia um a cada investida: é daí que vem a variação entre ataques normais.
 *
 * Linha do tempo, em ticks a partir do começo da animação:
 * a animação "anim" começa; cada {@link Hit} sai no tick dele (o dano só acerta quem ainda estiver
 * ao alcance, então a telegrafia é um aviso real); os {@link Lunge} empurram o mob; os "effects"
 * soltam partículas. O golpe acaba em length_ticks e o próximo só começa cooldown_ticks depois.
 *
 * Escolha do golpe: só entram os que o alcance permite (min_range / max_range, em blocos entre as
 * bordas das hitboxes) e o sorteio é por "weight". O mob evita repetir o mesmo golpe duas vezes
 * seguidas quando tem outra opção.
 *
 * "track" (voadores com voo novo): durante a armação, até o primeiro golpe, o mob continua voando para onde
 * o alvo vai estar, em vez de congelar no lugar. Depois do primeiro golpe o movimento é da física (investidas).
 * "follow_up" (voadores): o nome ("anim") do golpe que vem logo em seguida, sem o intervalo de circular — um combo.
 */
public record MobAttack(
        String anim,
        float weight,
        float minRange,
        float maxRange,
        int lengthTicks,
        int cooldownTicks,
        float turnSpeed,
        List<Hit> hits,
        List<Burst> effects,
        List<Lunge> lunges,
        AttackSounds voice,
        boolean track,
        Optional<String> followUp,
        List<MobRay> rays,
        Optional<MobBeam> beam,
        Rules rules) {

    public static final Codec<MobAttack> CODEC = RecordCodecBuilder.<MobAttack>create(instance -> instance.group(
            Codec.STRING.optionalFieldOf("anim", "attack").forGetter(MobAttack::anim),
            Codec.floatRange(0.01F, 100F).optionalFieldOf("weight", 1F).forGetter(MobAttack::weight),
            Codec.floatRange(0F, 32F).optionalFieldOf("min_range", 0F).forGetter(MobAttack::minRange),
            Codec.floatRange(0F, 32F).optionalFieldOf("max_range", 2F).forGetter(MobAttack::maxRange),
            Codec.intRange(1, 400).fieldOf("length_ticks").forGetter(MobAttack::lengthTicks),
            Codec.intRange(0, 400).optionalFieldOf("cooldown_ticks", 20).forGetter(MobAttack::cooldownTicks),
            Codec.floatRange(0F, 180F).optionalFieldOf("turn_speed", 15F).forGetter(MobAttack::turnSpeed),
            Hit.CODEC.listOf().optionalFieldOf("hits", List.of()).forGetter(MobAttack::hits),
            Burst.CODEC.listOf().optionalFieldOf("effects", List.of()).forGetter(MobAttack::effects),
            Lunge.CODEC.listOf().optionalFieldOf("lunges", List.of()).forGetter(MobAttack::lunges),
            AttackSounds.CODEC.forGetter(MobAttack::voice),
            Codec.BOOL.optionalFieldOf("track", false).forGetter(MobAttack::track),
            Codec.STRING.optionalFieldOf("follow_up").forGetter(MobAttack::followUp),
            MobRay.CODEC.listOf().optionalFieldOf("rays", List.of()).forGetter(MobAttack::rays),
            MobBeam.CODEC.optionalFieldOf("beam").forGetter(MobAttack::beam),
            Rules.CODEC.forGetter(MobAttack::rules)
    ).apply(instance, MobAttack::new)).validate(MobAttack::validate);

    /**
     * Regras do golpe, no mesmo nível do JSON dele (juntas num campo só pelo limite de 16 do codec):
     * "recharge_ticks" (o golpe não volta antes disso) e "block": "unblockable" (o escudo não segura; o golpe
     * telegrafado fica vermelho; docs/COMBATE_CORPO_A_CORPO.md C9 e 7.2). Padrão: bloqueável.
     * Ritmo do mob de chão (docs/BALANCO_COMBATE.md): "next", as emendas ({@link Link}), e "hold", a trava de tamanho
     * sorteado no meio da armação ({@link Hold}).
     */
    public record Rules(int rechargeTicks, String block, List<Link> next, Optional<Hold> hold) {
        public static final List<String> BLOCKS = List.of("blockable", "unblockable");
        public static final MapCodec<Rules> CODEC = RecordCodecBuilder.mapCodec(instance -> instance.group(
                Codec.intRange(0, 72000).optionalFieldOf("recharge_ticks", 0).forGetter(Rules::rechargeTicks),
                Codec.STRING.validate(b -> BLOCKS.contains(b) ? DataResult.success(b)
                                : DataResult.error(() -> "block: '" + b + "' (use blockable ou unblockable)"))
                        .optionalFieldOf("block", "blockable").forGetter(Rules::block),
                Link.CODEC.listOf().optionalFieldOf("next", List.of()).forGetter(Rules::next),
                Hold.CODEC.optionalFieldOf("hold").forGetter(Rules::hold)
        ).apply(instance, Rules::new));
    }

    /**
     * Uma emenda: terminado o golpe, sai "anim" depois de "delay_ticks", sem a recarga normal. "on": "hit" (só se
     * acertou), "miss" (só se errou) ou "any". "chance" de 0 a 1. Se o alvo não estiver ao alcance dela, o mob tem
     * "window_ticks" para chegar; passou, volta a valer a recarga normal. Vale a primeira da lista que couber.
     */
    public record Link(String anim, float chance, String on, int delayTicks, int windowTicks) {
        public static final List<String> WHEN = List.of("any", "hit", "miss");
        public static final Codec<Link> CODEC = RecordCodecBuilder.create(instance -> instance.group(
                Codec.STRING.fieldOf("anim").forGetter(Link::anim),
                Codec.floatRange(0F, 1F).optionalFieldOf("chance", 1F).forGetter(Link::chance),
                Codec.STRING.validate(w -> WHEN.contains(w) ? DataResult.success(w)
                                : DataResult.error(() -> "on: '" + w + "' (use any, hit ou miss)"))
                        .optionalFieldOf("on", "any").forGetter(Link::on),
                Codec.intRange(0, 100).optionalFieldOf("delay_ticks", 2).forGetter(Link::delayTicks),
                Codec.intRange(0, 200).optionalFieldOf("window_ticks", 14).forGetter(Link::windowTicks)
        ).apply(instance, Link::new));

        public boolean fits(boolean connected) {
            return "any".equals(on) || "hit".equals(on) == connected;
        }
    }

    /**
     * A trava da armação: no tick "tick" o gesto congela por um tempo sorteado entre "min_ticks" e "max_ticks" (a
     * animação para junto), com "chance". Quem decora o tempo do golpe esquiva cedo; quem olha a lâmina, não.
     */
    public record Hold(int tick, int minTicks, int maxTicks, float chance) {
        public static final Codec<Hold> CODEC = RecordCodecBuilder.<Hold>create(instance -> instance.group(
                Codec.intRange(1, 400).fieldOf("tick").forGetter(Hold::tick),
                Codec.intRange(1, 100).optionalFieldOf("min_ticks", 1).forGetter(Hold::minTicks),
                Codec.intRange(1, 100).fieldOf("max_ticks").forGetter(Hold::maxTicks),
                Codec.floatRange(0F, 1F).optionalFieldOf("chance", 1F).forGetter(Hold::chance)
        ).apply(instance, Hold::new)).validate(h -> h.minTicks() <= h.maxTicks() ? DataResult.success(h)
                : DataResult.error(() -> "hold: min_ticks maior que max_ticks"));
    }

    /** As emendas do golpe. */
    public List<Link> next() {
        return rules.next();
    }

    /** A trava sorteada da armação. */
    public Optional<Hold> hold() {
        return rules.hold();
    }

    /** O golpe não volta antes de tantos ticks. */
    public int rechargeTicks() {
        return rules.rechargeTicks();
    }

    /** O escudo não segura este golpe. */
    public boolean unblockable() {
        return "unblockable".equals(rules.block());
    }

    /**
     * Os sons do golpe, no mesmo nível do JSON dele (juntos num campo só pelo limite de 16 do codec): "sound" toca no
     * começo e cada um de "sounds" no "tick" dele (a areia enquanto rola, a batida do tombo), acertando ou não.
     */
    public record AttackSounds(Optional<SoundSpec> sound, List<TimedSound> sounds) {
        public static final MapCodec<AttackSounds> CODEC = RecordCodecBuilder.mapCodec(instance -> instance.group(
                SoundSpec.CODEC.optionalFieldOf("sound").forGetter(AttackSounds::sound),
                TimedSound.CODEC.listOf().optionalFieldOf("sounds", List.of()).forGetter(AttackSounds::sounds)
        ).apply(instance, AttackSounds::new));
    }

    /** Som do começo do golpe. */
    public Optional<SoundSpec> sound() {
        return voice.sound();
    }

    /** Sons com "tick" próprio. */
    public List<TimedSound> sounds() {
        return voice.sounds();
    }

    private DataResult<MobAttack> validate() {
        if (hits.isEmpty() && rays.isEmpty() && beam.isEmpty()) {
            return DataResult.error(() -> "o ataque '" + anim + "' precisa de \"hits\", \"rays\" ou \"beam\"");
        }
        for (MobRay ray : rays) {
            if (ray.tick() >= lengthTicks || ray.lockTick() > ray.tick() || ray.aimTick() > ray.lockTick()) {
                return DataResult.error(() -> "raio de '" + anim + "' fora de ordem: aim_tick <= lock_tick <= tick"
                        + " < length_ticks");
            }
        }
        if (beam.isPresent() && (beam.get().endTick() > lengthTicks || beam.get().startTick() >= beam.get().endTick())) {
            return DataResult.error(() -> "feixe de '" + anim + "' fora de ordem: start_tick < end_tick <= length_ticks");
        }
        if (rules.hold().isPresent() && rules.hold().get().tick() >= firstHitTick()) {
            return DataResult.error(() -> "hold de '" + anim + "' depois do primeiro impacto (tick " + firstHitTick() + ")");
        }
        for (Hit hit : hits) {
            if (hit.tick() >= lengthTicks) {
                return DataResult.error(() -> "o golpe no tick " + hit.tick() + " de '" + anim
                        + "' acontece depois do fim da animação (length_ticks = " + lengthTicks + ")");
            }
            if (hit.tick() + hit.window() >= lengthTicks) {
                return DataResult.error(() -> "a janela do golpe no tick " + hit.tick() + " de '" + anim
                        + "' passa do fim da animação (tick + window >= length_ticks = " + lengthTicks + ")");
            }
        }
        if (maxRange < minRange) {
            return DataResult.error(() -> "max_range menor que min_range em '" + anim + "'");
        }
        return DataResult.success(this);
    }

    /** Tick do primeiro golpe depois de {@code tick} (o fim do ataque, se não há mais nenhum). */
    public int hitTickAfter(int tick) {
        int next = lengthTicks;
        for (Hit hit : hits) {
            if (hit.tick() > tick) {
                next = Math.min(next, hit.tick());
            }
        }
        return next;
    }

    /** O golpe deste tick fecha um bote mirado? Nele o mob freia. */
    public boolean brakesAt(int tick) {
        for (Lunge lunge : lunges) {
            if (lunge.aim() && hitTickAfter(lunge.tick()) == tick) {
                return true;
            }
        }
        return false;
    }

    /** Tick do primeiro golpe: até lá o mob ainda gira para o alvo. */
    public int firstHitTick() {
        int first = lengthTicks;
        for (Hit hit : hits) {
            first = Math.min(first, hit.tick());
        }
        return first;
    }

    /**
     * Até que tick o mob ainda gira o corpo para o alvo: o primeiro golpe (menos o "lock_ticks" dele), o último raio
     * ou o começo do feixe (daí em diante quem vira o mob é o próprio feixe).
     */
    public int facingUntilTick() {
        if (beam.isPresent()) {
            return beam.get().startTick();
        }
        if (!rays.isEmpty()) {
            int last = 0;
            for (MobRay ray : rays) {
                last = Math.max(last, ray.tick());
            }
            return last;
        }
        int first = firstHitTick();
        int lock = 0;
        for (Hit hit : hits) {
            if (hit.tick() == first) {
                lock = Math.max(lock, hit.lockTicks());
            }
        }
        return Math.max(0, first - lock);
    }

    /** Até que tick um golpe com "track" segue mirando: o primeiro golpe ou a primeira investida. */
    public int trackUntilTick() {
        int until = firstHitTick();
        for (Lunge lunge : lunges) {
            until = Math.min(until, lunge.tick());
        }
        return until;
    }

    /** Este golpe pode ser usado a esta distância (entre as bordas das hitboxes)? */
    public boolean inRange(double gap) {
        return gap >= minRange && gap <= maxRange;
    }

    /**
     * Um impacto dentro do ataque.
     * - damage: multiplicador do dano do mob (1 = o dano do JSON).
     * - reach: alcance extra em blocos, somado à hitbox do mob (o bote da animação avança).
     * - arc: abertura em graus à frente do mob; quem está fora dela escapa.
     * - knockback / lift: empurrão horizontal e para cima.
     * - aoe: acerta todos os jogadores na área, não só o alvo do ataque.
     * - particles / sound: o que sai no momento do impacto.
     * - lock_ticks: o mob para de girar para o alvo tantos ticks antes do impacto (vale no primeiro golpe):
     *   é a janela para sair da linha.
     * - reach_up: alcance extra para cima e para baixo, em blocos (alvo num degrau, mob baixo). Todo golpe já tem
     *   pelo menos meio bloco.
     * - once: não sai se o ataque já acertou (corrida com vários impactos que fere uma vez só).
     * - window: o impacto vale do "tick" até "tick" + "window" (golpe varrido, R3 da reforma do Campeão Caído): a cada
     *   tick da janela o alcance e o arco são medidos de novo (o corpo andou, o jogador andou); acerta cada um uma vez.
     *   0 = um instante só, como antes.
     * - sweep: com janela, a lâmina varre o arco: 1 da direita para a esquerda dele, -1 da esquerda para a direita
     *   (a cada tick vale só a fatia por onde ela passou); 0 = o arco inteiro em todo tick da janela (estocada).
     * - hit_fx: efeito V2 no peito de quem levou, quando o dano entrou (não no escudo nem na esquiva), virado do mob
     *   para ele; "{phase}" vira o número da fase do chefe (R5 da reforma do Campeão Caído).
     * - push: para onde o knockback joga: "forward" (para onde o mob olha, padrão), "side" (para o lado da linha dele em
     *   que a vítima está: a investida que passa) ou "out" (para longe do centro dele: golpe em volta).
     * O record está no limite de 16 campos do codec: o próximo campo pede um bloco aninhado.
     */
    public record Hit(int tick, float damage, float reach, float arc, float knockback, float lift,
                      boolean aoe, List<Burst> particles, Optional<SoundSpec> sound, int lockTicks, float reachUp,
                      boolean once, int window, int sweep, Optional<String> hitFx, String push) {

        public static final List<String> PUSHES = List.of("forward", "side", "out", "pull");

        public static final Codec<Hit> CODEC = RecordCodecBuilder.create(instance -> instance.group(
                Codec.intRange(0, 400).fieldOf("tick").forGetter(Hit::tick),
                Codec.floatRange(0F, 10F).optionalFieldOf("damage", 1F).forGetter(Hit::damage),
                // até 32: golpe de arena (o Iai do Campeão Caído pega a sala inteira); a forja avisa reach > 8 sem "aoe"
                Codec.floatRange(0F, 32F).optionalFieldOf("reach", 0.6F).forGetter(Hit::reach),
                Codec.floatRange(1F, 360F).optionalFieldOf("arc", 180F).forGetter(Hit::arc),
                Codec.floatRange(0F, 5F).optionalFieldOf("knockback", 0F).forGetter(Hit::knockback),
                Codec.floatRange(0F, 3F).optionalFieldOf("lift", 0F).forGetter(Hit::lift),
                Codec.BOOL.optionalFieldOf("aoe", false).forGetter(Hit::aoe),
                Burst.CODEC.listOf().optionalFieldOf("particles", List.of()).forGetter(Hit::particles),
                SoundSpec.CODEC.optionalFieldOf("sound").forGetter(Hit::sound),
                Codec.intRange(0, 400).optionalFieldOf("lock_ticks", 0).forGetter(Hit::lockTicks),
                Codec.floatRange(0F, 4F).optionalFieldOf("reach_up", 0F).forGetter(Hit::reachUp),
                Codec.BOOL.optionalFieldOf("once", false).forGetter(Hit::once),
                Codec.intRange(0, 40).optionalFieldOf("window", 0).forGetter(Hit::window),
                Codec.intRange(-1, 1).optionalFieldOf("sweep", 0).forGetter(Hit::sweep),
                Codec.STRING.optionalFieldOf("hit_fx").forGetter(Hit::hitFx),
                Codec.STRING.validate(p -> PUSHES.contains(p) ? DataResult.success(p)
                                : DataResult.error(() -> "push: \"" + p + "\" (use forward, side, out ou pull)"))
                        .optionalFieldOf("push", "forward").forGetter(Hit::push)
        ).apply(instance, Hit::new));
    }

    /**
     * Empurrão do próprio mob durante o ataque (o bote): "forward" blocos por tick na direção em que
     * ele está virado e "up" para cima. É o que faz o salto e a investida saírem do lugar.
     * Com "aim" (mob de chão), "forward" vira o TETO do impulso: o mob calcula o necessário para chegar ao alvo no
     * tick do golpe seguinte e freia nele, em vez de cair curto de longe ou passar direto de perto.
     */
    public record Lunge(int tick, float forward, float up, boolean aim) {

        public static final Codec<Lunge> CODEC = RecordCodecBuilder.create(instance -> instance.group(
                Codec.intRange(0, 400).fieldOf("tick").forGetter(Lunge::tick),
                Codec.floatRange(-3F, 3F).optionalFieldOf("forward", 0F).forGetter(Lunge::forward),
                Codec.floatRange(-3F, 3F).optionalFieldOf("up", 0F).forGetter(Lunge::up),
                Codec.BOOL.optionalFieldOf("aim", false).forGetter(Lunge::aim)
        ).apply(instance, Lunge::new));
    }
}
