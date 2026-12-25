package com.oldstories.entity;

import java.util.ArrayList;
import java.util.HashSet;
import java.util.Iterator;
import java.util.List;
import java.util.Set;
import java.util.UUID;

import org.joml.Vector3f;

import com.oldstories.mob.BossKit;
import com.oldstories.mob.fx.Burst;

import net.minecraft.core.BlockPos;
import net.minecraft.core.particles.BlockParticleOption;
import net.minecraft.core.particles.DustParticleOptions;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.util.Mth;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.ClipContext;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.HitResult;
import net.minecraft.world.phys.Vec3;

/**
 * O que um golpe de chefe deixa no mundo e continua sozinho depois dele: meias-luas de vento e fendas que viajam
 * ({@link BossKit.Wave}) e cicatrizes paradas no ar que explodem ({@link BossKit.Scar}). Só no servidor; o mob chama
 * {@link #tick} todo tick, com ou sem golpe em curso.
 */
public class BossHazards {
    /** Altura das meias-luas acima dos pés do mob. */
    private static final double CRESCENT_HEIGHT = 1.1;
    private static final DustParticleOptions WIND = new DustParticleOptions(new Vector3f(0.92F, 0.90F, 0.86F), 1.1F);
    private static final DustParticleOptions SCAR = new DustParticleOptions(new Vector3f(0.86F, 0.36F, 0.62F), 1.3F);

    private final GeoRpgMob mob;
    private final List<Moving> moving = new ArrayList<>();
    private final List<Waiting> waiting = new ArrayList<>();
    /** Efeitos V2 marcados para depois (o corte que corre pela linha, trecho a trecho). */
    private final List<Later> later = new ArrayList<>();

    private record Later(net.minecraft.resources.ResourceLocation fx, Vec3 at, Vec3 dir, float radius, long due) {}

    public BossHazards(GeoRpgMob mob) {
        this.mob = mob;
    }

    public void clear() {
        moving.forEach(Moving::dropZone);
        waiting.forEach(Waiting::dropZone);
        moving.clear();
        waiting.clear();
        later.clear();
        lastWave.clear();
    }

    /** Toca um efeito V2 daqui a {@code ticks} ticks (continua mesmo que o golpe acabe). */
    public void playLater(net.minecraft.resources.ResourceLocation fx, Vec3 at, Vec3 dir, float radius, int ticks) {
        later.add(new Later(fx, at, dir, radius, mob.level().getGameTime() + Math.max(1, ticks)));
    }

    /** Zona que carrega o visual V2 de um perigo (anda com a onda, fica parada com a cicatriz). */
    private SpellZone zone(ServerLevel level, String fx, Vec3 at, Vec3 dir) {
        return SpellZone.spawn(level, at, dir, BossKit.fxId(fx, mob.bossPhaseNumber()), 0F, level.getRandom().nextLong(), mob);
    }

    /**
     * Ondas do mesmo leque a menos disto uma da outra ferem a mesma pessoa uma vez só: de perto, cinco meias-luas saíam
     * do corpo do chefe quase juntas e davam cinco golpes em um segundo, sem resposta possível entre eles.
     */
    private static final int WAVE_GAP = 10;
    private final java.util.Map<UUID, Long> lastWave = new java.util.HashMap<>();

    /** Solta as ondas de um golpe, em leque, a partir de onde o mob está virado. */
    public void launch(ServerLevel level, BossKit.Wave wave, boolean ground, float damageMul) {
        float yaw = mob.getYRot() + wave.offsetDeg();
        int n = wave.count();
        for (int i = 0; i < n; i++) {
            float off = n == 1 ? 0F : -wave.spreadDeg() / 2F + wave.spreadDeg() * i / (n - 1);
            float a = (yaw + off) * Mth.DEG_TO_RAD;
            Vec3 dir = new Vec3(-Mth.sin(a), 0, Mth.cos(a));
            Vec3 start = mob.position().add(dir.scale(0.8)).add(0, ground ? 0.05 : CRESCENT_HEIGHT, 0);
            Moving m = new Moving(wave, ground, start, dir, damageMul, key(ground ? "/fenda" : "/onda"));
            if (wave.launchFx().isPresent()) {
                com.oldstories.fx.FxNet.play(level, BossKit.fxId(wave.launchFx().get(), mob.bossPhaseNumber()),
                        ground ? start.add(0, -0.05, 0) : start, dir, 0F, null, mob, List.of());
            }
            if (wave.fx().isPresent()) {
                m.zone = zone(level, wave.fx().get(), start, dir);
            }
            moving.add(m);
            com.oldstories.lab.LabTap.waveLaunched(mob, key("~onda" + i), start, dir, wave.speed() / 20.0, wave.range(),
                    wave.width() * 0.5);
        }
        wave.sound().ifPresent(sound -> sound.play(level, mob));
    }

