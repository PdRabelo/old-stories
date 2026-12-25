package com.oldstories.lab.cerebro;

import java.util.ArrayList;
import java.util.HashMap;
import java.util.HashSet;
import java.util.List;
import java.util.Map;
import java.util.Random;
import java.util.Set;

import javax.annotation.Nullable;

import com.google.gson.JsonObject;
import com.oldstories.lab.InputFrame;
import com.oldstories.lab.corpo.BotPlayer;
import com.oldstories.lab.luta.Cerebros;
import com.oldstories.lab.luta.FightRun;
import com.oldstories.player.ClassDefinition;
import com.oldstories.player.PlayerStats;
import com.oldstories.player.PlayerStatsManager;
import com.oldstories.player.RpgAttribute;
import com.oldstories.skill.Skill;
import com.oldstories.skill.SkillManager;
import com.oldstories.skill.SkillState;
import com.oldstories.skill.Skills;

import net.minecraft.util.Mth;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.phys.Vec3;

/**
 * O cérebro da F4 (docs/LAB_COMBATE.md seção 6): percepção ({@link Percepcao}) → memória ({@link Conhecimento}) →
 * decisão por utilidade (aqui) → motor com limites humanos ({@link Motor}) → {@link InputFrame}.
 *
 * <p><b>Decisão.</b> A cada 2 a 4 ticks, ou quando uma reação termina, o cérebro escolhe:
 * <ul>
 *   <li><b>resposta a ameaça</b> (um golpe percebido, com o bot dentro do alcance que ele conhece): esquivar com a
 *       janela de invulnerabilidade cobrindo o impacto, sair do alcance a pé, levantar a barreira ou trocar (aceitar
 *       o golpe e seguir conjurando). Cada estilo dá a sua ordem de preferência; o que não dá tempo sai da lista;</li>
 *   <li><b>ataque</b>: a skill do kit que está pronta, no alcance, com mana e linha de visão, com o peso do estilo;
 *       área em volta de si só sem impacto conhecido durante a conjuração (o trocador ignora isso);</li>
 *   <li><b>posição</b>: a distância preferida do estilo, rodeando dentro da faixa, longe da parede.</li>
 * </ul>
 * Quem não conhece o golpe (novato, ou o que ainda não viu) reage ao começo dele, sem saber quando o impacto vem:
 * esquiva assim que a reação termina, ou sai de perto.
 *
 * <p><b>Limites conhecidos</b> (registrados na spec): o oráculo não lê o sorteio do próximo golpe (só não tem atraso,
 * reação nem erro, e sabe o frame data); a saliência por golpe ainda é um número só por luta (a forja não mede a
 * silhueta); o estilo "terreno" só procura o ponto mais alto da arena.
 */
public final class CerebroBot implements Cerebros.Cerebro {
    private static final double ALCANCE_GENERICO = 3.6;   // "perto demais" de quem não conhece o golpe (+ meia largura)
    private static final double LARGURA = 0.6;
    private static final double ANDAR = 0.2;               // blocos por tick andando de costas (4,3 b/s, com folga)
    private static final int ESQUIVA_RECARGA = 12;
    private static final float ESQUIVA_CUSTO = 30F;

    private final Params p;
    private final List<Kit> kit;
    private final Conhecimento sabe;
    private final Random rnd;
    private final Percepcao vista;
    private Motor motor;

    private String intent = "espera";
    private int proximaDecisao;
    private final List<Ameaca> ameacas = new ArrayList<>();
    private final Map<String, Integer> inicioReal = new HashMap<>();   // mob|golpe -> tick do começo (para aprender)
    private int ultimaEsquiva = -100;
    private int sairAte = -1;
    @Nullable private LivingEntity sairDe;
    @Nullable private Vec3 sairPonto;                                // o centro da área de que ele sai (senão, do mob)
    private int lado = 1;
    private int ladoAte;
    private double preferida = 5.0;
    private int preferidaAte;
    private int skillTentando = -1;
    private static final int SEGURA = 4;
    private int teclaF;
    private int teclaE;
    private int teclaDesde = -100;
    private final List<Vec3> rota = new ArrayList<>();
    @Nullable private Vec3 rotaPara;
    private int replanejar;
    private int presoAte = -1;
    @Nullable private Vec3 presoDe;
    private int querAndarTicks;
    private int usouCaminho;
    @Nullable private Vec3 vistaPara;
    private int vistaAte;
    @Nullable private LivingEntity vistaDe;
    private int skillDesde;
    private int estatisticaReacoes;
    private final List<JsonObject> eventos = new ArrayList<>();
    private int tickAtual;

    // O corpo a corpo (docs/COMBATE_CORPO_A_CORPO.md 11): o golpe básico da arma, se o personagem leva uma
    /** Cadência dos cliques: apertado 2 ticks, solto 2 (5 cliques por segundo, mão de gente). */
    private static final int CADENCIA = 4;
    @Nullable private final Kit golpe;
    private int atacarAte = -1;
    private int cliqueBase;
    private int pesadoAte = -1;
    private int bloquearDe = -1;
    private int bloquearAte = -1;

    /** Um golpe percebido que pode virar ameaça. */
    private static final class Ameaca {
        final Percepcao.Golpe g;
        final int efetivo;              // quando a reação termina (o cérebro pode agir)
        final int n;
        final Set<Integer> respondidos = new HashSet<>();
        boolean desconhecidoRespondido;
        boolean ignora;                 // o ousado decidiu nem ligar para este golpe

        Ameaca(Percepcao.Golpe g, int efetivo, int n) {
            this.g = g;
            this.efetivo = efetivo;
            this.n = n;
        }
    }

    public CerebroBot(JsonObject cerebro, List<Kit> kit, long semente) {
        this.p = Params.parse(cerebro);
        this.kit = kit;
        this.rnd = new Random(semente * 7919L + 17L);
        boolean decorou = "decorou".equals(p.memoria()) || "oraculo".equals(p.memoria());
        this.sabe = new Conhecimento("aprende".equals(p.memoria()));
        if (cerebro.has("conhecimento")) {
            sabe.carregar(cerebro.getAsJsonObject("conhecimento"), decorou);
        }
        if (!decorou && cerebro.has("previo")) {
            sabe.carregar(cerebro.getAsJsonObject("previo"), false);
        }
        this.vista = new Percepcao(p, rnd);
        Kit g = null;
        for (Kit s : kit) {
            if ("golpe".equals(s.tipo())) g = s;
        }
        this.golpe = g;
    }

    public Params params() {
        return p;
    }

    @Override
    public String intent() {
        return p.estilo() + ":" + intent;
    }

    // --- os ganchos da luta ---------------------------------------------------------------------------------------

    @Override
    public void golpeComecou(FightRun f, LivingEntity mob, String golpe, int k) {
        vista.golpeComecou(mob, golpe, k);
        inicioReal.put(mob.getId() + "|" + Conhecimento.chave(golpe), k);
    }

    @Override
    public void habilidadeComecou(FightRun f, LivingEntity mob, String nome, Vec3 centro, double raio, int windup,
                                  int k) {
        sabe.circulo(nome, windup, raio);
        vista.areaComecou(mob, nome, centro, k);
        inicioReal.put(mob.getId() + "|" + Conhecimento.chave(nome), k);
    }

    /** O passo de lado para escapar de um raio: de quando até quando, e se inverte o lado. */
    private record Desvio(int de, int ate, boolean inverte) {}

    private final java.util.ArrayDeque<Desvio> desvios = new java.util.ArrayDeque<>();
    private int raiosVistos;

    /**
     * O raio: quem já conhece (ou já viu uns três) muda o passo quando o fio trava; se o fio corre na frente, volta para
     * o outro lado. O novato só segue andando do jeito que vinha. O tempo da trava vem do ritmo do aviso (o fio
     * aparece bem antes), com o erro da mão; quem não percebeu o começo do fio reage à trava, que quase não dá tempo.
     */
    @Override
    public void raioMira(FightRun f, LivingEntity mob, float adianta, int travaEm, int disparaEm, int k) {
        if (motor == null || "novato".equals(p.memoria()) || !p.faz("andar")) return;
        if (travaEm <= 0) return;                               // já contado no começo do fio
        raiosVistos++;
        if ("aprende".equals(p.memoria()) && raiosVistos <= 3) return;
        int visto = k + vista.atrasoGolpe() + motor.reacao(1);
        int trava = k + travaEm + p.meiaRede() + 1 + rnd.nextInt("aprende".equals(p.memoria()) ? 5 : 3);
        desvios.add(new Desvio(Math.max(visto, trava), k + disparaEm + p.meiaRede() + 1, adianta > 0F));
        while (desvios.size() > 4) desvios.poll();
    }

    /** O desvio de raio que vale agora, ou null. */
    @Nullable
    private Desvio desvioAgora(int k) {
        while (!desvios.isEmpty() && desvios.peek().ate() < k) desvios.poll();
        Desvio d = desvios.peek();
        if (d == null || k < d.de()) return null;
        if (d.inverte()) {                                      // inverte uma vez só
            lado = -lado;
            ladoAte = Math.max(ladoAte, k + 20);
            desvios.poll();
            d = new Desvio(d.de(), d.ate(), false);
            desvios.addFirst(d);
            evento("resposta", o -> {
                o.addProperty("golpe", "raio");
                o.addProperty("inicio", k);
                o.addProperty("acao", "muda_lado");
            });
        }
        return d;
    }

    @Override
    public void ondaSaiu(FightRun f, LivingEntity mob, String nome, Vec3 de, Vec3 dir, double alcance, double meia,
                         int ticks, int k) {
        sabe.circulo(nome, ticks, meia + LARGURA / 2);
        vista.linhaRiscada(mob, nome, de, de.add(dir.scale(alcance)), true, k);
    }

