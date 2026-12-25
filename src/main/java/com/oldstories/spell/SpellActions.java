package com.oldstories.spell;

import java.util.List;
import java.util.Optional;

import com.mojang.serialization.Codec;
import com.mojang.serialization.MapCodec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import com.oldstories.combat.melee.DashServer;
import com.oldstories.combat.melee.DashSpec;
import com.oldstories.combat.melee.MeleeStrike;
import com.oldstories.combat.melee.GestureServer;
import com.oldstories.combat.melee.GestureSpec;
import com.oldstories.combat.melee.HurlServer;
import com.oldstories.combat.melee.HurlSpec;
import com.oldstories.combat.melee.LeapServer;
import com.oldstories.combat.melee.LeapSpec;
import com.oldstories.combat.melee.StateSpec;
import com.oldstories.combat.melee.WarriorStates;
import com.oldstories.combat.melee.WindupServer;
import com.oldstories.combat.melee.WindupSpec;
import com.oldstories.combat.melee.SkillStrike;
import com.oldstories.data.TypedRegistry;
import com.oldstories.entity.SpellProjectile;
import com.oldstories.magic.Elements;
import com.oldstories.skill.Element;
import com.oldstories.skill.SkillManager;

import net.minecraft.core.Holder;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.util.Mth;
import net.minecraft.util.StringRepresentable;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.effect.MobEffect;
import net.minecraft.world.effect.MobEffectCategory;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.phys.Vec3;

