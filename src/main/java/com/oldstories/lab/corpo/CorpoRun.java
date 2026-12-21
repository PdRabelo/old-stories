package com.oldstories.lab.corpo;

import java.io.IOException;
import java.io.Writer;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.List;
import java.util.Locale;

import com.google.gson.JsonArray;
import com.google.gson.JsonObject;
import com.oldstories.OldStories;
import com.oldstories.entity.GeoRpgMob;
import com.oldstories.lab.InputFrame;
import com.oldstories.player.PlayerStats;
import com.oldstories.player.PlayerStatsManager;
import com.oldstories.skill.SkillManager;

import net.minecraft.core.BlockPos;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.core.registries.Registries;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.util.Mth;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.damagesource.DamageTypes;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.phys.Vec3;

/**
 * Uma passada de um roteiro do corpo (docs/LAB_COMBATE.md 4.8), com um jogador falso ou com um jogador de verdade
 * (o lado real da conformidade). Monta a arena, prepara o personagem, conta os ticks a partir do quadro 0, aplica
 * os eventos na fase dos mobs e grava o rastro em JSONL.
 *
 * <p>Linhas do rastro: {@code "lado":"c"} é o corpo do cliente depois do tick k (só no bot; o cliente real grava as
 * dele); {@code "lado":"s"} é o que o servidor vê no começo do tick t (posição do último pacote, vida, stamina,
 * janela da esquiva) e os eventos do tick anterior.
 */
public final class CorpoRun {
    public enum State { SETTLING, WAITING, RUNNING, DONE }

    private final Roteiro roteiro;
    private final ServerPlayer subject;
    private final BotPlayer bot;   // nulo no lado real
    private final BlockPos origin;
    private final Path output;
    private State state = State.SETTLING;
    private int settleLeft;
    private long t0 = -1;
    private final List<JsonObject> rows = new ArrayList<>();
    private final List<JsonObject> pendingEvents = new ArrayList<>();
    private final List<Entity> spawned = new ArrayList<>();
    private float lastHealth;

    public CorpoRun(Roteiro roteiro, ServerPlayer subject, BlockPos origin, Path output) {
        this.roteiro = roteiro;
        this.subject = subject;
        this.bot = subject instanceof BotPlayer b ? b : null;
        this.origin = origin;
        this.output = output;
        // o bot acabou de entrar: espera a proteção de entrada do motor (ServerPlayer.spawnInvulnerableTime, 60
        // ticks), que o jogador real já gastou há muito tempo
        this.settleLeft = roteiro.settle() + (bot != null ? JOIN_PROTECTION_TICKS : 0);
    }

    private static final int JOIN_PROTECTION_TICKS = 61;

    public Roteiro roteiro() {
        return roteiro;
    }

    public ServerPlayer subject() {
        return subject;
    }

    public State state() {
        return state;
    }

    public BlockPos origin() {
        return origin;
    }

    /** Arena, personagem e o teleporte para a partida. */
    public void prepare() {
        ServerLevel level = subject.serverLevel();
        buildArena(level, origin, roteiro);
        PlayerStats stats = PlayerStatsManager.get(subject);
        ResourceLocation classId = ResourceLocation.parse(roteiro.classId());
        if (!classId.equals(stats.getClassId())) {
            PlayerStatsManager.setClass(subject, classId);
        }
        if (stats.getLevel() != roteiro.level()) {
            PlayerStatsManager.setLevel(subject, roteiro.level());
        }
        // Classe com árvore de skills: aprende a barra sugerida no rank 1, como a barra fixa de antes
        // (docs/CLASSES_MAGO.md 10.3; a build de referência por nível vem na C6).
        com.oldstories.skill.SkillTrees.labLoadout(subject);
        subject.removeAllEffects();
        subject.setHealth(subject.getMaxHealth());
        stats.setMana(stats.getMaxMana());
        stats.setStamina(stats.getMaxStamina());
        SkillManager.resetForLab(subject);
        com.oldstories.combat.melee.MeleeServer.resetForLab(subject);   // sem golpe nem carga
        PlayerStatsManager.sync(subject);
        subject.setSprinting(false);
        subject.setDeltaMovement(Vec3.ZERO);
        double[] s = roteiro.start();
        subject.teleportTo(level, origin.getX() + s[0], origin.getY() + s[1], origin.getZ() + s[2],
                roteiro.startYaw(), 0F);
        subject.setYHeadRot(roteiro.startYaw());
        lastHealth = subject.getHealth();
        state = bot != null ? State.SETTLING : State.WAITING;
    }

