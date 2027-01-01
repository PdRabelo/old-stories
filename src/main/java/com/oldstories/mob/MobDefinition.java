package com.oldstories.mob;

import java.util.List;
import java.util.Map;
import java.util.Optional;

import com.mojang.datafixers.util.Either;
import com.mojang.serialization.Codec;
import com.mojang.serialization.DataResult;
import com.mojang.serialization.MapCodec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import com.oldstories.data.ModCodecs;
import com.oldstories.mob.ability.MobAbilities;
import com.oldstories.mob.ability.MobAbility;
import com.oldstories.mob.fx.Burst;
import com.oldstories.mob.fx.SoundSpec;
import com.oldstories.mob.fx.TimedSound;

import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;

/**
 * Definição de um mob, lida de data/&lt;namespace&gt;/oldstories/mob/&lt;id&gt;.json.
 * Recarregável com /reload.
 *
 * Os campos de ataque à distância e de recompensa são agrupados em {@link Ranged} e {@link Rewards}
 * só no código (o JSON continua "plano", com todos os campos no mesmo nível). Isso porque o
 * construtor de codecs do Minecraft aceita no máximo 16 campos por record.
 */
public record MobDefinition(
        String name,
        int level,
        MobBehavior behavior,
        ResourceLocation texture,
        float scale,
        Optional<Item> mainHand,
        float health,
        float damage,
        Defenses defenses,
        float speed,
        float followRange,
        Ranged ranged,
        Rewards rewards,
        List<MobAbility> abilities,
        Optional<Model> model,
        Habits habits) {

    public static final Codec<MobDefinition> CODEC = RecordCodecBuilder.create(instance -> instance.group(
            Codec.STRING.fieldOf("name").forGetter(MobDefinition::name),
            Codec.INT.optionalFieldOf("level", 1).forGetter(MobDefinition::level),
            MobBehavior.CODEC.fieldOf("behavior").forGetter(MobDefinition::behavior),
            ResourceLocation.CODEC.fieldOf("texture").forGetter(MobDefinition::texture),
            Codec.FLOAT.optionalFieldOf("scale", 1.0F).forGetter(MobDefinition::scale),
            BuiltInRegistries.ITEM.byNameCodec().optionalFieldOf("main_hand").forGetter(MobDefinition::mainHand),
            Codec.FLOAT.fieldOf("health").forGetter(MobDefinition::health),
            Codec.FLOAT.fieldOf("damage").forGetter(MobDefinition::damage),
            Defenses.CODEC.forGetter(MobDefinition::defenses),
            Codec.FLOAT.optionalFieldOf("speed", 0.25F).forGetter(MobDefinition::speed),
            Codec.FLOAT.optionalFieldOf("follow_range", 16F).forGetter(MobDefinition::followRange),
            Ranged.CODEC.forGetter(MobDefinition::ranged),
            Rewards.CODEC.forGetter(MobDefinition::rewards),
            MobAbilities.CODEC.listOf().optionalFieldOf("abilities", List.of()).forGetter(MobDefinition::abilities),
            Model.CODEC.optionalFieldOf("model").forGetter(MobDefinition::model),
            Habits.CODEC.forGetter(MobDefinition::habits)
    ).apply(instance, MobDefinition::new));

    /**
     * Defesas (docs/EQUIPAMENTO.md 3.3), no mesmo nível do JSON: {@code defense} reduz o dano físico,
     * {@code resistance} o mágico (sem ela, vale a defesa: os mobs de antes continuam iguais contra magia) e
     * {@code evasion} faz o golpe físico do jogador errar (contra a precisão dele). {@code knockback_resistance} (0 a 1)
     * é a parte do empurrão de um golpe ou magia que some: sem ela, cada raio de um mago erguia o chefe um bloco do chão.
     * Com elas, como o corpo recebe os efeitos de arma (docs/COMBATE_CORPO_A_CORPO.md 6): {@code size}, o porte
     * ({@code small}, {@code medium}, {@code large}, {@code boss}: derrubar só até o médio, o atordoamento dura a
     * metade no grande e no chefe) e {@code nature} (GDD 9.4: {@code construct} resiste a sangramento...).
     */
    public record Defenses(float defense, float resistance, float evasion, float knockbackResistance, String size,
                           String nature) {
        public static final List<String> SIZES = List.of("small", "medium", "large", "boss");
        public static final MapCodec<Defenses> CODEC = RecordCodecBuilder.mapCodec(instance -> instance.group(
                Codec.FLOAT.optionalFieldOf("defense", 0F).forGetter(Defenses::defense),
                Codec.FLOAT.optionalFieldOf("resistance", -1F).forGetter(Defenses::resistance),
                Codec.FLOAT.optionalFieldOf("evasion", 0F).forGetter(Defenses::evasion),
                Codec.floatRange(0F, 1F).optionalFieldOf("knockback_resistance", 0F).forGetter(Defenses::knockbackResistance),
                Codec.STRING.optionalFieldOf("nature", "").forGetter(Defenses::nature),
                // por último: o leitor de codecs da forja (mobcheck) não separa campos depois de uma lambda
                Codec.STRING.validate(s -> SIZES.contains(s) ? DataResult.success(s)
                                : DataResult.error(() -> "size: '" + s + "' (use small/medium/large/boss)"))
                        .optionalFieldOf("size", "medium").forGetter(Defenses::size)
        ).apply(instance, (defense, resistance, evasion, knockback, nature, size) -> new Defenses(defense, resistance,
                evasion, knockback, size, nature)));

        /** A resistência mágica: a do JSON, ou a defesa quando o JSON não diz. */
        public float magicResistance() {
            return resistance < 0 ? defense : resistance;
        }
    }

    /** A defesa física (atalho para quem lia o campo antigo). */
    public float defense() {
        return defenses.defense();
    }

    /**
     * Hábitos: "movement" (velocidades por estado), "temperament" (mob neutro, ver {@link Temperament}),
     * "sounds" (sons próprios, ver {@link MobSounds}), "spacing" (ritmo da luta no chão, ver {@link Spacing}),
     * "swim" (o mob vive dentro d'água, ver {@link MobSwim}), "burrow" (o dormente que se enterra onde está, ver
     * {@link MobBurrow}) e "guard" (a carapaça que se fecha e responde, ver {@link MobGuard}). Agrupados só no código, pelo limite de campos do codec.
     */
    public record Habits(Movement movement, Optional<Temperament> temperament, Optional<MobSounds> sounds,
                         Optional<Spacing> spacing, Optional<MobSwim> swim, Optional<MobBurrow> burrow,
                         Optional<MobGuard> guard) {
        public static final MapCodec<Habits> CODEC = RecordCodecBuilder.mapCodec(instance -> instance.group(
                Movement.CODEC.optionalFieldOf("movement", Movement.DEFAULT).forGetter(Habits::movement),
                Temperament.CODEC.optionalFieldOf("temperament").forGetter(Habits::temperament),
                MobSounds.CODEC.optionalFieldOf("sounds").forGetter(Habits::sounds),
                Spacing.CODEC.optionalFieldOf("spacing").forGetter(Habits::spacing),
                MobSwim.CODEC.optionalFieldOf("swim").forGetter(Habits::swim),
                MobBurrow.CODEC.optionalFieldOf("burrow").forGetter(Habits::burrow),
                MobGuard.CODEC.optionalFieldOf("guard").forGetter(Habits::guard)
        ).apply(instance, Habits::new));
    }

    /**
     * Modificadores de velocidade de cada estado (multiplicam o atributo "speed"). Padrões: passeio 0,8,
     * perseguição 1,15, volta para casa 1,2. No chão do vanilla a velocidade cresce com o QUADRADO de
     * atributo × modificador, então perseguir a 1,15 é ~2× passear a 0,8 (a forja usa isso para estimar a
     * taxa das marchas).
     *
     * <p>"chase_range": até quantos blocos o mob persegue um jogador <b>que o feriu</b> (padrão 32). Só aumenta: vale o
     * maior entre isto e o múltiplo do "follow_range" de sempre. O "follow_range" continua sendo a distância em que ele
     * repara em alguém, e a coleira (zona ou poleiro) continua sendo até onde ele se afasta de casa.
     */
    public record Movement(float stroll, float chase, float returnHome, float chaseRange) {
        public static final Movement DEFAULT = new Movement(0.8F, 1.15F, 1.2F, 32F);
        public static final Codec<Movement> CODEC = RecordCodecBuilder.create(instance -> instance.group(
                Codec.floatRange(0.05F, 5F).optionalFieldOf("stroll", DEFAULT.stroll()).forGetter(Movement::stroll),
                Codec.floatRange(0.05F, 5F).optionalFieldOf("chase", DEFAULT.chase()).forGetter(Movement::chase),
                Codec.floatRange(0.05F, 5F).optionalFieldOf("return_home", DEFAULT.returnHome()).forGetter(Movement::returnHome),
                Codec.floatRange(0F, 128F).optionalFieldOf("chase_range", DEFAULT.chaseRange()).forGetter(Movement::chaseRange)
        ).apply(instance, Movement::new));
    }

    /**
     * Uma marcha (locomoção) do modelo. A lista "gaits" vai da mais lenta para a mais rápida.
     * - anim: nome da animação ("walk", "run").
     * - stride: blocos que o corpo avança por ciclo da animação, na escala 1 do modelo (o jogo multiplica
     *   pela escala do mob). A forja mede isso nos pés.
     * - cycle: duração do ciclo em segundos.
     * - enter / exit: velocidade horizontal (blocos/tick) para entrar e sair desta marcha (histerese).
     *   A primeira marcha de cada direção não usa enter/exit.
     * - dir: para onde o corpo vai nesta marcha em relação a para onde olha ("forward", padrão, "back", "left",
     *   "right"). O cliente mede a velocidade real contra o corpo e escolhe a direção (com folga, para não ficar
     *   trocando na diagonal); cada direção é a sua lista, da mais lenta para a mais rápida, e uma direção sem marcha
     *   usa as de frente. É assim que o duelista que rodeia o jogador de lado toca o passo lateral certo.
     */
    public record Gait(String anim, float stride, float cycle, float enter, float exit, String dir) {
        public static final List<String> DIRS = List.of("forward", "back", "left", "right");
        public static final Codec<Gait> CODEC = RecordCodecBuilder.create(instance -> instance.group(
                Codec.STRING.fieldOf("anim").forGetter(Gait::anim),
                Codec.floatRange(0.01F, 64F).fieldOf("stride").forGetter(Gait::stride),
                Codec.floatRange(0.05F, 30F).fieldOf("cycle").forGetter(Gait::cycle),
                Codec.floatRange(0F, 10F).optionalFieldOf("enter", 0F).forGetter(Gait::enter),
                Codec.floatRange(0F, 10F).optionalFieldOf("exit", 0F).forGetter(Gait::exit),
                Codec.STRING.validate(d -> DIRS.contains(d) ? DataResult.success(d)
                                : DataResult.error(() -> "dir da marcha: \"" + d + "\" (use forward, back, left ou right)"))
                        .optionalFieldOf("dir", "forward").forGetter(Gait::dir)
        ).apply(instance, Gait::new));
    }

    /**
     * Modelo próprio (GeckoLib) no lugar do corpo humanoide.
     * - geo: id do modelo. "oldstories:corrupted_wolf" lê assets/oldstories/geo/entity/corrupted_wolf.geo.json,
     *   assets/oldstories/animations/entity/corrupted_wolf.animation.json e as animações
     *   animation.corrupted_wolf.idle / walk / hurt, mais a animação de cada ataque.
     * - width, height: hitbox em blocos (o atributo de escala multiplica por cima).
     * - walk_anim_speed: velocidade fixa da animação "walk" enquanto anda (1 = como foi autorada). Só vale
     *   sem "gaits".
     * - gaits: marchas guiadas pela velocidade real (ver {@link Gait}); a taxa da animação acompanha o chão.
     *   Opcional: sem ele vale walk_anim_speed (mobs antigos).
     * - attacks: os ataques corpo a corpo, sorteados a cada investida (ver {@link MobAttack}).
     * - hurt_ticks: duração da animação "hurt" (o servidor precisa saber quando ela acaba).
     * - ambient: partículas contínuas do mob (campo "every_ticks" de cada emissão).
     * - flight: o mob voa (sem gravidade, navegação aérea) e paira a "hover_height" blocos do chão; ver {@link Flight}.
     * - dormant: o mob nasce "estátua" e só acorda por proximidade ou dano; ver {@link Dormant}.
     * - family: família do mob (ex.: "gargoyle"). O alerta por dano ("setAlertOthers") e o grito de chamada
     *   ("rally_cry") só atingem mobs da MESMA família; mobs sem família só alertam mobs sem família.
     * - texture_variants: texturas extras do mesmo modelo; o mob sorteia uma entre "texture" e estas ao nascer
     *   (cada uma com o seu "_glowmask", "_stone" e "_halo.json" ao lado, se houver).
     * - family_death_range: se maior que zero, este mob é o LÍDER da família: quando morre, os outros da família
     *   (que não são líderes) a até esse raio perdem a brasa: viram pedra e morrem em poucos segundos, com XP e
     *   drops normais, para quem mais machucou o líder.
     * - phases: segunda fase com a vida baixa (ver {@link MobPhases}).
     * - boss: o kit de chefe (IA de duelista, golpes com passo-relâmpago, várias fases, sombra translúcida);
     *   ver {@link BossKit}.
     * - dangle: balanço no cliente que acompanha o movimento real (ver {@link MobDangle}).
     * - render_scale: escala SÓ VISUAL do modelo (padrão 1). A forja escreve 1/k quando autora o
     *   modelo com k texels por pixel (geometria k vezes maior no arquivo). Não mexe na hitbox, que
     *   continua vindo de width/height; para mudar o tamanho do mob no mundo use o campo "scale".
     */
    public record Model(ResourceLocation geo, float width, float height, float walkAnimSpeed,
                        List<MobAttack> attacks, int hurtTicks, List<Burst> ambient, float renderScale,
                        List<Gait> gaits, Optional<Flight> flight, Optional<Dormant> dormant,
                        FamilyLink familyLink, List<ResourceLocation> textureVariants, Optional<BossKit> boss,
                        Optional<MobPhases> phases, List<MobDangle> dangle) {
        public static final Codec<Model> CODEC = RecordCodecBuilder.<Model>create(instance -> instance.group(
                ResourceLocation.CODEC.fieldOf("geo").forGetter(Model::geo),
                Codec.floatRange(0.1F, 16F).fieldOf("width").forGetter(Model::width),
                Codec.floatRange(0.1F, 16F).fieldOf("height").forGetter(Model::height),
                Codec.floatRange(0.1F, 5F).optionalFieldOf("walk_anim_speed", 1F).forGetter(Model::walkAnimSpeed),
                MobAttack.CODEC.listOf().fieldOf("attacks").forGetter(Model::attacks),
                Codec.intRange(1, 100).optionalFieldOf("hurt_ticks", 12).forGetter(Model::hurtTicks),
                Burst.CODEC.listOf().optionalFieldOf("ambient", List.of()).forGetter(Model::ambient),
                Codec.floatRange(0.01F, 16F).optionalFieldOf("render_scale", 1F).forGetter(Model::renderScale),
                Gait.CODEC.listOf().optionalFieldOf("gaits", List.of()).forGetter(Model::gaits),
                Flight.CODEC.optionalFieldOf("flight").forGetter(Model::flight),
                Dormant.CODEC.optionalFieldOf("dormant").forGetter(Model::dormant),
                FamilyLink.MAP_CODEC.forGetter(Model::familyLink),
                ResourceLocation.CODEC.listOf().optionalFieldOf("texture_variants", List.of())
                        .forGetter(Model::textureVariants),
                BossKit.CODEC.optionalFieldOf("boss").forGetter(Model::boss),
                MobPhases.CODEC.optionalFieldOf("phases").forGetter(Model::phases),
                MobDangle.CODEC.listOf().optionalFieldOf("dangle", List.of()).forGetter(Model::dangle)
        ).apply(instance, Model::new)).validate(model -> model.attacks().isEmpty()
                ? DataResult.error(() -> "o modelo precisa de pelo menos um ataque em \"attacks\"")
                : DataResult.success(model));

        public Optional<String> family() {
            return familyLink.family();
        }

        public float familyDeathRange() {
            return familyLink.deathRange();
        }

        /** "root_motion" do modelo (ver {@link FamilyLink}). */
        public Map<String, List<List<Float>>> rootMotion() {
            return familyLink.rootMotion();
        }
    }

    /**
     * Campos soltos no objeto do modelo, juntos num campo só porque o construtor de codecs do Minecraft aceita no
     * máximo 16 campos por record: "family" e "family_death_range", e "root_motion".
     * - root_motion: quanto a ENTIDADE anda durante uma animação de ação (golpe, salto para trás, guarda quebrada),
     *   medido pela forja nos pés plantados: {"animação": [[tick, frente, direita], ...]}, em blocos na escala 1 do
     *   modelo, cumulativo desde o começo da animação; o tick conta como os "hits" (2 ticks de transição do
     *   controlador). O servidor move o mob por essa diferença a cada tick, com colisão, e para colado no alvo: o
     *   pé plantado não patina e o golpe fecha a distância de verdade.
     */
    public record FamilyLink(Optional<String> family, float deathRange, Map<String, List<List<Float>>> rootMotion) {
        public static final com.mojang.serialization.MapCodec<FamilyLink> MAP_CODEC =
                RecordCodecBuilder.mapCodec(instance -> instance.group(
                        Codec.STRING.optionalFieldOf("family").forGetter(FamilyLink::family),
                        Codec.floatRange(0F, 256F).optionalFieldOf("family_death_range", 0F)
                                .forGetter(FamilyLink::deathRange),
                        Codec.unboundedMap(Codec.STRING, Codec.FLOAT.listOf().validate(row -> row.size() == 3
                                        ? DataResult.success(row)
                                        : DataResult.error(() -> "root_motion: cada linha é [tick, frente, direita]"))
                                        .listOf())
                                .optionalFieldOf("root_motion", Map.of()).forGetter(FamilyLink::rootMotion)
                ).apply(instance, FamilyLink::new));
    }

    /**
     * Poleiro dormente ("dormant" dentro de "model"). O mob nasce parado, tocando a animação "perch"
     * (a pose de estátua, em loop), sem IA e sem alvo. Acorda quando um jogador (fora do criativo e do
     * espectador) chega a "wake_range" blocos na horizontal (e até "wake_height" acima ou abaixo: uma vigia no alto
     * da muralha vê quem passa lá embaixo) ou, com "wake_on_damage", quando leva dano: toca a animação
     * "wake_anim" por "wake_ticks" ticks (ainda sem IA) e depois passa a lutar, já com o jogador que o
     * acordou como alvo. Com "rest_ticks" maior que zero, depois desse tempo sem alvo ele volta ao
     * ponto onde nasceu (o poleiro) e toca "rest_anim" por "rest_anim_ticks" ticks, voltando a ser estátua.
     * Também desiste e volta se for puxado a mais de "leash_range" blocos do poleiro; enquanto volta,
     * regenera "regen_per_second" da vida por segundo e, se um jogador chegar perto do poleiro ou o atacar,
     * volta a lutar. "wake_sound" e "wake_sounds" tocam no começo do despertar; cada um de "wake_timed_sounds" toca no
     * "tick" dele; cada emissão de "wake_particles" sai
     * no "tick" dela, contado do começo do despertar (lascas de pedra em ondas). "leash_range_alert" é a coleira
     * enquanto em alerta do grito; "family_wake_range" acorda este mob quando um da família apanha por perto. Com "&lt;textura&gt;_stone.png" ao lado
     * da textura, a estátua é de pedra e a pedra some durante o despertar (e volta no pouso).
     */
    public record Dormant(float wakeRange, boolean wakeOnDamage, String wakeAnim, int wakeTicks, int restTicks,
                          String restAnim, int restAnimTicks, Optional<SoundSpec> wakeSound,
                          List<Burst> wakeParticles, float leashRange, float regenPerSecond,
                          List<SoundSpec> wakeSounds, float wakeHeight, float leashRangeAlert,
                          float familyWakeRange, List<TimedSound> wakeTimedSounds) {
        public static final Codec<Dormant> CODEC = RecordCodecBuilder.create(instance -> instance.group(
                Codec.floatRange(0.5F, 64F).optionalFieldOf("wake_range", 9F).forGetter(Dormant::wakeRange),
                Codec.BOOL.optionalFieldOf("wake_on_damage", true).forGetter(Dormant::wakeOnDamage),
                Codec.STRING.optionalFieldOf("wake_anim", "wake").forGetter(Dormant::wakeAnim),
                Codec.intRange(1, 400).optionalFieldOf("wake_ticks", 40).forGetter(Dormant::wakeTicks),
                Codec.intRange(0, 72000).optionalFieldOf("rest_ticks", 0).forGetter(Dormant::restTicks),
                Codec.STRING.optionalFieldOf("rest_anim", "recover").forGetter(Dormant::restAnim),
                Codec.intRange(1, 400).optionalFieldOf("rest_anim_ticks", 40).forGetter(Dormant::restAnimTicks),
                SoundSpec.CODEC.optionalFieldOf("wake_sound").forGetter(Dormant::wakeSound),
                Burst.CODEC.listOf().optionalFieldOf("wake_particles", List.of()).forGetter(Dormant::wakeParticles),
                // Afastou-se mais que isto do poleiro: desiste da luta e volta (a coleira dos mobs de zona não vale aqui).
                Codec.floatRange(2F, 128F).optionalFieldOf("leash_range", 24F).forGetter(Dormant::leashRange),
                // Fração da vida máxima recuperada por segundo enquanto volta ao poleiro (0 = não regenera).
                Codec.floatRange(0F, 1F).optionalFieldOf("regen_per_second", 0F).forGetter(Dormant::regenPerSecond),
                // Mais sons tocados junto com "wake_sound" (o grito em camadas).
                SoundSpec.CODEC.listOf().optionalFieldOf("wake_sounds", List.of()).forGetter(Dormant::wakeSounds),
                // "wake_range" é horizontal (vigia no alto de muralha): até quantos blocos acima ou abaixo ela enxerga.
                Codec.floatRange(0.5F, 128F).optionalFieldOf("wake_height", 8F).forGetter(Dormant::wakeHeight),
                // Coleira enquanto em alerta (atendeu o "rally_cry"): vale no lugar de "leash_range".
                Codec.floatRange(2F, 256F).optionalFieldOf("leash_range_alert", 48F).forGetter(Dormant::leashRangeAlert),
                // Acorda quando um mob da mesma família a até esta distância apanha de um jogador (0 = não acorda).
                Codec.floatRange(0F, 64F).optionalFieldOf("family_wake_range", 0F).forGetter(Dormant::familyWakeRange),
                // Sons no "tick" deles, contado do começo do despertar (o grito quando a boca abre).
                TimedSound.CODEC.listOf().optionalFieldOf("wake_timed_sounds", List.of())
                        .forGetter(Dormant::wakeTimedSounds)
        ).apply(instance, Dormant::new));
    }

    /**
     * Voo do mob ("flight" dentro de "model"). Sem gravidade e com navegação aérea; parado ou passeando, o mob
     * se mantém a "hover_height" blocos acima do chão (e nunca acima de "max_height"), sobe e desce a
     * até "climb_speed" blocos por tick para voltar a essa faixa. Com alvo, mantém os pés a "combat_height"
     * blocos acima dos pés do alvo (para os golpes alcançarem). "flying_speed" é o atributo de velocidade de voo
     * (o do chão, "speed", não vale no ar): a ~0,3 o mob cruza ~1,3 bloco/s no passeio e ~1,9 na perseguição. Os golpes com "lunges" de "forward" positivo
     * viram investidas em direção ao alvo (também para baixo): "forward" passa a ser o TETO do impulso, e o
     * mob calcula o necessário para chegar ao alvo no tick do primeiro golpe.
     *
     * Voo novo (FlyerMoveControl): com "cruise_speed" > 0 (blocos por segundo) o mob voa por velocidade direta,
     * sem o atributo: velocidade = cruise_speed × o modificador do "movement" (stroll, chase, return_home),
     * acelerando e freando a até "accel" blocos/s², girando a até "turn_rate" graus por tick. A altura de pairo
     * passa a ser mantida pelo próprio controle (climb_speed e flying_speed não valem). Sem "cruise_speed" fica o
     * voo vanilla de antes.
     */
    public record Flight(float hoverHeight, float maxHeight, float climbSpeed, float combatHeight,
                         float flyingSpeed, float cruiseSpeed, float accel, float turnRate, Combat combat) {
        public static final Codec<Flight> CODEC = RecordCodecBuilder.create(instance -> instance.group(
                Codec.floatRange(0F, 32F).optionalFieldOf("hover_height", 1.5F).forGetter(Flight::hoverHeight),
                Codec.floatRange(0F, 64F).optionalFieldOf("max_height", 5F).forGetter(Flight::maxHeight),
                Codec.floatRange(0.005F, 1F).optionalFieldOf("climb_speed", 0.06F).forGetter(Flight::climbSpeed),
                Codec.floatRange(-4F, 8F).optionalFieldOf("combat_height", 0.6F).forGetter(Flight::combatHeight),
                Codec.floatRange(0.01F, 2F).optionalFieldOf("flying_speed", 0.3F).forGetter(Flight::flyingSpeed),
                Codec.floatRange(0F, 40F).optionalFieldOf("cruise_speed", 0F).forGetter(Flight::cruiseSpeed),
                Codec.floatRange(1F, 400F).optionalFieldOf("accel", 30F).forGetter(Flight::accel),
                Codec.floatRange(1F, 180F).optionalFieldOf("turn_rate", 20F).forGetter(Flight::turnRate),
                Combat.CODEC.optionalFieldOf("combat", Combat.DEFAULT).forGetter(Flight::combat)
        ).apply(instance, Flight::new));

        /**
         * Luta de voadora (FlyerCombatGoal, só com "cruise_speed"). Entre um golpe e outro o mob circula o alvo a
         * "orbit_radius" blocos e "orbit_height" acima dos pés dele, na velocidade "orbit_speed" (modificador do
         * cruzeiro), por "orbit_min_ticks" a "orbit_max_ticks" ticks (sorteado). Depois escolhe o golpe e investe
         * ("engage_speed") mirando onde o alvo vai estar daqui a até "lead_ticks" ticks; desiste e volta a circular
         * depois de "engage_timeout_ticks". Terminado o golpe, recua "recover_distance" blocos e sobe
         * "recover_height" por "recover_ticks" ticks: é a janela para o jogador revidar. "max_divers" limita quantos
         * da família investem ao mesmo tempo no mesmo alvo (as fichas de ataque do bando).
         */
        public record Combat(float orbitRadius, float orbitHeight, float orbitSpeed, int orbitMinTicks,
                             int orbitMaxTicks, float engageSpeed, int engageTimeoutTicks, int leadTicks,
                             int recoverTicks, float recoverDistance, float recoverHeight, int maxDivers,
                             Optional<Standoff> ranged) {
            public static final Combat DEFAULT = new Combat(5F, 2.5F, 0.75F, 12, 40, 1.3F, 60, 12, 14, 3.5F, 2F, 0,
                    Optional.empty());

            public static final Codec<Combat> CODEC = RecordCodecBuilder.create(instance -> instance.group(
                    Codec.floatRange(1F, 32F).optionalFieldOf("orbit_radius", DEFAULT.orbitRadius()).forGetter(Combat::orbitRadius),
                    Codec.floatRange(-4F, 16F).optionalFieldOf("orbit_height", DEFAULT.orbitHeight()).forGetter(Combat::orbitHeight),
                    Codec.floatRange(0.05F, 4F).optionalFieldOf("orbit_speed", DEFAULT.orbitSpeed()).forGetter(Combat::orbitSpeed),
                    Codec.intRange(0, 400).optionalFieldOf("orbit_min_ticks", DEFAULT.orbitMinTicks()).forGetter(Combat::orbitMinTicks),
                    Codec.intRange(0, 400).optionalFieldOf("orbit_max_ticks", DEFAULT.orbitMaxTicks()).forGetter(Combat::orbitMaxTicks),
                    Codec.floatRange(0.05F, 4F).optionalFieldOf("engage_speed", DEFAULT.engageSpeed()).forGetter(Combat::engageSpeed),
                    Codec.intRange(1, 400).optionalFieldOf("engage_timeout_ticks", DEFAULT.engageTimeoutTicks()).forGetter(Combat::engageTimeoutTicks),
                    Codec.intRange(0, 60).optionalFieldOf("lead_ticks", DEFAULT.leadTicks()).forGetter(Combat::leadTicks),
                    Codec.intRange(0, 200).optionalFieldOf("recover_ticks", DEFAULT.recoverTicks()).forGetter(Combat::recoverTicks),
                    Codec.floatRange(0F, 16F).optionalFieldOf("recover_distance", DEFAULT.recoverDistance()).forGetter(Combat::recoverDistance),
                    Codec.floatRange(-4F, 16F).optionalFieldOf("recover_height", DEFAULT.recoverHeight()).forGetter(Combat::recoverHeight),
                    // Fichas de ataque: no máximo tantos da família mergulhando (golpe com investida) ao mesmo tempo contra o
                    // mesmo alvo; os outros orbitam e esperam a vez. 0 = sem limite.
                    Codec.intRange(0, 16).optionalFieldOf("max_divers", DEFAULT.maxDivers()).forGetter(Combat::maxDivers),
                    // Com "ranged" o voador não circula e investe: mantém distância (GazerCombatGoal).
                    Standoff.CODEC.optionalFieldOf("ranged").forGetter(Combat::ranged)
            ).apply(instance, Combat::new));
        }
    }

    /**
     * Luta de voadora à distância ("ranged" dentro de "flight.combat"). Mantém-se entre "min_distance" e
     * "max_distance" do alvo (na horizontal), recuando se ele chega perto, e circula devagar ("orbit_speed" do
     * combat), trocando de sentido a cada "strafe_ticks" em média. Fica sempre de frente para o alvo. Os golpes são
     * escolhidos pela distância (min_range / max_range de cada um).
     */
    public record Standoff(float minDistance, float maxDistance, int strafeTicks) {
        public static final Codec<Standoff> CODEC = RecordCodecBuilder.create(instance -> instance.group(
                Codec.floatRange(1F, 32F).optionalFieldOf("min_distance", 6F).forGetter(Standoff::minDistance),
                Codec.floatRange(1F, 48F).optionalFieldOf("max_distance", 10F).forGetter(Standoff::maxDistance),
                Codec.intRange(10, 1200).optionalFieldOf("strafe_ticks", 70).forGetter(Standoff::strafeTicks)
        ).apply(instance, Standoff::new));
    }

    /** Campos do comportamento "ranged": "attack_interval_ticks" e "attack_range". */
    public record Ranged(int attackIntervalTicks, float attackRange) {
        public static final MapCodec<Ranged> CODEC = RecordCodecBuilder.mapCodec(instance -> instance.group(
                Codec.INT.optionalFieldOf("attack_interval_ticks", 40).forGetter(Ranged::attackIntervalTicks),
                Codec.FLOAT.optionalFieldOf("attack_range", 14F).forGetter(Ranged::attackRange)
        ).apply(instance, Ranged::new));
    }

    /** Recompensas: "xp", "coins_min", "coins_max" e "drops". */
    public record Rewards(int xp, int coinsMin, int coinsMax, List<Drop> drops) {
        public static final MapCodec<Rewards> CODEC = RecordCodecBuilder.mapCodec(instance -> instance.group(
                Codec.INT.optionalFieldOf("xp", 0).forGetter(Rewards::xp),
                Codec.INT.optionalFieldOf("coins_min", 0).forGetter(Rewards::coinsMin),
                Codec.INT.optionalFieldOf("coins_max", 0).forGetter(Rewards::coinsMax),
                Drop.CODEC.listOf().optionalFieldOf("drops", List.of()).forGetter(Rewards::drops)
        ).apply(instance, Rewards::new));
    }

    /**
     * Um item que pode cair: chance de 0 a 1 e quantidade entre min e max. {@code item} é o id ou, para um item com
     * componentes (o esboço de ferreiro, O8-4), um objeto {@code {"id": ..., "components": {...}}}. {@code one_of}, no lugar de
     * {@code item}, é uma lista: cai um deles. Equipamento sai sorteado (docs/REFINO.md 6.1); {@code least} é a pior qualidade que pode vir.
     */
    public record Drop(List<ItemStack> items, float chance, int min, int max, String least) {
        private static final MapCodec<List<ItemStack>> ITEMS = Codec.mapEither(ModCodecs.ITEM_STACK.fieldOf("item"),
                ModCodecs.ITEM_STACK.listOf(1, 64).fieldOf("one_of")).xmap(e -> e.map(List::of, l -> l),
                l -> l.size() == 1 ? Either.left(l.get(0)) : Either.right(l));

        public static final Codec<Drop> CODEC = RecordCodecBuilder.create(instance -> instance.group(
                ITEMS.forGetter(Drop::items),
                Codec.floatRange(0F, 1F).optionalFieldOf("chance", 1F).forGetter(Drop::chance),
                Codec.INT.optionalFieldOf("min", 1).forGetter(Drop::min),
                Codec.INT.optionalFieldOf("max", 1).forGetter(Drop::max),
                Codec.STRING.optionalFieldOf("least", "").forGetter(Drop::least)
        ).apply(instance, Drop::new));
    }

    // Atalhos para não espalhar ".rewards()", ".ranged()" e ".habits()" pelo código.

    public Movement movement() {
        return habits.movement();
    }

    public Optional<Temperament> temperament() {
        return habits.temperament();
    }

    public Optional<MobSounds> sounds() {
        return habits.sounds();
    }

    public Optional<Spacing> spacing() {
        return habits.spacing();
    }

    public Optional<MobSwim> swim() {
        return habits.swim();
    }

    public Optional<MobBurrow> burrow() {
        return habits.burrow();
    }

    public Optional<MobGuard> guard() {
        return habits.guard();
    }

    public int xp() {
        return rewards.xp();
    }

    public List<Drop> drops() {
        return rewards.drops();
    }

    public int attackIntervalTicks() {
        return ranged.attackIntervalTicks();
    }

    public float attackRange() {
        return ranged.attackRange();
    }
}
