package com.oldstories.worldgen;

import com.mojang.serialization.Codec;

import net.minecraft.world.level.levelgen.feature.Feature;
import net.minecraft.world.level.levelgen.feature.FeaturePlaceContext;
import net.minecraft.world.level.levelgen.feature.configurations.NoneFeatureConfiguration;

/**
 * A camada manual: o que alguém fez à mão e o {@code mesa recolher} guardou. Roda no último passo da geração, depois
 * até da vegetação, para que a edição à mão ganhe de tudo que a ferramenta faz (docs/MUNDO_METODO.md, seção 4).
 */
public final class ManualPiecesFeature extends Feature<NoneFeatureConfiguration> {

    public ManualPiecesFeature(Codec<NoneFeatureConfiguration> codec) {
        super(codec);
    }

    @Override
    public boolean place(FeaturePlaceContext<NoneFeatureConfiguration> ctx) {
        return PlannedPiecesFeature.placePieces(ctx, true);
    }
}
