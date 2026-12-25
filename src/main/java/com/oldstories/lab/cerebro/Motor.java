package com.oldstories.lab.cerebro;

import java.util.ArrayList;
import java.util.Iterator;
import java.util.List;
import java.util.Random;

import net.minecraft.util.Mth;

/**
 * O motor (docs/LAB_COMBATE.md 6.5): transforma a intenção em teclas e mouse com limites humanos.
 * <ul>
 *   <li><b>Reação:</b> lognormal pela mediana e dispersão do nível, mais a lei de Hick
 *       ({@code RT = reação + hick·(log2(n + 1) − 1)}, n = ameaças percebidas ao mesmo tempo); piso de 100 ms.</li>
 *   <li><b>Câmera:</b> velocidade angular máxima e aceleração; cada mira nova leva pelo menos o tempo da lei de Fitts
 *       ({@code MT = fitts·log2(D/W + 1)}, D = ângulo, W = largura angular do alvo).</li>
 *   <li><b>Mira:</b> erro normal de σ graus, que cresce com a velocidade angular do alvo; sorteado a cada mira nova e
 *       a cada 10 ticks.</li>
 *   <li><b>Tremor:</b> ±1 tick em cada ação agendada.</li>
 *   <li><b>Erro de execução:</b> esquiva para a direção errada ou atrasada; skill atrasada ou apertada duas vezes.</li>
 * </ul>
 * O oráculo não tem nada disso (só o giro da câmera, que é do corpo).
 */
final class Motor {
    enum Tipo { SKILL, ESQUIVA }

    /** Uma ação agendada para um tick; a esquiva leva as teclas de direção (frente, esquerda: −1, 0, 1). */
    static final class Acao {
        final Tipo tipo;
        int tick;
        final int slot;
        int frente;
        int esquerda;
        final String motivo;

        Acao(Tipo tipo, int tick, int slot, int frente, int esquerda, String motivo) {
            this.tipo = tipo;
            this.tick = tick;
            this.slot = slot;
            this.frente = frente;
            this.esquerda = esquerda;
            this.motivo = motivo;
        }

        /** Skill que sai na direção das teclas (o Piscar). */
        boolean comDirecao() {
            return tipo == Tipo.SKILL && (frente != 0 || esquerda != 0);
        }
    }

    private final Params p;
    private final Random rnd;
    final List<Acao> fila = new ArrayList<>();

    // câmera
    float yaw;
    float pitch;
    private float vel;               // graus por tick, do último passo
    private float alvoYaw;
    private float alvoPitch;
    private int miraTicks;           // ticks que a mira em curso ainda pode levar (Fitts)
    private float erroYaw;
    private float erroPitch;
    private int erroAte = -1;
    private float metaYaw;
    private float metaPitch;
    float maiorGiro;                 // o maior giro de um tick (graus), para a plausibilidade

    Motor(Params p, Random rnd, float yaw) {
        this.p = p;
        this.rnd = rnd;
        this.yaw = yaw;
        this.alvoYaw = yaw;
    }

    /** O tempo de reação (ticks) a um estímulo com {@code n} ameaças percebidas ao mesmo tempo. */
    int reacao(int n) {
        if (p.perfeito()) return 0;
        double rt = p.reacaoMs() * Math.exp(p.reacaoDisp() * rnd.nextGaussian())
                + p.hickMs() * (Math.log(n + 1) / Math.log(2) - 1.0);
        return (int) Math.round(Math.max(100.0, rt) / 50.0);
    }

    int tremor() {
        return p.perfeito() ? 0 : rnd.nextInt(3) - 1;
    }

    boolean erra() {
        return !p.perfeito() && rnd.nextDouble() < p.erro();
    }

    /** Agenda uma esquiva para o tick {@code t} (com tremor e o erro de execução). */
    /** Segura a esquiva que estava na fila para este golpe (ele travou). Verdadeiro se havia uma. */
    boolean cancelarEsquiva(String golpe) {
        return fila.removeIf(a -> a.tipo == Tipo.ESQUIVA && a.motivo != null && a.motivo.startsWith(golpe));
    }

    Acao esquivar(int t, int frente, int esquerda, String motivo) {
        int quando = t + tremor();
        if (erra()) {
            if (rnd.nextBoolean()) {
                quando += 2 + rnd.nextInt(3);                // atrasou
            } else {
                int d = rnd.nextInt(8);                        // direção errada
                int[][] dirs = {{1, 0}, {1, 1}, {0, 1}, {-1, 1}, {-1, 0}, {-1, -1}, {0, -1}, {1, -1}};
                frente = dirs[d][0];
                esquerda = dirs[d][1];
            }
        }
        Acao a = new Acao(Tipo.ESQUIVA, quando, -1, frente, esquerda, motivo);
        fila.add(a);
        return a;
    }