    /** Mobs que já atiraram: de longe só eles machucam, então quem luta corpo a corpo cola neles e não recua. */
    private final Set<Integer> atiradores = new HashSet<>();

    /** Golpes que o bot lê pelo lugar (o pouso do salto, a guarda do golpe de arena), não pela distância ao mob. */
    private final Set<String> porLugar = new HashSet<>();

    @Override
    public void saltoMirou(FightRun f, LivingEntity mob, String nome, Vec3 onde, double raio, int ticks, int k) {
        porLugar.add(Conhecimento.chave(nome));
        sabe.circulo(nome + "~pouso", ticks, raio);
        vista.areaComecou(mob, nome + "~pouso", onde, k);
    }

    private int entrarDe = -1;
    private int entrarAte = -1;
    private double guarda;
    private int arenasVistas;

    /** Quem conhece o golpe de arena corre para dentro da guarda do mob; quem aprende precisa ter levado um. */
    @Override
    public void golpeDeArena(FightRun f, LivingEntity mob, String nome, double seguro, int ticks, int k) {
        arenasVistas++;
        if (motor == null || "novato".equals(p.memoria()) || "aprende".equals(p.memoria()) && arenasVistas < 2) return;
        porLugar.add(Conhecimento.chave(nome));
        entrarDe = k + vista.atrasoGolpe() + motor.reacao(1);
        entrarAte = k + ticks + 2;
        guarda = seguro;
        evento("resposta", o -> {
            o.addProperty("golpe", nome);
            o.addProperty("inicio", k);
            o.addProperty("acao", "entra");
            o.addProperty("previsto", k + ticks);
        });
    }

    private int feixeDe = -1;
    private int feixeAte = -1;
    private double feixePerto;

    /**
     * O feixe que gira: de perto dá para dar a volta mais depressa que ele. Quem já viu um chega até a distância em que
     * o passo ganha do giro (4,3 blocos/s) e roda sempre para o mesmo lado; o novato só anda como vinha.
     */
    @Override
    public void feixe(FightRun f, LivingEntity mob, float giro, int ligaEm, int apagaEm, int k) {
        raiosVistos++;
        if (motor == null || "novato".equals(p.memoria()) || !p.faz("andar")) return;
        feixeDe = k + vista.atrasoGolpe() + motor.reacao(1);
        feixeAte = k + apagaEm + p.meiaRede();
        feixePerto = 4.3 / Math.toRadians(Math.max(5F, giro)) * 0.75;
    }

    /** Uma trava vista: a pose congelou; quando a reação termina, o jogador refaz a conta do golpe. */
    private record Trava(LivingEntity mob, String golpe, int ticks, int efetivo) {}

    private final List<Trava> travas = new ArrayList<>();

    @Override
    public void golpeTravou(FightRun f, LivingEntity mob, String golpe, int ticks, int k) {
        inicioReal.computeIfPresent(mob.getId() + "|" + Conhecimento.chave(golpe), (x, t) -> t + ticks);
        if (motor != null) {
            travas.add(new Trava(mob, Conhecimento.chave(golpe), ticks, k + vista.atrasoGolpe() + motor.reacao(1)));
        }
    }

    /** As travas já percebidas: os impactos que faltam atrasam, e a resposta ainda não dada volta a ser pensada. */
    private void refazerContas(int k) {
        for (java.util.Iterator<Trava> it = travas.iterator(); it.hasNext();) {
            Trava t = it.next();
            if (t.efetivo() > k) continue;
            it.remove();
            for (Ameaca a : ameacas) {
                if (a.g.mob != t.mob() || a.g.linhaA != null || !Conhecimento.chave(a.g.nome).equals(t.golpe())
                        || a.g.inicio + 60 < k - t.ticks()) continue;
                a.g.atraso += t.ticks();
                a.respondidos.clear();
                if (motor.cancelarEsquiva(a.g.nome)) ultimaEsquiva = Math.min(ultimaEsquiva, k - ESQUIVA_RECARGA);
            }
        }
    }

    @Override
    public void linhaRiscada(FightRun f, LivingEntity mob, String nome, Vec3 a, Vec3 b, double meia, int ticks, int k) {
        sabe.circulo(nome, ticks, meia + LARGURA / 2);
        vista.linhaRiscada(mob, nome, a, b, false, k);
    }

    @Override
    public void impacto(FightRun f, LivingEntity mob, String chave, String desfecho, int k) {
        if (chave.contains("/linha") || chave.contains("/raio") || chave.contains("/feixe")) return;        // a linha é vista no chão, não decorada
        Integer inicio = inicioReal.get(mob.getId() + "|" + Conhecimento.chave(chave));
        if (inicio == null || f.bot() == null) return;
        BotPlayer bot = f.bot();
        double dist = Math.hypot(mob.getX() - bot.getX(), mob.getZ() - bot.getZ());
        if ("acertou".equals(desfecho) || "alcance".equals(desfecho) || "bloqueado".equals(desfecho)) {
            // bloqueado = esquivou ou invulnerável: estava no alcance, então conta como acerto para o alcance
            sabe.aprender(chave, k - inicio, dist, !"alcance".equals(desfecho));
        }
    }

    @Override
    public List<JsonObject> eventos() {
        return eventos;
    }

    @Override
    public void fim(JsonObject out) {
        out.add("aprendido", sabe.json());
        out.addProperty("maior_giro_gps", Math.round(motor == null ? 0 : motor.maiorGiro * 20.0));
        out.addProperty("ticks_no_caminho", usouCaminho);
    }

    // --- o tick ---------------------------------------------------------------------------------------------------

    @Override
    public InputFrame next(FightRun f, int k) {
        BotPlayer bot = f.bot();
        tickAtual = k;
        if (motor == null) {
            motor = new Motor(p, rnd, bot.bodyYaw());
            bot.setPingTicks(p.meiaRede());
        }
        List<LivingEntity> todos = f.vivos();
        vista.fotografar(k - 1, bot, todos, motor.yaw, motor.pitch);
        Vec3 olho = bot.bodyPos().add(0, bot.getEyeHeight(), 0);

        // percebeu golpes novos: a reação começa a contar
        List<Percepcao.Golpe> novos = vista.percebidos(k, bot);
        if (!novos.isEmpty()) {
            int n = ativas(k) + novos.size();
            for (Percepcao.Golpe g : novos) {
                int rt = motor.reacao(n);
                Ameaca nova = new Ameaca(g, g.percebidoEm + rt, n);
                nova.ignora = p.ousadia() > 0 && rnd.nextDouble() < p.ousadia();
                ameacas.add(nova);
            }
        }
        refazerContas(k);
        ameacas.removeIf(a -> expirou(a, k));

        // o alvo: o mob vivo que o bot acha mais perto
        LivingEntity alvo = null;
        Vec3 alvoPos = null;
        double melhor = Double.MAX_VALUE;
        for (LivingEntity e : todos) {
            if (!e.isAlive()) continue;
            Vec3 q = vista.posicao(e, k, olho);
            if (q == null) continue;
            double d = Math.hypot(q.x - olho.x, q.z - olho.z);
            if (d < melhor) {
                melhor = d;
                alvo = e;
                alvoPos = q;
            }
        }
        double dist = alvoPos == null ? 99 : melhor;

        boolean reacaoTerminou = false;
        for (Ameaca a : ameacas) if (a.efetivo == k) reacaoTerminou = true;
        if (k >= proximaDecisao || reacaoTerminou) {
            decidir(f, bot, k, alvo, alvoPos, dist, olho);
            proximaDecisao = k + p.decisaoMin() + rnd.nextInt(Math.max(1, p.decisaoMax() - p.decisaoMin() + 1));
        }

        beber(bot, k, alvo, dist);

        // a câmera: no alvo (com antecipação, se um projétil vai sair)
        if (alvo != null && alvoPos != null) {
            Vec3 mira = alvoPos.add(0, alvo.getBbHeight() * 0.5, 0);
            Kit emCurso = conjurando(bot);
            Kit proj = skillTentando >= 0 && kitSlot(skillTentando) != null ? kitSlot(skillTentando)
                    : emCurso != null ? emCurso : enchimento();
            boolean valendo = proj != null && (skillTentando == proj.slot() || emCurso != null || motor.temSkillAgendada());
            if (valendo && proj.noChao()) {
                // cai no chão: mira os pés, adiantado pelo que falta de conjuração e pelo voo
                Vec3 v = vista.velocidade(alvo, k);
                double falta = Math.min(12.0, faltaConjurar(bot) + proj.voo() * Math.min(1.0, dist / Math.max(1.0, proj.alcance())));
                mira = alvoPos.add(v.x * falta, 0.05, v.z * falta);
            } else if (valendo && proj.velocidade() > 0) {
                double voo = Math.min(10.0, dist / proj.velocidade() + faltaConjurar(bot));
                Vec3 v = vista.velocidade(alvo, k);
                mira = mira.add(v.x * voo, 0, v.z * voo);
            }
            if (bot.drawingLey()) {
                // risca atravessando o alvo: a câmera varre de um lado ao outro dele durante a conjuração
                double t = Mth.clamp(1.0 - faltaConjurar(bot) / 16.0, 0, 1);
                double lx = -(mira.z - olho.z) / Math.max(0.5, dist);
                double lz = (mira.x - olho.x) / Math.max(0.5, dist);
                double s = (t * 2 - 1) * Math.min(2.2, 0.35 * dist + 0.6) * lado;
                mira = mira.add(lx * s, 0, lz * s);
            }
            float yawAlvo = Cerebros.yawTo(olho, mira);
            float pitchAlvo = Cerebros.pitchTo(olho, mira);
            double largura = Math.toDegrees(2 * Math.atan(alvo.getBbWidth() * 0.5 / Math.max(0.5, dist)));
            Vec3 v = vista.velocidade(alvo, k);
            double velAng = dist < 0.5 ? 0 : Math.toDegrees(Math.hypot(v.x, v.z) / dist);
            motor.mirar(yawAlvo, pitchAlvo, largura, velAng, k);
        } else {
            motor.mirar(motor.yaw, 0F, 10, 0, k);
        }

        // o movimento
        int[] teclas = mover(f, bot, k, alvo, alvoPos, dist);
        boolean pular = false;
        boolean correr = teclas[2] == 1;

        // as ações deste tick
        boolean esquiva = false;
        int skill = -1;
        Motor.Acao proximaEsquiva = motor.esquivaEm(k + 1);
        if (proximaEsquiva != null) {
            // a esquiva vai na direção das teclas do tick anterior: segura a direção um tick antes
            teclas[0] = proximaEsquiva.frente;
            teclas[1] = proximaEsquiva.esquerda;
            correr = false;
        }
        for (Motor.Acao a : motor.agora(k)) {
            if (a.tipo == Motor.Tipo.ESQUIVA) {
                esquiva = true;
                teclas[0] = a.frente;
                teclas[1] = a.esquerda;
                correr = false;
                ultimaEsquiva = k;
                intent = "esquiva";
                evento("esquivou", o -> {
                    o.addProperty("motivo", a.motivo);
                    o.addProperty("frente", a.frente);
                    o.addProperty("esquerda", a.esquerda);
                });
            } else if (a.comDirecao()) {
                skill = a.slot;
                teclas[0] = a.frente;
                teclas[1] = a.esquerda;
                correr = false;
                intent = "foge";
                evento("conjurou", o -> o.addProperty("slot", a.slot));
            } else if (a.tipo == Motor.Tipo.SKILL) {
                skillTentando = a.slot;
                skillDesde = k;
            }
        }
        // a skill sai com a mira do tick anterior: só aperta com a câmera assentada (ou desiste depois de 8 ticks)
        if (skillTentando >= 0) {
            Kit tentando = kitSlot(skillTentando);
            boolean mirada = tentando != null && tentando.mirada();
            boolean virou = tentando == null || !tentando.noChao() || k > skillDesde;    // os pés: um tick para baixar a câmera
            if (virou && (motor.foraDoAlvo() <= 4F || p.perfeito() || !mirada)) {
                skill = skillTentando;
                skillTentando = -1;
                int s = skill;
                evento("conjurou", o -> o.addProperty("slot", s));
            } else if (k - skillDesde > 8) {
                skillTentando = -1;
            }
        }
        pular = Cerebros.wantsJump(bot) || teclas[3] == 1;
        if (bebendo >= 0) {
            // fora do modo de combate: sem skill e sem golpe até a garrafa acabar
            int passo = k - bebendo;
            boolean toma = passo >= BEBER_PREPARO && !tomou;
            InputFrame q = new InputFrame(k, teclas[0] > 0, teclas[0] < 0, teclas[1] > 0, teclas[1] < 0, pular, false,
                    correr && passo < BEBER_PREPARO, motor.yaw, motor.pitch, -1, esquiva, voltando >= 0 ? 1 : 0);
            return voltando >= 0 ? q.withItem(0) : toma ? q.withItem(garrafa) : q;
        }
        boolean[] botoes = botoesCorpoACorpo(k, esquiva);
        return new InputFrame(k, teclas[0] > 0, teclas[0] < 0, teclas[1] > 0, teclas[1] < 0, pular, false,
                correr, motor.yaw, motor.pitch, skill, esquiva, 1).withMelee(botoes[0], botoes[1]);
    }

