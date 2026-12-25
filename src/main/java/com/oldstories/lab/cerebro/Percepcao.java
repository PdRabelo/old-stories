package com.oldstories.lab.cerebro;

import java.util.ArrayDeque;
import java.util.ArrayList;
import java.util.Iterator;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Random;

import javax.annotation.Nullable;

import com.oldstories.lab.corpo.BotPlayer;

import net.minecraft.util.Mth;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.level.ClipContext;
import net.minecraft.world.phys.HitResult;
import net.minecraft.world.phys.Vec3;

/**
 * A percepção (docs/LAB_COMBATE.md 6.2): só o que a tela mostraria, quando a tela mostraria.
 * <ul>
 *   <li><b>Posição atrasada:</b> o cliente desenha o mob interpolado em 3 passos ({@code LivingEntity.lerpSteps}),
 *       a partir de um pacote que sai do servidor no fim do tick e anda meio ping. O cérebro vê a foto de
 *       {@code 3 + meia rede} ticks atrás.</li>
 *   <li><b>Começo do golpe:</b> a animação vai pelos dados da entidade ({@code DATA_ACTION}), mandados no fim do tick
 *       em que o golpe começou: chega 1 tick depois, mais meia rede, mais a saliência.</li>
 *   <li><b>Campo de visão:</b> 70° na vertical, ~102° na horizontal (16:9), em volta de para onde o bot olha.</li>
 *   <li><b>Oclusão:</b> linha de visão dos olhos ao centro do mob, pelos blocos.</li>
 *   <li><b>Fora da tela:</b> o golpe é ouvido (até 16 blocos), com erro de direção de até ±30°; a posição fica a última
 *       vista.</li>
 *   <li><b>Distância:</b> com erro proporcional a ela, que muda devagar (a cada 10 ticks).</li>
 * </ul>
 * O oráculo vê tudo sem atraso (o tick anterior, que é o mais novo que existe quando o cliente pensa).
 */
public final class Percepcao {
    static final double FOV_V = 70.0;
    static final double FOV_H = 2.0 * Math.toDegrees(Math.atan(Math.tan(Math.toRadians(FOV_V / 2.0)) * 16.0 / 9.0));
    static final double OUVE_ATE = 16.0;
    static final int LERP = 3;

    record Foto(int k, Vec3 pos, Vec3 vel, float largura, float altura, boolean vivo, boolean visivel) {}

    /** Um começo de golpe: quando começou no servidor, quando o bot percebe, e se viu ou só ouviu. */
    static final class Golpe {
        final LivingEntity mob;
        final String nome;
        final int inicio;
        final int percebidoEm;
        int atraso;                     // o quanto o jogador já viu o golpe travar (os impactos vêm depois)
        boolean visto;
        boolean ouvido;
        @Nullable Vec3 direcaoOuvida;
        @Nullable Vec3 centro;          // o ponto da área no chão (habilidade); nulo = o golpe sai do mob

        @Nullable Vec3 linhaA;          // o risco no chão: o golpe pega perto do segmento, e o escudo não segura
        @Nullable Vec3 linhaB;
        boolean onda;                   // vem voando (ou rachando o chão) do mob: o escudo segura

        Golpe(LivingEntity mob, String nome, int inicio, int percebidoEm) {
            this.mob = mob;
            this.nome = nome;
            this.inicio = inicio;
            this.percebidoEm = percebidoEm;
        }
    }

    private static final class Visto {
        final ArrayDeque<Foto> fotos = new ArrayDeque<>();
        double erro;
        int erroAte = -1;
        @Nullable Foto ultimaVista;
    }

    private final Params p;
    private final Random rnd;
    private final Map<LivingEntity, Visto> mobs = new LinkedHashMap<>();
    private final List<Golpe> pendentes = new ArrayList<>();

    Percepcao(Params p, Random rnd) {
        this.p = p;
        this.rnd = rnd;
    }

    int atrasoPosicao() {
        return p.perfeito() ? 0 : LERP + p.meiaRede();
    }

    int atrasoGolpe() {
        return p.perfeito() ? 1 : 1 + p.meiaRede() + p.saliencia();
    }

    /** A foto do estado do servidor no fim do tick {@code k} (o cérebro do tick k + 1 é quem chama). */
    void fotografar(int k, BotPlayer bot, List<LivingEntity> todos, float yaw, float pitch) {
        Vec3 olho = bot.bodyPos().add(0, bot.getEyeHeight(), 0);
        for (LivingEntity e : todos) {
            Visto v = mobs.computeIfAbsent(e, x -> new Visto());
            Foto antes = v.fotos.peekLast();
            Vec3 pos = e.position();
            Vec3 vel = antes == null ? Vec3.ZERO : pos.subtract(antes.pos());
            boolean vivo = e.isAlive() && !e.isRemoved();
            boolean visivel = vivo && (p.perfeito() || naTela(olho, yaw, pitch, e) && semBloco(bot, olho, e));
            Foto f = new Foto(k, pos, vel, e.getBbWidth(), e.getBbHeight(), vivo, visivel);
            v.fotos.addLast(f);
            while (v.fotos.size() > 60) v.fotos.removeFirst();
        }
    }

