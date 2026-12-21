package com.oldstories.lab.cerebro;

import java.util.ArrayList;
import java.util.Collections;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.PriorityQueue;

import javax.annotation.Nullable;

import net.minecraft.core.BlockPos;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.tags.FluidTags;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.phys.Vec3;

/**
 * O caminho do bot (A* na grade de blocos da arena). O jogador vê o terreno, então o cérebro pode usá-lo: é o "eu vou
 * por ali, contornando o pilar" de qualquer pessoa. Sem isso, o bot andava em linha reta para onde queria ir e
 * empurrava a parede quando o mob estava atrás de uma quina (o Vigia da Cripta, visto pelo usuário na F4).
 *
 * <p>Um nó é o bloco dos pés. Fica de pé quem tem os pés e a cabeça livres (o jogador tem 1,8 de altura) e chão firme
 * embaixo, ou água (nada). Passos: as 8 direções, subindo até 1 bloco (pulo), descendo até 3 (queda sem dano), na
 * diagonal só sem cortar quina. Custo: distância, mais um pouco para subir, nadar e cair; a lava e o fogo ficam fora.
 * Destino inalcançável (dentro do mob, no fundo do buraco): vai até o nó mais perto dele.
 */
public final class Caminho {
    private static final int[][] DIRS = {{1, 0}, {-1, 0}, {0, 1}, {0, -1}, {1, 1}, {1, -1}, {-1, 1}, {-1, -1}};
    private static final int SOBE = 1;
    private static final int DESCE = 3;

    private Caminho() {}

    private record No(int x, int y, int z) {
        BlockPos pos() {
            return new BlockPos(x, y, z);
        }
    }

    private static final class Aberto implements Comparable<Aberto> {
        final No no;
        final double f;

        Aberto(No no, double f) {
            this.no = no;
            this.f = f;
        }

        @Override
        public int compareTo(Aberto o) {
            return Double.compare(f, o.f);
        }
    }

    static boolean livre(ServerLevel level, BlockPos p) {
        BlockState s = level.getBlockState(p);
        if (s.getFluidState().is(FluidTags.LAVA)) return false;
        return s.getCollisionShape(level, p).isEmpty();
    }

    static boolean agua(ServerLevel level, BlockPos p) {
        return level.getFluidState(p).is(FluidTags.WATER);
    }

    /** Dá para ficar com os pés neste bloco? */
    public static boolean dePe(ServerLevel level, int x, int y, int z) {
        BlockPos p = new BlockPos(x, y, z);
        if (!livre(level, p) || !livre(level, p.above())) return false;
        BlockPos baixo = p.below();
        return !livre(level, baixo) || agua(level, p) || agua(level, baixo);
    }

    /** A altura dos pés na coluna (x, z) perto de {@code y}: procura de y + 1 até y − 3. Nula se não há onde pisar. */
    @Nullable
    static Integer altura(ServerLevel level, int x, int z, int y) {
        for (int dy = SOBE; dy >= -DESCE; dy--) {
            if (dePe(level, x, y + dy, z)) return y + dy;
        }
        return null;
    }