    // --- a poção --------------------------------------------------------------------------------------------------

    /** Ticks para sair do modo de combate e pegar a garrafa (duas teclas), e para voltar. */
    private static final int BEBER_PREPARO = 6;
    private static final int BEBER_VOLTA = 4;
    private int bebendo = -1;            // desde quando está nisso (-1 = não está)
    private int voltando = -1;
    private int garrafa = -1;
    private boolean tomou;
    private float vidaAntes;

    /**
     * Beber: abaixo da fração de vida do jogador, com garrafa e sem recarga. O novato bebe na hora; os outros esperam uma
     * brecha (nenhum golpe vindo e o mob longe, ou o desespero) e abrem distância até achar.
     */
    private void beber(BotPlayer bot, int k, @Nullable LivingEntity alvo, double dist) {
        if (bebendo >= 0) {
            boolean usando = bot.isUsingItem();
            if (voltando < 0 && usando) {
                tomou = true;
            }
            if (voltando < 0 && (tomou && !usando || k - bebendo > 60)) {
                voltando = k;
                boolean deu = tomou;
                evento("bebeu", o -> {
                    o.addProperty("deu", deu);
                    o.addProperty("vida_antes", Math.round(vidaAntes * 1000) / 1000.0);
                    o.addProperty("vida", Math.round(bot.getHealth() / bot.getMaxHealth() * 1000) / 1000.0);
                });
            }
            if (voltando >= 0 && k - voltando >= BEBER_VOLTA) {
                bebendo = -1;
                voltando = -1;
                return;
            }
            if (alvo != null) {
                sairDe = alvo;
                sairPonto = null;
                sairAte = Math.max(sairAte, k + 1);
            }
            intent = "bebe";
            return;
        }
        float vida = bot.getHealth() / bot.getMaxHealth();
        if (vida >= p.beber() || !p.faz("pocao") || alvo == null) {
            return;
        }
        int slot = -1;
        for (int i = 1; i <= 8 && slot < 0; i++) {
            if (com.oldstories.gameplay.HealingPotions.strength(bot.getInventory().getItem(i)) >= 0) slot = i;
        }
        if (slot < 0 || bot.getCooldowns().isOnCooldown(net.minecraft.world.item.Items.POTION)
                || com.oldstories.combat.melee.MeleeServer.locked(bot) || SkillManager.state(bot).isCasting()
                || motor.temEsquivaAgendada()) {
            return;
        }
        boolean desespero = vida < p.beber() * 0.45;
        boolean brecha = ameacas.isEmpty() && dist - alvo.getBbWidth() * 0.5 > 4.0;
        if ("novato".equals(p.nivel()) || brecha || desespero && ameacas.isEmpty()) {
            bebendo = k;
            voltando = -1;
            tomou = false;
            garrafa = slot;
            vidaAntes = vida;
            atacarAte = -1;
            pesadoAte = -1;
            skillTentando = -1;
        } else if (golpe != null) {
            sairDe = alvo;                      // quem está colado abre distância para beber
            sairPonto = null;
            sairAte = Math.max(sairAte, k + 6);
        }
    }

    /**
     * Os botões do corpo a corpo neste tick: {ataque, escudo}. O pesado segura o ataque até a carga encher; a
     * sequência clica na {@link #CADENCIA} (a fila da máquina emenda os golpes). A esquiva e o escudo soltam o ataque.
     */
    private boolean[] botoesCorpoACorpo(int k, boolean esquiva) {
        if (golpe == null) {
            return new boolean[] {false, false};
        }
        boolean escudo = golpe.escudo() && k >= bloquearDe && k <= bloquearAte && !esquiva;
        boolean ataque = false;
        if (!escudo && !esquiva && !motor.temEsquivaAgendada()) {
            if (k < pesadoAte) {
                ataque = true;
            } else if (k <= atacarAte) {
                ataque = Math.floorMod(k - cliqueBase, CADENCIA) < 2;
            }
        }
        return new boolean[] {ataque, escudo};
    }

    private int ativas(int k) {
        int n = 0;
        for (Ameaca a : ameacas) if (a.efetivo >= k) n++;
        return n;
    }

    private boolean expirou(Ameaca a, int k) {
        if (!a.g.mob.isAlive()) return true;
        Conhecimento.Golpe c = sabe.get(a.g.nome);
        if (c != null && !c.impactos().isEmpty()) {
            int ultimo = c.impactos().get(c.impactos().size() - 1).t();
            return k > a.g.inicio + a.g.atraso + ultimo + 3 && k > a.efetivo;
        }
        return k > a.efetivo + 30;
    }

    // --- decidir --------------------------------------------------------------------------------------------------

