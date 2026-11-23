package com.oldstories.registry;

import java.util.function.Supplier;

import com.oldstories.OldStories;
import com.oldstories.player.PlayerFlags;
import com.oldstories.player.PlayerStats;
import com.oldstories.skill.SkillState;

import net.neoforged.neoforge.attachment.AttachmentType;
import net.neoforged.neoforge.registries.DeferredRegister;
import net.neoforged.neoforge.registries.NeoForgeRegistries;

/** Dados extras que o mod guarda em entidades (por enquanto, só no jogador). */
public final class ModAttachments {
    private ModAttachments() {}

    public static final DeferredRegister<AttachmentType<?>> ATTACHMENT_TYPES =
            DeferredRegister.create(NeoForgeRegistries.Keys.ATTACHMENT_TYPES, OldStories.MODID);

    /** Nível, XP, atributos, mana e stamina. Mantido após a morte. */
    public static final Supplier<AttachmentType<PlayerStats>> PLAYER_STATS = ATTACHMENT_TYPES.register(
            "player_stats",
            () -> AttachmentType.builder(PlayerStats::new)
                    .serialize(PlayerStats.CODEC)
                    .copyOnDeath()
                    .build());

    /** Marcadores de progresso (diálogos, quests). Mantidos após a morte. */
    public static final Supplier<AttachmentType<PlayerFlags>> PLAYER_FLAGS = ATTACHMENT_TYPES.register(
            "player_flags",
            () -> AttachmentType.builder(PlayerFlags::new)
                    .serialize(PlayerFlags.CODEC)
                    .copyOnDeath()
                    .build());

    /** Recargas, conjuração e escudo. Não é salvo: zera ao morrer ou relogar. */
    public static final Supplier<AttachmentType<SkillState>> SKILL_STATE = ATTACHMENT_TYPES.register(
            "skill_state",
            () -> AttachmentType.builder(SkillState::new).build());
}
