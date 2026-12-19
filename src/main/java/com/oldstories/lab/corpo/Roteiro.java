package com.oldstories.lab.corpo;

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
import com.oldstories.lab.InputFrame;

/**
 * Um roteiro da suíte de conformidade (docs/LAB_COMBATE.md 4.8): arena, ponto de partida, personagem, a sequência
 * de {@link InputFrame} e os eventos externos. O Python (art/forge/lab/corpo.py) escreve o roteiro já expandido
 * (um quadro por tick); aqui só se lê.
 *
 * @param fills    blocos da arena, relativos à origem: {@code [x1, y1, z1, x2, y2, z2, bloco]}
 * @param start    ponto de partida relativo à origem (centro do pé)
 * @param settle   ticks parados antes do quadro 0, para o corpo assentar no chão
 * @param tail     ticks parados depois do último quadro, para medir o pouso
 */
public record Roteiro(String id, List<Fill> fills, double[] start, float startYaw, String classId, int level,
                      List<InputFrame> frames, List<Event> events, int settle, int tail) {

    public record Fill(int x1, int y1, int z1, int x2, int y2, int z2, String block) {}

    /**
     * Um evento externo no tick {@code t} (contado do quadro 0, na fase dos mobs). Tipos:
     * {@code golpe} (dano pelo {@code hurt} real e o empurrão do {@code applyPush} dos mobs, vindo de um atacante
     * na posição relativa {@code de}), {@code mob} (põe um mob parado na posição relativa {@code pos}).
     */
    public record Event(int t, String type, JsonObject data) {}

    public int length() {
        return frames.size();
    }

    public static Roteiro read(Path file) throws IOException {
        try (Reader reader = Files.newBufferedReader(file, StandardCharsets.UTF_8)) {
            return parse(JsonParser.parseReader(reader).getAsJsonObject());
        }
    }

    public static Roteiro parse(JsonObject o) {
        List<Fill> fills = new ArrayList<>();
        JsonObject arena = o.getAsJsonObject("arena");
        for (JsonElement e : arena.getAsJsonArray("blocos")) {
            JsonArray a = e.getAsJsonArray();
            fills.add(new Fill(a.get(0).getAsInt(), a.get(1).getAsInt(), a.get(2).getAsInt(), a.get(3).getAsInt(),
                    a.get(4).getAsInt(), a.get(5).getAsInt(), a.get(6).getAsString()));
        }
        JsonObject inicio = o.getAsJsonObject("inicio");
        double[] start = {inicio.get("x").getAsDouble(), inicio.get("y").getAsDouble(), inicio.get("z").getAsDouble()};
        float yaw = inicio.has("yaw") ? inicio.get("yaw").getAsFloat() : 0F;
        JsonObject personagem = o.has("personagem") ? o.getAsJsonObject("personagem") : new JsonObject();
        String classId = personagem.has("classe") ? personagem.get("classe").getAsString() : "oldstories:mage";
        int level = personagem.has("nivel") ? personagem.get("nivel").getAsInt() : 1;
        List<InputFrame> frames = new ArrayList<>();
        InputFrame previous = InputFrame.idle(-1, yaw, 0F);
        int tick = 0;
        for (JsonElement e : o.getAsJsonArray("quadros")) {
            InputFrame frame = InputFrame.fromJson(e.getAsJsonObject(), tick++, previous);
            frames.add(frame);
            previous = frame;
        }
        List<Event> events = new ArrayList<>();
        if (o.has("eventos")) {
            for (JsonElement e : o.getAsJsonArray("eventos")) {
                JsonObject ev = e.getAsJsonObject();
                events.add(new Event(ev.get("t").getAsInt(), ev.get("tipo").getAsString(), ev));
            }
        }
        int settle = o.has("assentar") ? o.get("assentar").getAsInt() : 20;
        int tail = o.has("cauda") ? o.get("cauda").getAsInt() : 20;
        return new Roteiro(o.get("id").getAsString(), fills, start, yaw, classId, level, frames, events, settle, tail);
    }

    /** O quadro do tick k, ou parado (mantendo a última rotação) fora da sequência. */
    public InputFrame frame(int k) {
        if (k >= 0 && k < frames.size()) {
            return frames.get(k);
        }
        InputFrame last = frames.isEmpty() ? InputFrame.idle(k, startYaw, 0F) : frames.get(frames.size() - 1);
        return InputFrame.idle(k, k < 0 ? startYaw : last.yaw(), k < 0 ? 0F : last.pitch());
    }
}
