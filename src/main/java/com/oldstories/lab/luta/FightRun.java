package com.oldstories.lab.luta;

import java.io.IOException;
import java.io.OutputStreamWriter;
import java.io.Writer;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.UUID;
import java.util.zip.GZIPOutputStream;

import javax.annotation.Nullable;

import com.google.gson.JsonArray;
import com.google.gson.JsonObject;
import com.oldstories.OldStories;
import com.oldstories.entity.BossTelemetry;
import com.oldstories.entity.GeoRpgMob;
import com.oldstories.lab.InputFrame;
import com.oldstories.lab.LabArena;
import com.oldstories.lab.LabMobs;
import com.oldstories.lab.LabRunner;
import com.oldstories.lab.LabTap;
import com.oldstories.lab.corpo.BotPlayer;
import com.oldstories.lab.corpo.CorpoRun;
import com.oldstories.player.PlayerStats;
import com.oldstories.player.PlayerStatsManager;
import com.oldstories.skill.SkillManager;

import net.minecraft.core.BlockPos;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.util.Mth;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;

/**
 * Uma luta da F3 (docs/LAB_COMBATE.md 5.2 a 5.7): monta a arena na vaga, põe o bot com o personagem, espera a
 * proteção de entrada, semeia os sorteios, põe o(s) mob(s), grava a telemetria tick a tick e fecha com o motivo.
 *
 * <p><b>Telemetria</b> ({@code <id>.json.gz}, colunar para o Python ler rápido): o cabeçalho (a luta, a origem, a
 * vaga), uma linha por tick do bot (posição do corpo, yaw, vida, mana, stamina, bandeiras), uma lista por mob que
 * apareceu na arena (lacaios incluídos, desde o tick em que apareceu), os eventos (golpe, impacto com desfecho, ameaça
 * e empurrão, skill, dano, notas da IA) e o fim.
 *
 * <p><b>Integridade:</b> todo tick confere se o bot e cada mob ticaram. Um tick perdido invalida a luta (o achado da
 * interferência, {@link LabArena}): os números dela não entram nas contas.
 */
public final class FightRun {
    public enum State { SETTLING, RUNNING, DONE }

    /** Ticks de "reação" da ameaça contrafactual (5.6): ~300 ms, o meio da faixa do nível médio. Fixo na F3. */
    public static final int THREAT_REACTION_TICKS = 6;
    private static final int JOIN_PROTECTION_TICKS = 61;

    private final Luta luta;
    private final Arena arena;
    private final LabArena.Slot slot;
    private final Path output;
    private final Cerebros.Cerebro brain;
    private final List<com.oldstories.lab.cerebro.Kit> kit;
    private InputFrame lastFrame;
    private BotPlayer bot;
    private State state = State.SETTLING;
    private int settleLeft = JOIN_PROTECTION_TICKS + 20;
    private long t0 = -1;
    private int k = -1;
    private final List<Mob> primary = new ArrayList<>();
    private final Map<UUID, Track> tracks = new LinkedHashMap<>();
    private final List<float[]> botRows = new ArrayList<>();
    private final List<String> intents = new ArrayList<>();
    private final List<JsonObject> events = new ArrayList<>();
    private final List<JsonObject> tickImpacts = new ArrayList<>();
    private final Map<String, Boolean> threatOpen = new HashMap<>();
    private final Map<String, Integer> stateIndex = new LinkedHashMap<>();
    private Vec3 ghostBeforeMobs = Vec3.ZERO;
    private int botLastTick = -1;
    private int frozenTicks;
    private String endReason;
    private String invalid;
    private final long startedNanos = System.nanoTime();

    /** Um participante que não é o bot (mob principal, bando ou lacaio que apareceu na arena). */
    private static final class Track {
        final int index;
        final LivingEntity entity;
        final int k0;
        final boolean primary;
        final List<float[]> rows = new ArrayList<>();
        int lastTick;
        boolean ended;

        Track(int index, LivingEntity entity, int k0, boolean primary) {
            this.index = index;
            this.entity = entity;
            this.k0 = k0;
            this.primary = primary;
            this.lastTick = entity.tickCount;
        }
    }

    FightRun(Luta luta, Arena arena, LabArena.Slot slot, Path output) {
        this.luta = luta;
        this.arena = arena;
        this.slot = slot;
        this.output = output;
        this.brain = Cerebros.of(luta);
        this.kit = com.oldstories.lab.cerebro.Kit.parse(luta.kit());
    }

    public Luta luta() {
        return luta;
    }

