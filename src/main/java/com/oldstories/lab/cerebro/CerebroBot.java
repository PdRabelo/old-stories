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
    public void impacto(FightRun f, LivingEntity mob, String chave, String desfecho, int k) {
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
                ameacas.add(new Ameaca(g, g.percebidoEm + rt, n));
            }
        }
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

        // a câmera: no alvo (com antecipação, se um projétil vai sair)
        if (alvo != null && alvoPos != null) {
            Vec3 mira = alvoPos.add(0, alvo.getBbHeight() * 0.5, 0);
            Kit proj = skillTentando >= 0 && kitSlot(skillTentando) != null ? kitSlot(skillTentando) : enchimento();
            if (proj != null && "projetil".equals(proj.tipo()) && proj.velocidade() > 0
                    && (skillTentando == proj.slot() || motor.temSkillAgendada())) {
                double voo = Math.min(10.0, dist / proj.velocidade());
                Vec3 v = vista.velocidade(alvo, k);
                mira = mira.add(v.x * voo, 0, v.z * voo);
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
            } else if (a.tipo == Motor.Tipo.SKILL) {
                skillTentando = a.slot;
                skillDesde = k;
            }
        }
        // a skill sai com a mira do tick anterior: só aperta com a câmera assentada (ou desiste depois de 8 ticks)
        if (skillTentando >= 0) {
            Kit tentando = kitSlot(skillTentando);
            boolean mirada = tentando != null && ("projetil".equals(tentando.tipo()) || "onda".equals(tentando.tipo()));
            if (motor.foraDoAlvo() <= 4F || p.perfeito() || !mirada) {
                skill = skillTentando;
                skillTentando = -1;
                int s = skill;
                evento("conjurou", o -> o.addProperty("slot", s));
            } else if (k - skillDesde > 8) {
                skillTentando = -1;
            }
        }
        pular = Cerebros.wantsJump(bot) || teclas[3] == 1;
        boolean[] botoes = botoesCorpoACorpo(k, esquiva);
        return new InputFrame(k, teclas[0] > 0, teclas[0] < 0, teclas[1] > 0, teclas[1] < 0, pular, false,
                correr, motor.yaw, motor.pitch, skill, esquiva, 1).withMelee(botoes[0], botoes[1]);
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
            return k > a.g.inicio + ultimo + 3 && k > a.efetivo;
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
            double folga = switch (p.estilo()) {
                case "kite" -> 0.15;
                case "kiter", "punidor", "esquivador" -> 0.4;
                case "caotico" -> 0.2 + rnd.nextDouble() * 0.8;
                default -> 0.9;
            };
            preferida = golpe.alcance() + alvo.getBbWidth() * 0.5 - folga;
        }

        // 3) atacar
        if (golpe != null && alvo != null && !motor.temEsquivaAgendada() && k > bloquearAte) {
            golpear(bot, k, alvo, dist, olho, stats);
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
        for (Kit s : kit) {
            if ("golpe".equals(s.tipo())) continue;            // o golpe básico é do golpear()
            Skill skill = skill(bot, s.slot());
            if (skill == null || agora < st.cooldownUntil(skill) || stats.getMana() < s.mana()) continue;
            double valor;
            switch (s.tipo()) {
                case "defesa" -> {
                    boolean precisa = vidaFrac < 0.5F || perigoEm >= 0 && perigoEm <= 6 && !podeEsquivar(k, stats)
                            || "trocador".equals(p.estilo()) && perigoEm >= 0 && perigoEm <= 10;
                    valor = precisa ? 100 : 0;
                }
                case "area_propria" -> {
                    boolean perto = gap <= s.alcance() - 0.6;
                    boolean seguro = perigoEm < 0 || perigoEm > s.conjuracao() + 2 || "trocador".equals(p.estilo());
                    // quem encostou: a área (que empurra) vira a ferramenta de afastar, para todo estilo
                    double peso = gap < 2.0 ? Math.max(1.5, pesoArea()) : pesoArea();
                    valor = perto && seguro ? s.danoCom(inteligencia, poder) * peso : 0;
                }
                case "onda" -> {
                    // a onda no chão anda reto para a frente: precisa de linha de visão e de tempo para conjurar
                    boolean noAlcance = gap <= s.alcance() - 1.0 && visivel;
                    boolean seguro = perigoEm < 0 || perigoEm > s.conjuracao() + 2 || "trocador".equals(p.estilo());
                    valor = noAlcance && seguro ? s.danoCom(inteligencia, poder) : 0;
                }
                case "projetil" -> {
                    boolean noAlcance = gap <= s.alcance() - 0.3 && visivel;
                    valor = noAlcance ? s.danoCom(inteligencia, poder) : 0;
                }
                default -> valor = gap <= s.alcance() && visivel ? s.danoCom(inteligencia, poder) * 0.5 : 0;
            }
            if ("punidor".equals(p.estilo()) && !"defesa".equals(s.tipo()) && perigoEm >= 0 && perigoEm < 14) {
                valor = 0;   // o punidor espera a janela
            }
            if ("caotico".equals(p.estilo()) && valor > 0) valor *= 0.5 + rnd.nextDouble();
            if (valor > melhor) {
                melhor = valor;
                escolhido = s;
            }
        }
        if (escolhido != null) {
            Kit s = escolhido;
            motor.conjurar(k + 1, s.slot(), s.tipo());
            intent = "conjura:" + s.tipo();
        } else if (!respondeu) {
            intent = dist > preferida + 0.6 ? "aproxima" : dist < preferida - 0.6 ? "recua" : "rodeia";
        }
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
            if ("projetil".equals(s.tipo()) && (melhor == null || s.recarga() < melhor.recarga())) melhor = s;
        }
        return melhor;
    }

    private double distanciaPreferida() {
        Kit proj = enchimento();
        Kit area = kitDo("area_propria");
        double longe = proj == null ? 5.0 : proj.alcance() * 0.85;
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
            Vec3 q = vista.posicao(a.g.mob, k, olho);
            double d = q == null ? 3.0 : Math.hypot(q.x - olho.x, q.z - olho.z);
            Conhecimento.Golpe c = sabe.get(a.g.nome);
            if (c == null || c.impactos().isEmpty()) {
                if (d <= ALCANCE_GENERICO + a.g.mob.getBbWidth() * 0.5 && k <= a.efetivo + 20) menor = 0;
                continue;
            }
            for (Conhecimento.Impacto i : c.impactos()) {
                int t = a.g.inicio + i.t() - k;
                double alcance = i.alcance() > 0 ? i.alcance() : ALCANCE_GENERICO + a.g.mob.getBbWidth() * 0.5;
                if (t >= 0 && d <= alcance + 0.6 && (menor < 0 || t < menor)) menor = t;
            }
        }
        return menor;
    }

    private boolean podeEsquivar(int k, PlayerStats stats) {
        return k >= ultimaEsquiva + ESQUIVA_RECARGA && stats.getStamina() >= ESQUIVA_CUSTO;
    }

    /** Planeja a resposta a uma ameaça (uma vez por impacto conhecido, ou uma vez se o golpe é desconhecido). */
    private boolean responder(FightRun f, BotPlayer bot, PlayerStats stats, int k, Ameaca a, Vec3 olho,
                              float vidaFrac) {
        Vec3 q = vista.posicao(a.g.mob, k, olho);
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
            if (golpe != null && golpe.escudo() && stats.getStamina() >= 20F && !"esquivador".equals(estilo)) {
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
            int T = a.g.inicio + i.t();          // o tick do impacto no servidor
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
            boolean daParaEsquivar = stats.getStamina() >= ESQUIVA_CUSTO && aperto >= ultimaEsquiva + ESQUIVA_RECARGA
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
     * O escudo responde a este impacto? Só com escudo e stamina para pagar o bloqueio (5 + metade do dano, com folga);
     * quem gosta de ficar colado (colado, trocador, punidor) prefere bloquear e seguir no alcance; os outros só quando
     * a esquiva não dá.
     */
    private boolean podeBloquear(PlayerStats stats, String estilo, double dano, boolean daParaEsquivar) {
        if (golpe == null || !golpe.escudo()) {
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
        boolean seguro = perigoEm < 0 || perigoEm > compromisso;
        String estilo = p.estilo();
        if ("punidor".equals(estilo) && perigoEm >= 0) {
            return;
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
        Vec3 centro = f.worldCenter();
        double raio = f.arena().radius();
        double wx = 0;
        double wz = 0;
        boolean aproximando = false;
        if (k <= sairAte && sairDe != null && sairDe.isAlive()) {
            Vec3 q = vista.posicao(sairDe, k, pos);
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
                if ("kite".equals(p.estilo()) && dist < preferida - 0.3) {
                    radial = 1.0;                                    // o kite recua reto assim que o mob encurta
                }
                boolean roda = !"trocador".equals(p.estilo()) && !"colado".equals(p.estilo())
                        && !"kite".equals(p.estilo());
                double tang = roda ? 0.8 : 0.0;
                if (!roda && Math.abs(radial) < 0.4) radial = 0;     // parado dentro da faixa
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
            if (vistaPara == null || k >= vistaAte || vistaDe != alvo) {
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
        } else if (semVer && Math.hypot(destino.x - pos.x, destino.z - pos.z) < 0.7) {
            wx = 0;                            // chegou ao ponto de onde a visão deveria abrir: espera
            wz = 0;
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
        boolean correr = aproximando && t[0] == 1 && t[1] == 0 && dist > preferida + 3.0;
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