    /** Lado real: o cliente mandou "começar"; o quadro 0 dele chega junto, antes do próximo tick. */
    public void startNow() {
        t0 = subject.getServer().getTickCount() + 1;
        state = State.RUNNING;
    }

    /** O quadro que o bot joga neste tick (parado enquanto assenta). */
    public InputFrame botFrame() {
        if (state == State.RUNNING) {
            return roteiro.frame((int) (subject.getServer().getTickCount() - t0));
        }
        return roteiro.frame(-1);
    }

    /** Começo do tick (depois do B e C do bot): avança o estado e grava as linhas. */
    public void onTickStart(long tick) {
        if (state == State.SETTLING) {
            if (--settleLeft <= 0) {
                t0 = tick + 1;
                state = State.RUNNING;
            }
            return;
        }
        if (state != State.RUNNING) {
            return;
        }
        int k = (int) (tick - t0);
        if (bot != null && k >= 0) {
            rows.add(clientRow(k));
        }
        if (k >= 0) {
            rows.add(serverRow(k));
        }
        if (k >= roteiro.length() + roteiro.tail()) {
            finish();
        }
    }

    /** Fase dos mobs: os eventos do roteiro marcados para este tick. */
    public void onLevelTick(long tick) {
        if (state != State.RUNNING) {
            return;
        }
        int k = (int) (tick - t0);
        for (Roteiro.Event event : roteiro.events()) {
            if (event.t() == k) {
                apply(event);
            }
        }
    }

    private void apply(Roteiro.Event event) {
        ServerLevel level = subject.serverLevel();
        JsonObject d = event.data();
        JsonObject log = new JsonObject();
        log.addProperty("tipo", event.type());
        switch (event.type()) {
            case "golpe" -> {
                JsonArray de = d.getAsJsonArray("de");
                double ax = subject.getX() + de.get(0).getAsDouble();
                double az = subject.getZ() + de.get(1).getAsDouble();
                float yaw = (float) (Mth.atan2(subject.getZ() - az, subject.getX() - ax) * Mth.RAD_TO_DEG) - 90F;
                float dano = d.has("dano") ? d.get("dano").getAsFloat() : 1F;
                float knockback = d.has("knockback") ? d.get("knockback").getAsFloat() : 0F;
                float lift = d.has("lift") ? d.get("lift").getAsFloat() : 0F;
                String push = d.has("push") ? d.get("push").getAsString() : "forward";
                DamageSource source = new DamageSource(level.registryAccess().registryOrThrow(Registries.DAMAGE_TYPE)
                        .getHolderOrThrow(DamageTypes.MOB_ATTACK), new Vec3(ax, subject.getY(), az));
                Vec3 before = subject.getDeltaMovement();
                boolean hurt = subject.hurt(source, dano);
                if (hurt) {
                    GeoRpgMob.applyPush(ax, az, yaw, subject, knockback, lift, push);
                }
                log.addProperty("acertou", hurt);
                log.add("v_fantasma_antes", vec(before));
                log.add("v_fantasma_depois", vec(subject.getDeltaMovement()));
            }
            case "mob" -> {
                ResourceLocation id = ResourceLocation.parse(d.get("mob").getAsString());
                JsonArray pos = d.getAsJsonArray("pos");
                Entity entity = com.oldstories.lab.LabMobs.spawn(level, id, origin.getX() + pos.get(0).getAsDouble(),
                        origin.getY() + pos.get(1).getAsDouble(), origin.getZ() + pos.get(2).getAsDouble(),
                        d.has("yaw") ? d.get("yaw").getAsFloat() : 0F, !d.has("ia") || !d.get("ia").getAsBoolean());
                if (entity != null) {
                    spawned.add(entity);
                }
                log.addProperty("mob", id.toString());
                log.addProperty("posto", entity != null);
            }
            default -> OldStories.LOGGER.warn("lab: evento desconhecido {} no roteiro {}", event.type(), roteiro.id());
        }
        pendingEvents.add(log);
    }