    /** Deixa as cicatrizes de um golpe à frente do mob. */
    public void scar(ServerLevel level, BossKit.Scar scar, float damageMul) {
        int n = scar.count();
        for (int i = 0; i < n; i++) {
            float off = n == 1 ? 0F : -scar.spreadDeg() / 2F + scar.spreadDeg() * i / (n - 1);
            float a = (mob.getYRot() + off) * Mth.DEG_TO_RAD;
            Vec3 at = mob.position().add(-Mth.sin(a) * scar.radius(), scar.height(), Mth.cos(a) * scar.radius());
            Waiting w = new Waiting(scar, at, scar.delayTicks(), damageMul, key("/cicatriz"));
            if (scar.fx().isPresent()) {
                Vec3 dir = new Vec3(-Mth.sin(a), 0, Mth.cos(a));
                w.zone = zone(level, scar.fx().get(), at, dir);
            }
            waiting.add(w);
        }
        if (scar.fx().isEmpty()) {
            level.playSound(null, mob.getX(), mob.getY(), mob.getZ(), SoundEvents.GLASS_BREAK, SoundSource.HOSTILE, 0.8F,
                    0.5F);
        }
    }

    public void tick(ServerLevel level) {
        if (!later.isEmpty()) {
            long now = level.getGameTime();
            for (Iterator<Later> it = later.iterator(); it.hasNext(); ) {
                Later l = it.next();
                if (l.due() <= now) {
                    com.oldstories.fx.FxNet.play(level, l.fx(), l.at(), l.dir(), l.radius(), null, mob, List.of());
                    it.remove();
                }
            }
        }
        for (Iterator<Moving> it = moving.iterator(); it.hasNext(); ) {
            if (!it.next().tick(level)) {
                it.remove();
            }
        }
        for (Iterator<Waiting> it = waiting.iterator(); it.hasNext(); ) {
            if (!it.next().tick(level)) {
                it.remove();
            }
        }
    }

    /** Chave da telemetria: o golpe que soltou o perigo + o tipo. */
    private String key(String kind) {
        String anim = mob.currentAttack() == null ? "?" : mob.currentAttack().anim();
        return mob.telemetryPrefix() + anim + kind;
    }

    /** Uma onda ou cicatriz acabou: grava o que aconteceu com o alvo da luta (uma vez por onda). */
    private void record(String key, java.util.UUID targetHit, boolean landed, double miss) {
        if (!mob.isTracked()) {
            return;
        }
        net.minecraft.world.entity.LivingEntity target = mob.getTarget();
        BossTelemetry.Outcome o;
        if (target == null) {
            o = BossTelemetry.Outcome.NO_TARGET;
        } else if (target.getUUID().equals(targetHit)) {
            o = landed ? BossTelemetry.Outcome.HIT : BossTelemetry.Outcome.BLOCKED;
        } else {
            o = BossTelemetry.Outcome.LINE;
        }
        mob.telemetry().strike(key, o, miss);
        com.oldstories.lab.LabTap.impact(mob, key, o, miss, target);
    }

    private float damage(float mul) {
        return (float) mob.getAttributeValue(Attributes.ATTACK_DAMAGE) * mul;
    }

    private static boolean valid(Player p) {
        return !p.isCreative() && !p.isSpectator() && p.isAlive();
    }

    /** Uma meia-lua ou fenda andando. */
    private final class Moving {
        final BossKit.Wave wave;
        final boolean ground;
        final Vec3 dir;
        final float damageMul;
        final String key;
        final Set<UUID> hit = new HashSet<>();
        Vec3 pos;
        double travelled;
        /** O visual V2 andando com a onda (R5), ou null (partículas). */
        SpellZone zone;
        /** O alvo da luta foi tocado (e se o dano entrou); menor distância horizontal da onda até ele. */
        UUID targetTouched;
        boolean targetLanded;
        double closest = Double.MAX_VALUE;

