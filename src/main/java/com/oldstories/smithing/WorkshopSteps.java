package com.oldstories.smithing;

import java.util.ArrayList;
import java.util.List;
import java.util.Map;

import org.jetbrains.annotations.Nullable;

import com.oldstories.block.AnvilBlockEntity;
import com.oldstories.block.AssemblyBenchBlockEntity;
import com.oldstories.block.ForgeHearthBlockEntity;
import com.oldstories.block.IngotMoldBlockEntity;
import com.oldstories.block.QuenchBarrelBlock;
import com.oldstories.block.QuenchBarrelBlockEntity;
import com.oldstories.equipment.Refining;
import com.oldstories.smithing.WorkshopStep.Gesture;
import com.oldstories.smithing.WorkshopStep.Need;

import net.minecraft.core.BlockPos;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.tags.TagKey;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.Level;

/**
 * Qual é o próximo clique ({@link WorkshopStep}): o servidor olha a tenaz, a bigorna, os ninhos, a lingoteira e a bancada,
 * nessa ordem, e segue a primeira peça que achar. Sem peça, o passo é o de começar (ou o de acender o fogo).
 *
 * <p>Todo passo que depende de calor tem folga: quem está bombeando segue até passar do necessário, e quem espera a peça espera ela passar
 * também. Sem isso, a um grau do limite, o próximo clique iria e voltaria entre duas estações.
 */
public final class WorkshopSteps {
    private WorkshopSteps() {}

    private enum Where { TONGS, ANVIL, NEST }

    /** A folga do fogo e a da peça, em graus. */
    private static final float FIRE_SPARE = 12F, PIECE_SPARE = 6F;

    /** A oficina de quem trabalha: o jogador, o núcleo e onde está cada estação. */
    private record Shop(ServerPlayer player, ForgeHearthBlockEntity core, Map<Station, BlockPos> at, WorkshopStep before) {
        Level level() {
            return player.level();
        }

        /** O passo numa estação; se ela não existe, a própria estação é o que falta. */
        WorkshopStep on(Station station, Gesture gesture, ItemStack... tools) {
            BlockPos pos = at.get(station);
            return pos != null ? WorkshopStep.of(gesture, pos, tools)
                    : WorkshopStep.of(Gesture.PUT, core.getBlockPos(), station.icon()).blocked(0);
        }

        /** O fogo chega para isto? Quem estava bombeando só para com a folga. */
        boolean hotEnough(float need) {
            return core.heat() >= (before.gesture() == Gesture.PUMP ? plenty(need) : need);
        }

        /** A peça do ninho está pronta para sair? Quem estava esperando só sai com a folga, ou quando ela já pegou todo o calor que o fogo tem. */
        boolean ready(float temp, float need, Where where) {
            return temp >= need && (where != Where.NEST || before.gesture() != Gesture.WAIT && before.gesture() != Gesture.PUMP
                    || temp >= need + PIECE_SPARE || temp >= core.heat() - 2F);
        }

        /** O primeiro ninho vazio da fileira, ou o do núcleo. */
        BlockPos freeNest() {
            for (BlockPos p : core.row()) {
                if (level().getBlockEntity(p) instanceof ForgeHearthBlockEntity block && block.nest().isEmpty()) {
                    return p;
                }
            }
            return core.getBlockPos();
        }
    }

