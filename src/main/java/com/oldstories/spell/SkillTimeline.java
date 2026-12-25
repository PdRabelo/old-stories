package com.oldstories.spell;

import java.util.List;
import java.util.Optional;

import com.mojang.serialization.Codec;
import com.mojang.serialization.codecs.RecordCodecBuilder;

import net.minecraft.resources.ResourceLocation;
import net.minecraft.util.StringRepresentable;

/**
 * As partes do JSON de uma skill V2 (docs/FORJA_EFEITOS_V2.md, 5.3) que não são custo, ícone nem recarga:
 * alvo, telegrafia, fases e eventos. Quem escreve o JSON é a forja ({@code art/forge/fx/skills/<id>.py},
 * função {@code skill()}), com os mesmos números de tempo do visual.
 *
 * <pre>
 * "target":    { "type": "ground", "range": 18, "radius": 6.5 },
 * "telegraph": { "fx": "oldstories:telegraph_circle_storm", "visible_to": "all" },
 * "phases": {
 *   "cast":    { "ticks": 50, "interruptible": true, "fx": "oldstories:thor_wrath_cast", "on": "caster" },
 *   "active":  { "ticks": 80, "zone": "oldstories:thor_wrath_zone" },
 *   "recover": { "ticks": 20 }
 * },
 * "events": [ { "tick": 0, "phase": "active", "type": "fx", "fx": "oldstories:thor_wrath_impact" }, ... ]
 * </pre>
 * Eventos: ver {@link TimelineEvent} e {@link SpellActions}.
 */
public final class SkillTimeline {
    private SkillTimeline() {}

    /** Onde um efeito de fase ou evento acontece. */
    public enum Anchor implements StringRepresentable {
        CASTER("caster"),
        TARGET("target"),
        ZONE("zone");

        public static final Codec<Anchor> CODEC = StringRepresentable.fromEnum(Anchor::values);

        private final String name;

        Anchor(String name) {
            this.name = name;
        }

        @Override
        public String getSerializedName() {
            return name;
        }
    }

    /**
     * Uma fase. {@code fx}: efeito pontual tocado quando a fase começa, em {@code on} (padrão: o conjurador na
     * conjuração, o alvo nas outras). {@code zone}: visual de uma zona que nasce no alvo quando a fase começa e
     * some quando ela acaba (atalho para o evento {@code spawn_zone} no tick 0).
     * {@code interruptible} só vale na conjuração (dano acima do limite interrompe).
     */
    /**
     * Uma fase. {@code radius}: o raio com que o efeito da fase toca (-1 = o raio de projeto do efeito); a Explosão
     * Arcana o sobe por rank para o selo da telegrafia acompanhar a área. {@code charge} (só na conjuração): a tecla se segura
     * ({@link CastCharge}). {@code fixed_time} (só na conjuração): a velocidade de conjuração não a encurta (o tempo de riscar da
     * Linha de Ley); {@code free_walk}: conjura andando na velocidade normal.
     */
    public record Phase(int ticks, boolean interruptible, Optional<ResourceLocation> fx, Optional<Anchor> on,
                        Optional<ResourceLocation> zone, float radius, Optional<CastCharge> charge,
                        boolean fixedTime, boolean freeWalk) {
        public static final Phase NONE = new Phase(0, true, Optional.empty(), Optional.empty(), Optional.empty(), -1F,
                Optional.empty(), false, false);

        public static final Codec<Phase> CODEC = RecordCodecBuilder.create(instance -> instance.group(
                Codec.intRange(0, 72_000).optionalFieldOf("ticks", 0).forGetter(Phase::ticks),
                Codec.BOOL.optionalFieldOf("interruptible", true).forGetter(Phase::interruptible),
                ResourceLocation.CODEC.optionalFieldOf("fx").forGetter(Phase::fx),
                Anchor.CODEC.optionalFieldOf("on").forGetter(Phase::on),
                ResourceLocation.CODEC.optionalFieldOf("zone").forGetter(Phase::zone),
                Codec.floatRange(-1F, 64F).optionalFieldOf("radius", -1F).forGetter(Phase::radius),
                CastCharge.CODEC.optionalFieldOf("charge").forGetter(Phase::charge),
                Codec.BOOL.optionalFieldOf("fixed_time", false).forGetter(Phase::fixedTime),
                Codec.BOOL.optionalFieldOf("free_walk", false).forGetter(Phase::freeWalk)
        ).apply(instance, Phase::new));
    }

