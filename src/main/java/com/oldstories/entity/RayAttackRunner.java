package com.oldstories.entity;

import java.util.ArrayList;
import java.util.Iterator;
import java.util.List;

import com.oldstories.mob.MobAttack;
import com.oldstories.mob.MobBeam;
import com.oldstories.mob.MobRay;
import com.oldstories.mob.fx.Burst;

import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.nbt.ListTag;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.util.Mth;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.ClipContext;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;

/**
 * Lado do servidor dos raios e do feixe de um {@link GeoRpgMob} (campos "rays" e "beam" do ataque): mira, trava,
 * acerto, dano e a lista de linhas que o cliente desenha (sincronizada pela entidade em {@link #snapshot}).
 */
final class RayAttackRunner {
    /** Estilos das linhas, lidos pelo MobBeamRenderer no cliente. */
    static final int STYLE_AIM = 0;
    static final int STYLE_LOCKED = 1;
    static final int STYLE_SHOT = 2;
    static final int STYLE_BEAM = 3;

    /** Por quantos ticks o raio disparado continua na tela. */
    private static final int SHOT_TICKS = 6;
    /** O fio do feixe trava este tanto de ticks antes de ele ligar. */
    private static final int BEAM_LOCK_BEFORE = 6;
    private static final int BEAM_LOOP_SOUND_TICKS = 20;
    private static final int BEAM_PARTICLE_TICKS = 2;
    /** Folga do acerto além da espessura, em blocos. */
    private static final double HIT_MARGIN = 0.1;
    /** Até quantos ticks à frente a mira com "lead" se adianta. */
    private static final int LEAD_TICKS = 12;
    private static final int BEAM_ID = 100;
    private static final int SHOT_ID = 200;

    private record Line(int id, Vec3 origin, Vec3 end, int color, float width, int style) {}

    private static final class Shot {
        final Line line;
        int ticksLeft = SHOT_TICKS;

        Shot(Line line) {
            this.line = line;
        }
    }

    private final GeoRpgMob mob;
    private Vec3[] rayAim = new Vec3[0];
    private Vec3 beamDirection;
    private final List<Line> aiming = new ArrayList<>();
    private final List<Shot> shots = new ArrayList<>();
    private int shotCounter;

    RayAttackRunner(GeoRpgMob mob) {
        this.mob = mob;
    }

    void begin(MobAttack attack) {
        rayAim = new Vec3[attack.rays().size()];
        beamDirection = null;
        aiming.clear();
    }

    /** O ataque acabou ou foi cancelado: as linhas de mira somem (os raios já disparados terminam de apagar). */
    void end() {
        aiming.clear();
        beamDirection = null;
    }

    void clear() {
        end();
        shots.clear();
    }

    /** Um tick da linha do tempo do ataque. */
    void tick(ServerLevel level, MobAttack attack, int tick, LivingEntity target) {
        aiming.clear();
        for (int i = 0; i < attack.rays().size() && i < rayAim.length; i++) {
            tickRay(level, attack.rays().get(i), i, tick, target);
        }
        attack.beam().ifPresent(beam -> tickBeam(level, beam, tick, target));
    }

    /** Envelhece os raios disparados. Chamado todo tick, com ou sem ataque em andamento. */
    void age() {
        for (Iterator<Shot> it = shots.iterator(); it.hasNext(); ) {
            if (--it.next().ticksLeft <= 0) {
                it.remove();
            }
        }
    }

    /** As linhas de agora, para o cliente. Vazio = nada a desenhar. */
    CompoundTag snapshot() {
        CompoundTag tag = new CompoundTag();
        if (aiming.isEmpty() && shots.isEmpty()) {
            return tag;
        }
        ListTag list = new ListTag();
        for (Line line : aiming) {
            list.add(write(line, SHOT_TICKS));
        }
        for (Shot shot : shots) {
            list.add(write(shot.line, shot.ticksLeft));
        }
        tag.put("l", list);
        return tag;
    }

    private static CompoundTag write(Line line, int life) {
        CompoundTag out = new CompoundTag();
        out.putInt("i", line.id);
        // origem relativa ao mob [direita, cima, frente]: o cliente a prende ao corpo interpolado
        out.putFloat("or", (float) line.origin.x);
        out.putFloat("ou", (float) line.origin.y);
        out.putFloat("of", (float) line.origin.z);
        out.putDouble("x", line.end.x);
        out.putDouble("y", line.end.y);
        out.putDouble("z", line.end.z);
        out.putInt("c", line.color);
        out.putFloat("w", line.width);
        out.putInt("s", line.style);
        out.putInt("t", life);
        return out;
    }

    // --- Raios ---