    private void decidir(FightRun f, BotPlayer bot, int k, @Nullable LivingEntity alvo, @Nullable Vec3 alvoPos,
                         double dist, Vec3 olho) {
        PlayerStats stats = PlayerStatsManager.get(bot);
        float vidaFrac = bot.getHealth() / bot.getMaxHealth();
        boolean respondeu = false;

        // 1) ameaças cuja reação já terminou
        for (Ameaca a : ameacas) {
            if (a.efetivo > k) continue;
            if (a.ignora) {
                if (!a.desconhecidoRespondido) {
                    a.desconhecidoRespondido = true;
                    registrar(a, k, "ignora", -1, -1, dist);
                }
                continue;
            }
            if (responder(f, bot, stats, k, a, olho, vidaFrac)) respondeu = true;
        }

        // 2) o estilo caótico troca de distância de tempos em tempos
        if (k >= preferidaAte) {
            preferida = distanciaPreferida();
            preferidaAte = k + ("caotico".equals(p.estilo()) ? 40 + rnd.nextInt(60) : 200);
        }
        if (k >= ladoAte) {
            lado = rnd.nextBoolean() ? 1 : -1;
            ladoAte = k + 60 + rnd.nextInt(80);
        }

        // 2b) corpo a corpo: a distância é a do alcance da arma (da borda do mob), com a folga do estilo
        if (golpe != null && alvo != null) {
            double folga = switch (atiradores.contains(alvo.getId()) ? "colado" : p.estilo()) {
                case "kite" -> 0.15;
                case "kiter", "punidor", "esquivador" -> 0.4;
                case "caotico" -> 0.2 + rnd.nextDouble() * 0.8;
                default -> 0.9;
            };
            preferida = golpe.alcance() + alvo.getBbWidth() * 0.5 - folga;
        }
        recuando = p.recuo() > 0 && vidaFrac < p.recuo() && !(alvo != null && atiradores.contains(alvo.getId()));
        if (recuando && golpe == null) {
            preferida = Math.min(11.0, distanciaPreferida() + 3.0);     // ferido: abre mais espaço
            preferidaAte = k + 20;
        }
        if (com.oldstories.combat.melee.MeleeServer.blocksSkill(bot)) {
            intent = "corpo";                          // o corpo está numa skill (investida, golpe carregado, salto)
            return;
        }
        // no fim da recuperação de uma skill o golpe comum ainda não sai, mas outra skill já emenda
        boolean emenda = com.oldstories.combat.melee.MeleeServer.locked(bot);

        // 3) atacar
        // com o escudo marcado para daqui a pouco (armação longa), ainda cabe um golpe rápido antes de levantar
        boolean cabeAntes = golpe != null && k < bloquearDe && bloquearDe - k >= golpe.conjuracao() + 2;
        if (golpe != null && alvo != null && !emenda && !motor.temEsquivaAgendada() && (k > bloquearAte || cabeAntes)) {
            golpear(bot, k, alvo, dist, olho, stats);
            if (cabeAntes) {
                atacarAte = Math.min(atacarAte, bloquearDe - golpe.conjuracao());
                pesadoAte = -1;
            }
        }
        if (alvo == null || motor.temEsquivaAgendada() || motor.temSkillAgendada() || skillTentando >= 0) {
            intent = respondeu ? intent : (alvo == null ? "procura" : intent);
            return;
        }
        SkillState st = SkillManager.state(bot);
        if (st.isCasting()) {
            intent = "conjurando";
            return;
        }
        long agora = bot.serverLevel().getGameTime();
        if (agora < st.globalCooldownUntil()) return;
        boolean visivel = vista.visivel(alvo, k);
        double gap = dist - alvo.getBbWidth() * 0.5 - 0.3;
        int inteligencia = stats.getAttribute(RpgAttribute.INTELLIGENCE);
        double poder = stats.stats().get("magic_power");
        Kit escolhido = null;
        double melhor = 0;
        int perigoEm = proximoImpacto(k, bot, olho);     // ticks até o próximo impacto conhecido que pega o bot
        boolean ousado = "trocador".equals(p.estilo()) || p.ousadia() > 0 && rnd.nextDouble() < p.ousadia();
        String porte = com.oldstories.combat.melee.WeaponEffects.sizeOf(alvo);
        double maior = 0;                                 // o maior dano do kit: a régua do que não é dano
        for (Kit s : kit) if (!"golpe".equals(s.tipo())) maior = Math.max(maior, s.danoCom(inteligencia, poder));
        maior = Math.max(maior, golpe == null ? 0 : golpe.dano());
        for (Kit s : kit) {
            if ("golpe".equals(s.tipo())) continue;            // o golpe básico é do golpear()
            Skill skill = skill(bot, s.slot());
            if (skill == null || agora < st.cooldownUntil(skill) || stats.getMana() < s.mana()
                    || stats.getStamina() < s.stamina()) continue;
            if (s.vida() > 0 && vidaFrac * 100 < s.vida() + (p.ousadia() > 0.5 ? 10 : 30)) continue;
            // o dano, mais a reação que ele dispara no estado em que o alvo está, mais a que ele prepara
            double dano = s.danoCom(inteligencia, poder);
            double colhe = 0;
            for (var r : s.reage().entrySet()) if (temEstado(alvo, r.getKey())) colhe = Math.max(colhe, r.getValue());
            // o preparo está a caminho e chega antes desta skill: dá para começar a armar já
            if (p.combo() && k <= preparoAte && k + s.conjuracao() + s.voo() >= preparoChega)
                colhe = Math.max(colhe, s.reage().getOrDefault(preparoEstado, 0.0));
            dano += colhe;
            double prepara = 0;
            if (p.combo()) {
                if (colhe == 0) prepara = preparo(s, bot, st, stats, alvo, agora);
                dano += prepara;
                // guardar a skill para depois do preparo só compensa se a reação pesa perto do dano dela, e só se o
                // preparo sai já: esperar com a janela aberta custa mais do que o arremate paga
                if (colhe == 0 && !s.reage().isEmpty()) {
                    boolean elo = s.aplica().stream().anyMatch(s.reage()::containsKey);   // prepara e colhe o mesmo estado
                    if (k <= preparoAte && s.reage().containsKey(preparoEstado)) dano = 0;    // falta só o preparo acertar
                    else if (k < pesadoAte && s.reage().containsKey(ABERTO)) dano = 0;        // o pesado em curso abre
                    else if (!elo && preparaAgora(s, bot, st, stats, gap, agora)
                            > 0.3 * s.danoCom(inteligencia, poder)) dano *= 0.35;
                }
            }
            dano *= 12.0 / Math.max(12, s.conjuracao() + s.travado());      // por recarga global: o lento custa tempo
            int demora = s.conjuracao() + (s.travado() > 0 ? 4 : 0);
            boolean seguro = demora <= 0 || perigoEm < 0 || perigoEm > demora + 2 || ousado;
            double valor;
            switch (s.tipo()) {
                case "defesa" -> {
                    boolean precisa = p.faz("defesa") && st.shield() <= 0
                            && (vidaFrac < 0.5F && (perigoEm >= 0 || gap < 4.0)
                            || perigoEm >= 0 && perigoEm <= 6 && !podeEsquivar(k, stats)
                            || ousado && perigoEm >= 0 && perigoEm <= 10);
                    valor = precisa ? 1000 : 0;
                }
                case "fuga" -> {
                    // o Piscar: um golpe vai pegar e não dá para sair a pé, ou o mob encostou em quem está mal
                    boolean precisa = perigoEm >= 0 && perigoEm <= 8 || gap < 1.5 && vidaFrac < 0.5F
                            && !"colado".equals(p.estilo());
                    valor = precisa && p.faz("fuga") && !ousado ? 900 : 0;
                }
                case "area_propria" -> {
                    boolean perto = gap <= s.alcance() - 0.6;
                    // quem encostou: a área (que empurra) vira a ferramenta de afastar, para todo estilo
                    double peso = gap < 2.0 ? Math.max(1.5, pesoArea()) : pesoArea();
                    valor = perto && seguro ? dano * peso : 0;
                }
                case "onda" ->
                    // a onda no chão anda reto para a frente: precisa de linha de visão e de tempo para conjurar
                    valor = gap <= s.alcance() - 1.0 && visivel && seguro ? dano : 0;
                case "projetil", "linha", "enxame" -> valor = gap <= s.alcance() - 0.3 && visivel && seguro ? dano : 0;
                case "arco", "zona" -> {
                    // o alvo pode sair da área até ela cair: vale menos quanto mais ele anda
                    Vec3 v = vista.velocidade(alvo, k);
                    double anda = Math.hypot(v.x, v.z) * (s.conjuracao() + s.voo()) * 0.5;
                    double pega = Math.min(1.0, (s.raio() + alvo.getBbWidth() * 0.5) / Math.max(0.1, anda));
                    valor = gap <= s.alcance() - 0.5 && visivel && seguro ? dano * Math.max(0.35, pega) : 0;
                }
                case "bolha" -> {
                    // prender: compra tempo quando o mob ameaça ou encosta em quem quer distância
                    boolean pega = cabe(s.porteMax(), porte);
                    boolean longe = !"colado".equals(p.estilo()) && gap < 3.0;
                    double tempo = pega ? (perigoEm >= 0 ? 0.6 : 0) * maior + (longe ? 0.5 : 0) * maior : 0;
                    valor = gap <= s.alcance() - 0.5 && visivel ? (pega ? dano : dano * 0.2) + tempo : 0;
                }
                case "avanco" -> {
                    boolean noAlcance = gap <= s.alcance() - 0.3 && gap >= s.alcanceMin() && visivel;
                    double fecha = golpe != null && gap > golpe.alcance() ? 0.6 * maior : 0;   // chega no alcance da arma
                    // no alcance da arma, a investida só gasta stamina e prende o corpo: quem joga com calma guarda
                    double aqui = golpe != null && gap <= golpe.alcance() - 0.3 && !ousado && prepara == 0 ? 0.5 : 1.0;
                    valor = noAlcance && seguro ? dano * aqui + fecha : 0;
                }
                case "golpe_skill" -> valor = gap <= s.alcance() - 0.4 && visivel && seguro ? dano : 0;
                case "salto" -> valor = gap >= s.alcanceMin() && gap <= s.alcance() + s.raio() - 0.6 && visivel && seguro
                        ? dano : 0;
                case "grito" -> valor = perigoEm < 0 && gap > 2.5 && gap < 12.0 || seguro && vidaFrac < 0.6F ? 0.4 * maior : 0;
                case "estado" -> valor = switch (s.id()) {
                    case "hungry_blade" -> vidaFrac < 0.75F && gap <= 4.0 && seguro ? 900 : 0;
                    case "last_breath" -> vidaFrac < 0.2F ? 2000 : 0;
                    case "unshakable" -> vidaFrac < 0.6F && perigoEm >= 0 && gap <= 4.0 ? 800 : 0;
                    default -> 0;
                };
                default -> valor = gap <= s.alcance() && visivel ? dano * 0.5 : 0;
            }
            // a reserva: quem se cuida não gasta em ataque a mana da Barreira nem a stamina da esquiva
            if (valor > 0 && valor < 500 && !ousado) {
                if (s.mana() > 8 && stats.getMana() - s.mana() < p.reserva() * stats.getMaxMana()) valor *= 0.25;
                if (s.stamina() > 0 && stats.stats().canDodge() && p.reserva() > 0
                        && stats.getStamina() - s.stamina() < ESQUIVA_CUSTO) valor *= 0.3;
            }
            if ("punidor".equals(p.estilo()) && !"defesa".equals(s.tipo()) && perigoEm >= 0 && perigoEm < 14
                    && !(colhe > 0 && seguro)) {
                valor = 0;   // o punidor espera a janela; com o alvo já aberto, arremata se ainda dá tempo
            }
            if ("caotico".equals(p.estilo()) && valor > 0) valor *= 0.5 + rnd.nextDouble();
            if (valor > melhor) {
                melhor = valor;
                escolhido = s;
            }
        }
        if (escolhido != null) {
            Kit s = escolhido;
            if ("fuga".equals(s.tipo())) {
                Vec3 c = f.worldCenter();
                boolean parede = Math.hypot(bot.bodyPos().x - c.x, bot.bodyPos().z - c.z) > f.arena().radius() - 6.0;
                motor.fugir(k + 1, s.slot(), parede ? 0 : -1, parede ? lado : 0, "fuga");
            } else {
                motor.conjurar(k + 1, s.slot(), s.tipo());
                for (String estado : s.aplica()) {
                    if (!temEstado(alvo, estado)) {
                        preparoEstado = estado;
                        preparoChega = k + s.conjuracao() + s.travado() + s.voo();
                        preparoAte = preparoChega + 14;
                    }
                }
            }
            if (golpe != null) {
                atacarAte = -1;                        // a mão vai para a skill
                pesadoAte = -1;
            }
            intent = "conjura:" + (s.id().isEmpty() ? s.tipo() : s.id());
        } else if (!respondeu) {
            intent = dist > preferida + 0.6 ? "aproxima" : dist < preferida - 0.6 ? "recua" : "rodeia";
        }
    }