    public Arena arena() {
        return arena;
    }

    public BotPlayer bot() {
        return bot;
    }

    public State state() {
        return state;
    }

    public LabArena.Slot slot() {
        return slot;
    }

    public BlockPos origin() {
        return slot.origin;
    }

    public int tick() {
        return k;
    }

    public Vec3 worldCenter() {
        return Vec3.atLowerCornerOf(slot.origin).add(arena.center());
    }

    public List<Vec3> worldPoints() {
        List<Vec3> out = new ArrayList<>();
        for (Vec3 p : arena.points()) out.add(Vec3.atLowerCornerOf(slot.origin).add(p));
        return out;
    }

    /** Os participantes que não são o bot, vivos ou não (o cérebro fotografa todos; a percepção filtra). */
    public List<LivingEntity> vivos() {
        List<LivingEntity> out = new ArrayList<>();
        for (Track t : tracks.values()) {
            if (!t.ended) out.add(t.entity);
        }
        return out;
    }

    /** O mob vivo mais perto do bot (o principal ou o bando). */
    @Nullable
    public LivingEntity nearestMob() {
        LivingEntity best = null;
        double bestD = Double.MAX_VALUE;
        for (Mob m : primary) {
            if (!m.isAlive()) continue;
            double d = m.distanceToSqr(bot);
            if (d < bestD) {
                bestD = d;
                best = m;
            }
        }
        return best;
    }

    // --- começo -----------------------------------------------------------------------------------------------

    void start(MinecraftServer server) {
        ServerLevel level = server.overworld();
        arena.build(level, slot.origin);
        bot = LabRunner.spawnBot(server, botName());
        LabRunner.setBrain(bot, tick -> frame());
        PlayerStats stats = PlayerStatsManager.get(bot);
        if (!luta.classId().equals(stats.getClassId())) {
            PlayerStatsManager.setClass(bot, luta.classId());
        }
        if (stats.getLevel() != luta.level()) {
            PlayerStatsManager.setLevel(bot, luta.level());
        }
        // Classe com árvore de skills: aprende a barra sugerida no rank 1, como a barra fixa de antes
        // (docs/CLASSES_MAGO.md 10.3; a build de referência por nível vem na C6).
        com.oldstories.skill.SkillTrees.labLoadout(bot);
        applyCharacter(luta.personagem());
        bot.removeAllEffects();
        bot.setHealth(bot.getMaxHealth());
        stats.setMana(stats.getMaxMana());
        stats.setStamina(stats.getMaxStamina());
        SkillManager.resetForLab(bot);
        com.oldstories.combat.melee.MeleeServer.resetForLab(bot);   // sem golpe nem carga
        PlayerStatsManager.sync(bot);
        Vec3 p = Vec3.atLowerCornerOf(slot.origin).add(arena.bot());
        float yaw = Cerebros.yawTo(p, Vec3.atLowerCornerOf(slot.origin).add(mobStart(0)));
        bot.teleportTo(level, p.x, p.y, p.z, yaw, 0F);
        bot.setYHeadRot(yaw);
    }

    /**
     * O personagem de referência (docs/LAB_COMBATE.md 5.4) pelo caminho normal do jogo: os pontos gastos um a um como
     * o "+" da tela de personagem e o equipamento na mão. {@code {"pontos": {"intelligence": 9, ...},
     * "equipamento": {"mainhand": "oldstories:veil_staff"}}}.
     */
    private void applyCharacter(@Nullable JsonObject p) {
        if (p == null) return;
        if (p.has("pontos")) {
            for (var e : p.getAsJsonObject("pontos").entrySet()) {
                com.oldstories.player.RpgAttribute a = null;
                for (com.oldstories.player.RpgAttribute x : com.oldstories.player.RpgAttribute.values()) {
                    if (x.id().equals(e.getKey())) a = x;
                }
                if (a == null) {
                    OldStories.LOGGER.warn("lab: atributo desconhecido no personagem: {}", e.getKey());
                    continue;
                }
                for (int i = 0; i < e.getValue().getAsInt(); i++) {
                    PlayerStatsManager.spendPoint(bot, a);
                }
            }
        }
        if (p.has("equipamento")) {
            for (var e : p.getAsJsonObject("equipamento").entrySet()) {
                net.minecraft.world.entity.EquipmentSlot slot = net.minecraft.world.entity.EquipmentSlot.byName(
                        e.getKey());
                net.minecraft.resources.ResourceLocation id = net.minecraft.resources.ResourceLocation.parse(
                        e.getValue().getAsString());
                if (!BuiltInRegistries.ITEM.containsKey(id)) {
                    OldStories.LOGGER.warn("lab: item desconhecido no personagem: {}", id);
                    continue;
                }
                bot.setItemSlot(slot, new net.minecraft.world.item.ItemStack(BuiltInRegistries.ITEM.get(id)));
            }
        }
        PlayerStatsManager.refresh(bot);
    }

