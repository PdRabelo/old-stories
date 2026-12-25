package com.oldstories.lab.luta;

import com.oldstories.lab.InputFrame;
import com.oldstories.lab.corpo.BotPlayer;
import com.oldstories.skill.SkillManager;

import net.minecraft.util.Mth;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.phys.Vec3;

/**
 * Os bots sem cérebro da F3 (docs/LAB_COMBATE.md 5.8). Medem a agência e os bugs do mob sem depender de
 * inteligência; o cérebro de verdade (percepção, reação, mira) é a F4. Eles leem o estado do servidor sem atraso: não
 * fingem ser gente, só exercitam o mob de jeitos fixos.
 * <ul>
 *   <li>{@code inerte}: parado, não ataca, não esquiva (a ameaça mínima);</li>
 *   <li>{@code parado}: parado, gira para o mob e conjura o kit do mago por prioridade fixa;</li>
 *   <li>{@code fujao}: corre em círculo em volta do centro da arena (semente par) ou anda de costas olhando o mob,
 *       deslizando pela parede (semente ímpar);</li>
 *   <li>{@code andarilho}: percorre os pontos da arena em ordem, pulando o que bater.</li>
 * </ul>
 */
public final class Cerebros {
    private Cerebros() {}

    public interface Cerebro {
        InputFrame next(FightRun fight, int k);

        /** A intenção do tick, para a telemetria. */
        String intent();

        /** Um golpe começou no servidor (tick {@code k} da luta). Só o cérebro da F4 usa: ele percebe com atraso. */
        default void golpeComecou(FightRun fight, LivingEntity mob, String golpe, int k) {}

        /**
         * Uma habilidade com círculo no chão começou: bate daqui a {@code windup} ticks a até {@code raio} de
         * {@code centro}. O círculo é desenhado no mundo, então todo jogador sabe até onde vai.
         */
        default void habilidadeComecou(FightRun fight, LivingEntity mob, String nome, net.minecraft.world.phys.Vec3 centro,
                                       double raio, int windup, int k) {}

        /**
         * O fio de um raio está no bot: trava em {@code travaEm} ticks (0 = travou agora) e dispara em
         * {@code disparaEm}. {@code adianta} &gt; 0: o fio corre na frente de quem anda.
         */
        default void raioMira(FightRun fight, LivingEntity mob, float adianta, int travaEm, int disparaEm, int k) {}

        /** Uma onda no ar ou no chão vem para perto do bot e passa por ele em {@code ticks}. */
        default void ondaSaiu(FightRun fight, LivingEntity mob, String nome, net.minecraft.world.phys.Vec3 de,
                              net.minecraft.world.phys.Vec3 dir, double alcance, double meia, int ticks, int k) {}

        /** O salto travou: cai em {@code onde} daqui a {@code ticks} e pega a até {@code raio} dali. */
        default void saltoMirou(FightRun fight, LivingEntity mob, String nome, net.minecraft.world.phys.Vec3 onde,
                                double raio, int ticks, int k) {}

        /** O golpe de arena: em {@code ticks} pega todos, menos quem estiver a até {@code seguro} blocos do mob. */
        default void golpeDeArena(FightRun fight, LivingEntity mob, String nome, double seguro, int ticks, int k) {}

        /** O feixe no bot: liga em {@code ligaEm}, apaga em {@code apagaEm}, gira a {@code giro} graus por segundo. */
        default void feixe(FightRun fight, LivingEntity mob, float giro, int ligaEm, int apagaEm, int k) {}

        /** O golpe em curso congelou por {@code ticks} no meio da armação: os impactos que faltam atrasam isso. */
        default void golpeTravou(FightRun fight, LivingEntity mob, String golpe, int ticks, int k) {}

        /** Um risco no chão, de {@code a} a {@code b}: fere a até {@code meia} blocos dele daqui a {@code ticks}. */
        default void linhaRiscada(FightRun fight, LivingEntity mob, String nome, net.minecraft.world.phys.Vec3 a,
                                  net.minecraft.world.phys.Vec3 b, double meia, int ticks, int k) {}

