package com.oldstories.combat.melee;

import java.util.ArrayList;
import java.util.Comparator;
import java.util.HashSet;
import java.util.Iterator;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Optional;
import java.util.Set;

import javax.annotation.Nullable;

import com.mojang.serialization.Codec;
import com.mojang.serialization.DataResult;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import com.oldstories.OldStories;
import com.oldstories.entity.GeoRpgMob;
import com.oldstories.entity.NpcEntity;
import com.oldstories.entity.RpgMob;
import com.oldstories.fx.FxNet;

import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.MoverType;
import net.minecraft.world.entity.ai.attributes.AttributeInstance;
import net.minecraft.world.entity.ai.attributes.AttributeModifier;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.ClipContext;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.BlockHitResult;
import net.minecraft.world.phys.HitResult;
import net.minecraft.world.phys.Vec3;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.neoforge.event.tick.ServerTickEvent;

/**
 * Quem a corrida leva na frente do corpo (o bloco {@code carry} do {@link DashSpec}: Avanço de Muralha e Arrastão). O
 * servidor empurra os mobs com a colisão do jogo, um tick de cada vez: nenhum entra em bloco. Eles sobem degrau de 1 bloco.
 */
public final class DashCarry {
    private static final ResourceLocation STEP_ID =
            ResourceLocation.fromNamespaceAndPath(OldStories.MODID, "carried_step");
    private static final double STEP_BONUS = 0.45;
    /** Andou menos que esta parte do empurrão: tem alguma coisa na frente dele. */
    private static final double BLOCKED = 0.5;
    /** De quanto em quanto o sulco confere quem está nele. */
    private static final int FURROW_EVERY = 5;

    /**
     * Prensa: o mob entre o escudo e um bloco sólido na altura do peito. Encerra a corrida na hora.
     *
     * @param strike o golpe em quem está encostado na parede (a forma não conta)
     * @param reach  até quantos blocos de parede o mob levado conta como prensado
     * @param freeze ticks travado depois
     * @param fx     um só por prensa: na face da parede, na altura do pé do mob do meio, virado para fora dela; encolhe se a
     *               parede é baixa
     * @param anim   no lugar da {@code strike_anim}
     */
    record Press(SkillStrike strike, float reach, int freeze, Optional<ResourceLocation> fx, Optional<SkillAnim> anim) {
        static final Codec<Press> CODEC = RecordCodecBuilder.create(i -> i.group(
                SkillStrike.CODEC.fieldOf("strike").forGetter(Press::strike),
                Codec.floatRange(0F, 4F).optionalFieldOf("reach", 1F).forGetter(Press::reach),
                Codec.intRange(0, 60).optionalFieldOf("freeze", 4).forGetter(Press::freeze),
                ResourceLocation.CODEC.optionalFieldOf("fx").forGetter(Press::fx),
                SkillAnim.CODEC.optionalFieldOf("anim").forGetter(Press::anim)
        ).apply(i, Press::new));
    }

    /**
     * O que fica no chão: a cada {@code every} blocos toca um {@code fx}, em rodízio; por {@code ticks}, deixa lento.
     *
     * @param ahead a que distância à frente dos pés (negativo = atrás)
     */
    record Trail(float every, List<ResourceLocation> fx, float width, int ticks, int slow, float ahead) {
        static final Codec<Trail> CODEC = RecordCodecBuilder.create(i -> i.group(
                Codec.floatRange(0.25F, 8F).optionalFieldOf("every", 1F).forGetter(Trail::every),
                ResourceLocation.CODEC.listOf().optionalFieldOf("fx", List.of()).forGetter(Trail::fx),
                Codec.floatRange(0F, 8F).optionalFieldOf("width", 1.5F).forGetter(Trail::width),
                Codec.intRange(0, 1200).optionalFieldOf("ticks", 0).forGetter(Trail::ticks),
                Codec.intRange(1, 6).optionalFieldOf("slow", 2).forGetter(Trail::slow),
                Codec.floatRange(-4F, 4F).optionalFieldOf("ahead", 0F).forGetter(Trail::ahead)
        ).apply(i, Trail::new));
    }