    public static WorkshopStep next(ServerPlayer player, ForgeHearthBlockEntity core, Map<Station, BlockPos> at, WorkshopStep before) {
        Shop shop = new Shop(player, core, at, before);
        Level level = player.level();
        ItemStack tongs = Workshop.anyTongs(player);
        WorkshopStep step = tongs.isEmpty() ? null : forPiece(shop, Workshop.held(tongs), Where.TONGS, player.blockPosition());
        if (step == null && at.get(Station.ANVIL) != null
                && level.getBlockEntity(at.get(Station.ANVIL)) instanceof AnvilBlockEntity anvil) {
            step = forPiece(shop, anvil.piece(), Where.ANVIL, at.get(Station.ANVIL));
        }
        for (BlockPos p : core.row()) {
            if (step == null && level.getBlockEntity(p) instanceof ForgeHearthBlockEntity block) {
                step = forPiece(shop, block.nest(), Where.NEST, p);
            }
        }
        if (step == null && at.get(Station.MOLD) != null
                && level.getBlockEntity(at.get(Station.MOLD)) instanceof IngotMoldBlockEntity mold && !mold.isEmpty()) {
            step = shop.on(Station.MOLD, mold.isLiquid() ? Gesture.WAIT : Gesture.TAKE, tongs());
        }
        if (step == null && at.get(Station.BENCH) != null
                && level.getBlockEntity(at.get(Station.BENCH)) instanceof AssemblyBenchBlockEntity bench
                && Assembling.isBlade(bench.get(AssemblyBenchBlockEntity.BLADE))) {
            step = bench(shop, bench);
        }
        if (step == null) {
            BlockPos anvil = at.get(Station.ANVIL);
            step = anvil != null && Tempering.hasWork(player) ? WorkshopStep.of(Gesture.STRIKE, anvil, item("smith_hammer"))   // refinar não pede fogo
                    : core.heat() <= 0F ? fire(shop, 0F) : start(shop);
        }
        return step;
    }

    private static float plenty(float need) {
        return Math.min(97F, need + FIRE_SPARE);
    }

    /** Nada em obra: o cadinho ou um lingote no ninho, o que o jogador tiver. */
    private static WorkshopStep start(Shop shop) {
        ItemStack any = item("crucible");
        for (ItemStack stack : shop.player().getInventory().items) {
            if (Smelting.isCrucible(stack) || SmithMaterial.ofIngot(stack) != null) {
                any = stack.copyWithCount(1);
                break;
            }
        }
        return WorkshopStep.of(Gesture.PUT, shop.freeNest(), any);
    }

    @Nullable
    private static WorkshopStep forPiece(Shop shop, ItemStack stack, Where where, BlockPos pos) {
        if (stack.isEmpty()) {
            return null;
        }
        if (where == Where.ANVIL && Refining.fits(stack)) {
            return Tempering.canTry(shop.player(), stack) ? WorkshopStep.of(Gesture.STRIKE, pos, item("smith_hammer")) : null;
        }
        float temp = Temperature.of(stack, shop.level());
        if (Smelting.isCrucible(stack)) {
            return crucible(shop, stack, temp, where, pos);
        }
        Workpiece work = Workpiece.of(stack);
        SmithMaterial ingotMetal = SmithMaterial.ofIngot(stack);
        if ((work == null && ingotMetal != null) || (work != null && work.step() == Workpiece.Step.CAST)) {
            SmithMaterial metal = work != null ? SmithMaterial.get(work.material()) : ingotMetal;
            return metal == null ? null : hammer(shop, stack, work, metal, temp, where, pos);
        }
        if (work == null) {
            return null;
        }
        return switch (work.step()) {
            case FORGED -> quench(shop, stack, work, temp, where, pos);
            case QUENCHED -> where == Where.TONGS ? shop.on(Station.GRINDSTONE, Gesture.GRIND, stack) : take(pos);
            case SHARPENED -> where == Where.TONGS ? shop.on(Station.BENCH, Gesture.PUT, stack) : take(pos);
            default -> null;
        };
    }