/**
 * Tipos de evento da linha do tempo (docs/FORJA_EFEITOS_V2.md, 5.3). Cada um consulta a {@link AffectRule}
 * para cada alvo. Os campos "shape", "radius" e "height" escolhem os alvos ({@link Area}).
 *
 * <pre>
 * fx          { "type": "fx", "fx": "oldstories:x", "at": "target", "attach": false, "radius": -1 }
 * damage      { "type": "damage", "shape": "zone", "amount": { "base": 6, "per": { "int": 1.4 } },
 *               "element": "wind", "damage_type": "oldstories:storm", "hit_interval": 4,
 *               "status": { "id": "minecraft:blindness", "chance": 0.15, "ticks": 60, "amplifier": 0 } }
 * pull / push { "type": "pull", "shape": "zone", "strength": [[0, 0.05], [1, 0.25]], "lift": [[0, 0.3], [1, 0]],
 *               "swirl": 0.1, "max_speed": 0.9, "lift_height": [[0, 1], [1, 0.3]],
 *               "forward": [[0, 0.2], [1, 0.2]], "hit_interval": 0 }
 * status      { "type": "status", "shape": "zone", "status": { "id": "minecraft:slowness", "ticks": 30 } }
 * spawn_zone  { "type": "spawn_zone", "fx": "oldstories:x_zone", "at": "target", "radius": -1, "ticks": 0 }
 * move_zone   { "type": "move_zone", "mode": "wander", "speed": 0.08, "turn": 0.12, "range": 12,
 *               "blocked": "turn" }                     parede/buraco: turn, stop ou end (padrão: wander vira, os outros param)
 * projectile  { "type": "projectile", "element": "water", "damage": { "base": 6, "per_int": 1.2 },
 *               "speed": 1.8, "radius": 0, "wet_ticks": 120, "fx": "oldstories:water_jet_flight",
 *               "fx_impact": "oldstories:water_jet_impact" }
 *               "fx" = efeito V2 de voo, preso ao projétil no cliente; com ele, "fx_impact" também é V2 (virado pela face
 *               atingida, com o raio da explosão). Sem "fx": rastro e impacto antigos (V1) por elemento.
 *               "muzzle": [frente, baixo, direita] em blocos a partir do olho (padrão [0, 0, 0] = do olho): sai da mão e
 *               mira no ponto da mira (SpellProjectile.shoot).
 *               "range": alcance em blocos (0 = o padrão de 40 ticks de voo); a vida do projétil é range / speed. É o
 *               número que a árvore de skills vai subir por nível.
 *               "pierce": quantos alvos a mais atravessa (0 = para no primeiro); nunca acerta o mesmo duas vezes.
 *               "fx_pierce": efeito V2 no acerto que atravessa (sem ele, o "fx_impact").
 *               "pierce_falloff": fração do dano perdida a cada alvo atravessado (0 a 1; padrão 0).
 *               "knockback": empurrão a mais no alvo, no sentido do voo (padrão 0; 0,4 é um soco do vanilla).
 *               "arc": { "ticks": [10, 16], "height": [1, 3] }: vai em arco até o ponto-alvo da skill ({@link Arc}), sem "speed".
 *               Numa skill com a fase "land", acertar (chão, parede ou mob) começa essa fase no lugar da queda; o "damage"
 *               do projétil é opcional e só vale para o mob acertado em cheio.
 * shield      { "type": "shield", "amount": { "base": 20, "per": { "int": 4 } }, "duration_ticks": 160,
 *               "fx": "oldstories:x_shell", "fx_hit": "oldstories:x_hit", "fx_break": "oldstories:x_break",
 *               "break_push": { "radius": 3, "strength": [[0, 0.5], [1, 0.15]], "lift": 0.1, "max_speed": 0.5 } }
 *               escudo no conjurador (só jogador); o visual e o empurrão ao quebrar são do {@link ShieldFx}.
 * weapon_strike { "type": "weapon_strike", "strike": {...} }   golpe com a arma na mão ({@link SkillStrike})
 * dash        { "type": "dash", "speed": 0.9, "distance": 5, "strike": {...}, ... }   corrida com golpe no fim
 *               ({@link DashSpec}); os três golpes só com o jogador e com arma de corpo a corpo.
 * windup_strike { "type": "windup_strike", "heavy": 1.3, "body": {...}, ... }   ergue a arma na conjuração e descarrega
 *               no impacto ({@link WindupSpec}); fica no tick 0 da fase "active".
 * gesture     { "type": "gesture", "anim": "oldstories:x", "windup": 20, "beats": [4, 12], ... }   o corpo de uma skill sem
 *               golpe ({@link GestureSpec}); mesmo lugar e mesmas regras do "windup_strike".
 * taunt       { "type": "taunt", "radius": 10, "ticks": 60, "travel": 7, "guard": {...}, ... }   prende o alvo dos mobs em
 *               quem conjurou, conforme a onda chega, e o deixa firme ({@link Taunts}). Só com jogador.
 * blink       { "type": "blink", "distance": 4, "through_mobs": false, ... }   teleporte curto ({@link Blink}); só com jogador.
 * slam        { "type": "slam", "shape": "subject", "delay": 2, "speed": 1, "stun": 10 }   crava no chão e atordoa
 *               ({@link Airborne#slam}).
 * draw_line   { "type": "draw_line", "every": 1, "range": 12, "length": 6, "mark": 3, "amount": {...}, ... }   a câmera risca uma
 *               linha na conjuração (de preferência com "fixed_time" na fase "cast") e ela corta quem cruzou ({@link LeyLine}).
 * swarm       { "type": "swarm", "count": 5, "amount": {...}, "range": 10, "fx": "oldstories:x", ... }   setas em leque que
 *               voam sozinhas, cada uma num mob perto da mira ({@link Swarm}).
 * transform_zone { "type": "transform_zone", "every": 1, "status": "oldstories:burning", "skills": ["oldstories:fireball"],
 *               "fx": "oldstories:x_fire", "mark": "fire", "then": [ eventos ] }   a zona vira outra, uma vez ({@link TransformZone}).
 * Acréscimos do lote do Mago, todos opcionais: "yaw": [0, 25] no "fx" (toca uma vez por ângulo) e "fan": [25, -25] no
 *               "spawn_zone" (abre outras zonas nesses ângulos; um "hit_interval" longo dá um acerto só por mob, e cada uma para
 *               na própria parede; "fan_fx" é o visual delas, sem ele o mesmo); "react": false no "damage" (não dispara reação); "hit_interval" no "status"; a forma
 *               "subject" (o alvo que levou a reação); no "projectile", "status", "status_full", "fx_stick" e "capture" ({@link OnHit},
 *               {@link Captures}); "charge" em phases.cast ({@link CastCharge}); "if" em qualquer evento ({@link TimelineEvent}).
 * state       { "type": "state", "state": "hungry_blade", "ticks": 120, ... }   estado do Guerreiro por uns segundos
 *               ({@link StateSpec}); "hurl" (agarra e joga) está no {@link HurlSpec} e
 *               "anim" (só a animação, solta) e "leap" (salta e cai batendo) no {@link LeapSpec}. Sem conjuração, sai no meio de qualquer coisa, até atordoado.
 * </pre>
 *
 * <p>Raio -1 (padrão) = o raio da skill ("target.radius") ou o da zona. Puxão: as curvas são pela distância ao
 * eixo, normalizada (0 no centro, 1 na borda), em blocos/tick somados à velocidade; "swirl" gira em volta do eixo;
 * "max_speed" limita a velocidade final (ninguém é arremessado pelo mapa); "lift_height" multiplica o "lift" pela
 * altura do alvo na área (0 = chão da zona, 1 = "height"; o lift vem a cada vez que o evento toca e a gravidade tira
 * ~0,08 por tick, então para erguer o lift precisa vencer 0,08 × "every"); a resistência a empurrão do alvo
 * reduz tudo. "forward" soma a direção da skill (a da mira no começo da conjuração), pela mesma distância; "hit_interval"
 * é a cadência por alvo, como no dano (maior que a skill = uma vez só: a onda do Tremor joga cada mob uma vez). Tipo de dano com a tag {@code minecraft:bypasses_cooldown} acerta várias vezes por segundo; a
 * cadência é a do "hit_interval" (por alvo).
 */
public final class SpellActions {
    private SpellActions() {}

    public static final TypedRegistry<SpellAction> REGISTRY = new TypedRegistry<>("Evento de skill", SpellAction::type);

    // --- Peças comuns ---

    public enum Shape implements StringRepresentable {
        /** A zona da skill (posição e raio atuais). Sem zona viva, ninguém. */
        ZONE("zone"),
        /** Cilindro no ponto-alvo da skill. */
        AREA("area"),
        /** Só o conjurador. */
        SELF("self"),
        /** Só o alvo que levou a reação que conjurou a skill ({@code Reaction}). */
        SUBJECT("subject");

        public static final Codec<Shape> CODEC = StringRepresentable.fromEnum(Shape::values);

        private final String name;

        Shape(String name) {
            this.name = name;
        }

        @Override
        public String getSerializedName() {
            return name;
        }
    }

    /** Quem um evento atinge: cilindro de raio {@code radius} (-1 = o da skill/zona) e altura {@code height}. */
    public record Area(Shape shape, float radius, float height) {
        static final MapCodec<Area> MAP_CODEC = RecordCodecBuilder.mapCodec(instance -> instance.group(
                Shape.CODEC.optionalFieldOf("shape", Shape.ZONE).forGetter(Area::shape),
                Codec.floatRange(-1F, 64F).optionalFieldOf("radius", -1F).forGetter(Area::radius),
                Codec.floatRange(0.5F, 64F).optionalFieldOf("height", 4F).forGetter(Area::height)
        ).apply(instance, Area::new));
    }

