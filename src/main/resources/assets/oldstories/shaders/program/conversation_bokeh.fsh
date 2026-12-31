#version 150

// Desfoque da conversa, 2 de 4: o disco da lente. Cada amostra só conta se o borrão dela chega até aqui: a borda de quem está em
// foco não vaza para o fundo. As luzes pesam mais, e viram bolas em vez de sumir na média.

uniform sampler2D DiffuseSampler;
uniform vec2 OutSize;
uniform float Strength;

in vec2 texCoord;
out vec4 fragColor;

const int TAPS = 64;
const float GOLDEN = 2.39996323;

float light(vec3 c) {
    float l = dot(c, vec3(0.299, 0.587, 0.114));
    return 1.0 + 5.0 * l * l * l * l;
}

void main() {
    vec4 here = texture(DiffuseSampler, texCoord);
    float reach = OutSize.y * 0.0185 * Strength;
    float radius = here.a * reach;
    if (radius < 0.5) {
        fragColor = here;
        return;
    }
    float w0 = light(here.rgb);
    vec3 sum = here.rgb * w0;
    float weight = w0;
    for (int i = 1; i < TAPS; i++) {
        float r = sqrt(float(i) / float(TAPS)) * radius;
        float a = float(i) * GOLDEN;
        vec4 c = texture(DiffuseSampler, texCoord + vec2(cos(a), sin(a)) * r / OutSize);
        float w = smoothstep(-1.0, 1.0, c.a * reach - r) * step(0.02, c.a) * light(c.rgb);
        sum += c.rgb * w;
        weight += w;
    }
    fragColor = vec4(sum / weight, here.a);
}
