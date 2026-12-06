package com.oldstories.smithing;

import java.util.Map;

import org.jetbrains.annotations.Nullable;

import com.oldstories.block.ForgeHearthBlockEntity;
import com.oldstories.block.IngotMoldBlockEntity;

import net.minecraft.ChatFormatting;
import net.minecraft.core.BlockPos;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.item.ItemStack;

/**
 * Fundir (docs/OFICIOS_FERRARIA.md 8.1, revisto na O5b; liga na O8-3, seção 5.2): encher o cadinho no ninho,
 * derreter (no {@link ForgeHearthBlockEntity}) e despejar na lingoteira com a tenaz. Sem pureza nem escória: o minério
 * é minério, e o que conta depois é a técnica. A liga é receita fixa ({@link SmithAlloy}): o que entra agachado vai
 * para a liga, o cadinho recusa o que passa da conta e só funde com a receita conhecida e o nível.
 */
public final class Smelting {
    private Smelting() {}

    static boolean isCrucible(ItemStack stack) {
        return stack.is(Smithing.item("crucible"));
    }

    /** Como está a mistura do cadinho: o que o fogo faz com ela e o que a dica diz. */
    public enum Kind { EMPTY, FILLING, READY, ALLOY_MISSING, ALLOY_UNKNOWN, ALLOY_LEVEL, MIXED, MOLTEN }

    /**
     * A mistura lida: o tipo, o metal que sai (se fecha), a liga (se é liga), quantos itens e quantos o metal puro
     * pede.
     */
    public record Status(@Nullable CrucibleContents contents, Kind kind, @Nullable SmithMaterial result,
                         @Nullable Map.Entry<ResourceLocation, SmithAlloy> alloy, int count, int needed) {

        /** O que falta para fechar a liga ("1 Carvão"), ou vazio. */
        public Component missing() {
            return alloy == null || contents == null ? Component.empty() : alloy.getValue().missing(contents.items());
        }
    }

    /**
     * Lê a mistura para quem usa a oficina. Metal puro funde quando fecha a conta; liga funde quando fecha a receita,
     * o jogador conhece a liga e tem o nível (5.2). Sem jogador (ninguém na oficina), a liga não funde.
     */
    public static Status status(@Nullable CrucibleContents contents, @Nullable ServerPlayer player) {
        if (contents == null || contents.isEmpty()) {
            return new Status(contents, Kind.EMPTY, null, null, 0, SmithMaterial.Smelt.DEFAULT.oresPerIngot());
        }
        if (contents.molten()) {
            return new Status(contents, Kind.MOLTEN, contents.metal().map(SmithMaterial::get).orElse(null), null,
                    contents.count(), 0);
        }
        int count = contents.count();
        if (!contents.alloy()) {
            SmithMaterial pure = contents.pure().orElse(null);
            if (pure == null) {
                return new Status(contents, Kind.MIXED, null, null, count, 0);
            }
            int needed = pure.smelt().oresPerIngot();
            return new Status(contents, count < needed ? Kind.FILLING : Kind.READY, pure, null, count, needed);
        }
        Map.Entry<ResourceLocation, SmithAlloy> alloy = SmithAlloy.accepting(contents.items());
        if (alloy == null) {
            return new Status(contents, Kind.MIXED, null, null, count, 0);
        }
        SmithMaterial result = SmithMaterial.get(alloy.getValue().result());
        if (result == null) {
            return new Status(contents, Kind.MIXED, null, alloy, count, 0);
        }
        Kind kind;
        if (!alloy.getValue().complete(contents.items())) {
            kind = Kind.ALLOY_MISSING;
        } else if (player == null || !Smithing.knowsAlloy(player, alloy.getKey(), alloy.getValue())) {
            kind = Kind.ALLOY_UNKNOWN;
        } else if (Smithing.level(player) < alloy.getValue().professionLevel()) {
            kind = Kind.ALLOY_LEVEL;
        } else {
            kind = Kind.READY;
        }
        return new Status(contents, kind, result, alloy, count, 0);
    }