    /**
     * As fases em ordem. {@code land} (opcional; vale com {@code ticks} > 0) é a queda do projétil: depois da ativa a
     * skill espera o projétil dela acertar, o alvo passa a ser o ponto da queda e só então os eventos dela contam
     * (Bola de Fogo: o estouro e o chão em chamas).
     */
    public record Phases(Phase cast, Phase active, Phase land, Phase recover) {
        public static final Codec<Phases> CODEC = RecordCodecBuilder.create(instance -> instance.group(
                Phase.CODEC.optionalFieldOf("cast", Phase.NONE).forGetter(Phases::cast),
                Phase.CODEC.optionalFieldOf("active", Phase.NONE).forGetter(Phases::active),
                Phase.CODEC.optionalFieldOf("land", Phase.NONE).forGetter(Phases::land),
                Phase.CODEC.optionalFieldOf("recover", Phase.NONE).forGetter(Phases::recover)
        ).apply(instance, Phases::new));

        public Phase get(SpellPhase phase) {
            return switch (phase) {
                case CAST -> cast;
                case ACTIVE -> active;
                case LAND -> land;
                case RECOVER -> recover;
            };
        }

        /** A skill tem fase de queda (espera o projétil)? */
        public boolean lands() {
            return land.ticks() > 0;
        }
    }

    /**
     * Para onde a skill vai. {@code self}: nos pés do conjurador. {@code ground}: o ponto do chão na mira, até
     * {@code range} blocos (mirando o céu, o ponto no alcance cai até o chão). {@code radius} é o raio de projeto
     * da área (zonas, formas "area", efeitos no alvo). {@code lock}: quando a mira trava ({@link Lock}).
     */
    public record Target(TargetType type, float range, float radius, Lock lock) {
        public static final Target SELF = new Target(TargetType.SELF, 0F, 3F, Lock.START);

        public static final Codec<Target> CODEC = RecordCodecBuilder.create(instance -> instance.group(
                TargetType.CODEC.optionalFieldOf("type", TargetType.SELF).forGetter(Target::type),
                Codec.floatRange(0F, 64F).optionalFieldOf("range", 0F).forGetter(Target::range),
                Codec.floatRange(0F, 32F).optionalFieldOf("radius", 3F).forGetter(Target::radius),
                Lock.CODEC.optionalFieldOf("lock", Lock.START).forGetter(Target::lock)
        ).apply(instance, Target::new));
    }

    /**
     * Quando a mira trava. {@code start} (padrão): no começo da conjuração, e a telegrafia já mostra o lugar.
     * {@code release}: quando a skill sai; dá para corrigir a mira conjurando, e a telegrafia aparece na saída e fica até
     * a queda (fase {@code land}) ou o fim da fase ativa.
     */
    public enum Lock implements StringRepresentable {
        START("start"),
        RELEASE("release");

        public static final Codec<Lock> CODEC = StringRepresentable.fromEnum(Lock::values);

        private final String name;

        Lock(String name) {
            this.name = name;
        }

        @Override
        public String getSerializedName() {
            return name;
        }
    }

    public enum TargetType implements StringRepresentable {
        SELF("self"),
        GROUND("ground");

        public static final Codec<TargetType> CODEC = StringRepresentable.fromEnum(TargetType::values);

        private final String name;

        TargetType(String name) {
            this.name = name;
        }

        @Override
        public String getSerializedName() {
            return name;
        }
    }

    /**
     * Aviso no chão durante a conjuração, visível para todos (5.5): uma zona com o efeito {@code fx} no alvo, do
     * tamanho exato da área, que some quando a skill sai ou é interrompida. {@code visible_to} só aceita "all" por
     * enquanto.
     */
    public record Telegraph(ResourceLocation fx, String visibleTo) {
        public static final Codec<Telegraph> CODEC = RecordCodecBuilder.create(instance -> instance.group(
                ResourceLocation.CODEC.fieldOf("fx").forGetter(Telegraph::fx),
                Codec.STRING.optionalFieldOf("visible_to", "all").forGetter(Telegraph::visibleTo)
        ).apply(instance, Telegraph::new));
    }

    /** O que uma skill V2 tem além do comum (nome, ícone, custo, recarga). */
    public record Spec(Target target, Optional<Telegraph> telegraph, Phases phases, List<TimelineEvent> events) {
        /** Só um aperto novo da tecla conta: a skill se segura ou faz outra coisa ao ser usada de novo. */
        public boolean freshPress() {
            return phases.cast().charge().isPresent() || events.stream().anyMatch(e -> e.action()
                    instanceof SpellActions.Projectile p && p.onHit().capture().map(Captures.Spec::recast).orElse(false));
        }
    }
}
