#version 150

// Desfoque da conversa, 1 de 4 (ConversationBlur): a imagem na metade do tamanho, com o quanto cada ponto desfoca no alfa.
// O que está em foco não entra na média: quem fala não pode manchar o fundo em volta dele.

uniform sampler2D DiffuseSampler;
uniform sampler2D DepthSampler;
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
    ivec2 at = ivec2(gl_FragCoord.xy) * 2;
    ivec2 last = textureSize(DiffuseSampler, 0) - 1;
    vec3 sum = vec3(0.0);
    float weight = 0.0;
    float blur = 0.0;
    for (int i = 0; i < 4; i++) {
        ivec2 p = min(at + ivec2(i & 1, i >> 1), last);
        float b = blurOf(texelFetch(DepthSampler, p, 0).r);
        sum += texelFetch(DiffuseSampler, p, 0).rgb * (b + 0.0005);
        weight += b + 0.0005;
        blur = max(blur, b);
    }
    fragColor = vec4(sum / weight, blur);
}
