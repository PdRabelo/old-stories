package com.oldstories.command;

import java.io.IOException;
import java.util.List;
import java.util.Map;
import java.util.Optional;

import com.mojang.brigadier.CommandDispatcher;
import com.mojang.brigadier.arguments.IntegerArgumentType;
import com.mojang.brigadier.arguments.StringArgumentType;
import com.mojang.brigadier.builder.LiteralArgumentBuilder;
import com.mojang.brigadier.exceptions.CommandSyntaxException;
import com.mojang.brigadier.suggestion.SuggestionProvider;
import com.oldstories.mob.MobDefinition;
import com.oldstories.mob.MobDefinitions;
import com.oldstories.player.ClassDefinition;
import com.oldstories.player.PlayerStats;
import com.oldstories.player.PlayerStatsManager;
import com.oldstories.player.RpgAttribute;
import com.oldstories.player.StatFormulas;
import com.oldstories.zone.SpawnZone;
import com.oldstories.zone.SpawnZoneManager;
import com.oldstories.worldgen.WorldgenCommands;

import net.minecraft.commands.CommandSourceStack;
import net.minecraft.commands.Commands;
import net.minecraft.commands.SharedSuggestionProvider;
import net.minecraft.commands.arguments.ResourceLocationArgument;
import net.minecraft.core.BlockPos;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.phys.AABB;
import net.neoforged.neoforge.event.RegisterCommandsEvent;

/**
 * Comandos de teste e de GM.
 *
 * Personagem:
 *   /oldstories stats                                   mostra seus dados (qualquer jogador)
 *   /oldstories xp <quantidade>                          dá XP (GM)
 *   /oldstories setlevel <nível>                         define o nível (GM)
 *   /oldstories reset                                    volta ao nível 1 (GM)
 *   /oldstories class set <classe>                       troca a classe (GM; ex.: oldstories:elementalist)
 * Mobs e zonas (GM):
 *   /oldstories spawn <mob>                              cria um mob na sua posição
 *   /oldstories zone create <id> <raio> <mob> <máximo>   cria uma zona centrada em você
 *   /oldstories zone list                                lista as zonas
 *   /oldstories zone remove <id>                         apaga a zona e os mobs dela
 * Efeitos de partícula e ambiente: ver {@link FxCommands}. Teste de skills: ver {@link SkillCommands}.
 * NPCs e flags: ver {@link NpcCommands}. Moedas e lojas: ver {@link EconomyCommands}. Refino: ver {@link RefineCommands}. Quests: ver {@link QuestCommands}. Cartazes: ver {@link PosterCommands}. Regiões: ver {@link RegionCommands}. Profissões: ver {@link ProfessionCommands}. Oficina: ver {@link WorkshopCommands}. Esboços: ver {@link SmithingCommands}.
 * Para recarregar os JSONs (mobs, zonas, NPCs, diálogos, lojas, quests, skills, classes): /reload
 */
public final class OldStoriesCommands {
    private OldStoriesCommands() {}

    private static final int GM_PERMISSION = 2;
    private static final int ZONE_HALF_HEIGHT = 8;

    private static final SuggestionProvider<CommandSourceStack> MOB_IDS =
            (ctx, builder) -> SharedSuggestionProvider.suggestResource(MobDefinitions.ids(), builder);
    private static final SuggestionProvider<CommandSourceStack> CLASS_IDS =
            (ctx, builder) -> SharedSuggestionProvider.suggestResource(ClassDefinition.CLASSES.ids(), builder);
    private static final SuggestionProvider<CommandSourceStack> ZONE_IDS =
            (ctx, builder) -> SharedSuggestionProvider.suggest(
                    SpawnZoneManager.zones().stream().map(Map.Entry::getKey), builder);