    /**
     * Se o clique com este item no braseiro é para o cadinho do ninho: minério sempre; o resto (carvão, lingote) só
     * agachado e só se entra em alguma liga. Sem agachar, o carvão continua indo para o fogo.
     */
    public static boolean forCrucible(ItemStack nest, ItemStack stack, boolean sneaking) {
        if (!isCrucible(nest) || stack.isEmpty()) {
            return false;
        }
        if (SmithMaterial.ofOre(stack) != null) {
            return true;
        }
        return sneaking && SmithAlloy.isIngredient(BuiltInRegistries.ITEM.getKey(stack.getItem()));
    }

    /**
     * Clique com minério (de pé) ou com ingrediente de liga (agachado) no braseiro: entra no cadinho do ninho. De pé
     * é metal puro, até a conta do metal; agachado (ou com a mistura já em liga) é liga, e o cadinho recusa o que
     * passa da receita (5.2).
     */
    public static void addIngredient(ServerPlayer player, ForgeHearthBlockEntity hearth, ItemStack stack,
            boolean sneaking) {
        ItemStack crucible = hearth.nest();
        if (!isCrucible(crucible)) {
            WorkshopActions.say(player, "oldstories.smithing.need_crucible", ChatFormatting.GRAY);
            return;
        }
        CrucibleContents contents = CrucibleContents.of(crucible);
        if (contents == null) {
            contents = CrucibleContents.EMPTY;
        }
        if (contents.molten()) {
            WorkshopActions.say(player, "oldstories.smithing.crucible_molten", ChatFormatting.GRAY);
            return;
        }
        ResourceLocation id = BuiltInRegistries.ITEM.getKey(stack.getItem());
        CrucibleContents next;
        if (!sneaking && !contents.alloy()) {                  // de pé: metal puro
            next = contents.with(id, false);
            SmithMaterial pure = next.pure().orElse(null);
            if (pure == null) {
                WorkshopActions.say(player, "oldstories.smithing.crucible_other_metal", ChatFormatting.GRAY);
                return;
            }
            if (next.count() > pure.smelt().oresPerIngot()) {
                boolean alloyFits = SmithAlloy.accepting(contents.with(id, true).items()) != null;
                WorkshopActions.say(player, alloyFits ? "oldstories.smithing.crucible_full_alloy"
                        : "oldstories.smithing.crucible_full", ChatFormatting.GRAY);
                return;
            }
        } else {                                               // agachado: liga
            next = contents.with(id, true);
            if (SmithAlloy.accepting(next.items()) == null) {
                if (SmithAlloy.isIngredient(id) && SmithAlloy.accepting(contents.items()) != null) {
                    player.displayClientMessage(Component.translatable("oldstories.smithing.crucible_enough",
                            stack.getHoverName()).withStyle(ChatFormatting.GRAY), true);
                } else {
                    WorkshopActions.say(player, "oldstories.smithing.crucible_not_alloy", ChatFormatting.GRAY);
                }
                return;
            }
        }
        ItemStack filled = crucible.copy();
        CrucibleContents.put(filled, next);
        hearth.setNest(filled);
        stack.consume(1, player);
        Workshop.tongsSound(player.level(), hearth.getBlockPos());
        Status now = status(next, player);
        Component line;
        if (now.alloy() != null) {
            line = now.kind() == Kind.ALLOY_MISSING
                    ? Component.translatable("oldstories.smithing.crucible_alloy",
                            now.alloy().getValue().displayName(), now.missing())
                    : Component.translatable("oldstories.smithing.crucible_alloy_done",
                            now.alloy().getValue().displayName());
        } else {
            line = Component.translatable("oldstories.smithing.crucible_count", now.count(), now.needed());
        }
        player.displayClientMessage(line.copy().withStyle(ChatFormatting.GRAY), true);
    }

