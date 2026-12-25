package com.oldstories.lab.luta;

import java.io.IOException;
import java.io.Reader;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.StandardOpenOption;
import java.util.ArrayDeque;
import java.util.ArrayList;
import java.util.Deque;
import java.util.HashMap;
import java.util.Iterator;
import java.util.List;
import java.util.Map;

import javax.annotation.Nullable;

import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;
import com.oldstories.OldStories;
import com.oldstories.entity.BossTelemetry;
import com.oldstories.entity.GeoRpgMob;
import com.oldstories.entity.RpgMob;
import com.oldstories.lab.Lab;
import com.oldstories.lab.LabArena;
import com.oldstories.lab.LabTap;
import com.oldstories.lab.corpo.BotPlayer;

import net.minecraft.network.chat.Component;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.level.GameType;
import net.minecraft.world.phys.Vec3;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.neoforge.event.entity.living.LivingDamageEvent;
import net.neoforged.neoforge.event.entity.player.PlayerEvent;
import net.neoforged.neoforge.event.tick.LevelTickEvent;

/**
 * O lote da F3 (docs/LAB_COMBATE.md 5.1 e 5.2): uma fila de lutas, cada uma numa vaga ({@link LabArena}), N ao mesmo
 * tempo, com o relógio acelerado enquanto ninguém assiste.
 *
 * <p><b>Assistir:</b> quando uma pessoa entra no servidor de laboratório, o relógio volta ao normal (20 ticks por
 * segundo) e fica assim enquanto ela estiver lá; ela entra como espectadora (os mobs não a veem), com operador, e
 * {@code /lab assistir} a leva até uma luta. Como as lutas de replay são determinísticas, {@code /lab rever} roda de
 * novo uma luta gravada, igual, para ela ver.
 */
public final class LoteRunner {
    private LoteRunner() {}

    private static final Deque<Luta> PENDING = new ArrayDeque<>();
    private static final List<FightRun> RUNNING = new ArrayList<>();
    private static final Map<FightRun, Path> OUT_DIRS = new HashMap<>();
    private static String loteName = "";
    private static Path loteDir;
    private static int parallel = 1;
    private static int done;
    private static int total;
    private static int invalid;
    private static boolean sprintingByUs;
    /** Quem pediu a próxima luta pelo jogo (/lab luta, /lab rever): é levado até ela quando ela começa. */
    @Nullable
    public static java.util.UUID pendingWatcher;

    // --- pedidos ----------------------------------------------------------------------------------------------

    public static Path lotesDir() {
        return Lab.dir().resolve("lotes");
    }

    public static Path lutasDir() {
        return Lab.dir().resolve("lutas");
    }

    /** Lê {@code <lab>/lotes/<nome>.json} e põe as lutas na fila. Devolve uma mensagem de erro, ou nulo. */
    @Nullable
    public static String startLote(MinecraftServer server, String name) {
        if (!PENDING.isEmpty() || !RUNNING.isEmpty()) {
            return "já tem lutas rodando (" + status() + ")";
        }
        JsonObject o;
        try (Reader r = Files.newBufferedReader(lotesDir().resolve(name + ".json"), StandardCharsets.UTF_8)) {
            o = JsonParser.parseReader(r).getAsJsonObject();
        } catch (IOException e) {
            return "não achei o lote " + lotesDir().resolve(name + ".json");
        }
        List<Luta> lutas = new ArrayList<>();
        for (JsonElement e : o.getAsJsonArray("lutas")) {
            lutas.add(Luta.parse(e.getAsJsonObject()));
        }
        int p = o.has("paralelo") ? o.get("paralelo").getAsInt() : 16;
        return enqueue(server, name, lutas, p);
    }

    @Nullable
    public static String enqueue(MinecraftServer server, String name, List<Luta> lutas, int p) {
        for (Luta l : lutas) {
            try {
                Arena.read(l.arena());
            } catch (IOException e) {
                return "luta " + l.id() + ": não achei a arena " + Arena.file(l.arena());
            }
        }
        if (!PENDING.isEmpty() || !RUNNING.isEmpty()) {
            return "já tem lutas rodando (" + status() + ")";
        }
        loteName = name;
        loteDir = lutasDir().resolve(name);
        try {
            Files.createDirectories(loteDir);
            Files.deleteIfExists(loteDir.resolve("fim.jsonl"));
        } catch (IOException e) {
            return "não deu para criar " + loteDir;
        }
        boolean anyReplay = lutas.stream().anyMatch(Luta::replay);
        parallel = anyReplay ? 1 : Math.max(1, p);   // replay: uma luta por vez (5.7)
        PENDING.clear();
        PENDING.addAll(lutas);
        done = 0;
        invalid = 0;
        total = lutas.size();
        LabArena.ensureSlots(server.overworld(), Math.max(parallel, maxWantedSlot(lutas) + 1));
        LabTap.set(LISTENER);
        return null;
    }