    public static void register(RegisterCommandsEvent event) {
        CommandDispatcher<CommandSourceStack> dispatcher = event.getDispatcher();
        dispatcher.register(Commands.literal("oldstories")
                .then(Commands.literal("stats")
                        .executes(ctx -> showStats(ctx.getSource())))
                .then(Commands.literal("xp")
                        .requires(source -> source.hasPermission(GM_PERMISSION))
                        .then(Commands.argument("amount", IntegerArgumentType.integer(1))
                                .executes(ctx -> giveXp(ctx.getSource(), IntegerArgumentType.getInteger(ctx, "amount")))))
                .then(Commands.literal("setlevel")
                        .requires(source -> source.hasPermission(GM_PERMISSION))
                        .then(Commands.argument("level", IntegerArgumentType.integer(1, StatFormulas.MAX_LEVEL))
                                .executes(ctx -> setLevel(ctx.getSource(), IntegerArgumentType.getInteger(ctx, "level")))))
                .then(Commands.literal("reset")
                        .requires(source -> source.hasPermission(GM_PERMISSION))
                        .executes(ctx -> reset(ctx.getSource())))
                .then(attributeCommands())
                .then(Commands.literal("spawn")
                        .requires(source -> source.hasPermission(GM_PERMISSION))
                        .then(Commands.argument("mob", ResourceLocationArgument.id()).suggests(MOB_IDS)
                                .executes(ctx -> spawnMob(ctx.getSource(), ResourceLocationArgument.getId(ctx, "mob")))))
                .then(Commands.literal("class")
                        .requires(source -> source.hasPermission(GM_PERMISSION))
                        .then(Commands.literal("set")
                                .then(Commands.argument("class", ResourceLocationArgument.id()).suggests(CLASS_IDS)
                                        .executes(ctx -> setClass(ctx.getSource(), ResourceLocationArgument.getId(ctx, "class")))))
                        .then(Commands.literal("evolve")
                                .then(Commands.argument("class", ResourceLocationArgument.id()).suggests(CLASS_IDS)
                                        .executes(ctx -> evolve(ctx.getSource(), ResourceLocationArgument.getId(ctx, "class"))))))
                .then(zoneCommands())
                .then(NpcCommands.npc())
                .then(NpcCommands.flag())
                .then(EconomyCommands.coins())
                .then(EconomyCommands.shop())
                .then(RefineCommands.refine())
                .then(ProfessionCommands.profession())
                .then(WorkshopCommands.workshop())
                .then(SmithingCommands.smithing())
                .then(QuestCommands.quest())
                .then(PosterCommands.poster())
                .then(PosterCommands.board())
                .then(StoryCommands.world())
                .then(StoryCommands.faction())
                .then(RegionCommands.region())
                .then(FxCommands.fx())
                .then(BossCommands.boss())
                .then(SkillCommands.skill())
                .then(WorldgenCommands.wg()));
    }

    private static LiteralArgumentBuilder<CommandSourceStack> zoneCommands() {
        return Commands.literal("zone")
                .requires(source -> source.hasPermission(GM_PERMISSION))
                .then(Commands.literal("create")
                        .then(Commands.argument("id", StringArgumentType.word())
                                .then(Commands.argument("radius", IntegerArgumentType.integer(2, 64))
                                        .then(Commands.argument("mob", ResourceLocationArgument.id()).suggests(MOB_IDS)
                                                .then(Commands.argument("max", IntegerArgumentType.integer(1, 50))
                                                        .executes(ctx -> createZone(ctx.getSource(),
                                                                StringArgumentType.getString(ctx, "id"),
                                                                IntegerArgumentType.getInteger(ctx, "radius"),
                                                                ResourceLocationArgument.getId(ctx, "mob"),
                                                                IntegerArgumentType.getInteger(ctx, "max"))))))))
                .then(Commands.literal("list")
                        .executes(ctx -> listZones(ctx.getSource())))
                .then(Commands.literal("remove")
                        .then(Commands.argument("id", StringArgumentType.word()).suggests(ZONE_IDS)
                                .executes(ctx -> removeZone(ctx.getSource(), StringArgumentType.getString(ctx, "id")))));
    }

    // --- Personagem ---

