package com.oldstories.lab.cerebro;

import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

import com.google.gson.JsonArray;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;

/**
 * O que o cérebro sabe de cada golpe (docs/LAB_COMBATE.md 6.3): quando vem cada impacto depois do começo do golpe e
 * até onde ele pega.
 * <ul>
 *   <li><b>novato</b>: nada. Reage a "começou um golpe" sem saber quando vem o impacto.</li>
 *   <li><b>aprende</b>: começa com o que o lote trouxer (lutas anteriores, se houver) e aprende cada golpe que vê.</li>
 *   <li><b>decorou</b> e <b>oráculo</b>: o frame data do JSON, calculado pela conta (o Python escreve no lote, com o
 *       avanço das investidas já somado ao alcance). Golpe que a conta não modela vira aprendizado.</li>
 * </ul>
 * A chave é o nome do golpe como a escuta o dá (com o prefixo do lacaio, se houver), sem o "#impacto".
 */
public final class Conhecimento {
    /** Um impacto conhecido: ticks depois do começo do golpe e o alcance (centro a centro, blocos). */
    public record Impacto(int t, double alcance) {}

    /** Um golpe conhecido; {@code vistos} conta as vezes em que foi aprendido em luta. */
    public static final class Golpe {
        final List<Impacto> impactos = new ArrayList<>();
        int vistos;
        boolean doJson;

        public List<Impacto> impactos() {
            return impactos;
        }
    }

    private final Map<String, Golpe> golpes = new LinkedHashMap<>();
    private final boolean aprende;

    public Conhecimento(boolean aprende) {
        this.aprende = aprende;
    }

    public static String chave(String golpeOuImpacto) {
        String s = golpeOuImpacto;
        int i = s.indexOf('#');
        if (i >= 0) s = s.substring(0, i);
        i = s.indexOf('/');
        if (i >= 0) s = s.substring(0, i);
        return s;
    }

    /** Lê o conhecimento do lote: {@code {"golpe": [{"t": 8, "alcance": 1.6}, ...]}}. */
    public void carregar(JsonObject o, boolean doJson) {
        if (o == null) return;
        for (Map.Entry<String, JsonElement> e : o.entrySet()) {
            Golpe g = golpes.computeIfAbsent(e.getKey(), k -> new Golpe());
            g.doJson |= doJson;
            for (JsonElement i : e.getValue().getAsJsonArray()) {
                JsonObject io = i.getAsJsonObject();
                g.impactos.add(new Impacto(io.get("t").getAsInt(),
                        io.has("alcance") ? io.get("alcance").getAsDouble() : 0.0));
            }
            if (!doJson) g.vistos++;
        }
    }

    /** O círculo desenhado no chão: quando bate e até onde, à vista de todos (até de quem não conhece o mob). */
    public void circulo(String nome, int t, double raio) {
        Golpe g = golpes.computeIfAbsent(chave(nome), k -> new Golpe());
        g.impactos.clear();
        g.impactos.add(new Impacto(t, raio));
        g.doJson = true;
    }

    public Golpe get(String golpe) {
        return golpes.get(chave(golpe));
    }

    /**
     * Aprende com um impacto visto: {@code dt} ticks depois do começo do golpe, com o alvo a {@code dist} (centro a
     * centro). Se acertou, o alcance é pelo menos essa distância; se errou por alcance, é menos (não estreita).
     */
    public void aprender(String impacto, int dt, double dist, boolean acertou) {
        if (!aprende || dt < 0) return;
        Golpe g = golpes.computeIfAbsent(chave(impacto), k -> new Golpe());
        if (g.doJson) return;   // quem decorou não precisa
        Impacto perto = null;
        for (Impacto i : g.impactos) {
            if (Math.abs(i.t() - dt) <= 2) {
                perto = i;
                break;
            }
        }
        double alcance = acertou ? dist + 0.3 : 0.0;
        if (perto == null) {
            g.impactos.add(new Impacto(dt, alcance));
            g.impactos.sort((a, b) -> Integer.compare(a.t(), b.t()));
        } else if (alcance > perto.alcance()) {
            g.impactos.set(g.impactos.indexOf(perto), new Impacto(perto.t(), alcance));
        }
        g.vistos++;
    }

    public JsonObject json() {
        JsonObject o = new JsonObject();
        golpes.forEach((k, g) -> {
            if (g.doJson) return;
            JsonArray a = new JsonArray();
            for (Impacto i : g.impactos) {
                JsonObject io = new JsonObject();
                io.addProperty("t", i.t());
                io.addProperty("alcance", Math.round(i.alcance() * 100) / 100.0);
                a.add(io);
            }
            o.add(k, a);
        });
        return o;
    }
}
