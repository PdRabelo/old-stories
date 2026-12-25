#version 150

// Tira as cores da tela, menos as de uma faixa de matiz (camada "hue_keep" do efeito, FxHueKeepLayer).
// Os números vêm todos do JSON do efeito. Espelho em art/forge/fx/v2/sim.py (HueKeepLayer.apply).

uniform sampler2D DiffuseSampler;

in vec2 texCoord;

uniform float Strength;
uniform float HueCenter;
uniform float HueHalf;
uniform float HueSoft;
uniform float MinSat;

out vec4 fragColor;

void main() {
    vec3 color = clamp(texture(DiffuseSampler, texCoord).rgb, 0.0, 1.0);
    float high = max(color.r, max(color.g, color.b));
    float low = min(color.r, min(color.g, color.b));
    float chroma = high - low;

    float hue = 0.0;
    if (chroma > 0.0001) {
        if (high == color.r) {
            hue = (color.g - color.b) / chroma;
        } else if (high == color.g) {
            hue = (color.b - color.r) / chroma + 2.0;
        } else {
            hue = (color.r - color.g) / chroma + 4.0;
        }
        hue *= 60.0;
    }
    float away = abs(mod(hue - HueCenter + 540.0, 360.0) - 180.0);
    float keep = 1.0 - smoothstep(HueHalf, HueHalf + max(HueSoft, 0.001), away);

    float sat = high > 0.0001 ? chroma / high : 0.0;
    keep *= MinSat > 0.0 ? smoothstep(MinSat * 0.5, MinSat, sat) : 1.0;

    float gray = dot(color, vec3(0.299, 0.587, 0.114));
    fragColor = vec4(mix(color, mix(vec3(gray), color, keep), clamp(Strength, 0.0, 1.0)), 1.0);
}
