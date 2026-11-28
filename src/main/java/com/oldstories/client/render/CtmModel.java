package com.oldstories.client.render;

import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.function.Function;

import org.jetbrains.annotations.Nullable;
import org.joml.Vector3f;

import com.google.gson.JsonArray;
import com.google.gson.JsonDeserializationContext;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.google.gson.JsonParseException;
import com.oldstories.OldStories;

import net.minecraft.client.renderer.RenderType;
import net.minecraft.client.renderer.block.model.BakedQuad;
import net.minecraft.client.renderer.block.model.BlockElement;
import net.minecraft.client.renderer.block.model.BlockElementFace;
import net.minecraft.client.renderer.block.model.BlockFaceUV;
import net.minecraft.client.renderer.block.model.BlockModel;
import net.minecraft.client.renderer.block.model.ItemOverrides;
import net.minecraft.client.renderer.block.model.ItemTransforms;
import net.minecraft.client.renderer.texture.TextureAtlasSprite;
import net.minecraft.client.resources.model.BakedModel;
import net.minecraft.client.resources.model.Material;
import net.minecraft.client.resources.model.ModelBaker;
import net.minecraft.client.resources.model.ModelState;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.util.GsonHelper;
import net.minecraft.util.RandomSource;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.BlockAndTintGetter;
import net.minecraft.world.level.block.state.BlockState;
import net.neoforged.neoforge.client.ChunkRenderTypeSet;
import net.neoforged.neoforge.client.RenderTypeGroup;
import net.neoforged.neoforge.client.event.ModelEvent;
import net.neoforged.neoforge.client.model.IDynamicBakedModel;
import net.neoforged.neoforge.client.model.data.ModelData;
import net.neoforged.neoforge.client.model.data.ModelProperty;
import net.neoforged.neoforge.client.model.geometry.IGeometryBakingContext;
import net.neoforged.neoforge.client.model.geometry.IGeometryLoader;
import net.neoforged.neoforge.client.model.geometry.IUnbakedGeometry;

/**
 * Textura conectada e padrão multibloco sem depender de outro mod (FORJA_ITENS_V3 5.7.2, {@code ctm}): o carregador
 * de modelo {@code oldstories:ctm}. A forja ({@code art/forge/block/ctm.py}) escreve o modelo:
 *
 * <pre>
 * {"parent": "minecraft:block/block", "loader": "oldstories:ctm", "render_type": "minecraft:cutout",
 *  "textures": {"particle": ..., "pattern": ..., "c_single": ..., ...},
 *  "layers": [{"type": "pattern", "texture": "#pattern", "size": [2, 2]},
 *             {"type": "connect", "textures": ["#c_single", "#c_horizontal", "#c_vertical", "#c_inner", "#c_center"]}]}
 * </pre>
 *
 * <p>As camadas são desenhadas em ordem, uma por cima da outra (a mesma posição, como a sobreposição da grama).
 * {@code pattern}: a face usa o pedaço (coluna, linha) = (p·r mod N, -p·u mod M) de uma folha 16N x 16M; com
 * {@code "isolated"}, a face sem nenhum vizinho igual nos 4 lados usa esse desenho inteiro no lugar do pedaço.
 * {@code connect}: a face é dividida em 4 quadrantes de 8x8; cada um olha o vizinho do lado, o de cima ou de baixo
 * e a diagonal no plano da face e usa o quadrante correspondente de um dos 5 desenhos (método "compacto" do CTM:
 * single, horizontal, vertical, inner, center). "Vizinho" = o mesmo bloco.
 *
 * <p>Eixos de cada face, vista de fora (r = direita, u = cima), os mesmos da UV padrão do jogo
 * ({@code BlockElement.uvsByFace}): north r=-X; south r=+X; west r=+Z; east r=-Z (u=+Y nas quatro);
 * up r=+X u=-Z; down r=+X u=+Z. A mesma conta está em {@code ctm.py} (prévia e teste de orientação).
 *
 * <p>{@code composed} (o que a forja escreve quando há padrão E borda): uma folha 80 x 16P, 5 colunas (single,
 * horizontal, vertical, inner, center) x P linhas (os pedaços do padrão, linha j·N + i, e por último o desenho
 * isolado, se {@code "isolated": true}), cada célula já com a borda composta por cima do pedaço. Cada quadrante
 * vira UM quad: as duas camadas coplanares (padrão 16x16 + borda 4 x 8x8) piscavam (z-fighting na parede e na
 * mão; no translúcido, a ordem mudava com a câmera).
 *
 * <p>{@link #getModelData} (chamado pelo {@code SectionCompiler} para todo bloco) lê os vizinhos;
 * {@code getQuads} escolhe os quads já assados. Sem dados (item, mão), cada face é um bloco sozinho.
 */