    private static int showStats(CommandSourceStack source) throws CommandSyntaxException {
        ServerPlayer player = source.getPlayerOrException();
        PlayerStats stats = PlayerStatsManager.get(player);
        source.sendSuccess(() -> Component.translatable("command.oldstories.stats.header",
                stats.getLevel(), stats.getXp(), stats.getXpToNextLevel(), stats.getUnspentPoints(), stats.getCoins()), false);
        source.sendSuccess(() -> Component.translatable("command.oldstories.stats.resources",
                Math.round(player.getHealth()), Math.round(player.getMaxHealth()),
                Math.round(stats.getMana()), Math.round(stats.getMaxMana()),
                Math.round(stats.getStamina()), Math.round(stats.getMaxStamina())), false);
        StringBuilder line = new StringBuilder();
        for (RpgAttribute attribute : RpgAttribute.values()) {
            line.append(attribute.shortName()).append(' ').append(stats.getAttribute(attribute)).append("  ");
        }
        String attributes = line.toString().trim();
        source.sendSuccess(() -> Component.literal(attributes), false);
        return 1;
    }

    private static int giveXp(CommandSourceStack source, int amount) throws CommandSyntaxException {
        ServerPlayer player = source.getPlayerOrException();
        PlayerStatsManager.addXp(player, amount);
        source.sendSuccess(() -> Component.translatable("command.oldstories.xp", amount), true);
        return 1;
    }

    private static int setLevel(CommandSourceStack source, int level) throws CommandSyntaxException {
        ServerPlayer player = source.getPlayerOrException();
        PlayerStatsManager.setLevel(player, level);
        source.sendSuccess(() -> Component.translatable("command.oldstories.setlevel", level), true);
        return 1;
    }

    private static int reset(CommandSourceStack source) throws CommandSyntaxException {
        ServerPlayer player = source.getPlayerOrException();
        PlayerStatsManager.reset(player);
        source.sendSuccess(() -> Component.translatable("command.oldstories.reset"), true);
        return 1;
    }

    /** {@code /oldstories attribute <atributo> <valor>}: põe o atributo no valor, sem mexer nos pontos livres (teste). */
    private static LiteralArgumentBuilder<CommandSourceStack> attributeCommands() {
        LiteralArgumentBuilder<CommandSourceStack> root = Commands.literal("attribute")
                .requires(source -> source.hasPermission(GM_PERMISSION));
        for (RpgAttribute attribute : RpgAttribute.values()) {
            root.then(Commands.literal(attribute.id()).then(Commands.argument("value", IntegerArgumentType.integer(1, 999))
                    .executes(ctx -> {
                        ServerPlayer player = ctx.getSource().getPlayerOrException();
                        PlayerStatsManager.get(player).setAttribute(attribute, IntegerArgumentType.getInteger(ctx, "value"));
                        PlayerStatsManager.refresh(player);
                        return showStats(ctx.getSource());
                    })));
        }
        return root;
    }

    private static int setClass(CommandSourceStack source, ResourceLocation classId) throws CommandSyntaxException {
        ServerPlayer player = source.getPlayerOrException();
        if (!PlayerStatsManager.setClass(player, classId)) {
            source.sendFailure(Component.translatable("command.oldstories.class.unknown", classId.toString()));
            return 0;
        }
        return 1;
    }

    /** Evolução como a quest fará (docs/CLASSES_MAGO.md seção 2): confere nível, pontos gastos e pré-requisitos. */
    private static int evolve(CommandSourceStack source, ResourceLocation classId) throws CommandSyntaxException {
        ServerPlayer player = source.getPlayerOrException();
        Optional<Component> blocker = com.oldstories.skill.SkillTrees.evolutionBlocker(PlayerStatsManager.get(player),
                classId);
        if (blocker.isPresent()) {
            source.sendFailure(blocker.get());
            return 0;
        }
        return PlayerStatsManager.setClass(player, classId) ? 1 : 0;
    }

    // --- Mobs e zonas ---