    /**
     * Agachado de mão vazia no braseiro com o cadinho ainda sem derreter: os ingredientes voltam para o inventário
     * (nada se perde, 5.2). Devolve false se não havia o que tirar.
     */
    public static boolean takeIngredients(ServerPlayer player, ForgeHearthBlockEntity hearth) {
        ItemStack crucible = hearth.nest();
        CrucibleContents contents = isCrucible(crucible) ? CrucibleContents.of(crucible) : null;
        if (contents == null || contents.molten() || contents.count() <= 0) {
            return false;
        }
        for (Map.Entry<ResourceLocation, Integer> e : contents.items().entrySet()) {
            player.getInventory().placeItemBackInInventory(
                    new ItemStack(BuiltInRegistries.ITEM.get(e.getKey()), e.getValue()));
        }
        ItemStack emptied = crucible.copy();
        CrucibleContents.put(emptied, null);
        hearth.setNest(emptied);
        Workshop.tongsSound(player.level(), hearth.getBlockPos());
        WorkshopActions.say(player, "oldstories.smithing.crucible_emptied", ChatFormatting.GRAY);
        return true;
    }

    /**
     * O cadinho no ninho chegou a {@code temp}: derrete se a mistura está pronta para quem usa a oficina e o calor
     * passou o de fusão do metal que sai. Mexe no próprio {@code crucible}; devolve o metal que saiu, ou null.
     */
    @Nullable
    public static SmithMaterial tryMelt(ItemStack crucible, float temp, @Nullable ServerPlayer user) {
        CrucibleContents contents = CrucibleContents.of(crucible);
        Status status = status(contents, user);
        if (status.kind() != Kind.READY || status.result() == null || temp < status.result().smelt().meltHeat()) {
            return null;
        }
        ResourceLocation id = status.result().id();
        if (id == null) {
            return null;
        }
        CrucibleContents.put(crucible, contents.melt(id));
        return status.result();
    }

    /**
     * Tenaz com o cadinho derretido, clique na lingoteira vazia: despeja. O cadinho tem que estar ainda acima do calor
     * de fusão (esfriou, volta ao fogo).
     */
    public static void pour(ServerPlayer player, ItemStack tongs, IngotMoldBlockEntity mold) {
        ItemStack crucible = Workshop.held(tongs);
        CrucibleContents contents = CrucibleContents.of(crucible);
        if (contents == null || !contents.molten() || contents.metal().isEmpty()) {
            WorkshopActions.say(player, "oldstories.smithing.nothing_to_pour", ChatFormatting.GRAY);
            return;
        }
        SmithMaterial material = SmithMaterial.get(contents.metal().get());
        if (material == null) {
            return;
        }
        if (Temperature.of(crucible, player.level()) < material.smelt().meltHeat()) {
            WorkshopActions.say(player, "oldstories.smithing.solidified", ChatFormatting.GOLD);
            return;
        }
        if (!mold.isEmpty()) {
            WorkshopActions.say(player, "oldstories.smithing.mold_full", ChatFormatting.GRAY);
            return;
        }
        mold.cast(material, material.smelt().meltHeat(), player);
        CrucibleContents.put(crucible, null);                  // o cadinho volta vazio (e quente) para a tenaz
        Workshop.hold(tongs, crucible);
        player.swing(InteractionHand.MAIN_HAND, true);
        BlockPos pos = mold.getBlockPos();
        ((ServerLevel) player.level()).sendParticles(ParticleTypes.LAVA, pos.getX() + 0.5, pos.getY() + 0.5,
                pos.getZ() + 0.5, 5, 0.12, 0.05, 0.12, 0.0);
        Smithing.sound(player.level(), pos, Smithing.sounds().pour(), 0.8F, 1F);
        Smithing.xp(player, WorkshopConfig.get().smithing().smeltXp());
        WorkshopActions.say(player, "oldstories.smithing.poured", ChatFormatting.GREEN);
    }
}
