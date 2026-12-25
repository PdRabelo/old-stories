package com.oldstories.lab.cerebro;

import java.util.ArrayList;
import java.util.List;

import com.google.gson.JsonArray;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;

/**
 * O kit da classe como o cérebro o usa (docs/LAB_COMBATE.md 6.6). O Python deriva cada skill do
 * {@code class/<classe>.json} e do {@code skill/<id>.json} (o tipo sai dos eventos: projétil, área em volta de si,
 * defesa, controle) e escreve no lote; dicas manuais em {@code art/forge/lab/kits/<classe>.json} só quando a derivação
 * não basta.
 *
 * @param slot        o slot da barra
 * @param tipo        projetil, area_propria, defesa ou controle
 * @param alcance     até onde a skill pega (blocos, da borda do mob ao jogador)
 * @param dano        dano base
 * @param porInt      dano a mais por ponto de INT
 * @param power       dano em % do Poder Mágico (as skills da árvore, docs/CLASSES_MAGO.md 3)
 * @param mana        custo
 * @param recarga     recarga própria (ticks)
 * @param conjuracao  tempo de conjuração (ticks; 0 = sai na hora)
 * @param velocidade  velocidade do projétil (blocos por tick), para mirar com antecipação
 * @param id          o nome da skill (a Barreira, o Piscar... os estados do Guerreiro se separam por ele)
 * @param stamina     custo em stamina
 * @param vida        custo em % da vida máxima
 * @param alcanceMin  a partir de que distância (borda a borda) vale usar (o salto, a investida)
 * @param travado     ticks em que o corpo fica na skill depois que ela sai
 * @param raio        raio da área no alvo (0 = não é área)
 * @param voo         ticks até o efeito chegar a um alvo no fim do alcance (projétil em arco)
 * @param aplica      os estados que a skill deixa no alvo
 * @param reage       dano a mais se o alvo estiver num destes estados (as reações: Esmagar, Lamaçal, Incêndio)
 * @param porteMax    até que porte de mob o controle dela pega ("" = todos)
 * @param escudo      golpe básico ({@code tipo = "golpe"}, slot -1): o personagem leva escudo na mão secundária. No
 *                    golpe, {@code conjuracao} é o compromisso do primeiro golpe (preparo + ativo + cancel_at) e
 *                    {@code recarga} a carga do pesado (docs/COMBATE_CORPO_A_CORPO.md 11)
 */
public record Kit(int slot, String tipo, double alcance, double dano, double porInt, double power, double mana,
                  int recarga, int conjuracao, double velocidade, boolean escudo, String id, double stamina,
                  double vida, double alcanceMin, int travado, double raio, int voo, java.util.Set<String> aplica,
                  java.util.Map<String, Double> reage, String porteMax) {

    public static List<Kit> parse(JsonArray a) {
        List<Kit> out = new ArrayList<>();
        if (a == null) {
            return out;
        }
        for (JsonElement e : a) {
            JsonObject o = e.getAsJsonObject();
            out.add(new Kit(o.get("slot").getAsInt(), o.get("tipo").getAsString(), num(o, "alcance", 4),
                    num(o, "dano", 0), num(o, "por_int", 0), num(o, "power", 0), num(o, "mana", 0),
                    (int) num(o, "recarga", 0),
                    (int) num(o, "conjuracao", 0), num(o, "velocidade", 0),
                    o.has("escudo") && o.get("escudo").getAsBoolean(),
                    o.has("id") ? o.get("id").getAsString().replace("oldstories:", "") : "", num(o, "stamina", 0),
                    num(o, "vida", 0), num(o, "alcance_min", 0), (int) num(o, "travado", 0), num(o, "raio", 0),
                    (int) num(o, "voo", 0), nomes(o, "aplica"), mapa(o, "reage"),
                    o.has("porte_max") ? o.get("porte_max").getAsString() : ""));
        }
        return out;
    }

    public double danoCom(int inteligencia, double poderMagico) {
        return dano + porInt * inteligencia + power / 100.0 * poderMagico;
    }

    public boolean ofensiva() {
        return dano > 0 || porInt > 0 || power > 0;
    }

    private static java.util.Set<String> nomes(JsonObject o, String k) {
        java.util.Set<String> out = new java.util.LinkedHashSet<>();
        if (o.has(k)) o.getAsJsonArray(k).forEach(e -> out.add(e.getAsString()));
        return out;
    }

    private static java.util.Map<String, Double> mapa(JsonObject o, String k) {
        java.util.Map<String, Double> out = new java.util.LinkedHashMap<>();
        if (o.has(k)) o.getAsJsonObject(k).entrySet().forEach(e -> out.put(e.getKey(), e.getValue().getAsDouble()));
        return out;
    }

    /** Precisa de mira: sai para onde a câmera olha. */
    public boolean mirada() {
        return switch (tipo) {
            case "area_propria", "defesa", "estado", "grito", "controle" -> false;
            default -> true;
        };
    }

    /** Cai no chão onde a câmera aponta (Bola de Fogo, Redemoinho, Salto): mira os pés. */
    public boolean noChao() {
        return "arco".equals(tipo) || "zona".equals(tipo) || "salto".equals(tipo);
    }

    private static double num(JsonObject o, String k, double d) {
        return o.has(k) ? o.get(k).getAsDouble() : d;
    }
}
