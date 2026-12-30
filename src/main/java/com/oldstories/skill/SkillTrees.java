package com.oldstories.skill;

import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.Optional;

import javax.annotation.Nullable;

import com.oldstories.network.SkillTreeActionPayload;
import com.oldstories.network.SyncSkillTreePayload;
import com.oldstories.player.ClassDefinition;
import com.oldstories.player.CombatRules;
import com.oldstories.player.PlayerFlags;
import com.oldstories.player.PlayerStats;
import com.oldstories.player.PlayerStatsManager;
import com.oldstories.player.SkillProgress;
import com.oldstories.registry.ModAttachments;

import net.minecraft.ChatFormatting;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerPlayer;
import net.neoforged.neoforge.network.PacketDistributor;

/**
 * As regras da árvore de skills no servidor (docs/CLASSES_MAGO.md seções 2, 5, 6 e 9): pontos livres, aprender um
 * rank, pré-requisitos, passivas, a barra do jogador e o que a evolução pede. O cliente só pede; quem decide é aqui.
 */
public final class SkillTrees {
    private SkillTrees() {}

    /** Um nó achado nas árvores da classe, com a árvore de onde veio. */
    public record Found(ResourceLocation treeId, SkillTree tree, SkillTree.Node node) {}

    // --- Pontos ---

    public static int pointsPerLevel() {
        return CombatRules.rules().skillPointsPerLevel();
    }

    public static int freePoints(PlayerStats stats) {
        return stats.skills().free(stats.getLevel(), pointsPerLevel());
    }

    /** A classe mudou: na primeira classe com árvore (saída do Aprendiz), os pontos começam a contar deste nível. */
    public static void onClassChanged(PlayerStats stats, @Nullable ClassDefinition definition) {
        if (definition != null && definition.hasTree() && stats.skills().fromLevel() == 0) {
            stats.skills().setFromLevel(stats.getLevel());
            stats.markDirty();
        }
    }

    /**
     * Save de antes da árvore: quem já estava numa classe com árvore (o Mago de antes do Aprendiz) ganha os pontos
     * desde o nível 1 (docs/CLASSES_MAGO.md seção 9).
     */
    public static void onLogin(PlayerStats stats) {
        ClassDefinition definition = stats.getClassDefinition();
        if (definition != null && definition.hasTree() && stats.skills().fromLevel() == 0) {
            stats.skills().setFromLevel(1);
            stats.markDirty();
        }
    }

    // --- Nós ---

    /** O nó da skill nas árvores da classe do jogador. */
    public static Optional<Found> find(@Nullable ClassDefinition definition, ResourceLocation skill) {
        if (definition == null) {
            return Optional.empty();
        }
        for (ResourceLocation treeId : definition.trees()) {
            SkillTree tree = SkillTree.get(treeId);
            if (tree == null) {
                continue;
            }
            Optional<SkillTree.Node> node = tree.node(skill);
            if (node.isPresent()) {
                return Optional.of(new Found(treeId, tree, node.get()));
            }
        }
        return Optional.empty();
    }

    /** O primeiro pré-requisito que falta, ou vazio. */
    public static Optional<SkillRequirement> missing(SkillProgress progress, List<SkillRequirement> requires) {
        return requires.stream().filter(r -> progress.rank(r.skill()) < r.rank()).findFirst();
    }

    /** O "um destes" do nó ({@code requires_any}) está cumprido: lista vazia, ou pelo menos um. */
    public static boolean anyMet(SkillProgress progress, List<SkillRequirement> requiresAny) {
        return requiresAny.isEmpty() || requiresAny.stream().anyMatch(r -> progress.rank(r.skill()) >= r.rank());
    }