    private void tickRay(ServerLevel level, MobRay ray, int index, int tick, LivingEntity target) {
        if (tick < ray.aimTick() || tick > ray.tick()) {
            return;
        }
        Vec3 local = ray.origin().scale(mob.getScale());
        Vec3 from = toWorld(local);
        if (tick == ray.aimTick() || tick == ray.lockTick()) {
            com.oldstories.lab.LabTap.rayAimed(mob, ray.lead(), ray.lockTick() - tick, ray.tick() - tick);
        }
        if (tick == ray.aimTick()) {
            ray.aimSound().ifPresent(sound -> sound.play(level, mob));
        }
        if (tick <= ray.lockTick() || rayAim[index] == null) {
            rayAim[index] = aimPoint(target, from);
            if (ray.lead() > 0F && target != null) {
                rayAim[index] = rayAim[index].add(mob.predictPosition(target, Math.min(LEAD_TICKS, ray.tick() - tick))
                        .subtract(target.position()).scale(ray.lead()));
            }
        }
        if (tick == ray.lockTick()) {
            ray.lockSound().ifPresent(sound -> sound.play(level, mob));
        }
        Vec3 direction = rayAim[index].subtract(from).normalize();
        Vec3 end = clip(level, from, from.add(direction.scale(ray.range())));
        if (tick < ray.tick()) {
            int style = tick < ray.lockTick() ? STYLE_AIM : STYLE_LOCKED;
            aiming.add(new Line(index, local, end, ray.rgb(), ray.width(), style));
            return;
        }
        // disparo
        ray.fireSound().ifPresent(sound -> sound.play(level, mob));
        shots.add(new Shot(new Line(SHOT_ID + (shotCounter++ % 1000), local, end, ray.rgb(), ray.width(),
                STYLE_SHOT)));
        float damage = (float) mob.getAttributeValue(Attributes.ATTACK_DAMAGE) * ray.damage();
        boolean struck = false;
        for (Player player : playersOnLine(level, from, end, ray.width() * 0.5 + HIT_MARGIN)) {
            if (!hurt(player, damage)) {
                continue;
            }
            struck |= player == target;
            for (MobEffectInstance effect : ray.effects()) {
                player.addEffect(new MobEffectInstance(effect));
            }
            if (ray.knockback() > 0) {
                player.knockback(ray.knockback(), -direction.x, -direction.z);
            }
            if (ray.lift() > 0) {
                player.setDeltaMovement(player.getDeltaMovement().add(0, ray.lift(), 0));
            }
            if (ray.knockback() > 0 || ray.lift() > 0) {
                player.hurtMarked = true;
            }
        }
        com.oldstories.lab.LabTap.rayFired(mob, from, end, struck, target);
        burstAt(level, ray.particles(), end);
    }

    // --- Feixe ---

    private void tickBeam(ServerLevel level, MobBeam beam, int tick, LivingEntity target) {
        if (tick < beam.aimTick() || tick > beam.endTick()) {
            return;
        }
        if (tick == beam.aimTick()) {
            com.oldstories.lab.LabTap.beamAimed(mob, beam.turnSpeed(), beam.startTick() - tick, beam.endTick() - tick);
        }
        Vec3 local = beam.origin().scale(mob.getScale());
        Vec3 from = toWorld(local);
        Vec3 wanted = aimPoint(target, from).subtract(from).normalize();
        if (beamDirection == null) {
            beamDirection = wanted;
        }
        if (tick < beam.startTick()) {
            if (tick < beam.startTick() - BEAM_LOCK_BEFORE) {
                beamDirection = wanted;
            }
            int style = tick < beam.startTick() - BEAM_LOCK_BEFORE ? STYLE_AIM : STYLE_LOCKED;
            aiming.add(new Line(BEAM_ID, local, clip(level, from, from.add(beamDirection.scale(beam.range()))),
                    beam.rgb(), beam.width(), style));
            return;
        }
        if (tick == beam.endTick()) {
            beam.endSound().ifPresent(sound -> sound.play(level, mob));
            return;
        }
        beamDirection = turnTowards(beamDirection, wanted, (float) Math.toRadians(beam.turnSpeed() / 20.0));
        // o corpo vira junto com o feixe, para o olho continuar apontado para onde ele sai
        float yaw = (float) (Mth.atan2(beamDirection.z, beamDirection.x) * Mth.RAD_TO_DEG) - 90F;
        mob.setBodyFacing(yaw);
        from = toWorld(local);
        Vec3 end = clip(level, from, from.add(beamDirection.scale(beam.range())));
        aiming.add(new Line(BEAM_ID, local, end, beam.rgb(), beam.width(), STYLE_BEAM));
        int elapsed = tick - beam.startTick();
        if (elapsed == 0) {
            beam.startSound().ifPresent(sound -> sound.play(level, mob));
        }
        if (elapsed % BEAM_LOOP_SOUND_TICKS == 0) {
            beam.loopSound().ifPresent(sound -> sound.play(level, mob));
        }
        if (elapsed % beam.intervalTicks() == 0) {
            float damage = (float) mob.getAttributeValue(Attributes.ATTACK_DAMAGE) * beam.damage();
            boolean struck = false;
            for (Player player : playersOnLine(level, from, end, beam.width() * 0.5 + HIT_MARGIN)) {
                if (!hurt(player, damage)) {
                    continue;
                }
                struck |= player == target;
                for (MobEffectInstance effect : beam.effects()) {
                    player.addEffect(new MobEffectInstance(effect));
                }
            }
            com.oldstories.lab.LabTap.beamTick(mob, from, end, struck, target);
        }
        if (elapsed % BEAM_PARTICLE_TICKS == 0) {
            burstAt(level, beam.particles(), end);
            Vec3 along = from.lerp(end, mob.getRandom().nextDouble());
            level.sendParticles(ParticleTypes.END_ROD, along.x, along.y, along.z, 1, 0.15, 0.15, 0.15, 0.02);
        }
    }

