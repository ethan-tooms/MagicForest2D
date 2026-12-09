// FS-1: the painted ground plate. Flat normal (VF-B's ground relief is painted into the colour);
// extra_tex RGB = ground emission (puddle reflections), A = hand-placed moon dapples.
shader_type canvas_item;
render_mode unshaded;

#include "res://shaders/forest/fs_light.gdshaderinc"

uniform sampler2D extra_tex : filter_linear;
uniform vec4 dapple_color;   // colour * strength
uniform float emission_k = 0.9;

varying vec2 v_world;

void vertex() {
	v_world = (MODEL_MATRIX * vec4(VERTEX, 0.0, 1.0)).xy;
}

void fragment() {
	vec4 ex = texture(extra_tex, UV);
	vec3 light = fs_ambient.rgb + ex.a * dapple_color.rgb + fs_lights(v_world, v_world, vec3(0.0, 0.0, 1.0), false);
	COLOR = vec4(fs_tonemap(fs_atmosphere(COLOR.rgb * light + ex.rgb * emission_k, v_world, SCREEN_UV)), 1.0);
}