    /** Por que não dá para subir essa skill agora, ou vazio se dá. */
    public static Optional<Component> learnBlocker(ServerPlayer player, ResourceLocation skillId) {
        PlayerStats stats = PlayerStatsManager.get(player);
        ClassDefinition definition = stats.getClassDefinition();
        if (definition == null || !definition.hasTree()) {
            return Optional.of(Component.translatable("message.oldstories.skill_tree.no_tree"));
        }
        Optional<Found> found = find(definition, skillId);
        if (found.isEmpty()) {
            return Optional.of(Component.translatable("message.oldstories.skill_tree.not_in_tree", skillId.toString()));
        }
        SkillDefinition skill = Skills.SKILLS.get(skillId);
        if (skill == null) {
            return Optional.of(Component.translatable("message.oldstories.skill_tree.under_construction",
                    skillId.toString()));
        }
        int rank = stats.skills().rank(skillId);
        if (rank >= skill.maxRank()) {
            return Optional.of(Component.translatable("message.oldstories.skill_tree.max_rank", skill.name()));
        }
        Optional<String> flag = found.get().node().flag();
        if (flag.isPresent() && !player.getData(ModAttachments.PLAYER_FLAGS).has(PlayerFlags.normalize(flag.get()))) {
            return Optional.of(Component.translatable("message.oldstories.skill_tree.locked", skill.name()));
        }
        Optional<SkillRequirement> lacking = missing(stats.skills(), found.get().node().requires());
        if (lacking.isPresent()) {
            return Optional.of(Component.translatable("message.oldstories.skill_tree.requires",
                    displayName(definition, lacking.get().skill()), lacking.get().rank()));
        }
        List<SkillRequirement> anyOf = found.get().node().requiresAny();
        if (!anyMet(stats.skills(), anyOf)) {
            return Optional.of(Component.translatable("message.oldstories.skill_tree.requires_any",
                    String.join(" / ", anyOf.stream()
                            .map(r -> displayName(definition, r.skill()) + " " + r.rank()).toList())));
        }
        if (freePoints(stats) <= 0) {
            return Optional.of(Component.translatable("message.oldstories.skill_tree.no_points"));
        }
        return Optional.empty();
    }

    /** Gasta um ponto na skill. Retorna o motivo se não deu. A skill ativa nova entra no primeiro slot vazio. */
    public static Optional<Component> learn(ServerPlayer player, ResourceLocation skillId) {
        Optional<Component> blocker = learnBlocker(player, skillId);
        if (blocker.isPresent()) {
            return blocker;
        }
        PlayerStats stats = PlayerStatsManager.get(player);
        int rank = stats.skills().rank(skillId) + 1;
        stats.skills().setRank(skillId, rank);
        SkillDefinition skill = Skills.SKILLS.get(skillId);
        if (rank == 1 && skill != null && !skill.isPassive()) {
            stats.skills().addToBar(skillId, stats.barKeys());
        }
        stats.markDirty();
        changed(player);
        return Optional.empty();
    }

    /** Devolve todos os pontos (reset no NPC, comando de GM). A barra esvazia. */
    public static void resetPoints(ServerPlayer player) {
        PlayerStats stats = PlayerStatsManager.get(player);
        stats.skills().clearRanks();
        stats.markDirty();
        changed(player);
    }

    /** Põe (ou tira, com null) a skill no slot da barra. Só skill ativa aprendida. Retorna o motivo se não deu. */
    public static Optional<Component> setBarSlot(ServerPlayer player, int slot, @Nullable ResourceLocation skillId) {
        PlayerStats stats = PlayerStatsManager.get(player);
        ClassDefinition definition = stats.getClassDefinition();
        if (definition == null || !definition.hasTree()) {
            return Optional.of(Component.translatable("message.oldstories.skill_tree.no_tree"));
        }
        if (slot < 0 || slot >= ClassDefinition.SKILL_PLACES || skillId != null && slot % ClassDefinition.SKILL_BAR_SIZE >= stats.barKeys()) {
            return Optional.of(Component.literal("slot " + (slot + 1) + " não existe"));
        }
        if (skillId != null) {
            SkillDefinition skill = Skills.SKILLS.get(skillId);
            if (skill == null || stats.skills().rank(skillId) <= 0) {
                return Optional.of(Component.translatable("message.oldstories.skill_tree.not_learned",
                        skillName(skillId)));
            }
            if (skill.isPassive()) {
                return Optional.of(Component.translatable("message.oldstories.skill_tree.passive", skill.name()));
            }
        }
        stats.skills().setBarSlot(slot, skillId);
        stats.markDirty();
        SkillManager.sync(player);
        PlayerStatsManager.sync(player);
        syncTree(player);
        return Optional.empty();
    }

    /** Ranks, pontos ou barra mudaram: recalcula as passivas e manda tudo ao cliente (o refresh manda a árvore). */
    private static void changed(ServerPlayer player) {
        PlayerStatsManager.refresh(player);
        SkillManager.sync(player);
    }

    // --- Tela da árvore (docs/CLASSES_MAGO.md seção 8) ---