public final class CtmModel {
    private CtmModel() {}

    public static final ResourceLocation LOADER = ResourceLocation.fromNamespaceAndPath(OldStories.MODID, "ctm");

    /** Por face (3 ints por {@code Direction.get3DDataValue}): máscara dos 8 vizinhos, p·r, p·u. */
    private static final ModelProperty<int[]> DATA = new ModelProperty<>();

    private static final int[][] R = new int[6][];
    private static final int[][] U = new int[6][];

    static {
        axes(Direction.DOWN, new int[]{1, 0, 0}, new int[]{0, 0, 1});
        axes(Direction.UP, new int[]{1, 0, 0}, new int[]{0, 0, -1});
        axes(Direction.NORTH, new int[]{-1, 0, 0}, new int[]{0, 1, 0});
        axes(Direction.SOUTH, new int[]{1, 0, 0}, new int[]{0, 1, 0});
        axes(Direction.WEST, new int[]{0, 0, 1}, new int[]{0, 1, 0});
        axes(Direction.EAST, new int[]{0, 0, -1}, new int[]{0, 1, 0});
    }

    private static void axes(Direction d, int[] r, int[] u) {
        R[d.get3DDataValue()] = r;
        U[d.get3DDataValue()] = u;
    }

    // bits da máscara de vizinhos: (a, b) = deslocamento em r e em u
    private static final int TL = 1, T = 2, TR = 4, L = 8, RT = 16, BL = 32, B = 64, BR = 128;
    private static final int[][] NEIGHBOURS = {{-1, 1, TL}, {0, 1, T}, {1, 1, TR}, {-1, 0, L}, {1, 0, RT},
            {-1, -1, BL}, {0, -1, B}, {1, -1, BR}};
    // ordem dos 5 desenhos no JSON
    private static final int SINGLE = 0, HORIZONTAL = 1, VERTICAL = 2, INNER = 3, CENTER = 4;

    public static void register(ModelEvent.RegisterGeometryLoaders event) {
        event.register(LOADER, Loader.INSTANCE);
    }

    private enum Kind { PATTERN, CONNECT, COMPOSED }

    private record Layer(Kind kind, List<String> textures, int n, int m) {}

    // ============================================================ leitura

    public static final class Loader implements IGeometryLoader<Geometry> {
        public static final Loader INSTANCE = new Loader();

        @Override
        public Geometry read(JsonObject json, JsonDeserializationContext context) throws JsonParseException {
            List<Layer> layers = new ArrayList<>();
            for (JsonElement e : GsonHelper.getAsJsonArray(json, "layers")) {
                JsonObject o = e.getAsJsonObject();
                String type = GsonHelper.getAsString(o, "type");
                if (type.equals("pattern")) {
                    JsonArray size = GsonHelper.getAsJsonArray(o, "size");
                    List<String> t = new ArrayList<>();
                    t.add(GsonHelper.getAsString(o, "texture"));
                    if (o.has("isolated")) {
                        t.add(GsonHelper.getAsString(o, "isolated"));     // desenho do bloco sem vizinho na face
                    }
                    layers.add(new Layer(Kind.PATTERN, t, Math.max(1, size.get(0).getAsInt()),
                            Math.max(1, size.get(1).getAsInt())));
                } else if (type.equals("composed")) {
                    JsonArray size = GsonHelper.getAsJsonArray(o, "size");
                    List<String> t = new ArrayList<>();
                    t.add(GsonHelper.getAsString(o, "texture"));
                    if (GsonHelper.getAsBoolean(o, "isolated", false)) {
                        t.add("isolated");                                // marcador: a última linha é o desenho isolado
                    }
                    layers.add(new Layer(Kind.COMPOSED, t, Math.max(1, size.get(0).getAsInt()),
                            Math.max(1, size.get(1).getAsInt())));
                } else if (type.equals("connect")) {
                    List<String> t = new ArrayList<>();
                    for (JsonElement x : GsonHelper.getAsJsonArray(o, "textures")) {
                        t.add(x.getAsString());
                    }
                    if (t.size() != 5) {
                        throw new JsonParseException("oldstories:ctm: connect precisa de 5 texturas, veio " + t.size());
                    }
                    layers.add(new Layer(Kind.CONNECT, t, 1, 1));
                } else {
                    throw new JsonParseException("oldstories:ctm: camada desconhecida '" + type + "'");
                }
            }
            if (layers.isEmpty()) {
                throw new JsonParseException("oldstories:ctm: nenhuma camada");
            }
            return new Geometry(layers);
        }
    }

