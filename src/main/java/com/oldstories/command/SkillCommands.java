package com.oldstories.command;

import java.util.ArrayList;
import java.util.List;
import java.util.Optional;

import com.mojang.brigadier.arguments.IntegerArgumentType;
import com.mojang.brigadier.builder.LiteralArgumentBuilder;
import com.mojang.brigadier.exceptions.CommandSyntaxException;
import com.mojang.brigadier.suggestion.SuggestionProvider;
import com.oldstories.player.PlayerStats;
import com.oldstories.player.PlayerStatsManager;
import com.oldstories.player.ClassDefinition;
import com.oldstories.skill.Skill;
import com.oldstories.skill.SkillDefinition;
import com.oldstories.skill.SkillTree;
import com.oldstories.skill.SkillTrees;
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
 *
 * Árvore de skills (docs/CLASSES_MAGO.md), até a tela da árvore existir (C2):
 *   /oldstories skill tree                  as árvores da classe: cada nó, rank, pré-requisitos e o que falta
 *   /oldstories skill points [add &lt;n&gt;]     pontos ganhos, gastos e livres; "add" dá pontos extras
 *   /oldstories skill learn &lt;id&gt; [vezes]    gasta pontos na skill, com as mesmas regras da tela
 *   /oldstories skill reset                 devolve todos os pontos (a barra esvazia)
 *   /oldstories skill bar &lt;slot&gt; [id]       põe a skill no slot 1 a 9 (sem id: esvazia)
 *   /oldstories skill second &lt;slot&gt; [id]    a segunda skill da mesma tecla (docs/INTERFACE_COMBATE.md 3.2)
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
                                .executes(ctx -> test(ctx.getSource(), ResourceLocationArgument.getId(ctx, "skill")))))
                .then(Commands.literal("tree")
                        .executes(ctx -> tree(ctx.getSource())))
                .then(Commands.literal("points")
                        .executes(ctx -> points(ctx.getSource(), 0))
                        .then(Commands.literal("add")
                                .then(Commands.argument("amount", IntegerArgumentType.integer(1, 1000))
                                        .executes(ctx -> points(ctx.getSource(),
                                                IntegerArgumentType.getInteger(ctx, "amount"))))))
                .then(Commands.literal("learn")
                        .then(Commands.argument("skill", ResourceLocationArgument.id()).suggests(SKILL_IDS)
                                .executes(ctx -> learn(ctx.getSource(), ResourceLocationArgument.getId(ctx, "skill"), 1))
                                .then(Commands.argument("times", IntegerArgumentType.integer(1, 20))
                                        .executes(ctx -> learn(ctx.getSource(), ResourceLocationArgument.getId(ctx, "skill"),
                                                IntegerArgumentType.getInteger(ctx, "times"))))))
                .then(Commands.literal("reset")
                        .executes(ctx -> reset(ctx.getSource())))
                .then(barCommand("bar", 0))
                .then(barCommand("second", ClassDefinition.SKILL_BAR_SIZE));
    }

    /** @param first o primeiro lugar da fileira ({@link ClassDefinition#SKILL_PLACES}) */
    private static LiteralArgumentBuilder<CommandSourceStack> barCommand(String name, int first) {
        return Commands.literal(name)
                .then(Commands.argument("slot", IntegerArgumentType.integer(1, ClassDefinition.SKILL_BAR_SIZE))
                        .executes(ctx -> bar(ctx.getSource(), first + IntegerArgumentType.getInteger(ctx, "slot"), null))
                        .then(Commands.argument("skill", ResourceLocationArgument.id()).suggests(SKILL_IDS)
                                .executes(ctx -> bar(ctx.getSource(), first + IntegerArgumentType.getInteger(ctx, "slot"),
                                        ResourceLocationArgument.getId(ctx, "skill")))));
    }

    private static int tree(CommandSourceStack source) throws CommandSyntaxException {
        ServerPlayer player = source.getPlayerOrException();
        PlayerStats stats = PlayerStatsManager.get(player);
        ClassDefinition definition = stats.getClassDefinition();
        if (definition == null || !definition.hasTree()) {
            source.sendFailure(Component.translatable("message.oldstories.skill_tree.no_tree"));
            return 0;
        }
        List<String> lines = new ArrayList<>();
        lines.add(definition.name() + ": " + SkillTrees.freePoints(stats) + " pontos livres");
        for (ResourceLocation treeId : definition.trees()) {
            SkillTree tree = SkillTree.get(treeId);
            if (tree == null) {
                lines.add("árvore " + treeId + " não carregou (confira o log do /reload)");
                continue;
            }
            lines.add("— " + tree.name());
            for (SkillTree.Node node : tree.nodes()) {
                SkillDefinition skill = Skills.SKILLS.get(node.skill());
                int rank = stats.skills().rank(node.skill());
                String name = skill == null ? node.skill() + " (em construção)" : skill.name();
                String max = skill == null ? "?" : String.valueOf(skill.maxRank());
                Optional<Component> blocker = skill == null ? Optional.empty()
                        : SkillTrees.learnBlocker(player, node.skill());
                String status = blocker.map(c -> " · " + c.getString()).orElse(" · pode subir");
                String requires = node.requires().isEmpty() ? "" : " · pede " + String.join(", ",
                        node.requires().stream().map(r -> r.skill().getPath() + " " + r.rank()).toList());
                lines.add("  " + name + " " + rank + "/" + max + requires + status + traits(skill, rank));
            }
        }
        source.sendSuccess(() -> Component.literal(String.join("\n", lines)), false);
        return 1;
    }

    /** O que a barra sabe da skill para acender e sugerir pares, lido do JSON dela ({@code skill.SkillTraits}). */
    private static String traits(SkillDefinition skill, int rank) {
        if (skill == null || skill.isPassive()) {
            return "";
        }
        com.oldstories.skill.SkillTraits traits = skill.atRank(Math.max(1, rank)).traits();
        List<String> exploits = new ArrayList<>();
        traits.exploits().forEach((status, what) -> exploits.add(status.getPath() + (what.isEmpty() ? "" : "=" + what)));
        return " · deixa [" + String.join(", ", traits.leaves().stream().map(ResourceLocation::getPath).sorted().toList())
                + "] · aproveita [" + String.join(", ", exploits) + "]";
    }

    private static int points(CommandSourceStack source, int add) throws CommandSyntaxException {
        ServerPlayer player = source.getPlayerOrException();
        PlayerStats stats = PlayerStatsManager.get(player);
        if (add > 0) {
            stats.skills().setBonusPoints(stats.skills().bonusPoints() + add);
            stats.markDirty();
            PlayerStatsManager.sync(player);
            SkillTrees.syncTree(player);
        }
        int perLevel = SkillTrees.pointsPerLevel();
        int earned = stats.skills().earned(stats.getLevel(), perLevel);
        int spent = stats.skills().spent();
        int fromLevel = stats.skills().fromLevel();
        source.sendSuccess(() -> Component.literal("Pontos de skill: " + (earned - spent) + " livres, " + earned
                + " ganhos (" + (fromLevel > 0 ? perLevel + " por nível desde o " + fromLevel : "sem classe com árvore")
                + ", " + stats.skills().bonusPoints() + " extras), " + spent + " gastos"), false);
        return 1;
    }

    private static int learn(CommandSourceStack source, ResourceLocation id, int times) throws CommandSyntaxException {
        ServerPlayer player = source.getPlayerOrException();
        int done = 0;
        Optional<Component> blocker = Optional.empty();
        for (int i = 0; i < times; i++) {
            blocker = SkillTrees.learn(player, id);
            if (blocker.isPresent()) {
                break;
            }
            done++;
        }
        int rank = PlayerStatsManager.get(player).skills().rank(id);
        if (done == 0) {
            source.sendFailure(blocker.orElse(Component.literal("nada mudou")));
            return 0;
        }
        int learned = done;
        Optional<Component> stopped = blocker;
        source.sendSuccess(() -> Component.translatable("message.oldstories.skill_tree.learned",
                skillName(id), rank).append(learned > 1 ? Component.literal(" (+" + learned + ")") : Component.empty())
                .append(stopped.map(c -> Component.literal(" · parou: ").append(c)).orElse(Component.empty())), false);
        return done;
    }

    private static int reset(CommandSourceStack source) throws CommandSyntaxException {
        ServerPlayer player = source.getPlayerOrException();
        SkillTrees.resetPoints(player);
        source.sendSuccess(() -> Component.literal("Pontos de skill devolvidos: "
                + SkillTrees.freePoints(PlayerStatsManager.get(player)) + " livres"), true);
        return 1;
    }

    private static int bar(CommandSourceStack source, int slot, ResourceLocation id) throws CommandSyntaxException {
        ServerPlayer player = source.getPlayerOrException();
        Optional<Component> blocker = SkillTrees.setBarSlot(player, slot - 1, id);
        if (blocker.isPresent()) {
            source.sendFailure(blocker.get());
            return 0;
        }
        source.sendSuccess(() -> Component.literal(id == null ? "Slot " + slot + " vazio"
                : skillName(id) + " no slot " + slot), false);
        return 1;
    }

    private static String skillName(ResourceLocation id) {
        SkillDefinition skill = Skills.SKILLS.get(id);
        return skill == null ? id.toString() : skill.name();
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