    /**
     * Nome (e UUID) tirados do id da luta: dois bots no servidor nunca têm o mesmo UUID (o motor recusa a segunda
     * entidade com um UUID repetido). O UUID não entra no combate: cópias com UUIDs diferentes saem iguais (5.7).
     */
    private String botName() {
        String base = Integer.toHexString((luta.id() + "|" + luta.seed()).hashCode());
        return "lab-" + base;
    }

    /** O ponto do mob {@code i}: o da arena, ou a {@code dist} pedida na reta do bot até o ponto da arena. */
    private Vec3 mobStart(int i) {
        List<Vec3> points = arena.mobs();
        Vec3 base = points.get(Math.min(i, points.size() - 1));
        if (i > 0 && i >= points.size()) {
            // bando maior que os pontos: espalha em volta do último ponto
            double a = i * 2.39996;
            base = base.add(1.6 * Math.cos(a), 0, 1.6 * Math.sin(a));
        }
        if (i == 0 && luta.dist() > 0) {
            Vec3 from = arena.bot();
            Vec3 d = new Vec3(base.x - from.x, 0, base.z - from.z);
            if (d.lengthSqr() > 1.0E-6) {
                Vec3 at = from.add(d.normalize().scale(luta.dist()));
                base = new Vec3(at.x, base.y, at.z);
            }
        }
        return base;
    }

    private InputFrame frame() {
        if (state != State.RUNNING) {
            return InputFrame.idle(Math.max(k, 0), bot.bodyYaw(), 0F);
        }
        lastFrame = brain.next(this, k + 1);   // o quadro do tick que vai começar
        List<JsonObject> brainEvents = brain.eventos();
        if (!brainEvents.isEmpty()) {
            events.addAll(brainEvents);
            brainEvents.clear();
        }
        return lastFrame;
    }

    // --- o tick -----------------------------------------------------------------------------------------------

    /** Depois do tick de cliente do bot (B e C), antes do mundo. */
    void onTickPre(MinecraftServer server) {
        if (state == State.SETTLING) {
            bot.getFoodData().setFoodLevel(20);
            if (settleLeft > 0) {
                settleLeft--;
                return;
            }
            // alinha o começo no relógio do mundo (coisas do mod contam "tick % 20"): replays comparáveis
            if ((server.overworld().getGameTime() + 1) % 20 != 0) {
                return;
            }
            begin(server.overworld());
            return;
        }
        if (state != State.RUNNING) {
            return;
        }
        k++;
        bot.getFoodData().setFoodLevel(20);   // fome fora da luta (o jogador come; o bot não sabe)
        if (bot.tickEvents().contains("esquiva")) {
            // o corpo esquivou de fato neste tick (o pedido do cérebro pode ser recusado por stamina ou recarga)
            events.add(event("esquiva_corpo").o);
        }
    }

    private void begin(ServerLevel level) {
        long seed = luta.seed();
        // o sorteio do mundo, semeado logo antes do nascimento (variações, nível): o mob nasce igual em todo modo
        level.getRandom().setSeed(seed * 31L + 7L);
        bot.getRandom().setSeed(seed * 31L + 11L);
        for (int i = 0; i < Math.max(1, luta.mobs()); i++) {
            Vec3 p = Vec3.atLowerCornerOf(slot.origin).add(mobStart(i));
            float yaw = Cerebros.yawTo(p, bot.position());
            Entity e = LabMobs.spawn(level, luta.mob(), p.x, p.y, p.z, yaw, false);
            if (e != null && e.getId() % 2 != 0) {
                // o motor escolhe a IA completa nos ticks em que tickCount + id é par (Mob.serverAiStep): a paridade
                // do id muda o ritmo das decisões. Replays comparáveis pedem sempre a mesma paridade (5.7).
                e.discard();
                e = LabMobs.spawn(level, luta.mob(), p.x, p.y, p.z, yaw, false);
            }
            if (e == null && i == 0 && luta.dist() > 0) {
                // a distância pedida (encontro de dormente ou neutro) caiu num lugar onde o mob não cabe (teto baixo):
                // nasce no ponto da arena, e a luta registra
                Vec3 q = Vec3.atLowerCornerOf(slot.origin).add(arena.mobs().get(0));
                e = LabMobs.spawn(level, luta.mob(), q.x, q.y, q.z, Cerebros.yawTo(q, bot.position()), false);
                if (e != null && e.getId() % 2 != 0) {
                    e.discard();
                    e = LabMobs.spawn(level, luta.mob(), q.x, q.y, q.z, Cerebros.yawTo(q, bot.position()), false);
                }
                events.add(event("nota").tap(o -> o.addProperty("texto",
                        "não coube na distância pedida; nasceu no ponto da arena")).o);
            }
            if (e instanceof Mob mob) {
                mob.getRandom().setSeed(seed * 31L + 13L + i);
                primary.add(mob);
                track(mob, true);
            } else if (e != null) {
                e.discard();
            }
        }
        if (primary.isEmpty()) {
            invalid = "o mob não nasceu";
        }
        t0 = level.getGameTime();
        k = 0;   // o tick 0 é este: os mobs já ticam no mundo deste tick
        state = State.RUNNING;
        botLastTick = bot.tickCount;
    }