    /** Onde o comando roda: do jogador, aos pés dele; numa função ({@code execute positioned}), no lugar dela. */
    private static int spawnMob(CommandSourceStack source, ResourceLocation mobId) {
        MobDefinition definition = MobDefinitions.get(mobId);
        if (definition == null) {
            String error = MobDefinitions.DEFINITIONS.errors().get(mobId);
            source.sendFailure(error != null
                    ? com.oldstories.data.DataErrorEvents.message(MobDefinitions.DEFINITIONS, mobId, error)
                    : Component.translatable("command.oldstories.unknown_mob", mobId.toString()));
            return 0;
        }
        BlockPos pos = BlockPos.containing(source.getPosition());
        if (SpawnZoneManager.spawn(source.getLevel(), mobId, definition, pos, new AABB(pos), 16) == null) {
            source.sendFailure(Component.translatable("command.oldstories.spawn.no_space"));
            return 0;
        }
        source.sendSuccess(() -> Component.translatable("command.oldstories.spawn", definition.name()), true);
        return 1;
    }

    private static int createZone(CommandSourceStack source, String id, int radius, ResourceLocation mobId, int max)
            throws CommandSyntaxException {
        ServerPlayer player = source.getPlayerOrException();
        MobDefinition definition = MobDefinitions.get(mobId);
        if (definition == null) {
            source.sendFailure(Component.translatable("command.oldstories.unknown_mob", mobId.toString()));
            return 0;
        }
        BlockPos center = player.blockPosition();
        // Mantém a altura da zona dentro do mundo (em superplano o chão fica perto do fundo, y = -64).
        int minY = Math.max(player.level().getMinBuildHeight(), center.getY() - ZONE_HALF_HEIGHT);
        int maxY = Math.min(player.level().getMaxBuildHeight() - 1, center.getY() + ZONE_HALF_HEIGHT);
        SpawnZone zone = new SpawnZone(
                definition.name(),
                player.level().dimension(),
                new BlockPos(center.getX() - radius, minY, center.getZ() - radius),
                new BlockPos(center.getX() + radius, maxY, center.getZ() + radius),
                max, 30, SpawnZone.RespawnMode.INDIVIDUAL, 60, 48, SpawnZone.DEFAULT_LEASH_RANGE,
                List.of(new SpawnZone.Entry(mobId, 1, Optional.empty())));
        try {
            SpawnZoneManager.save(source.getServer(), id, zone);
        } catch (IOException e) {
            source.sendFailure(Component.literal(e.getMessage()));
            return 0;
        }
        String path = SpawnZoneManager.zonesFolder(source.getServer()).resolve(id + ".json").toString();
        source.sendSuccess(() -> Component.translatable("command.oldstories.zone.created", id, path), true);
        return 1;
    }

    private static int listZones(CommandSourceStack source) {
        if (SpawnZoneManager.zones().isEmpty()) {
            source.sendSuccess(() -> Component.translatable("command.oldstories.zone.none"), false);
            return 0;
        }
        for (Map.Entry<String, SpawnZoneManager.ZoneRuntime> entry : SpawnZoneManager.zones()) {
            SpawnZoneManager.ZoneRuntime runtime = entry.getValue();
            BlockPos center = runtime.zone().center();
            source.sendSuccess(() -> Component.translatable("command.oldstories.zone.entry",
                    entry.getKey(), runtime.zone().name(), runtime.aliveCount(), runtime.zone().maxMobs(),
                    runtime.pendingRespawns(), center.getX(), center.getY(), center.getZ()), false);
        }
        return SpawnZoneManager.zones().size();
    }

    private static int removeZone(CommandSourceStack source, String id) {
        try {
            if (!SpawnZoneManager.delete(source.getServer(), id)) {
                source.sendFailure(Component.translatable("command.oldstories.zone.not_found", id));
                return 0;
            }
        } catch (IOException e) {
            source.sendFailure(Component.literal(e.getMessage()));
            return 0;
        }
        source.sendSuccess(() -> Component.translatable("command.oldstories.zone.removed", id), true);
        return 1;
    }
}