    /** Status de jogo ({@code MobEffect}) com chance. Nocivo ou não pela categoria do efeito. */
    public record Status(Holder<MobEffect> id, int ticks, int amplifier, float chance) {
        static final Codec<Status> CODEC = RecordCodecBuilder.create(instance -> instance.group(
                BuiltInRegistries.MOB_EFFECT.holderByNameCodec().fieldOf("id").forGetter(Status::id),
                Codec.intRange(1, 72_000).fieldOf("ticks").forGetter(Status::ticks),
                Codec.intRange(0, 255).optionalFieldOf("amplifier", 0).forGetter(Status::amplifier),
                Codec.floatRange(0F, 1F).optionalFieldOf("chance", 1F).forGetter(Status::chance)
        ).apply(instance, Status::new));

        AffectKind kind() {
            return id.value().getCategory() == MobEffectCategory.BENEFICIAL ? AffectKind.BUFF
                    : AffectKind.HARMFUL_STATUS;
        }

        /** Aplica (com a chance) se a regra de afetar deixar. */
        void apply(SkillRun run, LivingEntity target) {
            if (!AffectRule.canAffect(run.caster(), target, kind())) {
                return;
            }
            float effective = chance;
            if (chance < 1F && run.caster().entity() instanceof net.minecraft.server.level.ServerPlayer player) {
                // SOR: a chance de efeito secundário sobe effect_chance% (docs/EQUIPAMENTO.md 3.4)
                effective = Math.min(1F, chance * (1F + com.oldstories.player.PlayerStatsManager.get(player).stats()
                        .get("effect_chance") / 100F));
            }
            if (effective < 1F && run.level().getRandom().nextFloat() >= effective) {
                return;
            }
            target.addEffect(new MobEffectInstance(id, ticks, amplifier, false, true, true), run.caster().entity());
        }
    }

    // --- Tipos ---

    public record Fx(ResourceLocation fx, SkillTimeline.Anchor at, boolean attach, float radius, List<Float> yaw)
            implements SpellAction {
        static final MapCodec<Fx> CODEC = RecordCodecBuilder.mapCodec(instance -> instance.group(
                ResourceLocation.CODEC.fieldOf("fx").forGetter(Fx::fx),
                SkillTimeline.Anchor.CODEC.optionalFieldOf("at", SkillTimeline.Anchor.TARGET).forGetter(Fx::at),
                Codec.BOOL.optionalFieldOf("attach", false).forGetter(Fx::attach),
                Codec.floatRange(-1F, 64F).optionalFieldOf("radius", -1F).forGetter(Fx::radius),
                Codec.floatRange(-180F, 180F).listOf().optionalFieldOf("yaw", List.of(0F)).forGetter(Fx::yaw)
        ).apply(instance, Fx::new));

        @Override
        public String type() {
            return "fx";
        }

        @Override
        public void run(SkillRun run, int index) {
            for (float degrees : yaw) {
                run.playFx(fx, at, attach, radius, SkillRun.turned(run.forward(), degrees), 1F);
            }
            if (attach && at == SkillTimeline.Anchor.CASTER && !yaw.equals(List.of(0F))) {
                run.holdWithCast(fx);
            }
        }
    }

    public record Damage(Area area, Amount amount, Element element, ResourceLocation damageType, int hitInterval,
                         Optional<Status> status, boolean react) implements SpellAction {
        static final MapCodec<Damage> CODEC = RecordCodecBuilder.mapCodec(instance -> instance.group(
                Area.MAP_CODEC.forGetter(Damage::area),
                Amount.CODEC.fieldOf("amount").forGetter(Damage::amount),
                Element.CODEC.optionalFieldOf("element", Element.ARCANE).forGetter(Damage::element),
                ResourceLocation.CODEC.optionalFieldOf("damage_type", SpellDamage.SPELL).forGetter(Damage::damageType),
                Codec.intRange(0, 72_000).optionalFieldOf("hit_interval", 0).forGetter(Damage::hitInterval),
                Status.CODEC.optionalFieldOf("status").forGetter(Damage::status),
                Codec.BOOL.optionalFieldOf("react", true).forGetter(Damage::react)
        ).apply(instance, Damage::new));

        @Override
        public String type() {
            return "damage";
        }

        @Override
        public void run(SkillRun run, int index) {
            float value = amount.value(run.caster()) * run.power();
            if (value <= 0) {
                return;
            }
            DamageSource source = SpellDamage.source(run, damageType, area.shape);
            for (LivingEntity target : run.targets(area, AffectKind.DAMAGE)) {
                if (!run.readyToHit(index, target, hitInterval)) {
                    continue;
                }
                boolean hurt = target.hurt(source, value);
                // Mesmo se o golpe matou, o combo acontece (o lamaçal fica no chão para os outros).
                if (hurt) {
                    if (react) {
                        Elements.onHit(run.caster().entity(), target, element, 0);
                    }
                    status.ifPresent(s -> s.apply(run, target));
                }
            }
        }
    }

