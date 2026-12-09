// FS-3a (method B, cut-out): the world sprite shader for a part of a jointed character.
// Same lighting as fs_world.gdshader, with two differences:
//  - the ground point for pool lighting is the character's foot (uniform), not the part's own origin;
//  - the painted normal is turned with the part's rotation / skew / mirroring (MODEL_MATRIX basis).
shader_type canvas_item;
render_mode unshaded;

#include "res://shaders/forest/fs_light.gdshaderinc"

global uniform vec4 fs_moon_rim;
uniform float ground_compress = 0.25;
uniform float emission_k = 0.9;
uniform vec2 foot_world;

varying vec2 v_world;
varying vec2 v_ax;
varying vec2 v_ay;

void vertex() {
	v_world = (MODEL_MATRIX * vec4(VERTEX, 0.0, 1.0)).xy;
	v_ax = normalize(MODEL_MATRIX[0].xy);
	v_ay = normalize(MODEL_MATRIX[1].xy);
}

void fragment() {
	vec4 alb = COLOR;
	vec3 nt = texture(NORMAL_TEXTURE, UV).rgb * 2.0 - 1.0;
	vec2 nxy = v_ax * nt.x + v_ay * (-nt.y);
	vec3 n = normalize(vec3(nxy, max(nt.z, 0.05)));
	float gy = foot_world.y + (v_world.y - foot_world.y) * ground_compress;
	vec3 light = fs_ambient.rgb + fs_lights(vec2(v_world.x, gy), v_world, n, true);
	float rim = pow(clamp(-n.x * 0.6 - n.y * 0.8, 0.0, 1.0), 1.5);
	light += rim * fs_moon_rim.rgb;
	vec3 e = SPECULAR_SHININESS.rgb / max(alb.a, 0.02);
	COLOR = vec4(fs_tonemap(fs_atmosphere(alb.rgb * light + e * emission_k, v_world, SCREEN_UV)), alb.a);
}