    private boolean recuando;

    /** A skill que o bot está conjurando agora (a câmera mira por ela), ou null. */
    @Nullable
    private Kit conjurando(BotPlayer bot) {
        SkillState st = SkillManager.state(bot);
        if (!st.isCasting()) return null;
        String id = st.castingSkill().id().getPath();
        for (Kit s : kit) if (s.id().equals(id)) return s;
        return null;
    }

    private static double faltaConjurar(BotPlayer bot) {
        SkillState st = SkillManager.state(bot);
        if (!st.isCasting()) return 0;
        long solta = st.chargeFull() > 0 ? st.castStart() + st.chargeFull() : st.castEnd();
        return Math.max(0, solta - bot.serverLevel().getGameTime());
    }

    /** O alvo está com este estado? (o jogador vê: pingando, em chamas, no ar) */
    private static boolean temEstado(LivingEntity e, String id) {
        return net.minecraft.core.registries.BuiltInRegistries.MOB_EFFECT.getHolder(
                net.minecraft.resources.ResourceLocation.parse(id)).map(e::hasEffect).orElse(false);
    }

    /** O controle da skill pega neste porte? */
    private static boolean cabe(String max, String porte) {
        List<String> ordem = com.oldstories.combat.melee.WeaponEffects.SIZES;
        return max.isEmpty() || ordem.indexOf(porte) <= ordem.indexOf(max);
    }

    /** O estado que a última skill de preparo deixa quando acertar, quando ela chega, e até quando vale esperar por ele. */
    private String preparoEstado = "";
    private int preparoChega = -1;
    private int preparoAte = -1;

    /** Quanto vale deixar no alvo o estado que {@code s} deixa: uma parte da melhor reação que vem logo atrás. */
    private double preparo(Kit s, BotPlayer bot, SkillState st, PlayerStats stats, LivingEntity alvo, long agora) {
        double melhor = 0;
        for (String estado : s.aplica()) {
            if (temEstado(alvo, estado)) continue;
            for (Kit r : kit) {
                Double extra = r.reage().get(estado);
                if (r == s || extra == null || stats.getMana() < s.mana() + r.mana()
                        || stats.getStamina() < s.stamina() + r.stamina()) continue;
                Skill sk = skill(bot, r.slot());
                if (sk == null || st.cooldownUntil(sk) - agora > s.conjuracao() + s.voo() + 30) continue;
                melhor = Math.max(melhor, extra * 0.7);
            }
        }
        return melhor;
    }

    /** Quem combina espera até isto pela recarga de um preparo antes de gastar o arremate no seco. */
    private static final int ESPERA_PREPARO = 10;

    /** A melhor reação de {@code r} que uma skill pronta (ou quase) prepara (0 = nenhuma): quem combina guarda a Lança para depois. */
    private double preparaAgora(Kit r, BotPlayer bot, SkillState st, PlayerStats stats, double gap, long agora) {
        double melhor = 0;
        for (Kit s : kit) {
            if (s == r || gap > s.alcance() - 0.3 || gap < s.alcanceMin()) continue;   // daqui ele não acerta
            double extra = 0;
            for (String estado : s.aplica()) extra = Math.max(extra, r.reage().getOrDefault(estado, 0.0));
            if (extra <= melhor) continue;
            Skill sk = skill(bot, s.slot());
            if (sk != null && st.cooldownUntil(sk) - agora <= ESPERA_PREPARO && stats.getMana() >= s.mana() + r.mana()
                    && stats.getStamina() >= s.stamina()) melhor = extra;
        }
        return melhor;
    }

    private double pesoArea() {
        return switch (p.estilo()) {
            case "colado", "trocador" -> 1.5;
            case "kiter", "terreno" -> 0.6;
            default -> 1.0;
        };
    }

    /** O projétil de encher (o de menor recarga): é por ele que o bot mede a distância e mira por padrão. */
    @Nullable
    private Kit enchimento() {
        Kit melhor = null;
        for (Kit s : kit) {
            if ("projetil".equals(s.tipo()) && s.conjuracao() <= 0
                    && (melhor == null || s.recarga() < melhor.recarga())) melhor = s;
        }
        return melhor;
    }

    private double distanciaPreferida() {
        Kit proj = enchimento();
        Kit area = kitDo("area_propria");
        double longe = proj == null ? 5.0 : Math.min(10.0, proj.alcance() * 0.85);
        double perto = area == null ? 2.2 : Math.max(1.6, area.alcance() - 1.6);
        return switch (p.estilo()) {
            case "colado" -> perto;
            case "esquivador" -> Math.max(perto + 1.0, longe - 1.0);
            case "trocador" -> longe - 0.5;
            case "punidor" -> longe;
            case "caotico" -> perto + rnd.nextDouble() * (longe - perto);
            default -> longe;
        };
    }

    /**
     * Ticks até o próximo impacto conhecido que pegaria o bot onde ele está (−1 se nenhum). Golpe desconhecido em
     * curso, perto, conta como "agora mesmo" (0).
     */
    private int proximoImpacto(int k, BotPlayer bot, Vec3 olho) {
        int menor = -1;
        for (Ameaca a : ameacas) {
            if (a.efetivo > k) continue;
            // a flecha sai de qualquer distância: quem luta corpo a corpo não para de bater por causa dela, encosta
            if (golpe != null && Conhecimento.chave(a.g.nome).startsWith("disparo")) {
                atiradores.add(a.g.mob.getId());
                continue;
            }
            Vec3 q = a.g.linhaA != null ? maisPerto(a.g, olho) : vista.posicao(a.g.mob, k, olho);
            double d = q == null ? 3.0 : Math.hypot(q.x - olho.x, q.z - olho.z);
            Conhecimento.Golpe c = sabe.get(a.g.nome);
            if (c == null || c.impactos().isEmpty()) {
                if (d <= ALCANCE_GENERICO + a.g.mob.getBbWidth() * 0.5 && k <= a.efetivo + 20) menor = 0;
                continue;
            }
            for (Conhecimento.Impacto i : c.impactos()) {
                int t = a.g.inicio + a.g.atraso + i.t() - k;
                double alcance = i.alcance() > 0 ? i.alcance() : ALCANCE_GENERICO + a.g.mob.getBbWidth() * 0.5;
                if (t >= 0 && d <= alcance + 0.6 && (menor < 0 || t < menor)) menor = t;
            }
        }
        return menor;
    }

    private static Vec3 maisPerto(Percepcao.Golpe g, Vec3 p) {
        double abx = g.linhaB.x - g.linhaA.x;
        double abz = g.linhaB.z - g.linhaA.z;
        double u = Mth.clamp(((p.x - g.linhaA.x) * abx + (p.z - g.linhaA.z) * abz)
                / Math.max(1.0E-6, abx * abx + abz * abz), 0, 1);
        return new Vec3(g.linhaA.x + abx * u, p.y, g.linhaA.z + abz * u);
    }

    private boolean podeEsquivar(int k, PlayerStats stats) {
        return p.faz("esquiva") && stats.stats().canDodge() && k >= ultimaEsquiva + ESQUIVA_RECARGA && stats.getStamina() >= ESQUIVA_CUSTO;
    }

