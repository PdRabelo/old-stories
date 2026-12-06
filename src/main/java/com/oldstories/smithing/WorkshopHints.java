package com.oldstories.smithing;

import java.util.List;
import java.util.Map;

import org.jetbrains.annotations.Nullable;

import com.oldstories.block.AnvilBlockEntity;
import com.oldstories.block.AssemblyBenchBlockEntity;
import com.oldstories.block.ForgeHearthBlockEntity;
import com.oldstories.block.IngotMoldBlockEntity;

import net.minecraft.core.BlockPos;
import net.minecraft.network.chat.Component;
import net.minecraft.network.chat.MutableComponent;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.Level;

/**
 * O próximo passo da peça, para a HUD do modo oficina (revisão O5b, docs/OFICIOS_FERRARIA.md seção 19): o servidor
 * olha a tenaz, a bigorna, os ninhos, a lingoteira e a bancada, nessa ordem, e diz em uma linha o que fazer agora
 * com a primeira peça que achar. Sem peça, diz como começar (ou como acender o fogo).
 *
 * <p>Chaves {@code hud.oldstories.workshop.hint.*}.
 */
public final class WorkshopHints {
    private WorkshopHints() {}

    private enum Where { TONGS, ANVIL, NEST }

    public static Component next(ServerPlayer player, ForgeHearthBlockEntity core, Map<Station, BlockPos> at) {
        Level level = player.level();
        ItemStack tongs = Workshop.anyTongs(player);
        ItemStack held = tongs.isEmpty() ? ItemStack.EMPTY : Workshop.held(tongs);
        Component hint = held.isEmpty() ? null : forPiece(player, held, Where.TONGS, core, level);
        if (hint == null && at.get(Station.ANVIL) != null
                && level.getBlockEntity(at.get(Station.ANVIL)) instanceof AnvilBlockEntity anvil) {
            hint = forPiece(player, anvil.piece(), Where.ANVIL, core, level);
        }
        if (hint == null) {
            for (BlockPos p : core.row()) {
                if (level.getBlockEntity(p) instanceof ForgeHearthBlockEntity block && !block.nest().isEmpty()) {
                    hint = forPiece(player, block.nest(), Where.NEST, core, level);
                    if (hint != null) {
                        break;
                    }
                }
            }
        }
        if (hint == null && at.get(Station.MOLD) != null
                && level.getBlockEntity(at.get(Station.MOLD)) instanceof IngotMoldBlockEntity mold && !mold.isEmpty()) {
            hint = key(mold.isLiquid() ? "mold_wait" : "mold_take");
        }
        if (hint == null && at.get(Station.BENCH) != null
                && level.getBlockEntity(at.get(Station.BENCH)) instanceof AssemblyBenchBlockEntity bench
                && Assembling.isBlade(bench.get(AssemblyBenchBlockEntity.BLADE))) {
            hint = bench(Workpiece.of(bench.get(AssemblyBenchBlockEntity.BLADE)));
        }
        if (hint == null) {
            hint = core.heat() <= 0F ? key(core.coal() <= 0F ? "coal" : "ignite") : key("start");
        }
        return hint;
    }

