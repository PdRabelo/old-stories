package com.oldstories.spell;

import java.util.ArrayList;
import java.util.HashSet;
import java.util.Iterator;
import java.util.List;
import java.util.Map;
import java.util.Optional;
import java.util.Set;
import java.util.UUID;
import java.util.concurrent.ConcurrentHashMap;

import com.mojang.serialization.Codec;
import com.mojang.serialization.MapCodec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import com.oldstories.combat.melee.WeaponEffects;
import com.oldstories.entity.RpgMob;
import com.oldstories.fx.FxNet;
import com.oldstories.registry.ModEffects;

import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.neoforge.event.entity.player.PlayerEvent;
import net.neoforged.neoforge.event.tick.PlayerTickEvent;

/**
 * A provocação (evento {@code taunt}; docs/CLASSE_GUERREIRO.md, Brado): uma onda sai de onde o jogador está e cada mob que
 * ela alcança, com linha de visão, prende o alvo nele ({@link RpgMob#taunt}). Quem bradou toma menos dano por um tempo
 * ({@link Guard}), menos ainda por mob que ouviu; a conta é do {@code DamagePipeline} ({@link #damageFactor}).
 */
public final class Taunts {
    private Taunts() {}

    /**
     * Firme: a redução de dano recebido, em %.
     *
     * @param perMob % a mais por mob provocado além do primeiro, até {@code perMobMax} mobs
     * @param allies os outros jogadores que a onda alcança também ficam firmes (só com {@code percent})
     */
    public record Guard(int ticks, float percent, float perMob, int perMobMax, boolean allies) {
        static final Codec<Guard> CODEC = RecordCodecBuilder.create(i -> i.group(
                Codec.intRange(1, 72_000).fieldOf("ticks").forGetter(Guard::ticks),
                Codec.floatRange(0F, 90F).fieldOf("percent").forGetter(Guard::percent),
                Codec.floatRange(0F, 90F).optionalFieldOf("per_mob", 0F).forGetter(Guard::perMob),
                Codec.intRange(0, 64).optionalFieldOf("per_mob_max", 0).forGetter(Guard::perMobMax),
                Codec.BOOL.optionalFieldOf("allies", false).forGetter(Guard::allies)
        ).apply(i, Guard::new));

        public float percentWith(int mobs) {
            return Math.min(90F, percent + perMob * Math.min(perMobMax, Math.max(0, mobs - 1)));
        }
    }

    /**
     * @param radius até onde se ouve (blocos)
     * @param height até quantos blocos acima ou abaixo
     * @param ticks  quanto tempo o alvo fica preso
     * @param travel ticks da onda até a borda, em qualquer raio
     * @param boss   fração do tempo em mob de porte "boss"
     * @param voices quantos mobs respondem com a própria voz
     * @param fx     a onda, nos pés, com o raio de {@code radius}
     * @param status status a mais em cada provocado
     */
    public record Spec(float radius, float height, int ticks, int travel, float boss, int voices,
                       Optional<ResourceLocation> fx, Optional<SpellActions.Status> status, Optional<Guard> guard) {
        static final MapCodec<Spec> MAP_CODEC = RecordCodecBuilder.mapCodec(i -> i.group(
                Codec.floatRange(0.5F, 64F).fieldOf("radius").forGetter(Spec::radius),
                Codec.floatRange(0.5F, 64F).optionalFieldOf("height", 6F).forGetter(Spec::height),
                Codec.intRange(1, 72_000).fieldOf("ticks").forGetter(Spec::ticks),
                Codec.intRange(1, 200).optionalFieldOf("travel", 1).forGetter(Spec::travel),
                Codec.floatRange(0F, 1F).optionalFieldOf("boss", 0.5F).forGetter(Spec::boss),
                Codec.intRange(0, 64).optionalFieldOf("voices", 5).forGetter(Spec::voices),
                ResourceLocation.CODEC.optionalFieldOf("fx").forGetter(Spec::fx),
                SpellActions.Status.CODEC.optionalFieldOf("status").forGetter(Spec::status),
                Guard.CODEC.optionalFieldOf("guard").forGetter(Spec::guard)
        ).apply(i, Spec::new));
    }

    /** Uma onda correndo. */
    private static final class Wave {
        final SkillRun run;
        final Spec spec;
        final Vec3 origin;
        final Set<Integer> reached = new HashSet<>();
        int tick;
        int mobs;

        Wave(SkillRun run, Spec spec, Vec3 origin) {
            this.run = run;
            this.spec = spec;
            this.origin = origin;
        }
    }

    private record Held(float percent, long end) {
    }

    private static final Map<UUID, List<Wave>> WAVES = new ConcurrentHashMap<>();
    private static final Map<UUID, Held> GUARDS = new ConcurrentHashMap<>();