    /** Planeja a resposta a uma ameaça (uma vez por impacto conhecido, ou uma vez se o golpe é desconhecido). */
    private boolean responder(FightRun f, BotPlayer bot, PlayerStats stats, int k, Ameaca a, Vec3 olho,
                              float vidaFrac) {
        if (a.g.centro == null && porLugar.contains(Conhecimento.chave(a.g.nome))) return false;
        if (a.g.linhaA != null) {
            return sairDaLinha(bot, stats, k, a, olho);
        }
        Vec3 q = a.g.centro != null ? a.g.centro : vista.posicao(a.g.mob, k, olho);
        if (q == null && a.g.direcaoOuvida != null) {
            q = olho.add(a.g.direcaoOuvida.scale(3.0));
        }
        if (q == null) return false;
        double d = Math.hypot(q.x - olho.x, q.z - olho.z);
        double meia = a.g.mob.getBbWidth() * 0.5;
        Conhecimento.Golpe c = sabe.get(a.g.nome);
        int rede = p.meiaRede();
        String estilo = "caotico".equals(p.estilo())
                ? new String[]{"kiter", "esquivador", "trocador", "colado"}[rnd.nextInt(4)] : p.estilo();

        if (c == null || c.impactos().isEmpty()) {
            // não conhece: reage ao começo do golpe, se estiver perto
            if (a.desconhecidoRespondido) return false;
            a.desconhecidoRespondido = true;
            if (d > ALCANCE_GENERICO + meia) {
                registrar(a, k, "longe", -1, -1, d);
                return false;
            }
            String acao;
            if (golpe != null && golpe.escudo() && p.faz("bloqueio") && stats.getStamina() >= 20F
                    && !"esquivador".equals(estilo)) {
                // não sabe quando o impacto vem: levanta o escudo já e segura um tempo
                acao = "bloqueio";
                bloquearDe = k > bloquearAte ? Math.max(k, a.efetivo) : bloquearDe;
                bloquearAte = Math.max(bloquearAte, a.efetivo + 20);
                atacarAte = -1;
                pesadoAte = -1;
            } else if ("trocador".equals(estilo) && vidaFrac > 0.5F) {
                acao = "troca";
            } else if (("kiter".equals(estilo) || "kite".equals(estilo) || "punidor".equals(estilo)
                    || "terreno".equals(estilo)) || !podeEsquivar(k, stats)) {
                acao = "sair";
                sairDe = a.g.mob;
                sairPonto = null;
                sairAte = k + 16;
            } else {
                acao = "esquiva";
                motor.esquivar(Math.max(k, a.efetivo), -1, 0, "desconhecido " + a.g.nome + "@" + a.g.inicio);
            }
            registrar(a, k, acao, -1, Math.max(k, a.efetivo), d);
            return true;
        }

        boolean fez = false;
        List<Conhecimento.Impacto> imps = c.impactos();
        for (int idx = 0; idx < imps.size(); idx++) {
            Conhecimento.Impacto i = imps.get(idx);
            int T = a.g.inicio + a.g.atraso + i.t();          // o tick do impacto no servidor
            if (T < k || a.respondidos.contains(idx)) continue;
            double alcance = i.alcance() > 0 ? i.alcance() : ALCANCE_GENERICO + meia;
            if (d > alcance + 0.6) {
                // fora do alcance agora; reavalia na próxima decisão (o mob pode chegar)
                continue;
            }
            a.respondidos.add(idx);
            int falta = (int) Math.ceil((alcance + 0.6 - d) / ANDAR) + 2;
            boolean daParaSair = k + falta <= T - 1;
            int aperto = Math.max(k, T - rede - 2);
            boolean daParaEsquivar = p.faz("esquiva") && stats.stats().canDodge() && stats.getStamina() >= ESQUIVA_CUSTO && aperto >= ultimaEsquiva + ESQUIVA_RECARGA
                    && aperto <= T - rede && !motor.temEsquivaAgendada();
            String acao;
            if ("trocador".equals(estilo) && vidaFrac > 0.5F) {
                acao = "troca";
            } else if (("kiter".equals(estilo) || "kite".equals(estilo) || "punidor".equals(estilo)
                    || "terreno".equals(estilo)) && daParaSair) {
                acao = "sair";
            } else if (podeBloquear(stats, estilo, a.g.mob.getAttributeValue(
                    net.minecraft.world.entity.ai.attributes.Attributes.ATTACK_DAMAGE), daParaEsquivar)) {
                acao = "bloqueio";
            } else if (daParaEsquivar) {
                acao = "esquiva";
            } else if (daParaSair) {
                acao = "sair";
            } else {
                acao = "sem_saida";   // a barreira (se pronta) entra pela decisão de ataque
            }
            switch (acao) {
                case "sair" -> {
                    sairDe = a.g.mob;
                    sairPonto = a.g.centro;
                    sairAte = Math.max(sairAte, T + 1);
                }
                case "bloqueio" -> {
                    // o escudo sobe um pouco antes do impacto (a rede e a mão) e desce logo depois
                    int sobe = Math.max(k, T - rede - 4);
                    bloquearDe = k > bloquearAte ? sobe : Math.min(bloquearDe, sobe);
                    bloquearAte = Math.max(bloquearAte, T + 2);
                    atacarAte = -1;
                    pesadoAte = -1;
                }
                case "esquiva" -> {
                    atacarAte = -1;
                    pesadoAte = -1;
                    // para trás, ou para o lado se o golpe vem de frente com alcance grande (sair de lado é mais curto)
                    int esquerda = alcance > 4.0 && rnd.nextBoolean() ? lado : 0;
                    int frente = esquerda == 0 ? -1 : 0;
                    motor.esquivar(aperto, frente, esquerda, a.g.nome + "#" + (idx + 1) + "@" + a.g.inicio);
                    ultimaEsquiva = aperto;   // reserva a recarga (a fila conta)
                }
                default -> {}
            }
            registrar(a, k, acao, T, "esquiva".equals(acao) ? aperto : k, d);
            fez = true;
        }
        return fez;
    }

    /**
     * O risco no chão: sai de lado, pelo caminho mais curto; se não dá tempo andando, esquiva para o lado. O escudo não
     * segura a zona no chão, então quem tem escudo também sai.
     */
    private boolean sairDaLinha(BotPlayer bot, PlayerStats stats, int k, Ameaca a, Vec3 olho) {
        Conhecimento.Impacto i = sabe.get(a.g.nome).impactos().get(0);
        int T = a.g.inicio + a.g.atraso + i.t();
        if (T < k || a.respondidos.contains(0)) return false;
        double abx = a.g.linhaB.x - a.g.linhaA.x;
        double abz = a.g.linhaB.z - a.g.linhaA.z;
        double l2 = Math.max(1.0E-6, abx * abx + abz * abz);
        double u = Mth.clamp(((olho.x - a.g.linhaA.x) * abx + (olho.z - a.g.linhaA.z) * abz) / l2, 0, 1);
        double cx = a.g.linhaA.x + abx * u;
        double cz = a.g.linhaA.z + abz * u;
        double d = Math.hypot(olho.x - cx, olho.z - cz);
        if (d > i.alcance() + 0.3) return false;             // fora do risco; reavalia (pode entrar nele andando)
        a.respondidos.add(0);
        // para que lado: o que já está mais perto da borda (em cima da linha, o lado em que ele rodeia)
        double l = Math.sqrt(l2);
        double nx = d > 0.05 ? (olho.x - cx) / d : -abz / l * lado;
        double nz = d > 0.05 ? (olho.z - cz) / d : abx / l * lado;
        int rede = p.meiaRede();
        int falta = (int) Math.ceil((i.alcance() + 0.3 - d) / ANDAR) + 2;
        int aperto = Math.max(k, T - rede - 3);
        if (a.g.onda && podeBloquear(stats, p.estilo(), a.g.mob.getAttributeValue(
                net.minecraft.world.entity.ai.attributes.Attributes.ATTACK_DAMAGE), false)) {
            int sobe = Math.max(k, T - rede - 4);
            bloquearDe = k > bloquearAte ? sobe : Math.min(bloquearDe, sobe);
            bloquearAte = Math.max(bloquearAte, T + 3);
            atacarAte = -1;
            pesadoAte = -1;
            registrar(a, k, "bloqueio", T, k, d);
            return true;
        }
        String acao;
        if (k + falta <= T) {
            acao = "sair";
        } else if (p.faz("esquiva") && stats.stats().canDodge() && stats.getStamina() >= ESQUIVA_CUSTO
                && aperto >= ultimaEsquiva + ESQUIVA_RECARGA && aperto <= T - rede && !motor.temEsquivaAgendada()) {
            acao = "esquiva";
        } else {
            acao = "sem_saida";
        }
        sairDe = a.g.mob;                                    // mesmo sem dar tempo, a mão vai para fora
        sairPonto = new Vec3(olho.x - nx, olho.y, olho.z - nz);
        sairAte = Math.max(sairAte, T + 1);
        atacarAte = -1;
        pesadoAte = -1;
        bloquearAte = Math.min(bloquearAte, k);              // escudo levantado anda devagar
        if ("esquiva".equals(acao)) {
            double yaw = Math.toRadians(motor.yaw);
            int frente = (int) Math.round(-Math.sin(yaw) * nx + Math.cos(yaw) * nz);
            int esquerda = (int) Math.round(Math.cos(yaw) * nx + Math.sin(yaw) * nz);
            motor.esquivar(aperto, frente, frente == 0 && esquerda == 0 ? lado : esquerda,
                    a.g.nome + "#1@" + a.g.inicio);
            ultimaEsquiva = aperto;
        }
        registrar(a, k, acao, T, "esquiva".equals(acao) ? aperto : k, d);
        return true;
    }

