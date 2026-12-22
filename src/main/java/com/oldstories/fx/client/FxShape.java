package com.oldstories.fx.client;

import com.google.gson.JsonObject;
import com.oldstories.fx.FxRandom;

import net.minecraft.world.phys.Vec3;

/**
 * Forma de um emissor: onde a partícula nasce e para onde aponta, em coordenadas locais
 * (x = frente, y = cima, z = lado), as mesmas do motor V1: ponto, anel, disco,
 * coluna, cone, espiral, linha, esfera. Novo no V2: {@code sources}, que nasce nos pontos de fonte do
 * terreno mandados pelo servidor (a esfera sobe do lago, seção 5.4). Novo no passo 5: {@code steps}, que nasce
 * nos passos de quem anda dentro do efeito ({@link FxInstance#steps()}): a partícula {@code i} vai no passo
 * {@code i % passos}, espalhada num disco de {@code radius}, apontando para fora do pé (respingo). Novo no passo 7:
 * {@code strikes}, a mesma conta nos pontos onde os raios tocaram neste tick ({@link FxInstance#localStrikes()},
 * camada {@code bolt}): o fogo e as faíscas nascem onde o raio cai.
 *
 * <p>Diferença do V1: os sorteios saem do {@link FxRandom} da partícula, e o tamanho da forma é
 * multiplicado pela escala da instância (raio pedido ÷ raio de projeto).
 *
 * <pre>
 * "shape": {"kind": "ring", "radius": 1.5, "inner": 0, "height": 0, "arc": 360, "angle": 20,
 *           "length": 2, "turns": 1, "yaw": 0}
 * </pre>
 */
record FxShape(String kind, float radius, float inner, float height, float arc, float angle, float length,
               float turns, float yaw) {

    static final FxShape POINT = new FxShape("point", 0, 0, 0, 360, 20, 0, 1, 0);

    record Local(Vec3 pos, Vec3 dir) {}

    static FxShape parse(JsonObject obj) {
        if (obj == null) {
            return POINT;
        }
        FxShape shape = new FxShape(
                FxJson.string(obj, "kind", "point"),
                FxJson.number(obj, "radius", 1),
                FxJson.number(obj, "inner", 0),
                FxJson.number(obj, "height", 0),
                FxJson.number(obj, "arc", 360),
                FxJson.number(obj, "angle", 20),
                FxJson.number(obj, "length", 2),
                FxJson.number(obj, "turns", 1),
                FxJson.number(obj, "yaw", 0));
        switch (shape.kind) {
            case "point", "ring", "disc", "column", "sphere", "cone", "line", "spiral", "sources", "steps",
                 "strikes", "body" -> { }
            default -> throw new IllegalArgumentException("forma desconhecida: " + shape.kind);
        }
        if (shape.inner > shape.radius) {
            throw new IllegalArgumentException("inner maior que radius");
        }
        return shape;
    }

    /**
     * A partícula {@code index} de {@code count}. {@code scale} multiplica as medidas; {@code sources} são os
     * pontos de fonte (ou os passos, na forma {@code steps}) já em coordenadas locais (pode ser vazio: aí vira
     * {@code point}).
     */
    Local sample(int index, int count, FxRandom rnd, float scale, Vec3[] sources) {
        double t = (index + 0.5) / Math.max(1, count);
        boolean full = arc >= 359.999F;
        double a = Math.toRadians(arc);
        double ang = full ? a * t : -a / 2 + a * t;
        double ca = Math.cos(ang);
        double sa = Math.sin(ang);
        double rad = radius * scale;
        double inn = inner * scale;
        double hgt = height * scale;
        double len = length * scale;
        Vec3 pos;
        Vec3 dir;
        switch (kind) {
            case "ring" -> {
                double h = hgt > 0 ? hgt * rnd.nextDouble() : 0;
                pos = new Vec3(ca * rad, h, sa * rad);
                dir = new Vec3(ca, 0, sa);
            }
            case "disc" -> {
                double r = Math.sqrt(inn * inn + (rad * rad - inn * inn) * rnd.nextDouble());
                pos = new Vec3(ca * r, 0, sa * r);
                dir = new Vec3(ca, 0, sa);
            }
            case "column" -> {
                double r = inn + (rad - inn) * Math.sqrt(rnd.nextDouble());
                pos = new Vec3(ca * r, hgt * rnd.nextDouble(), sa * r);
                dir = new Vec3(ca, 0, sa);
            }
            case "sphere" -> {
                double u = rnd.nextDouble() * 2 - 1;
                double v = rnd.nextDouble() * Math.PI * 2;
                double s = Math.sqrt(Math.max(0, 1 - u * u));
                dir = new Vec3(s * Math.cos(v), u, s * Math.sin(v));
                double r = inn > 0 ? inn + (rad - inn) * Math.cbrt(rnd.nextDouble()) : rad;
                pos = dir.scale(r);
            }
            case "cone" -> {
                double open = Math.toRadians(angle) * Math.sqrt(rnd.nextDouble());
                double roll = rnd.nextDouble() * Math.PI * 2;
                dir = new Vec3(Math.cos(open), Math.sin(open) * Math.sin(roll), Math.sin(open) * Math.cos(roll));
                pos = dir.scale(len * rnd.nextDouble());
            }
            case "line" -> {
                pos = new Vec3(len * (t - 0.5), 0, 0);
                dir = new Vec3(1, 0, 0);
            }
            case "spiral" -> {
                double phase = (full ? Math.PI * 2 : a) * turns * t;
                pos = new Vec3(Math.cos(phase) * rad, hgt * t, Math.sin(phase) * rad);
                dir = new Vec3(Math.cos(phase), 0, Math.sin(phase));
            }
            case "sources" -> {
                if (sources.length == 0) {
                    pos = Vec3.ZERO;
                } else {
                    Vec3 base = sources[rnd.nextInt(sources.length)];
                    //  um pouco espalhado em volta do bloco de fonte (raio = "radius" da forma)
                    double r = rad * Math.sqrt(rnd.nextDouble());
                    double v = rnd.nextDouble() * Math.PI * 2;
                    pos = base.add(Math.cos(v) * r, 0, Math.sin(v) * r);
                }
                dir = new Vec3(0, 1, 0);
            }
            case "steps", "strikes" -> {
                double v = rnd.nextDouble() * Math.PI * 2;
                double r = rad * Math.sqrt(rnd.nextDouble());
                dir = new Vec3(Math.cos(v), 0, Math.sin(v));
                pos = sources.length == 0 ? Vec3.ZERO : sources[index % sources.length].add(dir.scale(r));
            }
            default -> {   // point
                pos = Vec3.ZERO;
                dir = new Vec3(0, 1, 0);
            }
        }
        if (yaw != 0F && !kind.equals("sources") && !kind.equals("steps") && !kind.equals("strikes")) {
            pos = spin(pos, yaw);
            dir = spin(dir, yaw);
        }
        return new Local(pos, dir);
    }

    /** Gira em torno do eixo "cima": x = frente, z = lado. */
    static Vec3 spin(Vec3 v, float degrees) {
        double c = Math.cos(Math.toRadians(degrees));
        double s = Math.sin(Math.toRadians(degrees));
        return new Vec3(v.x * c - v.z * s, v.y, v.x * s + v.z * c);
    }
}