    private Track track(LivingEntity e, boolean isPrimary) {
        return tracks.computeIfAbsent(e.getUUID(), u -> new Track(tracks.size(), e, Math.max(0, k), isPrimary));
    }

    /** Começo do tick dos mobs: a velocidade do fantasma antes dos golpes (o empurrão é a diferença). */
    void onLevelTickPre() {
        if (state == State.RUNNING) {
            ghostBeforeMobs = bot.getDeltaMovement();
        }
    }

    void onLevelTickPost() {
        if (state != State.RUNNING || tickImpacts.isEmpty()) {
            return;
        }
        Vec3 push = bot.getDeltaMovement().subtract(ghostBeforeMobs);
        if (push.lengthSqr() > 1.0E-8) {
            for (JsonObject ev : tickImpacts) {
                if ("acertou".equals(ev.get("desfecho").getAsString())) {
                    ev.add("empurrao", vec(push));
                }
            }
        }
        tickImpacts.clear();
    }

    /** Fim do tick (depois da rede do servidor, A): grava a linha e confere o fim. */
    void onTickPost(MinecraftServer server) {
        if (state != State.RUNNING || k < 0) {
            return;
        }
        ServerLevel level = server.overworld();
        // integridade: todos ticaram?
        if (bot.tickCount == botLastTick && !bot.isDeadOrDying()) {
            frozenTicks++;
        }
        botLastTick = bot.tickCount;
        // participantes novos na arena (lacaios, invocações)
        AABB box = new AABB(slot.origin).inflate(CorpoRun.CLEAR_RADIUS, 24, CorpoRun.CLEAR_RADIUS);
        for (LivingEntity e : level.getEntitiesOfClass(LivingEntity.class, box,
                e -> !(e instanceof Player) && !tracks.containsKey(e.getUUID()))) {
            Track t = track(e, false);
            events.add(event("apareceu").tap(o -> {
                o.addProperty("mob", t.index);
                o.addProperty("tipo", e instanceof com.oldstories.entity.RpgMob rpg && rpg.getMobId() != null
                        ? rpg.getMobId().toString() : BuiltInRegistries.ENTITY_TYPE.getKey(e.getType()).toString());
            }).o);
        }
        recordBot();
        for (Track t : tracks.values()) {
            recordTrack(t);
        }
        // o fim
        if (bot.isDeadOrDying()) {
            finish("derrota");
        } else if (primary.stream().noneMatch(m -> m.isAlive() && !defeated(m))) {
            // o chefe derrotado não morre (o Campeão fica de pé em "derrotado" e o fim da luta é outra cena): vitória
            finish(primary.isEmpty() ? "invalida" : "vitoria");
        } else if (outOfArena(bot.bodyPos())) {
            invalid = "o bot saiu da arena";
            finish("invalida");
        } else if (k + 1 >= luta.maxTicks()) {
            finish("tempo");
        }
    }

    private static boolean defeated(LivingEntity e) {
        return e instanceof GeoRpgMob g && g.isDefeated();
    }

    private boolean outOfArena(Vec3 p) {
        double r = arena.radius() + 3;
        return Math.abs(p.x - slot.origin.getX() - arena.center().x) > r
                || Math.abs(p.z - slot.origin.getZ() - arena.center().z) > r
                || p.y < slot.origin.getY() - 7;
    }

