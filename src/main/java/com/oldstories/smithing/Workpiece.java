package com.oldstories.smithing;

import java.util.Locale;
import java.util.Optional;
import java.util.UUID;

import com.mojang.serialization.Codec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import com.oldstories.registry.ModDataComponents;

import net.minecraft.core.UUIDUtil;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.util.StringRepresentable;
import net.minecraft.world.item.ItemStack;

/**
 * A peça em obra (componente {@code oldstories:workpiece}, docs/OFICIOS_FERRARIA.md seção 7). Imutável: cada golpe
 * grava uma cópia nova no item.
 *
 * <ul>
 * <li>{@code form} 0 a 100: o quanto a receita já tomou forma. {@code tension} 0 a 100: o quanto o metal sofreu; em
 * 100 racha. {@code step}: fundida (em forja), forjada (forma pronta), temperada, amolada.
 * <li>{@code stage} (0 a 3) é o modelo do item, nos marcos da receita (barra, alongada, lâmina bruta, lâmina), e
 * {@code cracks} (0 a 2) as trincas que aparecem com a tensão: ficam gravados para o cliente não precisar da receita.
 * <li>{@code execution}: as notas de cada etapa, que a O6 transforma em qualidade.
 * </ul>
 */
public record Workpiece(ResourceLocation material, int purity, Optional<ResourceLocation> recipe, float form,
                        float tension, Step step, int passes, int stage, int cracks, Execution execution,
                        Optional<UUID> author, String authorName) {

    public enum Step implements StringRepresentable {
        CAST, FORGED, QUENCHED, SHARPENED;

        public static final Codec<Step> CODEC = StringRepresentable.fromEnum(Step::values);

        @Override
        public String getSerializedName() {
            return name().toLowerCase(Locale.ROOT);
        }
    }

    /**
     * As notas: média dos golpes (perfeito 1, bom 0,75, ruim 0,35, errou 0) e quantos foram, o meio e a nota da
     * têmpera, a nota da amolação (fração do tempo dentro da faixa).
     */
    public record Execution(float strikeScore, int strikes, String quenchMedium, float quenchScore,
                            float sharpenScore) {
        public static final Execution EMPTY = new Execution(0F, 0, "", 0F, 0F);
        public static final Codec<Execution> CODEC = RecordCodecBuilder.create(i -> i.group(
                Codec.FLOAT.optionalFieldOf("strike_score", 0F).forGetter(Execution::strikeScore),
                Codec.INT.optionalFieldOf("strikes", 0).forGetter(Execution::strikes),
                Codec.STRING.optionalFieldOf("quench_medium", "").forGetter(Execution::quenchMedium),
                Codec.FLOAT.optionalFieldOf("quench_score", 0F).forGetter(Execution::quenchScore),
                Codec.FLOAT.optionalFieldOf("sharpen_score", 0F).forGetter(Execution::sharpenScore)
        ).apply(i, Execution::new));

        public Execution withStrike(float score) {
            return new Execution((strikeScore * strikes + score) / (strikes + 1), strikes + 1, quenchMedium,
                    quenchScore, sharpenScore);
        }

        public Execution withQuench(String medium, float score) {
            return new Execution(strikeScore, strikes, medium, score, sharpenScore);
        }

        public Execution withSharpen(float score) {
            return new Execution(strikeScore, strikes, quenchMedium, quenchScore, score);
        }
    }

    public static final Codec<Workpiece> CODEC = RecordCodecBuilder.create(i -> i.group(
            ResourceLocation.CODEC.fieldOf("material").forGetter(Workpiece::material),
            Codec.intRange(1, 100).optionalFieldOf("purity", 40).forGetter(Workpiece::purity),
            ResourceLocation.CODEC.optionalFieldOf("recipe").forGetter(Workpiece::recipe),
            Codec.FLOAT.optionalFieldOf("form", 0F).forGetter(Workpiece::form),
            Codec.FLOAT.optionalFieldOf("tension", 0F).forGetter(Workpiece::tension),
            Step.CODEC.optionalFieldOf("step", Step.CAST).forGetter(Workpiece::step),
            Codec.INT.optionalFieldOf("passes", 0).forGetter(Workpiece::passes),
            Codec.intRange(0, 3).optionalFieldOf("stage", 0).forGetter(Workpiece::stage),
            Codec.intRange(0, 2).optionalFieldOf("cracks", 0).forGetter(Workpiece::cracks),
            Execution.CODEC.optionalFieldOf("execution", Execution.EMPTY).forGetter(Workpiece::execution),
            UUIDUtil.CODEC.optionalFieldOf("author").forGetter(Workpiece::author),
            Codec.STRING.optionalFieldOf("author_name", "").forGetter(Workpiece::authorName)
    ).apply(i, Workpiece::new));

    public static Workpiece of(ItemStack stack) {
        return stack.get(ModDataComponents.WORKPIECE.get());
    }

    public void put(ItemStack stack) {
        stack.set(ModDataComponents.WORKPIECE.get(), this);
        stack.set(ModDataComponents.PURITY.get(), Math.max(1, Math.min(100, purity)));
    }

    public Workpiece withRecipe(ResourceLocation id) {
        return new Workpiece(material, purity, Optional.of(id), form, tension, step, passes, stage, cracks, execution,
                author, authorName);
    }

    public Workpiece withWork(float newForm, float newTension, int newPurity, int newStage, int newCracks,
            Execution newExecution) {
        return new Workpiece(material, Math.max(1, Math.min(100, newPurity)), recipe, clamp(newForm),
                clamp(newTension), step, passes, newStage, newCracks, newExecution, author, authorName);
    }

    public Workpiece withPasses(int newPasses) {
        return new Workpiece(material, purity, recipe, form, tension, step, newPasses, stage, cracks, execution,
                author, authorName);
    }

    public Workpiece withTension(float newTension, int newCracks) {
        return new Workpiece(material, purity, recipe, form, clamp(newTension), step, passes, stage, newCracks,
                execution, author, authorName);
    }

    public Workpiece withStep(Step newStep, Execution newExecution) {
        return new Workpiece(material, purity, recipe, form, tension, newStep, passes, stage, cracks, newExecution,
                author, authorName);
    }

    private static float clamp(float v) {
        return Math.max(0F, Math.min(100F, v));
    }
}
