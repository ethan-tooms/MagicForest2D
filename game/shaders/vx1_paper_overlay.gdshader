// Full-screen storybook finish: paper grain, faint brush mottling and a vignette.
// Applied on a CanvasLayer above the world. Keep subtle: it must not reduce readability.
shader_type canvas_item;

uniform sampler2D screen_tex : hint_screen_texture, filter_linear;
uniform sampler2D grain_tex : repeat_enable, filter_linear;
uniform sampler2D mottle_tex : repeat_enable, filter_linear;
uniform float grain_strength = 0.06;
uniform float mottle_strength = 0.07;
uniform float vignette_strength = 0.55;
uniform vec4 vignette_color : source_color = vec4(0.02, 0.02, 0.06, 1.0);

void fragment() {
	vec3 c = texture(screen_tex, SCREEN_UV).rgb;
	vec2 aspect = vec2(SCREEN_PIXEL_SIZE.y / SCREEN_PIXEL_SIZE.x, 1.0);
	float g = texture(grain_tex, SCREEN_UV * aspect * 3.0).r - 0.5;
	float m = texture(mottle_tex, SCREEN_UV * aspect * 0.8).r - 0.5;
	c *= 1.0 + g * grain_strength * 2.0 + m * mottle_strength * 2.0;
	vec2 d = (SCREEN_UV - 0.5) * vec2(1.15, 1.0);
	float v = smoothstep(0.35, 0.85, length(d));
	c = mix(c, vignette_color.rgb, v * vignette_strength);
	COLOR = vec4(c, 1.0);
}
