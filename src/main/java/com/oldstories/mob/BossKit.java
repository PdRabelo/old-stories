package com.oldstories.mob;

import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.Optional;

import com.mojang.serialization.Codec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import com.oldstories.mob.fx.Burst;
import com.oldstories.mob.fx.SoundSpec;

import net.minecraft.core.particles.ParticleOptions;
import net.minecraft.core.particles.ParticleTypes;

/**
 * Kit de chefe ("boss" dentro de "model"), primeiro usado pelo Campeão Caído (art/forge/fichas/fallen_champion.md).
 * Tudo aqui é opcional; um mob comum não tem o bloco.
 * <ul>
 * <li>translucent: ossos cujo nome começa com "bone_prefix" (e os filhos deles) são desenhados translúcidos, com
 *     "alpha" (a sombra do campeão).</li>
 * <li>duel: IA de duelista no chão ({@link Duel}).</li>
 * <li>phases: várias fases em sequência ({@link Phase}); substitui "model.phases". O controlador de fase toca
 *     "phase1", depois "phase_break2" e "phase2", "phase_break3" e "phase3"...</li>
 * <li>moves: extras por golpe, pela "anim" do ataque ({@link Move}): passo-relâmpago, corte em linha, marca no
 *     chão e sons marcados.</li>
 * <li>ai: a IA de combate do duelista ({@link BossAi}): curva por fase, leitura do jogador, punições, emendas, fintas.</li>
 * <li>partner: a sombra solta como parceira do dono (R4, {@link Partner}): papéis, duplas e a regra de justiça.</li>
 * </ul>
 * Campos que ainda não têm Java (projéteis, fendas, guarda, pilares, sombra solta, falas, trilha, fim
 * ajoelhado) ficam no JSON e são ignorados até existirem.
 */
