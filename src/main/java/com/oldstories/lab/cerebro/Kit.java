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
 * @param escudo      golpe básico ({@code tipo = "golpe"}, slot -1): o personagem leva escudo na mão secundária. No
 *                    golpe, {@code conjuracao} é o compromisso do primeiro golpe (preparo + ativo + cancel_at) e
 *                    {@code recarga} a carga do pesado (docs/COMBATE_CORPO_A_CORPO.md 11)
 */
public record Kit(int slot, String tipo, double alcance, double dano, double porInt, double power, double mana,
                  int recarga, int conjuracao, double velocidade, boolean escudo) {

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
                    o.has("escudo") && o.get("escudo").getAsBoolean()));
        }
        return out;
    }

    public double danoCom(int inteligencia, double poderMagico) {
        return dano + porInt * inteligencia + power / 100.0 * poderMagico;
    }

    public boolean ofensiva() {
        return dano > 0 || porInt > 0 || power > 0;
    }

    private static double num(JsonObject o, String k, double d) {
        return o.has(k) ? o.get(k).getAsDouble() : d;
    }
}
