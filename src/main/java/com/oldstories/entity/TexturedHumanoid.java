package com.oldstories.entity;

/** Entidade humanoide cuja textura vem dos dados (JSON) e é sincronizada com o cliente. */
public interface TexturedHumanoid {
    String DEFAULT_TEXTURE = "minecraft:textures/entity/zombie/zombie.png";

    /** Caminho da textura, ex.: "minecraft:textures/entity/player/wide/steve.png". */
    String getTexture();
}