    /** Manda a árvore ao cliente (a tela e o aviso de pontos livres no HUD leem dela). */
    public static void syncTree(ServerPlayer player) {
        PacketDistributor.sendToPlayer(player, treeView(player));
    }

    /** O pedido da tela: o servidor confere, faz e responde com a árvore nova. */
    public static void handle(ServerPlayer player, SkillTreeActionPayload payload) {
        switch (payload.action()) {
            case LEARN -> payload.skill().ifPresent(id -> {
                Optional<Component> refused = learn(player, id);
                if (refused.isPresent()) {
                    player.displayClientMessage(refused.get().copy().withStyle(ChatFormatting.RED), true);
                    syncTree(player);
                } else {
                    PlayerStats stats = PlayerStatsManager.get(player);
                    player.displayClientMessage(Component.translatable("message.oldstories.skill_tree.learned",
                            skillName(id), stats.skills().rank(id)).withStyle(ChatFormatting.AQUA), true);
                }
            });
            case SET_BAR -> {
                Optional<Component> refused = setBarSlot(player, payload.slot(), payload.skill().orElse(null));
                if (refused.isPresent()) {
                    player.displayClientMessage(refused.get().copy().withStyle(ChatFormatting.RED), true);
                    syncTree(player);
                }
            }
            case REQUEST -> syncTree(player);
        }
    }

    /** A árvore como a tela mostra: cada nó com rank, números por rank, marcos e o motivo de não poder subir. */
    public static SyncSkillTreePayload treeView(ServerPlayer player) {
        PlayerStats stats = PlayerStatsManager.get(player);
        ClassDefinition definition = stats.getClassDefinition();
        List<ResourceLocation> bar = new ArrayList<>(ClassDefinition.SKILL_PLACES);
        for (int slot = 0; slot < ClassDefinition.SKILL_PLACES; slot++) {
            bar.add(stats.skills().barSlot(slot));
        }
        if (definition == null || !definition.hasTree()) {
            return new SyncSkillTreePayload(Optional.of(noTreeReason(definition)), 0, List.of(), bar);
        }
        List<SyncSkillTreePayload.Tab> tabs = new ArrayList<>();
        for (ResourceLocation treeId : definition.trees()) {
            SkillTree tree = SkillTree.get(treeId);
            if (tree == null) {
                continue;
            }
            List<SyncSkillTreePayload.NodeView> nodes = new ArrayList<>(tree.nodes().size());
            for (SkillTree.Node node : tree.nodes()) {
                nodes.add(nodeView(player, stats, definition, node));
            }
            tabs.add(new SyncSkillTreePayload.Tab(treeId, tree.name(), nodes));
        }
        return new SyncSkillTreePayload(Optional.empty(), freePoints(stats), tabs, bar);
    }

    /** Aprendiz: "a classe vem no nível N"; outra classe sem árvore: a mensagem de sempre. */
    private static Component noTreeReason(@Nullable ClassDefinition definition) {
        if (definition != null && !definition.evolutions().isEmpty()) {
            int level = definition.evolutions().stream().mapToInt(ClassDefinition.Evolution::level).min().orElse(1);
            return Component.translatable("screen.oldstories.skills.no_tree_yet", definition.name(), level);
        }
        return Component.translatable("message.oldstories.skill_tree.no_tree");
    }