    private JsonObject clientRow(int k) {
        JsonObject o = new JsonObject();
        o.addProperty("lado", "c");
        o.addProperty("k", k);
        Vec3 p = bot.bodyPos();
        Vec3 v = bot.bodyVel();
        o.addProperty("x", p.x - origin.getX());
        o.addProperty("y", p.y - origin.getY());
        o.addProperty("z", p.z - origin.getZ());
        o.addProperty("vx", v.x);
        o.addProperty("vy", v.y);
        o.addProperty("vz", v.z);
        o.addProperty("chao", bot.bodyOnGround());
        o.addProperty("corre", bot.bodySprinting());
        o.addProperty("pose", bot.bodyPose().name().toLowerCase(Locale.ROOT));
        o.addProperty("yaw", bot.bodyYaw());
        if (!bot.tickEvents().isEmpty()) {
            JsonArray ev = new JsonArray();
            bot.tickEvents().forEach(ev::add);
            o.add("ev", ev);
        }
        return o;
    }

    private JsonObject serverRow(int t) {
        JsonObject o = new JsonObject();
        o.addProperty("lado", "s");
        o.addProperty("t", t);
        o.addProperty("x", subject.getX() - origin.getX());
        o.addProperty("y", subject.getY() - origin.getY());
        o.addProperty("z", subject.getZ() - origin.getZ());
        o.add("v_fantasma", vec(subject.getDeltaMovement()));
        o.addProperty("chao", subject.onGround());
        o.addProperty("vida", subject.getHealth());
        o.addProperty("stamina", PlayerStatsManager.get(subject).getStamina());
        o.addProperty("esquivando", SkillManager.isDodging(subject));
        o.addProperty("conjurando", SkillManager.state(subject).isCasting());
        if (subject.getHealth() < lastHealth) {
            o.addProperty("dano", lastHealth - subject.getHealth());
        }
        lastHealth = subject.getHealth();
        if (!pendingEvents.isEmpty()) {
            JsonArray ev = new JsonArray();
            pendingEvents.forEach(ev::add);
            o.add("ev", ev);
            pendingEvents.clear();
        }
        return o;
    }

    /** A mira como o servidor a vê no momento em que trata o pedido de skill. */
    public void onSkillRequested(int slot) {
        if (state != State.RUNNING) {
            return;
        }
        JsonObject log = new JsonObject();
        log.addProperty("tipo", "skill");
        log.addProperty("slot", slot);
        log.addProperty("yaw", subject.getYRot());
        log.addProperty("pitch", subject.getXRot());
        log.add("olhar", vec(subject.getLookAngle()));
        pendingEvents.add(log);
    }

    private void finish() {
        state = State.DONE;
        for (Entity entity : spawned) {
            entity.discard();
        }
        try {
            Files.createDirectories(output.getParent());
            try (Writer writer = Files.newBufferedWriter(output, StandardCharsets.UTF_8)) {
                JsonObject head = new JsonObject();
                head.addProperty("lado", "cabecalho");
                head.addProperty("roteiro", roteiro.id());
                head.addProperty("sujeito", bot != null ? "bot" : "real");
                head.addProperty("origem", origin.getX() + "," + origin.getY() + "," + origin.getZ());
                head.addProperty("t0", t0);
                writer.write(head + "\n");
                for (JsonObject row : rows) {
                    writer.write(row + "\n");
                }
            }
        } catch (IOException e) {
            OldStories.LOGGER.error("lab: não deu para gravar o rastro {}", output, e);
        }
        OldStories.LOGGER.info("lab: corpo {} ({}) pronto em {}", roteiro.id(), bot != null ? "bot" : "real", output);
    }

