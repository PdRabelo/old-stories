package com.oldstories.combat.melee;

import java.util.List;
import java.util.Optional;

import com.mojang.serialization.Codec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import com.oldstories.network.HeldFxPayload;

import net.minecraft.network.FriendlyByteBuf;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.phys.Vec3;
import net.neoforged.neoforge.network.PacketDistributor;

/**
 * Um efeito preso a um ponto do corpo do jogador ({@code client.melee.MeleeHandFrames}):
 * <pre>{"fx": "oldstories:x", "bone": "player:blade", "at": [0, 0, 0]}</pre>
 * <ul>
 * <li>{@code player:main}, {@code player:off}: o rastro do golpe (só grava no ativo dele).
 * <li>{@code player:blade}, {@code player:blade_off}: a arma na mão, do punho à ponta, o tempo todo.
 * <li>{@code player:edge}, {@code player:edge_off}: o gume, do começo ao fim (no machado e no espadão ele sai da linha do cabo).
 *     Nos quatro, {@code at} = [16, 0, 0] é a ponta e [0, 0, 0] o começo; onde ficam: {@code assets/.../weapon_points/}.
 * <li>{@code player:arm}, {@code player:arm_off}: o braço; {@code at} = [16, 0, 0] é o punho, [0, 0, 0] o ombro.
 * <li>{@code player:shield}: o escudo; {@code at} em pixels do arquivo do modelo dele.
 * <li>{@code player:rivet_1}...: o rebite de número tal do escudo que está na mão ({@code assets/.../shield_points/}),
 *     desenhado com ele, nas duas faces, em primeira e terceira pessoa; {@code at} não conta.
 * <li>{@code player:head}: a cabeça; {@code at} em pixels do modelo do jogador (y para baixo, −z = rosto).
 * <li>{@code player:body}: o corpo inteiro, sem ponto.
 * </ul>
 * {@code early}: num laço, quantos ticks antes do fim do prazo ele é solto (para a saída do efeito caber no estado).
 * Sem {@code at}, o ponto é a ponta (da arma, do rastro ou do braço). A arma e o rastro da outra mão só tocam se ela é um par.
 */
public record BoneFx(ResourceLocation fx, String bone, Optional<Vec3> at, int early) {
    public static final String BODY = "player:body";
    public static final String BLADE = "player:blade";
    public static final String BLADE_OFF = "player:blade_off";
    public static final String EDGE = "player:edge";
    public static final String EDGE_OFF = "player:edge_off";
    public static final String ARM = "player:arm";
    public static final String ARM_OFF = "player:arm_off";
    public static final String SHIELD = "player:shield";
    public static final String RIVET = "player:rivet_";
    public static final String HEAD = "player:head";

    public static final Codec<BoneFx> CODEC = RecordCodecBuilder.create(i -> i.group(
            ResourceLocation.CODEC.fieldOf("fx").forGetter(BoneFx::fx),
            Codec.STRING.fieldOf("bone").forGetter(BoneFx::bone),
            Vec3.CODEC.optionalFieldOf("at").forGetter(BoneFx::at),
            Codec.intRange(0, 1200).optionalFieldOf("early", 0).forGetter(BoneFx::early)
    ).apply(i, BoneFx::new));

    void write(FriendlyByteBuf buf) {
        buf.writeResourceLocation(fx);
        buf.writeUtf(bone);
        buf.writeVec3(at.orElse(Vec3.ZERO));
        buf.writeVarInt(early);
    }

    static BoneFx read(FriendlyByteBuf buf) {
        return new BoneFx(buf.readResourceLocation(), buf.readUtf(), Optional.of(buf.readVec3()), buf.readVarInt());
    }

    public static void writeList(FriendlyByteBuf buf, List<BoneFx> list) {
        buf.writeCollection(list, (b, f) -> f.write((FriendlyByteBuf) b));
    }

    public static List<BoneFx> readList(FriendlyByteBuf buf) {
        return buf.readList(b -> read((FriendlyByteBuf) b));
    }

    /** A arma da outra mão, ou o rastro dela. */
    private boolean offhand() {
        return bone.equals(MeleeTrails.OFF_HAND) || bone.equals(BLADE_OFF) || bone.equals(EDGE_OFF);
    }

    private static boolean paired(WeaponFamily family) {
        return family.paired() || family.heavy().offhand().isPresent();
    }

    /** Os que valem com esta arma, com o ponto resolvido. {@code move} = o golpe do rastro, ou null. */
    static List<BoneFx> resolve(List<BoneFx> list, WeaponFamily family, WeaponFamily.Move move) {
        return list.stream().filter(f -> !f.offhand() || paired(family))
                .map(f -> new BoneFx(f.fx, f.bone, Optional.of(f.at.orElseGet(() -> f.tip(family, move))),
                        f.early)).toList();
    }

    private Vec3 tip(WeaponFamily family, WeaponFamily.Move move) {
        if (bone.startsWith(BLADE) || bone.startsWith(EDGE) || bone.startsWith(ARM)) {
            return new Vec3(16, 0, 0);
        }
        return bone.equals(MeleeTrails.MAIN_HAND) || bone.equals(MeleeTrails.OFF_HAND)
                ? MeleeTrails.tip(family, move == null ? family.heavy() : move) : Vec3.ZERO;
    }

    /**
     * Segura {@code list} no jogador por {@code ticks} ({@code key} = de quem é: outra lista com a mesma chave a troca, e o que
     * se repete continua sem recomeçar). Lista vazia = solta. Quem chega depois recebe por {@link #sendTo}.
     */
    static void hold(ServerPlayer player, String key, int ticks, List<BoneFx> list) {
        PacketDistributor.sendToPlayersTrackingEntityAndSelf(player, new HeldFxPayload(player.getId(), key, ticks, list));
    }

    static void sendTo(ServerPlayer viewer, ServerPlayer who, String key, int ticks, List<BoneFx> list) {
        PacketDistributor.sendToPlayer(viewer, new HeldFxPayload(who.getId(), key, ticks, list));
    }
}
