package com.oldstories.block;

import java.util.HashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;

import com.google.gson.JsonObject;

import net.minecraft.core.BlockPos;
import net.minecraft.util.RandomSource;
import net.minecraft.util.StringRepresentable;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.StateDefinition;
import net.minecraft.world.level.block.state.properties.EnumProperty;

/**
 * O braseiro de forja: peça que emenda com o fogo ({@code heat}) e o carvão ({@code coal}) no blockstate. Modelos,
 * luz, partículas e o estado de quem é posto no mundo vêm do {@code oldstories_blocks.json}, escrito pela forja de
 * blocos ({@code state_default}, {@code state_light}, {@code state_particles}; chave = "{heat}_{coal}").
 *
 * <p>Ainda é decorativo: o estado só muda por comando. A oficina (docs/OFICIOS_FERRARIA.md, etapa O4) é que vai
 * mandar nele, com a fileira inteira junto.
 */
public class ForgeHearthBlock extends ConnectedBlock {

    public enum Heat implements StringRepresentable {
        OFF, EMBER, HOT, WHITE;

        @Override
        public String getSerializedName() {
            return name().toLowerCase(Locale.ROOT);
        }
    }

    public enum Coal implements StringRepresentable {
        EMPTY, LOW, FULL;

        @Override
        public String getSerializedName() {
            return name().toLowerCase(Locale.ROOT);
        }
    }

    public static final EnumProperty<Heat> HEAT = EnumProperty.create("heat", Heat.class);
    public static final EnumProperty<Coal> COAL = EnumProperty.create("coal", Coal.class);

    /** A luz e as partículas de cada combinação, lidas do JSON. */
    public static final class Looks {
        private final Heat defaultHeat;
        private final Coal defaultCoal;
        private final Map<String, Integer> light = new HashMap<>();
        private final Map<String, List<ParticleConnectedBlock.Emitter>> particles = new HashMap<>();

        public Looks(JsonObject definition) {
            JsonObject start = definition.getAsJsonObject("state_default");
            defaultHeat = Heat.valueOf(start.get("heat").getAsString().toUpperCase(Locale.ROOT));
            defaultCoal = Coal.valueOf(start.get("coal").getAsString().toUpperCase(Locale.ROOT));
            definition.getAsJsonObject("state_light").entrySet()
                    .forEach(e -> light.put(e.getKey(), e.getValue().getAsInt()));
            definition.getAsJsonObject("state_particles").entrySet().forEach(
                    e -> particles.put(e.getKey(), ParticleConnectedBlock.emitters(e.getValue().getAsJsonArray())));
        }

        private static String key(BlockState state) {
            return state.getValue(HEAT).getSerializedName() + "_" + state.getValue(COAL).getSerializedName();
        }

        public int light(BlockState state) {
            return light.getOrDefault(key(state), 0);
        }
    }

    private final Looks looks;

    public ForgeHearthBlock(Properties properties, PieceShapes shapes, boolean collision, Looks looks) {
        super(properties, shapes, collision, false, 0.0);
        this.looks = looks;
        registerDefaultState(defaultBlockState().setValue(HEAT, looks.defaultHeat).setValue(COAL, looks.defaultCoal));
    }

    @Override
    protected void createBlockStateDefinition(StateDefinition.Builder<Block, BlockState> builder) {
        super.createBlockStateDefinition(builder);
        builder.add(HEAT, COAL);
    }

    @Override
    public void animateTick(BlockState state, Level level, BlockPos pos, RandomSource random) {
        ParticleConnectedBlock.emit(looks.particles.getOrDefault(Looks.key(state), List.of()), level, pos, random);
    }
}