    /**
     * O caminho de {@code de} até {@code para} (pontos do mundo), dentro do quadrado de meio lado {@code raio} em volta
     * de {@code centro}; a lista são os centros dos blocos, sem o primeiro (onde o bot já está). Vazio se ele já está
     * lá ou se não há caminho nenhum.
     */
    public static List<Vec3> achar(ServerLevel level, Vec3 de, Vec3 para, Vec3 centro, double raio, int maxNos) {
        int y0 = (int) Math.floor(de.y + 0.01);
        Integer ya = altura(level, (int) Math.floor(de.x), (int) Math.floor(de.z), y0);
        No inicio = new No((int) Math.floor(de.x), ya == null ? y0 : ya, (int) Math.floor(de.z));
        int gx = (int) Math.floor(para.x);
        int gz = (int) Math.floor(para.z);
        int gy = (int) Math.floor(para.y + 0.01);
        Map<No, Double> custo = new HashMap<>();
        Map<No, No> veio = new HashMap<>();
        PriorityQueue<Aberto> fila = new PriorityQueue<>();
        custo.put(inicio, 0.0);
        fila.add(new Aberto(inicio, h(inicio, gx, gy, gz)));
        No melhor = inicio;
        double melhorH = h(inicio, gx, gy, gz);
        int vistos = 0;
        while (!fila.isEmpty() && vistos < maxNos) {
            Aberto a = fila.poll();
            No n = a.no;
            double g = custo.get(n);
            if (a.f > g + h(n, gx, gy, gz) + 1.0E-9) continue;   // entrada velha
            vistos++;
            double hn = h(n, gx, gy, gz);
            if (hn < melhorH) {
                melhorH = hn;
                melhor = n;
            }
            if (n.x == gx && n.z == gz && Math.abs(n.y - gy) <= 1) {
                melhor = n;
                break;
            }
            for (int[] d : DIRS) {
                int nx = n.x + d[0];
                int nz = n.z + d[1];
                if (Math.abs(nx + 0.5 - centro.x) > raio || Math.abs(nz + 0.5 - centro.z) > raio) continue;
                Integer ny = altura(level, nx, nz, n.y);
                if (ny == null) continue;
                if (ny > n.y && !livre(level, new BlockPos(n.x, n.y + 2, n.z))) continue;   // pular pede o teto livre
                int topo = Math.max(n.y, ny);
                if (d[0] != 0 && d[1] != 0) {
                    // diagonal: as duas laterais livres na altura mais alta (sem cortar quina)
                    if (!livre(level, new BlockPos(n.x + d[0], topo, n.z)) || !livre(level, new BlockPos(n.x + d[0], topo + 1, n.z))
                            || !livre(level, new BlockPos(n.x, topo, n.z + d[1]))
                            || !livre(level, new BlockPos(n.x, topo + 1, n.z + d[1]))) continue;
                }
                No m = new No(nx, ny, nz);
                double passo = d[0] != 0 && d[1] != 0 ? 1.4142 : 1.0;
                if (ny > n.y) passo += 0.6;
                if (ny < n.y - 1) passo += 3.0 * (n.y - ny);      // cair 2 ou 3: só se não houver outro jeito (o poço prende)
                if (agua(level, m.pos())) passo += 1.5;
                double gm = g + passo;
                Double velho = custo.get(m);
                if (velho == null || gm < velho - 1.0E-9) {
                    custo.put(m, gm);
                    veio.put(m, n);
                    fila.add(new Aberto(m, gm + h(m, gx, gy, gz)));
                }
            }
        }
        List<Vec3> out = new ArrayList<>();
        for (No n = melhor; n != null && !n.equals(inicio); n = veio.get(n)) {
            out.add(new Vec3(n.x + 0.5, n.y, n.z + 0.5));
        }
        Collections.reverse(out);
        return out;
    }

    private static double h(No n, int gx, int gy, int gz) {
        return Math.hypot(n.x - gx, n.z - gz) + 0.5 * Math.abs(n.y - gy);
    }

    /**
     * A linha reta de {@code de} até {@code para} dá para andar? Amostra a cada meio bloco: cada coluna tem onde pisar,
     * sem subir mais de 1 nem cair mais de 3 em relação à anterior. É o "vou direto" do cérebro; se não der, vai pelo
     * caminho.
     */
    public static boolean reto(ServerLevel level, Vec3 de, Vec3 para) {
        double dx = para.x - de.x;
        double dz = para.z - de.z;
        double l = Math.hypot(dx, dz);
        int passos = (int) Math.ceil(l / 0.5);
        int y = (int) Math.floor(de.y + 0.01);
        for (int i = 1; i <= passos; i++) {
            double t = i / (double) passos;
            int x = (int) Math.floor(de.x + dx * t);
            int z = (int) Math.floor(de.z + dz * t);
            Integer ny = altura(level, x, z, y);
            if (ny == null || ny < y - 1) return false;     // queda maior que 1 bloco: melhor pelo caminho (o buraco prende)
            if (ny > y && !livre(level, new BlockPos(x, y + 2, z))) return false;
            y = ny;
        }
        return true;
    }
}