    static boolean naTela(Vec3 olho, float yaw, float pitch, LivingEntity e) {
        Vec3 c = e.position().add(0, e.getBbHeight() * 0.5, 0);
        double dx = c.x - olho.x;
        double dy = c.y - olho.y;
        double dz = c.z - olho.z;
        float yawPara = (float) (Mth.atan2(dz, dx) * Mth.RAD_TO_DEG) - 90F;
        float pitchPara = (float) -(Mth.atan2(dy, Math.sqrt(dx * dx + dz * dz)) * Mth.RAD_TO_DEG);
        // a caixa do mob tem tamanho: dá meia largura angular de folga
        double dist = Math.max(0.5, Math.sqrt(dx * dx + dz * dz));
        double folga = Math.toDegrees(Math.atan(e.getBbWidth() * 0.5 / dist));
        return Math.abs(Mth.degreesDifference(yaw, yawPara)) <= FOV_H / 2.0 + folga
                && Math.abs(pitchPara - pitch) <= FOV_V / 2.0 + folga;
    }

    public static boolean semBloco(BotPlayer bot, Vec3 olho, LivingEntity e) {
        Vec3 c = e.position().add(0, e.getBbHeight() * 0.5, 0);
        return bot.level().clip(new ClipContext(olho, c, ClipContext.Block.VISUAL, ClipContext.Fluid.NONE, bot))
                .getType() == HitResult.Type.MISS;
    }

    /** A foto que a tela mostra no tick {@code k} do cérebro; nula se o mob nunca foi visto. */
    @Nullable
    Foto foto(LivingEntity e, int k) {
        Visto v = mobs.get(e);
        if (v == null || v.fotos.isEmpty()) return null;
        int alvo = k - 1 - atrasoPosicao();
        Foto achada = null;
        Iterator<Foto> it = v.fotos.descendingIterator();
        while (it.hasNext()) {
            Foto f = it.next();
            if (f.k() <= alvo) {
                achada = f;
                break;
            }
        }
        if (achada == null) achada = v.fotos.peekFirst();
        if (achada.visivel()) v.ultimaVista = achada;
        return achada;
    }

    /** Onde o bot acha que o mob está: a foto vista mais recente, com o erro de distância. Nula se nunca viu. */
    @Nullable
    Vec3 posicao(LivingEntity e, int k, Vec3 olhoBot) {
        Foto f = foto(e, k);
        Visto v = mobs.get(e);
        if (f == null || v == null) return null;
        Foto base = f.visivel() ? f : v.ultimaVista;
        if (base == null) return null;
        if (p.perfeito() || p.distErro() <= 0) return base.pos();
        if (k >= v.erroAte) {
            v.erro = rnd.nextGaussian() * p.distErro();
            v.erroAte = k + 10;
        }
        Vec3 d = base.pos().subtract(olhoBot.x, base.pos().y, olhoBot.z);
        return new Vec3(olhoBot.x + d.x * (1 + v.erro), base.pos().y, olhoBot.z + d.z * (1 + v.erro));
    }

    boolean visivel(LivingEntity e, int k) {
        Foto f = foto(e, k);
        return f != null && f.visivel();
    }

    Vec3 velocidade(LivingEntity e, int k) {
        Foto f = foto(e, k);
        return f == null ? Vec3.ZERO : f.vel();
    }

    /** O começo de um golpe no servidor, no tick {@code k} da luta. */
    void golpeComecou(LivingEntity mob, String nome, int k) {
        pendentes.add(new Golpe(mob, nome, k, k + atrasoGolpe()));
    }

    void areaComecou(LivingEntity mob, String nome, Vec3 centro, int k) {
        Golpe g = new Golpe(mob, nome, k, k + atrasoGolpe());
        g.centro = centro;
        pendentes.add(g);
    }

    void linhaRiscada(LivingEntity mob, String nome, Vec3 a, Vec3 b, boolean onda, int k) {
        Golpe g = new Golpe(mob, nome, k, k + atrasoGolpe());
        g.onda = onda;
        g.linhaA = a;
        g.linhaB = b;
        pendentes.add(g);
    }

    /** Os golpes que o bot percebe neste tick (viu ou ouviu). */
    List<Golpe> percebidos(int k, BotPlayer bot) {
        List<Golpe> out = new ArrayList<>();
        Vec3 pos = bot.bodyPos();
        for (Iterator<Golpe> it = pendentes.iterator(); it.hasNext();) {
            Golpe g = it.next();
            if (g.percebidoEm > k) continue;
            it.remove();
            Visto v = mobs.get(g.mob);
            Foto f = null;
            if (v != null) {
                for (Foto x : v.fotos) {
                    if (x.k() <= g.inicio) f = x;
                }
            }
            if (p.perfeito() || f != null && f.visivel()) {
                g.visto = true;
            } else if (g.mob.distanceTo(bot) <= OUVE_ATE) {
                g.ouvido = true;
                double ang = Math.atan2(g.mob.getZ() - pos.z, g.mob.getX() - pos.x)
                        + Math.toRadians((rnd.nextDouble() * 2 - 1) * 30.0);
                g.direcaoOuvida = new Vec3(Math.cos(ang), 0, Math.sin(ang));
            } else {
                continue;
            }
            out.add(g);
        }
        return out;
    }

    void esquecer(LivingEntity e) {
        mobs.remove(e);
    }
}