    /**
     * O escudo responde a este impacto? Só com escudo e stamina para pagar o bloqueio (5 + metade do dano, com folga);
     * quem gosta de ficar colado (colado, trocador, punidor) prefere bloquear e seguir no alcance; os outros só quando
     * a esquiva não dá.
     */
    private boolean podeBloquear(PlayerStats stats, String estilo, double dano, boolean daParaEsquivar) {
        if (golpe == null || !golpe.escudo() || !p.faz("bloqueio")) {
            return false;
        }
        double custo = 5.0 + 0.5 * dano;
        if (stats.getStamina() < custo + 5.0) {
            return false;
        }
        boolean prefere = "colado".equals(estilo) || "trocador".equals(estilo) || "punidor".equals(estilo);
        return prefere || !daParaEsquivar;
    }

    /**
     * O golpe básico: no alcance da arma e à vista, clica a sequência (ou segura o pesado) se dá tempo antes do próximo
     * impacto conhecido: o compromisso do golpe ({@code conjuracao} do kit: preparo + ativo + cancel_at) mais a folga
     * da rede tem de caber. O trocador bate mesmo assim; o punidor só bate sem ameaça à vista (a janela). O pesado sai
     * quando não há ameaça e o mob está parado (atordoado ou longe de golpear).
     */
    private void golpear(BotPlayer bot, int k, LivingEntity alvo, double dist, Vec3 olho, PlayerStats stats) {
        double gap = dist - alvo.getBbWidth() * 0.5;
        if (gap > golpe.alcance() - 0.2 || !vista.visivel(alvo, k)) {
            return;
        }
        int perigoEm = proximoImpacto(k, bot, olho);
        int compromisso = golpe.conjuracao() + p.meiaRede() * 2 + 2;
        boolean seguro = perigoEm < 0 || perigoEm > compromisso
                || p.ousadia() > 0 && rnd.nextDouble() < p.ousadia();
        String estilo = p.estilo();
        if ("punidor".equals(estilo) && perigoEm >= 0 && perigoEm <= compromisso + 4) {
            return;                                    // a janela é o que sobra até o próximo impacto, não a luta sem golpe
        }
        if (!seguro && !"trocador".equals(estilo) && !"colado".equals(estilo)) {
            return;
        }
        if (k < pesadoAte || k <= atacarAte) {
            return;                                    // já está batendo
        }
        if ("kite".equals(estilo)) {
            // o kite (COMBATE_CORPO_A_CORPO 15.7): um clique por vez, da ponta do alcance, e recua na recuperação
            atacarAte = k + 1;
            cliqueBase = k;
            intent = "golpe";
            evento("golpe", o -> o.addProperty("tipo", "sequencia"));
            return;
        }
        boolean parado = alvo.hasEffect(com.oldstories.registry.ModEffects.STUNNED);
        double chancePesado = "punidor".equals(estilo) ? 0.5 : "caotico".equals(estilo) ? 0.35 : 0.2;
        if (p.combo()) {
            // o pesado abre a guarda: quem combina o usa quando há arremate pronto e nenhuma skill para abrir
            chancePesado = abreComPesado(bot, stats, alvo) ? 0.9 : 0.05;
            parado = false;                            // no atordoado, o tempo é do arremate, não de carregar
        }
        if (perigoEm < 0 && (parado || rnd.nextDouble() < chancePesado)) {
            pesadoAte = k + golpe.recarga() + 2;
            intent = "pesado";
            evento("golpe", o -> o.addProperty("tipo", "pesado"));
        } else {
            atacarAte = k + 2 * CADENCIA + rnd.nextInt(CADENCIA * 2);
            cliqueBase = k;
            intent = "golpe";
            evento("golpe", o -> o.addProperty("tipo", "sequencia"));
        }
    }

    /** O estado que o golpe pesado de qualquer arma deixa no alvo. */
    private static final String ABERTO = "oldstories:unbalanced";

    /** Há um arremate para sair logo, o alvo está de guarda fechada e nenhuma skill pronta o abre? */
    private boolean abreComPesado(BotPlayer bot, PlayerStats stats, LivingEntity alvo) {
        if (com.oldstories.combat.melee.Openings.isOpen(alvo)) return false;
        SkillState st = SkillManager.state(bot);
        long agora = bot.serverLevel().getGameTime();
        boolean arremate = false;
        for (Kit s : kit) {
            Skill sk = "golpe".equals(s.tipo()) ? null : skill(bot, s.slot());
            if (sk == null || stats.getStamina() < s.stamina()) continue;
            long falta = st.cooldownUntil(sk) - agora;
            if (falta <= 0 && s.aplica().contains(ABERTO)) return false;
            arremate |= falta <= 40 && s.reage().containsKey(ABERTO);
        }
        return arremate;
    }

    private void registrar(Ameaca a, int k, String acao, int previsto, int tickAcao, double d) {
        estatisticaReacoes++;
        evento("resposta", o -> {
            o.addProperty("golpe", a.g.nome);
            o.addProperty("inicio", a.g.inicio);
            o.addProperty("estimulo", a.g.percebidoEm);
            o.addProperty("rt", a.efetivo - a.g.percebidoEm);
            o.addProperty("n", a.n);
            o.addProperty("visto", a.g.visto);
            o.addProperty("acao", acao);
            o.addProperty("decidiu", k);
            if (previsto >= 0) o.addProperty("previsto", previsto);
            if (tickAcao >= 0) o.addProperty("tick_acao", tickAcao);
            o.addProperty("dist", Math.round(d * 100) / 100.0);
        });
    }

    // --- mover ----------------------------------------------------------------------------------------------------

