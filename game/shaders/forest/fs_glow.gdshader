// FS-1: emission bloom (pre-blurred per sprite by the exporter), added on top.
// VF-B adds bloom before fog and tonemap; here it is added after, so it is faded by the same fog amount
// and scaled by glow_k (tuned against VF-B).
shader_type canvas_item;
render_mode blend_add, unshaded;

#include "res://shaders/forest/fs_light.gdshaderinc"

uniform float glow_k = 1.0;
varying vec2 v_world;

void vertex() {
	v_world = (MODEL_MATRIX * vec4(VERTEX, 0.0, 1.0)).xy;
}

void fragment() {
	COLOR.rgb *= glow_k * (1.0 - fs_fog_amount(v_world, SCREEN_UV));
}
