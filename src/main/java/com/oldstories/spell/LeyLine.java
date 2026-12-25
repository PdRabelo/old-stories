package com.oldstories.spell;

import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.Optional;
import java.util.UUID;

import javax.annotation.Nullable;

import com.mojang.serialization.Codec;
import com.mojang.serialization.MapCodec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import com.oldstories.OldStories;
import com.oldstories.combat.melee.Openings;
import com.oldstories.combat.melee.SkillStrike;
import com.oldstories.fx.FxNet;
import com.oldstories.magic.Elements;
import com.oldstories.network.LeyDrawnPayload;
import com.oldstories.network.LeyLinePayload;
import com.oldstories.skill.Element;

import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.util.Mth;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.level.ClipContext;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.HitResult;
import net.minecraft.world.phys.Vec3;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.event.entity.player.PlayerEvent;
import net.neoforged.neoforge.network.PacketDistributor;

/**
 * Evento {@code draw_line}: na conjuração, a câmera do jogador risca uma linha no mundo ({@link LeyTrace}, no cliente dele);
 * na saída, a linha corta quem ela cruzou, uma vez cada. Vai no tick 0 da fase {@code active}, com {@code "every": 1}: é ele
 * que conta os ticks até o corte.
 *
 * <p>O cliente manda a linha pronta e os mobs cruzados; aqui se confere o alcance, a direção, a visão e a regra de afetar. Se o
 * risco não chega em {@code wait} ticks (rede ruim, conjurador que não é jogador), sai o corte de câmera parada.
 *
 * <p>{@code combo}: o corte cobra quem está aberto e deixa aberto de novo ({@link Openings}); o segundo corte não.
 *
 * <p>Visual: {@code fx_mark} no ponto mirado, para todos, quando a skill começa; {@code fx_pen} e {@code fx_draw} só no cliente
 * de quem risca; {@code fx_lock}, {@code fx_cut} e o do segundo corte para todos, com a linha em {@code sources}; {@code fx_hit}
 * em cada mob, com um pedaço dela.
 */
