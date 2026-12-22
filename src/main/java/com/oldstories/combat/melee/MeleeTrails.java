package com.oldstories.combat.melee;

import java.util.Optional;

import com.oldstories.fx.FxNet;

import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.phys.Vec3;

/**
 * O rastro da arma (docs/COMBATE_CORPO_A_CORPO.md 10 e 15.6): a camada {@code blade} da forja de efeitos, presa à mão do
 * jogador ({@code player:main} ou {@code player:off}). O cliente ({@code MeleeHandFrames}) desenha a faixa do peito na
 * direção da ponta da arma até o alcance do golpe, dentro do ângulo da forma, e só grava no ativo; nas estocadas (linha),
 * uma faixa da largura do golpe que avança até o alcance.
 *
 * <p>Quem vê o jogador recebe do servidor no começo do ativo; o próprio jogador toca no cliente, no ativo da máquina
 * dele (a animação dele anda à frente do servidor, e o rastro do servidor chegaria atrasado, pegando a volta da arma).
 */
public final class MeleeTrails {
    private MeleeTrails() {}

    public static final String MAIN_HAND = "player:main";
    public static final String OFF_HAND = "player:off";
    /** O ponto que corre pela lâmina no preparo de um golpe carregado (o brilho). */
    public static final String GLINT_MAIN = "player:glint_main";
    public static final String GLINT_OFF = "player:glint_off";

    /**
     * A direção da lâmina no espaço do modelo do item, a partir do punho (no cliente, {@code MeleeHandFrames}): o
     * sprite de mão tem a lâmina na diagonal, do cabo embaixo à esquerda à ponta em cima à direita.
     */
    public static final Vec3 BLADE = new Vec3(1, 1, 0).normalize();

    /** Do centro do jogador até o punho, mais ou menos, no golpe (blocos). */
    public static final double HAND = 0.4;

    /** O comprimento do rastro (blocos, a partir da mão): até onde o golpe acerta, no mínimo o da arma. */
    public static double length(WeaponFamily family, WeaponFamily.Move move) {
        double arma = family.trail().map(WeaponFamily.Trail::length).orElse(1F);
        return Math.max(arma, move.shape().reach() - HAND);
    }

    /** O ponto do osso que o pacote leva (a ponta do rastro, em pixels no espaço do item). */
    public static Vec3 tip(WeaponFamily family, WeaponFamily.Move move) {
        return BLADE.scale(length(family, move) * 16.0);
    }

    /**
     * O golpe de uma skill para o rastro: bate no tick {@code strikeAt} da animação, com a forma da arma (as estocadas
     * são linha) no alcance e no ângulo da skill.
     */
    public static WeaponFamily.Move skillMove(WeaponFamily family, int strikeAt, float range, float angle) {
        WeaponFamily.Shape heavy = family.heavy().shape();
        boolean thrust = family.combo().get(0).shape().type().equals("line");
        WeaponFamily.Shape shape = new WeaponFamily.Shape(thrust ? "line" : "arc", angle, range,
                thrust ? family.combo().get(0).shape().width() : heavy.width(), 2F, 0F);
        return new WeaponFamily.Move("", strikeAt, 2, 1, 100F, shape, 1, 0F, -1, WeaponFamily.MoveEffect.NONE, 1,
                Optional.empty(), 1F, false);
    }

    static void play(ServerPlayer player, MeleeMachine.Swing swing, boolean offhand) {
        WeaponFamily.Trail trail = swing.family().trail().orElse(null);
        if (trail == null || !(player.level() instanceof ServerLevel server)) {
            return;
        }
        FxNet.playOnBoneToOthers(server, trail.fx(), player, offhand ? OFF_HAND : MAIN_HAND,
                tip(swing.family(), swing.move()), player.getLookAngle(), 0F);
    }
}