    private void recordBot() {
        Vec3 p = bot.bodyPos();
        PlayerStats stats = PlayerStatsManager.get(bot);
        int flags = (bot.bodyOnGround() ? 1 : 0) | (SkillManager.isDodging(bot) ? 2 : 0)
                | (SkillManager.state(bot).isCasting() ? 4 : 0) | (bot.bodySprinting() ? 8 : 0)
                | (com.oldstories.combat.CombatMode.isActive(bot) ? 16 : 0);
        InputFrame in = lastFrame;
        int keys = in == null ? 0 : (in.up() ? 1 : 0) | (in.down() ? 2 : 0) | (in.left() ? 4 : 0)
                | (in.right() ? 8 : 0) | (in.jump() ? 16 : 0) | (in.sprint() ? 32 : 0) | (in.skill() >= 0 ? 64 : 0)
                | (in.dodge() ? 128 : 0);
        botRows.add(new float[]{
                (float) (p.x - slot.origin.getX()), (float) (p.y - slot.origin.getY()),
                (float) (p.z - slot.origin.getZ()), bot.bodyYaw(), bot.getHealth(), stats.getMana(),
                stats.getStamina(), flags, opportunity(), keys, in == null ? 0F : in.pitch()});
        intents.add(brain.intent());
    }

    /**
     * A oportunidade (docs/LAB_COMBATE.md 7.1): o dano que o bot conseguiria causar nos próximos 20 ticks com o kit
     * (skill pronta a tempo, mana, alcance até o mob mais perto, linha de visão para projétil), em fração da vida
     * máxima do mob. Até duas skills na janela (a recarga global é de 12 ticks). Dano nominal (sem a defesa do mob).
     * Não depende do cérebro: os bots sem cérebro também têm. Sem kit no lote, 0.
     */
    private float opportunity() {
        LivingEntity mob = nearestMob();
        if (kit.isEmpty() || mob == null) return 0F;
        PlayerStats stats = PlayerStatsManager.get(bot);
        com.oldstories.skill.SkillState ss = SkillManager.state(bot);
        long now = bot.serverLevel().getGameTime();
        int intel = stats.getAttribute(com.oldstories.player.RpgAttribute.INTELLIGENCE);
        Vec3 p = bot.bodyPos();
        double gap = Math.hypot(mob.getX() - p.x, mob.getZ() - p.z) - mob.getBbWidth() * 0.5 - 0.3;
        Vec3 eye = p.add(0, bot.getEyeHeight(), 0);
        boolean los = com.oldstories.lab.cerebro.Percepcao.semBloco(bot, eye, mob);
        long busy = Math.max(ss.globalCooldownUntil() - now, ss.isCasting() ? ss.castEnd() - now : 0);
        double best = 0;
        double again = 0;
        for (com.oldstories.lab.cerebro.Kit s : kit) {
            if (!s.ofensiva() || stats.getMana() < s.mana() || gap > s.alcance()) continue;
            if ("projetil".equals(s.tipo()) && !los) continue;
            com.oldstories.skill.Skill sk = com.oldstories.lab.cerebro.CerebroBot.skill(bot, s.slot());
            if (sk == null) continue;
            long ready = Math.max(0, Math.max(busy, ss.cooldownUntil(sk) - now));
            if (ready + s.conjuracao() > 20) continue;
            double d = s.danoCom(intel, stats.stats().get("magic_power"));
            best = Math.max(best, d);
            if (s.recarga() <= 12 && ready + 12 + s.conjuracao() <= 20) again = Math.max(again, d);
        }
        return (float) ((best + (best > 0 ? again : 0)) / Math.max(1F, mob.getMaxHealth()));
    }

