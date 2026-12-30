package com.oldstories.block;

import com.google.gson.JsonObject;

import net.minecraft.core.BlockPos;
import net.minecraft.util.Mth;
import net.minecraft.world.level.Level;

/**
 * O balanço de uma peça pendurada, lido do campo {@code sway} de {@code oldstories_blocks.json} (forja de blocos,
 * {@code art/forge/block/sway.py}, que tem a mesma conta para a prévia). A peça inteira gira em volta de um ponto no
 * alto ({@code pivot}, px do bloco). O vento é um só para o mundo: as rajadas atravessam a copa em ondas, e cada
 * peça tem a sua fase. Chuva e trovoada sopram mais forte.
 */
public record Sway(float amplitude, float period, float pivotY, PieceMotion.Sound sound, float soundChance) {

    /** Só soa com a rajada acima disto. */
    public static final double KNOCK_GUST = 0.7;

    public static Sway read(JsonObject json) {
        PieceMotion.Sound sound = PieceMotion.readSound(json);
        float chance = sound == null ? 0F : json.getAsJsonObject("sound").get("chance").getAsFloat();
        return new Sway(json.get("amplitude").getAsFloat(), Math.max(1F, json.get("period").getAsFloat()),
                json.get("pivot").getAsFloat(), sound, chance);
    }

    /** A força do vento num ponto, de 0,25 (calmaria) a 1 (rajada). */
    public static double gust(double ticks, int x, int z) {
        double wave = 0.5 + 0.5 * Math.sin(ticks * 0.021 - x * 0.11 - z * 0.07);
        return 0.25 + 0.75 * wave * wave;
    }

    /** Os ângulos agora, em graus: {em volta de X, em volta de Z}. */
    public double[] angles(Level level, BlockPos pos, float partialTick) {
        double t = level.getGameTime() + (double) partialTick;
        double phase = Math.floorMod(Mth.getSeed(pos) >> 16, 1000L) / 1000.0 * Math.PI * 2;
        double force = amplitude * gust(t, pos.getX(), pos.getZ())
                * (1 + 0.6 * level.getRainLevel(partialTick) + 0.6 * level.getThunderLevel(partialTick));
        double w = Math.PI * 2 / period;
        return new double[] {
                force * (0.25 + 0.65 * Math.sin(t * w + phase)),
                force * (0.35 + 0.65 * Math.sin(t * w * 0.79 + phase * 1.7))};
    }
}
