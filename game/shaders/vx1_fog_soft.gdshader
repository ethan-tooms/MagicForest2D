// Soft drifting mist band for the 2D storybook prototype.
// Unshaded so it reads as moonlit mist regardless of nearby lights.
shader_type canvas_item;
render_mode unshaded;

uniform sampler2D noise_tex : repeat_enable, filter_linear;
uniform vec4 fog_color : source_color = vec4(0.45, 0.6, 0.78, 1.0);
uniform float density = 0.25;
uniform vec2 drift = vec2(0.008, 0.001);
uniform vec2 noise_scale = vec2(2.5, 1.2);
uniform float edge_soft = 0.25;

void fragment() {
	vec2 uv = UV * noise_scale + TIME * drift;
	float a = texture(noise_tex, uv).r;
	float b = texture(noise_tex, uv * 1.9 - TIME * drift * 0.7).r;
	float f = smoothstep(0.35, 0.9, a * 0.65 + b * 0.35);
	// Fade at all four edges of the rect so bands never show a hard border.
	f *= smoothstep(0.0, edge_soft, UV.x) * smoothstep(0.0, edge_soft, 1.0 - UV.x);
	f *= smoothstep(0.0, edge_soft, UV.y) * smoothstep(0.0, edge_soft * 0.6, 1.0 - UV.y);
	COLOR = vec4(fog_color.rgb, f * density);
}