    /**
     * A arma cravada no chão (Arrastão).
     *
     * @param ahead    a que distância dos pés a ponta está (negativo = atrás)
     * @param plantFx  na ponta, no tick {@code plantAt}
     * @param drag     presos ao corpo enquanto corre, em laço ({@link BoneFx})
     * @param strikeFx no golpe do fim, no chão, onde estão os mobs levados
     * @param landFx   no chão, onde cai quem o golpe jogou para o alto
     */
    record Tip(float ahead, int plantAt, Optional<ResourceLocation> plantFx, List<BoneFx> drag,
               Optional<ResourceLocation> strikeFx, Optional<ResourceLocation> landFx) {
        static final Codec<Tip> CODEC = RecordCodecBuilder.create(i -> i.group(
                Codec.floatRange(-4F, 4F).optionalFieldOf("ahead", 1.5F).forGetter(Tip::ahead),
                Codec.intRange(0, 100).optionalFieldOf("plant_at", 0).forGetter(Tip::plantAt),
                ResourceLocation.CODEC.optionalFieldOf("plant_fx").forGetter(Tip::plantFx),
                BoneFx.CODEC.listOf().optionalFieldOf("drag", List.of()).forGetter(Tip::drag),
                ResourceLocation.CODEC.optionalFieldOf("strike_fx").forGetter(Tip::strikeFx),
                ResourceLocation.CODEC.optionalFieldOf("land_fx").forGetter(Tip::landFx)
        ).apply(i, Tip::new));
    }

    /**
     * @param maxSize  o maior porte que é levado
     * @param width    a largura da frente, em blocos
     * @param gap      a folga entre o corpo do jogador e o do mob
     * @param stop     quem não pode ser levado para a corrida (senão ela passa por ele)
     * @param guard    bloqueio frontal ligado e de graça; pede escudo na outra mão
     * @param ground   segue o chão: buraco ou parede encerra
     * @param touchFx  no peito de quem é alcançado, uma vez
     * @param pass     o golpe em quem é alcançado, uma vez por alvo (a forma não conta)
     * @param queue    quem chega depois encosta tantos blocos à frente do anterior (0 = todos na mesma linha)
     * @param then     a skill que sai de graça no fim, se o jogador a aprendeu
     */
    record Spec(String maxSize, float width, float gap, boolean stop, boolean guard, boolean ground,
                Optional<ResourceLocation> touchFx, Optional<SkillStrike> pass, Optional<Press> press,
                Optional<Trail> trail, Optional<Tip> tip, Optional<ResourceLocation> then, float queue) {
        static final Codec<Spec> CODEC = RecordCodecBuilder.<Spec>create(i -> i.group(
                Codec.STRING.optionalFieldOf("max_size", "medium").forGetter(Spec::maxSize),
                Codec.floatRange(0.1F, 8F).optionalFieldOf("width", 2F).forGetter(Spec::width),
                Codec.floatRange(0F, 4F).optionalFieldOf("gap", 0.2F).forGetter(Spec::gap),
                Codec.BOOL.optionalFieldOf("stop", false).forGetter(Spec::stop),
                Codec.BOOL.optionalFieldOf("guard", false).forGetter(Spec::guard),
                Codec.BOOL.optionalFieldOf("ground", false).forGetter(Spec::ground),
                ResourceLocation.CODEC.optionalFieldOf("touch_fx").forGetter(Spec::touchFx),
                SkillStrike.CODEC.optionalFieldOf("pass").forGetter(Spec::pass),
                Press.CODEC.optionalFieldOf("press").forGetter(Spec::press),
                Trail.CODEC.optionalFieldOf("trail").forGetter(Spec::trail),
                Tip.CODEC.optionalFieldOf("tip").forGetter(Spec::tip),
                ResourceLocation.CODEC.optionalFieldOf("then").forGetter(Spec::then),
                Codec.floatRange(0F, 2F).optionalFieldOf("queue", 0F).forGetter(Spec::queue)
        ).apply(i, Spec::new)).validate(s -> WeaponEffects.SIZES.contains(s.maxSize) ? DataResult.success(s)
                : DataResult.error(() -> "max_size \"" + s.maxSize + "\" (use " + WeaponEffects.SIZES + ")"));
    }

