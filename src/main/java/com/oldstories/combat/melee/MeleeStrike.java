package com.oldstories.combat.melee;

import java.util.ArrayList;
import java.util.Comparator;
import java.util.HashMap;
import java.util.HashSet;
import java.util.List;
import java.util.Map;
import java.util.Optional;
import java.util.Set;

import javax.annotation.Nullable;

import com.oldstories.OldStories;
import com.oldstories.combat.DamageNumbers;
import com.oldstories.entity.GeoRpgMob;
import com.oldstories.entity.NpcEntity;
import com.oldstories.entity.RpgMob;
import com.oldstories.equipment.Equipment;
import com.oldstories.equipment.EquipmentDefinition;
import com.oldstories.fx.FxNet;
import com.oldstories.network.MeleeHitPayload;
import com.oldstories.player.CharacterStats;
import com.oldstories.player.PlayerStatsManager;

import net.minecraft.core.Holder;
import net.minecraft.core.registries.Registries;
import net.minecraft.resources.ResourceKey;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.util.Mth;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.damagesource.DamageType;
import net.minecraft.world.damagesource.DamageTypes;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.OwnableEntity;
import net.minecraft.world.entity.decoration.ArmorStand;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;
import net.neoforged.neoforge.network.PacketDistributor;

/**
 * O acerto do golpe no servidor (docs/COMBATE_CORPO_A_CORPO.md 4.2 e 4.4): a área medida a partir da direção do olhar
 * no começo do ativo, cada alvo uma vez por acerto, todo alvo dentro da área com o dano cheio (até
 * {@code max_targets}), e o número:
 * <pre>
 * dano = faixa física (piso..teto, sorteio) × power/100 × (1 + damage_&lt;família&gt;/100)
 * </pre>
 * O crítico não sorteia (o teto mais o {@code crit_bonus}) e ignora a defesa; o golpe comum ainda pode errar contra a
 * evasão do mob (EQUIPAMENTO 3.4; a seção 13 deixa em aberto). Um desgaste por golpe que acerta alguém.
 *
 * <p>O dano é do tipo {@code oldstories:melee} (sem o empurrão do jogo e sem os ticks de invulnerabilidade, que
 * engoliriam a sequência e a mão secundária) e passa pelo {@code DamagePipeline}, que lê o acerto em andamento aqui.
 */
public final class MeleeStrike {
    private MeleeStrike() {}

    public static final ResourceKey<DamageType> MELEE =
            ResourceKey.create(Registries.DAMAGE_TYPE, ResourceLocation.fromNamespaceAndPath(OldStories.MODID, "melee"));

    /** O acerto que está passando pelo pipeline agora (o hurt é síncrono, no fio do servidor). */
    private record Pending(boolean crit, boolean heavy, float pierce, boolean skill, boolean body, boolean off,
                           boolean finish) {}

    @Nullable
    private static Pending pending;

    /** O estado de um golpe no servidor: a mira no começo do ativo e quem já levou, por acerto. */
    static final class Run {
        int serial = -1;
        float yaw;
        float pitch;
        boolean wore;
        final Map<Integer, Set<Integer>> struck = new HashMap<>();

        void reset(int serial, ServerPlayer player) {
            this.serial = serial;
            yaw = player.getYRot();
            pitch = player.getXRot();
            wore = false;
            struck.clear();
        }
    }

    // --- O que o pipeline lê ---

    public static boolean isMelee(DamageSource source) {
        return source.is(MELEE);
    }

    /** O golpe que está ferindo agora é o pesado da arma? (o laboratório separa o pesado da sequência) */
    public static boolean pendingHeavy() {
        Pending p = pending;
        return p != null && p.heavy;
    }

    /** O acerto em andamento é crítico (ignora a defesa; o número sai como crítico). */
    public static boolean pendingCrit() {
        Pending p = pending;
        return p != null && p.crit;
    }