    /** Do ninho quente à bigorna, e o martelo enquanto a peça estiver na cor. */
    private static WorkshopStep hammer(Shop shop, ItemStack stack, @Nullable Workpiece work, SmithMaterial metal, float temp,
            Where where, BlockPos pos) {
        float min = metal.work().workMin();
        if (!shop.ready(temp, min, where)) {
            return reheat(shop, stack, min, 100F, where, pos);
        }
        ResourceLocation recipeId = work == null ? null : work.recipe().orElse(null);
        SmithRecipe recipe = recipeId == null ? null : SmithRecipe.get(recipeId);
        if (work == null) {
            Map.Entry<ResourceLocation, SmithRecipe> known = Smithing.recipeFor(shop.player(), metal.id());
            recipe = known == null ? null : known.getValue();
        }
        ItemStack goal = result(recipe, metal.id());
        WorkshopStep step = switch (where) {
            case NEST -> take(pos);
            case TONGS -> shop.on(Station.ANVIL, Gesture.PUT, stack);
            case ANVIL -> recipe == null ? WorkshopStep.of(Gesture.STRIKE, pos, item("smith_sketch")).blocked(0)
                    : WorkshopStep.of(Gesture.STRIKE, pos, item("smith_hammer"));
        };
        return step.heat(stack, min, 100F).towards(goal, work == null ? 0F : work.form() / 100F);
    }

    /** Fria demais para o passo: volta ao ninho, e no ninho espera (ou pede mais fogo). */
    private static WorkshopStep reheat(Shop shop, ItemStack stack, float from, float to, Where where, BlockPos pos) {
        WorkshopStep step = switch (where) {
            case NEST -> !shop.hotEnough(from) ? null : WorkshopStep.of(Gesture.WAIT, pos, stack);
            case TONGS -> WorkshopStep.of(Gesture.PUT, shop.freeNest(), stack);
            case ANVIL -> take(pos);
        };
        return step == null ? fire(shop, from) : step.heat(stack, from, to);
    }

    private static WorkshopStep crucible(Shop shop, ItemStack stack, float temp, Where where, BlockPos pos) {
        CrucibleContents contents = CrucibleContents.of(stack);
        Smelting.Status status = Smelting.status(contents, shop.player());
        if (status.kind() == Smelting.Kind.MOLTEN) {
            float melt = status.result() == null ? 0F : status.result().smelt().meltHeat();
            if (!shop.ready(temp, melt, where)) {
                return reheat(shop, stack, melt, 100F, where, pos);
            }
            return (where == Where.TONGS ? shop.on(Station.MOLD, Gesture.POUR, stack) : take(pos)).heat(stack, melt, 100F);
        }
        if (where != Where.NEST) {
            return where == Where.TONGS ? WorkshopStep.of(Gesture.PUT, shop.freeNest(), stack) : take(pos);
        }
        return switch (status.kind()) {
            case EMPTY, FILLING -> {
                SmithAlloy alloy = status.kind() == Smelting.Kind.EMPTY ? wantedAlloy(shop.player()) : null;
                yield alloy != null ? alloy(shop, alloy, Map.of(), pos) : ore(shop, status, pos);
            }
            case MIXED -> WorkshopStep.of(Gesture.TAKE, pos, contents == null ? tongs() : first(contents)).crouched().blocked(0);
            case ALLOY_MISSING -> alloy(shop, status.alloy().getValue(), contents.items(), pos);
            case ALLOY_UNKNOWN -> WorkshopStep.of(Gesture.PUT, pos, item("smith_sketch")).blocked(0);
            case ALLOY_LEVEL -> WorkshopStep.of(Gesture.PUT, pos, item("smith_hammer"))
                    .blocked(status.alloy().getValue().professionLevel());
            default -> {
                float melt = status.result().smelt().meltHeat();
                yield !shop.hotEnough(melt) ? fire(shop, melt)
                        : WorkshopStep.of(Gesture.WAIT, pos, stack).heat(stack, melt, 100F);
            }
        };
    }

