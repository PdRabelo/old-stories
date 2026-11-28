package com.oldstories.spell;

import java.util.List;
import java.util.Optional;

import com.mojang.serialization.Codec;
import com.mojang.serialization.MapCodec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import com.oldstories.fx.FxNet;

import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;

/**
 * O visual e o jogo em volta de um escudo V2 (evento {@code shield}, docs/FORJA_EFEITOS_V2.md, seção 11): a casca presa
 * ao conjurador enquanto o escudo vive, o lampejo a cada golpe absorvido, os cacos e o empurrão quando o dano o
 * quebra. O estado vive no {@code SkillState} do jogador (o escudo sobrevive à linha do tempo da skill, que acaba no
 * mesmo tick em que ele nasce); o {@code SkillManager} chama estes ganchos.
 *
 * <pre>
 * "fx": "oldstories:x_shell"        casca presa ao conjurador (segura até o escudo acabar)
 * "fx_hit": "oldstories:x_hit"      pontual no conjurador, a cada golpe absorvido
 * "fx_break": "oldstories:x_break"  pontual, quando o dano zera o escudo
 * "break_push": { "radius": 3, "strength": [[0, 0.5], [1, 0.15]], "lift": 0.1, "max_speed": 0.5 }
 *                                   empurrão para fora ao quebrar (a regra de afetar vale; sem dano)
 * </pre>
 */
public record ShieldFx(Optional<ResourceLocation> shell, Optional<ResourceLocation> hit,
                       Optional<ResourceLocation> shatter, Optional<Push> breakPush) {
    public static final MapCodec<ShieldFx> MAP_CODEC = RecordCodecBuilder.mapCodec(instance -> instance.group(
            ResourceLocation.CODEC.optionalFieldOf("fx").forGetter(ShieldFx::shell),
            ResourceLocation.CODEC.optionalFieldOf("fx_hit").forGetter(ShieldFx::hit),
            ResourceLocation.CODEC.optionalFieldOf("fx_break").forGetter(ShieldFx::shatter),
            Push.CODEC.optionalFieldOf("break_push").forGetter(ShieldFx::breakPush)
    ).apply(instance, ShieldFx::new));

    /** Empurrão ao quebrar: raio em blocos; força e erguida pela distância normalizada ao conjurador (0 junto, 1 na borda). */
    public record Push(float radius, Curve strength, Curve lift, float maxSpeed) {
        static final Codec<Push> CODEC = RecordCodecBuilder.create(instance -> instance.group(
                Codec.floatRange(0.5F, 32F).fieldOf("radius").forGetter(Push::radius),
                Curve.CODEC.optionalFieldOf("strength", Curve.constant(0.3F)).forGetter(Push::strength),
                Curve.CODEC.optionalFieldOf("lift", Curve.ZERO).forGetter(Push::lift),
                Codec.floatRange(0F, 4F).optionalFieldOf("max_speed", 0.5F).forGetter(Push::maxSpeed)
        ).apply(instance, Push::new));
    }

    /** O escudo nasceu: a casca no conjurador. */
    public void begin(ServerPlayer player) {
        shell.ifPresent(id -> play(player, id, true));
    }

    /** Um golpe foi absorvido. */
    public void onHit(ServerPlayer player) {
        hit.ifPresent(id -> play(player, id, true));
    }

    /** A casca acaba: {@code stop} true = some na hora (quebrou ou foi trocada); false = toca a saída (expirou). */
    public void end(ServerPlayer player, boolean stop) {
        shell.ifPresent(id -> FxNet.release(player, id, stop));
    }

    /** O dano zerou o escudo: os cacos e o empurrão. */
    public void onBreak(ServerPlayer player) {
        shatter.ifPresent(id -> play(player, id, false));
        breakPush.ifPresent(push -> push(player, push));
    }

    private static void play(ServerPlayer player, ResourceLocation id, boolean attach) {
        Vec3 look = player.getLookAngle();
        FxNet.play(player.serverLevel(), id, player.position(), new Vec3(look.x, 0, look.z), 0F,
                attach ? player : null, player, List.of());
    }

    private static void push(ServerPlayer player, Push push) {
        Vec3 c = player.position();
        float r = push.radius();
        AABB box = new AABB(c.x - r, c.y - 1.5, c.z - r, c.x + r, c.y + 3, c.z + r);
        for (LivingEntity e : player.serverLevel().getEntitiesOfClass(LivingEntity.class, box, LivingEntity::isAlive)) {
            if (e == player || !AffectRule.canAffect(player, e, AffectKind.MOVE)) {
                continue;
            }
            double dx = e.getX() - c.x;
            double dz = e.getZ() - c.z;
            double dist = Math.sqrt(dx * dx + dz * dz);
            if (dist > r) {
                continue;
            }
            float x = (float) Math.min(1.0, dist / r);
            Vec3 out = dist < 1.0E-3 ? Vec3.ZERO : new Vec3(dx / dist, 0, dz / dist);
            Vec3 add = out.scale(push.strength().at(x)).add(0, push.lift().at(x), 0);
            add = add.scale(Math.max(0.0, 1.0 - e.getAttributeValue(Attributes.KNOCKBACK_RESISTANCE)));
            if (add.lengthSqr() < 1.0E-8) {
                continue;
            }
            Vec3 v = e.getDeltaMovement().add(add);
            double horizontal = Math.sqrt(v.x * v.x + v.z * v.z);
            if (horizontal > push.maxSpeed()) {
                v = new Vec3(v.x * push.maxSpeed() / horizontal, v.y, v.z * push.maxSpeed() / horizontal);
            }
            e.setDeltaMovement(v.x, Math.max(-push.maxSpeed() * 2, Math.min(push.maxSpeed(), v.y)), v.z);
            e.hurtMarked = true;
            e.hasImpulse = true;
        }
    }
}
