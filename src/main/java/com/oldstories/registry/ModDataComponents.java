package com.oldstories.registry;

import java.util.function.Supplier;

import com.mojang.serialization.Codec;
import com.oldstories.OldStories;
import com.oldstories.equipment.EquipmentState;
import com.oldstories.smithing.CrucibleContents;
import com.oldstories.smithing.ForgedItem;
import com.oldstories.smithing.SmithSketch;
import com.oldstories.smithing.Temperature;
import com.oldstories.smithing.Workpiece;

import net.minecraft.core.component.DataComponentType;
import net.minecraft.core.registries.Registries;
import net.minecraft.network.codec.ByteBufCodecs;
import net.minecraft.world.item.component.ItemContainerContents;
import net.neoforged.neoforge.registries.DeferredRegister;

/** Dados que o mod guarda nos itens (Data Components). */
public final class ModDataComponents {
    private ModDataComponents() {}

    public static final DeferredRegister<DataComponentType<?>> COMPONENTS =
            DeferredRegister.create(Registries.DATA_COMPONENT_TYPE, OldStories.MODID);

    /**
     * Pureza antiga do minério (1 a 100). <b>Fora do jogo desde a revisão O5b</b> (docs/OFICIOS_FERRARIA.md seção 19):
     * nada mais grava nem lê; fica registrada só para os itens de mundos de teste carregarem sem erro.
     */
    @Deprecated
    public static final Supplier<DataComponentType<Integer>> PURITY = COMPONENTS.register("purity",
            () -> DataComponentType.<Integer>builder()
                    .persistent(Codec.intRange(1, 100))
                    .networkSynchronized(ByteBufCodecs.VAR_INT)
                    .build());

    /**
     * Temperatura de uma peça de metal: valor, momento em que foi lida e o esfriamento do metal
     * (docs/OFICIOS_FERRARIA.md seção 7). Acima do limiar de "quente" a peça só anda na tenaz.
     */
    public static final Supplier<DataComponentType<Temperature>> TEMPERATURE = COMPONENTS.register("temperature",
            () -> DataComponentType.<Temperature>builder()
                    .persistent(Temperature.CODEC)
                    .networkSynchronized(Temperature.STREAM_CODEC)
                    .build());

    /** A peça presa na tenaz (uma só). Ela vive aqui, não no inventário, enquanto a tenaz a segura. */
    public static final Supplier<DataComponentType<ItemContainerContents>> HELD_PIECE = COMPONENTS.register("held_piece",
            () -> DataComponentType.<ItemContainerContents>builder()
                    .persistent(ItemContainerContents.CODEC)
                    .networkSynchronized(ItemContainerContents.STREAM_CODEC)
                    .cacheEncoding()
                    .build());

    /** A peça em obra: metal, pureza, receita, forma, tensão, etapa e notas (docs/OFICIOS_FERRARIA.md seção 7). */
    public static final Supplier<DataComponentType<Workpiece>> WORKPIECE = COMPONENTS.register("workpiece",
            () -> DataComponentType.<Workpiece>builder()
                    .persistent(Workpiece.CODEC)
                    .networkSynchronized(ByteBufCodecs.fromCodec(Workpiece.CODEC))
                    .build());

    /** O que está dentro do cadinho: minério, pureza, escória, derretido (8.1). */
    public static final Supplier<DataComponentType<CrucibleContents>> CRUCIBLE = COMPONENTS.register("crucible",
            () -> DataComponentType.<CrucibleContents>builder()
                    .persistent(CrucibleContents.CODEC)
                    .networkSynchronized(ByteBufCodecs.fromCodec(CrucibleContents.CODEC))
                    .build());

    /** O que o esboço de ferreiro ensina: receita de arma ou liga (O8-4, docs/OFICIOS_FERRARIA.md seção 12). */
    public static final Supplier<DataComponentType<SmithSketch>> SKETCH = COMPONENTS.register("sketch",
            () -> DataComponentType.<SmithSketch>builder()
                    .persistent(SmithSketch.CODEC)
                    .networkSynchronized(ByteBufCodecs.fromCodec(SmithSketch.CODEC))
                    .build());

    /** A arma montada na bancada: as notas de cada etapa e o autor, para a qualidade da O6 (8.6). */
    public static final Supplier<DataComponentType<ForgedItem>> FORGED = COMPONENTS.register("forged",
            () -> DataComponentType.<ForgedItem>builder()
                    .persistent(ForgedItem.CODEC)
                    .networkSynchronized(ByteBufCodecs.fromCodec(ForgedItem.CODEC))
                    .build());

    /** Desgaste, refino e qualidade de uma peça de equipamento (docs/EQUIPAMENTO.md). */
    public static final Supplier<DataComponentType<EquipmentState>> EQUIPMENT_STATE = COMPONENTS.register(
            "equipment_state", () -> DataComponentType.<EquipmentState>builder()
                    .persistent(EquipmentState.CODEC)
                    .networkSynchronized(ByteBufCodecs.fromCodec(EquipmentState.CODEC))
                    .build());

    /**
     * Ferramenta da casa (docs/OFICIOS_FERRARIA.md 10.1): a tenaz ou o martelo que a oficina alugada empresta a quem
     * não tem os seus. O valor é o NPC que aluga; some do inventário quando o contrato acaba.
     */
    public static final Supplier<DataComponentType<net.minecraft.resources.ResourceLocation>> HOUSE_TOOL =
            COMPONENTS.register("house_tool", () -> DataComponentType.<net.minecraft.resources.ResourceLocation>builder()
                    .persistent(net.minecraft.resources.ResourceLocation.CODEC)
                    .networkSynchronized(net.minecraft.resources.ResourceLocation.STREAM_CODEC)
                    .build());
}
