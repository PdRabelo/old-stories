package com.oldstories.registry;

import java.io.InputStream;
import java.io.InputStreamReader;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.EnumMap;
import java.util.EnumSet;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.Set;

import com.google.gson.Gson;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.oldstories.OldStories;
import com.oldstories.block.AnimatedShapeBlock;
import com.oldstories.block.AnvilBlock;
import com.oldstories.block.AnvilSetup;
import com.oldstories.block.AssemblyBenchBlock;
import com.oldstories.block.BeamBlock;
import com.oldstories.block.PieceMotion;
import com.oldstories.block.ClimberBlock;
import com.oldstories.block.ConnectedBlock;
import com.oldstories.block.RowDisplayBlock;
import com.oldstories.block.EmitterShapeBlock;
import com.oldstories.block.ForgeHearthBlock;
import com.oldstories.block.CounterBlock;
import com.oldstories.block.HarvestNodeBlock;
import com.oldstories.block.HarvestPartBlock;
import com.oldstories.block.IngotMoldBlock;
import com.oldstories.block.LookShapeBlock;
import com.oldstories.block.PadBlock;
import com.oldstories.block.ParticleConnectedBlock;
import com.oldstories.block.PieceParts;
import com.oldstories.block.PieceShapes;
import com.oldstories.block.PillarBlock;
import com.oldstories.block.PlantBlock;
import com.oldstories.block.QuenchBarrelBlock;
import com.oldstories.block.ShapeBlock;
import com.oldstories.block.SpinMotion;
import com.oldstories.block.SpinShapeBlock;
import com.oldstories.block.Sag;
import com.oldstories.block.Sway;
import com.oldstories.block.SwayShapeBlock;
import com.oldstories.block.VeinRockBlock;
import com.oldstories.block.VerticalSlabBlock;
import com.oldstories.block.WaterPillarBlock;
import com.oldstories.block.WaterShapeBlock;
import com.oldstories.harvest.NodeShapes;

import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.item.BlockItem;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.PlaceOnWaterBlockItem;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.FenceBlock;
import net.minecraft.world.level.block.FenceGateBlock;
import net.minecraft.world.level.block.SlabBlock;
import net.minecraft.world.level.block.SoundType;
import net.minecraft.world.level.block.StairBlock;
import net.minecraft.world.level.block.TransparentBlock;
import net.minecraft.world.level.block.WallBlock;
import net.minecraft.world.level.block.state.BlockBehaviour;
import net.minecraft.world.level.block.state.properties.WoodType;
import net.minecraft.world.level.material.PushReaction;
import net.neoforged.neoforge.registries.DeferredBlock;
import net.neoforged.neoforge.registries.DeferredRegister;

/**
 * Blocos do mod. Nenhum bloco é fixo no código: a lista vem de {@code /oldstories_blocks.json},
 * escrito pela forja de blocos ({@code art/forge/block}, comando {@code python -m forge.block install}).
 * Cada linha tem id, tipo, som, luz e se é sólido; textura, modelo e blockstate já foram escritos
 * pela forja em assets/.
 *
 * Acrescentar um bloco = um arquivo Python em {@code art/forge/block/blocks/} + install. Nada aqui.
 */
public final class ModBlocks {
    private ModBlocks() {}

    /** Arquivo de definições, na raiz dos recursos do mod. */
    private static final String DEFINITIONS = "/oldstories_blocks.json";

    public static final DeferredRegister.Blocks BLOCKS = DeferredRegister.createBlocks(OldStories.MODID);

    /**
     * A parte invisível dos pontos de coleta grandes. É infraestrutura, não conteúdo: sem item, fora de
     * {@link #all()} e do JSON da forja.
     */
    public static final DeferredBlock<HarvestPartBlock> NODE_PART = BLOCKS.register("node_part",
            () -> new HarvestPartBlock(BlockBehaviour.Properties.of()
                    .sound(SoundType.AMETHYST)
                    .strength(1.5F, 6.0F)
                    .noOcclusion()
                    .dynamicShape()
                    .randomTicks()
                    .noLootTable()
                    .isSuffocating((state, level, pos) -> false)
                    .isViewBlocking((state, level, pos) -> false)
                    .pushReaction(PushReaction.BLOCK)));