    /** O que aconteceu neste tick: nada, parou em {@code target}, ou prensou {@code pressed}. */
    record Outcome(boolean stop, int target, List<LivingEntity> pressed) {
        static final Outcome GO = new Outcome(false, -1, List.of());
    }

    private final Spec spec;
    private final Vec3 dir;
    private final Map<Integer, LivingEntity> carried = new LinkedHashMap<>();
    private final Set<Integer> touched = new HashSet<>();
    private final Vec3 origin;
    private Vec3 lastMark;
    private double nextMark;
    private int marks;

    DashCarry(Spec spec, Vec3 dir, Vec3 origin) {
        this.spec = spec;
        this.dir = dir;
        this.origin = origin;
        this.lastMark = origin.add(dir.scale(spec.trail().map(Trail::ahead).orElse(0F)));
        this.nextMark = spec.trail().map(Trail::every).orElse(1F) / 2.0;     // cada trecho é tocado no meio dele
    }

    /** O mob pode ser tirado do lugar por uma skill corporal, tendo até o porte {@code maxSize}. Chefe nunca. */
    static boolean movable(LivingEntity t, String maxSize) {
        if (BossStun.unmovable(t) || WeaponEffects.SIZES.indexOf(WeaponEffects.sizeOf(t))
                > WeaponEffects.SIZES.indexOf(maxSize) || t.isPassenger() || t.isVehicle()
                || t.getAttributeValue(Attributes.KNOCKBACK_RESISTANCE) >= 1.0) {
            return false;
        }
        return !(t instanceof RpgMob mob && mob.isHeld()) && !(t instanceof GeoRpgMob geo && !geo.canBeMoved());
    }

    /** O golpe de passagem em quem acabou de ser alcançado. */
    interface Pass {
        void hit(SkillStrike strike, LivingEntity target);
    }

