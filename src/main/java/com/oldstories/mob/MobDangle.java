package com.oldstories.mob;

import java.util.List;

import com.mojang.serialization.Codec;
import com.mojang.serialization.codecs.RecordCodecBuilder;

import net.minecraft.world.phys.Vec3;

/**
 * Física de balanço no cliente ("dangle" dentro de "model"): correntes, hastes, penduricalhos e a inclinação do
 * corpo reagem ao movimento REAL do mob (para a frente, de lado, recuando e girando), com mola e atraso.
 *
 * Os ossos citados são ossos que NENHUMA animação toca (a forja os cria só para isto): o código escreve a rotação
 * neles por cima do que as animações fazem.
 * <ul>
 * <li>bones: a cadeia, da raiz à ponta; o ângulo total se divide entre eles (mais na raiz).</li>
 * <li>dir: direção da cadeia em repouso no referencial do mob [direita, cima, trás]: corrente [0,-1,0].</li>
 * <li>at: onde ela nasce, em blocos [direita, frente], para o giro do mob também a balançar.</li>
 * <li>gain: graus por bloco/s de velocidade. A ponta fica para trás; ganho negativo inclina A FAVOR do movimento.</li>
 * <li>max_deg: teto do ângulo.</li>
 * <li>stiffness / damping: mola (mais amortecimento = menos vai e vem).</li>
 * </ul>
 */
public record MobDangle(List<String> bones, Vec3 dir, List<Double> at, float gain, float maxDeg, float stiffness,
                        float damping) {

    public static final Codec<MobDangle> CODEC = RecordCodecBuilder.create(instance -> instance.group(
            Codec.STRING.listOf().fieldOf("bones").forGetter(MobDangle::bones),
            Vec3.CODEC.optionalFieldOf("dir", new Vec3(0, -1, 0)).forGetter(MobDangle::dir),
            Codec.DOUBLE.listOf().optionalFieldOf("at", List.of(0.0, 0.0)).forGetter(MobDangle::at),
            Codec.floatRange(-60F, 60F).optionalFieldOf("gain", 8F).forGetter(MobDangle::gain),
            Codec.floatRange(0F, 120F).optionalFieldOf("max_deg", 45F).forGetter(MobDangle::maxDeg),
            Codec.floatRange(1F, 400F).optionalFieldOf("stiffness", 40F).forGetter(MobDangle::stiffness),
            Codec.floatRange(0.1F, 60F).optionalFieldOf("damping", 5F).forGetter(MobDangle::damping)
    ).apply(instance, MobDangle::new));

    /** "osso+osso,dx,dy,dz,atD,atF,gain,max,rigidez,amortecimento" (o cliente não tem a definição do mob). */
    public static String encode(List<MobDangle> list) {
        StringBuilder out = new StringBuilder();
        for (MobDangle d : list) {
            if (out.length() > 0) {
                out.append(';');
            }
            double right = d.at().size() > 0 ? d.at().get(0) : 0;
            double forward = d.at().size() > 1 ? d.at().get(1) : 0;
            out.append(String.join("+", d.bones())).append(',').append(d.dir().x).append(',').append(d.dir().y)
                    .append(',').append(d.dir().z).append(',').append(right).append(',').append(forward)
                    .append(',').append(d.gain()).append(',').append(d.maxDeg()).append(',').append(d.stiffness())
                    .append(',').append(d.damping());
        }
        return out.toString();
    }

    /** O contrário de {@link #encode}; entradas inválidas são ignoradas. */
    public static List<MobDangle> decode(String source) {
        java.util.ArrayList<MobDangle> out = new java.util.ArrayList<>();
        for (String part : source.split(";")) {
            String[] f = part.split(",");
            if (f.length != 10) {
                continue;
            }
            try {
                out.add(new MobDangle(List.of(f[0].split("\\+")),
                        new Vec3(Double.parseDouble(f[1]), Double.parseDouble(f[2]), Double.parseDouble(f[3])),
                        List.of(Double.parseDouble(f[4]), Double.parseDouble(f[5])), Float.parseFloat(f[6]),
                        Float.parseFloat(f[7]), Float.parseFloat(f[8]), Float.parseFloat(f[9])));
            } catch (NumberFormatException ignored) {
                // entrada inválida: essa cadeia fica sem balanço
            }
        }
        return List.copyOf(out);
    }
}
