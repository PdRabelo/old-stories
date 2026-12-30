package com.oldstories.client;

import javax.annotation.Nullable;

import com.oldstories.network.SyncSkillTreePayload.NodeView;

import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceLocation;

/**
 * Duas skills que se aproveitam (docs/INTERFACE_COMBATE.md 3.2).
 *
 * @param status o estado que a primeira deixa no alvo e a segunda aproveita
 * @param name o nome do que acontece ("Incêndio")
 */
public record SkillPair(ResourceLocation status, Component name) {

    /** O que acontece quando {@code second} vem depois de {@code first} no mesmo alvo; null = não combinam. */
    @Nullable
    public static SkillPair of(@Nullable NodeView first, @Nullable NodeView second) {
        if (first == null || second == null || first.skill().equals(second.skill())) {
            return null;
        }
        for (ResourceLocation status : second.exploits().keySet()) {
            if (first.leaves().contains(status)) {
                String name = second.exploits().get(status);
                return new SkillPair(status, name.isEmpty() ? Component.translatable("screen.oldstories.skills.pair.finisher",
                        Component.translatable(status.toLanguageKey("effect"))) : Component.literal(name));
            }
        }
        return null;
    }
}
