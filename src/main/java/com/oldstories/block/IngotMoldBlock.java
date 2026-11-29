package com.oldstories.block;

import java.util.HashMap;
import java.util.Locale;
import java.util.Map;
import java.util.Set;

import com.google.gson.JsonObject;

import net.minecraft.util.StringRepresentable;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.StateDefinition;
import net.minecraft.world.level.block.state.properties.EnumProperty;

/**
 * A lingoteira: peça solta com o metal ({@code metal}) e o ponto do lingote ({@code cast}) no blockstate. Formas,
 * modelos, o estado de quem é posto no mundo ({@code state_default}) e a luz de cada combinação ({@code state_light},
 * chave = "{metal}_{cast}") vêm do {@code oldstories_blocks.json}, escrito pela forja de blocos.
 *
 * <p>Ainda é decorativa: o estado só muda por comando. Despejar, esfriar e tirar o lingote são das etapas O4 e O5
 * (docs/OFICIOS_FERRARIA.md; a lista está em art/forge/fichas/item_ingot_mold.md, "Voltar nesta peça").
 */
public class IngotMoldBlock extends ShapeBlock {

    public enum Metal implements StringRepresentable {
        IRON, VEILED;

        @Override
        public String getSerializedName() {
            return name().toLowerCase(Locale.ROOT);
        }
    }

    public enum Cast implements StringRepresentable {
        EMPTY, MOLTEN, ORANGE, RED, COLD;

        @Override
        public String getSerializedName() {
            return name().toLowerCase(Locale.ROOT);
        }
    }

    public static final EnumProperty<Metal> METAL = EnumProperty.create("metal", Metal.class);
    public static final EnumProperty<Cast> CAST = EnumProperty.create("cast", Cast.class);

    /** O estado inicial e a luz de cada combinação, lidos do JSON. */
    public static final class Looks {
        private final Metal defaultMetal;
        private final Cast defaultCast;
        private final Map<String, Integer> light = new HashMap<>();

        public Looks(JsonObject definition) {
            JsonObject start = definition.getAsJsonObject("state_default");
            defaultMetal = Metal.valueOf(start.get("metal").getAsString().toUpperCase(Locale.ROOT));
            defaultCast = Cast.valueOf(start.get("cast").getAsString().toUpperCase(Locale.ROOT));
            definition.getAsJsonObject("state_light").entrySet()
                    .forEach(e -> light.put(e.getKey(), e.getValue().getAsInt()));
        }

        public int light(BlockState state) {
            String key = state.getValue(METAL).getSerializedName() + "_" + state.getValue(CAST).getSerializedName();
            return light.getOrDefault(key, 0);
        }
    }

    public IngotMoldBlock(Properties properties, PieceShapes shapes, boolean collision, Set<PieceParts.Mount> faces,
            Looks looks) {
        super(properties, shapes, collision, faces);
        registerDefaultState(defaultBlockState().setValue(METAL, looks.defaultMetal).setValue(CAST, looks.defaultCast));
    }

    @Override
    protected void createBlockStateDefinition(StateDefinition.Builder<Block, BlockState> builder) {
        super.createBlockStateDefinition(builder);
        builder.add(METAL, CAST);
    }
}