    @Nullable
    private static Component forPiece(ServerPlayer player, ItemStack stack, Where where, ForgeHearthBlockEntity core,
            Level level) {
        if (stack.isEmpty()) {
            return null;
        }
        float temp = Temperature.of(stack, level);
        if (Smelting.isCrucible(stack)) {
            return crucible(Smelting.status(CrucibleContents.of(stack), player), where, core);
        }
        Workpiece work = Workpiece.of(stack);
        SmithMaterial ingotMetal = SmithMaterial.ofIngot(stack);
        if ((work == null && ingotMetal != null) || (work != null && work.step() == Workpiece.Step.CAST)) {
            SmithMaterial metal = work != null ? SmithMaterial.get(work.material()) : ingotMetal;
            if (metal == null) {
                return null;
            }
            float min = metal.work().workMin();
            boolean ready = temp >= min;
            return switch (where) {
                case NEST -> ready ? key("to_anvil")
                        : core.heat() < min ? fire(core, "pump") : key("heating", Math.round(temp), Math.round(min));
                case TONGS -> key(ready ? "to_anvil" : "to_nest");
                case ANVIL -> !ready ? key("reheat")
                        : key("hammer", work == null ? 0 : Math.round(work.form()));
            };
        }
        if (work == null) {
            return null;
        }
        return switch (work.step()) {
            case FORGED -> quench(work, temp, where);
            case QUENCHED -> key(where == Where.TONGS ? "sharpen" : "take_sharpen");
            case SHARPENED -> bench(work);
            default -> null;
        };
    }

    /**
     * O cadinho (8.1 e 5.2): enchendo, o que falta na liga, por que a liga não funde, fundindo, derreteu. Fora do
     * ninho, só "leve ao ninho" até derreter.
     */
    private static Component crucible(Smelting.Status status, Where where, ForgeHearthBlockEntity core) {
        Smelting.Kind kind = status.kind();
        if (kind == Smelting.Kind.MOLTEN) {
            return key(where == Where.TONGS ? "pour" : "take_crucible");
        }
        if (where != Where.NEST) {
            return key("to_nest");
        }
        return switch (kind) {
            case EMPTY -> key("crucible_empty");
            case FILLING -> key("crucible_fill", status.count(), status.needed());
            case MIXED -> key("crucible_mixed");
            case ALLOY_MISSING -> key("alloy_missing", status.alloy().getValue().displayName(), status.missing());
            case ALLOY_UNKNOWN -> key("alloy_unknown", status.alloy().getValue().displayName());
            case ALLOY_LEVEL -> key("alloy_level", status.alloy().getValue().displayName(),
                    status.alloy().getValue().professionLevel());
            default -> core.heat() < status.result().smelt().meltHeat() ? fire(core, "pump_white") : key("melting");
        };
    }

    private static Component quench(Workpiece work, float temp, Where where) {
        SmithMaterial metal = SmithMaterial.get(work.material());
        QuenchMedium medium = QuenchMedium.lowestFor(Smithing.quenchTier(work));
        Component name = medium == null ? Component.literal("?") : medium.displayName();
        if (metal == null) {
            return key("quench", name);
        }
        if (temp < metal.work().quenchMin()) {
            return key("quench_reheat");
        }
        if (temp > metal.work().quenchMax()) {
            return key(where == Where.NEST ? "quench_take" : "quench_cool", Math.round(metal.work().quenchMax()));
        }
        return key(where == Where.TONGS ? "quench" : "quench_take", name);
    }

    private static Component bench(Workpiece blade) {
        SmithRecipe recipe = blade == null ? null : blade.recipe().map(SmithRecipe::get).orElse(null);
        if (recipe == null || recipe.materials().isEmpty()) {
            return key("bench_bare");
        }
        MutableComponent list = Component.empty();
        List<SmithRecipe.Material> materials = recipe.materials();
        for (int i = 0; i < materials.size(); i++) {
            SmithRecipe.Material m = materials.get(i);
            list.append(i == 0 ? Component.empty() : Component.literal(", "))
                    .append(Component.literal(m.count() + " ")).append(m.display());
        }
        return key("bench", list);
    }

    /** Precisa de mais fogo: sem fogo, acender (ou carvão); com fogo, a dica de bombear. */
    private static Component fire(ForgeHearthBlockEntity core, String pump) {
        if (core.heat() <= 0F) {
            return key(core.coal() <= 0F ? "coal" : "ignite");
        }
        return key(core.coal() <= 0F ? "coal" : pump);
    }

    private static Component key(String name, Object... args) {
        return Component.translatable("hud.oldstories.workshop.hint." + name, args);
    }
}