    /** O acerto em andamento é de uma skill ({@link SkillStrike}), não do golpe comum. */
    public static boolean pendingSkill() {
        Pending p = pending;
        return p != null && p.skill;
    }

    /** O acerto em andamento é um arremate em quem estava aberto ({@link Openings}). */
    public static boolean pendingFinish() {
        Pending p = pending;
        return p != null && p.finish;
    }

    /** O acerto em andamento é do escudo ou do corpo, não da arma. */
    public static boolean pendingBody() {
        Pending p = pending;
        return p != null && p.body;
    }

    /** O acerto em andamento é da arma da outra mão. */
    public static boolean pendingOff() {
        Pending p = pending;
        return p != null && p.off;
    }

    /** O par num item só (katar) soca com uma mão de cada vez: os golpes ímpares da sequência são da outra. */
    private static boolean leftPunch(MeleeMachine.Swing swing) {
        return swing.index() % 2 == 1 && swing.family().paired() && swing.family().heavy().offhand().isEmpty();
    }

    /** Fração da defesa do alvo que o acerto em andamento ignora (a lança perfura). */
    public static float pendingPierce() {
        Pending p = pending;
        return p == null ? 0F : p.pierce;
    }

    /**
     * Golpe comum do jogador (o que a guarda do duelista apara, o que só empurra a sombra solta): o clique do jogo, ou o
     * golpe leve do corpo a corpo que não foi crítico.
     */
    public static boolean isPlainHit(DamageSource source, Player player) {
        if (isMelee(source)) {
            Pending p = pending;
            return source.getDirectEntity() == player && (p == null || !p.crit && !p.heavy);
        }
        return source.is(DamageTypes.PLAYER_ATTACK) && source.getDirectEntity() == player;
    }

    // --- O acerto ---

    /** Um tick ativo do golpe ({@code group}: o acerto, ou {@link MeleeMachine#OFFHAND}). */
    static void activeTick(ServerPlayer player, MeleeMachine.Swing swing, int group, Run run) {
        if (run.serial != swing.serial()) {
            run.reset(swing.serial(), player);         // o primeiro tick ativo: a mira fica
        }
        WeaponFamily.Move move = swing.move();
        boolean off = group == MeleeMachine.OFFHAND;
        if (off && move.offhand().isEmpty()) {
            return;
        }
        Set<Integer> already = run.struck.computeIfAbsent(group, k -> new HashSet<>());
        int room = move.maxTargets() - already.size();
        if (room <= 0) {
            return;
        }
        List<LivingEntity> targets = findTargets(player, move.shape(), run.yaw, run.pitch, already);
        if (targets.isEmpty()) {
            return;
        }
        float power = off ? move.offhand().get().power() : move.power();
        boolean any = false;
        for (LivingEntity target : targets.subList(0, Math.min(room, targets.size()))) {
            already.add(target.getId());
            if (hitOne(player, swing, target, power, off, null)) {
                any = true;
            }
        }
        if (any) {
            if (!run.wore) {
                run.wore = true;
                Equipment.wear(player, player.getMainHandItem(), 1);
            }
            PlayerStatsManager.markCombat(player);
            PacketDistributor.sendToPlayer(player, new MeleeHitPayload(swing.heavy()));
        }
    }

    /**
     * O golpe de uma skill em alvos já escolhidos (quem está em {@code struck} já levou e fica de fora).
     *
     * @param wear gasta a arma se acertar alguém (uma vez por skill)
     * @return acertou alguém
     */
    static boolean skillHit(ServerPlayer player, ResourceLocation familyId, WeaponFamily family, SkillStrike strike,
                            List<LivingEntity> targets, Set<Integer> struck, boolean wear) {
        MeleeMachine.Swing swing = strike.swing(familyId, family);
        boolean any = false;
        for (LivingEntity target : targets) {
            if (struck.size() >= strike.maxTargets()) {
                break;
            }
            if (struck.add(target.getId()) && hitOne(player, swing, target, swing.move().power(), false, strike)) {
                any = true;
            }
        }
        if (any) {
            if (wear) {
                Equipment.wear(player, player.getMainHandItem(), 1);
            }
            PlayerStatsManager.markCombat(player);
            PacketDistributor.sendToPlayer(player, new MeleeHitPayload(true));
        }
        return any;
    }