    private static int maxWantedSlot(List<Luta> lutas) {
        int m = -1;
        for (Luta l : lutas) m = Math.max(m, l.slot());
        return m;
    }

    private static final java.util.Map<String, java.util.List<String>> IDS = new java.util.HashMap<>();
    private static final java.util.Map<String, Long> IDS_MTIME = new java.util.HashMap<>();

    /** Os lotes que existem (para o Tab do {@code /lab rever}). */
    public static java.util.List<String> loteNames() {
        java.util.List<String> out = new ArrayList<>();
        try (var s = Files.list(lotesDir())) {
            s.map(p -> p.getFileName().toString()).filter(n -> n.endsWith(".json"))
                    .forEach(n -> out.add(n.substring(0, n.length() - 5)));
        } catch (IOException e) {
            // sem pasta de lotes: nada a sugerir
        }
        java.util.Collections.sort(out);
        return out;
    }

    /** Os ids das lutas de um lote (para o Tab), lidos uma vez por versão do arquivo: o lote da F4 tem megabytes. */
    public static synchronized java.util.List<String> ids(String name) {
        Path f = lotesDir().resolve(name + ".json");
        try {
            long mt = Files.getLastModifiedTime(f).toMillis();
            if (!Long.valueOf(mt).equals(IDS_MTIME.get(name))) {
                java.util.List<String> out = new ArrayList<>();
                try (Reader r = Files.newBufferedReader(f, StandardCharsets.UTF_8)) {
                    for (JsonElement e : JsonParser.parseReader(r).getAsJsonObject().getAsJsonArray("lutas")) {
                        out.add(e.getAsJsonObject().get("id").getAsString());
                    }
                }
                IDS.put(name, out);
                IDS_MTIME.put(name, mt);
            }
        } catch (IOException | RuntimeException e) {
            return java.util.List.of();
        }
        return IDS.getOrDefault(name, java.util.List.of());
    }

    /** Lê a luta {@code id} do lote {@code name} (para rever). */
    @Nullable
    public static Luta find(String name, String id) {
        try (Reader r = Files.newBufferedReader(lotesDir().resolve(name + ".json"), StandardCharsets.UTF_8)) {
            JsonObject o = JsonParser.parseReader(r).getAsJsonObject();
            for (JsonElement e : o.getAsJsonArray("lutas")) {
                JsonObject l = e.getAsJsonObject();
                if (id.equals(l.get("id").getAsString())) {
                    Luta luta = Luta.parse(l);
                    // a vaga em que ela rodou (a mesma origem dá a mesma conta de ponto flutuante)
                    Path fim = lutasDir().resolve(name).resolve("fim.jsonl");
                    if (luta.slot() < 0 && Files.exists(fim)) {
                        for (String line : Files.readAllLines(fim, StandardCharsets.UTF_8)) {
                            JsonObject f = JsonParser.parseString(line).getAsJsonObject();
                            if (id.equals(f.get("id").getAsString()) && f.has("vaga")) {
                                luta = luta.withSlot(f.get("vaga").getAsInt());
                            }
                        }
                    }
                    return luta;
                }
            }
        } catch (IOException | RuntimeException e) {
            OldStories.LOGGER.warn("lab: não deu para ler o lote {}", name, e);
        }
        return null;
    }

    public static void cancel(MinecraftServer server) {
        PENDING.clear();
        for (FightRun f : new ArrayList<>(RUNNING)) {
            f.abort("cancelada");
            closeFight(server, f);
        }
        RUNNING.clear();
    }

    public static String status() {
        if (total == 0) {
            return "lote nenhum";
        }
        return "lote " + loteName + " " + done + "/" + total + " feitas, " + RUNNING.size() + " rodando, "
                + PENDING.size() + " na fila" + (invalid > 0 ? ", " + invalid + " inválidas" : "")
                + (watchers(null) > 0 ? ", assistindo (tempo real)" : "");
    }

    public static boolean busy() {
        return !PENDING.isEmpty() || !RUNNING.isEmpty();
    }

    public static List<FightRun> running() {
        return RUNNING;
    }

    // --- o relógio --------------------------------------------------------------------------------------------