    /** Agenda uma skill (com tremor e o erro de execução: atraso ou tecla dupla). */
    void conjurar(int t, int slot, String motivo) {
        int quando = t + tremor();
        if (erra()) {
            if (rnd.nextBoolean()) {
                quando += 1 + rnd.nextInt(3);
            } else {
                fila.add(new Acao(Tipo.SKILL, quando + 1, slot, 0, 0, motivo + " (dupla)"));
            }
        }
        fila.add(new Acao(Tipo.SKILL, quando, slot, 0, 0, motivo));
    }

    /** Agenda uma skill que sai na direção das teclas (o Piscar): elas valem um tick antes, como na esquiva. */
    void fugir(int t, int slot, int frente, int esquerda, String motivo) {
        fila.add(new Acao(Tipo.SKILL, t + Math.max(0, tremor()), slot, frente, esquerda, motivo));
    }

    boolean temEsquivaAgendada() {
        for (Acao a : fila) if (a.tipo == Tipo.ESQUIVA) return true;
        return false;
    }

    boolean temSkillAgendada() {
        for (Acao a : fila) if (a.tipo == Tipo.SKILL) return true;
        return false;
    }

    /** As ações deste tick (tiradas da fila). */
    List<Acao> agora(int k) {
        List<Acao> out = new ArrayList<>();
        for (Iterator<Acao> it = fila.iterator(); it.hasNext();) {
            Acao a = it.next();
            if (a.tick <= k) {
                out.add(a);
                it.remove();
            }
        }
        return out;
    }

    /** A próxima ação com direção da fila, se for no tick {@code k} + 1 (as teclas valem um tick antes). */
    Acao esquivaEm(int k) {
        for (Acao a : fila) if ((a.tipo == Tipo.ESQUIVA || a.comDirecao()) && a.tick <= k) return a;
        return null;
    }

    /**
     * Mira em ({@code yaw}, {@code pitch}) num alvo de largura angular {@code largura} graus que gira a
     * {@code velAlvo} graus por tick. Um passo de câmera por tick.
     */
    void mirar(float yawAlvo, float pitchAlvo, double largura, double velAlvo, int k) {
        float dNovo = Math.abs(Mth.degreesDifference(alvoYaw, yawAlvo)) + Math.abs(pitchAlvo - alvoPitch);
        if (dNovo > 3F) {
            // mira nova: o tempo mínimo de Fitts para cobrir a distância
            double d = Math.abs(Mth.degreesDifference(yaw, yawAlvo)) + Math.abs(pitchAlvo - pitch);
            double w = Math.max(1.0, largura);
            double mt = p.perfeito() ? 0.0 : p.fittsMs() * Math.log(d / w + 1.0) / Math.log(2);
            miraTicks = (int) Math.ceil(mt / 50.0);
            erroAte = -1;
        }
        alvoYaw = yawAlvo;
        alvoPitch = pitchAlvo;
        if (!p.perfeito() && k >= erroAte) {
            double s = p.miraSigma() * (1.0 + Math.abs(velAlvo) * 20.0 / 90.0);   // velAlvo em graus por tick
            erroYaw = (float) (rnd.nextGaussian() * s);
            erroPitch = (float) (rnd.nextGaussian() * s * 0.6);
            erroAte = k + 10;
        }
        metaYaw = yawAlvo + erroYaw;
        metaPitch = Mth.clamp(pitchAlvo + erroPitch, -89F, 89F);
        float dy = Mth.degreesDifference(yaw, metaYaw);
        float dp = metaPitch - pitch;
        float resto = (float) Math.sqrt(dy * dy + dp * dp);
        float max = (float) (p.giroGps() / 20.0);
        float acel = (float) (p.giroAcel() / 400.0);
        float passo = Math.min(max, vel + acel);
        if (miraTicks > 0) {
            passo = Math.min(passo, Math.max(resto / miraTicks, 0.5F));
            miraTicks--;
        }
        passo = Math.min(passo, resto);
        if (resto > 1.0E-4F) {
            yaw += dy / resto * passo;
            pitch = Mth.clamp(pitch + dp / resto * passo, -89F, 89F);
        }
        vel = passo;
        maiorGiro = Math.max(maiorGiro, passo);
    }

    /** Quanto a câmera está fora de onde o bot acha que é o alvo (a meta, com o erro de mira), em graus. */
    float foraDoAlvo() {
        return Math.abs(Mth.degreesDifference(yaw, metaYaw)) + Math.abs(metaPitch - pitch);
    }
}
