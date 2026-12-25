package com.oldstories.lab.cerebro;

import com.google.gson.JsonObject;

/**
 * Os parâmetros de um cérebro (docs/LAB_COMBATE.md 6.5 e 6.7), já sorteados pelo Python dentro da faixa do nível
 * ({@code art/forge/lab/cerebro.py}). O Java não sorteia faixa: recebe valores e fica determinístico pela semente. A
 * sensibilidade (6.8) é rodar o mesmo lote com os extremos e o meio de cada faixa.
 *
 * @param nivel        rótulo do nível (novato, medio, bom, oraculo), só para a telemetria
 * @param memoria      novato, aprende, decorou ou oraculo (6.3)
 * @param estilo       kiter, kite (só o corpo a corpo: abusa do alcance), colado, esquivador, trocador, punidor,
 *                     terreno ou caotico (6.4)
 * @param reacaoMs     mediana da reação simples a um estímulo (lognormal)
 * @param reacaoDisp   dispersão da lognormal (desvio do logaritmo)
 * @param hickMs       custo de cada bit de escolha (lei de Hick): RT = reação + hick·(log2(n + 1) − 1)
 * @param giroGps      velocidade máxima da câmera (graus por segundo)
 * @param giroAcel     aceleração máxima da câmera (graus por segundo²)
 * @param fittsMs      custo de cada bit de dificuldade da mira (lei de Fitts): MT = fitts·log2(D/W + 1)
 * @param miraSigma    erro de mira (graus, desvio da normal) com o alvo parado
 * @param erro         chance de erro de execução em cada ação (direção errada, atraso, tecla dupla)
 * @param pingMs       ida e volta da rede; metade entra em cada sentido
 * @param distErro     erro relativo na estimativa de distância (desvio, fração da distância)
 * @param saliencia    ticks a mais para perceber o começo de um golpe (golpe pouco saliente); 0 = o padrão
 * @param decisaoMin   menor intervalo entre decisões (ticks)
 * @param decisaoMax   maior intervalo entre decisões (ticks)
 * @param combo        monta e colhe as reações entre skills (deixar Molhado para a Lança, no ar para o Esmagar)
 * @param reserva      fração da mana (ou stamina) que guarda para a defesa ou a fuga
 * @param ousadia      chance de ignorar a ameaça e seguir batendo (o "porra-louca" é ~0,7)
 * @param recuo        abaixo desta fração de vida, abre distância
 * @param beber        abaixo desta fração de vida, procura um momento para beber a poção de cura
 * @param sem          o que este jogador não faz (jogo restrito): esquiva, bloqueio, andar, defesa
 * @param perfeito     oráculo: sem atraso de percepção, sem reação, sem erro de mira nem de execução
 */
public record Params(String nivel, String memoria, String estilo, double reacaoMs, double reacaoDisp, double hickMs,
                     double giroGps, double giroAcel, double fittsMs, double miraSigma, double erro, double pingMs,
                     double distErro, int saliencia, int decisaoMin, int decisaoMax, boolean perfeito, boolean combo,
                     double reserva, double ousadia, double recuo, double beber, java.util.Set<String> sem) {

    public static Params parse(JsonObject o) {
        String memoria = str(o, "memoria", "aprende");
        boolean perfeito = "oraculo".equals(memoria) || o.has("perfeito") && o.get("perfeito").getAsBoolean();
        return new Params(str(o, "nivel", "medio"), memoria, str(o, "estilo", "kiter"),
                num(o, "reacao_ms", 320), num(o, "reacao_disp", 0.25), num(o, "hick_ms", 120),
                num(o, "giro_gps", 500), num(o, "giro_acel", 5000), num(o, "fitts_ms", 120),
                num(o, "mira_sigma", 3), num(o, "erro", 0.07), num(o, "ping_ms", 40), num(o, "dist_erro", 0.05),
                (int) num(o, "saliencia", 0), (int) num(o, "decisao_min", 2), (int) num(o, "decisao_max", 4),
                perfeito, o.has("combo") && o.get("combo").getAsBoolean(), num(o, "reserva", 0),
                num(o, "ousadia", 0), num(o, "recuo", 0), num(o, "beber", 0.45), nomes(o, "sem"));
    }

    private static java.util.Set<String> nomes(JsonObject o, String k) {
        java.util.Set<String> out = new java.util.HashSet<>();
        if (o.has(k)) o.getAsJsonArray(k).forEach(e -> out.add(e.getAsString()));
        return out;
    }

    /** Este jogador faz isto? (falso = o lote proibiu, para medir quanto a ferramenta vale) */
    public boolean faz(String coisa) {
        return !sem.contains(coisa);
    }

    /** Ticks de rede num sentido (metade do ping, arredondada para baixo). */
    public int meiaRede() {
        return perfeito ? 0 : (int) Math.floor(pingMs / 2.0 / 50.0);
    }

    private static String str(JsonObject o, String k, String d) {
        return o.has(k) ? o.get(k).getAsString() : d;
    }

    private static double num(JsonObject o, String k, double d) {
        return o.has(k) ? o.get(k).getAsDouble() : d;
    }
}