    /** Metal puro: o minério que o jogador tem, ou o do primeiro metal, e quantos já entraram. */
    private static WorkshopStep ore(Shop shop, Smelting.Status status, BlockPos pos) {
        SmithMaterial metal = status.result();
        ItemStack ore = ItemStack.EMPTY;
        for (ItemStack stack : shop.player().getInventory().items) {
            SmithMaterial of = stack.isEmpty() ? null : SmithMaterial.ofOre(stack);
            if (of != null && (metal == null || of == metal)) {
                ore = stack.copyWithCount(1);
                metal = of;
                break;
            }
        }
        for (SmithMaterial of : SmithMaterial.MATERIALS.all()) {
            if (ore.isEmpty() && !of.ores().isEmpty() && (metal == null || of == metal)) {
                ore = new ItemStack(SmithMaterial.item(of.ores().getFirst()));
                metal = of;
            }
        }
        if (metal == null) {
            return WorkshopStep.NONE;
        }
        return WorkshopStep.of(Gesture.PUT, pos, ore)
                .needing(List.of(new Need(ore, status.count(), metal.smelt().oresPerIngot())));
    }

    /** A liga que o jogador sabe fazer e dá sinal de querer: agachado, ou com um ingrediente que não é minério na mão. */
    @Nullable
    private static SmithAlloy wantedAlloy(ServerPlayer player) {
        ItemStack hand = player.getMainHandItem();
        boolean ingredient = !hand.isEmpty() && SmithMaterial.ofOre(hand) == null
                && SmithAlloy.isIngredient(BuiltInRegistries.ITEM.getKey(hand.getItem()));
        if (!ingredient && !player.isShiftKeyDown()) {
            return null;
        }
        for (Map.Entry<ResourceLocation, SmithAlloy> e : SmithAlloy.all()) {
            if (Smithing.knowsAlloy(player, e.getKey(), e.getValue())
                    && Smithing.level(player) >= e.getValue().professionLevel()) {
                return e.getValue();
            }
        }
        return null;
    }

    private static WorkshopStep alloy(Shop shop, SmithAlloy alloy, Map<ResourceLocation, Integer> inside, BlockPos pos) {
        List<Need> needs = new ArrayList<>();
        ItemStack missing = ItemStack.EMPTY;
        for (SmithAlloy.Ingredient ingredient : alloy.ingredients()) {
            int have = 0;
            ItemStack shown = ItemStack.EMPTY;
            for (Map.Entry<ResourceLocation, Integer> e : inside.entrySet()) {
                if (ingredient.matches(e.getKey())) {
                    have += e.getValue();
                    shown = new ItemStack(BuiltInRegistries.ITEM.get(e.getKey()));
                }
            }
            for (ItemStack stack : shop.player().getInventory().items) {
                if (have < ingredient.count() && !stack.isEmpty()
                        && ingredient.matches(BuiltInRegistries.ITEM.getKey(stack.getItem()))) {
                    shown = stack.copyWithCount(1);
                    break;
                }
            }
            if (shown.isEmpty()) {
                shown = ingredient.icon();
            }
            needs.add(new Need(shown, Math.min(have, ingredient.count()), ingredient.count()));
            if (have < ingredient.count() && missing.isEmpty()) {
                missing = shown;
            }
        }
        return WorkshopStep.of(Gesture.PUT, pos, missing).needing(needs).crouched();
    }

    /** Têmpera: primeiro o barril com o meio certo, depois a cor certa, depois o mergulho. */
    private static WorkshopStep quench(Shop shop, ItemStack stack, Workpiece work, float temp, Where where, BlockPos pos) {
        SmithMaterial metal = SmithMaterial.get(work.material());
        if (metal == null) {
            return WorkshopStep.NONE;
        }
        float min = metal.work().quenchMin(), max = metal.work().quenchMax();
        if (!shop.ready(temp, min, where)) {
            return reheat(shop, stack, min, max, where, pos);
        }
        BlockPos at = shop.at().get(Station.QUENCH);
        if (at != null && shop.level().getBlockEntity(at) instanceof QuenchBarrelBlockEntity barrel) {
            ItemStack fill = Quenching.missing(barrel.medium(), Smithing.quenchTier(work));
            if (!fill.isEmpty()) {
                return WorkshopStep.of(barrel.medium() != QuenchBarrelBlock.Medium.EMPTY && fill.is(Items.BUCKET)
                        ? Gesture.TAKE : Gesture.PUT, at, fill).heat(stack, min, max);
            }
        }
        if (where != Where.TONGS) {
            return take(pos).heat(stack, min, max);
        }
        return shop.on(Station.QUENCH, temp > max ? Gesture.WAIT : Gesture.DIP, stack).heat(stack, min, max);
    }

