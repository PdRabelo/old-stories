package com.oldstories.mob;

import java.util.Set;

import com.oldstories.data.DataDefinitions;

import net.minecraft.resources.ResourceLocation;

/**
 * Todas as definições de mob carregadas dos datapacks (só no servidor).
 * Arquivos: data/&lt;namespace&gt;/oldstories/mob/&lt;id&gt;.json → id "&lt;namespace&gt;:&lt;id&gt;".
 */
public final class MobDefinitions {
    private MobDefinitions() {}

    public static final DataDefinitions<MobDefinition> DEFINITIONS =
            new DataDefinitions<>("oldstories/mob", MobDefinition.CODEC, "mob", true);

    public static MobDefinition get(ResourceLocation id) {
        return DEFINITIONS.get(id);
    }

    public static Set<ResourceLocation> ids() {
        return DEFINITIONS.ids();
    }
}