        Moving(BossKit.Wave wave, boolean ground, Vec3 start, Vec3 dir, float damageMul, String key) {
            this.wave = wave;
            this.ground = ground;
            this.pos = start;
            this.dir = dir;
            this.damageMul = damageMul;
            this.key = key;
        }

        /** Acabou (alcance, parede, vazio): grava o desfecho. */
        boolean finish() {
            dropZone();
            record(key, targetTouched, targetLanded, closest == Double.MAX_VALUE ? 0
                    : Math.max(0, closest - wave.width() * 0.5));
            return false;
        }

        /** A zona some: no cliente o visual toca a saída. */
        void dropZone() {
            if (zone != null) {
                zone.discard();
                zone = null;
            }
        }

        /** false = acabou (alcance, parede, sem chão). */
        boolean tick(ServerLevel level) {
            double step = wave.speed() / 20.0;
            Vec3 next = pos.add(dir.scale(step));
            HitResult wall = level.clip(new ClipContext(pos.add(0, ground ? 0.4 : 0, 0), next.add(0, ground ? 0.4 : 0, 0),
                    ClipContext.Block.COLLIDER, ClipContext.Fluid.NONE, mob));
            if (wall.getType() == HitResult.Type.BLOCK) {
                burstEnd(level);
                return finish();
            }
            if (ground) {
                // a fenda corre pelo chão: sobe ou desce um degrau, e acaba no vazio
                BlockPos below = BlockPos.containing(next.x, next.y - 0.2, next.z);
                if (level.getBlockState(below).isAir()) {
                    BlockPos lower = below.below();
                    if (level.getBlockState(lower).isAir()) {
                        return finish();
                    }
                    next = new Vec3(next.x, lower.getY() + 1.05, next.z);
                } else if (!level.getBlockState(below.above()).isAir()) {
                    next = new Vec3(next.x, below.getY() + 2.05, next.z);
                }
            }
            pos = next;
            travelled += step;
            if (zone != null) {
                zone.setPos(pos.x, pos.y, pos.z);
                zone.touch();
            } else {
                draw(level);
            }
            strike(level);
            if (travelled >= wave.range()) {
                if (wave.endFx().isPresent()) {
                    burstEnd(level);
                }
                return finish();
            }
            return true;
        }

        private void draw(ServerLevel level) {
            Vec3 side = new Vec3(-dir.z, 0, dir.x);
            if (!wave.particles().isEmpty()) {
                for (Burst b : wave.particles()) {
                    level.sendParticles(b.particle(), pos.x, pos.y, pos.z, b.count(), b.spread().x, b.spread().y,
                            b.spread().z, b.speed());
                }
            } else if (ground) {
                BlockState state = level.getBlockState(BlockPos.containing(pos.x, pos.y - 0.2, pos.z));
                if (!state.isAir()) {
                    level.sendParticles(new BlockParticleOption(ParticleTypes.BLOCK, state), pos.x, pos.y + 0.1, pos.z,
                            8, wave.width() * 0.3, 0.1, wave.width() * 0.3, 0.15);
                }
                level.sendParticles(ParticleTypes.SMOKE, pos.x, pos.y + 0.2, pos.z, 2, 0.2, 0.1, 0.2, 0.01);
            } else {
                // a meia-lua: um arco de pontos, curvo para trás nas pontas
                for (int k = -2; k <= 2; k++) {
                    double u = k / 2.0;
                    Vec3 p = pos.add(side.scale(u * wave.width() * 0.5)).subtract(dir.scale(0.35 * u * u));
                    level.sendParticles(WIND, p.x, p.y, p.z, 1, 0, 0.05, 0, 0);
                }
                level.sendParticles(ParticleTypes.SWEEP_ATTACK, pos.x, pos.y, pos.z, 1, 0, 0, 0, 0);
            }
        }

        private void strike(ServerLevel level) {
            double half = wave.width() * 0.5;
            AABB box = new AABB(pos, pos).inflate(half, ground ? 1.2 : 1.0, half);
            net.minecraft.world.entity.LivingEntity target = mob.getTarget();
            if (target != null) {
                closest = Math.min(closest, Math.hypot(target.getX() - pos.x, target.getZ() - pos.z));
            }
            for (Player p : level.getEntitiesOfClass(Player.class, box, BossHazards::valid)) {
                if (!hit.add(p.getUUID())) {
                    continue;
                }
                long now = level.getGameTime();
                Long last = lastWave.get(p.getUUID());
                if (last != null && now - last < WAVE_GAP) {
                    continue;
                }
                lastWave.put(p.getUUID(), now);
                boolean landed = mob.hurtVictim(p, mob.damageSources().mobAttack(mob),
                        damage(wave.damage() * damageMul));
                if (target == p) {
                    targetTouched = p.getUUID();
                    targetLanded = landed;
                }
                if (landed) {
                    mob.telemetry().damageDealt(damage(wave.damage() * damageMul), mob.telemetryPrefix());
                    mob.setLastHurtMob(p);
                    if (wave.knockback() > 0) {
                        p.knockback(wave.knockback(), -dir.x, -dir.z);
                        if (ground) {
                            p.setDeltaMovement(p.getDeltaMovement().add(0, 0.3, 0));
                        }
                        p.hurtMarked = true;
                    }
                }
            }
        }