@EventBusSubscriber(modid = OldStories.MODID)
public record LeyLine(LeyTrace.Spec spec, int cut, int hold, Amount amount, Element element, Optional<SpellActions.Status> status,
                      SkillStrike.Combo combo, Optional<Echo> echo, Optional<ResourceLocation> markFx, Optional<ResourceLocation> penFx,
                      Optional<ResourceLocation> drawFx, Optional<ResourceLocation> lockFx, Optional<ResourceLocation> cutFx,
                      Optional<ResourceLocation> hitFx) implements SpellAction {

    /** O segundo corte: {@code delay} ticks depois de a linha travar, com {@code power} do dano. */
    public record Echo(int delay, float power, Optional<ResourceLocation> fx) {
        static final Codec<Echo> CODEC = RecordCodecBuilder.create(instance -> instance.group(
                Codec.intRange(1, 200).fieldOf("delay").forGetter(Echo::delay),
                Codec.floatRange(0F, 4F).fieldOf("power").forGetter(Echo::power),
                ResourceLocation.CODEC.optionalFieldOf("fx").forGetter(Echo::fx)
        ).apply(instance, Echo::new));
    }

    static final MapCodec<LeyLine> CODEC = RecordCodecBuilder.mapCodec(instance -> instance.group(
            LeyTrace.Spec.CODEC.forGetter(LeyLine::spec),
            Codec.intRange(0, 100).optionalFieldOf("cut", 3).forGetter(LeyLine::cut),
            Codec.intRange(0, 40).optionalFieldOf("wait", 8).forGetter(LeyLine::hold),
            Amount.CODEC.fieldOf("amount").forGetter(LeyLine::amount),
            Element.CODEC.optionalFieldOf("element", Element.ARCANE).forGetter(LeyLine::element),
            SpellActions.Status.CODEC.optionalFieldOf("status").forGetter(LeyLine::status),
            SkillStrike.Combo.CODEC.optionalFieldOf("combo", SkillStrike.Combo.NONE).forGetter(LeyLine::combo),
            Echo.CODEC.optionalFieldOf("echo").forGetter(LeyLine::echo),
            ResourceLocation.CODEC.optionalFieldOf("fx_mark").forGetter(LeyLine::markFx),
            ResourceLocation.CODEC.optionalFieldOf("fx_pen").forGetter(LeyLine::penFx),
            ResourceLocation.CODEC.optionalFieldOf("fx_draw").forGetter(LeyLine::drawFx),
            ResourceLocation.CODEC.optionalFieldOf("fx_lock").forGetter(LeyLine::lockFx),
            ResourceLocation.CODEC.optionalFieldOf("fx_cut").forGetter(LeyLine::cutFx),
            ResourceLocation.CODEC.optionalFieldOf("fx_hit").forGetter(LeyLine::hitFx)
    ).apply(instance, LeyLine::new));

    /** Folgas da conferência: o alvo e o jogador andaram enquanto o pacote vinha. */
    private static final double SLACK_RANGE = 2.5;
    private static final double SLACK_BODY = 1.2;
    /** Meio comprimento do talho no corpo. */
    private static final double HIT_HALF = 0.75;

    /** O risco que cada jogador está fazendo. */
    private static final Map<UUID, Cast> OPEN = new HashMap<>();
    private static int nextId;

    private static final class Cast {
        final int id = ++nextId;
        @Nullable LeyDrawnPayload drawn;
        /** Ticks esperando o risco, já na fase ativa. */
        int waited;
        /** Ticks desde que a linha travou (-1 = ainda não). */
        int since = -1;
        LeyTrace.Line line = new LeyTrace.Line(List.of(), List.of());
        Vec3 origin = Vec3.ZERO;
    }

    @Override
    public String type() {
        return "draw_line";
    }

    @Override
    public boolean showsCast() {
        return markFx.isPresent();
    }

    @Override
    public void prepare(SkillRun run, int castTicks) {
        Cast cast = new Cast();
        run.remember(this, cast);
        LivingEntity caster = run.caster().entity();
        Vec3 eye = caster.getEyePosition();
        Vec3 look = caster.getLookAngle();
        LeyTrace.Sample aimed = LeyTrace.look(caster, eye, look, LeyTrace.targets(caster, spec.range()), spec, 1F);
        double at = aimed.mob() >= 0 ? aimed.hit() + spec.margin() : Mth.clamp(aimed.wall() - 0.1, 0.5, spec.far());
        markFx.ifPresent(fx -> FxNet.play(run.level(), fx, eye.add(look.scale(at)), look, 0F, null, caster, List.of()));
        if (caster instanceof ServerPlayer player && castTicks > spec.mark()) {
            OPEN.put(player.getUUID(), cast);
            PacketDistributor.sendToPlayer(player, new LeyLinePayload(cast.id, Optional.of(spec), castTicks, penFx, drawFx));
        }
    }

    @Override
    public void canceled(SkillRun run) {
        if (run.recall(this) instanceof Cast cast) {
            close(run, cast);
        }
    }

    /** Ninguém mais espera este risco: o desenho local some. */
    private static void close(SkillRun run, Cast cast) {
        if (run.caster().entity() instanceof ServerPlayer player && OPEN.remove(player.getUUID(), cast)) {
            PacketDistributor.sendToPlayer(player, LeyLinePayload.end(cast.id));
        }
    }

    /** O jogador saiu do servidor. */
    @SubscribeEvent
    public static void onLogout(PlayerEvent.PlayerLoggedOutEvent event) {
        OPEN.remove(event.getEntity().getUUID());
    }

    /** O risco chegou do cliente. */
    public static void receive(ServerPlayer player, LeyDrawnPayload drawn) {
        Cast cast = OPEN.get(player.getUUID());
        if (cast != null && cast.id == drawn.id()) {
            cast.drawn = drawn;
        }
    }

    @Override
    public void run(SkillRun run, int index) {
        if (!(run.recall(this) instanceof Cast cast)) {
            return;
        }
        if (cast.since < 0) {
            boolean waiting = run.caster().entity() instanceof ServerPlayer player && OPEN.get(player.getUUID()) == cast;
            if (waiting && cast.drawn == null && cast.waited++ < hold) {
                return;
            }
            lock(run, cast);
        } else {
            cast.since++;
        }
        if (cast.since == cut) {
            play(run, cast, cutFx);
        }
        for (LeyTrace.Cross cross : cast.line.crossed()) {
            if (cast.since == cut + Math.round(cross.at())) {       // o corte leva um tick para correr a linha
                strike(run, cast, cross, 1F, combo);
            }
        }
        if (echo.isPresent() && cast.since == echo.get().delay()) {
            play(run, cast, echo.get().fx());
            for (LeyTrace.Cross cross : cast.line.crossed()) {
                strike(run, cast, cross, echo.get().power(), SkillStrike.Combo.NONE);   // não gasta a abertura que o corte deixou
            }
        }
    }

    private void lock(SkillRun run, Cast cast) {
        LivingEntity caster = run.caster().entity();
        LeyTrace.Line line = cast.drawn == null ? null : checked(run, cast.drawn);
        if (line == null) {
            LeyTrace.Line still = LeyTrace.finish(caster, null, spec, 1F);
            line = new LeyTrace.Line(still.resampled(LeyDrawnPayload.MAX_POINTS), still.crossed());
        }
        cast.line = line;
        cast.since = 0;
        Vec3 sum = Vec3.ZERO;
        for (Vec3 p : line.points()) {
            sum = sum.add(p);
        }
        cast.origin = line.points().isEmpty() ? caster.getEyePosition() : sum.scale(1.0 / line.points().size());
        play(run, cast, lockFx);
        close(run, cast);
    }

    private void play(SkillRun run, Cast cast, Optional<ResourceLocation> fx) {
        if (fx.isPresent() && cast.line.points().size() > 1) {
            FxNet.play(run.level(), fx.get(), cast.origin, run.caster().lookDirection(), 0F, null, run.caster().entity(),
                    cast.line.points());
        }
    }

    /** A linha do cliente, só com o que poderia ser verdade; null = não vale. */
    @Nullable
    private LeyTrace.Line checked(SkillRun run, LeyDrawnPayload drawn) {
        LivingEntity caster = run.caster().entity();
        Vec3 eye = caster.getEyePosition();
        double reach = spec.range() + SLACK_RANGE;
        if (drawn.points().size() < 2) {
            return null;
        }
        for (Vec3 p : drawn.points()) {
            if (!(p.distanceToSqr(eye) <= reach * reach)) {         // escrito assim, NaN também não passa
                return null;
            }
        }
        List<LeyTrace.Cross> crossed = new ArrayList<>();
        for (LeyTrace.Cross cross : drawn.crossed()) {
            if (!Double.isFinite(cross.spot().lengthSqr()) || !Float.isFinite(cross.at())
                    || crossed.stream().anyMatch(c -> c.mob() == cross.mob())
                    || !(run.level().getEntity(cross.mob()) instanceof LivingEntity mob)
                    || !AffectRule.canAffect(run.caster(), mob, AffectKind.DAMAGE)
                    || !along(drawn.points(), eye, mob, reach) || !sees(caster, eye, mob)) {
                continue;
            }
            double wide = mob.getBbWidth() / 2 + 0.3;
            Vec3 s = cross.spot();
            crossed.add(new LeyTrace.Cross(cross.mob(), Mth.clamp(cross.at(), 0F, 1F), new Vec3(Mth.clamp(s.x, -wide, wide),
                    Mth.clamp(s.y, -0.3, mob.getBbHeight() + 0.3), Mth.clamp(s.z, -wide, wide))));
        }
        return new LeyTrace.Line(List.copyOf(drawn.points()), crossed);
    }

    /** O olhar que fez a linha passa por este corpo? */
    private static boolean along(List<Vec3> points, Vec3 eye, LivingEntity mob, double reach) {
        AABB box = mob.getBoundingBox().inflate(SLACK_BODY);
        if (box.contains(eye)) {
            return true;
        }
        for (Vec3 p : points) {
            Vec3 d = p.subtract(eye);
            if (d.lengthSqr() > 1.0E-6 && box.clip(eye, eye.add(d.normalize().scale(reach))).isPresent()) {
                return true;
            }
        }
        return false;
    }

    /** Dos olhos aos olhos dele ou ao meio do corpo, sem parede. */
    static boolean sees(LivingEntity caster, Vec3 eye, LivingEntity mob) {
        return caster.hasLineOfSight(mob) || caster.level().clip(new ClipContext(eye, mob.getBoundingBox().getCenter(),
                ClipContext.Block.COLLIDER, ClipContext.Fluid.NONE, caster)).getType() == HitResult.Type.MISS;
    }

    private void strike(SkillRun run, Cast cast, LeyTrace.Cross cross, float power, SkillStrike.Combo role) {
        LivingEntity caster = run.caster().entity();
        if (!(run.level().getEntity(cross.mob()) instanceof LivingEntity mob)
                || !AffectRule.canAffect(run.caster(), mob, AffectKind.DAMAGE)) {
            return;
        }
        float value = amount.value(run.caster()) * run.power() * power;
        Vec3 spot = mob.position().add(cross.spot());
        if (value <= 0 || !Openings.spellHit(caster, mob,
                SpellDamage.at(run.level(), SpellDamage.SPELL, caster, caster.position()), value, role, 0)) {
            return;
        }
        Elements.onHit(caster, mob, element, 0);
        status.ifPresent(s -> s.apply(run, mob));
        hitFx.ifPresent(fx -> {
            Vec3 d = heading(cast.line.points(), cross.at()).scale(HIT_HALF);
            FxNet.play(run.level(), fx, spot, d, 0F, null, caster, List.of(spot.subtract(d), spot, spot.add(d)));
        });
    }

    /** O rumo da linha na fração {@code at} dela. */
    private static Vec3 heading(List<Vec3> points, float at) {
        int i = Math.round(at * (points.size() - 1));
        Vec3 d = points.get(Math.min(points.size() - 1, i + 2)).subtract(points.get(Math.max(0, i - 2)));
        return d.lengthSqr() < 1.0E-8 ? new Vec3(1, 0, 0) : d.normalize();
    }
}