    public record Move(boolean outward, Area area, Curve strength, Curve lift, Curve swirl, float maxSpeed,
                       Curve liftHeight, Curve forward, int hitInterval) implements SpellAction {
        static MapCodec<Move> codec(boolean outward) {
            return RecordCodecBuilder.mapCodec(instance -> instance.group(
                    Area.MAP_CODEC.forGetter(Move::area),
                    Curve.CODEC.optionalFieldOf("strength", Curve.constant(0.1F)).forGetter(Move::strength),
                    Curve.CODEC.optionalFieldOf("lift", Curve.ZERO).forGetter(Move::lift),
                    Curve.CODEC.optionalFieldOf("swirl", Curve.ZERO).forGetter(Move::swirl),
                    Codec.floatRange(0F, 4F).optionalFieldOf("max_speed", 0.9F).forGetter(Move::maxSpeed),
                    Curve.CODEC.optionalFieldOf("lift_height", Curve.constant(1F)).forGetter(Move::liftHeight),
                    Curve.CODEC.optionalFieldOf("forward", Curve.ZERO).forGetter(Move::forward),
                    Codec.intRange(0, 72_000).optionalFieldOf("hit_interval", 0).forGetter(Move::hitInterval)
            ).apply(instance, (area, strength, lift, swirl, max, lh, fw, hi) ->
                    new Move(outward, area, strength, lift, swirl, max, lh, fw, hi)));
        }

        @Override
        public String type() {
            return outward ? "push" : "pull";
        }

        @Override
        public void run(SkillRun run, int index) {
            for (SkillRun.Reach reach : run.reaches(area)) {
                move(run, index, reach.center(), reach.radius(), reach.forward(), area.shape == Shape.SELF
                        || area.shape == Shape.SUBJECT ? run.targets(area, AffectKind.MOVE)
                        : run.within(reach, area.height(), AffectKind.MOVE));
            }
        }

        private void move(SkillRun run, int index, Vec3 center, float radius, Vec3 ahead, List<LivingEntity> targets) {
            for (LivingEntity target : targets) {
                if (!run.readyToHit(index, target, hitInterval)) {
                    continue;
                }
                double dx = center.x - target.getX();
                double dz = center.z - target.getZ();
                double dist = Math.sqrt(dx * dx + dz * dz);
                float x = (float) Math.min(1.0, dist / radius);
                Vec3 inward = dist < 1.0E-3 ? Vec3.ZERO : new Vec3(dx / dist, 0, dz / dist);
                Vec3 radial = outward ? inward.scale(-1) : inward;
                Vec3 tangent = new Vec3(-inward.z, 0, inward.x);
                // Altura relativa na área (0 no chão da zona, 1 no topo): "lift_height" multiplica o lift, para quem
                // é erguido flutuar numa altura (onde lift × lift_height empata com a gravidade) em vez de sair pelo
                // topo da área e cair.
                float up = (float) Mth.clamp((target.getY() - center.y) / Math.max(0.5F, area.height()), 0, 1);
                Vec3 add = radial.scale(strength.at(x)).add(tangent.scale(swirl.at(x)))
                        .add(ahead.scale(forward.at(x)))
                        .add(0, lift.at(x) * liftHeight.at(up), 0);
                double resist = target.getAttributeValue(Attributes.KNOCKBACK_RESISTANCE);
                add = add.scale(Math.max(0.0, 1.0 - resist));
                if (add.lengthSqr() < 1.0E-8) {
                    continue;
                }
                Vec3 v = target.getDeltaMovement().add(add);
                double horizontal = Math.sqrt(v.x * v.x + v.z * v.z);
                if (horizontal > maxSpeed) {
                    v = new Vec3(v.x * maxSpeed / horizontal, v.y, v.z * maxSpeed / horizontal);
                }
                v = new Vec3(v.x, Math.max(-maxSpeed * 2, Math.min(maxSpeed, v.y)), v.z);
                target.setDeltaMovement(v);
                // O movimento do jogador é do cliente: hurtMarked faz o jogo mandar a velocidade nova (como no
                // empurrão de golpe). Em mob, também atualiza os clientes na hora.
                target.hurtMarked = true;
                target.hasImpulse = true;
                if (add.y > 0) {
                    // Quem é erguido cai só da altura em que foi solto.
                    target.resetFallDistance();
                }
            }
        }
    }

    public record ApplyStatus(Area area, Status status, int hitInterval) implements SpellAction {
        static final MapCodec<ApplyStatus> CODEC = RecordCodecBuilder.mapCodec(instance -> instance.group(
                Area.MAP_CODEC.forGetter(ApplyStatus::area),
                Status.CODEC.fieldOf("status").forGetter(ApplyStatus::status),
                Codec.intRange(0, 72_000).optionalFieldOf("hit_interval", 0).forGetter(ApplyStatus::hitInterval)
        ).apply(instance, ApplyStatus::new));

        @Override
        public String type() {
            return "status";
        }

        @Override
        public void run(SkillRun run, int index) {
            for (LivingEntity target : run.targets(area, status.kind())) {
                if (run.readyToHit(index, target, hitInterval)) {
                    status.apply(run, target);
                }
            }
        }
    }

    public record SpawnZone(ResourceLocation fx, SkillTimeline.Anchor at, float radius, int ticks, List<Float> fan,
                            Optional<ResourceLocation> fanFx)
            implements SpellAction {
        static final MapCodec<SpawnZone> CODEC = RecordCodecBuilder.mapCodec(instance -> instance.group(
                ResourceLocation.CODEC.fieldOf("fx").forGetter(SpawnZone::fx),
                SkillTimeline.Anchor.CODEC.optionalFieldOf("at", SkillTimeline.Anchor.TARGET).forGetter(SpawnZone::at),
                Codec.floatRange(-1F, 64F).optionalFieldOf("radius", -1F).forGetter(SpawnZone::radius),
                Codec.intRange(0, 72_000).optionalFieldOf("ticks", 0).forGetter(SpawnZone::ticks),
                Codec.floatRange(-180F, 180F).listOf().optionalFieldOf("fan", List.of()).forGetter(SpawnZone::fan),
                ResourceLocation.CODEC.optionalFieldOf("fan_fx").forGetter(SpawnZone::fanFx)
        ).apply(instance, SpawnZone::new));

        @Override
        public String type() {
            return "spawn_zone";
        }

        @Override
        public void run(SkillRun run, int index) {
            run.spawnZone(fx, at, radius, ticks);
            run.spawnFan(fanFx.orElse(fx), fan);
        }
    }

