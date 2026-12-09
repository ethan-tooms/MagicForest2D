// FS-1: emission bloom (pre-blurred per sprite by the exporter), added on top.
// VF-B adds bloom before fog and tonemap; here it is added after, so it is faded by the same fog amount
// and scaled by glow_k (tuned against VF-B).
shader_type canvas_item;
render_mode blend_add, unshaded;

#include "res://shaders/forest/fs_light.gdshaderinc"

uniform float glow_k = 1.0;
// FS-6: the same sway and pulse as the sprite the bloom belongs to (see fs_world.gdshader)
uniform vec4 sway = vec4(0.0);
uniform vec4 pulse = vec4(0.0);
varying vec2 v_world;
varying vec2 v_root;

void vertex() {
	v_root = MODEL_MATRIX[3].xy;
	if (sway.x > 0.0 && fs_env.y > 0.0) {
		// the bloom is a child of its sprite: sway it about the same root (its own quad is padded, so approximate)
		float flip = MODEL_MATRIX[0].x < 0.0 ? -1.0 : 1.0;
		VERTEX.x += sway.x * fs_env.y * (1.0 - UV.y) * fs_sway(v_root, sway.y) * flip / max(abs(MODEL_MATRIX[0].x), 0.001);
	}
	v_world = (MODEL_MATRIX * vec4(VERTEX, 0.0, 1.0)).xy;
}

void fragment() {
	float p = pulse.x > 0.0 ? 1.0 + fs_pulse_at(pulse, v_root) : 1.0;
	COLOR.rgb *= glow_k * p * (1.0 - fs_fog_amount(v_world, SCREEN_UV));
}
