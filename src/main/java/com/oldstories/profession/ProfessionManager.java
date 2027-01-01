package com.oldstories.profession;

import java.util.ArrayList;
import java.util.List;

import com.oldstories.OldStories;
import com.oldstories.network.SyncProfessionsPayload;
import com.oldstories.registry.ModAttachments;

import net.minecraft.ChatFormatting;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.neoforged.neoforge.network.PacketDistributor;

/**
 * Regras das profissões no servidor (docs/OFICIOS_FERRARIA.md seção 4): aprender, ganhar XP, subir de nível,
 * conferir travas e mandar o estado ao cliente.
 */
public final class ProfessionManager {
    private ProfessionManager() {}

    public enum LearnResult { LEARNED, ALREADY_HAS, SLOT_TAKEN, UNKNOWN }

    public static PlayerProfessions get(ServerPlayer player) {
        return player.getData(ModAttachments.PLAYER_PROFESSIONS);
    }

    public static boolean has(ServerPlayer player, ResourceLocation id) {
        return get(player).has(id);
    }

    /** Nível na profissão; 0 se o jogador não a tem. */
    public static int level(ServerPlayer player, ResourceLocation id) {
        PlayerProfessions p = get(player);
        return p.has(id) ? p.progress(id).level() : 0;
    }

    public static boolean slotFree(ServerPlayer player, ProfessionDefinition.Kind kind) {
        return get(player).slot(kind) == null;
    }

    /** O que aconteceria se o jogador aprendesse agora (sem mudar nada). */
    public static LearnResult check(ServerPlayer player, ResourceLocation id) {
        ProfessionDefinition def = ProfessionDefinition.get(id);
        if (def == null) {
            return LearnResult.UNKNOWN;
        }
        PlayerProfessions p = get(player);
        if (p.has(id)) {
            return LearnResult.ALREADY_HAS;
        }
        return p.slot(def.kind()) != null ? LearnResult.SLOT_TAKEN : LearnResult.LEARNED;
    }

    /** Aprende a profissão no slot do tipo dela, se estiver livre. O progresso antigo dela, se houver, volta. */
    public static LearnResult learn(ServerPlayer player, ResourceLocation id) {
        LearnResult result = check(player, id);
        if (result != LearnResult.LEARNED) {
            if (result == LearnResult.UNKNOWN) {
                OldStories.LOGGER.warn("Profissão {} não existe", id);
            }
            return result;
        }
        ProfessionDefinition def = ProfessionDefinition.get(id);
        get(player).setSlot(def.kind(), id);
        player.sendSystemMessage(Component.translatable("message.oldstories.profession.learned", def.name())
                .withStyle(ChatFormatting.GOLD));
        player.level().playSound(null, player.blockPosition(), SoundEvents.PLAYER_LEVELUP, SoundSource.PLAYERS,
                0.6F, 0.8F);
        sync(player);
        return result;
    }

    /** Esvazia o slot (GM; a troca de verdade está em aberto). O progresso fica guardado. */
    public static ResourceLocation forget(ServerPlayer player, ProfessionDefinition.Kind kind) {
        PlayerProfessions p = get(player);
        ResourceLocation old = p.slot(kind);
        p.setSlot(kind, null);
        sync(player);
        return old;
    }

    /** XP numa profissão que o jogador tem (sem ela, não ganha nada). Sobe de nível quantas vezes couber. */
    public static void addXp(ServerPlayer player, ResourceLocation id, int amount) {
        ProfessionDefinition def = ProfessionDefinition.get(id);
        PlayerProfessions p = get(player);
        if (amount <= 0 || def == null || !p.has(id)) {
            return;
        }
        PlayerProfessions.Progress pr = p.progress(id);
        int level = pr.level();
        int xp = pr.xp() + amount;
        int gained = 0;
        while (level < def.maxLevel() && xp >= def.xpToNext(level)) {
            xp -= def.xpToNext(level);
            level++;
            gained++;
        }
        if (level >= def.maxLevel()) {
            xp = 0;
        }
        p.setProgress(id, new PlayerProfessions.Progress(level, xp));
        if (gained > 0) {
            player.sendSystemMessage(Component.translatable("message.oldstories.profession.level_up", def.name(), level)
                    .withStyle(ChatFormatting.GOLD));
            player.level().playSound(null, player.blockPosition(), SoundEvents.PLAYER_LEVELUP, SoundSource.PLAYERS,
                    0.6F, 1.3F);
        }
        sync(player);
    }

    /** Define o nível (GM), com XP zerada. Só para profissões que o jogador tem. */
    public static boolean setLevel(ServerPlayer player, ResourceLocation id, int level) {
        ProfessionDefinition def = ProfessionDefinition.get(id);
        PlayerProfessions p = get(player);
        if (def == null || !p.has(id)) {
            return false;
        }
        p.setProgress(id, new PlayerProfessions.Progress(Math.max(1, Math.min(level, def.maxLevel())), 0));
        sync(player);
        return true;
    }

    public static void sync(ServerPlayer player) {
        PlayerProfessions p = get(player);
        List<SyncProfessionsPayload.Entry> entries = new ArrayList<>();
        for (ProfessionDefinition.Kind kind : ProfessionDefinition.Kind.values()) {
            ResourceLocation id = p.slot(kind);
            ProfessionDefinition def = id == null ? null : ProfessionDefinition.get(id);
            if (def == null) {
                continue;
            }
            PlayerProfessions.Progress pr = p.progress(id);
            List<SyncProfessionsPayload.Unlock> unlocks = def.unlocks().stream()
                    .sorted(java.util.Comparator.comparingInt(ProfessionDefinition.Unlock::level))
                    .map(u -> new SyncProfessionsPayload.Unlock(u.level(), u.text())).toList();
            entries.add(new SyncProfessionsPayload.Entry(kind == ProfessionDefinition.Kind.GATHERING, id, def.icon(), def.name(),
                    def.description(), pr.level(), def.maxLevel(), pr.xp(), def.xpToNext(pr.level()), unlocks));
        }
        PacketDistributor.sendToPlayer(player, new SyncProfessionsPayload(entries));
    }
}