    /** A lâmina na manta: os materiais da receita, e o martelo quando estão todos lá. */
    private static WorkshopStep bench(Shop shop, AssemblyBenchBlockEntity bench) {
        Workpiece blade = Workpiece.of(bench.get(AssemblyBenchBlockEntity.BLADE));
        SmithRecipe recipe = blade.recipe().map(SmithRecipe::get).orElse(null);
        List<Need> needs = new ArrayList<>();
        ItemStack missing = ItemStack.EMPTY;
        for (int i = 0; recipe != null && i < recipe.materials().size() && i < SmithRecipe.MAX_MATERIALS; i++) {
            SmithRecipe.Material material = recipe.materials().get(i);
            ItemStack there = bench.get(i + 1);
            int have = material.matches(there) ? Math.min(there.getCount(), material.count()) : 0;
            ItemStack shown = have > 0 ? there.copyWithCount(1) : material.icon();
            for (ItemStack stack : shop.player().getInventory().items) {
                if (have == 0 && material.matches(stack)) {
                    shown = stack.copyWithCount(1);
                    break;
                }
            }
            needs.add(new Need(shown, have, material.count()));
            if (have < material.count() && missing.isEmpty()) {
                missing = shown;
            }
        }
        BlockPos at = shop.at().get(Station.BENCH);
        ItemStack goal = result(recipe, blade.material());
        return (missing.isEmpty() ? WorkshopStep.of(Gesture.STRIKE, at, item("smith_hammer"))
                : WorkshopStep.of(Gesture.PUT, at, missing)).needing(needs).towards(goal, missing.isEmpty() ? 1F : 0F);
    }

    /** O fogo precisa chegar a {@code need}: carvão, depois acender, depois bombear. */
    private static WorkshopStep fire(Shop shop, float need) {
        BlockPos at = shop.core().getBlockPos();
        if (shop.core().coal() <= 0F) {
            return WorkshopStep.of(Gesture.PUT, at, owned(shop.player(), Workshop.FUEL, Items.CHARCOAL));
        }
        if (shop.core().heat() <= 0F) {
            return WorkshopStep.of(Gesture.PUT, at, owned(shop.player(), Workshop.IGNITERS, Items.FLINT_AND_STEEL));
        }
        return shop.on(Station.BELLOWS, Gesture.PUMP, Station.BELLOWS.icon()).heat(ItemStack.EMPTY, plenty(need), 100F);
    }

    private static WorkshopStep take(BlockPos pos) {
        return WorkshopStep.of(Gesture.TAKE, pos, tongs());
    }

    private static ItemStack owned(ServerPlayer player, TagKey<Item> tag, Item otherwise) {
        for (ItemStack stack : player.getInventory().items) {
            if (stack.is(tag)) {
                return stack.copyWithCount(1);
            }
        }
        return new ItemStack(otherwise);
    }

    private static ItemStack first(CrucibleContents contents) {
        return contents.items().keySet().stream().findFirst().map(id -> new ItemStack(BuiltInRegistries.ITEM.get(id)))
                .orElse(ItemStack.EMPTY);
    }

    private static ItemStack result(@Nullable SmithRecipe recipe, ResourceLocation material) {
        ResourceLocation id = recipe == null ? null : recipe.results().get(material);
        return id == null ? ItemStack.EMPTY : new ItemStack(SmithMaterial.item(id));
    }

    private static ItemStack tongs() {
        return item("smith_tongs");
    }

    private static ItemStack item(String path) {
        return new ItemStack(Smithing.item(path));
    }
}