    private static SyncSkillTreePayload.NodeView nodeView(ServerPlayer player, PlayerStats stats,
                                                          ClassDefinition definition, SkillTree.Node node) {
        ResourceLocation id = node.skill();
        SkillDefinition skill = Skills.SKILLS.get(id);
        boolean exists = skill != null;
        int rank = stats.skills().rank(id);
        int max = exists ? skill.maxRank() : 1;
        boolean flagLocked = node.flag().isPresent()
                && !player.getData(ModAttachments.PLAYER_FLAGS).has(PlayerFlags.normalize(node.flag().get()));

        List<SyncSkillTreePayload.Requirement> requires = new ArrayList<>();
        for (SkillRequirement requirement : node.requires()) {
            requires.add(requirementView(stats, definition, requirement, false));
        }
        for (SkillRequirement requirement : node.requiresAny()) {
            requires.add(requirementView(stats, definition, requirement, true));
        }

        float[] mana = new float[max];
        int[] cooldown = new int[max];
        List<SyncSkillTreePayload.ValueRow> values = new ArrayList<>();
        List<SyncSkillTreePayload.Milestone> notes = new ArrayList<>();
        if (exists) {
            for (int r = 1; r <= max; r++) {
                SkillDefinition atRank = skill.atRank(r);
                mana[r - 1] = atRank.mana();
                cooldown[r - 1] = atRank.cooldownTicks();
            }
            skill.ranks().ifPresent(ranks -> {
                ranks.values().forEach((path, perRank) -> {
                    if (!path.equals("cost.mana") && !path.equals("mana") && !path.equals("cooldown_ticks")) {
                        float[] row = new float[perRank.size()];
                        for (int i = 0; i < row.length; i++) {
                            row[i] = perRank.get(i);
                        }
                        values.add(new SyncSkillTreePayload.ValueRow(path, row));
                    }
                });
                values.sort((a, b) -> a.path().compareTo(b.path()));
                List<Integer> milestoneRanks = ranks.milestoneRanks();
                for (int r = 1; r <= ranks.max(); r++) {
                    String note = ranks.note(r);
                    if (milestoneRanks.contains(r) || !note.isEmpty()) {
                        notes.add(new SyncSkillTreePayload.Milestone(r, note));
                    }
                }
            });
        }

        SkillTraits traits = exists ? skill.atRank(Math.max(1, rank)).traits() : SkillTraits.NONE;
        return new SyncSkillTreePayload.NodeView(id, node.column(), node.row(), displayName(definition, id),
                exists ? skill.description() : "",
                exists ? BuiltInRegistries.ITEM.getKey(skill.icon()) : BuiltInRegistries.ITEM.getDefaultKey(),
                exists, exists && skill.isPassive(), rank, max, flagLocked, learnBlocker(player, id), requires,
                node.combos(), mana, cooldown, values, notes,
                traits.leaves().stream().sorted().toList(), traits.exploits());
    }

    private static SyncSkillTreePayload.Requirement requirementView(PlayerStats stats, ClassDefinition definition,
                                                                    SkillRequirement requirement, boolean any) {
        return new SyncSkillTreePayload.Requirement(requirement.skill(), displayName(definition, requirement.skill()),
                requirement.rank(), stats.skills().rank(requirement.skill()) >= requirement.rank(), any);
    }

    /**
     * O nome da skill; se ela ainda não existe, o {@code name} do nó em qualquer árvore da classe (o pré-requisito pode
     * estar em outra árvore); senão, o id.
     */
    private static String displayName(ClassDefinition definition, ResourceLocation id) {
        SkillDefinition skill = Skills.SKILLS.get(id);
        if (skill != null) {
            return skill.name();
        }
        return find(definition, id).flatMap(found -> found.node().name()).orElse(id.getPath());
    }

    // --- Passivas ---

    /** O que as passivas aprendidas somam nos números do personagem, cada uma no seu rank. */
    public static Map<String, Float> passiveStats(PlayerStats stats) {
        ClassDefinition definition = stats.getClassDefinition();
        if (definition == null || !definition.hasTree()) {
            return Map.of();
        }
        Map<String, Float> out = new HashMap<>();
        stats.skills().ranks().forEach((id, rank) -> {
            SkillDefinition skill = Skills.SKILLS.get(id);
            if (skill != null && skill.isPassive()) {
                skill.atRank(rank).passive().ifPresent(p -> {
                    p.stats().forEach((k, v) -> out.merge(k, v, Float::sum));
                });
            }
        });
        return out;
    }

    // --- Barra ---

    /**
     * A skill no lugar da barra ({@link ClassDefinition#SKILL_PLACES}), já no rank do jogador, ou null. Classe com árvore: a barra do jogador, só o que ele
     * aprendeu. Classe sem árvore (laboratório): a barra fixa da classe, rank 1.
     */
    @Nullable
    public static Skill skillInSlot(PlayerStats stats, int slot) {
        ClassDefinition definition = stats.getClassDefinition();
        if (definition == null) {
            return null;
        }
        if (!definition.hasTree()) {
            return Skills.get(definition.skillInSlot(slot));
        }
        ResourceLocation id = stats.skills().barSlot(slot);
        int rank = stats.skills().rank(id);
        if (id == null || rank <= 0) {
            return null;
        }
        Skill skill = Skills.get(id, rank);
        return skill == null || skill.isPassive() ? null : skill;
    }

    // --- Evolução ---

