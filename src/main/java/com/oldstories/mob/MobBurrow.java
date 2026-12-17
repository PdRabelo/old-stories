package com.oldstories.mob;

import java.util.List;

import com.mojang.serialization.Codec;
import com.mojang.serialization.DataResult;
import com.mojang.serialization.codecs.RecordCodecBuilder;

import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.core.registries.Registries;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.tags.TagKey;
import net.minecraft.util.RandomSource;
import net.minecraft.world.level.block.state.BlockState;

/**
 * Mob que se enterra ("burrow" no JSON do mob, junto com "model.dormant"). Enterrado é o dormente: parado, tocando
 * "perch", acordando por proximidade ou dano ("wake_range", "wake_anim", "wake_ticks"...). O que muda com este bloco:
 * <ul>
 * <li>start_buried_chance: a chance de nascer enterrado; os outros nascem acordados, passeando.</li>
 * <li>blocks: onde ele pode se enterrar: ids ou tags ("#minecraft:sand").</li>
 * <li>rebury_after_ticks [mín, máx]: tempo sem alvo até se enterrar ONDE ESTÁ ("rest_anim" por "rest_anim_ticks"), em
 *     vez de voltar ao ponto onde nasceu. "rest_ticks" do dormente não vale. Fora dos "blocks" continua andando.</li>
 * <li>surface_after_ticks [mín, máx]: enterrado e sem jogador por perto, sai sozinho ("surface_anim" por
 *     "surface_anim_ticks", sem golpe) e vai passear. [0, 0] desliga.</li>
 * <li>dig_particles_every: de quantos em quantos ticks sai o bloco de baixo quebrando (o efeito da tartaruga do
 *     vanilla, com o som do bloco) ao enterrar, ao sair e na preparação do despertar. 0 desliga.</li>
 * <li>buried_height: altura da hitbox enquanto enterrado.</li>
 * <li>wake_hits: golpes do despertar, com o "tick" contado do começo dele: acertam em volta, todo mundo no raio
 *     (a caixa de ataque mais "reach"). O mob vira para quem o acordou até pouco antes do primeiro.</li>
 * </ul>
 * A coleira ("leash_range" do dormente) conta de onde ele estava quando começou a luta, e a coleira da zona vale.
 */
public record MobBurrow(float startBuriedChance, List<String> blocks, List<Integer> reburyAfterTicks,
                        List<Integer> surfaceAfterTicks, String surfaceAnim, int surfaceAnimTicks,
                        int digParticlesEvery, float buriedHeight, List<MobAttack.Hit> wakeHits) {

    public static final Codec<MobBurrow> CODEC = RecordCodecBuilder.<MobBurrow>create(instance -> instance.group(
            Codec.floatRange(0F, 1F).optionalFieldOf("start_buried_chance", 1F).forGetter(MobBurrow::startBuriedChance),
            Codec.STRING.listOf().optionalFieldOf("blocks", List.of("#minecraft:sand")).forGetter(MobBurrow::blocks),
            Codec.intRange(0, 72000).listOf().optionalFieldOf("rebury_after_ticks", List.of(400, 800))
                    .forGetter(MobBurrow::reburyAfterTicks),
            Codec.intRange(0, 72000).listOf().optionalFieldOf("surface_after_ticks", List.of(0, 0))
                    .forGetter(MobBurrow::surfaceAfterTicks),
            Codec.STRING.optionalFieldOf("surface_anim", "surface").forGetter(MobBurrow::surfaceAnim),
            Codec.intRange(1, 400).optionalFieldOf("surface_anim_ticks", 30).forGetter(MobBurrow::surfaceAnimTicks),
            Codec.intRange(0, 100).optionalFieldOf("dig_particles_every", 5).forGetter(MobBurrow::digParticlesEvery),
            Codec.floatRange(0.1F, 16F).optionalFieldOf("buried_height", 0.3F).forGetter(MobBurrow::buriedHeight),
            MobAttack.Hit.CODEC.listOf().optionalFieldOf("wake_hits", List.of()).forGetter(MobBurrow::wakeHits)
    ).apply(instance, MobBurrow::new)).validate(MobBurrow::validate);

    private DataResult<MobBurrow> validate() {
        for (List<Integer> span : List.of(reburyAfterTicks, surfaceAfterTicks)) {
            if (span.size() != 2 || span.get(0) > span.get(1)) {
                return DataResult.error(() -> "\"rebury_after_ticks\" e \"surface_after_ticks\" são [mín, máx]");
            }
        }
        for (String entry : blocks) {
            if (ResourceLocation.tryParse(entry.startsWith("#") ? entry.substring(1) : entry) == null) {
                return DataResult.error(() -> "bloco inválido em \"burrow.blocks\": " + entry);
            }
        }
        return DataResult.success(this);
    }

    /** Dá para se enterrar neste bloco? */
    public boolean accepts(BlockState state) {
        for (String entry : blocks) {
            if (entry.startsWith("#")) {
                if (state.is(TagKey.create(Registries.BLOCK, ResourceLocation.parse(entry.substring(1))))) {
                    return true;
                }
            } else if (BuiltInRegistries.BLOCK.getKey(state.getBlock()).equals(ResourceLocation.parse(entry))) {
                return true;
            }
        }
        return false;
    }

    public boolean surfaces() {
        return surfaceAfterTicks.get(1) > 0;
    }

    /** Sorteia um prazo entre o mínimo e o máximo. */
    public static int roll(List<Integer> span, RandomSource random) {
        return span.get(0) + random.nextInt(span.get(1) - span.get(0) + 1);
    }

    /** Tick do primeiro golpe do despertar; {@code fallback} se não houver. */
    public int firstWakeHit(int fallback) {
        int first = fallback;
        for (MobAttack.Hit hit : wakeHits) {
            first = Math.min(first, hit.tick());
        }
        return first;
    }
}