    private static final List<DeferredBlock<? extends Block>> ALL = new ArrayList<>();
    /** Por id, para a família de formas achar o bloco base (que vem antes no arquivo). */
    private static final Map<String, DeferredBlock<? extends Block>> BY_ID = new HashMap<>();

    static {
        load();
    }

    /** Todos os blocos registrados, na ordem do arquivo. */
    public static List<DeferredBlock<? extends Block>> all() {
        return ALL;
    }

    private static void load() {
        try (InputStream in = ModBlocks.class.getResourceAsStream(DEFINITIONS)) {
            if (in == null) {
                OldStories.LOGGER.warn("{} não encontrado: nenhum bloco registrado", DEFINITIONS);
                return;
            }
            JsonObject root = new Gson().fromJson(new InputStreamReader(in, StandardCharsets.UTF_8), JsonObject.class);
            for (JsonElement element : root.getAsJsonArray("blocks")) {
                register(element.getAsJsonObject());
            }
            OldStories.LOGGER.info("{} blocos lidos de {}", ALL.size(), DEFINITIONS);
        } catch (Exception e) {
            OldStories.LOGGER.error("Falha lendo {}: {}", DEFINITIONS, e.toString());
        }
    }

    private static void register(JsonObject definition) {
        String id = definition.get("id").getAsString();
        String kind = definition.has("kind") ? definition.get("kind").getAsString() : "cube_all";
        if (kind.equals("node")) {
            registerNode(id, definition);
            return;
        }
        if (kind.equals("vein")) {
            registerVein(id, definition);
            return;
        }
        switch (kind) {
            case "shape", "pillar", "beam", "connected" -> {
                registerPiece(id, kind, definition);
                return;
            }
            case "slab", "stairs", "vertical_slab", "wall", "fence", "fence_gate" -> {
                registerFamily(id, kind, definition);
                return;
            }
            case "pad" -> {
                registerPad(id, definition);
                return;
            }
            case "climber" -> {
                registerClimber(id, definition);
                return;
            }
            case "ctm" -> {
                registerCtm(id, definition);
                return;
            }
            default -> {
            }
        }
        int light = definition.has("light") ? definition.get("light").getAsInt() : 0;
        boolean solid = !definition.has("solid") || definition.get("solid").getAsBoolean();
        boolean item = !definition.has("item") || definition.get("item").getAsBoolean();
        String sound = definition.has("sound") ? definition.get("sound").getAsString() : "stone";

        BlockBehaviour.Properties properties = BlockBehaviour.Properties.of()
                .sound(soundOf(sound))
                .strength(1.5F, 6.0F);
        if (light > 0) {
            properties = properties.lightLevel(state -> light);
        }
        if (!solid) {
            properties = properties.noCollission()
                    .noOcclusion()
                    .instabreak()
                    .offsetType(BlockBehaviour.OffsetType.XZ)
                    .pushReaction(PushReaction.DESTROY);
        }
        final BlockBehaviour.Properties frozen = properties;
        DeferredBlock<? extends Block> block = solid
                ? BLOCKS.register(id, () -> new Block(frozen))
                : BLOCKS.register(id, () -> new PlantBlock(frozen));
        add(id, block);
        if (item) {
            ModItems.ITEMS.register(id, () -> new BlockItem(block.get(), new Item.Properties()));
        }
    }