        /** O desfecho de um impacto no bot (para o cérebro que aprende). */
        default void impacto(FightRun fight, LivingEntity mob, String chave, String desfecho, int k) {}

        /** Eventos do cérebro desde a última leitura (a luta tira e grava). */
        default java.util.List<com.google.gson.JsonObject> eventos() {
            return java.util.List.of();
        }

        /** No fim da luta: o que o cérebro quer deixar no arquivo (o que aprendeu, números de plausibilidade). */
        default void fim(com.google.gson.JsonObject out) {}
    }

    public static Cerebro of(Luta luta) {
        if ("cerebro".equals(luta.bot())) {
            com.google.gson.JsonObject c = luta.cerebro();
            if (c == null) {
                throw new IllegalArgumentException("bot 'cerebro' sem o bloco 'cerebro' na luta " + luta.id());
            }
            return new com.oldstories.lab.cerebro.CerebroBot(c, com.oldstories.lab.cerebro.Kit.parse(luta.kit()),
                    luta.seed());
        }
        return of(luta.bot(), luta.seed());
    }

    public static Cerebro of(String kind, long seed) {
        return switch (kind) {
            case "inerte" -> new Inerte();
            case "parado" -> new Parado();
            case "fujao" -> new Fujao(seed % 2 == 0);
            case "andarilho" -> new Andarilho();
            default -> throw new IllegalArgumentException("bot desconhecido: " + kind
                    + " (inerte, parado, fujao, andarilho, cerebro)");
        };
    }

    public static float yawTo(Vec3 from, Vec3 to) {
        double dx = to.x - from.x;
        double dz = to.z - from.z;
        return (float) (Mth.atan2(dz, dx) * Mth.RAD_TO_DEG) - 90F;
    }

    public static float pitchTo(Vec3 eye, Vec3 to) {
        double dx = to.x - eye.x;
        double dy = to.y - eye.y;
        double dz = to.z - eye.z;
        return (float) -(Mth.atan2(dy, Math.sqrt(dx * dx + dz * dz)) * Mth.RAD_TO_DEG);
    }

    static InputFrame frame(int k, boolean up, boolean down, boolean left, boolean right, boolean jump,
                            boolean sprint, float yaw, float pitch, int skill, int combat) {
        return new InputFrame(k, up, down, left, right, jump, false, sprint, yaw, pitch, skill, false, combat);
    }

    /** Pula quando o corpo bate num degrau andando (o "auto-pulo" de quem segura W e aperta espaço). */
    public static boolean wantsJump(BotPlayer bot) {
        return bot.bodyHorizontalCollision() && bot.bodyOnGround() || bot.bodyInWater();
    }

    static final class Inerte implements Cerebro {
        @Override
        public InputFrame next(FightRun f, int k) {
            return InputFrame.idle(k, f.bot().bodyYaw(), 0F);
        }

        @Override
        public String intent() {
            return "parado";
        }
    }

    static final class Parado implements Cerebro {
        private String intent = "mira";

        @Override
        public InputFrame next(FightRun f, int k) {
            BotPlayer bot = f.bot();
            LivingEntity mob = f.nearestMob();
            float yaw = bot.bodyYaw();
            float pitch = 0F;
            int skill = -1;
            intent = "mira";
            if (mob != null) {
                Vec3 eye = bot.bodyPos().add(0, bot.getEyeHeight(), 0);
                Vec3 aim = mob.position().add(0, mob.getBbHeight() * 0.5, 0);
                yaw = yawTo(bot.bodyPos(), aim);
                pitch = pitchTo(eye, aim);
                double gap = Math.sqrt(bot.distanceToSqr(mob)) - mob.getBbWidth() / 2 - 0.3;
                if (k % 4 == 0 && !SkillManager.state(bot).isCasting()) {
                    // prioridade fixa: barreira com meia vida, explosão colado, projétil no alcance dele (6)
                    if (bot.getHealth() < bot.getMaxHealth() * 0.5F) {
                        skill = 2;
                        intent = "barreira";
                    } else if (gap <= 3.5) {
                        skill = 1;
                        intent = "explosao";
                    } else if (gap <= 6.5) {
                        skill = 0;
                        intent = "projetil";
                    }
                }
            }
            return frame(k, false, false, false, false, false, false, yaw, pitch, skill, 1);   // modo de combate ligado
        }

