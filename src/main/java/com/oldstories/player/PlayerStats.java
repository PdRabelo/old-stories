package com.oldstories.player;

import java.util.EnumMap;
import java.util.HashMap;
import java.util.LinkedHashMap;
import java.util.Map;
import java.util.Optional;

import com.mojang.serialization.Codec;
import com.mojang.serialization.codecs.RecordCodecBuilder;

import net.minecraft.resources.ResourceLocation;

/**
 * Dados de RPG de um jogador: nível, XP, atributos, mana, stamina, moedas, classe e árvore de skills
 * ({@link SkillProgress}, docs/CLASSES_MAGO.md).
 * Salvo junto com o jogador (attachment) e mantido após a morte.
 * A vida usa a vida do próprio Minecraft, com o máximo ajustado por atributo.
 */
public class PlayerStats {
    public static final Codec<PlayerStats> CODEC = RecordCodecBuilder.create(instance -> instance.group(
            Codec.INT.optionalFieldOf("level", 1).forGetter(PlayerStats::getLevel),
            Codec.INT.optionalFieldOf("xp", 0).forGetter(PlayerStats::getXp),
            Codec.INT.optionalFieldOf("unspent_points", 0).forGetter(PlayerStats::getUnspentPoints),
            Codec.unboundedMap(Codec.STRING, Codec.INT).optionalFieldOf("attributes", Map.of()).forGetter(PlayerStats::attributesById),
            Codec.FLOAT.optionalFieldOf("mana", 0F).forGetter(PlayerStats::getMana),
            Codec.FLOAT.optionalFieldOf("stamina", 0F).forGetter(PlayerStats::getStamina),
            Codec.BOOL.optionalFieldOf("initialized", false).forGetter(PlayerStats::isInitialized),
            // Save sem "class" é de antes do Aprendiz: era Mago (o padrão de então) e continua Mago.
            Codec.STRING.optionalFieldOf("class", ClassDefinition.LEGACY_DEFAULT.toString())
                    .forGetter(stats -> stats.getClassId().toString()),
            Codec.INT.optionalFieldOf("coins", 0).forGetter(PlayerStats::getCoins),
            SkillProgress.CODEC.optionalFieldOf("skills").forGetter(stats -> Optional.of(stats.skills))
    ).apply(instance, PlayerStats::new));

    private ResourceLocation classId;
    private int level;
    private int xp;
    private int unspentPoints;
    private final EnumMap<RpgAttribute, Integer> attributes = new EnumMap<>(RpgAttribute.class);
    private float mana;
    private float stamina;
    private boolean initialized;
    private int coins;
    private final SkillProgress skills;

    // Estado temporário, não salvo.
    private long lastHurtGameTime = Long.MIN_VALUE / 2;
    /** Último momento de combate: levou dano, causou dano ou conjurou (regeneração de mana fora de combate). */
    private long lastCombatGameTime = Long.MIN_VALUE / 2;
    private boolean dirty = true;
    /** O que o equipamento ativo soma (docs/EQUIPAMENTO.md), posto pelo PlayerStatsManager.refresh. */
    private Map<String, Float> equipment = Map.of();
    /** O que as passivas aprendidas somam (docs/CLASSES_MAGO.md 6.1), posto pelo PlayerStatsManager.refresh. */
    private Map<String, Float> passives = Map.of();
    /** O que um estado passageiro soma (Inabalável, Sangue Quente); não é salvo. Posto pelo {@code WarriorStates}. */
    private Map<String, Float> passing = Map.of();
    /** Os números calculados; null = recalcular (mudou nível, atributo, equipamento ou as regras). */
    private CharacterStats cached;
    private int cachedVersion = -1;

    public PlayerStats() {
        this(1, 0, 0, Map.of(), 0F, 0F, false, ClassDefinition.DEFAULT.toString(), 0, Optional.empty());
    }

    private PlayerStats(int level, int xp, int unspentPoints, Map<String, Integer> attributesById,
                        float mana, float stamina, boolean initialized, String classId, int coins,
                        Optional<SkillProgress> skills) {
        this.coins = Math.max(0, coins);
        this.skills = skills.orElseGet(SkillProgress::new);
        this.classId = ClassDefinition.normalizeId(classId);
        this.level = Math.max(1, Math.min(level, StatFormulas.MAX_LEVEL));
        this.xp = Math.max(0, xp);
        this.unspentPoints = Math.max(0, unspentPoints);
        for (RpgAttribute attribute : RpgAttribute.values()) {
            int value = attributesById.getOrDefault(attribute.id(), StatFormulas.BASE_ATTRIBUTE);
            this.attributes.put(attribute, Math.max(StatFormulas.BASE_ATTRIBUTE, value));
        }
        this.mana = mana;
        this.stamina = stamina;
        this.initialized = initialized;
    }

    private Map<String, Integer> attributesById() {
        Map<String, Integer> map = new LinkedHashMap<>();
        attributes.forEach((attribute, value) -> map.put(attribute.id(), value));
        return map;
    }

    // --- Valores derivados ---

    /** Os números do personagem (base + nível + atributos + equipamento), recalculados só quando algo muda. */
    /** Quantas teclas de skill este personagem tem: a décima é a da esquiva, e só sobra em quem não esquiva. */
    public int barKeys() {
        return stats().canDodge() ? ClassDefinition.SKILL_BAR_SIZE - 1 : ClassDefinition.SKILL_BAR_SIZE;
    }