    /** Um acerto de skill num alvo só, com o golpe já montado (golpe carregado, {@link WindupServer}). */
    static boolean skillHitOne(ServerPlayer player, MeleeMachine.Swing swing, SkillStrike strike, LivingEntity target,
                               boolean off) {
        float power = off ? swing.move().offhand().map(WeaponFamily.Offhand::power).orElse(0F) : swing.move().power();
        return hitOne(player, swing, target, power, off, strike);
    }

    /** O golpe de uma skill agora, na forma dela, virado para {@code yaw} (evento {@code weapon_strike}). */
    public static void skillStrike(ServerPlayer player, SkillStrike strike, float yaw, float pitch) {
        ResourceLocation familyId = WeaponFamilies.current(player);
        WeaponFamily family = WeaponFamilies.get(familyId);
        if (family != null) {
            skillHit(player, familyId, family, strike, findTargets(player, strike.shape(), yaw, pitch, Set.of()),
                    new HashSet<>(), true);
        }
    }

    /** Algum alvo dentro da forma do golpe, mirando agora (o aviso de alcance na mira, no cliente). */
    public static boolean anyInShape(Player player, WeaponFamily.Shape shape) {
        return !findTargets(player, shape, player.getYRot(), player.getXRot(), Set.of()).isEmpty();
    }

    /** Os alvos dentro da forma, do mais perto para o mais longe. */
    static List<LivingEntity> findTargets(Player player, WeaponFamily.Shape shape, float yaw, float pitch,
                                          Set<Integer> skip) {
        MeleeRules rules = MeleeRules.get();
        double reach = shape.reach() + 2.0;
        AABB box = player.getBoundingBox().inflate(reach, reach + rules.reachUp(), reach);
        Vec3 feet = player.position();
        List<LivingEntity> out = new ArrayList<>();
        for (LivingEntity e : player.level().getEntitiesOfClass(LivingEntity.class, box,
                e -> !skip.contains(e.getId()) && isTarget(player, e))) {
            if (inShape(player, e, shape, yaw, pitch, rules) && player.hasLineOfSight(e)) {
                out.add(e);
            }
        }
        out.sort(Comparator.comparingDouble(e -> e.distanceToSqr(feet)));
        return out;
    }

    /** Quem o golpe pode ferir: mobs (não jogadores enquanto o JcJ não está decidido, nem NPCs, nem os bichos dele). */
    public static boolean isTarget(Player player, LivingEntity e) {
        if (e == player || !e.isAlive() || !e.isAttackable() || e.isInvulnerable() || e instanceof Player
                || e instanceof NpcEntity || e instanceof ArmorStand || player.isAlliedTo(e)) {
            return false;
        }
        return !(e instanceof OwnableEntity owned && player.getUUID().equals(owned.getOwnerUUID()));
    }