    /**
     * Ponto de coleta (FORJA_ITENS_V3 seção 6): formas por estágio e arranjo, luz por estágio, com ou sem
     * colisão. {@code dynamicShape}: a forma depende da posição (o arranjo é sorteado por ela), então o jogo
     * não pode guardar uma forma por estado.
     */
    private static void registerNode(String id, JsonObject definition) {
        int light = definition.has("light") ? definition.get("light").getAsInt() : 0;
        int[] lightStages = new int[4];
        java.util.Arrays.fill(lightStages, light);
        if (definition.has("light_stages")) {
            var arr = definition.getAsJsonArray("light_stages");
            for (int i = 0; i < arr.size() && i < 4; i++) {
                lightStages[i] = arr.get(i).getAsInt();
            }
            for (int i = arr.size(); i < 4; i++) {
                lightStages[i] = lightStages[arr.size() - 1];      // estágios não usados desenham o maduro
            }
        }
        boolean collision = definition.has("collision") && definition.get("collision").getAsBoolean();
        boolean item = !definition.has("item") || definition.get("item").getAsBoolean();
        String sound = definition.has("sound") ? definition.get("sound").getAsString() : "stone";
        String sparkle = definition.has("sparkle") ? definition.get("sparkle").getAsString() : null;
        ResourceLocation rain = definition.has("rain") ? ResourceLocation.parse(definition.get("rain").getAsString()) : null;
        NodeShapes shapes = new NodeShapes(definition);

        BlockBehaviour.Properties properties = BlockBehaviour.Properties.of()
                .sound(soundOf(sound))
                .strength(1.5F, 6.0F)
                .noOcclusion()
                .dynamicShape()
                .pushReaction(PushReaction.BLOCK)
                .lightLevel(state -> lightStages[state.getValue(HarvestNodeBlock.STAGE)]);
        if (!collision) {
            properties = properties.noCollission();
        }
        final BlockBehaviour.Properties frozen = properties;
        DeferredBlock<? extends Block> block = BLOCKS.register(id, () -> new HarvestNodeBlock(frozen, shapes, collision, sparkle, rain));
        add(id, block);
        if (item) {
            ModItems.ITEMS.register(id, () -> new BlockItem(block.get(), new Item.Properties()));
        }
    }

    /** Rocha com veio (decorativa): bloco cheio que acende ({@code lit}) quando um ponto de coleta nasce perto. */
    private static void registerVein(String id, JsonObject definition) {
        int lightLit = definition.has("light_lit") ? definition.get("light_lit").getAsInt() : 0;
        String sound = definition.has("sound") ? definition.get("sound").getAsString() : "stone";
        String sparkle = definition.has("sparkle") ? definition.get("sparkle").getAsString() : null;
        boolean item = !definition.has("item") || definition.get("item").getAsBoolean();
        BlockBehaviour.Properties properties = BlockBehaviour.Properties.of()
                .sound(soundOf(sound))
                .strength(1.5F, 6.0F)
                .lightLevel(state -> state.getValue(VeinRockBlock.LIT) ? lightLit : 0);
        DeferredBlock<? extends Block> block = BLOCKS.register(id, () -> new VeinRockBlock(properties, sparkle));
        add(id, block);
        if (item) {
            ModItems.ITEMS.register(id, () -> new BlockItem(block.get(), new Item.Properties()));
        }
    }

    private static void add(String id, DeferredBlock<? extends Block> block) {
        ALL.add(block);
        BY_ID.put(id, block);
    }

    private static void item(String id, JsonObject definition, DeferredBlock<? extends Block> block) {
        boolean item = !definition.has("item") || definition.get("item").getAsBoolean();
        if (item) {
            ModItems.ITEMS.register(id, () -> new BlockItem(block.get(), new Item.Properties()));
        }
    }

    private static BlockBehaviour.Properties base(JsonObject definition) {
        int light = definition.has("light") ? definition.get("light").getAsInt() : 0;
        String sound = definition.has("sound") ? definition.get("sound").getAsString() : "stone";
        BlockBehaviour.Properties properties = BlockBehaviour.Properties.of().sound(soundOf(sound)).strength(1.5F, 6.0F);
        return light > 0 ? properties.lightLevel(state -> light) : properties;
    }

