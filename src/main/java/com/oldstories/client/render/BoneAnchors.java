package com.oldstories.client.render;

import java.util.HashMap;
import java.util.Iterator;
import java.util.Map;

import javax.annotation.Nullable;

import org.joml.Matrix4f;
import org.joml.Vector3f;

import net.minecraft.client.Minecraft;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.phys.Vec3;
import software.bernie.geckolib.cache.object.GeoBone;

/**
 * Onde está um osso do modelo GeckoLib no mundo (cliente), para efeito V2 preso a osso (R5 da reforma do Campeão
 * Caído: rastro da espada, brilho do olho, a garra da sombra).
 *
 * <p>Quem quer um osso pede ({@link #want}); o renderer liga o cálculo das matrizes daquele osso (o GeckoLib só faz a
 * conta nos ossos marcados) e, depois de desenhá-lo, guarda uma cópia da matriz local (relativa aos pés da entidade,
 * já com o giro do corpo, a escala e a animação). Copiar é obrigatório: o objeto do osso é o mesmo para todos os
 * mobs do mesmo modelo, e o próximo a ser desenhado sobrescreve. A posição no mundo é a da entidade no quadro
 * (interpolada) mais a matriz guardada; fora da tela a matriz para no último quadro desenhado.
 *
 * <p>Pedido que ninguém renova em {@link #EXPIRE_TICKS} ticks cai (o efeito acabou, a entidade sumiu).
 */
public final class BoneAnchors {
    private static final int EXPIRE_TICKS = 40;

    private static final class Entry {
        final Matrix4f local = new Matrix4f();
        boolean valid;
        long askedAt;
    }

    /** Id da entidade → nome do osso → matriz guardada. */
    private static final Map<Integer, Map<String, Entry>> WANTED = new HashMap<>();

    private BoneAnchors() {}

    private static long now() {
        Minecraft mc = Minecraft.getInstance();
        return mc.level == null ? 0 : mc.level.getGameTime();
    }

    /** Pede (ou renova o pedido de) um osso de uma entidade. */
    public static void want(int entityId, String bone) {
        WANTED.computeIfAbsent(entityId, k -> new HashMap<>()).computeIfAbsent(bone, k -> new Entry()).askedAt = now();
    }

    /** O renderer: este osso desta entidade foi pedido? (barato quando ninguém pediu nada) */
    static boolean wants(int entityId, String bone) {
        if (WANTED.isEmpty()) {
            return false;
        }
        Map<String, Entry> bones = WANTED.get(entityId);
        return bones != null && bones.containsKey(bone);
    }

    /** O renderer, logo depois de desenhar o osso (matrizes ligadas): guarda a matriz local desta entidade. */
    static void capture(int entityId, GeoBone bone) {
        Map<String, Entry> bones = WANTED.get(entityId);
        Entry e = bones == null ? null : bones.get(bone.getName());
        if (e != null) {
            e.local.set(bone.getLocalSpaceMatrix());
            e.valid = true;
        }
    }

    /**
     * O ponto {@code offsetPx} (pixels no espaço do osso) no mundo, no quadro {@code partialTick}; null se o osso
     * ainda não foi desenhado nenhuma vez (o efeito fica nos pés da entidade). Renova o pedido.
     */
    @Nullable
    public static Vec3 world(Entity entity, String bone, Vec3 offsetPx, float partialTick) {
        // a arma do jogador no golpe de corpo a corpo: a conta sai da pose do golpe, não de um modelo GeckoLib
        if (entity instanceof net.minecraft.world.entity.player.Player player
                && com.oldstories.client.melee.MeleeHandFrames.isPlayerBone(bone)) {
            return com.oldstories.client.melee.MeleeHandFrames.world(player, bone, offsetPx, partialTick);
        }
        Map<String, Entry> bones = WANTED.get(entity.getId());
        Entry e = bones == null ? null : bones.get(bone);
        if (e == null) {
            want(entity.getId(), bone);
            return null;
        }
        e.askedAt = now();
        if (!e.valid) {
            return null;
        }
        Vector3f p = e.local.transformPosition(new Vector3f((float) offsetPx.x / 16F, (float) offsetPx.y / 16F,
                (float) offsetPx.z / 16F));
        return entity.getPosition(partialTick).add(p.x, p.y, p.z);
    }

    /**
     * Quanto a cabeça ({@code head}) sai do eixo do corpo, para o que se desenha em cima dela: na frente do lobo, no alto de quem
     * tem o pescoço acima da hitbox. Zero em quem não tem esse osso (o jogador, os mobs do Minecraft, o Vigia da Cripta).
     */
    public static Vec3 headShift(Entity entity, float partialTick) {
        Vec3 head = world(entity, "head", Vec3.ZERO, partialTick);
        if (head == null) {
            return Vec3.ZERO;
        }
        Vec3 out = head.subtract(entity.getPosition(partialTick));
        return new Vec3(out.x, Math.max(0, out.y - entity.getBbHeight()), out.z);
    }

    /** Uma vez por tick do cliente: tira os pedidos que ninguém renovou. */
    public static void prune() {
        if (WANTED.isEmpty()) {
            return;
        }
        long now = now();
        for (Iterator<Map<String, Entry>> it = WANTED.values().iterator(); it.hasNext(); ) {
            Map<String, Entry> bones = it.next();
            bones.values().removeIf(e -> now - e.askedAt > EXPIRE_TICKS || e.askedAt > now);
            if (bones.isEmpty()) {
                it.remove();
            }
        }
    }

    public static void clear() {
        WANTED.clear();
    }
}
