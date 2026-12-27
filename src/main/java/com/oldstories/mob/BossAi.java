package com.oldstories.mob;

import java.util.List;
import java.util.Map;

import com.mojang.serialization.Codec;
import com.mojang.serialization.codecs.RecordCodecBuilder;

/**
 * A IA de combate do duelista ("boss.ai", R3 da reforma do Campeão Caído, docs/CAMPEAO_REFORMA.md). Tudo opcional: sem
 * o bloco, o duelista luta como antes (sorteio por peso, sem leitura do jogador).
 * <ul>
 * <li>phases: a curva de dificuldade, uma linha por fase (a primeira é a fase 1); a última vale para as seguintes
 *     ({@link Curve}).</li>
 * <li>tactics: o papel de cada golpe, pela "anim" do ataque ({@link Tactic}): que hábito do jogador ele pune, quanto a
 *     mira se adianta quando pune, se fecha distância, se serve contra desnível, se só sai como reação.</li>
 * <li>chains: depois de um golpe que ACERTOU, os golpes que podem emendar (o primeiro que alcança).</li>
 * <li>feints: em que tick da armação o golpe é interrompido quando vira finta (troca por outro golpe ao alcance).</li>
 * <li>hitches: a trava no meio do gesto: no "tick" o golpe para por "ticks" (a animação congela junto).</li>
 * <li>counters: o contra-ataque depois de saltar para trás de quem fica colado (o primeiro disponível).</li>
 * <li>read: a leitura do jogador ({@link Read}).</li>
 * <li>memory: quanto vale no sorteio um golpe usado há pouco: o primeiro número é o do último golpe, o segundo o do
 *     penúltimo, e assim por diante (0,3 = três vezes menos provável). Vale também para a emenda e para a finta.</li>
 * </ul>
 */