    private void recordTrack(Track t) {
        LivingEntity e = t.entity;
        if (t.ended) {
            return;
        }
        boolean alive = e.isAlive() && !e.isRemoved();
        // quem acabou de entrar (lacaio, invocação) ainda não ticou: o primeiro registro não conta como congelado
        if (alive && e.tickCount == t.lastTick && !t.rows.isEmpty()) {
            frozenTicks++;
        }
        t.lastTick = e.tickCount;
        int flags = 0;
        String st = "-";
        int atkTick = -1;
        if (e instanceof Mob m) {
            LivingEntity target = m.getTarget();
            if (target == bot) flags |= 1;
            else if (target != null) flags |= 32;
            if (m.getNavigation().isInProgress()) flags |= 2;
            if (m.getMoveControl().hasWanted()) flags |= 4;
        }
        if (e instanceof GeoRpgMob g) {
            if (g.isAttacking() && g.currentAttack() != null) {
                flags |= 8;
                st = g.currentAttack().anim();
                atkTick = g.currentAttackTick();
            } else {
                st = g.debugState().replaceAll("[0-9/]+", "").trim();
            }
            if (g.isReturningHome()) flags |= 16;
        }
        if (!alive) flags |= 64;
        int si = stateIndex.computeIfAbsent(st, s -> stateIndex.size());
        t.rows.add(new float[]{
                (float) (e.getX() - slot.origin.getX()), (float) (e.getY() - slot.origin.getY()),
                (float) (e.getZ() - slot.origin.getZ()), e.getYRot(), e.getHealth(), flags, si, atkTick});
        if (!alive) {
            t.ended = true;
            events.add(event("morreu").tap(o -> o.addProperty("mob", t.index)).o);
        }
    }

    // --- eventos (LabTap, dano, skill) ------------------------------------------------------------------------

    private record Ev(JsonObject o) {
        Ev tap(java.util.function.Consumer<JsonObject> f) {
            f.accept(o);
            return this;
        }
    }

    private Ev event(String type) {
        JsonObject o = new JsonObject();
        o.addProperty("t", Math.max(k, 0));
        o.addProperty("tipo", type);
        return new Ev(o);
    }

    @Nullable
    private Track trackOf(Entity e) {
        return e == null ? null : tracks.get(e.getUUID());
    }

    void onAttackStarted(GeoRpgMob mob, String anim, int index, @Nullable LivingEntity target) {
        Track t = trackOf(mob);
        if (state == State.RUNNING) {
            brain.golpeComecou(this, mob, anim, k);
        }
        events.add(event("golpe").tap(o -> {
            o.addProperty("mob", t == null ? -1 : t.index);
            o.addProperty("golpe", anim);
            o.addProperty("indice", index);
            o.addProperty("no_bot", target == bot);
            if (target != null) o.addProperty("dist", Math.round(mob.distanceTo(target) * 100) / 100.0);
        }).o);
    }

    void onImpactTick(GeoRpgMob mob, String key, LabTap.Geometry g, @Nullable LivingEntity target) {
        if (target != bot) {
            return;
        }
        boolean threat = wouldHitProjected(mob, g);
        String id = mob.getUUID() + "|" + key;
        threatOpen.merge(id, threat, Boolean::logicalOr);
    }

    void onImpact(GeoRpgMob mob, String key, BossTelemetry.Outcome outcome, double excess,
                  @Nullable LivingEntity target) {
        Track t = trackOf(mob);
        String id = mob.getUUID() + "|" + key;
        Boolean threat = threatOpen.remove(id);
        JsonObject o = event("impacto").tap(e -> {
            e.addProperty("mob", t == null ? -1 : t.index);
            e.addProperty("golpe", key);
            e.addProperty("desfecho", label(outcome));
            if (excess > 0) e.addProperty("falta", Math.round(excess * 1000) / 1000.0);
            e.addProperty("no_bot", target == bot);
            if (threat != null) e.addProperty("ameaca", threat);
            if (outcome == BossTelemetry.Outcome.BLOCKED && target == bot) {
                e.addProperty("esquivando", SkillManager.isDodging(bot));
            }
            float nominal = nominalDamage(mob, key);
            if (nominal > 0) e.addProperty("dano_nominal", Math.round(nominal * 100) / 100.0);
            if (target == bot) {
                e.addProperty("dist", Math.round(Math.hypot(mob.getX() - bot.getX(), mob.getZ() - bot.getZ())
                        * 100) / 100.0);
            }
        }).o;
        if (target == bot && state == State.RUNNING) {
            brain.impacto(this, mob, key, label(outcome), k);
        }
        events.add(o);
        tickImpacts.add(o);
        LoteRunner.tellWatchers(this, (t == null ? "" : "#" + t.index + " ") + key + ": " + label(outcome)
                + (threat != null && threat ? " (ameaça)" : ""));
    }

    void onNote(GeoRpgMob mob, String text) {
        Track t = trackOf(mob);
        events.add(event("nota").tap(o -> {
            o.addProperty("mob", t == null ? -1 : t.index);
            o.addProperty("texto", text);
        }).o);
    }