    private static JsonArray vec(Vec3 v) {
        JsonArray a = new JsonArray();
        a.add(v.x);
        a.add(v.y);
        a.add(v.z);
        return a;
    }

    /** Limpa um bloco de ar em volta e assenta os blocos do roteiro (relativos à origem). */
    public static void buildArena(ServerLevel level, BlockPos origin, Roteiro roteiro) {
        int minX = 0, minY = 0, minZ = 0, maxX = 0, maxY = 0, maxZ = 0;
        for (Roteiro.Fill f : roteiro.fills()) {
            minX = Math.min(minX, Math.min(f.x1(), f.x2()));
            minY = Math.min(minY, Math.min(f.y1(), f.y2()));
            minZ = Math.min(minZ, Math.min(f.z1(), f.z2()));
            maxX = Math.max(maxX, Math.max(f.x1(), f.x2()));
            maxY = Math.max(maxY, Math.max(f.y1(), f.y2()));
            maxZ = Math.max(maxZ, Math.max(f.z1(), f.z2()));
        }
        clearBox(level, origin, Math.min(minX - 2, -CLEAR_RADIUS), Math.min(minY - 2, -8),
                Math.min(minZ - 2, -CLEAR_RADIUS), Math.max(maxX + 2, CLEAR_RADIUS), Math.max(maxY + 6, 12),
                Math.max(maxZ + 2, CLEAR_RADIUS));
        placeFills(level, origin, roteiro.fills());
    }

    /** Os blocos de uma arena, relativos à origem (o bloco pode trazer propriedades entre colchetes). */
    public static void placeFills(ServerLevel level, BlockPos origin, java.util.List<Roteiro.Fill> fills) {
        for (Roteiro.Fill f : fills) {
            BlockState state = BuiltInRegistries.BLOCK.get(ResourceLocation.parse(f.block().split("\\[")[0]))
                    .defaultBlockState();
            state = withProperties(state, f.block());
            for (BlockPos pos : BlockPos.betweenClosed(origin.offset(f.x1(), f.y1(), f.z1()),
                    origin.offset(f.x2(), f.y2(), f.z2()))) {
                level.setBlock(pos, state, Block.UPDATE_ALL);
            }
        }
    }

    /** Toda arena limpa ao menos esta caixa em volta da origem (as arenas ficam a 256 blocos umas das outras). */
    public static final int CLEAR_RADIUS = 40;

    /** Ar numa caixa relativa à origem (só blocos que não são ar, para ser rápido). */
    public static void clearBox(ServerLevel level, BlockPos origin, int x1, int y1, int z1, int x2, int y2, int z2) {
        BlockState air = Blocks.AIR.defaultBlockState();
        for (BlockPos pos : BlockPos.betweenClosed(origin.offset(x1, y1, z1), origin.offset(x2, y2, z2))) {
            if (!level.getBlockState(pos).isAir()) {
                level.setBlock(pos, air, Block.UPDATE_CLIENTS);
            }
        }
    }

    /** {@code minecraft:oak_stairs[facing=north,half=bottom]}: aplica as propriedades entre colchetes. */
    private static BlockState withProperties(BlockState state, String spec) {
        int open = spec.indexOf('[');
        if (open < 0) {
            return state;
        }
        String body = spec.substring(open + 1, spec.lastIndexOf(']'));
        for (String pair : body.split(",")) {
            String[] kv = pair.split("=");
            var property = state.getBlock().getStateDefinition().getProperty(kv[0].trim());
            if (property != null) {
                state = setValue(state, property, kv[1].trim());
            }
        }
        return state;
    }

    private static <T extends Comparable<T>> BlockState setValue(BlockState state,
            net.minecraft.world.level.block.state.properties.Property<T> property, String value) {
        return property.getValue(value).map(v -> state.setValue(property, v)).orElse(state);
    }
}