    /**
     * Peças 3D da forja (FORJA_ITENS_V3 5.7): shape (solta no chão/parede/teto), pillar e beam (emendam em linha),
     * connected (móvel e parapeito, com assento opcional). Formas por chave em {@code shapes}; modelo e luz da
     * forja. Não ocluem (são menores que o bloco).
     */
    private static void registerPiece(String id, String kind, JsonObject definition) {
        PieceShapes shapes = new PieceShapes(definition);
        boolean collision = !definition.has("collision") || definition.get("collision").getAsBoolean();
        BlockBehaviour.Properties properties = base(definition).noOcclusion().dynamicShape().pushReaction(PushReaction.BLOCK);
        if (!collision) {
            properties = properties.noCollission();
        }
        final BlockBehaviour.Properties frozen = properties;
        DeferredBlock<? extends Block> block = switch (kind) {
            case "shape" -> {
                Set<PieceParts.Mount> faces = EnumSet.noneOf(PieceParts.Mount.class);
                if (definition.has("faces")) {
                    for (JsonElement f : definition.getAsJsonArray("faces")) {
                        faces.add(PieceParts.Mount.of(f.getAsString()));
                    }
                }
                boolean seat = definition.has("seat") && definition.get("seat").getAsBoolean();
                double seatHeight = definition.has("seat_height") ? definition.get("seat_height").getAsDouble() : 0.45;
                if (definition.has("motion") && SpinMotion.isSpin(definition.getAsJsonObject("motion"))) {
                    SpinMotion spin = SpinMotion.read(definition.getAsJsonObject("motion"));      // o rebolo
                    yield BLOCKS.register(id, () -> new SpinShapeBlock(frozen, shapes, collision, faces, spin));
                }
                if (definition.has("motion")) {                      // partes móveis (o fole)
                    PieceMotion motion = PieceMotion.read(definition.getAsJsonObject("motion"));
                    yield BLOCKS.register(id,
                            () -> new AnimatedShapeBlock(frozen, shapes, collision, faces, seat, seatHeight, motion));
                }
                if (definition.has("bench")) {                       // a bancada de montagem, que segura as partes
                    var slots = AssemblyBenchBlock.read(definition.getAsJsonObject("bench"));
                    yield BLOCKS.register(id, () -> new AssemblyBenchBlock(frozen, shapes, collision, faces, slots));
                }
                if (definition.has("anvil")) {                       // a bigorna, que segura a peça
                    AnvilSetup setup = AnvilSetup.read(definition.getAsJsonObject("anvil"));
                    yield BLOCKS.register(id, () -> new AnvilBlock(frozen, shapes, collision, faces, setup));
                }
                if (definition.has("states") && definition.getAsJsonObject("states").has("cast")) {  // a lingoteira
                    var looks = new IngotMoldBlock.Looks(definition);
                    yield BLOCKS.register(id,
                            () -> new IngotMoldBlock(frozen.lightLevel(looks::light), shapes, collision, faces, looks));
                }
                if (definition.has("states")) {                      // o barril de têmpera: o meio
                    var start = QuenchBarrelBlock.Medium.of(
                            definition.getAsJsonObject("state_default").get("medium").getAsString());
                    yield BLOCKS.register(id, () -> new QuenchBarrelBlock(frozen, shapes, collision, faces, start));
                }
                int looks = definition.has("looks") ? definition.get("looks").getAsInt() : 1;
                if (definition.has("sway")) {                        // pendurada que balança com o vento
                    Sway sway = Sway.read(definition.getAsJsonObject("sway"));
                    Sag sag = definition.has("sag") ? Sag.read(definition.getAsJsonObject("sag")) : null;   // o varal
                    yield BLOCKS.register(id,
                            () -> new SwayShapeBlock(frozen, shapes, collision, faces, looks, sway, sag));
                }
                if (definition.has("particles")) {                   // solta fumaça, bruma, vaga-lume
                    yield BLOCKS.register(id, () -> new EmitterShapeBlock(frozen, shapes, collision, faces, looks, definition));
                }
                if (definition.has("waterlog") && definition.get("waterlog").getAsBoolean()) {      // vive no fundo do rio
                    yield BLOCKS.register(id, () -> new WaterShapeBlock(frozen, shapes, collision, faces, looks));
                }
                if (definition.has("looks")) {                       // vários desenhos à escolha
                    yield BLOCKS.register(id, () -> new LookShapeBlock(frozen, shapes, collision, faces, looks));
                }
                yield BLOCKS.register(id, () -> new ShapeBlock(frozen, shapes, collision, faces, seat, seatHeight));
            }
            case "pillar" -> {
                boolean water = definition.has("waterlog") && definition.get("waterlog").getAsBoolean();   // junco, raiz
                if (definition.has("light_parts")) {                 // luz só em algumas partes (a ponta da cortina)
                    JsonObject lights = definition.getAsJsonObject("light_parts");
                    Map<PieceParts.Pillar, Integer> byPart = new EnumMap<>(PieceParts.Pillar.class);
                    for (PieceParts.Pillar p : PieceParts.Pillar.values()) {
                        byPart.put(p, lights.has(p.getSerializedName()) ? lights.get(p.getSerializedName()).getAsInt() : 0);
                    }
                    BlockBehaviour.Properties lit = frozen.lightLevel(state -> byPart.get(state.getValue(PillarBlock.PART)));
                    yield BLOCKS.register(id, () -> pillar(lit, shapes, collision, water));
                }
                yield BLOCKS.register(id, () -> pillar(frozen, shapes, collision, water));
            }
            case "beam" -> BLOCKS.register(id, () -> new BeamBlock(frozen, shapes, collision));
            default -> {
                boolean seat = definition.has("seat") && definition.get("seat").getAsBoolean();
                double seatHeight = definition.has("seat_height") ? definition.get("seat_height").getAsDouble() : 0.45;
                if (definition.has("corner") && definition.get("corner").getAsBoolean()) {
                    yield BLOCKS.register(id, () -> new CounterBlock(frozen, shapes, collision));
                }
                if (definition.has("row_layout")) {
                    boolean centered = definition.get("row_layout").getAsString().equals("center");
                    yield BLOCKS.register(id, () -> new RowDisplayBlock(frozen, shapes, collision, centered));
                }
                if (definition.has("states")) {                      // o braseiro de forja: calor e carvão
                    var looks = new ForgeHearthBlock.Looks(definition);
                    yield BLOCKS.register(id,
                            () -> new ForgeHearthBlock(frozen.lightLevel(looks::light), shapes, collision, looks));
                }
                if (definition.has("particles")) {
                    var emitters = ParticleConnectedBlock.emitters(definition.getAsJsonArray("particles"));
                    yield BLOCKS.register(id,
                            () -> new ParticleConnectedBlock(frozen, shapes, collision, seat, seatHeight, emitters));
                }
                yield BLOCKS.register(id, () -> new ConnectedBlock(frozen, shapes, collision, seat, seatHeight));
            }
        };
        add(id, block);
        if (definition.has("on_water") && definition.get("on_water").getAsBoolean()) {       // o nenúfar com flor
            ModItems.ITEMS.register(id, () -> new PlaceOnWaterBlockItem(block.get(), new Item.Properties()));
            return;
        }
        item(id, definition, block);
    }