    /** Um tick correndo, com o jogador já no lugar novo. */
    Outcome tick(ServerPlayer player, Pass pass) {
        Vec3 now = player.position();
        mark(player, now);
        double half = player.getBbWidth() / 2.0;
        AABB box = player.getBoundingBox().inflate(spec.width() / 2.0 + 2.0, 0.5, spec.width() / 2.0 + 2.0)
                .expandTowards(dir.scale(spec.gap() + 1.0 + spec.queue() * carried.size()));
        List<LivingEntity> near = new ArrayList<>(player.level().getEntitiesOfClass(LivingEntity.class, box,
                t -> !carried.containsKey(t.getId()) && MeleeStrike.isTarget(player, t)));
        near.sort(Comparator.comparingDouble(t -> t.position().subtract(now).dot(dir)));
        for (LivingEntity t : near) {
            Vec3 d = t.position().subtract(now);
            double along = d.dot(dir);
            double mobHalf = t.getBbWidth() / 2.0;
            if (along < 0.0 || along > half + mobHalf + spec.gap() + spec.queue() * carried.size() + 0.05
                    || Math.abs(d.x * dir.z - d.z * dir.x) > spec.width() / 2.0 + mobHalf || !player.hasLineOfSight(t)) {
                continue;
            }
            if (touched.add(t.getId())) {
                spec.touchFx().ifPresent(fx -> FxNet.play(player.serverLevel(), fx,
                        t.position().add(0, t.getBbHeight() * 0.55, 0).subtract(dir.scale(mobHalf)), dir));
                spec.pass().ifPresent(p -> pass.hit(p, t));
            }
            if (!t.isAlive()) {
                continue;
            }
            if (movable(t, spec.maxSize())) {
                carried.put(t.getId(), t);
                step(t, true);
            } else if (spec.stop()) {
                return new Outcome(true, t.getId(), List.of());
            }
        }
        LivingEntity blocked = null;
        int place = 0;
        for (Iterator<LivingEntity> it = carried.values().iterator(); it.hasNext(); ) {
            LivingEntity t = it.next();
            Vec3 d = t.position().subtract(now);
            double along = d.dot(dir);
            double front = half + t.getBbWidth() / 2.0 + spec.gap() + spec.queue() * place;
            if (t.isRemoved() || !t.isAlive() || t.level() != player.level() || along < -0.3 || along > front + 2.0
                    || Math.abs(d.y) > 2.5) {
                step(t, false);
                it.remove();                                // ficou para trás (preso numa cerca, caiu num buraco)
                continue;
            }
            place++;
            t.setDeltaMovement(0, t.getDeltaMovement().y, 0);
            t.hasImpulse = true;
            double need = front - along;
            if (need <= 0.0) {
                continue;
            }
            Vec3 before = t.position();
            t.move(MoverType.SELF, dir.scale(need).add(0, -0.05, 0));   // para baixo: o jogo só sobe degrau no chão
            if (t.position().subtract(before).dot(dir) < need * BLOCKED && chestWall(t, 0.3)) {
                blocked = blocked == null ? t : blocked;
            }
        }
        if (blocked == null) {
            return Outcome.GO;
        }
        List<LivingEntity> pressed = spec.press().isEmpty() ? List.of()
                : carried.values().stream().filter(t -> chestWall(t, spec.press().get().reach())).toList();
        return new Outcome(true, blocked.getId(), pressed);
    }

    /** Há bloco sólido na altura do peito do mob, a até {@code reach} blocos na direção da corrida. */
    private boolean chestWall(LivingEntity t, double reach) {
        AABB bb = t.getBoundingBox();
        double h = bb.getYsize();
        AABB chest = new AABB(bb.minX + 0.05, bb.minY + h * 0.55, bb.minZ + 0.05, bb.maxX - 0.05, bb.minY + h * 0.65,
                bb.maxZ - 0.05).expandTowards(dir.scale(reach + 0.05));
        return !t.level().noBlockCollision(t, chest);
    }

    /** O efeito da prensa na face da parede, atrás do mob do meio. */
    void pressFx(ServerPlayer player, List<LivingEntity> pressed) {
        ResourceLocation fx = spec.press().flatMap(Press::fx).orElse(null);
        if (fx == null || pressed.isEmpty()) {
            return;
        }
        Vec3 side = new Vec3(-dir.z, 0, dir.x);
        LivingEntity t = pressed.stream().sorted(Comparator.comparingDouble(m -> m.position().dot(side))).toList()
                .get(pressed.size() / 2);
        Vec3 chest = t.position().add(0, t.getBbHeight() * 0.6, 0);
        double reach = t.getBbWidth() + spec.press().get().reach() + 0.5;
        BlockHitResult hit = t.level().clip(new ClipContext(chest, chest.add(dir.scale(reach)),
                ClipContext.Block.COLLIDER, ClipContext.Fluid.NONE, t));
        boolean wall = hit.getType() == HitResult.Type.BLOCK && hit.getDirection().getAxis() != Direction.Axis.Y;
        Vec3 at = wall ? hit.getLocation() : chest.add(dir.scale(t.getBbWidth() / 2.0));
        Vec3 out = wall ? Vec3.atLowerCornerOf(hit.getDirection().getNormal()) : dir.scale(-1);
        at = new Vec3(at.x, t.getY(), at.z);
        FxNet.play(player.serverLevel(), fx, at, out, wall ? PRESS_RADIUS[wallHeight(t, at.subtract(out.scale(0.1)))] : 0F, null,
                player, List.of());
    }