public record BossAi(List<Curve> phases, Map<String, Tactic> tactics, Map<String, List<String>> chains,
                     Map<String, Integer> feints, Map<String, Hitch> hitches, List<String> counters, Read read,
                     List<Float> memory) {

    public static final Codec<BossAi> CODEC = RecordCodecBuilder.create(instance -> instance.group(
            Curve.CODEC.listOf().optionalFieldOf("phases", List.of()).forGetter(BossAi::phases),
            Codec.unboundedMap(Codec.STRING, Tactic.CODEC).optionalFieldOf("tactics", Map.of()).forGetter(BossAi::tactics),
            Codec.unboundedMap(Codec.STRING, Codec.STRING.listOf()).optionalFieldOf("chains", Map.of())
                    .forGetter(BossAi::chains),
            Codec.unboundedMap(Codec.STRING, Codec.intRange(0, 400)).optionalFieldOf("feints", Map.of())
                    .forGetter(BossAi::feints),
            Codec.unboundedMap(Codec.STRING, Hitch.CODEC).optionalFieldOf("hitches", Map.of()).forGetter(BossAi::hitches),
            Codec.STRING.listOf().optionalFieldOf("counters", List.of()).forGetter(BossAi::counters),
            Read.CODEC.optionalFieldOf("read", Read.DEFAULT).forGetter(BossAi::read),
            Codec.floatRange(0F, 1F).listOf().optionalFieldOf("memory", List.of()).forGetter(BossAi::memory)
    ).apply(instance, BossAi::new));

    /** A linha da curva da fase {@code shown} (1, 2, 3...); sem linhas, a curva neutra. */
    public Curve curve(int shown) {
        if (phases.isEmpty()) {
            return Curve.NEUTRAL;
        }
        return phases.get(Math.max(0, Math.min(phases.size() - 1, shown - 1)));
    }

    public Tactic tactic(String anim) {
        return tactics.getOrDefault(anim, Tactic.NONE);
    }

    /**
     * Uma fase da curva de dificuldade.
     * <ul>
     * <li>anticipation: quanto a mira se adianta ao movimento do alvo (0 = onde ele está; 1 = onde vai estar no
     *     impacto, se mantiver o passo). Vale para o giro na armação, o destino do passo-relâmpago e o pouso do salto.</li>
     * <li>windup_rate: velocidade da armação (até o primeiro impacto; a animação acelera junto). 1 = a autorada.</li>
     * <li>recovery: multiplica a recarga depois de cada golpe.</li>
     * <li>patience_min/max: ticks de rodeio, depois da recarga, antes de escolher o golpe (agressividade: menos é mais
     *     agressivo). Punindo um hábito, não espera.</li>
     * <li>chain: chance de emendar depois de um golpe que acertou ({@link BossAi#chains}).</li>
     * <li>feint: chance de o golpe seguinte a um erro começar como finta ({@link BossAi#feints}).</li>
     * <li>hitch: chance de a trava no meio do gesto ({@link BossAi#hitches}).</li>
     * <li>punish: o peso da leitura do jogador no sorteio (0 = ignora o hábito).</li>
     * <li>ricochet_hops: quantos pilares a mais o ricochete visita antes do corte.</li>
     * <li>arc_mul: multiplica a abertura dos impactos (golpes "mais abertos").</li>
     * <li>backstep_counter: chance de o salto para trás (de quem apanhou) já emendar um golpe, sem pausa.</li>
     * <li>press: chance de um golpe que fecha distância ("closer") e NÃO acertou emendar assim mesmo, se deixou o alvo
     *     ao alcance: quem luta de longe não ganha a pausa inteira só por ter saído da linha.</li>
     * <li>approach: quantos ticks ele corre atrás do alvo para um golpe curto antes de trocar por um que já alcança
     *     (quem luta recuando o fazia correr quatro segundos à toa).</li>
     * </ul>
     */
    public record Curve(float anticipation, float windupRate, float recovery, int patienceMin, int patienceMax,
                        float chain, float feint, float hitch, float punish, int ricochetHops, float arcMul,
                        float backstepCounter, float press, int approach) {
        public static final Curve NEUTRAL = new Curve(0F, 1F, 1F, 0, 0, 0F, 0F, 0F, 0F, 0, 1F, 0F, 0F, 80);

        public static final Codec<Curve> CODEC = RecordCodecBuilder.create(instance -> instance.group(
                Codec.floatRange(0F, 1.5F).optionalFieldOf("anticipation", 0F).forGetter(Curve::anticipation),
                Codec.floatRange(0.5F, 2F).optionalFieldOf("windup_rate", 1F).forGetter(Curve::windupRate),
                Codec.floatRange(0.2F, 3F).optionalFieldOf("recovery", 1F).forGetter(Curve::recovery),
                Codec.intRange(0, 200).optionalFieldOf("patience_min", 0).forGetter(Curve::patienceMin),
                Codec.intRange(0, 200).optionalFieldOf("patience_max", 0).forGetter(Curve::patienceMax),
                Codec.floatRange(0F, 1F).optionalFieldOf("chain", 0F).forGetter(Curve::chain),
                Codec.floatRange(0F, 1F).optionalFieldOf("feint", 0F).forGetter(Curve::feint),
                Codec.floatRange(0F, 1F).optionalFieldOf("hitch", 0F).forGetter(Curve::hitch),
                Codec.floatRange(0F, 3F).optionalFieldOf("punish", 0F).forGetter(Curve::punish),
                Codec.intRange(0, 4).optionalFieldOf("ricochet_hops", 0).forGetter(Curve::ricochetHops),
                Codec.floatRange(0.5F, 2F).optionalFieldOf("arc_mul", 1F).forGetter(Curve::arcMul),
                Codec.floatRange(0F, 1F).optionalFieldOf("backstep_counter", 0F).forGetter(Curve::backstepCounter),
                Codec.floatRange(0F, 1F).optionalFieldOf("press", 0F).forGetter(Curve::press),
                Codec.intRange(5, 200).optionalFieldOf("approach", 80).forGetter(Curve::approach)
        ).apply(instance, Curve::new));
    }

    /**
     * O papel de um golpe. "punish": hábitos do jogador que ele pune ("strafe" anda de lado, "flee" foge, "close" fica
     * colado, "jump" pula, "heal" se cura). "lead": a antecipação da mira quando sai como punição (a linha travada à
     * frente de quem anda de lado). "closer": fecha distância (passo, salto). "height": serve contra alvo mais alto ou
     * mais baixo. "reactive": fora do sorteio comum, só como punição ou contra desnível.
     */
    public record Tactic(List<String> punish, float lead, boolean closer, boolean height, boolean reactive) {
        public static final Tactic NONE = new Tactic(List.of(), 0F, false, false, false);

        public static final Codec<Tactic> CODEC = RecordCodecBuilder.create(instance -> instance.group(
                Codec.STRING.listOf().optionalFieldOf("punish", List.of()).forGetter(Tactic::punish),
                Codec.floatRange(0F, 1.5F).optionalFieldOf("lead", 0F).forGetter(Tactic::lead),
                Codec.BOOL.optionalFieldOf("closer", false).forGetter(Tactic::closer),
                Codec.BOOL.optionalFieldOf("height", false).forGetter(Tactic::height),
                Codec.BOOL.optionalFieldOf("reactive", false).forGetter(Tactic::reactive)
        ).apply(instance, Tactic::new));
    }

    /** A trava no meio do gesto: no "tick" do golpe, para por "ticks" (tem de cair antes do impacto que ela atrasa). */
    public record Hitch(int tick, int ticks) {
        public static final Codec<Hitch> CODEC = RecordCodecBuilder.create(instance -> instance.group(
                Codec.intRange(0, 400).fieldOf("tick").forGetter(Hitch::tick),
                Codec.intRange(1, 40).optionalFieldOf("ticks", 6).forGetter(Hitch::ticks)
        ).apply(instance, Hitch::new));
    }

    /**
     * A leitura do jogador: média móvel de "window_ticks" ticks de cada hábito (0..1); o dominante é o maior acima de
     * "threshold". "strafe_speed"/"flee_speed": a velocidade (blocos/tick) que conta como hábito cheio; "close_gap":
     * colado é a menos disto (blocos entre as caixas).
     */
    public record Read(int windowTicks, float threshold, float strafeSpeed, float fleeSpeed, float closeGap) {
        public static final Read DEFAULT = new Read(60, 0.45F, 0.09F, 0.09F, 1.2F);

        public static final Codec<Read> CODEC = RecordCodecBuilder.create(instance -> instance.group(
                Codec.intRange(5, 400).optionalFieldOf("window_ticks", 60).forGetter(Read::windowTicks),
                Codec.floatRange(0.05F, 1F).optionalFieldOf("threshold", 0.45F).forGetter(Read::threshold),
                Codec.floatRange(0.01F, 1F).optionalFieldOf("strafe_speed", 0.09F).forGetter(Read::strafeSpeed),
                Codec.floatRange(0.01F, 1F).optionalFieldOf("flee_speed", 0.09F).forGetter(Read::fleeSpeed),
                Codec.floatRange(0F, 8F).optionalFieldOf("close_gap", 1.2F).forGetter(Read::closeGap)
        ).apply(instance, Read::new));
    }
}