        private void burstEnd(ServerLevel level) {
            if (wave.endFx().isPresent()) {
                com.oldstories.fx.FxNet.play(level, BossKit.fxId(wave.endFx().get(), mob.bossPhaseNumber()), pos, dir, 0F, null, mob, List.of());
                return;
            }
            if (zone == null) {
                level.sendParticles(ParticleTypes.CLOUD, pos.x, pos.y, pos.z, 6, 0.3, 0.3, 0.3, 0.02);
            }
        }
    }

    /** Uma cicatriz parada no ar, esperando para explodir. */
    private final class Waiting {
        final BossKit.Scar scar;
        final Vec3 at;
        final float damageMul;
        final String key;
        int left;
        /** O risco suspenso V2 (R5), ou null (partículas). */
        SpellZone zone;

        void dropZone() {
            if (zone != null) {
                zone.discard();
                zone = null;
            }
        }

        Waiting(BossKit.Scar scar, Vec3 at, int left, float damageMul, String key) {
            this.scar = scar;
            this.at = at;
            this.left = left;
            this.damageMul = damageMul;
            this.key = key;
        }

        boolean tick(ServerLevel level) {
            if (--left > 0) {
                if (zone != null) {
                    zone.touch();
                    return true;
                }
                // o risco suspenso: uma linha curta e acesa que treme
                for (int k = -1; k <= 1; k++) {
                    level.sendParticles(SCAR, at.x + k * 0.25, at.y + k * 0.18, at.z, 1, 0.02, 0.02, 0.02, 0);
                }
                if (left % 6 == 0) {
                    level.sendParticles(ParticleTypes.END_ROD, at.x, at.y, at.z, 1, 0.1, 0.1, 0.1, 0.01);
                }
                return true;
            }
            Vec3 face = zone != null ? zone.forward() : new Vec3(0, 0, 1);
            dropZone();
            if (scar.blastFx().isPresent()) {
                com.oldstories.fx.FxNet.play(level, BossKit.fxId(scar.blastFx().get(), mob.bossPhaseNumber()), at, face, scar.blastRadius(),
                        null, mob, List.of());
            } else {
                level.sendParticles(ParticleTypes.EXPLOSION, at.x, at.y, at.z, 1, 0, 0, 0, 0);
                level.sendParticles(SCAR, at.x, at.y, at.z, 24, scar.blastRadius() * 0.4, scar.blastRadius() * 0.4,
                        scar.blastRadius() * 0.4, 0.05);
                level.playSound(null, at.x, at.y, at.z, SoundEvents.AMETHYST_CLUSTER_BREAK, SoundSource.HOSTILE, 1.4F,
                        0.6F);
            }
            double r = scar.blastRadius();
            net.minecraft.world.entity.LivingEntity target = mob.getTarget();
            UUID touched = null;
            boolean landedOnTarget = false;
            for (Player p : level.getEntitiesOfClass(Player.class, new AABB(at, at).inflate(r), BossHazards::valid)) {
                if (p.getBoundingBox().getCenter().distanceTo(at) <= r + 0.5) {
                    boolean landed = mob.hurtVictim(p, mob.damageSources().mobAttack(mob),
                            damage(scar.damage() * damageMul));
                    if (p == target) {
                        touched = p.getUUID();
                        landedOnTarget = landed;
                    }
                    if (landed) {
                        mob.telemetry().damageDealt(damage(scar.damage() * damageMul), mob.telemetryPrefix());
                        mob.setLastHurtMob(p);
                    }
                }
            }
            record(key, touched, landedOnTarget,
                    target == null ? 0 : Math.max(0, target.getBoundingBox().getCenter().distanceTo(at) - r - 0.5));
            return false;
        }
    }
}