    /** O alvo está na forma? Arco e círculo na altura do corpo; a linha segue a inclinação do olhar. */
    static boolean inShape(Player player, LivingEntity e, WeaponFamily.Shape shape, float yaw, float pitch,
                           MeleeRules rules) {
        AABB bb = e.getBoundingBox();
        double halfW = e.getBbWidth() / 2.0;
        if (shape.type().equals("line")) {
            Vec3 eye = player.getEyePosition();
            Vec3 dir = Vec3.directionFromRotation(pitch, yaw);
            double side = shape.width() / 2.0;
            // folga vertical: a estocada reta ainda pega o bicho baixo
            AABB fat = bb.inflate(side, side + 0.6, side);
            return fat.contains(eye) || fat.clip(eye, eye.add(dir.scale(shape.range()))).isPresent();
        }
        double bottom = player.getY() - 0.5;
        double top = player.getBoundingBox().maxY + rules.reachUp();
        if (bb.maxY < bottom || bb.minY > top) {
            return false;
        }
        double cx = player.getX();
        double cz = player.getZ();
        float rad = yaw * Mth.DEG_TO_RAD;
        if (shape.type().equals("circle")) {
            cx += -Mth.sin(rad) * shape.offset();
            cz += Mth.cos(rad) * shape.offset();
            double dx = e.getX() - cx;
            double dz = e.getZ() - cz;
            return Math.sqrt(dx * dx + dz * dz) - halfW <= shape.radius();
        }
        double dx = e.getX() - cx;
        double dz = e.getZ() - cz;
        double d = Math.sqrt(dx * dx + dz * dz);
        if (d - halfW > shape.range()) {
            return false;
        }
        if (d < 0.6 || shape.angle() >= 360F) {
            return true;
        }
        float toTarget = (float) (Mth.atan2(-dx, dz) * Mth.RAD_TO_DEG);
        float off = Math.abs(Mth.wrapDegrees(toTarget - yaw));
        float allowance = (float) Math.toDegrees(Math.asin(Math.min(1.0, halfW / d)));
        return off <= shape.angle() / 2F + allowance;
    }

    /** O jogador está atrás do alvo (mais de 120° da frente dele). */
    static boolean behind(Player player, LivingEntity target) {
        float rad = target.yBodyRot * Mth.DEG_TO_RAD;
        Vec3 facing = new Vec3(-Mth.sin(rad), 0, Mth.cos(rad));
        Vec3 toPlayer = new Vec3(player.getX() - target.getX(), 0, player.getZ() - target.getZ());
        if (toPlayer.lengthSqr() < 1.0E-4) {
            return false;
        }
        return facing.dot(toPlayer.normalize()) < Math.cos(Math.toRadians(120));
    }