        @Override
        public String intent() {
            return intent;
        }
    }

    static final class Fujao implements Cerebro {
        private final boolean circle;
        private String intent;

        Fujao(boolean circle) {
            this.circle = circle;
            this.intent = circle ? "circulo" : "costas";
        }

        @Override
        public InputFrame next(FightRun f, int k) {
            BotPlayer bot = f.bot();
            Vec3 pos = bot.bodyPos();
            Vec3 center = f.worldCenter();
            double r = Math.max(4.0, Math.min(f.arena().radius() - 4.0, 12.0));
            boolean jump = wantsJump(bot);
            if (circle) {
                double ang = Math.atan2(pos.z - center.z, pos.x - center.x) + 0.6;
                Vec3 to = new Vec3(center.x + r * Math.cos(ang), pos.y, center.z + r * Math.sin(ang));
                return frame(k, true, false, false, false, jump, true, yawTo(pos, to), 0F, -1, -1);
            }
            // de costas: olha o mob e anda na mesma volta em torno do centro, com as teclas que mais se aproximam da
            // direção da volta (8 direções); assim não se encurrala no canto
            LivingEntity mob = f.nearestMob();
            float yaw = mob == null ? bot.bodyYaw() : yawTo(pos, mob.position());
            double ang = Math.atan2(pos.z - center.z, pos.x - center.x) + 0.6;
            double dx = center.x + r * Math.cos(ang) - pos.x;
            double dz = center.z + r * Math.sin(ang) - pos.z;
            double len = Math.max(1.0E-6, Math.hypot(dx, dz));
            dx /= len;
            dz /= len;
            double rad = yaw * Mth.DEG_TO_RAD;
            double fwd = dx * -Math.sin(rad) + dz * Math.cos(rad);    // o motor: frente = (-sen yaw, cos yaw)
            double left = dx * Math.cos(rad) + dz * Math.sin(rad);    // esquerda = (cos yaw, sen yaw)
            intent = fwd < -0.38 ? "costas" : "de lado";
            return frame(k, fwd > 0.38, fwd < -0.38, left > 0.38, left < -0.38, jump, false, yaw, 0F, -1, -1);
        }

        @Override
        public String intent() {
            return intent;
        }
    }

    static final class Andarilho implements Cerebro {
        private int next;
        private Vec3 checkPos;
        private int checkTick;

        @Override
        public InputFrame next(FightRun f, int k) {
            BotPlayer bot = f.bot();
            Vec3 pos = bot.bodyPos();
            java.util.List<Vec3> points = f.worldPoints();
            if (points.isEmpty()) {
                return InputFrame.idle(k, bot.bodyYaw(), 0F);
            }
            // preso (quina da piscina, tronco): andou menos de meio bloco em 40 ticks, vai para o próximo ponto
            if (checkPos == null || k - checkTick >= 40) {
                if (checkPos != null && Math.hypot(pos.x - checkPos.x, pos.z - checkPos.z) < 0.5) {
                    next++;
                }
                checkPos = pos;
                checkTick = k;
            }
            Vec3 to = points.get(next % points.size());
            if (Math.hypot(to.x - pos.x, to.z - pos.z) < 1.0) {
                next++;
                to = points.get(next % points.size());
            }
            return frame(k, true, false, false, false, wantsJump(bot), false, yawTo(pos, to), 0F, -1, -1);
        }

        @Override
        public String intent() {
            return "ponto";
        }
    }
}