    private static PillarBlock pillar(BlockBehaviour.Properties properties, PieceShapes shapes, boolean collision,
            boolean water) {
        return water ? new WaterPillarBlock(properties, shapes, collision) : new PillarBlock(properties, shapes, collision);
    }

    /**
     * Família de formas de um material (FORJA_ITENS_V3 5.7.2): as classes vanilla com as propriedades copiadas do
     * bloco {@code base} (registrado antes, no mesmo arquivo). Muro, cerca e portão conectam pelas tags do jogo
     * (walls, fences, wooden_fences, fence_gates), escritas pela forja.
     */
    private static void registerFamily(String id, String kind, JsonObject definition) {
        String baseId = definition.has("base") ? definition.get("base").getAsString() : "";
        DeferredBlock<? extends Block> baseBlock = BY_ID.get(baseId);
        if (baseBlock == null) {
            OldStories.LOGGER.error("Família {}: bloco base {} não registrado antes; pulado", id, baseId);
            return;
        }
        DeferredBlock<? extends Block> block = switch (kind) {
            case "slab" -> BLOCKS.register(id, () -> new SlabBlock(BlockBehaviour.Properties.ofFullCopy(baseBlock.get())));
            case "stairs" -> BLOCKS.register(id, () -> new StairBlock(baseBlock.get().defaultBlockState(),
                    BlockBehaviour.Properties.ofFullCopy(baseBlock.get())));
            case "vertical_slab" -> BLOCKS.register(id,
                    () -> new VerticalSlabBlock(BlockBehaviour.Properties.ofFullCopy(baseBlock.get())));
            case "wall" -> BLOCKS.register(id,
                    () -> new WallBlock(BlockBehaviour.Properties.ofFullCopy(baseBlock.get()).forceSolidOn()));
            case "fence" -> BLOCKS.register(id, () -> new FenceBlock(BlockBehaviour.Properties.ofFullCopy(baseBlock.get())));
            default -> BLOCKS.register(id, () -> new FenceGateBlock(WoodType.OAK,
                    BlockBehaviour.Properties.ofFullCopy(baseBlock.get()).forceSolidOn()));
        };
        add(id, block);
        item(id, definition, block);
    }