    // --- Ajudantes ---

    /** Os raios têm intervalo próprio entre si: a invulnerabilidade do golpe anterior não engole o seguinte. */
    private boolean hurt(Player player, float damage) {
        player.invulnerableTime = 0;
        boolean hurt = player.hurt(mob.damageSources().mobAttack(mob), damage);
        if (hurt) {
            mob.setLastHurtMob(player);
        }
        return hurt;
    }

    /** [direita, cima, frente] relativo aos pés do mob -> mundo, girando com ele. */
    private Vec3 toWorld(Vec3 local) {
        float yaw = mob.getYRot() * Mth.DEG_TO_RAD;
        Vec3 forward = new Vec3(-Mth.sin(yaw), 0, Mth.cos(yaw));
        Vec3 right = new Vec3(-Mth.cos(yaw), 0, -Mth.sin(yaw));
        return mob.position().add(right.scale(local.x)).add(0, local.y, 0).add(forward.scale(local.z));
    }

    private Vec3 aimPoint(LivingEntity target, Vec3 from) {
        if (target != null && target.isAlive()) {
            return target.position().add(0, target.getBbHeight() * 0.6, 0);
        }
        float yaw = mob.getYRot() * Mth.DEG_TO_RAD;
        return from.add(-Mth.sin(yaw) * 8, 0, Mth.cos(yaw) * 8);
    }

    private Vec3 clip(ServerLevel level, Vec3 from, Vec3 to) {
        return level.clip(new ClipContext(from, to, ClipContext.Block.COLLIDER, ClipContext.Fluid.NONE, mob))
                .getLocation();
    }

    private List<Player> playersOnLine(ServerLevel level, Vec3 from, Vec3 to, double margin) {
        return level.getEntitiesOfClass(Player.class, new AABB(from, to).inflate(margin + 1), player -> {
            if (player.isCreative() || player.isSpectator() || !player.isAlive()) {
                return false;
            }
            AABB box = player.getBoundingBox().inflate(margin);
            return box.contains(from) || box.clip(from, to).isPresent();
        });
    }

    /** Partículas num ponto solto do mundo (o "offset" de cada emissão é somado ao ponto, sem girar). */
    private void burstAt(ServerLevel level, List<Burst> bursts, Vec3 at) {
        for (Burst burst : bursts) {
            Vec3 point = at.add(burst.offset());
            level.sendParticles(burst.particle(), point.x, point.y, point.z, burst.count(), burst.spread().x,
                    burst.spread().y, burst.spread().z, burst.speed());
        }
    }

    /** Gira {@code from} na direção de {@code to}, no máximo {@code maxRadians}. Os dois são unitários. */
    private static Vec3 turnTowards(Vec3 from, Vec3 to, float maxRadians) {
        double angle = Math.acos(Mth.clamp(from.dot(to), -1.0, 1.0));
        if (angle <= maxRadians || angle < 1.0E-4) {
            return to;
        }
        Vec3 axis = from.cross(to);
        if (axis.lengthSqr() < 1.0E-8) {
            axis = new Vec3(0, 1, 0);
        }
        axis = axis.normalize();
        // fórmula de Rodrigues (o eixo é perpendicular a "from")
        return from.scale(Math.cos(maxRadians)).add(axis.cross(from).scale(Math.sin(maxRadians))).normalize();
    }
}