    /** As teclas de movimento: {frente (−1, 0, 1), esquerda (−1, 0, 1), correr (0, 1)}. */
    private int[] mover(FightRun f, BotPlayer bot, int k, @Nullable LivingEntity alvo, @Nullable Vec3 alvoPos,
                        double dist) {
        Vec3 pos = bot.bodyPos();
        if (!p.faz("andar")) {
            return new int[]{0, 0, 0, 0};
        }
        Vec3 centro = f.worldCenter();
        double raio = f.arena().radius();
        double wx = 0;
        double wz = 0;
        boolean aproximando = false;
        if (alvoPos != null && k >= entrarDe && k <= entrarAte) {
            if (dist > guarda - 0.7) {                           // para dentro da guarda, e fica
                double l = Math.max(1.0E-6, Math.hypot(alvoPos.x - pos.x, alvoPos.z - pos.z));
                wx = (alvoPos.x - pos.x) / l;
                wz = (alvoPos.z - pos.z) / l;
                aproximando = true;
            }
            intent = "entra";
        } else if (alvoPos != null && k >= feixeDe && k <= feixeAte) {
            double dx = pos.x - alvoPos.x;
            double dz = pos.z - alvoPos.z;
            double l = Math.max(1.0E-6, Math.hypot(dx, dz));
            double radial = Math.max(-0.8, Math.min(0.3, (feixePerto - dist) / 2.0));
            ladoAte = Math.max(ladoAte, feixeAte);
            wx = dx / l * radial - dz / l * lado;
            wz = dz / l * radial + dx / l * lado;
            intent = "sai";
        } else if (alvoPos != null && desvioAgora(k) != null) {
            double dx = pos.x - alvoPos.x;
            double dz = pos.z - alvoPos.z;
            double l = Math.max(1.0E-6, Math.hypot(dx, dz));
            wx = -dz / l * lado;
            wz = dx / l * lado;
            intent = "sai";
        } else if (k <= sairAte && sairDe != null && sairDe.isAlive()) {
            Vec3 q = sairPonto != null ? sairPonto : vista.posicao(sairDe, k, pos);
            if (q != null) {
                double dx = pos.x - q.x;
                double dz = pos.z - q.z;
                double l = Math.max(1.0E-6, Math.hypot(dx, dz));
                wx = dx / l;
                wz = dz / l;
                intent = "sai";
            }
        } else if (alvoPos != null) {
            double dx = pos.x - alvoPos.x;
            double dz = pos.z - alvoPos.z;
            double l = Math.max(1.0E-6, Math.hypot(dx, dz));
            double rx = dx / l;
            double rz = dz / l;
            Vec3 alto = "terreno".equals(p.estilo()) ? pontoAlto(f, alvoPos) : null;
            if (alto != null && Math.hypot(alto.x - pos.x, alto.z - pos.z) > 1.0) {
                double ax = alto.x - pos.x;
                double az = alto.z - pos.z;
                double al = Math.hypot(ax, az);
                wx = ax / al;
                wz = az / al;
            } else {
                // a componente radial é contínua (afasta ou aproxima conforme a distância preferida) e a tangente
                // faz rodear: a direção muda devagar, e a mão troca de tecla pouco (como gente)
                double radial = Math.max(-1.0, Math.min(1.0, (preferida - dist) / 1.5));
                boolean cola = alvo != null && atiradores.contains(alvo.getId());
                if ("kite".equals(p.estilo()) && !cola && dist < preferida - 0.3) {
                    radial = 1.0;                                    // o kite recua reto assim que o mob encurta
                }
                boolean roda = !"trocador".equals(p.estilo()) && !"colado".equals(p.estilo())
                        && !"kite".equals(p.estilo()) && !cola;
                double tang = roda ? 0.8 : 0.0;
                if (!roda && Math.abs(radial) < 0.4) radial = 0;     // parado dentro da faixa
                if (golpe != null && (cola || !roda) && dist > preferida + 0.15) {
                    radial = -1.0;                                   // fora do alcance da arma: segue até caber o golpe
                }
                wx = rx * radial - rz * lado * tang;
                wz = rz * radial + rx * lado * tang;
                aproximando = radial < -0.6;
            }
        }
        // longe da parede: puxa para o centro e faz a volta
        double cx = centro.x - pos.x;
        double cz = centro.z - pos.z;
        double dc = Math.hypot(cx, cz);
        if (dc > raio - 3.0 && (wx != 0 || wz != 0)) {
            double peso = Math.min(1.5, (dc - (raio - 3.0)) / 2.0);
            wx += cx / dc * peso;
            wz += cz / dc * peso;
        }
        // o caminho: atrás de uma quina, ou com o reto bloqueado (parede, degrau de 2, buraco), vai pelo A*
        boolean pular = false;
        boolean semVer = alvo != null && alvoPos != null && k > sairAte
                && !Percepcao.semBloco(bot, pos.add(0, bot.getEyeHeight(), 0), alvo);
        Vec3 destino = null;
        if (semVer) {
            // procura o ponto mais perto de onde dá para ver o mob (não o mob: ele pode estar no ar, além da parede)
            if (k >= vistaAte || vistaDe != alvo) {       // sem ponto, também espera: a busca é cara
                vistaPara = pontoComVisao(bot, pos, alvo, centro, raio);
                vistaAte = k + 20;
                vistaDe = alvo;
            }
            destino = vistaPara;
            intent = "contorna";
        } else if (Math.hypot(wx, wz) >= 1.0E-3) {
            double l = Math.hypot(wx, wz);
            destino = new Vec3(pos.x + wx / l * 3.0, pos.y, pos.z + wz / l * 3.0);
        }
        if (k < presoAte && alvoPos != null && !semVer) {
            destino = alvoPos;                 // preso: vai até o mob pelo caminho por um tempo
        }
        if (destino != null && (semVer || k < presoAte || !Caminho.reto(bot.serverLevel(), pos, destino))) {
            if (rota.isEmpty() || k >= replanejar || rotaPara == null || rotaPara.distanceTo(destino) > 2.0) {
                rota.clear();
                rota.addAll(Caminho.achar(bot.serverLevel(), pos, destino, centro, raio, 3000));
                rotaPara = destino;
                replanejar = k + 10;
            }
            while (!rota.isEmpty() && Math.hypot(rota.get(0).x - pos.x, rota.get(0).z - pos.z) < 0.6) {
                rota.remove(0);
            }
            if (rota.isEmpty() && semVer) {
                wx = destino.x - pos.x;        // o último passo: na beira do bloco a quina ainda tapa a visão
                wz = destino.z - pos.z;
            }
            if (!rota.isEmpty()) {
                Vec3 w = rota.get(0);
                double ax = w.x - pos.x;
                double az = w.z - pos.z;
                double al = Math.max(1.0E-6, Math.hypot(ax, az));
                wx = ax / al;
                wz = az / al;
                pular = w.y > pos.y + 0.5 && al < 1.6;
                usouCaminho++;
            }
        } else {
            rota.clear();
        }
        if (semVer && destino == null) {
            wx = 0;                            // não há de onde ver: fica (não é estar preso)
            wz = 0;
        } else if (semVer && Math.hypot(destino.x - pos.x, destino.z - pos.z) < 0.2) {
            wx = 0;                            // chegou ao ponto de onde a visão deveria abrir: procura outro
            wz = 0;
            vistaAte = Math.min(vistaAte, k + 3);
        }
        // preso: querendo andar e quase parado por 30 ticks (a luta registra; o cérebro tenta o caminho até o mob)
        boolean querAndar = Math.hypot(wx, wz) >= 1.0E-3;
        if (k % 30 == 0) {
            if (presoDe != null && querAndarTicks >= 24 && Math.hypot(pos.x - presoDe.x, pos.z - presoDe.z) < 0.5
                    && k >= presoAte) {
                presoAte = k + 40;
                rota.clear();
                evento("bot_preso", o -> o.addProperty("onde", Math.round(pos.x) + "," + Math.round(pos.z)));
            }
            presoDe = pos;
            querAndarTicks = 0;
        }
        if (querAndar) querAndarTicks++;
        double wl = Math.hypot(wx, wz);
        double frente = 0;
        double esquerda = 0;
        if (wl >= 1.0E-3) {
            wx /= wl;
            wz /= wl;
            double rad = motor.yaw * Mth.DEG_TO_RAD;
            frente = wx * -Math.sin(rad) + wz * Math.cos(rad);
            esquerda = wx * Math.cos(rad) + wz * Math.sin(rad);
        }
        int[] t = teclas(k, frente, esquerda);
        // quem luta corpo a corpo corre para fechar qualquer vão: andando, o arqueiro que recua nunca é alcançado
        boolean correr = aproximando && t[0] == 1 && t[1] == 0 && dist > preferida + (golpe != null ? 1.2 : 3.0);
        return new int[]{t[0], t[1], correr ? 1 : 0, pular ? 1 : 0};
    }

    /**
     * As teclas de direção com a mão de gente: a combinação (das 8, ou nenhuma) que mais se aproxima da direção
     * desejada, mas só troca a que está apertada depois de segurá-la {@link #SEGURA} ticks (~200 ms) e se a nova for
     * claramente melhor (histerese). Sem isso, rodear um mob troca de tecla quase todo tick (mais de 900 ações por
     * minuto: nenhuma pessoa faz isso).
     */
    private int[] teclas(int k, double frente, double esquerda) {
        int segura = p.perfeito() ? 1 : SEGURA;
        double l = Math.hypot(frente, esquerda);
        int[] melhor = {0, 0};
        double nota = l < 1.0E-3 ? 1.0 : 0.0;     // parado vale 1 quando não há para onde ir
        double notaAtual = nota(teclaF, teclaE, frente, esquerda, l);
        if (l >= 1.0E-3) {
            for (int f = -1; f <= 1; f++) {
                for (int e = -1; e <= 1; e++) {
                    if (f == 0 && e == 0) continue;
                    double n = nota(f, e, frente, esquerda, l);
                    if (n > nota) {
                        nota = n;
                        melhor = new int[]{f, e};
                    }
                }
            }
        }
        boolean diferente = melhor[0] != teclaF || melhor[1] != teclaE;
        if (diferente && k - teclaDesde >= segura && (nota - notaAtual > 0.15 || teclaF == 0 && teclaE == 0)) {
            teclaF = melhor[0];
            teclaE = melhor[1];
            teclaDesde = k;
        }
        return new int[]{teclaF, teclaE};
    }

    private static double nota(int f, int e, double frente, double esquerda, double l) {
        if (f == 0 && e == 0) return l < 1.0E-3 ? 1.0 : 0.0;
        if (l < 1.0E-3) return 0.0;
        return (f * frente + e * esquerda) / (Math.hypot(f, e) * l);
    }

    /**
     * O ponto mais perto do bot (anéis de 1 a 14 blocos) em que dá para ficar de pé e de onde os olhos veem o centro
     * do mob, sem sair da arena. Nulo se não há.
     */
    @Nullable
    private static Vec3 pontoComVisao(BotPlayer bot, Vec3 pos, LivingEntity mob, Vec3 centro, double raio) {
        net.minecraft.server.level.ServerLevel level = bot.serverLevel();
        int y0 = (int) Math.floor(pos.y + 0.01);
        double olhos = bot.getEyeHeight();
        for (int r = 1; r <= 14; r++) {
            int passos = Math.max(8, r * 6);
            Vec3 melhor = null;
            double melhorD = Double.MAX_VALUE;
            for (int i = 0; i < passos; i++) {
                double a = i * Math.PI * 2 / passos;
                int x = (int) Math.floor(pos.x + r * Math.cos(a));
                int z = (int) Math.floor(pos.z + r * Math.sin(a));
                if (Math.abs(x + 0.5 - centro.x) > raio - 1 || Math.abs(z + 0.5 - centro.z) > raio - 1) continue;
                Integer y = null;
                for (int dy = 3; dy >= -4 && y == null; dy--) {
                    if (Caminho.dePe(level, x, y0 + dy, z)) y = y0 + dy;
                }
                if (y == null) continue;
                Vec3 p = new Vec3(x + 0.5, y, z + 0.5);
                if (!Percepcao.semBloco(bot, p.add(0, olhos, 0), mob)) continue;
                double d = p.distanceTo(mob.position());
                if (d < melhorD) {
                    melhorD = d;
                    melhor = p;
                }
            }
            if (melhor != null) return melhor;
        }
        return null;
    }

    @Nullable
    private Vec3 pontoAlto(FightRun f, Vec3 mob) {
        Vec3 melhor = null;
        for (Vec3 q : f.worldPoints()) {
            if (q.y < f.origin().getY() + 0.9) continue;
            if (Math.hypot(q.x - mob.x, q.z - mob.z) < preferida) continue;
            if (melhor == null || q.y > melhor.y) melhor = q;
        }
        return melhor;
    }

    // --- o kit ----------------------------------------------------------------------------------------------------

    @Nullable
    private Kit kitDo(String tipo) {
        for (Kit s : kit) if (s.tipo().equals(tipo)) return s;
        return null;
    }

    @Nullable
    private Kit kitSlot(int slot) {
        for (Kit s : kit) if (s.slot() == slot) return s;
        return null;
    }

    @Nullable
    public static Skill skill(BotPlayer bot, int slot) {
        return com.oldstories.skill.SkillTrees.skillInSlot(PlayerStatsManager.get(bot), slot);
    }

    private void evento(String tipo, java.util.function.Consumer<JsonObject> f) {
        JsonObject o = new JsonObject();
        o.addProperty("t", tickAtual);
        o.addProperty("tipo", tipo);
        f.accept(o);
        eventos.add(o);
    }

    /** Para os testes: quantas respostas o cérebro registrou. */
    int reacoes() {
        return estatisticaReacoes;
    }

}