    /** Por que o jogador ainda não pode evoluir para essa classe, ou vazio se pode (docs/CLASSES_MAGO.md seção 2). */
    public static Optional<Component> evolutionBlocker(PlayerStats stats, ResourceLocation target) {
        ClassDefinition current = stats.getClassDefinition();
        Optional<ClassDefinition.Evolution> evolution = current == null ? Optional.empty() : current.evolutionTo(target);
        if (evolution.isEmpty()) {
            return Optional.of(Component.translatable("message.oldstories.evolve.not_allowed", target.toString()));
        }
        if (stats.getLevel() < evolution.get().level()) {
            return Optional.of(Component.translatable("message.oldstories.evolve.level", evolution.get().level()));
        }
        int free = freePoints(stats);
        if (free > 0) {
            return Optional.of(Component.translatable("message.oldstories.evolve.points", free));
        }
        List<List<SkillRequirement>> anyOf = evolution.get().anyOf();
        if (anyOf.isEmpty()) {
            return Optional.empty();
        }
        List<String> options = new ArrayList<>();
        for (List<SkillRequirement> group : anyOf) {
            if (missing(stats.skills(), group).isEmpty()) {
                return Optional.empty();
            }
            options.add(String.join(" + ", group.stream()
                    .map(r -> displayName(current, r.skill()) + " " + r.rank()).toList()));
        }
        return Optional.of(Component.translatable("message.oldstories.evolve.requires", String.join(" ou ", options)));
    }

    // --- Laboratório ---

    /**
     * Laboratório de combate: o bot numa classe com árvore aprende a barra sugerida da classe no rank 1 (o que a barra
     * fixa dava antes da árvore), com pontos extras para cobrir. Fica assim até a C6 dar uma build de referência por
     * nível (docs/CLASSES_MAGO.md 10.3).
     */
    public static void labLoadout(ServerPlayer bot) {
        PlayerStats stats = PlayerStatsManager.get(bot);
        ClassDefinition definition = stats.getClassDefinition();
        if (definition == null || !definition.hasTree()) {
            return;
        }
        SkillProgress progress = stats.skills();
        progress.clearRanks();
        for (int slot = 0; slot < ClassDefinition.SKILL_BAR_SIZE; slot++) {
            ResourceLocation id = definition.skillInSlot(slot);
            if (id != null && Skills.SKILLS.get(id) != null) {
                progress.setRank(id, 1);
                progress.setBarSlot(slot, id);
            }
        }
        int perLevel = pointsPerLevel();
        progress.setBonusPoints(0);
        int lacking = progress.spent() - progress.earned(stats.getLevel(), perLevel);
        progress.setBonusPoints(Math.max(0, lacking));
        stats.markDirty();
        changed(bot);
    }

    /**
     * Laboratório de combate (docs/BALANCO_COMBATE.md): a build de verdade. Conta os pontos a partir do nível em que a
     * classe veio ({@code fromLevel}) e gasta um a um em {@code order} pela mesma regra da tela ({@link #learn}): o que o
     * jogador não poderia aprender (pré-requisito, pontos, rank máximo) volta na lista de recusas. {@code bar} é a barra
     * na ordem dos slots; vazia deixa a que o jogo monta (a skill nova entra no primeiro slot livre).
     */
    public static List<String> labBuild(ServerPlayer bot, int fromLevel, List<ResourceLocation> order,
                                        List<ResourceLocation> bar) {
        List<String> refused = new ArrayList<>();
        PlayerStats stats = PlayerStatsManager.get(bot);
        ClassDefinition definition = stats.getClassDefinition();
        if (definition == null || !definition.hasTree()) {
            return refused;
        }
        SkillProgress progress = stats.skills();
        progress.clearRanks();
        progress.setBonusPoints(0);
        progress.setFromLevel(fromLevel);
        for (ResourceLocation id : order) {
            learn(bot, id).ifPresent(why -> refused.add(id + ": " + why.getString()));
        }
        if (!bar.isEmpty()) {
            for (int slot = 0; slot < ClassDefinition.SKILL_PLACES; slot++) {
                setBarSlot(bot, slot, null);
            }
            for (int slot = 0; slot < Math.min(bar.size(), ClassDefinition.SKILL_BAR_SIZE); slot++) {
                ResourceLocation id = bar.get(slot);
                setBarSlot(bot, slot, id).ifPresent(why -> refused.add("barra " + id + ": " + why.getString()));
            }
        }
        stats.markDirty();
        changed(bot);
        return refused;
    }

    private static String skillName(ResourceLocation id) {
        SkillDefinition skill = Skills.SKILLS.get(id);
        return skill == null ? id.toString() : skill.name();
    }
}