    // ============================================================ assar

    public static final class Geometry implements IUnbakedGeometry<Geometry> {
        private final List<Layer> layers;

        Geometry(List<Layer> layers) {
            this.layers = layers;
        }

        @Override
        public BakedModel bake(IGeometryBakingContext context, ModelBaker baker, Function<Material, TextureAtlasSprite> spriteGetter,
                               ModelState modelState, ItemOverrides overrides) {
            TextureAtlasSprite particle = spriteGetter.apply(context.getMaterial("particle"));
            ResourceLocation hint = context.getRenderTypeHint();
            RenderTypeGroup group = hint != null ? context.getRenderType(hint) : RenderTypeGroup.EMPTY;
            List<BakedLayer> baked = new ArrayList<>();
            for (Layer layer : layers) {
                if (layer.kind() == Kind.PATTERN) {
                    TextureAtlasSprite s = spriteGetter.apply(context.getMaterial(strip(layer.textures().get(0))));
                    int n = layer.n(), m = layer.m();
                    boolean iso = layer.textures().size() > 1;
                    BakedQuad[][] quads = new BakedQuad[6][n * m + (iso ? 1 : 0)];
                    if (iso) {
                        TextureAtlasSprite si = spriteGetter.apply(context.getMaterial(strip(layer.textures().get(1))));
                        for (Direction d : Direction.values()) {
                            quads[d.get3DDataValue()][n * m] = quad(d, 0, 0, 16, 16, 0, 0, 16, 16, si, modelState);
                        }
                    }
                    for (Direction d : Direction.values()) {
                        for (int j = 0; j < m; j++) {
                            for (int i = 0; i < n; i++) {
                                quads[d.get3DDataValue()][j * n + i] = quad(d, 0, 0, 16, 16,
                                        16f * i / n, 16f * j / m, 16f * (i + 1) / n, 16f * (j + 1) / m, s, modelState);
                            }
                        }
                    }
                    baked.add(new BakedLayer(Kind.PATTERN, n, m, quads));
                } else if (layer.kind() == Kind.COMPOSED) {
                    TextureAtlasSprite s = spriteGetter.apply(context.getMaterial(strip(layer.textures().get(0))));
                    int n = layer.n(), m = layer.m();
                    int rows = n * m + (layer.textures().size() > 1 ? 1 : 0);
                    BakedQuad[][] quads = new BakedQuad[6][rows * 4 * 5];
                    for (Direction d : Direction.values()) {
                        for (int p = 0; p < rows; p++) {
                            for (int q = 0; q < 4; q++) {
                                float u0 = 8 * (q & 1), v0 = 8 * (q >> 1);
                                for (int t = 0; t < 5; t++) {
                                    // a UV da face vai de 0 a 16 na folha inteira (80 x 16·rows texels)
                                    float tu0 = (16 * t + u0) * 16f / 80f, tv0 = (16 * p + v0) * 16f / (16f * rows);
                                    quads[d.get3DDataValue()][(p * 4 + q) * 5 + t] = quad(d, u0, v0, u0 + 8, v0 + 8,
                                            tu0, tv0, tu0 + 8 * 16f / 80f, tv0 + 8 * 16f / (16f * rows), s, modelState);
                                }
                            }
                        }
                    }
                    baked.add(new BakedLayer(Kind.COMPOSED, n, m, quads));
                } else {
                    TextureAtlasSprite[] s = new TextureAtlasSprite[5];
                    for (int t = 0; t < 5; t++) {
                        s[t] = spriteGetter.apply(context.getMaterial(strip(layer.textures().get(t))));
                    }
                    BakedQuad[][] quads = new BakedQuad[6][4 * 5];
                    for (Direction d : Direction.values()) {
                        for (int q = 0; q < 4; q++) {
                            float u0 = 8 * (q & 1), v0 = 8 * (q >> 1);
                            for (int t = 0; t < 5; t++) {
                                quads[d.get3DDataValue()][q * 5 + t] = quad(d, u0, v0, u0 + 8, v0 + 8,
                                        u0, v0, u0 + 8, v0 + 8, s[t], modelState);
                            }
                        }
                    }
                    baked.add(new BakedLayer(Kind.CONNECT, 1, 1, quads));
                }
            }
            return new Baked(baked, particle, group, context.useAmbientOcclusion(), context.useBlockLight(),
                    context.isGui3d(), context.getTransforms(), overrides);
        }
    }

