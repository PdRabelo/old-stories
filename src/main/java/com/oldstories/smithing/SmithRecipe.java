package com.oldstories.smithing;

import java.util.List;
import java.util.Map;

import com.mojang.serialization.Codec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import com.oldstories.data.DataDefinitions;

import net.minecraft.resources.ResourceLocation;

/**
 * Uma receita da ferraria, lida de {@code data/<namespace>/oldstories/smith_recipe/<id>.json}
 * (docs/OFICIOS_FERRARIA.md 8.2, 8.6 e 12).
 *
 * <pre>
 * {"family": "blade", "profession_level": 1, "known": true, "quench_tier": 1,
 *  "results": {"oldstories:iron": "oldstories:short_sword"},
 *  "materials": [{"ingredient": "minecraft:leather", "count": 1}, {"ingredient": "#minecraft:planks", "count": 1}],
 *  "milestones": [25, 55, 85],
 *  "passes": [{"strikes": 6, "edge": 0.0}, {"strikes": 7, "edge": 0.4}],
 *  "rhythm": {"lead_ticks": 16, "ring_ticks": 18, "gap_ticks": 14},
 *  "windows_ms": {"perfect": 70, "good": 140, "bad": 240}, "dex_window": 0.02,
 *  "form": {"perfect": 5.0, "good": 3.5, "bad": 1.0},
 *  "tension": {"bad": 3, "miss": 5, "wrong": 6, "cold": 4},
 *  "xp": {"forge": 20, "quench": 10, "sharpen": 10, "assemble": 15}}
 * </pre>
 *
 * <ul>
 * <li>O nome vem da chave de idioma {@code oldstories.smith_recipe.<id>} (nada de texto no JSON).
 * <li>{@code family}: a família de forma da peça em obra (revisão O5b, seção 19): {@code blade} (lâmina),
 * {@code head} (cabeça de machado, martelo, maça), {@code plate} (placa de armadura). A família dá o nome e os modelos
 * da peça em obra; uma arma nova reaproveita a família, sem arte nova de peça.
 * <li>{@code quench_tier}: o degrau do meio de têmpera que a receita pede (1 água, 2 óleo, 3 salmoura); vale o
 * maior entre o da receita e o do metal.
 * <li>{@code results}: o que sai na bancada para cada metal (a receita só aceita os metais que lista).
 * {@code materials}: o que entra com a peça na bancada, sempre <b>material comum</b> (couro, madeira, lingote), nunca
 * peça própria de uma arma: {@code ingredient} é um id de item ou uma tag ({@code #...}); até {@link #MAX_MATERIALS}.
 * <li>{@code milestones}: a forma em que o modelo da peça troca (alongada, lâmina bruta, lâmina).
 * <li>{@code passes}: cada passada na bigorna, em ordem (depois da última, repete a última): quantos golpes e a chance
 * de cada um ser de borda (botão direito) em vez de plano (esquerdo).
 * <li>{@code rhythm}: o anel começa a fechar {@code lead_ticks} depois do clique, leva {@code ring_ticks} para
 * encostar no ponto, e um ponto novo nasce a cada {@code gap_ticks}. {@code windows_ms}: o quanto a batida pode errar
 * o encontro para ser perfeita, boa ou ruim; cada ponto de DES alarga {@code dex_window} (2%).
 * <li>{@code form} e {@code tension}: quanto cada nota sobe a forma e a tensão; {@code cold}: tensão de golpe com a
 * peça abaixo da janela. {@code xp}: XP de ferraria por etapa concluída.
 * </ul>
 */