    /** Depois do tick de cliente dos bots (LabRunner). */
    public static void onTickPre(MinecraftServer server) {
        if (!busy()) {
            return;
        }
        ServerLevel level = server.overworld();
        // começa o que couber (vaga livre e pronta), só nos ticks múltiplos de 20: o bot entra sempre na mesma fase
        // do relógio em relação ao começo da luta (a sincronia de atributos e de stats do jogador vai pelo tickCount
        // dele, a cada 2 e a cada N ticks), e a mesma luta sai igual em qualquer momento do lote
        while (!PENDING.isEmpty() && RUNNING.size() < parallel && level.getGameTime() % 20 == 0) {
            Luta next = PENDING.peekFirst();
            LabArena.Slot slot = LabArena.acquire(level, next.slot());
            if (slot == null) {
                break;
            }
            PENDING.pollFirst();
            try {
                FightRun f = new FightRun(next, Arena.read(next.arena()), slot,
                        loteDir.resolve(next.id() + ".json.gz"));
                f.start(server);
                RUNNING.add(f);
                if (pendingWatcher != null) {
                    // quem pediu a luta no jogo vai direto para ela, sem precisar do /lab assistir
                    ServerPlayer p = server.getPlayerList().getPlayer(pendingWatcher);
                    pendingWatcher = null;
                    if (p != null) watch(p, f);
                }
            } catch (Exception e) {
                OldStories.LOGGER.error("lab: luta {} não começou", next.id(), e);
                LabArena.free(slot);
                done++;
                invalid++;
            }
        }
        for (FightRun f : RUNNING) {
            f.onTickPre(server);
        }
    }

    /** Depois da rede do servidor (A dos bots). */
    public static void onTickPost(MinecraftServer server) {
        if (!busy()) {
            if (sprintingByUs) {
                server.tickRateManager().stopSprinting();
                sprintingByUs = false;
            }
            LabTap.set(null);
            return;
        }
        for (Iterator<FightRun> it = RUNNING.iterator(); it.hasNext();) {
            FightRun f = it.next();
            f.onTickPost(server);
            if (f.state() == FightRun.State.DONE) {
                it.remove();
                closeFight(server, f);
            }
        }
        // o relógio: acelerado sem ninguém assistindo, normal com gente
        boolean watched = watchers(server) > 0;
        if (watched && server.tickRateManager().isSprinting()) {
            server.tickRateManager().stopSprinting();
            sprintingByUs = false;
        } else if (!watched && !server.tickRateManager().isSprinting() && Lab.enabled()) {
            server.tickRateManager().requestGameToSprint(Integer.MAX_VALUE / 2);
            sprintingByUs = true;
        }
    }

    private static void closeFight(MinecraftServer server, FightRun f) {
        for (ServerPlayer p : server.getPlayerList().getPlayers()) {
            if (!(p instanceof BotPlayer) && total <= 3) {   // luta pedida no jogo: conta como acabou
                JsonObject s = f.summary();
                p.sendSystemMessage(Component.literal("lab: " + f.luta().id() + " acabou: " + s.get("motivo").getAsString()
                        + (s.has("invalida") ? " (" + s.get("invalida").getAsString() + ")" : "")
                        + " em " + String.format("%.1f", s.get("ticks").getAsInt() / 20.0) + " s"));
            }
        }
        f.cleanup(server);
        done++;
        if ("invalida".equals(f.endReason())) invalid++;
        try {
            Files.writeString(loteDir.resolve("fim.jsonl"), f.summary() + "\n", StandardCharsets.UTF_8,
                    StandardOpenOption.CREATE, StandardOpenOption.APPEND);
        } catch (IOException e) {
            OldStories.LOGGER.error("lab: não deu para gravar o fim da luta {}", f.luta().id(), e);
        }
        if (!busy()) {
            OldStories.LOGGER.info("lab: lote {} terminou: {} lutas, {} inválidas", loteName, done, invalid);
            for (ServerPlayer p : server.getPlayerList().getPlayers()) {
                if (!(p instanceof BotPlayer)) {
                    p.sendSystemMessage(Component.literal("lab: lote " + loteName + " terminou (" + done
                            + " lutas, " + invalid + " inválidas)"));
                }
            }
        }
    }

    public static void onServerStopping() {
        PENDING.clear();
        RUNNING.clear();
        LabArena.forgetSlots();
        LabTap.set(null);
        total = 0;
    }

    // --- a escuta ---------------------------------------------------------------------------------------------