    /** O raio do efeito da prensa por altura de parede: a rachadura não pode passar do topo. 0 = o de projeto. */
    private static final float[] PRESS_RADIUS = {0.5F, 0.5F, 1.02F, 0F};

    /** Quantos blocos de parede há de {@code inside} para cima, até 3. */
    private static int wallHeight(LivingEntity t, Vec3 inside) {
        int n = 0;
        while (n < 3) {
            BlockPos pos = BlockPos.containing(inside.x, inside.y + 0.05 + n, inside.z);
            if (t.level().getBlockState(pos).getCollisionShape(t.level(), pos).isEmpty()) {
                break;
            }
            n++;
        }
        return n;
    }

    /** Os trechos do sulco, a cada tantos blocos andados. */
    private void mark(ServerPlayer player, Vec3 now) {
        Trail trail = spec.trail().orElse(null);
        if (trail == null || now.subtract(origin).dot(dir) < nextMark) {
            return;
        }
        nextMark += trail.every();
        piece(player, trail, onGround(player, now.add(dir.scale(trail.ahead()))));
    }

    /** A arma que vinha atrás do corpo passa por baixo dele no fim: mais {@code n} trecho, até onde os mobs estão. */
    void close(ServerPlayer player, int n) {
        Trail trail = spec.trail().orElse(null);
        if (trail != null && trail.ahead() + n * trail.every() < player.getBbWidth() / 2.0 + spec.gap()) {
            piece(player, trail, onGround(player, player.position().add(dir.scale(trail.ahead() + n * trail.every()))));
        }
    }

    private void piece(ServerPlayer player, Trail trail, Vec3 at) {
        if (!trail.fx().isEmpty()) {
            FxNet.play(player.serverLevel(), trail.fx().get(marks++ % trail.fx().size()), at, dir, 0F, null, player, List.of());
        }
        if (trail.ticks() > 0) {
            Vec3 half = dir.scale(trail.every() / 2.0);
            FURROWS.add(new Furrow(player.serverLevel(), lastMark, at.add(half), trail,
                    player.level().getGameTime() + trail.ticks()));
            lastMark = at.add(half);
        }
    }

    private static Vec3 onGround(ServerPlayer player, Vec3 at) {
        double y = WindupServer.ground(player.level(), player, at, 1.05, 1.5);
        return Double.isNaN(y) ? at : new Vec3(at.x, y, at.z);
    }

    // --- A arma no chão ---

    private static final String HELD = "dash";

    /** Um tick do arranque: a ponta entra no chão. */
    void windup(ServerPlayer player, int tick) {
        spec.tip().filter(t -> tick == Math.max(1, t.plantAt())).flatMap(Tip::plantFx).ifPresent(fx -> FxNet.play(
                player.serverLevel(), fx, onGround(player, player.position().add(dir.scale(spec.tip().get().ahead()))), dir, 0F,
                null, player, List.of()));
    }

    /** Começou a andar: os laços da arma, até {@link #release}. */
    void drag(ServerPlayer player, WeaponFamily family, int ticks) {
        List<BoneFx> drag = spec.tip().map(t -> BoneFx.resolve(t.drag(), family, null)).orElse(List.of());
        if (!drag.isEmpty()) {
            dragging = true;
            BoneFx.hold(player, HELD, ticks, drag);
        }
    }

    private boolean dragging;

    /** O golpe do fim: o jorro onde os mobs estão, e onde cai quem subiu. */
    void struck(ServerPlayer player, List<LivingEntity> targets) {
        Tip tip = spec.tip().orElse(null);
        if (tip == null) {
            return;
        }
        Vec3 at = onGround(player, player.position().add(dir.scale(player.getBbWidth() / 2.0 + spec.gap() + 0.2)));
        tip.strikeFx().ifPresent(fx -> FxNet.play(player.serverLevel(), fx, at, dir, 0F, null, player, List.of()));
        tip.landFx().ifPresent(fx -> targets.stream().filter(t -> t.isAlive() && t.getDeltaMovement().y > 0.1)
                .forEach(t -> TOSSED.add(new Tossed(t, fx, dir, t.level().getGameTime()))));
    }

