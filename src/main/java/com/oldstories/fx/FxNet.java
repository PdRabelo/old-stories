package com.oldstories.fx;

import java.util.List;

import javax.annotation.Nullable;

import com.oldstories.network.FxPlayPayload;
import com.oldstories.network.FxReleasePayload;

import net.minecraft.core.BlockPos;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.level.ChunkPos;
import net.minecraft.world.phys.Vec3;
import net.neoforged.neoforge.network.PacketDistributor;

/**
 * Lado do servidor dos efeitos V2: sorteia a semente, marca o tick de início e manda <b>um</b> pacote para quem
 * acompanha o chunk (docs/FORJA_EFEITOS_V2.md, seção 4). O servidor não conhece os efeitos (são recurso do
 * cliente): manda só o id. Efeito que dura ou anda vira entidade {@code SpellZone} (passo 4), não pacote.
 */
public final class FxNet {
    private FxNet() {}

    /** Efeito pontual, virado para {@code forward}, com o raio de projeto. */
    public static long play(ServerLevel level, ResourceLocation fx, Vec3 origin, Vec3 forward) {
        return play(level, fx, origin, forward, 0F, null, null, List.of());
    }

    /**
     * Toca o efeito para todos os jogadores que acompanham o chunk da origem.
     *
     * @param radius  0 = o raio de projeto do efeito
     * @param attach  entidade que o efeito segue (mão do conjurador, corpo do alvo), ou null
     * @param owner   quem lançou, ou null
     * @param sources pontos de fonte do terreno (5.4)
     * @return a semente sorteada (para quem quiser repetir o mesmo desenho)
     */
    public static long play(ServerLevel level, ResourceLocation fx, Vec3 origin, Vec3 forward, float radius,
                            @Nullable Entity attach, @Nullable Entity owner, List<Vec3> sources) {
        return play(level, fx, origin, forward, radius, attach, owner, sources, 0);
    }

    /**
     * Idem, começando {@code ageTicks} ticks "adiantado" (o cliente pula o começo do efeito: o risco que termina no tick
     * do corte, qualquer que seja a espera).
     */
    public static long play(ServerLevel level, ResourceLocation fx, Vec3 origin, Vec3 forward, float radius,
                            @Nullable Entity attach, @Nullable Entity owner, List<Vec3> sources, int ageTicks) {
        return play(level, fx, origin, forward, radius, attach, owner, sources, ageTicks, Vec3.ZERO, 1F);
    }

    /**
     * Idem, com a direção das malhas que apontam ({@code aim}; zero = a de quem o efeito segue) e a velocidade do relógio
     * ({@code rate} ticks do efeito por tick de jogo).
     */
    public static long play(ServerLevel level, ResourceLocation fx, Vec3 origin, Vec3 forward, float radius,
                            @Nullable Entity attach, @Nullable Entity owner, List<Vec3> sources, int ageTicks, Vec3 aim,
                            float rate) {
        long seed = level.getRandom().nextLong();
        FxPlayPayload payload = new FxPlayPayload(fx, origin, forward, seed, level.getGameTime() - Math.max(0, ageTicks), radius,
                attach == null ? -1 : attach.getId(), owner == null ? -1 : owner.getId(), sources, "", Vec3.ZERO, aim, rate);
        PacketDistributor.sendToPlayersTrackingChunk(level, new ChunkPos(BlockPos.containing(origin)), payload);
        return seed;
    }

    /**
     * Toca o efeito preso ao osso {@code bone} do modelo GeckoLib de {@code entity} (R5: rastro da espada, brilho do
     * olho): o cliente acompanha o ponto {@code boneOffset} (pixels no espaço do osso) quadro a quadro. Sem o modelo
     * (entidade fora da tela, osso que não existe), o efeito fica nos pés da entidade, seguindo-a.
     */
    public static long playOnBone(ServerLevel level, ResourceLocation fx, Entity entity, String bone, Vec3 boneOffset,
                                  Vec3 forward, float radius) {
        return playOnBone(level, fx, entity, bone, boneOffset, forward, radius, null);
    }

    /** Idem, com quem recebe a ponta das malhas com {@code tether} (os fios que saem dos dedos da sombra até o alvo). */
    public static long playOnBone(ServerLevel level, ResourceLocation fx, Entity entity, String bone, Vec3 boneOffset,
                                  Vec3 forward, float radius, @Nullable Entity tether) {
        long seed = level.getRandom().nextLong();
        FxPlayPayload payload = new FxPlayPayload(fx, entity.position(), forward, seed, level.getGameTime(), radius,
                entity.getId(), entity.getId(), List.of(), bone, boneOffset, Vec3.ZERO, 1F, tether == null ? -1 : tether.getId());
        PacketDistributor.sendToPlayersTrackingEntityAndSelf(entity, payload);
        return seed;
    }

    /**
     * Toca um efeito solto em {@code origin} que voa até o ponto {@code boneOffset} do osso {@code bone} de {@code target}
     * (o farrapo da Lâmina Faminta, do mob à arma). Quem sabe onde o osso está é o cliente: a mira e a distância são
     * dele; {@code forward} e {@code radius} valem se ele não souber.
     */
    public static void playToBone(ServerLevel level, ResourceLocation fx, Vec3 origin, Entity target, String bone,
                                  Vec3 boneOffset, Vec3 forward, float radius) {
        PacketDistributor.sendToPlayersTrackingEntityAndSelf(target, new FxPlayPayload(fx, origin, forward,
                level.getRandom().nextLong(), level.getGameTime(), radius, -1, target.getId(), List.of(), bone, boneOffset));
    }

    /**
     * Como {@link #playOnBone}, mas para quem acompanha a entidade, sem ela mesma: o rastro do golpe, que o próprio
     * jogador toca no cliente no tempo da animação dele (sem o atraso da rede).
     */
    public static void playOnBoneToOthers(ServerLevel level, ResourceLocation fx, Entity entity, String bone,
                                          Vec3 boneOffset, Vec3 forward, float radius) {
        long seed = level.getRandom().nextLong();
        FxPlayPayload payload = new FxPlayPayload(fx, entity.position(), forward, seed, level.getGameTime(), radius,
                entity.getId(), entity.getId(), List.of(), bone, boneOffset);
        PacketDistributor.sendToPlayersTrackingEntity(entity, payload);
    }

    /**
     * Solta ({@code stop} false: a sustentação acaba, o efeito toca a saída) ou para ({@code stop} true) o efeito
     * {@code fx} preso a {@code entity}, para quem acompanha a entidade (e ela mesma, se for jogador).
     */
    public static void release(Entity entity, ResourceLocation fx, boolean stop) {
        PacketDistributor.sendToPlayersTrackingEntityAndSelf(entity, new FxReleasePayload(entity.getId(), fx, stop));
    }
}
