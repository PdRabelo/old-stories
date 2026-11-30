package com.oldstories.smithing;

import com.mojang.serialization.Codec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import com.oldstories.block.QuenchBarrelBlock;
import com.oldstories.data.DataDefinitions;

/**
 * Um meio de têmpera, lido de {@code data/<namespace>/oldstories/quench_medium/<id>.json}
 * (docs/OFICIOS_FERRARIA.md 8.4).
 *
 * <pre>
 * {"medium": "oil", "tier": 2, "profile": "tenaz", "uses": 5,
 *  "target_ticks": 60, "window_ticks": 8, "max_dev_ticks": 40, "dex_window": 0.03,
 *  "fire_above": 65, "fire_seconds": 5, "fire_penalty": 0.5, "fire_damage": 2.0,
 *  "crack_tension": 0, "crack_chance": 0}
 * </pre>
 *
 * <ul>
 * <li>O nome vem da chave de idioma {@code oldstories.quench_medium.<medium>}.
 * <li>{@code tier}: o degrau de progressão (revisão O5b, seção 19): água 1, óleo 2, salmoura 3. A peça pede o
 * degrau da receita ou do metal, o maior dos dois, e aceita esse meio ou um acima. A chave
 * {@code oldstories.quench_medium.<medium>.use} diz no barril para que o meio serve.
 * <li>{@code medium}: o estado do barril ({@code water}, {@code oil}, {@code brine}). {@code profile}: o perfil que a
 * peça ganha (duro, tenaz, afiado), que a O6 lê. {@code uses}: quantas têmperas cada enchimento aguenta.
 * <li>O jogador segura o botão e solta: soltar a {@code window_ticks} do {@code target_ticks} é nota cheia, e a nota cai
 * até zero em {@code max_dev_ticks}. Cada ponto de DES alarga a janela {@code dex_window}.
 * <li>Óleo: peça acima de {@code fire_above} põe fogo no barril por {@code fire_seconds}, queima {@code fire_damage}
 * de quem está perto e a nota sai vezes {@code fire_penalty}. Salmoura: com a tensão a partir de
 * {@code crack_tension}, a peça racha com chance {@code crack_chance}.
 * </ul>
 */
public record QuenchMedium(String medium, int tier, String profile, int uses, int targetTicks, int windowTicks,
                           int maxDevTicks, float dexWindow, float fireAbove, int fireSeconds, float firePenalty,
                           float fireDamage, float crackTension, float crackChance) {

    public static final Codec<QuenchMedium> CODEC = RecordCodecBuilder.create(i -> i.group(
            Codec.STRING.fieldOf("medium").forGetter(QuenchMedium::medium),
            Codec.intRange(1, 10).optionalFieldOf("tier", 1).forGetter(QuenchMedium::tier),
            Codec.STRING.optionalFieldOf("profile", "").forGetter(QuenchMedium::profile),
            Codec.intRange(1, 1000).optionalFieldOf("uses", 5).forGetter(QuenchMedium::uses),
            Codec.intRange(1, 1000).optionalFieldOf("target_ticks", 40).forGetter(QuenchMedium::targetTicks),
            Codec.intRange(0, 1000).optionalFieldOf("window_ticks", 6).forGetter(QuenchMedium::windowTicks),
            Codec.intRange(1, 1000).optionalFieldOf("max_dev_ticks", 30).forGetter(QuenchMedium::maxDevTicks),
            Codec.floatRange(0F, 1F).optionalFieldOf("dex_window", 0.03F).forGetter(QuenchMedium::dexWindow),
            Codec.floatRange(0F, 101F).optionalFieldOf("fire_above", 101F).forGetter(QuenchMedium::fireAbove),
            Codec.intRange(0, 120).optionalFieldOf("fire_seconds", 0).forGetter(QuenchMedium::fireSeconds),
            Codec.floatRange(0F, 1F).optionalFieldOf("fire_penalty", 1F).forGetter(QuenchMedium::firePenalty),
            Codec.floatRange(0F, 100F).optionalFieldOf("fire_damage", 2F).forGetter(QuenchMedium::fireDamage),
            Codec.floatRange(0F, 101F).optionalFieldOf("crack_tension", 101F).forGetter(QuenchMedium::crackTension),
            Codec.floatRange(0F, 1F).optionalFieldOf("crack_chance", 0F).forGetter(QuenchMedium::crackChance)
    ).apply(i, QuenchMedium::new));

    public static final DataDefinitions<QuenchMedium> MEDIA =
            new DataDefinitions<>("oldstories/quench_medium", CODEC, "meio de têmpera");

    /** O nome do meio pela chave de idioma. */
    public net.minecraft.network.chat.Component displayName() {
        return net.minecraft.network.chat.Component.translatable("oldstories.quench_medium." + medium);
    }

    /** O meio mais simples do degrau {@code tier} (ou acima), para dizer o que a peça pede; null se nenhum. */
    public static QuenchMedium lowestFor(int tier) {
        QuenchMedium best = null;
        for (QuenchMedium m : MEDIA.all()) {
            if (m.tier >= tier && (best == null || m.tier < best.tier)) {
                best = m;
            }
        }
        return best;
    }

    /** O meio do estado do barril, ou null (vazio, ou sem JSON). */
    public static QuenchMedium of(QuenchBarrelBlock.Medium state) {
        String name = state.getSerializedName();
        for (QuenchMedium m : MEDIA.all()) {
            if (m.medium.equals(name)) {
                return m;
            }
        }
        return null;
    }

    /** A nota (0 a 1) de soltar depois de {@code held} ticks, com DES {@code dexterity}. */
    public float score(int held, int dexterity) {
        float window = windowTicks * (1F + dexWindow * Math.max(0, dexterity - 1));
        float dev = Math.abs(held - targetTicks);
        if (dev <= window) {
            return 1F;
        }
        return Math.max(0F, 1F - (dev - window) / Math.max(1F, maxDevTicks - window));
    }
}
