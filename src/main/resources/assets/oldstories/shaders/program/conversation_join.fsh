#version 150

// Desfoque da conversa, 4 de 4: a imagem nítida onde está em foco, a desfocada no resto. O fundo também perde um pouco de luz e de
// cor, para quem fala saltar dele.

uniform sampler2D DiffuseSampler;
uniform sampler2D DepthSampler;
uniform sampler2D BlurSampler;
uniform float Strength;
uniform float Focus;
uniform float Near;
uniform float Far;

out vec4 fragColor;

// Quanto um ponto sai de foco (0 a 1), pela distância até quem fala: a conta de uma lente, com uma faixa nítida em volta dele.
float blurOf(float depth) {
    float z = Near * Far / (Far - depth * (Far - Near));
    float far = (z - Focus - 0.32) / z;
    float near = (Focus - 0.75 - z) / max(z, 0.2);
    return clamp(max(far, near) * 1.6, 0.0, 1.0);
}

void main() {
    ivec2 at = ivec2(gl_FragCoord.xy);
    vec3 sharp = texelFetch(DiffuseSampler, at, 0).rgb;
    float blur = blurOf(texelFetch(DepthSampler, at, 0).r);

    // a média dos quatro vizinhos da metade, sem os que estão em foco
    vec2 half_ = gl_FragCoord.xy * 0.5 - 0.5;
    ivec2 corner = ivec2(floor(half_));
    vec2 f = fract(half_);
    ivec2 last = textureSize(BlurSampler, 0) - 1;
    vec3 sum = vec3(0.0);
    float weight = 0.0;
    for (int i = 0; i < 4; i++) {
        ivec2 o = ivec2(i & 1, i >> 1);
        vec4 c = texelFetch(BlurSampler, clamp(corner + o, ivec2(0), last), 0);
        float w = mix(1.0 - f.x, f.x, float(o.x)) * mix(1.0 - f.y, f.y, float(o.y)) * (c.a + 0.0005);
        sum += c.rgb * w;
        weight += w;
    }
    vec3 soft = sum / max(weight, 0.00001);

    float on = clamp(Strength, 0.0, 1.0);
    vec3 color = mix(sharp, soft, smoothstep(0.01, 0.14, blur * on));
    float away = smoothstep(0.1, 0.8, blur) * on;
    float gray = dot(color, vec3(0.299, 0.587, 0.114));
    color = mix(color, vec3(gray), 0.12 * away) * (1.0 - 0.14 * away);
    fragColor = vec4(color, 1.0);
}
