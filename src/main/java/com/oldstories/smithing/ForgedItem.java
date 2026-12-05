package com.oldstories.smithing;

import java.util.Optional;
import java.util.UUID;

import com.mojang.serialization.Codec;
import com.mojang.serialization.codecs.RecordCodecBuilder;

import net.minecraft.core.UUIDUtil;
import net.minecraft.resources.ResourceLocation;

/**
 * O que fica gravado na arma montada (componente {@code oldstories:forged}, docs/OFICIOS_FERRARIA.md 8.6 e 9): o metal,
 * a receita, as notas de cada etapa, quem forjou e a nota final. A O6 lê daqui a qualidade; afixos e marca vêm
 * depois. O campo {@code tension} das armas antigas é ignorado ao carregar (revisão O8).
 */
public record ForgedItem(ResourceLocation material, ResourceLocation recipe, Workpiece.Execution execution, Optional<UUID> author, String authorName, float score) {

    public static final Codec<ForgedItem> CODEC = RecordCodecBuilder.create(i -> i.group(
            ResourceLocation.CODEC.fieldOf("material").forGetter(ForgedItem::material),
            ResourceLocation.CODEC.fieldOf("recipe").forGetter(ForgedItem::recipe),
            Workpiece.Execution.CODEC.optionalFieldOf("execution", Workpiece.Execution.EMPTY)
                    .forGetter(ForgedItem::execution),
            UUIDUtil.CODEC.optionalFieldOf("author").forGetter(ForgedItem::author),
            Codec.STRING.optionalFieldOf("author_name", "").forGetter(ForgedItem::authorName),
            Codec.FLOAT.optionalFieldOf("score", 0F).forGetter(ForgedItem::score)
    ).apply(i, ForgedItem::new));
}
