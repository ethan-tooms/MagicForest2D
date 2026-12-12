// G-1 placeholder art: flat painted shapes lit by the same lights as the forest (fs_light.gdshaderinc), so lantern and
// light decisions made in greybox carry over to the real art. Standing shapes have their node origin at their foot:
// they are lit by the pool they stand in (like the forest sprites), with a little top light so tall shapes read.
shader_type canvas_item;
render_mode unshaded;

#include "res://shaders/forest/fs_light.gdshaderinc"

uniform bool standing = false;
uniform float emission = 0.0;      // self-light (glowing plants, lures, water sheen)

varying vec2 v_world;
varying vec2 v_foot;

void vertex() {
	v_foot = MODEL_MATRIX[3].xy;
	v_world = (MODEL_MATRIX * vec4(VERTEX, 0.0, 1.0)).xy;
}

void fragment() {
	vec2 gp = v_world;
	vec3 n = vec3(0.0, 0.0, 1.0);
	if (standing) {
		gp = vec2(v_world.x, mix(v_world.y, v_foot.y, 0.75));
		n = normalize(vec3(0.0, -0.35, 0.95));
	}
	vec3 light = fs_ambient.rgb + fs_lights(gp, v_world, n, standing);
	vec3 c = COLOR.rgb * light + COLOR.rgb * emission;
	COLOR = vec4(fs_tonemap(fs_atmosphere(c, v_world, SCREEN_UV)), COLOR.a);
}
