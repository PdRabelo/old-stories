package com.oldstories.network;

import java.util.ArrayList;
import java.util.List;

import com.oldstories.OldStories;

import net.minecraft.network.FriendlyByteBuf;
import net.minecraft.network.codec.StreamCodec;
import net.minecraft.network.protocol.common.custom.CustomPacketPayload;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.phys.Vec3;

/**
 * Servidor → cliente: tocar um efeito V2 (docs/FORJA_EFEITOS_V2.md, seção 4). <b>Um pacote por efeito</b>, não
 * por partícula: o cliente desenha tudo a partir destes números.
 *
 * @param fx       id do efeito ({@code assets/<ns>/fx/<id>.json}, recurso do cliente)
 * @param origin   onde acontece
 * @param forward  frente do efeito (o cliente usa só a direção horizontal)
 * @param seed     semente: todos os clientes sorteiam igual
 * @param start    tick de início no relógio do mundo ({@code level.getGameTime()} do servidor)
 * @param radius   raio pedido (0 = o raio de projeto do efeito)
 * @param entity   entidade a que o efeito fica preso (segue a posição), ou -1
 * @param owner    entidade de quem lançou, ou -1 (efeitos de outros jogadores são reduzidos no cliente)
 * @param sources  pontos de fonte do terreno (5.4), em coordenadas do mundo; pode ser vazio
 * @param bone     osso do modelo GeckoLib de {@code entity} a que o efeito fica preso (R5 do Campeão Caído: rastro da
 *                 espada), ou "" (segue só a posição da entidade)
 * @param boneOffset ponto no espaço do osso, em pixels do modelo
 * @param aim      para onde apontam as malhas com {@code aim} (o voo do projétil que cravou), ou zero: o que o efeito segue decide
 * @param rate     ticks do efeito por tick de jogo (a carga que enche antes corre mais depressa)
 * @param tether   entidade em quem chegam as malhas com {@code tether} (os fios da garra), ou -1
 */
public record FxPlayPayload(ResourceLocation fx, Vec3 origin, Vec3 forward, long seed, long start, float radius,
                            int entity, int owner, List<Vec3> sources, String bone, Vec3 boneOffset, Vec3 aim, float rate,
                            int tether)
        implements CustomPacketPayload {

    public FxPlayPayload(ResourceLocation fx, Vec3 origin, Vec3 forward, long seed, long start, float radius,
                         int entity, int owner, List<Vec3> sources, String bone, Vec3 boneOffset, Vec3 aim, float rate) {
        this(fx, origin, forward, seed, start, radius, entity, owner, sources, bone, boneOffset, aim, rate, -1);
    }

    public FxPlayPayload(ResourceLocation fx, Vec3 origin, Vec3 forward, long seed, long start, float radius,
                         int entity, int owner, List<Vec3> sources, String bone, Vec3 boneOffset) {
        this(fx, origin, forward, seed, start, radius, entity, owner, sources, bone, boneOffset, Vec3.ZERO, 1F);
    }

    public FxPlayPayload(ResourceLocation fx, Vec3 origin, Vec3 forward, long seed, long start, float radius,
                         int entity, int owner, List<Vec3> sources) {
        this(fx, origin, forward, seed, start, radius, entity, owner, sources, "", Vec3.ZERO);
    }

    /** Teto de pontos de fonte por pacote (o "visual_sources" da skill fica bem abaixo disso). */
    public static final int MAX_SOURCES = 32;

    public static final Type<FxPlayPayload> TYPE =
            new Type<>(ResourceLocation.fromNamespaceAndPath(OldStories.MODID, "fx_play"));
    public static final StreamCodec<FriendlyByteBuf, FxPlayPayload> STREAM_CODEC =
            StreamCodec.ofMember(FxPlayPayload::write, FxPlayPayload::read);

    private void write(FriendlyByteBuf buf) {
        buf.writeResourceLocation(fx);
        buf.writeDouble(origin.x);
        buf.writeDouble(origin.y);
        buf.writeDouble(origin.z);
        buf.writeFloat((float) forward.x);
        buf.writeFloat((float) forward.y);
        buf.writeFloat((float) forward.z);
        buf.writeLong(seed);
        buf.writeVarLong(start);
        buf.writeFloat(radius);
        buf.writeVarInt(entity + 1);
        buf.writeVarInt(owner + 1);
        int n = Math.min(MAX_SOURCES, sources.size());
        buf.writeVarInt(n);
        for (int i = 0; i < n; i++) {
            //  relativo à origem, em float: fonte fica a poucos blocos dali
            Vec3 s = sources.get(i);
            buf.writeFloat((float) (s.x - origin.x));
            buf.writeFloat((float) (s.y - origin.y));
            buf.writeFloat((float) (s.z - origin.z));
        }
        buf.writeUtf(bone, 64);
        if (!bone.isEmpty()) {
            buf.writeFloat((float) boneOffset.x);
            buf.writeFloat((float) boneOffset.y);
            buf.writeFloat((float) boneOffset.z);
        }
        boolean more = rate != 1F || aim.lengthSqr() > 1.0E-8 || tether >= 0;
        buf.writeBoolean(more);
        if (more) {
            buf.writeFloat((float) aim.x);
            buf.writeFloat((float) aim.y);
            buf.writeFloat((float) aim.z);
            buf.writeFloat(rate);
            buf.writeVarInt(tether + 1);
        }
    }

    private static FxPlayPayload read(FriendlyByteBuf buf) {
        ResourceLocation fx = buf.readResourceLocation();
        Vec3 origin = new Vec3(buf.readDouble(), buf.readDouble(), buf.readDouble());
        Vec3 forward = new Vec3(buf.readFloat(), buf.readFloat(), buf.readFloat());
        long seed = buf.readLong();
        long start = buf.readVarLong();
        float radius = buf.readFloat();
        int entity = buf.readVarInt() - 1;
        int owner = buf.readVarInt() - 1;
        int n = Math.min(MAX_SOURCES, buf.readVarInt());
        List<Vec3> sources = new ArrayList<>(n);
        for (int i = 0; i < n; i++) {
            sources.add(origin.add(buf.readFloat(), buf.readFloat(), buf.readFloat()));
        }
        String bone = buf.readUtf(64);
        Vec3 boneOffset = bone.isEmpty() ? Vec3.ZERO : new Vec3(buf.readFloat(), buf.readFloat(), buf.readFloat());
        boolean more = buf.readBoolean();
        Vec3 aim = more ? new Vec3(buf.readFloat(), buf.readFloat(), buf.readFloat()) : Vec3.ZERO;
        return new FxPlayPayload(fx, origin, forward, seed, start, radius, entity, owner, List.copyOf(sources), bone,
                boneOffset, aim, more ? buf.readFloat() : 1F, more ? buf.readVarInt() - 1 : -1);
    }

    @Override
    public Type<? extends CustomPacketPayload> type() {
        return TYPE;
    }
}
