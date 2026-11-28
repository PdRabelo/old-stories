package com.oldstories.command;

import com.mojang.brigadier.builder.LiteralArgumentBuilder;
import com.mojang.brigadier.exceptions.CommandSyntaxException;
import com.mojang.brigadier.suggestion.SuggestionProvider;
import com.oldstories.player.PlayerStats;
import com.oldstories.player.PlayerStatsManager;
import com.oldstories.skill.Skill;
import com.oldstories.skill.Skills;
import com.oldstories.spell.PlayerCaster;
import com.oldstories.spell.SkillRuns;

import net.minecraft.commands.CommandSourceStack;
import net.minecraft.commands.Commands;
import net.minecraft.commands.SharedSuggestionProvider;
import net.minecraft.commands.arguments.ResourceLocationArgument;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerPlayer;

/**
 * Conferência de skills no jogo (GM), docs/FORJA_EFEITOS_V2.md 3.6.
 *
 *   /oldstories skill test &lt;id&gt;   conjura a skill sem custo nem recarga, na mira (qualquer skill, mesmo fora da
 *                                    barra da classe). A conjuração não tem barra nem é interrompida.
 *   /oldstories skill list           skills carregadas (V2 marcadas) e quantas V2 estão acontecendo agora
 */
public final class SkillCommands {
    private SkillCommands() {}

    private static final int GM_PERMISSION = 2;

    private static final SuggestionProvider<CommandSourceStack> SKILL_IDS =
            (ctx, builder) -> SharedSuggestionProvider.suggestResource(Skills.SKILLS.ids(), builder);

    public static LiteralArgumentBuilder<CommandSourceStack> skill() {
        return Commands.literal("skill")
                .requires(source -> source.hasPermission(GM_PERMISSION))
                .then(Commands.literal("list")
                        .executes(ctx -> list(ctx.getSource())))
                .then(Commands.literal("test")
                        .then(Commands.argument("skill", ResourceLocationArgument.id()).suggests(SKILL_IDS)
                                .executes(ctx -> test(ctx.getSource(), ResourceLocationArgument.getId(ctx, "skill")))));
    }

    private static int list(CommandSourceStack source) {
        var ids = Skills.SKILLS.ids().stream().sorted().map(id -> {
            Skill skill = Skills.get(id);
            return id + (skill != null && skill.isTimeline() ? " (V2)" : "");
        }).toList();
        source.sendSuccess(() -> Component.literal(ids.size() + " skills: " + String.join(", ", ids)
                + ". V2 acontecendo agora: " + SkillRuns.active()), false);
        return ids.size();
    }

    private static int test(CommandSourceStack source, ResourceLocation id) throws CommandSyntaxException {
        ServerPlayer player = source.getPlayerOrException();
        Skill skill = Skills.get(id);
        if (skill == null) {
            source.sendFailure(Component.literal("Skill desconhecida: " + id + " (confira o log do /reload)"));
            return 0;
        }
        PlayerStats stats = PlayerStatsManager.get(player);
        int castTicks = skill.castTicks(stats);
        SkillRuns.start(new PlayerCaster(player), skill, castTicks, true);
        source.sendSuccess(() -> Component.literal("Skill " + id + (skill.isTimeline() ? " (V2)" : "")
                + " conjurada sem custo" + (skill.isTimeline() && castTicks > 0
                ? ", sai em " + castTicks + " ticks" : "")), false);
        return 1;
    }
}