    private static String strip(String name) {
        return name.startsWith("#") ? name.substring(1) : name;
    }

    /**
     * Um quad plano na face {@code d}, cobrindo o retângulo (u0, v0)-(u1, v1) da face (em px, na UV padrão do jogo,
     * vista de fora) e amostrando o retângulo (tu0, tv0)-(tu1, tv1) da textura. A posição sai da inversa de
     * {@code BlockElement.uvsByFace}, então posição e UV padrão coincidem.
     */
    private static BakedQuad quad(Direction d, float u0, float v0, float u1, float v1,
                                  float tu0, float tv0, float tu1, float tv1, TextureAtlasSprite sprite, ModelState state) {
        Vector3f from, to;
        switch (d) {
            case DOWN -> { from = new Vector3f(u0, 0, 16 - v1); to = new Vector3f(u1, 0, 16 - v0); }
            case UP -> { from = new Vector3f(u0, 16, v0); to = new Vector3f(u1, 16, v1); }
            case NORTH -> { from = new Vector3f(16 - u1, 16 - v1, 0); to = new Vector3f(16 - u0, 16 - v0, 0); }
            case SOUTH -> { from = new Vector3f(u0, 16 - v1, 16); to = new Vector3f(u1, 16 - v0, 16); }
            case WEST -> { from = new Vector3f(0, 16 - v1, u0); to = new Vector3f(0, 16 - v0, u1); }
            default -> { from = new Vector3f(16, 16 - v1, 16 - u1); to = new Vector3f(16, 16 - v0, 16 - u0); }
        }
        BlockElementFace face = new BlockElementFace(d, -1, "", new BlockFaceUV(new float[]{tu0, tv0, tu1, tv1}, 0));
        BlockElement element = new BlockElement(from, to, Map.of(d, face), null, true);
        return BlockModel.bakeFace(element, face, sprite, d, state);
    }

    private record BakedLayer(Kind kind, int n, int m, BakedQuad[][] quads) {}

    // ============================================================ desenhar

    private static final class Baked implements IDynamicBakedModel {
        private final List<BakedLayer> layers;
        private final TextureAtlasSprite particle;
        private final RenderTypeGroup group;
        private final boolean ao, blockLight, gui3d;
        private final ItemTransforms transforms;
        private final ItemOverrides overrides;

        Baked(List<BakedLayer> layers, TextureAtlasSprite particle, RenderTypeGroup group, boolean ao, boolean blockLight,
              boolean gui3d, ItemTransforms transforms, ItemOverrides overrides) {
            this.layers = layers;
            this.particle = particle;
            this.group = group;
            this.ao = ao;
            this.blockLight = blockLight;
            this.gui3d = gui3d;
            this.transforms = transforms;
            this.overrides = overrides;
        }

        @Override
        public ModelData getModelData(BlockAndTintGetter level, BlockPos pos, BlockState state, ModelData modelData) {
            int[] data = new int[18];
            BlockPos.MutableBlockPos p = new BlockPos.MutableBlockPos();
            for (Direction d : Direction.values()) {
                int f = d.get3DDataValue();
                int[] r = R[f], u = U[f];
                int mask = 0;
                for (int[] nb : NEIGHBOURS) {
                    p.set(pos.getX() + nb[0] * r[0] + nb[1] * u[0], pos.getY() + nb[0] * r[1] + nb[1] * u[1],
                            pos.getZ() + nb[0] * r[2] + nb[1] * u[2]);
                    if (level.getBlockState(p).is(state.getBlock())) {
                        mask |= nb[2];
                    }
                }
                data[f * 3] = mask;
                data[f * 3 + 1] = pos.getX() * r[0] + pos.getY() * r[1] + pos.getZ() * r[2];
                data[f * 3 + 2] = pos.getX() * u[0] + pos.getY() * u[1] + pos.getZ() * u[2];
            }
            return modelData.derive().with(DATA, data).build();
        }

