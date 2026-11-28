package com.oldstories.contract;

import java.time.Instant;
import java.time.ZoneId;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.HashSet;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Map;
import java.util.Optional;
import java.util.Random;
import java.util.Set;
import java.util.TreeMap;
import java.util.UUID;

import com.oldstories.dialogue.DialogueCondition;
import com.oldstories.poster.PosterBlockEntity;
import com.oldstories.quest.Quest;
import com.oldstories.quest.QuestManager;
import com.oldstories.quest.QuestObjective;
import com.oldstories.quest.QuestObjectives;

import net.minecraft.core.HolderLookup;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.nbt.ListTag;
import net.minecraft.nbt.StringTag;
import net.minecraft.nbt.Tag;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.level.saveddata.SavedData;

/**
 * O estado dos quadros de contratos (HISTORIA_MODELO.md seção 13), salvo no mundo
 * ({@code data/oldstories_contract_boards.dat}): o sorteio da janela atual de cada quadro e quem já arrancou qual
 * cartaz. O mesmo para todos os jogadores.
 *
 * <p><b>Sorteio.</b> Uma janela dura {@code hours} horas do relógio local do servidor. Quando a janela muda, o
 * quadro sorteia de novo, uma vaga por vez: sem repetir o alvo (o mob do contrato) na mesma janela nem os alvos da
 * janela anterior (se faltar contrato, essa regra cede; se ainda faltar, a vaga fica vazia). Entram os contratos
 * vivos cujo {@code when} vale no mundo. É o mesmo cálculo de {@code worldgen/historia/contratos.py} (sortear), com a
 * mesma semente e o mesmo {@link Random}: os testes de lá dizem o que o jogo mostra.
 *
 * <p><b>Quem pegou leva.</b> Aceitar tira o cartaz da vaga para todos até a próxima janela.
 */
public final class ContractBoards extends SavedData {
    private static final String NAME = "oldstories_contract_boards";
    /** A cada quantos ticks do servidor os quadros conferem se a janela mudou. */
    private static final int CHECK_TICKS = 200;

    /** Uma vaga como o cartaz a vê: o contrato sorteado (vazio = nada) e se alguém já o levou. */
    public record Slot(Optional<ResourceLocation> contract, boolean taken) {
        public static final Slot EMPTY = new Slot(Optional.empty(), false);
    }

    /** Por que não deu para arrancar o cartaz. */
    public enum TakeResult { OK, NO_BOARD, EMPTY, TAKEN, REFUSED }

    private static final class State {
        long window = Long.MIN_VALUE;
        final List<Optional<ResourceLocation>> slots = new ArrayList<>();
        final List<String> targets = new ArrayList<>();
        final Map<Integer, UUID> taken = new TreeMap<>();
    }

    private final Map<ResourceLocation, State> states = new HashMap<>();
    /** Janelas a mais por quadro, para o GM testar a troca sem esperar ({@code /oldstories board next}). */
    private final Map<ResourceLocation, Long> offsets = new HashMap<>();

    public static ContractBoards get(MinecraftServer server) {
        return server.overworld().getDataStorage()
                .computeIfAbsent(new SavedData.Factory<>(ContractBoards::new, ContractBoards::load), NAME);
    }

    // --- consultas

    /** A vaga {@code slot} (1..slots) do quadro, na janela de agora. */
    public static Slot slot(MinecraftServer server, ResourceLocation boardId, int slot) {
        ContractBoards boards = get(server);
        State state = boards.current(server, boardId);
        if (state == null || slot < 1 || slot > state.slots.size()) {
            return Slot.EMPTY;
        }
        return new Slot(state.slots.get(slot - 1), state.taken.containsKey(slot));
    }

    /** Segundos até a próxima troca do quadro (para a tela e o comando). */
    public static long secondsToNext(ResourceLocation boardId) {
        ContractBoard board = ContractBoard.BOARDS.get(boardId);
        if (board == null) {
            return 0;
        }
        long period = board.hours() * 3600L;
        long now = localSeconds();
        return period - Math.floorMod(now, period);
    }

    /** Linhas para o GM: janela, cada vaga e quem levou. */
    public static List<String> describe(MinecraftServer server, ResourceLocation boardId) {
        List<String> lines = new ArrayList<>();
        State state = get(server).current(server, boardId);
        if (state == null) {
            return lines;
        }
        lines.add("janela " + state.window + " (troca em " + secondsToNext(boardId) / 60 + " min)");
        for (int i = 0; i < state.slots.size(); i++) {
            int slot = i + 1;
            String contract = state.slots.get(i).map(ResourceLocation::toString).orElse("(vazia)");
            UUID who = state.taken.get(slot);
            ServerPlayer player = who == null ? null : server.getPlayerList().getPlayer(who);
            String taken = who == null ? "" : " — levado por " + (player != null ? player.getName().getString() : who);
            lines.add(slot + ": " + contract + taken);
        }
        return lines;
    }