public record BossKit(Optional<Translucent> translucent, Optional<Duel> duel, List<Phase> phases,
                      Map<String, Move> moves, Optional<Guard> guard, List<Line> lines, Optional<Music> music,
                      Optional<Defeat> defeat, Optional<Minion> minion, Optional<BossAi> ai,
                      Optional<Partner> partner, Optional<Bar> bar) {

    public static final Codec<BossKit> CODEC = RecordCodecBuilder.create(instance -> instance.group(
            Translucent.CODEC.optionalFieldOf("translucent").forGetter(BossKit::translucent),
            Duel.CODEC.optionalFieldOf("duel").forGetter(BossKit::duel),
            Phase.CODEC.listOf().optionalFieldOf("phases", List.of()).forGetter(BossKit::phases),
            Codec.unboundedMap(Codec.STRING, Move.CODEC).optionalFieldOf("moves", Map.of()).forGetter(BossKit::moves),
            Guard.CODEC.optionalFieldOf("guard").forGetter(BossKit::guard),
            Line.CODEC.listOf().optionalFieldOf("lines", List.of()).forGetter(BossKit::lines),
            Music.CODEC.optionalFieldOf("music").forGetter(BossKit::music),
            Defeat.CODEC.optionalFieldOf("defeat").forGetter(BossKit::defeat),
            Minion.CODEC.optionalFieldOf("minion").forGetter(BossKit::minion),
            BossAi.CODEC.optionalFieldOf("ai").forGetter(BossKit::ai),
            Partner.CODEC.optionalFieldOf("partner").forGetter(BossKit::partner),
            Bar.CODEC.optionalFieldOf("bar").forGetter(BossKit::bar)
    ).apply(instance, BossKit::new));

    /**
     * A barra do chefe, no cliente ({@code client.hud.BossBarHud}): "titles" = o nome de cada fase (chaves de lang), na
     * ordem; aparece para quem está a até "range" blocos enquanto ele luta. As marcas são os "health_fraction" das fases.
     */
    public record Bar(List<String> titles, float range) {
        public static final Codec<Bar> CODEC = RecordCodecBuilder.create(instance -> instance.group(
                Codec.STRING.listOf().optionalFieldOf("titles", List.of()).forGetter(Bar::titles),
                Codec.floatRange(4F, 128F).optionalFieldOf("range", 40F).forGetter(Bar::range)
        ).apply(instance, Bar::new));

        /** "fase;fase|marca;marca|alcance", para o cliente. */
        public String encode(List<Phase> phases) {
            List<String> marks = new ArrayList<>();
            for (Phase phase : phases) {
                marks.add(Float.toString(phase.base().healthFraction()));
            }
            return String.join(";", titles) + "|" + String.join(";", marks) + "|" + range;
        }
    }

    /**
     * Uma fala flutuante (desenhada no cliente, presa ao mob): no evento "event" ("wake", "phase2", "phase3",
     * "first_parry", "first_big_hit", "summon", "iai_first", "iai", "defeat"), depois de "delay_ticks", por "ticks".
     * "voice": "champion" (branco-osso, parado) ou "entity" (violeta, tremendo). "key": chave de lang. "once": só na
     * primeira vez. Várias falas do mesmo evento com "group" > 0 alternam (uma por vez). "cut": interrompe a que está no
     * ar (sem ele, espera a vez). "word_ticks": ritmo, em ticks por palavra. "bone": osso de onde a fala sai.
     */
    public record Line(String event, int delayTicks, int ticks, String voice, String key, boolean once, int group,
                       Optional<SoundSpec> sound, boolean cut, float wordTicks, String bone) {
        public static final Codec<Line> CODEC = RecordCodecBuilder.create(instance -> instance.group(
                Codec.STRING.fieldOf("event").forGetter(Line::event),
                Codec.intRange(0, 400).optionalFieldOf("delay_ticks", 0).forGetter(Line::delayTicks),
                Codec.intRange(10, 400).optionalFieldOf("ticks", 60).forGetter(Line::ticks),
                Codec.STRING.optionalFieldOf("voice", "champion").forGetter(Line::voice),
                Codec.STRING.fieldOf("key").forGetter(Line::key),
                Codec.BOOL.optionalFieldOf("once", true).forGetter(Line::once),
                Codec.intRange(0, 16).optionalFieldOf("group", 0).forGetter(Line::group),
                SoundSpec.CODEC.optionalFieldOf("sound").forGetter(Line::sound),
                Codec.BOOL.optionalFieldOf("cut", false).forGetter(Line::cut),
                Codec.floatRange(0.5F, 40F).optionalFieldOf("word_ticks", 3F).forGetter(Line::wordTicks),
                Codec.STRING.optionalFieldOf("bone", "").forGetter(Line::bone)
        ).apply(instance, Line::new));
    }

    /**
     * Trilha do chefe, no cliente ("com.oldstories.client.BossMusic"). Só "tracks" é obrigatório: um laço por fase (a 1, a 2...), tocado sem
     * atenuação para quem está a até "range" blocos enquanto ele luta; durante o silêncio de um golpe (Iai) o volume cai a zero; no fim
     * (ajoelhado) toca "finale" uma vez. O resto é opcional:
     * <ul>
     * <li>"intro" e "intro_ticks": a vinheta de quando ele acorda e em que tique dela o laço da fase 1 entra (a cauda continua por cima).</li>
     * <li>"transitions" e "transition_ticks": o mesmo para cada troca (a 1a é da fase 1 para a 2).</li>
     * <li>"tension": um laço por fase, do mesmo tamanho de "tracks", somado por cima; "tension_life": por fase, a fração da vida em que ele
     *     começa a subir e a em que está inteiro.</li>
     * <li>"section_ticks": por fase, o tique em que cada seção começa (depois do silêncio a música volta no começo de uma);
     *     "loop_ticks": o tamanho de cada laço.</li>
     * <li>"volume": 1 = o volume do arquivo.</li>
     * </ul>
     */
    public record Music(List<String> tracks, float range, Optional<String> finale, Optional<String> intro, int introTicks,
                        List<String> transitions, List<Integer> transitionTicks, List<String> tension, List<List<Float>> tensionLife,
                        List<List<Integer>> sectionTicks, List<Integer> loopTicks, float volume) {
        public static final Codec<Music> CODEC = RecordCodecBuilder.create(instance -> instance.group(
                Codec.STRING.listOf(1, 16).fieldOf("tracks").forGetter(Music::tracks),
                Codec.floatRange(4F, 128F).optionalFieldOf("range", 40F).forGetter(Music::range),
                Codec.STRING.optionalFieldOf("finale").forGetter(Music::finale),
                Codec.STRING.optionalFieldOf("intro").forGetter(Music::intro),
                Codec.intRange(0, 1200).optionalFieldOf("intro_ticks", 0).forGetter(Music::introTicks),
                Codec.STRING.listOf().optionalFieldOf("transitions", List.of()).forGetter(Music::transitions),
                Codec.intRange(0, 1200).listOf().optionalFieldOf("transition_ticks", List.of()).forGetter(Music::transitionTicks),
                Codec.STRING.listOf().optionalFieldOf("tension", List.of()).forGetter(Music::tension),
                Codec.FLOAT.listOf(2, 2).listOf().optionalFieldOf("tension_life", List.of()).forGetter(Music::tensionLife),
                Codec.intRange(0, 72000).listOf().listOf().optionalFieldOf("section_ticks", List.of()).forGetter(Music::sectionTicks),
                Codec.intRange(0, 72000).listOf().optionalFieldOf("loop_ticks", List.of()).forGetter(Music::loopTicks),
                Codec.floatRange(0F, 1F).optionalFieldOf("volume", 1F).forGetter(Music::volume)
        ).apply(instance, Music::new));

        /** Quanto da camada de tensão toca nesta fase com esta fração de vida. */
        public float tensionAt(int phase, float life) {
            if (phase < 1 || phase > tensionLife.size()) {
                return 0F;
            }
            float from = tensionLife.get(phase - 1).get(0);
            float full = tensionLife.get(phase - 1).get(1);
            return from <= full ? (life <= full ? 1F : 0F) : Math.clamp((from - life) / (from - full), 0F, 1F);
        }

        /** Vai pronta para o cliente (o JSON do mob não é sincronizado). */
        public String encode() {
            return CODEC.encodeStart(com.mojang.serialization.JsonOps.INSTANCE, this).getOrThrow().toString();
        }

        public static Optional<Music> decode(String text) {
            return text.isEmpty() ? Optional.empty()
                    : CODEC.parse(com.mojang.serialization.JsonOps.INSTANCE, com.google.gson.JsonParser.parseString(text)).result();
        }
    }

    /**
     * Não morre: quando a vida chegaria a zero, fica com 1, para de lutar e não leva mais dano; toca "anim" por
     * "anim_ticks" e depois "loop_anim" para sempre. Conta como vitória para quem lutou ("kill" das quests, para quem
     * estiver a até "credit_range" blocos). "fact" é o nome do fato para a quest da escolha.
     */
    public record Defeat(String anim, int animTicks, String loopAnim, String fact, float creditRange,
                         List<SoundSpec> sounds, List<Burst> particles, List<FxCue> fx) {
        public static final Codec<Defeat> CODEC = RecordCodecBuilder.create(instance -> instance.group(
                Codec.STRING.optionalFieldOf("anim", "kneel").forGetter(Defeat::anim),
                Codec.intRange(1, 400).optionalFieldOf("anim_ticks", 80).forGetter(Defeat::animTicks),
                Codec.STRING.optionalFieldOf("loop_anim", "defeated").forGetter(Defeat::loopAnim),
                Codec.STRING.optionalFieldOf("fact", "").forGetter(Defeat::fact),
                Codec.floatRange(1F, 128F).optionalFieldOf("credit_range", 40F).forGetter(Defeat::creditRange),
                SoundSpec.CODEC.listOf().optionalFieldOf("sounds", List.of()).forGetter(Defeat::sounds),
                Burst.CODEC.listOf().optionalFieldOf("particles", List.of()).forGetter(Defeat::particles),
                FxCue.CODEC.listOf().optionalFieldOf("fx", List.of()).forGetter(Defeat::fx)
        ).apply(instance, Defeat::new));
    }

    /**
     * Mob invocado por um chefe: some depois de "lifetime_ticks" (0 = nunca) ou de "max_attacks" golpes (0 = sem
     * limite), em cinza; "invulnerable" não leva dano (a sombra solta); "alternate": não ataca enquanto o dono ataca
     * (e o dono não ataca enquanto ele ataca). Some junto com o dono. "stagger": invulnerável, mas reage ao golpe
     * ({@link Stagger}, decisão D2 da reforma: a sombra nunca morre, só é empurrada, atordoada ou fica lenta).
     * "vanish_anim" por "vanish_ticks": o corpo ainda fica esse tempo, sem lutar nem levar dano, tocando a animação (a
     * sombra arrancada, o soldado que desaba); quem não é invulnerável e tem dono sai assim também quando morre, no lugar
     * da morte do jogo; "vanish_fx" é a linha do tempo de efeitos V2 da saída e "wake_fx" a do despertar ("dormant"), as
     * duas com os ticks contados como os "hits" ({@link FxCue}).
     * "fair_gap" (ticks, 0 = desligado; R8): a justiça da sombra para o invocado. Ele não começa um golpe cujo perigo
     * cairia a menos disso de um perigo do dono ou de outro invocado, nem o dono um golpe assim contra ele.
     */
    public record Minion(int lifetimeTicks, int maxAttacks, boolean invulnerable, boolean alternate,
                         List<Burst> vanishParticles, Optional<SoundSpec> vanishSound, Optional<Stagger> stagger,
                         String vanishAnim, int vanishTicks, List<FxCue> vanishFx, List<FxCue> wakeFx, int fairGap) {
        public static final Codec<Minion> CODEC = RecordCodecBuilder.create(instance -> instance.group(
                Codec.intRange(0, 72000).optionalFieldOf("lifetime_ticks", 0).forGetter(Minion::lifetimeTicks),
                Codec.intRange(0, 100).optionalFieldOf("max_attacks", 0).forGetter(Minion::maxAttacks),
                Codec.BOOL.optionalFieldOf("invulnerable", false).forGetter(Minion::invulnerable),
                Codec.BOOL.optionalFieldOf("alternate", false).forGetter(Minion::alternate),
                Burst.CODEC.listOf().optionalFieldOf("vanish_particles", List.of()).forGetter(Minion::vanishParticles),
                SoundSpec.CODEC.optionalFieldOf("vanish_sound").forGetter(Minion::vanishSound),
                Stagger.CODEC.optionalFieldOf("stagger").forGetter(Minion::stagger),
                Codec.STRING.optionalFieldOf("vanish_anim", "").forGetter(Minion::vanishAnim),
                Codec.intRange(0, 200).optionalFieldOf("vanish_ticks", 0).forGetter(Minion::vanishTicks),
                FxCue.CODEC.listOf().optionalFieldOf("vanish_fx", List.of()).forGetter(Minion::vanishFx),
                FxCue.CODEC.listOf().optionalFieldOf("wake_fx", List.of()).forGetter(Minion::wakeFx),
                Codec.intRange(0, 100).optionalFieldOf("fair_gap", 0).forGetter(Minion::fairGap)
        ).apply(instance, Minion::new));
    }

    /**
     * A reação do lacaio invulnerável ao golpe do jogador (D2). Golpe forte (dano de pelo menos "strong", crítico ou
     * skill): empurrado ("push", blocos/tick, para longe de quem bateu) e atordoado por "stun_ticks" (larga o golpe em
     * curso e toca "anim"); depois disso, "stun_cooldown" ticks em que golpe forte só empurra e deixa lento (nada de
     * atordoar em cadeia). Golpe comum: "slow_per_hit" de lentidão (soma até "slow_max", some em "slow_ticks" sem
     * apanhar) e um empurrão menor. A lentidão tira velocidade do voo e da armação. "hit_fx": efeito V2 no ponto em que
     * o golpe pega (todo golpe); "stun_fx": efeito V2 preso a ela enquanto dura o atordoamento.
     */
    public record Stagger(float strong, float push, int stunTicks, String anim, int stunCooldown, float slowPerHit,
                          float slowMax, int slowTicks, Optional<SoundSpec> sound, Optional<String> hitFx,
                          Optional<String> stunFx) {
        public static final Codec<Stagger> CODEC = RecordCodecBuilder.create(instance -> instance.group(
                Codec.floatRange(0F, 1000F).optionalFieldOf("strong", 6F).forGetter(Stagger::strong),
                Codec.floatRange(0F, 3F).optionalFieldOf("push", 0.8F).forGetter(Stagger::push),
                Codec.intRange(0, 200).optionalFieldOf("stun_ticks", 30).forGetter(Stagger::stunTicks),
                Codec.STRING.optionalFieldOf("anim", "").forGetter(Stagger::anim),
                Codec.intRange(0, 2000).optionalFieldOf("stun_cooldown", 80).forGetter(Stagger::stunCooldown),
                Codec.floatRange(0F, 1F).optionalFieldOf("slow_per_hit", 0.12F).forGetter(Stagger::slowPerHit),
                Codec.floatRange(0F, 0.9F).optionalFieldOf("slow_max", 0.6F).forGetter(Stagger::slowMax),
                Codec.intRange(1, 2000).optionalFieldOf("slow_ticks", 60).forGetter(Stagger::slowTicks),
                SoundSpec.CODEC.optionalFieldOf("sound").forGetter(Stagger::sound),
                Codec.STRING.optionalFieldOf("hit_fx").forGetter(Stagger::hitFx),
                Codec.STRING.optionalFieldOf("stun_fx").forGetter(Stagger::stunFx)
        ).apply(instance, Stagger::new));
    }

    /**
     * A sombra solta como parceira do dono (R4 da reforma do Campeão Caído). Ela não alterna a vez com ele: os dois
     * podem estar em golpe ao mesmo tempo, mas os PERIGOS (impactos, cortes de linha, pouso) de um nunca caem a menos
     * de "gap_ticks" dos do outro (a regra de justiça: nunca dois golpes inevitáveis sobrepostos).
     * <ul>
     * <li>cut_*: enquanto ele arma ou golpeia, ela corta a rota de fuga: fica "cut_distance" blocos atrás do jogador,
     *     do lado oposto ao dono, adiantada "cut_lead" segundos pelo passo do jogador, a "cut_height" do chão.</li>
     * <li>orbit_*: fora disso, rodeia o jogador do lado oposto ao dono (o jogador fica entre os dois).</li>
     * <li>duos: golpes em dupla ({@link Duo}): ele avisa, ela fecha o lado.</li>
     * <li>quiet: golpes do dono em que ela se afasta e não ataca (o Iai).</li>
     * <li>after_pull: quando a garra dela puxa o jogador até ele, ele emenda o primeiro destes que alcança.</li>
     * <li>repel / repel_range: quem chega a menos de "repel_range" dela leva este golpe (o grito que empurra de volta
     *     para ele), se a regra de justiça deixar.</li>
     * </ul>
     */
    public record Partner(int gapTicks, float cutDistance, float cutHeight, float cutLead, float orbitRadius,
                          float orbitHeight, List<Duo> duos, List<String> quiet, List<String> afterPull,
                          Optional<String> repel, float repelRange, boolean press) {
        public static final Codec<Partner> CODEC = RecordCodecBuilder.create(instance -> instance.group(
                Codec.intRange(0, 100).optionalFieldOf("gap_ticks", 8).forGetter(Partner::gapTicks),
                Codec.floatRange(0.5F, 16F).optionalFieldOf("cut_distance", 3F).forGetter(Partner::cutDistance),
                Codec.floatRange(0F, 8F).optionalFieldOf("cut_height", 0.6F).forGetter(Partner::cutHeight),
                Codec.floatRange(0F, 3F).optionalFieldOf("cut_lead", 0.5F).forGetter(Partner::cutLead),
                Codec.floatRange(1F, 16F).optionalFieldOf("orbit_radius", 4.5F).forGetter(Partner::orbitRadius),
                Codec.floatRange(0F, 8F).optionalFieldOf("orbit_height", 1F).forGetter(Partner::orbitHeight),
                Duo.CODEC.listOf().optionalFieldOf("duos", List.of()).forGetter(Partner::duos),
                Codec.STRING.listOf().optionalFieldOf("quiet", List.of()).forGetter(Partner::quiet),
                Codec.STRING.listOf().optionalFieldOf("after_pull", List.of()).forGetter(Partner::afterPull),
                Codec.STRING.optionalFieldOf("repel").forGetter(Partner::repel),
                Codec.floatRange(0F, 8F).optionalFieldOf("repel_range", 2.5F).forGetter(Partner::repelRange),
                // ataca também enquanto o dono golpeia (a regra de justiça separa os perigos); senão só corta a rota
                Codec.BOOL.optionalFieldOf("press", false).forGetter(Partner::press)
        ).apply(instance, Partner::new));

        /** A dupla que responde ao golpe {@code ownerAnim} do dono, ou null. */
        public Duo duoFor(String ownerAnim) {
            for (Duo d : duos) {
                if (d.owner().equals(ownerAnim)) {
                    return d;
                }
            }
            return null;
        }
    }

    /**
     * Golpe em dupla: quando o dono começa "owner", ela responde com "answer" de modo que o primeiro perigo dela caia
     * "after" ticks depois do último perigo dele (tem de ser pelo menos o "gap_ticks"). Ele avisa (a linha, a armação),
     * ela fecha o lado para onde o jogador fugiu; a saída é o outro lado, ou parar depois da primeira esquiva.
     */
    public record Duo(String owner, String answer, int after) {
        public static final Codec<Duo> CODEC = RecordCodecBuilder.create(instance -> instance.group(
                Codec.STRING.fieldOf("owner").forGetter(Duo::owner),
                Codec.STRING.fieldOf("answer").forGetter(Duo::answer),
                Codec.intRange(0, 100).optionalFieldOf("after", 10).forGetter(Duo::after)
        ).apply(instance, Duo::new));
    }

    /**
     * Invocação na troca de fase: "count" mobs "mob" em volta, a "radius" blocos, "delay_ticks" depois do fim da troca. Com
     * "every_ticks" > 0 eles voltam de tempos em tempos até a fase acabar, "again" de cada vez (sem o campo, "count").
     */
    public record Summon(String mob, int count, float radius, int delayTicks, int everyTicks, int again) {
        public static final Codec<Summon> CODEC = RecordCodecBuilder.create(instance -> instance.group(
                Codec.STRING.fieldOf("mob").forGetter(Summon::mob),
                Codec.intRange(1, 16).optionalFieldOf("count", 4).forGetter(Summon::count),
                Codec.floatRange(1F, 32F).optionalFieldOf("radius", 6F).forGetter(Summon::radius),
                Codec.intRange(0, 400).optionalFieldOf("delay_ticks", 0).forGetter(Summon::delayTicks),
                Codec.intRange(0, 12000).optionalFieldOf("every_ticks", 0).forGetter(Summon::everyTicks),
                Codec.intRange(0, 16).optionalFieldOf("again", 0).forGetter(Summon::again)
        ).apply(instance, Summon::new));

        /** Quantos vêm nesta vez. */
        public int howMany(boolean first) {
            return first || again <= 0 ? count : again;
        }
    }

    /**
     * Guarda (duelista): entre um golpe e outro, perto do alvo ("range"), com chance "chance" por segundo e fora da
     * recarga, entra na guarda ("anim", em laço) por até "max_ticks". Golpe comum de jogador pela frente é aparado
     * (sem dano) e ele responde com o golpe "riposte" (um ataque da lista, fora do sorteio) "riposte_delay" ticks
     * depois. Skill (qualquer dano que não seja o ataque comum do jogador) ou crítico (golpe pulando) QUEBRAM a
     * guarda: "broken_anim" por "broken_ticks", sem agir, levando "broken_damage_mul" × o dano. "break_damage": a skill
     * só quebra se doer pelo menos isto; a mais fraca é aparada como o golpe comum (0 = qualquer skill quebra). O dano
     * que pinga (sangramento, queimadura) não é golpe: passa, sem quebrar nem pedir resposta.
     */
    public record Guard(String anim, String riposte, String brokenAnim, int maxTicks, int cooldownTicks, float chance,
                        float range, int brokenTicks, float brokenDamageMul, int riposteDelay,
                        Optional<SoundSpec> enterSound, Optional<SoundSpec> parrySound, Optional<SoundSpec> breakSound,
                                List<Burst> parryParticles, Optional<FxCue> parryFx, float breakDamage) {
        public static final Codec<Guard> CODEC = RecordCodecBuilder.create(instance -> instance.group(
                Codec.STRING.optionalFieldOf("anim", "guard").forGetter(Guard::anim),
                Codec.STRING.optionalFieldOf("riposte", "riposte").forGetter(Guard::riposte),
                Codec.STRING.optionalFieldOf("broken_anim", "guard_broken").forGetter(Guard::brokenAnim),
                Codec.intRange(1, 400).optionalFieldOf("max_ticks", 40).forGetter(Guard::maxTicks),
                Codec.intRange(0, 4000).optionalFieldOf("cooldown_ticks", 200).forGetter(Guard::cooldownTicks),
                Codec.floatRange(0F, 1F).optionalFieldOf("chance", 0.35F).forGetter(Guard::chance),
                Codec.floatRange(0F, 32F).optionalFieldOf("range", 4F).forGetter(Guard::range),
                Codec.intRange(1, 400).optionalFieldOf("broken_ticks", 24).forGetter(Guard::brokenTicks),
                Codec.floatRange(1F, 5F).optionalFieldOf("broken_damage_mul", 1.25F).forGetter(Guard::brokenDamageMul),
                Codec.intRange(0, 40).optionalFieldOf("riposte_delay", 5).forGetter(Guard::riposteDelay),
                SoundSpec.CODEC.optionalFieldOf("enter_sound").forGetter(Guard::enterSound),
                SoundSpec.CODEC.optionalFieldOf("parry_sound").forGetter(Guard::parrySound),
                SoundSpec.CODEC.optionalFieldOf("break_sound").forGetter(Guard::breakSound),
                Burst.CODEC.listOf().optionalFieldOf("parry_particles", List.of()).forGetter(Guard::parryParticles),
                // R5: o lampejo do aparo (um efeito como os da linha do tempo, sem tick: em geral preso ao osso da
                // lâmina); com ele, as partículas não saem
                FxCue.CODEC.optionalFieldOf("parry_fx").forGetter(Guard::parryFx),
                Codec.floatRange(0F, 100000F).optionalFieldOf("break_damage", 0F).forGetter(Guard::breakDamage)
        ).apply(instance, Guard::new));
    }

    public record Translucent(String bonePrefix, float alpha) {
        public static final Codec<Translucent> CODEC = RecordCodecBuilder.create(instance -> instance.group(
                Codec.STRING.fieldOf("bone_prefix").forGetter(Translucent::bonePrefix),
                Codec.floatRange(0.05F, 1F).optionalFieldOf("alpha", 0.55F).forGetter(Translucent::alpha)
        ).apply(instance, Translucent::new));

        public String encode() {
            return bonePrefix + "|" + alpha;
        }
    }

    /**
     * Duelista: fora do golpe, mantém de "min_distance" a "max_distance" blocos do alvo andando de lado ("strafe_left",
     * "strafe_right", a "strafe_speed" da velocidade), trocando de lado a cada "strafe_ticks_min".."max". Quando a
     * recarga acaba, escolhe o golpe e fecha a distância até ele alcançar. Se apanha "backstep_after_hits" vezes em
     * "backstep_window_ticks", salta para trás ("backstep_anim", empurrão "backstep_push"), com recarga própria.
     * O rodeio anda por pontos de navegação em volta do alvo sem deixar de encará-lo (a marcha de lado vem da
     * velocidade real, "gaits" com "dir"); "step_height" é o degrau que ele sobe andando, sem pulo. Preso 1 s, troca de
     * lado; preso de novo, pula ("hop_anim", "hop_ticks"). Com "root_motion" na animação do salto para trás, é ela que
     * leva o corpo (sem o empurrão).
     */
    public record Duel(float minDistance, float maxDistance, float strafeSpeed, int strafeTicksMin, int strafeTicksMax,
                       String strafeLeft, String strafeRight, String backstepAnim, int backstepTicks,
                       float backstepPush, int backstepAfterHits, int backstepWindowTicks, int backstepCooldownTicks,
                       float stepHeight, String hopAnim, int hopTicks) {
        public static final Codec<Duel> CODEC = RecordCodecBuilder.create(instance -> instance.group(
                Codec.floatRange(0F, 32F).optionalFieldOf("min_distance", 3F).forGetter(Duel::minDistance),
                Codec.floatRange(0F, 32F).optionalFieldOf("max_distance", 5F).forGetter(Duel::maxDistance),
                Codec.floatRange(0.05F, 3F).optionalFieldOf("strafe_speed", 0.75F).forGetter(Duel::strafeSpeed),
                Codec.intRange(1, 400).optionalFieldOf("strafe_ticks_min", 25).forGetter(Duel::strafeTicksMin),
                Codec.intRange(1, 400).optionalFieldOf("strafe_ticks_max", 60).forGetter(Duel::strafeTicksMax),
                Codec.STRING.optionalFieldOf("strafe_left", "strafe_l").forGetter(Duel::strafeLeft),
                Codec.STRING.optionalFieldOf("strafe_right", "strafe_r").forGetter(Duel::strafeRight),
                Codec.STRING.optionalFieldOf("backstep_anim", "backstep").forGetter(Duel::backstepAnim),
                Codec.intRange(1, 100).optionalFieldOf("backstep_ticks", 10).forGetter(Duel::backstepTicks),
                Codec.floatRange(0F, 3F).optionalFieldOf("backstep_push", 0.7F).forGetter(Duel::backstepPush),
                Codec.intRange(1, 20).optionalFieldOf("backstep_after_hits", 2).forGetter(Duel::backstepAfterHits),
                Codec.intRange(1, 400).optionalFieldOf("backstep_window_ticks", 40).forGetter(Duel::backstepWindowTicks),
                Codec.intRange(0, 2000).optionalFieldOf("backstep_cooldown_ticks", 60)
                        .forGetter(Duel::backstepCooldownTicks),
                Codec.floatRange(0.5F, 2F).optionalFieldOf("step_height", 1F).forGetter(Duel::stepHeight),
                Codec.STRING.optionalFieldOf("hop_anim", "").forGetter(Duel::hopAnim),
                Codec.intRange(1, 100).optionalFieldOf("hop_ticks", 12).forGetter(Duel::hopTicks)
        ).apply(instance, Duel::new));
    }

    /**
     * Uma fase: os mesmos campos de {@link MobPhases} (limiar, transição, textura, golpes que entram e saem, estouro)
     * e mais: "idle_anim" (a guarda parada desta fase em diante), "damage_mul" (multiplica o dano dos golpes) e
     * "restore_attacks" (golpes aposentados numa fase anterior que voltam nesta). "shade_entity": a sombra se solta e
     * vira esse mob; com "shade_spawn" ela nasce no tick e no ponto em que a animação de troca a deixa (a mesma pose:
     * a troca não pula), senão no fim da troca, acima e atrás dele. "fx": a linha do tempo de efeitos V2 da troca, com os
     * ticks contados como os "hits" ({@link FxCue}; as âncoras são as mesmas, menos "line").
     */
    public record Phase(MobPhases base, Optional<String> idleAnim, float damageMul, List<String> restoreAttacks,
                        Optional<Summon> summon, Optional<String> shadeEntity, Optional<ShadeSpawn> shadeSpawn,
                        List<FxCue> fx) {
        public static final Codec<Phase> CODEC = RecordCodecBuilder.create(instance -> instance.group(
                MobPhases.MAP_CODEC.forGetter(Phase::base),
                Codec.STRING.optionalFieldOf("idle_anim").forGetter(Phase::idleAnim),
                Codec.floatRange(0.1F, 5F).optionalFieldOf("damage_mul", 1F).forGetter(Phase::damageMul),
                Codec.STRING.listOf().optionalFieldOf("restore_attacks", List.of()).forGetter(Phase::restoreAttacks),
                Summon.CODEC.optionalFieldOf("summon").forGetter(Phase::summon),
                Codec.STRING.optionalFieldOf("shade_entity").forGetter(Phase::shadeEntity),
                ShadeSpawn.CODEC.optionalFieldOf("shade_spawn").forGetter(Phase::shadeSpawn),
                FxCue.CODEC.listOf().optionalFieldOf("fx", List.of()).forGetter(Phase::fx)
        ).apply(instance, Phase::new));
    }

    /**
     * Onde a sombra solta nasce: no "tick" da animação de troca (conta como os "hits": 2 ticks de transição do
     * controlador), deslocada "right", "up" e "back" blocos em relação a ele (escala 1 do modelo), olhando para onde
     * ele olha.
     */
    public record ShadeSpawn(int tick, float right, float up, float back) {
        public static final Codec<ShadeSpawn> CODEC = RecordCodecBuilder.create(instance -> instance.group(
                Codec.intRange(0, 2000).fieldOf("tick").forGetter(ShadeSpawn::tick),
                Codec.floatRange(-16F, 16F).optionalFieldOf("right", 0F).forGetter(ShadeSpawn::right),
                Codec.floatRange(-16F, 16F).optionalFieldOf("up", 0F).forGetter(ShadeSpawn::up),
                Codec.floatRange(-16F, 16F).optionalFieldOf("back", 0F).forGetter(ShadeSpawn::back)
        ).apply(instance, ShadeSpawn::new));
    }

    /**
     * Extras de um golpe. "dash" (um) ou "dashes" (vários, em ordem) são passos-relâmpago ({@link Dash});
     * "line_hits" ferem ao longo da linha que um passo deixou, num tick posterior (o corte atrasado);
     * "line_marker" desenha a linha no chão antes (telegrafia); "sounds" tocam nos ticks deles. "echo": impactos da
     * sombra que miram por conta própria ({@link Echo}); "pull": os impactos do golpe puxam ou empurram ({@link Pull});
     * "fx": a linha do tempo de efeitos V2 do golpe ({@link FxCue}, R5).
     */
    public record Move(Optional<Dash> dash, List<Dash> dashes, List<LineHit> lineHits, Optional<LineMarker> lineMarker,
                       List<TimedSound> sounds, List<Wave> projectiles, List<Wave> fissures, List<Scar> scars,
                       Optional<Leap> leap, Optional<Pillar> pillar, Optional<Iai> iai, Optional<HitEffect> hitEffect,
                       Optional<Echo> echo, Optional<Pull> pull, List<FxCue> fx) {
        public static final Codec<Move> CODEC = RecordCodecBuilder.create(instance -> instance.group(
                Dash.CODEC.optionalFieldOf("dash").forGetter(Move::dash),
                Dash.CODEC.listOf().optionalFieldOf("dashes", List.of()).forGetter(Move::dashes),
                LineHit.CODEC.listOf().optionalFieldOf("line_hits", List.of()).forGetter(Move::lineHits),
                LineMarker.CODEC.optionalFieldOf("line_marker").forGetter(Move::lineMarker),
                TimedSound.CODEC.listOf().optionalFieldOf("sounds", List.of()).forGetter(Move::sounds),
                Wave.CODEC.listOf().optionalFieldOf("projectiles", List.of()).forGetter(Move::projectiles),
                Wave.CODEC.listOf().optionalFieldOf("fissures", List.of()).forGetter(Move::fissures),
                Scar.CODEC.listOf().optionalFieldOf("scars", List.of()).forGetter(Move::scars),
                Leap.CODEC.optionalFieldOf("leap").forGetter(Move::leap),
                Pillar.CODEC.optionalFieldOf("pillar").forGetter(Move::pillar),
                Iai.CODEC.optionalFieldOf("iai").forGetter(Move::iai),
                HitEffect.CODEC.optionalFieldOf("hit_effect").forGetter(Move::hitEffect),
                Echo.CODEC.optionalFieldOf("echo").forGetter(Move::echo),
                Pull.CODEC.optionalFieldOf("pull").forGetter(Move::pull),
                FxCue.CODEC.listOf().optionalFieldOf("fx", List.of()).forGetter(Move::fx)
        ).apply(instance, Move::new));

        /** "dash" e "dashes" juntos, na ordem. */
        public List<Dash> allDashes() {
            List<Dash> out = new ArrayList<>();
            dash.ifPresent(out::add);
            out.addAll(dashes);
            return out;
        }
    }

    /**
     * Um efeito V2 na linha do tempo do golpe (R5 da reforma do Campeão Caído): em "tick", toca o efeito "id"
     * ({@code assets/<ns>/fx/<id>.json}; "{phase}" no id vira o número da fase do chefe, 1, 2, 3: a cor por fase).
     * <ul>
     * <li>"anchor": onde nasce. "mob" (os pés dele), "bone" (o osso "bone" do modelo, no cliente, seguido quadro a
     *     quadro: rastro da espada, brilho do olho), "target" (os pés do alvo), "aim" (onde o alvo vai estar no
     *     primeiro impacto, a mira adiantada), "line" (ao longo da linha do passo "dash": um efeito a cada "spacing"
     *     blocos), "landing" (o ponto de queda travado do salto).</li>
     * <li>"offset": em "bone", pixels no espaço do osso; nos outros, blocos [frente, cima, direita] pela frente do
     *     efeito.</li>
     * <li>"dir": a frente do efeito. "facing" (para onde ele olha), "target" (dele para o alvo), "line" (o sentido do
     *     passo).</li>
     * <li>"follow": o efeito acompanha quem o segura (o mob em "mob" e "bone", o alvo em "target"); padrão: só em
     *     "bone". "cancel": se o golpe é largado antes do fim (finta, atordoado, troca de fase), o efeito preso para na
     *     hora. "radius": 0 = o raio de projeto do efeito.</li>
     * <li>"tether" (só com "anchor": "bone"): as malhas {@code tether} do efeito vão do osso até o peito do alvo.</li>
     * </ul>
     */
    public record FxCue(int tick, String id, String anchor, String bone, List<Float> offset, String dir, float radius,
                        Optional<Boolean> follow, boolean cancel, int dash, float spacing, boolean tether) {
        public static final List<String> ANCHORS = List.of("mob", "bone", "target", "aim", "line", "landing");
        public static final List<String> DIRS = List.of("facing", "target", "line");

        public static final Codec<FxCue> CODEC = RecordCodecBuilder.<FxCue>create(instance -> instance.group(
                Codec.intRange(0, 400).optionalFieldOf("tick", 0).forGetter(FxCue::tick),
                Codec.STRING.fieldOf("id").forGetter(FxCue::id),
                Codec.STRING.optionalFieldOf("anchor", "mob").forGetter(FxCue::anchor),
                Codec.STRING.optionalFieldOf("bone", "").forGetter(FxCue::bone),
                Codec.FLOAT.listOf().optionalFieldOf("offset", List.of()).forGetter(FxCue::offset),
                Codec.STRING.optionalFieldOf("dir", "facing").forGetter(FxCue::dir),
                Codec.floatRange(0F, 64F).optionalFieldOf("radius", 0F).forGetter(FxCue::radius),
                Codec.BOOL.optionalFieldOf("follow").forGetter(FxCue::follow),
                Codec.BOOL.optionalFieldOf("cancel", true).forGetter(FxCue::cancel),
                Codec.intRange(0, 8).optionalFieldOf("dash", 0).forGetter(FxCue::dash),
                Codec.floatRange(0.25F, 8F).optionalFieldOf("spacing", 1F).forGetter(FxCue::spacing),
                Codec.BOOL.optionalFieldOf("tether", false).forGetter(FxCue::tether)
        ).apply(instance, FxCue::new)).validate(FxCue::validate);

        private com.mojang.serialization.DataResult<FxCue> validate() {
            if (!ANCHORS.contains(anchor)) {
                return com.mojang.serialization.DataResult.error(() -> "fx '" + id + "': anchor '" + anchor
                        + "' desconhecida (" + String.join(", ", ANCHORS) + ")");
            }
            if (!DIRS.contains(dir)) {
                return com.mojang.serialization.DataResult.error(() -> "fx '" + id + "': dir '" + dir
                        + "' desconhecida (" + String.join(", ", DIRS) + ")");
            }
            if (anchor.equals("bone") && bone.isEmpty()) {
                return com.mojang.serialization.DataResult.error(() -> "fx '" + id + "': anchor bone sem \"bone\"");
            }
            if (tether && !anchor.equals("bone")) {
                return com.mojang.serialization.DataResult.error(() -> "fx '" + id + "': tether só com anchor bone");
            }
            if (!offset.isEmpty() && offset.size() != 3) {
                return com.mojang.serialization.DataResult.error(() -> "fx '" + id + "': offset precisa de 3 números");
            }
            if (net.minecraft.resources.ResourceLocation.tryParse(id.replace("{phase}", "1").contains(":")
                    ? id.replace("{phase}", "1") : "oldstories:" + id.replace("{phase}", "1")) == null) {
                return com.mojang.serialization.DataResult.error(() -> "fx: id inválido '" + id + "'");
            }
            return com.mojang.serialization.DataResult.success(this);
        }

        /** O efeito segue quem o segura? Padrão: só preso a osso. */
        public boolean follows() {
            return follow.orElse(anchor.equals("bone"));
        }

        /** O id para a fase {@code phase} (1, 2, 3...), com o namespace do mod se não tiver um. */
        public net.minecraft.resources.ResourceLocation idFor(int phase) {
            String s = id.replace("{phase}", Integer.toString(Math.max(1, phase)));
            return net.minecraft.resources.ResourceLocation.parse(s.contains(":") ? s : "oldstories:" + s);
        }

        /** O deslocamento (vazio = zero). */
        public net.minecraft.world.phys.Vec3 offsetVec() {
            return offset.size() == 3 ? new net.minecraft.world.phys.Vec3(offset.get(0), offset.get(1), offset.get(2))
                    : net.minecraft.world.phys.Vec3.ZERO;
        }
    }

    /**
     * O Eco da fase 2 com mira própria (R4). "hits" são os impactos da sombra (índices de "hits" do golpe, a partir de
     * 1) e "from" os do homem que cada um repete, na mesma ordem. No impacto do homem a sombra trava a mira onde o
     * alvo vai estar quando o dela cair (pelo passo dele, vezes "lead"): quem esquiva o homem e segue para o mesmo lado
     * leva o dela; quem para ou volta, escapa. O impacto dela mede o arco a partir da direção travada, não da frente do
     * homem. "marker": partícula no ponto travado até o impacto (telegrafia provisória); "marker_fx": efeito V2 tocado
     * uma vez no ponto, quando a mira trava (R5; com ele, a partícula não sai).
     */
    public record Echo(List<Integer> hits, List<Integer> from, float lead, Optional<ParticleOptions> marker,
                       Optional<String> markerFx) {
        public static final Codec<Echo> CODEC = RecordCodecBuilder.create(instance -> instance.group(
                Codec.intRange(1, 32).listOf().fieldOf("hits").forGetter(Echo::hits),
                Codec.intRange(1, 32).listOf().fieldOf("from").forGetter(Echo::from),
                Codec.floatRange(0F, 1.5F).optionalFieldOf("lead", 1F).forGetter(Echo::lead),
                ParticleTypes.CODEC.optionalFieldOf("marker").forGetter(Echo::marker),
                Codec.STRING.optionalFieldOf("marker_fx").forGetter(Echo::markerFx)
        ).apply(instance, Echo::new));
    }

    /**
     * Puxão (ou empurrão) dos impactos do golpe, no lugar do "knockback". "toward": "owner" (para o dono: a garra da
     * sombra que traz o jogador até o homem) ou "self" (para o próprio mob). "strength" > 0 puxa, com a força que leva
     * o alvo até "stop" blocos da âncora (no máximo "strength" blocos/tick); < 0 empurra para longe dela, com essa
     * força. "up": quanto ergue (tira do chão, para o atrito não comer o puxão).
     */
    public record Pull(String toward, float strength, float up, float stop) {
        public static final Codec<Pull> CODEC = RecordCodecBuilder.create(instance -> instance.group(
                Codec.STRING.optionalFieldOf("toward", "self").forGetter(Pull::toward),
                Codec.floatRange(-3F, 3F).optionalFieldOf("strength", 1F).forGetter(Pull::strength),
                Codec.floatRange(0F, 2F).optionalFieldOf("up", 0.3F).forGetter(Pull::up),
                Codec.floatRange(0F, 8F).optionalFieldOf("stop", 2F).forGetter(Pull::stop)
        ).apply(instance, Pull::new));
    }

    /**
     * Passo-relâmpago: em "lock_tick" o destino trava (através do alvo, "overshoot" blocos além dele, no máximo
     * "distance" blocos de onde o mob está); de "start_tick" a "end_tick" o mob vai em linha reta até lá (para antes
     * de parede). "cross": o segundo passo de uma cruz (só muda a telemetria; a mira é a mesma).
     */
    public record Dash(int lockTick, int startTick, int endTick, float distance, float overshoot, boolean cross, Optional<String> airFx) {
        public static final Codec<Dash> CODEC = RecordCodecBuilder.create(instance -> instance.group(
                Codec.intRange(0, 400).fieldOf("lock_tick").forGetter(Dash::lockTick),
                Codec.intRange(0, 400).fieldOf("start_tick").forGetter(Dash::startTick),
                Codec.intRange(1, 400).fieldOf("end_tick").forGetter(Dash::endTick),
                Codec.floatRange(0.5F, 32F).optionalFieldOf("distance", 9F).forGetter(Dash::distance),
                Codec.floatRange(0F, 8F).optionalFieldOf("overshoot", 2F).forGetter(Dash::overshoot),
                Codec.BOOL.optionalFieldOf("cross", false).forGetter(Dash::cross),
                Codec.STRING.optionalFieldOf("air_fx").forGetter(Dash::airFx)
        ).apply(instance, Dash::new));
    }

    /**
     * Dano ao longo da linha do passo "dash" (índice), em "tick": todo jogador a até "width"/2 da linha (mais a
     * metade da largura dele) leva "damage" × o dano do mob e um empurrão para fora da linha. "fx": efeito V2 de um
     * trecho, tocado a cada "fx_spacing" blocos da linha, um "fx_delay" ticks depois do outro (o corte que corre pela
     * linha); com ele, as "particles" não saem. "air_fx": efeito V2 da linha INTEIRA, um só, da ponta de onde ele saiu até onde
     * parou (a malha com "tether" vai de uma à outra): o rasgo no ar.
     */
    public record LineHit(int tick, int dash, float width, float damage, float knockback, Optional<SoundSpec> sound,
                          List<Burst> particles, Optional<String> fx, float fxSpacing, float fxDelay, Optional<String> airFx) {
        public static final Codec<LineHit> CODEC = RecordCodecBuilder.create(instance -> instance.group(
                Codec.intRange(0, 400).fieldOf("tick").forGetter(LineHit::tick),
                Codec.intRange(0, 8).optionalFieldOf("dash", 0).forGetter(LineHit::dash),
                Codec.floatRange(0.1F, 8F).optionalFieldOf("width", 0.8F).forGetter(LineHit::width),
                Codec.floatRange(0F, 10F).optionalFieldOf("damage", 1F).forGetter(LineHit::damage),
                Codec.floatRange(0F, 5F).optionalFieldOf("knockback", 0.3F).forGetter(LineHit::knockback),
                SoundSpec.CODEC.optionalFieldOf("sound").forGetter(LineHit::sound),
                Burst.CODEC.listOf().optionalFieldOf("particles", List.of()).forGetter(LineHit::particles),
                Codec.STRING.optionalFieldOf("fx").forGetter(LineHit::fx),
                Codec.floatRange(0.25F, 8F).optionalFieldOf("fx_spacing", 1F).forGetter(LineHit::fxSpacing),
                Codec.floatRange(0F, 10F).optionalFieldOf("fx_delay", 0F).forGetter(LineHit::fxDelay),
                Codec.STRING.optionalFieldOf("air_fx").forGetter(LineHit::airFx)
        ).apply(instance, LineHit::new));
    }

    /**
     * A linha no chão, de "from_tick" a "to_tick": partículas a cada "spacing" blocos, renovadas a cada "every_ticks".
     * Antes do "lock_tick" do passo a linha segue o alvo; depois fica onde travou. Com vários passos, desenha todos os
     * que já travaram. "fx" (R5): efeito V2 de um trecho, tocado uma vez por trecho ("fx_spacing" blocos) quando a
     * linha do passo trava; com ele, a "particle" (agora opcional) só desenha a linha que ainda segue o alvo.
     * "fx_ticks": a duração de projeto do risco; o efeito começa "adiantado" para o fim dele cair no tick do corte daquele
     * passo (o primeiro "line_hits" dele), qualquer que seja a espera. 0 = começa do início.
     */
    public record LineMarker(int fromTick, int toTick, Optional<ParticleOptions> particle, float spacing,
                             int everyTicks, Optional<String> fx, float fxSpacing, int fxTicks) {
        public static final Codec<LineMarker> CODEC = RecordCodecBuilder.create(instance -> instance.group(
                Codec.intRange(0, 400).fieldOf("from_tick").forGetter(LineMarker::fromTick),
                Codec.intRange(0, 400).fieldOf("to_tick").forGetter(LineMarker::toTick),
                ParticleTypes.CODEC.optionalFieldOf("particle").forGetter(LineMarker::particle),
                Codec.floatRange(0.1F, 4F).optionalFieldOf("spacing", 0.5F).forGetter(LineMarker::spacing),
                Codec.intRange(1, 40).optionalFieldOf("every_ticks", 2).forGetter(LineMarker::everyTicks),
                Codec.STRING.optionalFieldOf("fx").forGetter(LineMarker::fx),
                Codec.floatRange(0.25F, 8F).optionalFieldOf("fx_spacing", 1F).forGetter(LineMarker::fxSpacing),
                Codec.intRange(0, 400).optionalFieldOf("fx_ticks", 0).forGetter(LineMarker::fxTicks)
        ).apply(instance, LineMarker::new));
    }

    /** Id de efeito V2 de um campo do JSON: sem namespace, é do mod. */
    public static net.minecraft.resources.ResourceLocation fxId(String id) {
        return net.minecraft.resources.ResourceLocation.parse(id.contains(":") ? id : "oldstories:" + id);
    }

    /** Idem, com "{phase}" trocado pelo número da fase do chefe (1, 2, 3): a cor por fase (R5). */
    public static net.minecraft.resources.ResourceLocation fxId(String id, int phase) {
        return fxId(id.replace("{phase}", Integer.toString(Math.max(1, phase))));
    }

    /** Um som num tick do golpe: {@code {"tick": 12, "sound": "...", "volume": 1, "pitch": 1}}. */
    public record TimedSound(int tick, SoundSpec sound) {
        public static final Codec<TimedSound> CODEC = RecordCodecBuilder.create(instance -> instance.group(
                Codec.intRange(0, 400).fieldOf("tick").forGetter(TimedSound::tick),
                SoundSpec.MAP_CODEC.forGetter(TimedSound::sound)
        ).apply(instance, TimedSound::new));
    }

    /**
     * Uma onda que viaja em linha reta a partir do mob: as meias-luas de vento ("projectiles", na altura do peito) e as
     * fendas ("fissures", rentes ao chão). Em "tick" saem "count" delas, abertas em leque de "spread_deg" graus (e
     * giradas "offset_deg" da frente), a "speed" blocos/s até "range" blocos; cada uma acerta cada jogador uma vez
     * ("damage" × o dano do mob) numa faixa de "width" blocos. "particles": o rastro a cada tick (sem nada, um padrão).
     * "fx" (R5): o visual V2 da onda, preso a uma zona que anda com ela (no lugar das partículas); "end_fx": o efeito
     * de quando ela acaba (parede ou alcance); "launch_fx": efeito pontual na saída de cada onda, virado para ela (o chão
     * de verdade subindo da fenda é calculado na saída: preso à zona, seria arrastado).
     */
    public record Wave(int tick, int count, float spreadDeg, float offsetDeg, float speed, float range, float width,
                       float damage, float knockback, Optional<SoundSpec> sound, List<Burst> particles,
                       Optional<String> fx, Optional<String> endFx, Optional<String> launchFx) {
        public static final Codec<Wave> CODEC = RecordCodecBuilder.create(instance -> instance.group(
                Codec.intRange(0, 400).fieldOf("tick").forGetter(Wave::tick),
                Codec.intRange(1, 16).optionalFieldOf("count", 1).forGetter(Wave::count),
                Codec.floatRange(0F, 360F).optionalFieldOf("spread_deg", 0F).forGetter(Wave::spreadDeg),
                Codec.floatRange(-180F, 180F).optionalFieldOf("offset_deg", 0F).forGetter(Wave::offsetDeg),
                Codec.floatRange(0.5F, 60F).optionalFieldOf("speed", 12F).forGetter(Wave::speed),
                Codec.floatRange(0.5F, 48F).optionalFieldOf("range", 14F).forGetter(Wave::range),
                Codec.floatRange(0.1F, 8F).optionalFieldOf("width", 1.2F).forGetter(Wave::width),
                Codec.floatRange(0F, 10F).optionalFieldOf("damage", 0.5F).forGetter(Wave::damage),
                Codec.floatRange(0F, 5F).optionalFieldOf("knockback", 0.2F).forGetter(Wave::knockback),
                SoundSpec.CODEC.optionalFieldOf("sound").forGetter(Wave::sound),
                Burst.CODEC.listOf().optionalFieldOf("particles", List.of()).forGetter(Wave::particles),
                Codec.STRING.optionalFieldOf("fx").forGetter(Wave::fx),
                Codec.STRING.optionalFieldOf("end_fx").forGetter(Wave::endFx),
                Codec.STRING.optionalFieldOf("launch_fx").forGetter(Wave::launchFx)
        ).apply(instance, Wave::new));
    }

    /**
     * Cicatrizes no ar: em "tick", "count" riscos parados à frente do mob (a "radius" blocos, abertos em
     * "spread_deg", a "height" do chão) que explodem "delay_ticks" depois (raio "blast_radius", "damage"). "fx" (R5):
     * o risco suspenso, preso a uma zona parada até explodir; "blast_fx": o estilhaço. Com eles, as partículas e o som
     * vanilla não saem.
     */
    public record Scar(int tick, int count, float radius, float spreadDeg, float height, int delayTicks,
                       float blastRadius, float damage, Optional<String> fx, Optional<String> blastFx) {
        public static final Codec<Scar> CODEC = RecordCodecBuilder.create(instance -> instance.group(
                Codec.intRange(0, 400).fieldOf("tick").forGetter(Scar::tick),
                Codec.intRange(1, 8).optionalFieldOf("count", 3).forGetter(Scar::count),
                Codec.floatRange(0F, 16F).optionalFieldOf("radius", 2.5F).forGetter(Scar::radius),
                Codec.floatRange(0F, 360F).optionalFieldOf("spread_deg", 80F).forGetter(Scar::spreadDeg),
                Codec.floatRange(0F, 4F).optionalFieldOf("height", 1.2F).forGetter(Scar::height),
                Codec.intRange(1, 200).optionalFieldOf("delay_ticks", 20).forGetter(Scar::delayTicks),
                Codec.floatRange(0.2F, 8F).optionalFieldOf("blast_radius", 1.5F).forGetter(Scar::blastRadius),
                Codec.floatRange(0F, 10F).optionalFieldOf("damage", 0.6F).forGetter(Scar::damage),
                Codec.STRING.optionalFieldOf("fx").forGetter(Scar::fx),
                Codec.STRING.optionalFieldOf("blast_fx").forGetter(Scar::blastFx)
        ).apply(instance, Scar::new));
    }

    /**
     * Salto em arco até o alvo: em "lock_tick" o ponto de queda trava (um bloco antes do alvo); de "start_tick" a
     * "land_tick" o mob voa em parábola até lá, "height" blocos acima do mais alto dos dois pontos. "land_fx": efeito
     * V2 no ponto de queda (o chão levantando). Os "hits" do ataque no land_tick fazem o dano.
     */
    public record Leap(int lockTick, int startTick, int landTick, float height, Optional<String> landFx) {
        public static final Codec<Leap> CODEC = RecordCodecBuilder.create(instance -> instance.group(
                Codec.intRange(0, 400).fieldOf("lock_tick").forGetter(Leap::lockTick),
                Codec.intRange(0, 400).fieldOf("start_tick").forGetter(Leap::startTick),
                Codec.intRange(1, 400).fieldOf("land_tick").forGetter(Leap::landTick),
                Codec.floatRange(0F, 16F).optionalFieldOf("height", 3F).forGetter(Leap::height),
                Codec.STRING.optionalFieldOf("land_fx").forGetter(Leap::landFx)
        ).apply(instance, Leap::new));
    }

    /**
     * Golpe que usa pilar: antes de começar, o mob procura colunas finas de "min_height" blocos ou mais a até
     * "search_radius" blocos e corre até uma. "leap": sobe nela com saltos ("hop_anim", "hop_ticks" cada) e pula de
     * pilar em pilar até "max_hops" vezes antes de mergulhar; "ricochet": encosta de costas no pilar, do lado do alvo,
     * e dispara de lá. Sem pilar, o golpe sai do chão como está.
     */
    public record Pillar(String mode, float searchRadius, int minHeight, int maxHops, int hopTicks, String hopAnim,
                         Optional<SoundSpec> hopSound) {
        public static final Codec<Pillar> CODEC = RecordCodecBuilder.create(instance -> instance.group(
                Codec.STRING.optionalFieldOf("mode", "leap").forGetter(Pillar::mode),
                Codec.floatRange(1F, 32F).optionalFieldOf("search_radius", 10F).forGetter(Pillar::searchRadius),
                Codec.intRange(2, 16).optionalFieldOf("min_height", 3).forGetter(Pillar::minHeight),
                Codec.intRange(0, 6).optionalFieldOf("max_hops", 2).forGetter(Pillar::maxHops),
                Codec.intRange(4, 60).optionalFieldOf("hop_ticks", 12).forGetter(Pillar::hopTicks),
                Codec.STRING.optionalFieldOf("hop_anim", "pillar_hop").forGetter(Pillar::hopAnim),
                SoundSpec.CODEC.optionalFieldOf("hop_sound").forGetter(Pillar::hopSound)
        ).apply(instance, Pillar::new));
    }

    /**
     * Golpe de arena inevitável (o Iai): os "hits" do ataque não pegam quem está a até "safe_radius" blocos do mob;
     * de "silence_from_tick" a "silence_to_tick" a trilha some (cliente); "uninterruptible": não leva empurrão.
     */
    public record Iai(float safeRadius, int silenceFromTick, int silenceToTick, boolean uninterruptible) {
        public static final Codec<Iai> CODEC = RecordCodecBuilder.create(instance -> instance.group(
                Codec.floatRange(0F, 16F).optionalFieldOf("safe_radius", 2F).forGetter(Iai::safeRadius),
                Codec.intRange(0, 400).optionalFieldOf("silence_from_tick", 0).forGetter(Iai::silenceFromTick),
                Codec.intRange(0, 400).optionalFieldOf("silence_to_tick", 0).forGetter(Iai::silenceToTick),
                Codec.BOOL.optionalFieldOf("uninterruptible", true).forGetter(Iai::uninterruptible)
        ).apply(instance, Iai::new));
    }

    /**
     * Efeito de status em quem o golpe acerta ("effect", "duration", "amplifier"); "repeat_ticks": não aplica de novo
     * no mesmo jogador antes disso (retornos decrescentes).
     */
    public record HitEffect(net.minecraft.resources.ResourceLocation effect, int duration, int amplifier,
                            int repeatTicks) {
        public static final Codec<HitEffect> CODEC = RecordCodecBuilder.create(instance -> instance.group(
                net.minecraft.resources.ResourceLocation.CODEC.fieldOf("effect").forGetter(HitEffect::effect),
                Codec.intRange(1, 72000).optionalFieldOf("duration", 100).forGetter(HitEffect::duration),
                Codec.intRange(0, 10).optionalFieldOf("amplifier", 0).forGetter(HitEffect::amplifier),
                Codec.intRange(0, 72000).optionalFieldOf("repeat_ticks", 300).forGetter(HitEffect::repeatTicks)
        ).apply(instance, HitEffect::new));
    }
}