    /** Um alvo: requisito, acerto, número, dano pelo pipeline, efeito da arma, interrupção. */
    private static boolean hitOne(ServerPlayer player, MeleeMachine.Swing swing, LivingEntity target, float power,
                                  boolean off, @Nullable SkillStrike skill) {
        WeaponFamily family = swing.family();
        WeaponFamily.Move move = swing.move();
        CharacterStats stats = PlayerStatsManager.get(player).stats();
        float weaponAttack = stats.get("physical_attack");
        if (off) {
            // a mão secundária bate com a faixa da arma dela, não com a da principal
            weaponAttack += attackOf(player.getOffhandItem()) - attackOf(player.getMainHandItem());
        }
        float max = Math.max(1F, stats.get("physical_max") + weaponAttack);
        float min = max * Math.min(100F, stats.get("physical_floor")) / 100F;
        boolean body = skill != null && skill.body();
        WeaponEffect base = body ? null : family.effect().orElse(null);
        WeaponEffect effect = base == null ? null : base.boosted(stats, swing.familyId().getPath());
        int stacks = move.effect().stacks();
        SkillStrike.Effect sure = skill == null || base == null ? null : skill.effect().filter(s -> !s.roll()).orElse(null);
        if (sure != null) {
            effect = sure.apply(base, effect);
            stacks = sure.stacks(base, stacks);
        }
        boolean critWeapon = effect != null && effect.type().equals("crit");
        // o efeito garantido da adaga é o próprio crítico; a mão secundária continua no sorteio
        boolean sureCrit = sure != null && critWeapon && !off;
        float critChance = sureCrit ? 100F : stats.get("crit_chance") + (body ? 0F : family.critChance())
                + (critWeapon ? effect.percent() : 0F);
        float critBonus = stats.get("crit_bonus") * (sureCrit ? sure.mul() : 1F);
        var random = player.getRandom();
        boolean crit = random.nextFloat() * 100F < critChance;
        if (!crit) {
            float evasion = target instanceof RpgMob mob ? mob.getEvasion() : 0F;
            if (random.nextFloat() > CharacterStats.hitChance(stats.get("accuracy"), evasion)) {
                DamageNumbers.send(player, target, 0, DamageNumbers.Kind.MISS);
                player.level().playSound(null, target.blockPosition(), SoundEvents.PLAYER_ATTACK_NODAMAGE,
                        SoundSource.PLAYERS, 0.8F, 1.2F);
                return false;
            }
        }
        float amount = crit ? max * (1F + critBonus / 100F) : min + random.nextFloat() * (max - min);
        amount *= power / 100F * (1F + stats.get("damage_" + swing.familyId().getPath()) / 100F);
        if (move.backstab() > 1F && behind(player, target)) {
            amount *= move.backstab();
        }
        boolean finish = skill != null && skill.combo().finisher() > 1F && Openings.isOpen(target);
        if (finish) {
            amount *= skill.combo().finisher();
        }
        float pierce = effect != null && effect.type().equals("pierce") ? effect.percent() / 100F : 0F;
        Optional<Holder.Reference<DamageType>> type = player.level().registryAccess()
                .registryOrThrow(Registries.DAMAGE_TYPE).getHolder(MELEE);
        DamageSource source = type.isPresent() ? new DamageSource(type.get(), player)
                : player.damageSources().playerAttack(player);
        boolean hurt;
        Pending previous = pending;
        pending = new Pending(crit, swing.heavy(), pierce, skill != null, body, off || leftPunch(swing), finish);
        try {
            hurt = target.hurt(source, amount);
        } finally {
            pending = previous;
        }
        if (!hurt) {
            return false;
        }
        if (finish) {
            Openings.finish(player, target);
        }
        WeaponEffects.onHit(player, swing, effect, target, amount, stats.get("effect_chance"), stacks);
        Openings.open(player, target, skill != null ? skill.combo().opens()
                : swing.heavy() ? com.oldstories.spell.SpellRules.get().openings().heavyTicks() : 0);
        if (move.interrupt() && target instanceof GeoRpgMob mob && "small".equals(mob.getSize())) {
            mob.interruptWindup();
        }
        if (skill == null) {
            hitFx(player, family, swing.heavy(), target);
            return true;
        }
        WeaponEffects.control(player, target, skill.controls());
        if (skill.hitFx().isPresent()) {
            playHit(player, skill.hitFx().get(), target, body);
        } else if (!body) {
            hitFx(player, family, true, target);
        }
        skill.markFx().ifPresent(fx -> playHit(player, fx, target, false));
        return true;
    }

    private static float attackOf(ItemStack stack) {
        EquipmentDefinition def = EquipmentDefinition.of(stack);
        return def == null ? 0F : def.stats().getOrDefault("physical_attack", 0F);
    }

    private static void hitFx(ServerPlayer player, WeaponFamily family, boolean heavy, Entity target) {
        Optional<ResourceLocation> fx = heavy && family.heavyHitFx().isPresent() ? family.heavyHitFx() : family.hitFx();
        fx.ifPresent(id -> playHit(player, id, target, false));
    }

    /** @param contact na face do alvo virada para o jogador (o escudo, o corpo), e não no meio dele */
    static void playHit(ServerPlayer player, ResourceLocation fx, Entity target, boolean contact) {
        ServerLevel server = player.serverLevel();
        Vec3 at = target.position().add(0, target.getBbHeight() * 0.55, 0);
        Vec3 dir = at.subtract(player.getEyePosition()).multiply(1, 0, 1);
        dir = dir.lengthSqr() < 1.0E-4 ? new Vec3(0, 0, 1) : dir.normalize();
        FxNet.play(server, fx, contact ? at.subtract(dir.scale(target.getBbWidth() / 2.0)) : at, dir);
    }
}