    /** Folha fina que emenda (o nenúfar gigante): pisa-se nela, e a nervura acende ({@code light_vein}). */
    private static void registerPad(String id, JsonObject definition) {
        PieceShapes shapes = new PieceShapes(definition);
        int leaf = definition.has("light") ? definition.get("light").getAsInt() : 0;
        int vein = definition.has("light_vein") ? definition.get("light_vein").getAsInt() : leaf;
        BlockBehaviour.Properties properties = base(definition).noOcclusion().pushReaction(PushReaction.BLOCK)
                .lightLevel(state -> state.getValue(PadBlock.VEIN) == PadBlock.Vein.NONE ? leaf : vein);
        DeferredBlock<? extends Block> block = BLOCKS.register(id, () -> new PadBlock(properties, shapes));
        add(id, block);
        ModItems.ITEMS.register(id, () -> new PlaceOnWaterBlockItem(block.get(), new Item.Properties()));
    }

    /** Trepadeira (FORJA_ITENS_V3 5.7.2): o VineBlock vanilla sem crescer e sem colisão. */
    private static void registerClimber(String id, JsonObject definition) {
        BlockBehaviour.Properties properties = base(definition).noCollission().noOcclusion().strength(0.2F)
                .pushReaction(PushReaction.DESTROY);
        DeferredBlock<? extends Block> block = BLOCKS.register(id, () -> new ClimberBlock(properties));
        add(id, block);
        item(id, definition, block);
    }

    /**
     * Textura conectada / padrão multibloco (FORJA_ITENS_V3 5.7.2): o desenho é todo do modelo do cliente
     * ({@code oldstories:ctm}, ver {@code client/render/CtmModel}). {@code glass}: o TransparentBlock vanilla (não
     * desenha a face entre dois vidros iguais, deixa a luz passar e não sufoca).
     */
    private static void registerCtm(String id, JsonObject definition) {
        boolean glass = definition.has("glass") && definition.get("glass").getAsBoolean();
        BlockBehaviour.Properties properties = base(definition);
        if (glass) {
            properties = properties.noOcclusion()
                    .isValidSpawn((state, level, pos, type) -> false)
                    .isRedstoneConductor((state, level, pos) -> false)
                    .isSuffocating((state, level, pos) -> false)
                    .isViewBlocking((state, level, pos) -> false);
        }
        final BlockBehaviour.Properties frozen = properties;
        DeferredBlock<? extends Block> block = glass
                ? BLOCKS.register(id, () -> new TransparentBlock(frozen))
                : BLOCKS.register(id, () -> new Block(frozen));
        add(id, block);
        item(id, definition, block);
    }

    private static SoundType soundOf(String name) {
        return switch (name) {
            case "wood" -> SoundType.WOOD;
            case "grass" -> SoundType.GRASS;
            case "sand" -> SoundType.SAND;
            case "gravel" -> SoundType.GRAVEL;
            case "metal" -> SoundType.METAL;
            case "glass" -> SoundType.GLASS;
            case "crystal" -> SoundType.AMETHYST;
            case "wool" -> SoundType.WOOL;
            case "mud" -> SoundType.MUD;
            case "slime" -> SoundType.SLIME_BLOCK;
            default -> SoundType.STONE;
        };
    }
}
