package com.oldstories.story;

import java.util.ArrayList;
import java.util.List;
import java.util.Map;

import com.oldstories.quest.QuestManager;
import com.oldstories.registry.ModAttachments;

import net.minecraft.server.level.ServerPlayer;

/** Reputação com facções: mudar, ler e descrever em palavras para o diário. */
public final class Factions {
    private Factions() {}

    public static PlayerFactions of(ServerPlayer player) {
        return player.getData(ModAttachments.PLAYER_FACTIONS);
    }

    public static int get(ServerPlayer player, String faction) {
        return of(player).get(faction);
    }

    /** Soma (ou tira) reputação. Sem mensagem com número: o jogador percebe pelo diário e pelas falas. */
    public static void add(ServerPlayer player, String faction, int amount) {
        if (FactionDefinition.get(faction) == null) {
            com.oldstories.OldStories.LOGGER.warn("Facção {} não existe (ganho de {} ignorado no texto do diário)",
                    faction, amount);
        }
        of(player).add(faction, amount);
        QuestManager.sync(player);
    }

    /** "Guarda da Capital: te respeitam", uma linha por facção conhecida que tenha definição. */
    public static List<String> journalLines(ServerPlayer player) {
        List<String> lines = new ArrayList<>();
        for (Map.Entry<String, Integer> entry : of(player).all().entrySet()) {
            FactionDefinition definition = FactionDefinition.get(entry.getKey());
            if (definition == null) {
                continue;
            }
            String band = definition.describe(entry.getValue());
            lines.add(band.isEmpty() ? definition.name() : definition.name() + ": " + band);
        }
        return lines;
    }
}