        @Override
        public List<BakedQuad> getQuads(@Nullable BlockState state, @Nullable Direction side, RandomSource rand,
                                        ModelData data, @Nullable RenderType renderType) {
            if (side == null) {
                return List.of();
            }
            int f = side.get3DDataValue();
            int[] d = data.get(DATA);
            int mask = d != null ? d[f * 3] : 0;
            int dr = d != null ? d[f * 3 + 1] : 0;
            int du = d != null ? d[f * 3 + 2] : 0;
            List<BakedQuad> out = new ArrayList<>(8);
            for (BakedLayer layer : layers) {
                if (layer.kind() == Kind.PATTERN) {
                    int pieces = layer.n() * layer.m();
                    if (layer.quads()[f].length > pieces && (mask & (L | RT | T | B)) == 0) {
                        out.add(layer.quads()[f][pieces]);          // sozinho no plano da face: desenho isolado
                        continue;
                    }
                    int i = Math.floorMod(dr, layer.n());
                    int j = Math.floorMod(-du, layer.m());
                    out.add(layer.quads()[f][j * layer.n() + i]);
                } else if (layer.kind() == Kind.COMPOSED) {
                    int pieces = layer.n() * layer.m();
                    int p;
                    if (layer.quads()[f].length > pieces * 20 && (mask & (L | RT | T | B)) == 0) {
                        p = pieces;                                  // sozinho no plano da face: desenho isolado
                    } else {
                        p = Math.floorMod(-du, layer.m()) * layer.n() + Math.floorMod(dr, layer.n());
                    }
                    for (int q = 0; q < 4; q++) {
                        out.add(layer.quads()[f][(p * 4 + q) * 5 + connectType(mask, q)]);
                    }
                } else {
                    for (int q = 0; q < 4; q++) {
                        out.add(layer.quads()[f][q * 5 + connectType(mask, q)]);
                    }
                }
            }
            return out;
        }

        /** O desenho (0..4, ordem do JSON) do quadrante q (bit 0 = direita, bit 1 = baixo) pela máscara. */
        private static int connectType(int mask, int q) {
            boolean right = (q & 1) == 1, bottom = (q >> 1) == 1;
            boolean a = (mask & (right ? RT : L)) != 0;
            boolean b = (mask & (bottom ? B : T)) != 0;
            boolean c = (mask & (right ? (bottom ? BR : TR) : (bottom ? BL : TL))) != 0;
            return a && b ? (c ? CENTER : INNER) : a ? HORIZONTAL : b ? VERTICAL : SINGLE;
        }

        @Override
        public ChunkRenderTypeSet getRenderTypes(BlockState state, RandomSource rand, ModelData data) {
            return group.isEmpty() ? IDynamicBakedModel.super.getRenderTypes(state, rand, data) : ChunkRenderTypeSet.of(group.block());
        }

        @Override
        public List<RenderType> getRenderTypes(ItemStack stack, boolean fabulous) {
            return group.isEmpty() ? IDynamicBakedModel.super.getRenderTypes(stack, fabulous)
                    : List.of(fabulous ? group.entityFabulous() : group.entity());
        }

        @Override
        public boolean useAmbientOcclusion() {
            return ao;
        }

        @Override
        public boolean isGui3d() {
            return gui3d;
        }

        @Override
        public boolean usesBlockLight() {
            return blockLight;
        }

        @Override
        public boolean isCustomRenderer() {
            return false;
        }

        @Override
        @SuppressWarnings("deprecation")
        public TextureAtlasSprite getParticleIcon() {
            return particle;
        }

        @Override
        public ItemOverrides getOverrides() {
            return overrides;
        }

        @Override
        @SuppressWarnings("deprecation")
        public ItemTransforms getTransforms() {
            return transforms;
        }
    }
}