    /**
     * A zona vira outra, uma vez por conjuração, quando há alguém com {@code status} dentro dela ou quando encosta numa zona
     * viva de uma das {@code skills}: troca o visual (lugar, tempo e movimento continuam), levanta a marca {@code mark} (o
     * {@code "if"} dos eventos) e roda os eventos {@code then} na hora.
     */
    public record TransformZone(Optional<Holder<MobEffect>> status, List<ResourceLocation> skills, ResourceLocation fx,
                                String mark, float height, List<SpellAction> then) implements SpellAction {
        static final MapCodec<TransformZone> CODEC = RecordCodecBuilder.mapCodec(instance -> instance.group(
                BuiltInRegistries.MOB_EFFECT.holderByNameCodec().optionalFieldOf("status").forGetter(TransformZone::status),
                ResourceLocation.CODEC.listOf().optionalFieldOf("skills", List.of()).forGetter(TransformZone::skills),
                ResourceLocation.CODEC.fieldOf("fx").forGetter(TransformZone::fx),
                Codec.STRING.fieldOf("mark").forGetter(TransformZone::mark),
                Codec.floatRange(0.5F, 64F).optionalFieldOf("height", 4F).forGetter(TransformZone::height),
                Codec.lazyInitialized(() -> SpellActions.CODEC).listOf().optionalFieldOf("then", List.of())
                        .forGetter(TransformZone::then)
        ).apply(instance, TransformZone::new));

        @Override
        public String type() {
            return "transform_zone";
        }

        @Override
        public void run(SkillRun run, int index) {
            if (run.zone() == null || run.marked(mark)) {
                return;
            }
            boolean lit = status.isPresent() && run.targets(new Area(Shape.ZONE, -1F, height), AffectKind.DAMAGE).stream()
                    .anyMatch(target -> target.hasEffect(status.get()));
            if (!lit && !SkillRuns.zoneTouches(skills, run.level(), run.zone().position(), run.zone().getRadius())) {
                return;
            }
            run.mark(mark);
            run.swapZone(fx);
            for (int i = 0; i < then.size(); i++) {
                then.get(i).run(run, (index + 1) * 1000 + i);
            }
        }
    }

    /**
     * Movimento da zona, até outro {@code move_zone} mudar. "straight": para a frente da skill; "wander": errante,
     * com curvas sorteadas pela semente da skill (até {@code turn} radianos por tick); "follow": vai até o alvo
     * afetável mais perto dentro de {@code range}; "stop": para.
     */
    public record MoveZone(Motion mode, float speed, float turn, float range, Optional<Blocked> blocked)
            implements SpellAction {
        static final MapCodec<MoveZone> CODEC = RecordCodecBuilder.mapCodec(instance -> instance.group(
                Motion.CODEC.optionalFieldOf("mode", Motion.STRAIGHT).forGetter(MoveZone::mode),
                Codec.floatRange(0F, 2F).optionalFieldOf("speed", 0.08F).forGetter(MoveZone::speed),
                Codec.floatRange(0F, 1F).optionalFieldOf("turn", 0.12F).forGetter(MoveZone::turn),
                Codec.floatRange(0F, 64F).optionalFieldOf("range", 12F).forGetter(MoveZone::range),
                Blocked.CODEC.optionalFieldOf("blocked").forGetter(MoveZone::blocked)
        ).apply(instance, MoveZone::new));

        /** O que fazer em parede ou buraco fundo; sem o campo, o errante vira e os outros param. */
        public Blocked onBlocked() {
            return blocked.orElse(mode == Motion.WANDER ? Blocked.TURN : Blocked.STOP);
        }

        @Override
        public String type() {
            return "move_zone";
        }

        @Override
        public void run(SkillRun run, int index) {
            run.setMotion(this);
        }
    }

    /** Zona que esbarra em parede ou buraco: vira para outro lado, para ali, ou se desfaz (toca a saída). */
    public enum Blocked implements StringRepresentable {
        TURN("turn"),
        STOP("stop"),
        END("end");

        public static final Codec<Blocked> CODEC = StringRepresentable.fromEnum(Blocked::values);

        private final String name;

        Blocked(String name) {
            this.name = name;
        }

        @Override
        public String getSerializedName() {
            return name;
        }
    }

    public enum Motion implements StringRepresentable {
        STRAIGHT("straight"),
        WANDER("wander"),
        FOLLOW("follow"),
        STOP("stop");

        public static final Codec<Motion> CODEC = StringRepresentable.fromEnum(Motion::values);

        private final String name;

        Motion(String name) {
            this.name = name;
        }

        @Override
        public String getSerializedName() {
            return name;
        }
    }