    @Nullable
    private static FightRun fightOf(LivingEntity e) {
        for (FightRun f : RUNNING) {
            if (f.bot() == e) return f;
        }
        LabArena.Slot s = LabArena.slotAt(e.getX(), e.getZ());
        if (s == null) return null;
        for (FightRun f : RUNNING) {
            if (f.slot() == s) return f;
        }
        return null;
    }

    private static final LabTap.Listener LISTENER = new LabTap.Listener() {
        @Override
        public void attackStarted(GeoRpgMob mob, String anim, int index, @Nullable LivingEntity target) {
            FightRun f = fightOf(mob);
            if (f != null) f.onAttackStarted(mob, anim, index, target);
        }

        @Override
        public void impactTick(GeoRpgMob mob, String key, LabTap.Geometry geometry, @Nullable LivingEntity target) {
            FightRun f = fightOf(mob);
            if (f != null) f.onImpactTick(mob, key, geometry, target);
        }

        @Override
        public void impact(GeoRpgMob mob, String key, BossTelemetry.Outcome outcome, double excess,
                           @Nullable LivingEntity target) {
            FightRun f = fightOf(mob);
            if (f != null) f.onImpact(mob, key, outcome, excess, target);
        }

        @Override
        public void note(GeoRpgMob mob, String text) {
            FightRun f = fightOf(mob);
            if (f != null) f.onNote(mob, text);
        }

        @Override
        public void abilityStarted(RpgMob mob, String name, Vec3 origin, float radius, int windup,
                                   @Nullable LivingEntity target) {
            FightRun f = fightOf(mob);
            if (f != null) f.onAbilityStarted(mob, name, origin, radius, windup, target);
        }

        @Override
        public void abilityLanded(RpgMob mob, String name, Vec3 origin, float radius, @Nullable LivingEntity target) {
            FightRun f = fightOf(mob);
            if (f != null) f.onAbilityLanded(mob, name, origin, radius, target);
        }

        @Override
        public void rayAimed(com.oldstories.entity.GeoRpgMob mob, float lead, int lockIn, int fireIn) {
            FightRun f = fightOf(mob);
            if (f != null) f.onRayAimed(mob, lead, lockIn, fireIn);
        }

        @Override
        public void rayFired(com.oldstories.entity.GeoRpgMob mob, Vec3 from, Vec3 to, boolean struck,
                             @Nullable LivingEntity target) {
            FightRun f = fightOf(mob);
            if (f != null) f.onRayFired(mob, from, to, struck, target);
        }

        @Override
        public void beamTick(com.oldstories.entity.GeoRpgMob mob, Vec3 from, Vec3 to, boolean struck,
                             @Nullable LivingEntity target) {
            FightRun f = fightOf(mob);
            if (f != null) f.onBeamTick(mob, from, to, struck, target);
        }

        @Override
        public void beamAimed(com.oldstories.entity.GeoRpgMob mob, float turn, int startIn, int endIn) {
            FightRun f = fightOf(mob);
            if (f != null) f.onBeamAimed(mob, turn, startIn, endIn);
        }

        @Override
        public void reaction(LivingEntity attacker, LivingEntity target, Object cast) {
            FightRun f = target instanceof com.oldstories.entity.RpgMob mob ? fightOf(mob) : null;
            if (f != null) f.onReaction(String.valueOf(cast));
        }

        @Override
        public void held(com.oldstories.entity.GeoRpgMob mob, String anim, int ticks) {
            FightRun f = fightOf(mob);
            if (f != null) f.onHeld(mob, anim, ticks);
        }

        @Override
        public void waveLaunched(com.oldstories.entity.GeoRpgMob mob, String name, Vec3 from, Vec3 dir, double step,
                                 double range, double half) {
            FightRun f = fightOf(mob);
            if (f != null) f.onWave(mob, name, from, dir, step, range, half);
        }

        @Override
        public void leapAimed(com.oldstories.entity.GeoRpgMob mob, String name, Vec3 at, int ticks) {
            FightRun f = fightOf(mob);
            if (f != null) f.onLeapAimed(mob, name, at, ticks);
        }

        @Override
        public void arenaBlow(com.oldstories.entity.GeoRpgMob mob, String name, double safe, int ticks) {
            FightRun f = fightOf(mob);
            if (f != null) f.onArenaBlow(mob, name, safe, ticks);
        }

        @Override
        public void lineMarked(com.oldstories.entity.GeoRpgMob mob, String name, Vec3 a, Vec3 b, double half, int ticks) {
            FightRun f = fightOf(mob);
            if (f != null) f.onLineMarked(mob, name, a, b, half, ticks);
        }

        @Override
        public void swing(RpgMob mob, LivingEntity target, boolean landed, boolean ranged) {
            FightRun f = fightOf(mob);
            if (f != null) f.onSwing(mob, target, landed, ranged);
        }
    };