    /** Quem o golpe jogou para o alto, até tocar o chão. */
    private record Tossed(LivingEntity mob, ResourceLocation fx, Vec3 dir, long since) {
        /** Verdadeiro = acabou. */
        boolean tick() {
            long t = mob.level().getGameTime() - since;
            if (mob.isRemoved() || !(mob.level() instanceof ServerLevel level) || t > 80) {
                return true;
            }
            if (t < 3 || !mob.onGround()) {
                return false;
            }
            FxNet.play(level, fx, mob.position(), dir);
            return true;
        }
    }

    private static final List<Tossed> TOSSED = new ArrayList<>();

    /** A corrida parou ou foi cortada: solta todos, e os laços da arma. */
    void release(@Nullable ServerPlayer player) {
        if (dragging && player != null) {
            BoneFx.hold(player, HELD, 0, List.of());
        }
        dragging = false;
        carried.values().forEach(t -> step(t, false));
        carried.clear();
    }

    private static void step(LivingEntity t, boolean on) {
        AttributeInstance step = t.getAttribute(Attributes.STEP_HEIGHT);
        if (step == null) {
            return;
        }
        step.removeModifier(STEP_ID);
        if (on) {
            step.addTransientModifier(new AttributeModifier(STEP_ID, STEP_BONUS, AttributeModifier.Operation.ADD_VALUE));
        }
    }

    // --- O sulco que deixa lento ---

    private record Furrow(ServerLevel level, Vec3 a, Vec3 b, Trail trail, long until) {
        boolean covers(LivingEntity t) {
            Vec3 ab = b.subtract(a).multiply(1, 0, 1);
            Vec3 at = t.position().subtract(a);
            double len = ab.lengthSqr();
            double k = len < 1.0E-6 ? 0.0 : Math.max(0.0, Math.min(1.0, at.multiply(1, 0, 1).dot(ab) / len));
            double reach = trail.width() / 2.0 + t.getBbWidth() / 2.0;
            return at.subtract(ab.scale(k)).multiply(1, 0, 1).lengthSqr() <= reach * reach && Math.abs(at.y) < 1.5;
        }
    }

    private static final List<Furrow> FURROWS = new ArrayList<>();

    @SubscribeEvent
    public static void onServerTick(ServerTickEvent.Post event) {
        TOSSED.removeIf(Tossed::tick);
        if (FURROWS.isEmpty() || event.getServer().getTickCount() % FURROW_EVERY != 0) {
            return;
        }
        FURROWS.removeIf(f -> f.level.getGameTime() >= f.until);
        for (Furrow f : List.copyOf(FURROWS)) {
            double w = f.trail.width() / 2.0 + 1.0;
            for (LivingEntity t : f.level.getEntitiesOfClass(LivingEntity.class, new AABB(f.a, f.b).inflate(w, 1.5, w),
                    t -> t.isAlive() && !(t instanceof Player) && !(t instanceof NpcEntity) && t.onGround()
                            && f.covers(t))) {
                t.addEffect(new MobEffectInstance(MobEffects.MOVEMENT_SLOWDOWN, FURROW_EVERY * 3, f.trail.slow() - 1,
                        false, false, true));
            }
        }
    }

    @SubscribeEvent
    public static void onServerStopped(net.neoforged.neoforge.event.server.ServerStoppedEvent event) {
        FURROWS.clear();
        TOSSED.clear();
    }

    @Nullable
    static Spec of(DashSpec spec) {
        return spec.carry().orElse(null);
    }
}