    /**
     * Voo em arco. {@code ticks} e {@code height} são [de perto, no alcance máximo ("range")]: a duração do voo e a altura
     * do topo do arco acima da reta, em blocos. Sob teto baixo o arco se achata ({@code SpellProjectile.lob}).
     */
    public record Arc(List<Integer> ticks, List<Float> height) {
        static final Codec<Arc> CODEC = RecordCodecBuilder.create(instance -> instance.group(
                Codec.intRange(1, 200).listOf(2, 2).fieldOf("ticks").forGetter(Arc::ticks),
                Codec.floatRange(0F, 32F).listOf(2, 2).fieldOf("height").forGetter(Arc::height)
        ).apply(instance, Arc::new));
    }

    /**
     * O que o projétil faz além de ferir: {@code status} em cada mob que ele fere, {@code status_full} só na carga cheia
     * ({@link CastCharge}), {@code fx_stick} preso ao mob em que ele para (no lugar do {@code fx_impact}) e {@code capture}
     * ({@link Captures}).
     */
    public record OnHit(Optional<Status> status, Optional<Status> statusFull, Optional<ResourceLocation> fxStick,
                        Optional<Captures.Spec> capture) {
        static final MapCodec<OnHit> MAP_CODEC = RecordCodecBuilder.mapCodec(instance -> instance.group(
                Status.CODEC.optionalFieldOf("status").forGetter(OnHit::status),
                Status.CODEC.optionalFieldOf("status_full").forGetter(OnHit::statusFull),
                ResourceLocation.CODEC.optionalFieldOf("fx_stick").forGetter(OnHit::fxStick),
                Captures.Spec.CODEC.optionalFieldOf("capture").forGetter(OnHit::capture)
        ).apply(instance, OnHit::new));

        SpellProjectile.Extras extras(SkillRun run) {
            return new SpellProjectile.Extras(run.fxScale(), fxStick.orElse(null),
                    capture.map(spec -> Captures.catcher(run, spec)).orElse(null), target -> {
                        status.ifPresent(s -> s.apply(run, target));
                        if (run.fullCharge()) {
                            statusFull.ifPresent(s -> s.apply(run, target));
                        }
                    });
        }
    }

    /** Projétil: sai na direção da mira ou, com {@code arc}, em arco até o ponto-alvo. */
    public record Projectile(Element element, Amount damage, float speed, float radius, int wetTicks,
                             Optional<ResourceLocation> fxImpact, Optional<ResourceLocation> fx, Vec3 muzzle, float range,
                             int pierce, Optional<ResourceLocation> fxPierce, float pierceFalloff, float knockback,
                             Optional<Arc> arc, OnHit onHit)
            implements SpellAction {
        static final MapCodec<Projectile> CODEC = RecordCodecBuilder.mapCodec(instance -> instance.group(
                Element.CODEC.optionalFieldOf("element", Element.ARCANE).forGetter(Projectile::element),
                Amount.CODEC.optionalFieldOf("damage", Amount.fixed(0F)).forGetter(Projectile::damage),
                Codec.floatRange(0.1F, 10F).optionalFieldOf("speed", 1.5F).forGetter(Projectile::speed),
                Codec.floatRange(0F, 16F).optionalFieldOf("radius", 0F).forGetter(Projectile::radius),
                Codec.intRange(0, 72_000).optionalFieldOf("wet_ticks", 0).forGetter(Projectile::wetTicks),
                ResourceLocation.CODEC.optionalFieldOf("fx_impact").forGetter(Projectile::fxImpact),
                ResourceLocation.CODEC.optionalFieldOf("fx").forGetter(Projectile::fx),
                Vec3.CODEC.optionalFieldOf("muzzle", Vec3.ZERO).forGetter(Projectile::muzzle),
                Codec.floatRange(0F, 256F).optionalFieldOf("range", 0F).forGetter(Projectile::range),
                Codec.intRange(0, 16).optionalFieldOf("pierce", 0).forGetter(Projectile::pierce),
                ResourceLocation.CODEC.optionalFieldOf("fx_pierce").forGetter(Projectile::fxPierce),
                Codec.floatRange(0F, 1F).optionalFieldOf("pierce_falloff", 0F).forGetter(Projectile::pierceFalloff),
                Codec.floatRange(0F, 4F).optionalFieldOf("knockback", 0F).forGetter(Projectile::knockback),
                Arc.CODEC.optionalFieldOf("arc").forGetter(Projectile::arc),
                OnHit.MAP_CODEC.forGetter(Projectile::onHit)
        ).apply(instance, Projectile::new));

        @Override
        public String type() {
            return "projectile";
        }

        @Override
        public void run(SkillRun run, int index) {
            if (arc.isPresent()) {
                SpellProjectile.lob(run.caster().entity(), run.target(), damage.value(run.caster()) * run.power(), radius, element,
                        wetTicks, fxImpact.orElse(null), fx.orElse(null), run.projectileSeed(), muzzle, range, arc.get(),
                        run.landingListener(), onHit.extras(run));
                return;
            }
            SpellProjectile.shoot(run.caster().entity(), damage.value(run.caster()) * run.power(), radius, speed, element, wetTicks,
                    fxImpact.orElse(null), fx.orElse(null), run.projectileSeed(), muzzle, range * run.rangeScale(), pierce,
                    fxPierce.orElse(null), pierceFalloff, knockback, run.landingListener(), onHit.extras(run));
        }
    }

    /** Escudo que absorve dano no conjurador (jogador). O que ele mostra e faz ao quebrar: {@link ShieldFx}. */
    public record Shield(Amount amount, int durationTicks, ShieldFx visual) implements SpellAction {
        static final MapCodec<Shield> CODEC = RecordCodecBuilder.mapCodec(instance -> instance.group(
                Amount.CODEC.fieldOf("amount").forGetter(Shield::amount),
                Codec.intRange(1, 72_000).fieldOf("duration_ticks").forGetter(Shield::durationTicks),
                ShieldFx.MAP_CODEC.forGetter(Shield::visual)
        ).apply(instance, Shield::new));