    public static void onSkillRequested(ServerPlayer player, int slot) {
        if (player instanceof BotPlayer) {
            FightRun f = fightOf(player);
            if (f != null) f.onSkill(slot);
        }
    }

    /** A skill saiu (custo pago): conta como uso ({@code LabHooks.skillReleased}). */
    public static void onSkillReleased(ServerPlayer player, net.minecraft.resources.ResourceLocation id) {
        if (player instanceof BotPlayer) {
            FightRun f = fightOf(player);
            if (f != null) f.onSkillReleased(id);
        }
    }

    @SubscribeEvent
    public static void onDamage(LivingDamageEvent.Post event) {
        if (RUNNING.isEmpty()) return;
        FightRun f = fightOf(event.getEntity());
        if (f != null) f.onDamage(event.getEntity(), event.getSource(), event.getNewDamage());
    }

    @SubscribeEvent
    public static void onLevelTickPre(LevelTickEvent.Pre event) {
        if (RUNNING.isEmpty() || !(event.getLevel() instanceof ServerLevel)) return;
        for (FightRun f : RUNNING) f.onLevelTickPre();
    }

    @SubscribeEvent
    public static void onLevelTickPost(LevelTickEvent.Post event) {
        if (RUNNING.isEmpty() || !(event.getLevel() instanceof ServerLevel)) return;
        for (FightRun f : RUNNING) f.onLevelTickPost();
    }

    // --- quem assiste -----------------------------------------------------------------------------------------

    /** Gente de verdade no servidor (o relógio fica normal enquanto houver). */
    public static int watchers(@Nullable MinecraftServer server) {
        MinecraftServer s = server != null ? server : net.neoforged.neoforge.server.ServerLifecycleHooks.getCurrentServer();
        if (s == null) return 0;
        int n = 0;
        for (ServerPlayer p : s.getPlayerList().getPlayers()) {
            if (!(p instanceof BotPlayer)) n++;
        }
        return n;
    }

    @SubscribeEvent
    public static void onLogin(PlayerEvent.PlayerLoggedInEvent event) {
        if (!Lab.enabled() || !(event.getEntity() instanceof ServerPlayer p) || p instanceof BotPlayer) {
            return;
        }
        MinecraftServer server = p.getServer();
        server.getPlayerList().op(p.getGameProfile());
        p.setGameMode(GameType.SPECTATOR);
        if (server.tickRateManager().isSprinting()) {
            server.tickRateManager().stopSprinting();
            sprintingByUs = false;
        }
        p.sendSystemMessage(Component.literal("§6Laboratório de combate.§r O relógio está normal enquanto você "
                + "estiver aqui. §e/lab assistir§r vai até uma luta; §e/lab luta <mob> [arena] [bot] [semente]§r "
                + "começa uma; §e/lab rever <lote> <luta>§r roda de novo uma luta gravada; §e/tick rate 10§r deixa "
                + "em câmera lenta. " + status()));
        if (!RUNNING.isEmpty()) {
            watch(p, RUNNING.get(0));
        }
    }

    /** Leva quem assiste para cima da arena, olhando o centro. */
    public static void watch(ServerPlayer p, FightRun f) {
        Vec3 c = f.worldCenter();
        Vec3 eye = c.add(0, 9, -14);
        float yaw = Cerebros.yawTo(eye, c);
        float pitch = Cerebros.pitchTo(eye, c);
        p.setGameMode(GameType.SPECTATOR);
        p.teleportTo(p.serverLevel(), eye.x, eye.y, eye.z, yaw, pitch);
        p.sendSystemMessage(Component.literal("lab: assistindo " + f.luta().id() + " (" + f.luta().mob() + ", arena "
                + f.luta().arena() + ", bot " + f.luta().bot() + ", semente " + f.luta().seed() + ")"));
    }

    /** O desfecho de cada impacto na barra de quem está perto da arena. */
    static void tellWatchers(FightRun f, String text) {
        if (f.bot() == null) return;
        for (ServerPlayer p : f.bot().serverLevel().players()) {
            if (!(p instanceof BotPlayer) && p.distanceToSqr(f.worldCenter()) < 80 * 80) {
                p.displayClientMessage(Component.literal(text), true);
            }
        }
    }
}
