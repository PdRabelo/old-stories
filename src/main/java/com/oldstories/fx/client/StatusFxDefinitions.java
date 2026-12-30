package com.oldstories.fx.client;

import java.io.Reader;
import java.util.HashMap;
import java.util.Map;
import java.util.Map.Entry;

import javax.annotation.Nullable;

import com.google.gson.JsonObject;
import com.google.gson.JsonParser;
import com.oldstories.OldStories;

import net.minecraft.resources.FileToIdConverter;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.packs.resources.Resource;
import net.minecraft.server.packs.resources.ResourceManager;
import net.minecraft.server.packs.resources.ResourceManagerReloadListener;

/**
 * Visual dos status no corpo de quem os tem (docs/FORJA_EFEITOS_V2.md, seção 7), lido de
 * {@code assets/<ns>/status_fx/<id>.json}: o id é o do efeito de jogo ({@code oldstories:muddy} →
 * {@code assets/oldstories/status_fx/muddy.json}). Quem tem o status vem do anexo sincronizado
 * {@code STATUS_VISUALS}; quem escreve estes arquivos é a forja ({@code status_fx()} do módulo da skill).
 *
 * <pre>
 * {
 *   "tint": {"color": "#7d9ccf", "alpha": 0.22, "below": 1.0, "fade": 0.05},
 *   "fx": "oldstories:wet_body"
 * }
 * </pre>
 *
 * <ul>
 *   <li>{@code tint}: o modelo da entidade desenhado de novo por cima, multiplicado pela cor, com o alfa caindo
 *       de {@code alpha} a 0 entre {@code below} e {@code below + fade} da altura (0 = pés, 1 = cabeça):
 *       pernas sujas de lama ({@code below} 0,3), corpo todo azulado ({@code below} 1). {@link StatusTintLayer}.
 *       Com {@code dirt} (0..1), em vez de multiplicar, põe manchas da cor sobre a pele, nessa fração dela
 *       ({@link DirtTextures}): o Enlameado; {@code film} (0..1, padrão 0,5) é o pó da mesma cor entre as manchas, e com 0
 *       ficam só elas: o Sangrando. Com {@code cracks} (largura da linha, ~1) são rachaduras da cor, e
 *       a pele entre elas fica inteira: o Rachado.</li>
 *   <li>{@code fx}: efeito V2 preso à entidade, segurado enquanto o status valer (o trecho {@code sustain} dele
 *       se repete) e com a saída tocando quando acaba. Escala pela altura da entidade (raio de projeto = o de
 *       quem tem 1,8 de altura).</li>
 *   <li>{@code head} (true): o efeito é de cima da cabeça e vai com ela (o lobo tem a cabeça na frente do corpo); quem o
 *       desenha continua contando dos pés de quem tem 1,8.</li>
 *   <li>{@code icon} (true): o desenho do efeito ({@code mob_effect/<id>.png}) solto em cima da cabeça, sem moldura
 *       ({@link com.oldstories.client.render.StatusIconRenderer}). Só para o estado que o corpo não consegue contar: a
 *       Armadura rachada.</li>
 * </ul>
 */
public final class StatusFxDefinitions implements ResourceManagerReloadListener {
    public static final StatusFxDefinitions INSTANCE = new StatusFxDefinitions();

    private static final FileToIdConverter LISTER = FileToIdConverter.json("status_fx");

    record Tint(float r, float g, float b, float alpha, float below, float fade, float dirt, float cracks, float film) {
        /** A textura é pintada ({@link DirtTextures}), em vez de multiplicada pela cor. */
        boolean painted() {
            return dirt > 0 || cracks > 0;
        }
    }

    record StatusFx(@Nullable Tint tint, @Nullable ResourceLocation fx, boolean icon, boolean head) {}

    private volatile Map<ResourceLocation, StatusFx> values = Map.of();

    private StatusFxDefinitions() {}

    @Nullable
    static StatusFx get(ResourceLocation id) {
        return INSTANCE.values.get(id);
    }

    /** O estado aparece como ícone solto em cima de quem o tem. */
    public static boolean showsIcon(ResourceLocation id) {
        StatusFx fx = get(id);
        return fx != null && fx.icon();
    }

    @Override
    public void onResourceManagerReload(ResourceManager manager) {
        Map<ResourceLocation, StatusFx> loaded = new HashMap<>();
        for (Entry<ResourceLocation, Resource> file : LISTER.listMatchingResources(manager).entrySet()) {
            ResourceLocation id = LISTER.fileToId(file.getKey());
            try (Reader reader = file.getValue().openAsReader()) {
                loaded.put(id, parse(JsonParser.parseReader(reader).getAsJsonObject()));
            } catch (Exception e) {
                OldStories.LOGGER.error("visual de status {} inválido: {}", id, e.getMessage());
            }
        }
        OldStories.LOGGER.info("{} visuais de status carregados", loaded.size());
        values = Map.copyOf(loaded);
        DirtTextures.clear();
    }

    private static StatusFx parse(JsonObject json) {
        Tint tint = null;
        JsonObject t = FxJson.object(json, "tint");
        if (t != null) {
            float[] rgb = FxColorCurve.hex(FxJson.string(t, "color", "#ffffff"));
            tint = new Tint(rgb[0], rgb[1], rgb[2], Math.max(0, Math.min(1, FxJson.number(t, "alpha", 0.5F))),
                    FxJson.number(t, "below", 1F), Math.max(0.001F, FxJson.number(t, "fade", 0.1F)),
                    FxJson.number(t, "dirt", 0F), FxJson.number(t, "cracks", 0F),
                    FxJson.number(t, "film", 0.5F));
        }
        String fx = FxJson.string(json, "fx", "");
        return new StatusFx(tint, fx.isEmpty() ? null : ResourceLocation.parse(fx),
                FxJson.bool(json, "icon", false), FxJson.bool(json, "head", false));
    }
}