        @Override
        public String type() {
            return "shield";
        }

        @Override
        public void run(SkillRun run, int index) {
            if (run.caster().entity() instanceof ServerPlayer player) {
                SkillManager.applyShield(player, amount.value(run.caster()), durationTicks, visual);
            }
        }
    }

    /** O golpe da arma na mão, virado para a mira de agora ({@link SkillStrike}). */
    public record WeaponStrike(SkillStrike strike) implements SpellAction {
        static final MapCodec<WeaponStrike> CODEC = SkillStrike.CODEC.fieldOf("strike")
                .xmap(WeaponStrike::new, WeaponStrike::strike);

        @Override
        public String type() {
            return "weapon_strike";
        }

        @Override
        public boolean needsWeapon() {
            return true;
        }

        @Override
        public void run(SkillRun run, int index) {
            if (run.caster().entity() instanceof ServerPlayer player) {
                MeleeStrike.skillStrike(player, strike, player.getYRot(), player.getXRot());
            }
        }
    }

    /** Corre em linha reta e golpeia no fim ({@link DashSpec}). */
    public record Dash(DashSpec spec) implements SpellAction {
        static final MapCodec<Dash> CODEC = DashSpec.MAP_CODEC.xmap(Dash::new, Dash::spec);

        @Override
        public String type() {
            return "dash";
        }

        @Override
        public boolean needsWeapon() {
            return true;
        }

        @Override
        public boolean needsShield() {
            return spec.needsShield();
        }

        @Override
        public void run(SkillRun run, int index) {
            if (run.caster().entity() instanceof ServerPlayer player) {
                DashServer.start(player, spec, run.forward());
            }
        }
    }

    /** Ergue a arma na conjuração e descarrega no impacto ({@link WindupSpec}); fica no tick 0 da fase ativa. */
    public record WindupStrike(WindupSpec spec) implements SpellAction {
        static final MapCodec<WindupStrike> CODEC = WindupSpec.MAP_CODEC.xmap(WindupStrike::new, WindupStrike::spec);

        @Override
        public String type() {
            return "windup_strike";
        }

        @Override
        public boolean needsWeapon() {
            return true;
        }

        @Override
        public boolean needsShield() {
            return spec.shield().isPresent();
        }

        @Override
        public void prepare(SkillRun run, int castTicks) {
            if (run.caster().entity() instanceof ServerPlayer player) {
                WindupServer.prepare(player, spec, run, castTicks);
            }
        }

        @Override
        public void canceled(SkillRun run) {
            if (run.caster().entity() instanceof ServerPlayer player) {
                WindupServer.canceled(player, run);
            }
        }

        @Override
        public void run(SkillRun run, int index) {
            if (run.caster().entity() instanceof ServerPlayer player) {
                WindupServer.release(player, run);
            }
        }
    }

    /** O corpo de uma skill sem golpe ({@link GestureSpec}); fica no tick 0 da fase ativa. */
    public record Gesture(GestureSpec spec) implements SpellAction {
        static final MapCodec<Gesture> CODEC = GestureSpec.MAP_CODEC.xmap(Gesture::new, Gesture::spec);

        @Override
        public String type() {
            return "gesture";
        }

        @Override
        public boolean needsWeapon() {
            return true;
        }

        @Override
        public void prepare(SkillRun run, int castTicks) {
            if (run.caster().entity() instanceof ServerPlayer player) {
                GestureServer.prepare(player, spec, run, castTicks);
            }
        }

        @Override
        public void canceled(SkillRun run) {
            if (run.caster().entity() instanceof ServerPlayer player) {
                GestureServer.canceled(player, run);
            }
        }

        @Override
        public void run(SkillRun run, int index) {
            if (run.caster().entity() instanceof ServerPlayer player) {
                GestureServer.release(player, run);
            }
        }
    }

    /** Provoca os mobs em volta, conforme a onda chega ({@link Taunts}). */
    public record Taunt(Taunts.Spec spec) implements SpellAction {
        static final MapCodec<Taunt> CODEC = Taunts.Spec.MAP_CODEC.xmap(Taunt::new, Taunt::spec);

        @Override
        public String type() {
            return "taunt";
        }

        @Override
        public void run(SkillRun run, int index) {
            if (run.caster().entity() instanceof ServerPlayer player) {
                Taunts.start(player, spec, run);
            }
        }
    }

    /** Um estado do Guerreiro por uns segundos ({@link StateSpec}). */
    public record State(StateSpec spec) implements SpellAction {
        static final MapCodec<State> CODEC = StateSpec.MAP_CODEC.xmap(State::new, State::spec);

        @Override
        public String type() {
            return "state";
        }

        @Override
        public boolean loose() {
            return true;
        }

        @Override
        public void run(SkillRun run, int index) {
            if (run.caster().entity() instanceof ServerPlayer player) {
                WarriorStates.start(player, spec);
            }
        }
    }

    /** Uma animação do corpo que não prende nada (o pisão do Inabalável): golpe ou passo a cobre. */
    public record Anim(com.oldstories.combat.melee.SkillAnim anim) implements SpellAction {
        static final MapCodec<Anim> CODEC = com.oldstories.combat.melee.SkillAnim.CODEC.fieldOf("anim").xmap(Anim::new, Anim::anim);