public record SmithRecipe(String family, int professionLevel, boolean known, int quenchTier,
                          Map<ResourceLocation, ResourceLocation> results, List<Material> materials,
                          List<Integer> milestones, List<Pass> passes, Rhythm rhythm,
                          Windows windows, float dexWindow, Gains form, Tension tension, Map<String, Integer> xp) {

    /** Quantas casas de material a bancada tem (a primeira casa é a da peça). */
    public static final int MAX_MATERIALS = 2;

    /** Um material da bancada: um item ou uma tag ({@code #namespace:caminho}) e quantos. */
    public record Material(String ingredient, int count) {
        static final Codec<Material> CODEC = RecordCodecBuilder.create(i -> i.group(
                Codec.STRING.fieldOf("ingredient").forGetter(Material::ingredient),
                Codec.intRange(1, 64).optionalFieldOf("count", 1).forGetter(Material::count)
        ).apply(i, Material::new));

        public boolean isTag() {
            return ingredient.startsWith("#");
        }

        public boolean matches(net.minecraft.world.item.ItemStack stack) {
            if (stack.isEmpty()) {
                return false;
            }
            if (isTag()) {
                ResourceLocation id = ResourceLocation.tryParse(ingredient.substring(1));
                return id != null && stack.is(net.minecraft.tags.TagKey.create(
                        net.minecraft.core.registries.Registries.ITEM, id));
            }
            ResourceLocation id = ResourceLocation.tryParse(ingredient);
            return id != null && net.minecraft.core.registries.BuiltInRegistries.ITEM.getKey(stack.getItem()).equals(id);
        }

        /** O nome para os avisos: o item, ou o primeiro item da tag. */
        public net.minecraft.network.chat.Component display() {
            ResourceLocation id = ResourceLocation.tryParse(isTag() ? ingredient.substring(1) : ingredient);
            if (id == null) {
                return net.minecraft.network.chat.Component.literal(ingredient);
            }
            if (!isTag()) {
                return net.minecraft.core.registries.BuiltInRegistries.ITEM.get(id).getDescription();
            }
            var tag = net.minecraft.tags.TagKey.create(net.minecraft.core.registries.Registries.ITEM, id);
            for (var holder : net.minecraft.core.registries.BuiltInRegistries.ITEM.getTagOrEmpty(tag)) {
                return holder.value().getDescription();
            }
            return net.minecraft.network.chat.Component.literal(ingredient);
        }
    }

    public record Pass(int strikes, float edge) {
        static final Codec<Pass> CODEC = RecordCodecBuilder.create(i -> i.group(
                Codec.intRange(1, 30).fieldOf("strikes").forGetter(Pass::strikes),
                Codec.floatRange(0F, 1F).optionalFieldOf("edge", 0F).forGetter(Pass::edge)
        ).apply(i, Pass::new));
    }

    public record Rhythm(int leadTicks, int ringTicks, int gapTicks) {
        static final Rhythm DEFAULT = new Rhythm(16, 18, 14);
        static final Codec<Rhythm> CODEC = RecordCodecBuilder.create(i -> i.group(
                Codec.intRange(0, 200).optionalFieldOf("lead_ticks", 16).forGetter(Rhythm::leadTicks),
                Codec.intRange(4, 200).optionalFieldOf("ring_ticks", 18).forGetter(Rhythm::ringTicks),
                Codec.intRange(2, 200).optionalFieldOf("gap_ticks", 14).forGetter(Rhythm::gapTicks)
        ).apply(i, Rhythm::new));
    }

    public record Windows(int perfect, int good, int bad) {
        static final Windows DEFAULT = new Windows(70, 140, 240);
        static final Codec<Windows> CODEC = RecordCodecBuilder.create(i -> i.group(
                Codec.intRange(1, 2000).optionalFieldOf("perfect", 70).forGetter(Windows::perfect),
                Codec.intRange(1, 2000).optionalFieldOf("good", 140).forGetter(Windows::good),
                Codec.intRange(1, 2000).optionalFieldOf("bad", 240).forGetter(Windows::bad)
        ).apply(i, Windows::new));
    }

    public record Gains(float perfect, float good, float bad) {
        static final Gains DEFAULT = new Gains(5F, 3.5F, 1F);
        static final Codec<Gains> CODEC = RecordCodecBuilder.create(i -> i.group(
                Codec.FLOAT.optionalFieldOf("perfect", 5F).forGetter(Gains::perfect),
                Codec.FLOAT.optionalFieldOf("good", 3.5F).forGetter(Gains::good),
                Codec.FLOAT.optionalFieldOf("bad", 1F).forGetter(Gains::bad)
        ).apply(i, Gains::new));
    }

    public record Tension(float bad, float miss, float wrong, float cold) {
        static final Tension DEFAULT = new Tension(3F, 5F, 6F, 4F);
        static final Codec<Tension> CODEC = RecordCodecBuilder.create(i -> i.group(
                Codec.FLOAT.optionalFieldOf("bad", 3F).forGetter(Tension::bad),
                Codec.FLOAT.optionalFieldOf("miss", 5F).forGetter(Tension::miss),
                Codec.FLOAT.optionalFieldOf("wrong", 6F).forGetter(Tension::wrong),
                Codec.FLOAT.optionalFieldOf("cold", 4F).forGetter(Tension::cold)
        ).apply(i, Tension::new));
    }

    public static final Codec<SmithRecipe> CODEC = RecordCodecBuilder.create(i -> i.group(
            Codec.STRING.optionalFieldOf("family", "blade").forGetter(SmithRecipe::family),
            Codec.intRange(1, 1000).optionalFieldOf("profession_level", 1).forGetter(SmithRecipe::professionLevel),
            Codec.BOOL.optionalFieldOf("known", true).forGetter(SmithRecipe::known),
            Codec.intRange(1, 10).optionalFieldOf("quench_tier", 1).forGetter(SmithRecipe::quenchTier),
            Codec.unboundedMap(ResourceLocation.CODEC, ResourceLocation.CODEC).fieldOf("results")
                    .forGetter(SmithRecipe::results),
            Material.CODEC.listOf().optionalFieldOf("materials", List.of()).forGetter(SmithRecipe::materials),
            Codec.INT.listOf().optionalFieldOf("milestones", List.of(25, 55, 85)).forGetter(SmithRecipe::milestones),
            Pass.CODEC.listOf().fieldOf("passes").forGetter(SmithRecipe::passes),
            Rhythm.CODEC.optionalFieldOf("rhythm", Rhythm.DEFAULT).forGetter(SmithRecipe::rhythm),
            Windows.CODEC.optionalFieldOf("windows_ms", Windows.DEFAULT).forGetter(SmithRecipe::windows),
            Codec.floatRange(0F, 1F).optionalFieldOf("dex_window", 0.02F).forGetter(SmithRecipe::dexWindow),
            Gains.CODEC.optionalFieldOf("form", Gains.DEFAULT).forGetter(SmithRecipe::form),
            Tension.CODEC.optionalFieldOf("tension", Tension.DEFAULT).forGetter(SmithRecipe::tension),
            Codec.unboundedMap(Codec.STRING, Codec.INT).optionalFieldOf("xp", Map.of()).forGetter(SmithRecipe::xp)
    ).apply(i, SmithRecipe::new));

    public static final DataDefinitions<SmithRecipe> RECIPES =
            new DataDefinitions<>("oldstories/smith_recipe", CODEC, "receita de ferraria");

    public static SmithRecipe get(ResourceLocation id) {
        return RECIPES.get(id);
    }

    /** O nome da receita pela chave de idioma: {@code oldstories.smith_recipe.<caminho do id>}. */
    public static net.minecraft.network.chat.Component nameOf(ResourceLocation id) {
        return net.minecraft.network.chat.Component.translatable("oldstories.smith_recipe." + id.getPath());
    }

    /** A passada de número {@code index} (a partir de 0); depois da última, repete a última. */
    public Pass pass(int index) {
        return passes.get(Math.min(index, passes.size() - 1));
    }

    /** O modelo da peça (0 a 3) para a forma {@code form}. */
    public int stageFor(float form) {
        int stage = 0;
        for (int milestone : milestones) {
            if (form >= milestone) {
                stage++;
            }
        }
        return Math.min(3, stage);
    }

    public int xpFor(String step) {
        return xp.getOrDefault(step, 0);
    }
}
