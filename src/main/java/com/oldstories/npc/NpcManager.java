package com.oldstories.npc;

import java.util.HashSet;
import java.util.List;
import java.util.Set;

import com.oldstories.OldStories;
import com.oldstories.dialogue.DialogueCondition;
import com.oldstories.entity.NpcEntity;
import com.oldstories.registry.ModEntities;

import net.minecraft.core.BlockPos;
import net.minecraft.core.registries.Registries;
import net.minecraft.resources.ResourceKey;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.level.ChunkPos;
import net.minecraft.world.phys.AABB;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.neoforge.event.server.ServerStoppedEvent;
import net.neoforged.neoforge.event.tick.ServerTickEvent;

/**
 * NPCs com lugar (HISTORIA_MODELO.md seção 8): para cada definição com "position", garante que exista exatamente
 * um NPC "gerenciado" ali enquanto ele deve existir ("visible_when" vale e não está aposentado), e some com ele
 * quando deixa de dever. Só age onde a área está carregada (blocos e entidades), a cada 2 segundos.
 *
 * NPCs colocados por GM (/oldstories npc spawn) não são gerenciados e nunca são tocados aqui. Um NPC gerenciado
 * cuja definição sumiu, perdeu a posição ou mudou de lugar some sozinho ({@link NpcEntity#aiStep}).
 */
public final class NpcManager {
    private NpcManager() {}

    private static final int INTERVAL_TICKS = 40;
    /** Raio de busca do NPC em volta do lugar dele. */
    private static final double SEARCH = 8.0;
    /** Quanto o NPC gerenciado pode estar longe do lugar antes de ser trocado (posição mudou no JSON). */
    public static final double MAX_DRIFT = 2.0;

    private static final Set<ResourceLocation> WARNED = new HashSet<>();

    @SubscribeEvent
    public static void onServerTick(ServerTickEvent.Post event) {
        MinecraftServer server = event.getServer();
        if (server.getTickCount() % INTERVAL_TICKS == 0) {
            tick(server);
        }
    }

    @SubscribeEvent
    public static void onServerStopped(ServerStoppedEvent event) {
        WARNED.clear();
    }

    public static void tick(MinecraftServer server) {
        for (ResourceLocation id : Set.copyOf(NpcDefinition.ids())) {
            NpcDefinition definition = NpcDefinition.get(id);
            if (definition == null || definition.position().isEmpty()) {
                continue;
            }
            NpcDefinition.Position position = definition.position().get();
            ServerLevel level = server.getLevel(ResourceKey.create(Registries.DIMENSION, position.dimension()));
            if (level == null) {
                continue;
            }
            BlockPos block = BlockPos.containing(position.x(), position.y(), position.z());
            if (!level.isLoaded(block) || !level.areEntitiesLoaded(ChunkPos.asLong(block))) {
                continue;
            }
            List<NpcEntity> found = level.getEntitiesOfClass(NpcEntity.class, new AABB(block).inflate(SEARCH),
                    npc -> npc.isManaged() && id.equals(npc.getNpcId()));
            if (definition.retired() || !visible(id, definition, server)) {
                found.forEach(Entity::discard);
                continue;
            }
            if (found.isEmpty()) {
                spawn(level, id, position);
            } else {
                for (int i = 1; i < found.size(); i++) {
                    found.get(i).discard();
                }
            }
        }
    }

    /** "visible_when" sem jogador. Condição que depende de jogador conta como verdadeira (o verificador proíbe). */
    public static boolean visible(ResourceLocation id, NpcDefinition definition, MinecraftServer server) {
        for (DialogueCondition condition : definition.visibleWhen()) {
            Boolean value = condition.testWorld(server);
            if (value == null) {
                if (WARNED.add(id)) {
                    OldStories.LOGGER.warn("NPC {}: visible_when com condição de jogador ({}); ignorada", id,
                            condition.type());
                }
                continue;
            }
            if (!value) {
                return false;
            }
        }
        return true;
    }

    private static void spawn(ServerLevel level, ResourceLocation id, NpcDefinition.Position position) {
        NpcEntity npc = ModEntities.NPC.get().create(level);
        if (npc == null) {
            return;
        }
        npc.moveTo(position.x(), position.y(), position.z(), position.yaw(), 0F);
        npc.setYHeadRot(position.yaw());
        npc.setYBodyRot(position.yaw());
        npc.setNpcId(id);
        npc.setManaged(true);
        level.addFreshEntity(npc);
    }
}
