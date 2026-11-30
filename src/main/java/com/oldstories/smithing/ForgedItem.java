package com.oldstories.smithing;

import java.util.Optional;
import java.util.UUID;

import com.mojang.serialization.Codec;
import com.mojang.serialization.codecs.RecordCodecBuilder;

import net.minecraft.core.UUIDUtil;
import net.minecraft.resources.ResourceLocation;

/**
 * O que fica gravado na arma montada (componente {@code oldstories:forged}, docs/OFICIOS_FERRARIA.md 8.6 e 9): o metal,
 * a receita, a tensão final, as notas de cada etapa e quem forjou. A O6 lê daqui a nota, a qualidade, os
 * afixos e a marca; a O5 só grava.
 */
public record ForgedItem(ResourceLocation material, ResourceLocation recipe, float tension,
                         Workpiece.Execution execution, Optional<UUID> author, String authorName, float score) {

    public static final Codec<ForgedItem> CODEC = RecordCodecBuilder.create(i -> i.group(
            ResourceLocation.CODEC.fieldOf("material").forGetter(ForgedItem::material),
            ResourceLocation.CODEC.fieldOf("recipe").forGetter(ForgedItem::recipe),
            Codec.FLOAT.optionalFieldOf("tension", 0F).forGetter(ForgedItem::tension),
            Workpiece.Execution.CODEC.optionalFieldOf("execution", Workpiece.Execution.EMPTY)
                    .forGetter(ForgedItem::execution),
            UUIDUtil.CODEC.optionalFieldOf("author").forGetter(ForgedItem::author),
            Codec.STRING.optionalFieldOf("author_name", "").forGetter(ForgedItem::authorName),
            Codec.FLOAT.optionalFieldOf("score", 0F).forGetter(ForgedItem::score)
    ).apply(i, ForgedItem::new));
}