    // --- ações

    /** O jogador arranca o cartaz da vaga: começa o contrato e a vaga fica tomada para todos. */
    public static TakeResult take(ServerPlayer player, ResourceLocation boardId, int slot) {
        MinecraftServer server = player.getServer();
        if (server == null) {
            return TakeResult.NO_BOARD;
        }
        ContractBoards boards = get(server);
        State state = boards.current(server, boardId);
        if (state == null) {
            return TakeResult.NO_BOARD;
        }
        if (slot < 1 || slot > state.slots.size() || state.slots.get(slot - 1).isEmpty()) {
            return TakeResult.EMPTY;
        }
        if (state.taken.containsKey(slot)) {
            return TakeResult.TAKEN;
        }
        ResourceLocation contract = state.slots.get(slot - 1).get();
        if (!QuestManager.startContract(player, contract)) {
            return TakeResult.REFUSED;
        }
        state.taken.put(slot, player.getUUID());
        boards.setDirty();
        PosterBlockEntity.resendBoard(boardId);
        return TakeResult.OK;
    }

    /** GM: pula para a próxima janela (sorteia de novo e devolve os cartazes à parede). */
    public static void next(MinecraftServer server, ResourceLocation boardId) {
        ContractBoards boards = get(server);
        boards.offsets.merge(boardId, 1L, Long::sum);
        boards.setDirty();
        boards.current(server, boardId);
        PosterBlockEntity.resendBoard(boardId);
    }

    /** Confere de tempos em tempos se a janela de algum quadro mudou; se mudou, sorteia e reenvia os cartazes. */
    public static void tick(MinecraftServer server) {
        if (server.getTickCount() % CHECK_TICKS != 0) {
            return;
        }
        ContractBoards boards = get(server);
        for (ResourceLocation boardId : List.copyOf(ContractBoard.BOARDS.ids())) {
            State before = boards.states.get(boardId);
            long window = before == null ? Long.MIN_VALUE : before.window;
            State after = boards.current(server, boardId);
            if (after != null && after.window != window) {
                PosterBlockEntity.resendBoard(boardId);
            }
        }
    }

    // --- sorteio

    private static long localSeconds() {
        Instant now = Instant.now();
        return now.getEpochSecond() + ZoneId.systemDefault().getRules().getOffset(now).getTotalSeconds();
    }

    private long window(ResourceLocation boardId, ContractBoard board) {
        return Math.floorDiv(localSeconds(), board.hours() * 3600L) + offsets.getOrDefault(boardId, 0L);
    }

    /** O estado da janela de agora; sorteia de novo se a janela mudou (ou o número de vagas). Null sem quadro. */
    private State current(MinecraftServer server, ResourceLocation boardId) {
        ContractBoard board = ContractBoard.BOARDS.get(boardId);
        if (board == null) {
            return null;
        }
        long window = window(boardId, board);
        State state = states.get(boardId);
        if (state != null && state.window == window && state.slots.size() == board.slots()) {
            return state;
        }
        Set<String> previous = state == null ? Set.of() : new HashSet<>(state.targets);
        State fresh = new State();
        fresh.window = window;
        for (ResourceLocation contract : draw(server, boardId, board, window, previous)) {
            fresh.slots.add(Optional.ofNullable(contract));
            fresh.targets.add(contract == null ? "" : target(QuestManager.QUESTS.get(contract)));
        }
        states.put(boardId, fresh);
        setDirty();
        return fresh;
    }

    private record Candidate(ResourceLocation id, String target, int weight) {}

    /** O sorteio (igual a {@code contratos.sortear}). Uma entrada por vaga; null = vaga vazia. */
    static List<ResourceLocation> draw(MinecraftServer server, ResourceLocation boardId, ContractBoard board,
                                       long window, Set<String> previous) {
        List<Candidate> candidates = new ArrayList<>();
        for (ResourceLocation id : board.contracts()) {
            Quest quest = QuestManager.QUESTS.get(id);
            if (quest == null || quest.retired() || !quest.isContract() || quest.objectives().isEmpty()) {
                continue;
            }
            boolean open = true;
            for (DialogueCondition condition : quest.contract().get().when()) {
                if (!Boolean.TRUE.equals(condition.testWorld(server))) {
                    open = false;
                    break;
                }
            }
            if (open) {
                candidates.add(new Candidate(id, target(quest), quest.contract().get().weight()));
            }
        }
        Random random = new Random(mix(boardId.toString().hashCode() * 31L + window));
        Set<String> used = new LinkedHashSet<>();
        List<ResourceLocation> out = new ArrayList<>();
        for (int i = 0; i < board.slots(); i++) {
            List<Candidate> options = candidates.stream()
                    .filter(c -> !used.contains(c.target()) && !previous.contains(c.target())).toList();
            if (options.isEmpty()) {
                options = candidates.stream().filter(c -> !used.contains(c.target())).toList();
            }
            if (options.isEmpty()) {
                out.add(null);
                continue;
            }
            int roll = random.nextInt(options.stream().mapToInt(Candidate::weight).sum());
            for (Candidate option : options) {
                if (roll < option.weight()) {
                    out.add(option.id());
                    used.add(option.target());
                    break;
                }
                roll -= option.weight();
            }
        }
        return out;
    }

