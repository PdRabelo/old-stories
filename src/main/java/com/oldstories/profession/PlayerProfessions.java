package com.oldstories.profession;

import java.util.HashMap;
import java.util.Map;
import java.util.Optional;

import com.mojang.serialization.Codec;
import com.mojang.serialization.codecs.RecordCodecBuilder;

import net.minecraft.resources.ResourceLocation;

/**
 * As profissões de um jogador (docs/OFICIOS_FERRARIA.md seção 4): um slot de coleta, um de ofício e o progresso
 * (nível e XP) de cada profissão que ele já teve. O progresso fica guardado mesmo se ele largar a profissão, para a
 * troca (em aberto, seção 17) poder devolver o que ele tinha. Salvo com o jogador e mantido após a morte.
 */
public class PlayerProfessions {
    public record Progress(int level, int xp) {
        static final Codec<Progress> CODEC = RecordCodecBuilder.create(instance -> instance.group(
                Codec.INT.optionalFieldOf("level", 1).forGetter(Progress::level),
                Codec.INT.optionalFieldOf("xp", 0).forGetter(Progress::xp)
        ).apply(instance, Progress::new));

        static final Progress START = new Progress(1, 0);
    }

    public static final Codec<PlayerProfessions> CODEC = RecordCodecBuilder.create(instance -> instance.group(
            ResourceLocation.CODEC.optionalFieldOf("gathering").forGetter(p -> Optional.ofNullable(p.gathering)),
            ResourceLocation.CODEC.optionalFieldOf("craft").forGetter(p -> Optional.ofNullable(p.craft)),
            Codec.unboundedMap(ResourceLocation.CODEC, Progress.CODEC).optionalFieldOf("progress", Map.of())
                    .forGetter(p -> Map.copyOf(p.progress))
    ).apply(instance, PlayerProfessions::new));

    private ResourceLocation gathering;
    private ResourceLocation craft;
    private final Map<ResourceLocation, Progress> progress = new HashMap<>();

    public PlayerProfessions() {
    }

    private PlayerProfessions(Optional<ResourceLocation> gathering, Optional<ResourceLocation> craft,
                              Map<ResourceLocation, Progress> progress) {
        this.gathering = gathering.orElse(null);
        this.craft = craft.orElse(null);
        this.progress.putAll(progress);
    }

    /** A profissão no slot, ou null se vazio. */
    public ResourceLocation slot(ProfessionDefinition.Kind kind) {
        return kind == ProfessionDefinition.Kind.GATHERING ? gathering : craft;
    }

    void setSlot(ProfessionDefinition.Kind kind, ResourceLocation id) {
        if (kind == ProfessionDefinition.Kind.GATHERING) {
            gathering = id;
        } else {
            craft = id;
        }
    }

    public boolean has(ResourceLocation id) {
        return id != null && (id.equals(gathering) || id.equals(craft));
    }

    public Progress progress(ResourceLocation id) {
        return progress.getOrDefault(id, Progress.START);
    }

    void setProgress(ResourceLocation id, Progress value) {
        progress.put(id, value);
    }
}
