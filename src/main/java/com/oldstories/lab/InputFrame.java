package com.oldstories.lab;

import com.google.gson.JsonObject;

/**
 * A entrada de um tick do jogador (docs/LAB_COMBATE.md 4.5): o que o cérebro do bot produz, o que o gravador captura
 * de uma pessoa e o que um replay injeta. Gente e bot ficam trocáveis neste ponto.
 *
 * <p>No JSON, as teclas ausentes valem falso, {@code skill} ausente vale -1 e {@code yaw}/{@code pitch} ausentes
 * mantêm a rotação do quadro anterior (o leitor resolve isso, ver {@link #fromJson}).
 *
 * @param skill slot da barra de skills apertado neste tick, ou -1
 * @param combat liga ({@code 1}) ou desliga ({@code 0}) o modo de combate neste tick; -1 não mexe
 * @param attack o botão de ataque está apertado (corpo a corpo: clique = golpe, segurar = pesado)
 * @param block o botão de usar está apertado (o escudo da mão secundária levantado)
 */
public record InputFrame(int tick, boolean up, boolean down, boolean left, boolean right, boolean jump,
                         boolean sneak, boolean sprint, float yaw, float pitch, int skill, boolean dodge, int combat,
                         boolean attack, boolean block, int item) {

    /** Sem os botões do corpo a corpo (o mago e os roteiros de antes). */
    public InputFrame(int tick, boolean up, boolean down, boolean left, boolean right, boolean jump, boolean sneak,
                      boolean sprint, float yaw, float pitch, int skill, boolean dodge, int combat) {
        this(tick, up, down, left, right, jump, sneak, sprint, yaw, pitch, skill, dodge, combat, false, false, -1);
    }

    /** O mesmo quadro com os botões do corpo a corpo. */
    public InputFrame withMelee(boolean attack, boolean block) {
        return new InputFrame(tick, up, down, left, right, jump, sneak, sprint, yaw, pitch, skill, dodge, combat,
                attack, block, item);
    }

    /** O mesmo quadro usando o item da barra {@code slot} (0 a 8; seleciona e segura o botão direito; -1 = nada). */
    public InputFrame withItem(int slot) {
        return new InputFrame(tick, up, down, left, right, jump, sneak, sprint, yaw, pitch, skill, dodge, combat,
                attack, block, slot);
    }

    public static InputFrame idle(int tick, float yaw, float pitch) {
        return new InputFrame(tick, false, false, false, false, false, false, false, yaw, pitch, -1, false, -1);
    }

    /** Lê um quadro; rotação ausente herda do quadro anterior ({@code previous} pode ser nulo). */
    public static InputFrame fromJson(JsonObject o, int tick, InputFrame previous) {
        float yaw = o.has("yaw") ? o.get("yaw").getAsFloat() : previous == null ? 0F : previous.yaw();
        float pitch = o.has("pitch") ? o.get("pitch").getAsFloat() : previous == null ? 0F : previous.pitch();
        return new InputFrame(tick, flag(o, "up"), flag(o, "down"), flag(o, "left"), flag(o, "right"),
                flag(o, "jump"), flag(o, "sneak"), flag(o, "sprint"), yaw, pitch,
                o.has("skill") ? o.get("skill").getAsInt() : -1, flag(o, "dodge"),
                o.has("combat") ? (o.get("combat").getAsBoolean() ? 1 : 0) : -1, flag(o, "attack"),
                flag(o, "block"), o.has("item") ? o.get("item").getAsInt() : -1);
    }

    private static boolean flag(JsonObject o, String key) {
        return o.has(key) && o.get(key).getAsBoolean();
    }

    public JsonObject toJson() {
        JsonObject o = new JsonObject();
        o.addProperty("t", tick);
        if (item >= 0) o.addProperty("item", item);
        if (up) o.addProperty("up", true);
        if (down) o.addProperty("down", true);
        if (left) o.addProperty("left", true);
        if (right) o.addProperty("right", true);
        if (jump) o.addProperty("jump", true);
        if (sneak) o.addProperty("sneak", true);
        if (sprint) o.addProperty("sprint", true);
        o.addProperty("yaw", yaw);
        o.addProperty("pitch", pitch);
        if (skill >= 0) o.addProperty("skill", skill);
        if (dodge) o.addProperty("dodge", true);
        if (combat >= 0) o.addProperty("combat", combat == 1);
        if (attack) o.addProperty("attack", true);
        if (block) o.addProperty("block", true);
        return o;
    }
}