    public CharacterStats stats() {
        if (cached == null || cachedVersion != StatFormulas.rulesVersion()) {
            Map<String, Float> extra = equipment;
            if (!passives.isEmpty()) {
                Map<String, Float> merged = new HashMap<>(equipment);
                passives.forEach((k, v) -> merged.merge(k, v, Float::sum));
                extra = merged;
            }
            if (!passing.isEmpty()) {
                Map<String, Float> merged = new HashMap<>(extra);
                passing.forEach((k, v) -> merged.merge(k, v, Float::sum));
                extra = merged;
            }
            cached = CharacterStats.compute(level, attributes, extra);
            cachedVersion = StatFormulas.rulesVersion();
        }
        return cached;
    }

    public void setEquipment(Map<String, Float> equipment) {
        this.equipment = Map.copyOf(equipment);
        this.cached = null;
        markDirty();
    }

    public void setPassives(Map<String, Float> passives) {
        if (!passives.equals(this.passives)) {
            this.passives = Map.copyOf(passives);
            this.cached = null;
            markDirty();
        }
    }

    /** Troca o que os estados passageiros somam; vai para o cliente na próxima sincronia. */
    public void setPassing(Map<String, Float> passing) {
        if (!passing.equals(this.passing)) {
            this.passing = Map.copyOf(passing);
            this.cached = null;
            markDirty();
        }
    }

    public float getMaxHealth() {
        return Math.max(1F, stats().get("max_health"));
    }

    public float getMaxMana() {
        return Math.max(0F, stats().get("max_mana"));
    }

    public float getMaxStamina() {
        return Math.max(0F, stats().get("max_stamina"));
    }

    public int getXpToNextLevel() {
        return StatFormulas.xpToNextLevel(level);
    }

    // --- Leitura ---

    /** Id da classe (ex.: oldstories:mage). */
    public ResourceLocation getClassId() {
        return classId;
    }

    /** Definição da classe, ou null se o JSON dela não existir mais. */
    public ClassDefinition getClassDefinition() {
        return ClassDefinition.get(classId);
    }

    public int getLevel() {
        return level;
    }

    public int getXp() {
        return xp;
    }

    public int getUnspentPoints() {
        return unspentPoints;
    }

    public int getAttribute(RpgAttribute attribute) {
        return attributes.getOrDefault(attribute, StatFormulas.BASE_ATTRIBUTE);
    }

    public int getCoins() {
        return coins;
    }

    public float getMana() {
        return mana;
    }

    public float getStamina() {
        return stamina;
    }

    public boolean isInitialized() {
        return initialized;
    }

    public long getLastHurtGameTime() {
        return lastHurtGameTime;
    }

    public long getLastCombatGameTime() {
        return lastCombatGameTime;
    }

    /** A árvore de skills do jogador: pontos, ranks e barra. Quem muda avisa com {@link #markDirty()}. */
    public SkillProgress skills() {
        return skills;
    }

    public boolean isDirty() {
        return dirty;
    }

    // --- Escrita (sempre marca para sincronizar com o cliente) ---

    public void setLevel(int level) {
        this.level = Math.max(1, Math.min(level, StatFormulas.MAX_LEVEL));
        cached = null;
        markDirty();
    }

    public void setXp(int xp) {
        this.xp = Math.max(0, xp);
        markDirty();
    }

    public void setUnspentPoints(int points) {
        this.unspentPoints = Math.max(0, points);
        markDirty();
    }

    public void setAttribute(RpgAttribute attribute, int value) {
        attributes.put(attribute, Math.max(StatFormulas.BASE_ATTRIBUTE, value));
        cached = null;
        markDirty();
    }

    public void setClassId(ResourceLocation classId) {
        this.classId = classId;
        markDirty();
    }

    public void setCoins(int coins) {
        this.coins = Math.max(0, coins);
        markDirty();
    }

    public void setMana(float mana) {
        float clamped = Math.max(0F, Math.min(mana, getMaxMana()));
        if (clamped != this.mana) {
            this.mana = clamped;
            markDirty();
        }
    }

    public void setStamina(float stamina) {
        float clamped = Math.max(0F, Math.min(stamina, getMaxStamina()));
        if (clamped != this.stamina) {
            this.stamina = clamped;
            markDirty();
        }
    }

    public void setInitialized(boolean initialized) {
        this.initialized = initialized;
    }

    public void setLastHurtGameTime(long gameTime) {
        this.lastHurtGameTime = gameTime;
        this.lastCombatGameTime = Math.max(lastCombatGameTime, gameTime);
    }

    public void setLastCombatGameTime(long gameTime) {
        this.lastCombatGameTime = Math.max(lastCombatGameTime, gameTime);
    }

    public void markDirty() {
        this.dirty = true;
    }

    public void clearDirty() {
        this.dirty = false;
    }

    /** Volta o personagem ao nível 1 com atributos base. */
    public void reset() {
        level = 1;
        xp = 0;
        unspentPoints = 0;
        for (RpgAttribute attribute : RpgAttribute.values()) {
            attributes.put(attribute, StatFormulas.BASE_ATTRIBUTE);
        }
        // A árvore volta junto: sem ranks nem extras; quem já tinha classe base ganha os pontos desde o nível 1.
        skills.clearRanks();
        skills.setBonusPoints(0);
        if (skills.fromLevel() > 0) {
            skills.setFromLevel(1);
        }
        passives = Map.of();
        cached = null;
        mana = getMaxMana();
        stamina = getMaxStamina();
        markDirty();
    }
}