    void onSkill(int slotIndex) {
        if (state != State.RUNNING) return;
        // o pedido chega na parte C do bot, antes de a luta contar o tick novo: é do tick k + 1 (como o quadro)
        events.add(event("skill").tap(o -> {
            o.addProperty("t", k + 1);
            o.addProperty("slot", slotIndex);
            o.addProperty("mana", PlayerStatsManager.get(bot).getMana());
        }).o);
    }

    void onDamage(LivingEntity victim, DamageSource source, float amount) {
        if (state != State.RUNNING) return;
        Track t = trackOf(victim);
        Entity by = source.getEntity();
        Track from = trackOf(by);
        events.add(event(victim == bot ? "dano_bot" : "dano_mob").tap(o -> {
            if (t != null) o.addProperty("mob", t.index);
            o.addProperty("valor", Math.round(amount * 100) / 100.0);
            o.addProperty("fonte", source.getMsgId());
            if (from != null) o.addProperty("de_mob", from.index);
            if (by == bot) o.addProperty("do_bot", true);
        }).o);
    }

    /** O dano nominal de um impacto da forja ("golpe#n"): ataque do mob × dano do impacto; 0 se não é desses. */
    private static float nominalDamage(GeoRpgMob mob, String key) {
        com.oldstories.mob.MobAttack a = mob.currentAttack();
        int i = key.lastIndexOf('#');
        if (a == null || i < 0) return 0F;
        try {
            int n = Integer.parseInt(key.substring(i + 1)) - 1;
            if (n < 0 || n >= a.hits().size()) return 0F;
            return (float) mob.getAttributeValue(net.minecraft.world.entity.ai.attributes.Attributes.ATTACK_DAMAGE)
                    * a.hits().get(n).damage();
        } catch (NumberFormatException e) {
            return 0F;
        }
    }

    private static String label(BossTelemetry.Outcome o) {
        return switch (o) {
            case HIT -> "acertou";
            case REACH -> "alcance";
            case ARC -> "arco";
            case SIGHT -> "visao";
            case SAFE -> "zona_segura";
            case BLOCKED -> "bloqueado";
            case LINE -> "linha";
            case HEIGHT -> "altura";
            case NO_TARGET -> "sem_alvo";
        };
    }

    /**
     * A ameaça contrafactual (5.6): o golpe acertaria o bot se ele tivesse continuado fazendo o que fazia
     * {@link #THREAT_REACTION_TICKS} ticks antes? Projeta a posição daquele tick pela velocidade daquele tick.
     */
    private boolean wouldHitProjected(GeoRpgMob mob, LabTap.Geometry g) {
        int n = THREAT_REACTION_TICKS;
        Vec3 now = bot.bodyPos();
        Vec3 proj = now;
        int i = botRows.size() - n;   // a linha do tick k-n (a linha do tick k ainda não foi gravada)
        if (i >= 1) {
            float[] a = botRows.get(i - 1);
            float[] b = botRows.get(i);
            Vec3 pb = new Vec3(b[0], b[1], b[2]).add(Vec3.atLowerCornerOf(slot.origin));
            Vec3 v = new Vec3(b[0] - a[0], b[1] - a[1], b[2] - a[2]);
            proj = pb.add(v.x * n, 0, v.z * n);
            proj = new Vec3(proj.x, now.y, proj.z);   // na altura de agora (o chão)
        }
        AABB box = bot.getHitbox().move(proj.subtract(bot.position()));
        if (!g.reach().intersects(box)) {
            return false;
        }
        if (g.fullCircle()) {
            return true;
        }
        double dx = proj.x - mob.getX();
        double dz = proj.z - mob.getZ();
        if (dx * dx + dz * dz < 1.0E-4) {
            return true;
        }
        float toTarget = (float) (Mth.atan2(dz, dx) * Mth.RAD_TO_DEG) - 90F;
        float off = Mth.degreesDifference(g.baseYaw(), toTarget);
        return off >= g.lo() && off <= g.hi();
    }

    // --- o fim ------------------------------------------------------------------------------------------------

    private void finish(String reason) {
        if (state == State.DONE) return;
        endReason = invalid != null || frozenTicks > 0 ? "invalida" : reason;
        if (frozenTicks > 0 && invalid == null) {
            invalid = "congelou " + frozenTicks + " tick(s) de participante";
        }
        state = State.DONE;
        write();
    }

    /** Desliga a luta (servidor parando ou lote cancelado). */
    void abort(String why) {
        if (state == State.DONE) return;
        invalid = why;
        finish("invalida");
    }