        @Override
        public String type() {
            return "anim";
        }

        @Override
        public boolean loose() {
            return true;
        }

        @Override
        public void run(SkillRun run, int index) {
            //  no meio de outra skill do corpo, a animação dela continua
            if (run.caster().entity() instanceof ServerPlayer player && !com.oldstories.combat.melee.MeleeServer.locked(player)) {
                net.neoforged.neoforge.network.PacketDistributor.sendToPlayersTrackingEntityAndSelf(player,
                        new com.oldstories.network.SkillAnimPayload(player.getId(), java.util.Optional.of(anim), 0, 0F, 0F));
            }
        }
    }

    /** Salta até o ponto mirado e cai batendo em volta ({@link LeapSpec}). */
    public record Leap(LeapSpec spec) implements SpellAction {
        static final MapCodec<Leap> CODEC = LeapSpec.MAP_CODEC.xmap(Leap::new, Leap::spec);

        @Override
        public String type() {
            return "leap";
        }

        @Override
        public boolean needsWeapon() {
            return true;
        }

        @Override
        public void run(SkillRun run, int index) {
            if (run.caster().entity() instanceof ServerPlayer player) {
                LeapServer.start(player, spec, run.skillId(), run.target());
            }
        }
    }

    /** Agarra o mob da frente e o joga ({@link HurlSpec}). */
    public record Hurl(HurlSpec spec) implements SpellAction {
        static final MapCodec<Hurl> CODEC = HurlSpec.MAP_CODEC.xmap(Hurl::new, Hurl::spec);

        @Override
        public String type() {
            return "hurl";
        }

        @Override
        public boolean needsWeapon() {
            return true;
        }

        @Override
        public java.util.Optional<net.minecraft.network.chat.Component> blocker(ServerPlayer player) {
            return HurlServer.candidate(player, spec) != null ? java.util.Optional.empty()
                    : java.util.Optional.of(net.minecraft.network.chat.Component.translatable("message.oldstories.skill.no_grab"));
        }

        @Override
        public void run(SkillRun run, int index) {
            if (run.caster().entity() instanceof ServerPlayer player) {
                HurlServer.start(player, spec);
            }
        }
    }

    /** Teleporte curto na direção das teclas de andar ({@link Blink}). */
    public record BlinkStep(Blink.Spec spec) implements SpellAction {
        static final MapCodec<BlinkStep> CODEC = Blink.Spec.MAP_CODEC.xmap(BlinkStep::new, BlinkStep::spec);

        @Override
        public String type() {
            return "blink";
        }

        @Override
        public java.util.Optional<net.minecraft.network.chat.Component> blocker(ServerPlayer player) {
            return Blink.destination(player, spec) != null ? java.util.Optional.empty()
                    : java.util.Optional.of(net.minecraft.network.chat.Component.translatable("message.oldstories.skill.no_room"));
        }

        @Override
        public void run(SkillRun run, int index) {
            if (run.caster().entity() instanceof ServerPlayer player) {
                Blink.run(player, spec);
            }
        }
    }

    /** Crava os alvos no chão e os atordoa ({@link Airborne#slam}). */
    public record Slam(Area area, int delay, float speed, int stun) implements SpellAction {
        static final MapCodec<Slam> CODEC = RecordCodecBuilder.mapCodec(instance -> instance.group(
                Area.MAP_CODEC.forGetter(Slam::area),
                Codec.intRange(0, 200).optionalFieldOf("delay", 0).forGetter(Slam::delay),
                Codec.floatRange(0.1F, 4F).optionalFieldOf("speed", 1F).forGetter(Slam::speed),
                Codec.intRange(0, 1200).optionalFieldOf("stun", 0).forGetter(Slam::stun)
        ).apply(instance, Slam::new));

        @Override
        public String type() {
            return "slam";
        }

        @Override
        public void run(SkillRun run, int index) {
            for (LivingEntity target : run.targets(area, AffectKind.HARMFUL_STATUS)) {
                Airborne.slam(target, delay, speed, stun);
            }
        }
    }

    static {
        REGISTRY.register("blink", BlinkStep.CODEC);
        REGISTRY.register("slam", Slam.CODEC);
        REGISTRY.register("draw_line", LeyLine.CODEC);
        REGISTRY.register("swarm", Swarm.CODEC);
        REGISTRY.register("transform_zone", TransformZone.CODEC);
        REGISTRY.register("fx", Fx.CODEC);
        REGISTRY.register("damage", Damage.CODEC);
        REGISTRY.register("pull", Move.codec(false));
        REGISTRY.register("push", Move.codec(true));
        REGISTRY.register("status", ApplyStatus.CODEC);
        REGISTRY.register("spawn_zone", SpawnZone.CODEC);
        REGISTRY.register("move_zone", MoveZone.CODEC);
        REGISTRY.register("projectile", Projectile.CODEC);
        REGISTRY.register("shield", Shield.CODEC);
        REGISTRY.register("weapon_strike", WeaponStrike.CODEC);
        REGISTRY.register("dash", Dash.CODEC);
        REGISTRY.register("windup_strike", WindupStrike.CODEC);
        REGISTRY.register("gesture", Gesture.CODEC);
        REGISTRY.register("taunt", Taunt.CODEC);
        REGISTRY.register("state", State.CODEC);
        REGISTRY.register("hurl", Hurl.CODEC);
        REGISTRY.register("leap", Leap.CODEC);
        REGISTRY.register("anim", Anim.CODEC);
    }

    public static final Codec<SpellAction> CODEC = REGISTRY.codec();
}