    /** splitmix64: sementes vizinhas (janelas seguidas) não dão primeiros números parecidos no Random. */
    static long mix(long x) {
        long z = x + 0x9E3779B97F4A7C15L;
        z = (z ^ (z >>> 30)) * 0xBF58476D1CE4E5B9L;
        z = (z ^ (z >>> 27)) * 0x94D049BB133111EBL;
        return z ^ (z >>> 31);
    }

    /** O que o contrato pede, para não repetir: "kill:oldstories:corrupted_wolf" (como o motor em Python). */
    static String target(Quest quest) {
        if (quest == null || quest.objectives().isEmpty()) {
            return "";
        }
        QuestObjective first = quest.objectives().get(0);
        if (first instanceof QuestObjectives.Kill kill) {
            return "kill:" + kill.mob();
        }
        if (first instanceof QuestObjectives.Collect collect) {
            return "collect:" + BuiltInRegistries.ITEM.getKey(collect.item());
        }
        if (first instanceof QuestObjectives.Talk talk) {
            return "talk:" + talk.npc();
        }
        if (first instanceof QuestObjectives.Reach reach) {
            return "reach:" + reach.place();
        }
        if (first instanceof QuestObjectives.Deliver deliver) {
            return "deliver:" + BuiltInRegistries.ITEM.getKey(deliver.item());
        }
        return "other:" + first.getClass().getSimpleName();
    }

    // --- save

    @Override
    public CompoundTag save(CompoundTag tag, HolderLookup.Provider registries) {
        CompoundTag boards = new CompoundTag();
        states.forEach((id, state) -> {
            CompoundTag entry = new CompoundTag();
            entry.putLong("window", state.window);
            ListTag slots = new ListTag();
            state.slots.forEach(slot -> slots.add(StringTag.valueOf(slot.map(ResourceLocation::toString).orElse(""))));
            entry.put("slots", slots);
            ListTag targets = new ListTag();
            state.targets.forEach(target -> targets.add(StringTag.valueOf(target)));
            entry.put("targets", targets);
            CompoundTag taken = new CompoundTag();
            state.taken.forEach((slot, who) -> taken.putUUID(Integer.toString(slot), who));
            entry.put("taken", taken);
            boards.put(id.toString(), entry);
        });
        tag.put("boards", boards);
        CompoundTag offsetTag = new CompoundTag();
        offsets.forEach((id, offset) -> offsetTag.putLong(id.toString(), offset));
        tag.put("offsets", offsetTag);
        return tag;
    }

    private static ContractBoards load(CompoundTag tag, HolderLookup.Provider registries) {
        ContractBoards out = new ContractBoards();
        CompoundTag boards = tag.getCompound("boards");
        for (String key : boards.getAllKeys()) {
            ResourceLocation id = ResourceLocation.tryParse(key);
            if (id == null) {
                continue;
            }
            CompoundTag entry = boards.getCompound(key);
            State state = new State();
            state.window = entry.getLong("window");
            for (Tag slot : entry.getList("slots", Tag.TAG_STRING)) {
                String value = slot.getAsString();
                state.slots.add(value.isEmpty() ? Optional.empty() : Optional.ofNullable(ResourceLocation.tryParse(value)));
            }
            for (Tag target : entry.getList("targets", Tag.TAG_STRING)) {
                state.targets.add(target.getAsString());
            }
            CompoundTag taken = entry.getCompound("taken");
            for (String slot : taken.getAllKeys()) {
                try {
                    state.taken.put(Integer.parseInt(slot), taken.getUUID(slot));
                } catch (NumberFormatException ignored) {
                    // vaga com nome estranho no save: ignora
                }
            }
            out.states.put(id, state);
        }
        CompoundTag offsetTag = tag.getCompound("offsets");
        for (String key : offsetTag.getAllKeys()) {
            ResourceLocation id = ResourceLocation.tryParse(key);
            if (id != null) {
                out.offsets.put(id, offsetTag.getLong(key));
            }
        }
        return out;
    }
}