    /** Depois do fim: tira o bot, os mobs e o que caiu no chão, e solta a vaga. */
    void cleanup(MinecraftServer server) {
        if (bot != null) {
            LabRunner.removeBot(bot);
        }
        ServerLevel level = server.overworld();
        AABB box = new AABB(slot.origin).inflate(CorpoRun.CLEAR_RADIUS, 24, CorpoRun.CLEAR_RADIUS);
        for (Entity e : level.getEntitiesOfClass(Entity.class, box, e -> !(e instanceof Player))) {
            e.discard();
        }
        LabArena.free(slot);
    }

    public String endReason() {
        return endReason;
    }

    JsonObject summary() {
        JsonObject o = new JsonObject();
        o.addProperty("id", luta.id());
        o.addProperty("motivo", endReason);
        if (invalid != null) o.addProperty("invalida", invalid);
        o.addProperty("ticks", k + 1);
        o.addProperty("vaga", slot.index);
        o.addProperty("arquivo", output.getFileName().toString());
        o.addProperty("ms", (System.nanoTime() - startedNanos) / 1_000_000);
        return o;
    }

    private void write() {
        JsonObject root = new JsonObject();
        JsonObject head = luta.toJson();
        head.addProperty("vaga", slot.index);
        head.add("origem", vec(Vec3.atLowerCornerOf(slot.origin)));
        head.addProperty("t0", t0);
        head.addProperty("reacao_ameaca", THREAT_REACTION_TICKS);
        head.addProperty("versao", 2);   // 2: colunas oportunidade, teclas e pitch no bot (F4)
        head.addProperty("bot_vida_max", bot.getMaxHealth());
        head.addProperty("bot_mana_max", PlayerStatsManager.get(bot).getMaxMana());
        root.add("cabecalho", head);
        root.add("bot", rows(botRows, new int[]{3, 3, 3, 1, 2, 2, 2, 0, 4, 0, 1}));
        JsonObject brainEnd = new JsonObject();
        brain.fim(brainEnd);
        if (brainEnd.size() > 0) root.add("cerebro_fim", brainEnd);
        JsonArray in = new JsonArray();
        intents.forEach(in::add);
        root.add("intencao", in);
        JsonArray mobs = new JsonArray();
        for (Track t : tracks.values()) {
            JsonObject m = new JsonObject();
            m.addProperty("tipo", t.entity instanceof com.oldstories.entity.RpgMob rpg && rpg.getMobId() != null
                    ? rpg.getMobId().toString() : BuiltInRegistries.ENTITY_TYPE.getKey(t.entity.getType()).toString());
            m.addProperty("principal", t.primary);
            m.addProperty("k0", t.k0);
            m.addProperty("vida_max", t.entity.getMaxHealth());
            m.addProperty("largura", t.entity.getBbWidth());
            m.addProperty("altura", t.entity.getBbHeight());
            m.add("linhas", rows(t.rows, new int[]{3, 3, 3, 1, 2, 0, 0, 0}));
            mobs.add(m);
        }
        root.add("mobs", mobs);
        JsonArray states = new JsonArray();
        stateIndex.keySet().forEach(states::add);
        root.add("estados", states);
        JsonArray ev = new JsonArray();
        events.forEach(ev::add);
        root.add("eventos", ev);
        root.add("fim", summary());
        try {
            Files.createDirectories(output.getParent());
            try (Writer w = new OutputStreamWriter(new GZIPOutputStream(Files.newOutputStream(output)),
                    StandardCharsets.UTF_8)) {
                w.write(root.toString());
            }
        } catch (IOException e) {
            OldStories.LOGGER.error("lab: não deu para gravar a luta {}", luta.id(), e);
        }
    }

    /** Colunas arredondadas (casas por coluna) para o arquivo não inchar. */
    private static JsonArray rows(List<float[]> rows, int[] decimals) {
        JsonArray out = new JsonArray();
        for (float[] r : rows) {
            JsonArray a = new JsonArray();
            for (int i = 0; i < r.length; i++) {
                int d = i < decimals.length ? decimals[i] : 2;
                if (d == 0) {
                    a.add(Math.round(r[i]));
                } else {
                    double f = Math.pow(10, d);
                    a.add(Math.round(r[i] * f) / f);
                }
            }
            out.add(a);
        }
        return out;
    }

    private static JsonArray vec(Vec3 v) {
        JsonArray a = new JsonArray();
        a.add(Math.round(v.x * 10000) / 10000.0);
        a.add(Math.round(v.y * 10000) / 10000.0);
        a.add(Math.round(v.z * 10000) / 10000.0);
        return a;
    }
}