    static void start(ServerPlayer player, Spec spec, SkillRun run) {
        Wave wave = new Wave(run, spec, player.position());
        spec.fx().ifPresent(fx -> FxNet.play(player.serverLevel(), fx, wave.origin,
                Vec3.directionFromRotation(0F, player.getYRot()), spec.radius(), null, player, List.of()));
        spec.guard().ifPresent(g -> brace(player, g.ticks(), g.percentWith(0)));
        WAVES.computeIfAbsent(player.getUUID(), k -> new ArrayList<>()).add(wave);
    }

    @SubscribeEvent
    public static void onPlayerTick(PlayerTickEvent.Post event) {
        if (!(event.getEntity() instanceof ServerPlayer player)) {
            return;
        }
        List<Wave> waves = WAVES.get(player.getUUID());
        if (waves == null) {
            return;
        }
        for (Iterator<Wave> it = waves.iterator(); it.hasNext(); ) {
            Wave wave = it.next();
            if (!player.isAlive() || player.serverLevel() != wave.run.level()) {
                it.remove();
                continue;
            }
            advance(player, wave);
            if (++wave.tick > wave.spec.travel()) {
                it.remove();
            }
        }
        if (waves.isEmpty()) {
            WAVES.remove(player.getUUID());
        }
    }

    /** A frente anda um tick; quem ela alcança e ouve é provocado. Atrás de parede não ouve, e não ouve depois. */
    private static void advance(ServerPlayer player, Wave wave) {
        Spec spec = wave.spec;
        double front = spec.radius() * wave.tick / (double) spec.travel();
        AABB box = new AABB(wave.origin, wave.origin).inflate(spec.radius() + 3, spec.height(), spec.radius() + 3);
        for (LivingEntity e : player.serverLevel().getEntitiesOfClass(LivingEntity.class, box, LivingEntity::isAlive)) {
            double dx = e.getX() - wave.origin.x;
            double dz = e.getZ() - wave.origin.z;
            double reach = front + e.getBbWidth() * 0.5;
            if (e == player || dx * dx + dz * dz > reach * reach || !wave.reached.add(e.getId())) {
                continue;
            }
            if (e instanceof RpgMob mob) {
                provoke(player, wave, mob);
            } else if (e instanceof ServerPlayer ally) {
                spec.guard().filter(Guard::allies)
                        .filter(g -> AffectRule.canAffect(wave.run.caster(), ally, AffectKind.BUFF))
                        .ifPresent(g -> brace(ally, g.ticks(), g.percent()));
            }
        }
    }

    private static void provoke(ServerPlayer player, Wave wave, RpgMob mob) {
        Spec spec = wave.spec;
        if (!AffectRule.canAffect(wave.run.caster(), mob, AffectKind.HARMFUL_STATUS) || !mob.hasLineOfSight(player)) {
            return;
        }
        int ticks = Math.round(spec.ticks() * (WeaponEffects.sizeOf(mob).equals("boss") ? spec.boss() : 1F));
        if (ticks <= 0 || !mob.taunt(player, ticks)) {
            return;
        }
        spec.status().ifPresent(s -> s.apply(wave.run, mob));
        if (wave.mobs++ < spec.voices()) {
            mob.answerTaunt();
        }
        spec.guard().ifPresent(g -> GUARDS.computeIfPresent(player.getUUID(), (k, held) ->
                new Held(Math.max(held.percent(), g.percentWith(wave.mobs)), held.end())));
    }

    // --- Firme ---

    private static void brace(ServerPlayer player, int ticks, float percent) {
        long now = player.serverLevel().getGameTime();
        Held old = GUARDS.get(player.getUUID());
        if (old != null && now < old.end() && player.hasEffect(ModEffects.BRACED) && old.percent() > percent) {
            return;                                     // já está mais firme que isto
        }
        GUARDS.put(player.getUUID(), new Held(percent, now + ticks));
        player.addEffect(new MobEffectInstance(ModEffects.BRACED, ticks, 0, false, false, true));
    }

    /** Quanto do dano passa para este jogador (1 = todo). O efeito tirado (leite, morte) leva a redução junto. */
    public static float damageFactor(Player player) {
        Held held = GUARDS.get(player.getUUID());
        return held == null || player.level().getGameTime() >= held.end() || !player.hasEffect(ModEffects.BRACED) ? 1F
                : 1F - held.percent() / 100F;
    }

    @SubscribeEvent
    public static void onLogout(PlayerEvent.PlayerLoggedOutEvent event) {
        WAVES.remove(event.getEntity().getUUID());
        GUARDS.remove(event.getEntity().getUUID());
        event.getEntity().removeEffect(ModEffects.BRACED);      // a conta não é salva; o ícone sozinho mentiria
    }
}
