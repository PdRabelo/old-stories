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
 * </ul>
 * Campos que ainda não têm Java (projéteis, fendas, guarda, pilares, sombra solta, falas, trilha, fim
 * ajoelhado) ficam no JSON e são ignorados até existirem.
 */
public record BossKit(Optional<Translucent> translucent, Optional<Duel> duel, List<Phase> phases,
                      Map<String, Move> moves, Optional<Guard> guard, List<Line> lines, Optional<Music> music,
                      Optional<Defeat> defeat, Optional<Minion> minion, Optional<BossAi> ai) {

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
            BossAi.CODEC.optionalFieldOf("ai").forGetter(BossKit::ai)
    ).apply(instance, BossKit::new));

    /**
     * Uma fala flutuante (text_display acima do mob): no evento "event" ("wake", "phase2", "phase3", "first_parry",
     * "first_big_hit", "summon", "iai_first", "iai", "defeat"), depois de "delay_ticks", por "ticks". "voice":
     * "champion" (branco-osso, parado) ou "entity" (violeta, tremendo, com "sound"). "key": chave de lang. "once": só
     * na primeira vez. Várias falas do mesmo evento com "group" > 0 alternam (uma por vez).
     */
    public record Line(String event, int delayTicks, int ticks, String voice, String key, boolean once, int group,
                       Optional<SoundSpec> sound) {
        public static final Codec<Line> CODEC = RecordCodecBuilder.create(instance -> instance.group(
                Codec.STRING.fieldOf("event").forGetter(Line::event),
                Codec.intRange(0, 400).optionalFieldOf("delay_ticks", 0).forGetter(Line::delayTicks),
                Codec.intRange(10, 400).optionalFieldOf("ticks", 60).forGetter(Line::ticks),
                Codec.STRING.optionalFieldOf("voice", "champion").forGetter(Line::voice),
                Codec.STRING.fieldOf("key").forGetter(Line::key),
                Codec.BOOL.optionalFieldOf("once", true).forGetter(Line::once),
                Codec.intRange(0, 16).optionalFieldOf("group", 0).forGetter(Line::group),
                SoundSpec.CODEC.optionalFieldOf("sound").forGetter(Line::sound)
        ).apply(instance, Line::new));
    }

    /**
     * Trilha do chefe, no cliente: "tracks" = um laço por fase (a 1, a 2...), tocado sem atenuação para quem está a
     * até "range" blocos enquanto ele luta; a troca de fase faz a troca suave; durante o silêncio de um golpe (Iai) o
     * volume cai a zero. No fim (ajoelhado), toca "finale" uma vez.
     */
    public record Music(List<String> tracks, float range, Optional<String> finale) {
        public static final Codec<Music> CODEC = RecordCodecBuilder.create(instance -> instance.group(
                Codec.STRING.listOf().fieldOf("tracks").forGetter(Music::tracks),
                Codec.floatRange(4F, 128F).optionalFieldOf("range", 40F).forGetter(Music::range),
                Codec.STRING.optionalFieldOf("finale").forGetter(Music::finale)
        ).apply(instance, Music::new));

        public String encode() {
            return String.join(";", tracks) + "|" + range + "|" + finale.orElse("");
        }
    }

    /**
     * Não morre: quando a vida chegaria a zero, fica com 1, para de lutar e não leva mais dano; toca "anim" por
     * "anim_ticks" e depois "loop_anim" para sempre. Conta como vitória para quem lutou ("kill" das quests, para quem
     * estiver a até "credit_range" blocos). "fact" é o nome do fato para a quest da escolha.
     */
    public record Defeat(String anim, int animTicks, String loopAnim, String fact, float creditRange,
                         List<SoundSpec> sounds, List<Burst> particles) {
        public static final Codec<Defeat> CODEC = RecordCodecBuilder.create(instance -> instance.group(
                Codec.STRING.optionalFieldOf("anim", "kneel").forGetter(Defeat::anim),
                Codec.intRange(1, 400).optionalFieldOf("anim_ticks", 80).forGetter(Defeat::animTicks),
                Codec.STRING.optionalFieldOf("loop_anim", "defeated").forGetter(Defeat::loopAnim),
                Codec.STRING.optionalFieldOf("fact", "").forGetter(Defeat::fact),
                Codec.floatRange(1F, 128F).optionalFieldOf("credit_range", 40F).forGetter(Defeat::creditRange),
                SoundSpec.CODEC.listOf().optionalFieldOf("sounds", List.of()).forGetter(Defeat::sounds),
                Burst.CODEC.listOf().optionalFieldOf("particles", List.of()).forGetter(Defeat::particles)
        ).apply(instance, Defeat::new));
    }

    /**
     * Mob invocado por um chefe: some depois de "lifetime_ticks" (0 = nunca) ou de "max_attacks" golpes (0 = sem
     * limite), em cinza; "invulnerable" não leva dano (a sombra solta); "alternate": não ataca enquanto o dono ataca
     * (e o dono não ataca enquanto ele ataca). Some junto com o dono.
     */
    public record Minion(int lifetimeTicks, int maxAttacks, boolean invulnerable, boolean alternate,
                         List<Burst> vanishParticles, Optional<SoundSpec> vanishSound) {
        public static final Codec<Minion> CODEC = RecordCodecBuilder.create(instance -> instance.group(
                Codec.intRange(0, 72000).optionalFieldOf("lifetime_ticks", 0).forGetter(Minion::lifetimeTicks),
                Codec.intRange(0, 100).optionalFieldOf("max_attacks", 0).forGetter(Minion::maxAttacks),
                Codec.BOOL.optionalFieldOf("invulnerable", false).forGetter(Minion::invulnerable),
                Codec.BOOL.optionalFieldOf("alternate", false).forGetter(Minion::alternate),
                Burst.CODEC.listOf().optionalFieldOf("vanish_particles", List.of()).forGetter(Minion::vanishParticles),
                SoundSpec.CODEC.optionalFieldOf("vanish_sound").forGetter(Minion::vanishSound)
        ).apply(instance, Minion::new));
    }

    /** Invocação na troca de fase: "count" mobs "mob" em volta, a "radius" blocos, "delay_ticks" depois do fim da troca. */
    public record Summon(String mob, int count, float radius, int delayTicks) {
        public static final Codec<Summon> CODEC = RecordCodecBuilder.create(instance -> instance.group(
                Codec.STRING.fieldOf("mob").forGetter(Summon::mob),
                Codec.intRange(1, 16).optionalFieldOf("count", 4).forGetter(Summon::count),
                Codec.floatRange(1F, 32F).optionalFieldOf("radius", 6F).forGetter(Summon::radius),
                Codec.intRange(0, 400).optionalFieldOf("delay_ticks", 0).forGetter(Summon::delayTicks)
        ).apply(instance, Summon::new));
    }

    /**
     * Guarda (duelista): entre um golpe e outro, perto do alvo ("range"), com chance "chance" por segundo e fora da
     * recarga, entra na guarda ("anim", em laço) por até "max_ticks". Golpe comum de jogador pela frente é aparado
     * (sem dano) e ele responde com o golpe "riposte" (um ataque da lista, fora do sorteio) "riposte_delay" ticks
     * depois. Skill (qualquer dano que não seja o ataque comum do jogador) ou crítico (golpe pulando) QUEBRAM a
     * guarda: "broken_anim" por "broken_ticks", sem agir, levando "broken_damage_mul" × o dano.
     */
    public record Guard(String anim, String riposte, String brokenAnim, int maxTicks, int cooldownTicks, float chance,
                        float range, int brokenTicks, float brokenDamageMul, int riposteDelay,
                        Optional<SoundSpec> enterSound, Optional<SoundSpec> parrySound, Optional<SoundSpec> breakSound,
                        List<Burst> parryParticles) {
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
                Burst.CODEC.listOf().optionalFieldOf("parry_particles", List.of()).forGetter(Guard::parryParticles)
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
     * a troca não pula), senão no fim da troca, acima e atrás dele.
     */
    public record Phase(MobPhases base, Optional<String> idleAnim, float damageMul, List<String> restoreAttacks,
                        Optional<Summon> summon, Optional<String> shadeEntity, Optional<ShadeSpawn> shadeSpawn) {
        public static final Codec<Phase> CODEC = RecordCodecBuilder.create(instance -> instance.group(
                MobPhases.MAP_CODEC.forGetter(Phase::base),
                Codec.STRING.optionalFieldOf("idle_anim").forGetter(Phase::idleAnim),
                Codec.floatRange(0.1F, 5F).optionalFieldOf("damage_mul", 1F).forGetter(Phase::damageMul),
                Codec.STRING.listOf().optionalFieldOf("restore_attacks", List.of()).forGetter(Phase::restoreAttacks),
                Summon.CODEC.optionalFieldOf("summon").forGetter(Phase::summon),
                Codec.STRING.optionalFieldOf("shade_entity").forGetter(Phase::shadeEntity),
                ShadeSpawn.CODEC.optionalFieldOf("shade_spawn").forGetter(Phase::shadeSpawn)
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
     * "line_marker" desenha a linha no chão antes (telegrafia); "sounds" tocam nos ticks deles.
     */
    public record Move(Optional<Dash> dash, List<Dash> dashes, List<LineHit> lineHits, Optional<LineMarker> lineMarker,
                       List<TimedSound> sounds, List<Wave> projectiles, List<Wave> fissures, List<Scar> scars,
                       Optional<Leap> leap, Optional<Pillar> pillar, Optional<Iai> iai, Optional<HitEffect> hitEffect) {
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
                HitEffect.CODEC.optionalFieldOf("hit_effect").forGetter(Move::hitEffect)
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
     * Passo-relâmpago: em "lock_tick" o destino trava (através do alvo, "overshoot" blocos além dele, no máximo
     * "distance" blocos de onde o mob está); de "start_tick" a "end_tick" o mob vai em linha reta até lá (para antes
     * de parede). "cross": o segundo passo de uma cruz (só muda a telemetria; a mira é a mesma).
     */
    public record Dash(int lockTick, int startTick, int endTick, float distance, float overshoot, boolean cross) {
        public static final Codec<Dash> CODEC = RecordCodecBuilder.create(instance -> instance.group(
                Codec.intRange(0, 400).fieldOf("lock_tick").forGetter(Dash::lockTick),
                Codec.intRange(0, 400).fieldOf("start_tick").forGetter(Dash::startTick),
                Codec.intRange(1, 400).fieldOf("end_tick").forGetter(Dash::endTick),
                Codec.floatRange(0.5F, 32F).optionalFieldOf("distance", 9F).forGetter(Dash::distance),
                Codec.floatRange(0F, 8F).optionalFieldOf("overshoot", 2F).forGetter(Dash::overshoot),
                Codec.BOOL.optionalFieldOf("cross", false).forGetter(Dash::cross)
        ).apply(instance, Dash::new));
    }

    /**
     * Dano ao longo da linha do passo "dash" (índice), em "tick": todo jogador a até "width"/2 da linha (mais a
     * metade da largura dele) leva "damage" × o dano do mob e um empurrão para fora da linha.
     */
    public record LineHit(int tick, int dash, float width, float damage, float knockback, Optional<SoundSpec> sound,
                          List<Burst> particles) {
        public static final Codec<LineHit> CODEC = RecordCodecBuilder.create(instance -> instance.group(
                Codec.intRange(0, 400).fieldOf("tick").forGetter(LineHit::tick),
                Codec.intRange(0, 8).optionalFieldOf("dash", 0).forGetter(LineHit::dash),
                Codec.floatRange(0.1F, 8F).optionalFieldOf("width", 0.8F).forGetter(LineHit::width),
                Codec.floatRange(0F, 10F).optionalFieldOf("damage", 1F).forGetter(LineHit::damage),
                Codec.floatRange(0F, 5F).optionalFieldOf("knockback", 0.3F).forGetter(LineHit::knockback),
                SoundSpec.CODEC.optionalFieldOf("sound").forGetter(LineHit::sound),
                Burst.CODEC.listOf().optionalFieldOf("particles", List.of()).forGetter(LineHit::particles)
        ).apply(instance, LineHit::new));
    }

    /**
     * A linha no chão, de "from_tick" a "to_tick": partículas a cada "spacing" blocos, renovadas a cada "every_ticks".
     * Antes do "lock_tick" do passo a linha segue o alvo; depois fica onde travou. Com vários passos, desenha todos os
     * que já travaram.
     */
    public record LineMarker(int fromTick, int toTick, ParticleOptions particle, float spacing, int everyTicks) {
        public static final Codec<LineMarker> CODEC = RecordCodecBuilder.create(instance -> instance.group(
                Codec.intRange(0, 400).fieldOf("from_tick").forGetter(LineMarker::fromTick),
                Codec.intRange(0, 400).fieldOf("to_tick").forGetter(LineMarker::toTick),
                ParticleTypes.CODEC.fieldOf("particle").forGetter(LineMarker::particle),
                Codec.floatRange(0.1F, 4F).optionalFieldOf("spacing", 0.5F).forGetter(LineMarker::spacing),
                Codec.intRange(1, 40).optionalFieldOf("every_ticks", 2).forGetter(LineMarker::everyTicks)
        ).apply(instance, LineMarker::new));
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
     */
    public record Wave(int tick, int count, float spreadDeg, float offsetDeg, float speed, float range, float width,
                       float damage, float knockback, Optional<SoundSpec> sound, List<Burst> particles) {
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
                Burst.CODEC.listOf().optionalFieldOf("particles", List.of()).forGetter(Wave::particles)
        ).apply(instance, Wave::new));
    }

    /**
     * Cicatrizes no ar: em "tick", "count" riscos parados à frente do mob (a "radius" blocos, abertos em
     * "spread_deg", a "height" do chão) que explodem "delay_ticks" depois (raio "blast_radius", "damage").
     */
    public record Scar(int tick, int count, float radius, float spreadDeg, float height, int delayTicks,
                       float blastRadius, float damage) {
        public static final Codec<Scar> CODEC = RecordCodecBuilder.create(instance -> instance.group(
                Codec.intRange(0, 400).fieldOf("tick").forGetter(Scar::tick),
                Codec.intRange(1, 8).optionalFieldOf("count", 3).forGetter(Scar::count),
                Codec.floatRange(0F, 16F).optionalFieldOf("radius", 2.5F).forGetter(Scar::radius),
                Codec.floatRange(0F, 360F).optionalFieldOf("spread_deg", 80F).forGetter(Scar::spreadDeg),
                Codec.floatRange(0F, 4F).optionalFieldOf("height", 1.2F).forGetter(Scar::height),
                Codec.intRange(1, 200).optionalFieldOf("delay_ticks", 20).forGetter(Scar::delayTicks),
                Codec.floatRange(0.2F, 8F).optionalFieldOf("blast_radius", 1.5F).forGetter(Scar::blastRadius),
                Codec.floatRange(0F, 10F).optionalFieldOf("damage", 0.6F).forGetter(Scar::damage)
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
