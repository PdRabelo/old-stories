package com.oldstories.lab.luta;

import java.io.IOException;
import java.io.Reader;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.List;

import com.google.gson.JsonArray;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;
import com.oldstories.lab.Lab;
import com.oldstories.lab.corpo.CorpoRun;
import com.oldstories.lab.corpo.Roteiro;

import net.minecraft.core.BlockPos;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.phys.Vec3;

/**
 * Uma arena da F3 (docs/LAB_COMBATE.md 5.3), escrita pelo Python ({@code art/forge/lab/arenas.py}) em
 * {@code <lab>/arenas/<id>.json}. Tudo é relativo à origem da vaga; o pé fica em y = 0 no chão padrão.
 *
 * @param bot    onde o bot começa
 * @param mobs   onde cada mob do encontro nasce (o primeiro é o principal; os outros, o bando)
 * @param points o percurso do andarilho
 * @param center o centro do terreno jogável (o fujão roda em volta dele)
 * @param radius o meio lado do terreno jogável, até a parede
 */
public record Arena(String id, List<Roteiro.Fill> fills, Vec3 bot, List<Vec3> mobs, List<Vec3> points, Vec3 center,
                    double radius) {

    public static Path file(String id) {
        return Lab.dir().resolve("arenas").resolve(id + ".json");
    }

    public static Arena read(String id) throws IOException {
        try (Reader reader = Files.newBufferedReader(file(id), StandardCharsets.UTF_8)) {
            return parse(JsonParser.parseReader(reader).getAsJsonObject());
        }
    }

    public static Arena parse(JsonObject o) {
        List<Roteiro.Fill> fills = new ArrayList<>();
        for (JsonElement e : o.getAsJsonArray("blocos")) {
            JsonArray a = e.getAsJsonArray();
            fills.add(new Roteiro.Fill(a.get(0).getAsInt(), a.get(1).getAsInt(), a.get(2).getAsInt(),
                    a.get(3).getAsInt(), a.get(4).getAsInt(), a.get(5).getAsInt(), a.get(6).getAsString()));
        }
        List<Vec3> mobs = new ArrayList<>();
        for (JsonElement e : o.getAsJsonArray("mobs")) {
            mobs.add(vec(e.getAsJsonArray()));
        }
        List<Vec3> points = new ArrayList<>();
        if (o.has("pontos")) {
            for (JsonElement e : o.getAsJsonArray("pontos")) {
                points.add(vec(e.getAsJsonArray()));
            }
        }
        return new Arena(o.get("id").getAsString(), fills, vec(o.getAsJsonArray("bot")), mobs, points,
                vec(o.getAsJsonArray("centro")), o.get("raio").getAsDouble());
    }

    private static Vec3 vec(JsonArray a) {
        return new Vec3(a.get(0).getAsDouble(), a.get(1).getAsDouble(), a.get(2).getAsDouble());
    }

    /** Limpa a caixa da vaga e põe os blocos (a vaga já está segura e pronta, ver {@code LabArena}). */
    public void build(ServerLevel level, BlockPos origin) {
        CorpoRun.clearBox(level, origin, -CorpoRun.CLEAR_RADIUS, -8, -CorpoRun.CLEAR_RADIUS, CorpoRun.CLEAR_RADIUS,
                16, CorpoRun.CLEAR_RADIUS);
        CorpoRun.placeFills(level, origin, fills);
    }
}
