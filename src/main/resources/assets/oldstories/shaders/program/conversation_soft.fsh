#version 150

// Desfoque da conversa, 3 de 4: alisa o pontilhado das amostras do disco.

uniform sampler2D DiffuseSampler;

out vec4 fragColor;

void main() {
    ivec2 at = ivec2(gl_FragCoord.xy);
    ivec2 last = textureSize(DiffuseSampler, 0) - 1;
    vec4 here = texelFetch(DiffuseSampler, at, 0);
    vec3 sum = vec3(0.0);
    float weight = 0.0;
    for (int y = -1; y <= 1; y++) {
        for (int x = -1; x <= 1; x++) {
            vec4 c = texelFetch(DiffuseSampler, clamp(at + ivec2(x, y), ivec2(0), last), 0);
            float w = (2.0 - abs(float(x))) * (2.0 - abs(float(y))) * (c.a + 0.0005);
            sum += c.rgb * w;
            weight += w;
        }
    }
    fragColor = vec4(sum / weight, here.a);
}
