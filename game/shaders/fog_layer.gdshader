// Drifting fog band. Unshaded so it reads as glowing mist under moonlight.
// Rendered at the 640x360 internal resolution, so it is naturally pixelated.
shader_type canvas_item;
render_mode unshaded;

uniform sampler2D noise_tex : repeat_enable, filter_nearest;
uniform vec4 fog_color : source_color = vec4(0.42, 0.55, 0.75, 1.0);
uniform float density = 0.30;
uniform vec2 drift = vec2(0.012, 0.002);
uniform vec2 noise_scale = vec2(2.0, 1.0);

void fragment() {
	vec2 uv = UV * noise_scale + TIME * drift;
	float a = texture(noise_tex, uv).r;
	float b = texture(noise_tex, uv * 1.7 - TIME * drift * 0.6).r;
	float f = smoothstep(0.38, 0.85, a * 0.6 + b * 0.4);
	// Denser toward the ground, fading out toward the top of the band.
	f *= smoothstep(0.0, 0.8, UV.y);
	// Quantise alpha into a few steps so fog matches the pixel-art look.
	f = floor(f * 5.0) / 5.0;
	COLOR = vec4(fog_color.rgb, f * density);
}
