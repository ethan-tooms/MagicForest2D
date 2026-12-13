// G-1 placeholder art: flat painted shapes lit by the same lights as the forest (fs_light.gdshaderinc), so lantern and
// light decisions made in greybox carry over to the real art. Standing shapes have their node origin at their foot:
// they are lit by the pool they stand in (like the forest sprites), with a little top light so tall shapes read.
shader_type canvas_item;
render_mode unshaded;

#include "res://shaders/forest/fs_light.gdshaderinc"

uniform bool standing = false;
uniform float emission = 0.0;      // self-light (glowing plants, lures, water sheen)
uniform float glow_pick = 0.0;     // kit sprites: only the cyan/blue-glow pixels self-light (glowcaps, the trees' veins)
uniform float sway = 0.0;          // G-4 (ANIMATION_RESEARCH): spring-driven drag of a sprite's top (ears, moss, flames)
uniform float sway_top = 0.45;     // ...from the top of the sprite down to this fraction of its height, easing out

varying vec4 v_mod;

varying vec2 v_world;
varying vec2 v_foot;

void vertex() {
	v_mod = COLOR;
	v_foot = MODEL_MATRIX[3].xy;
	v_world = (MODEL_MATRIX * vec4(VERTEX, 0.0, 1.0)).xy;
}

void fragment() {
	if (sway != 0.0) {
		float k = 1.0 - smoothstep(0.0, sway_top, UV.y);
		vec2 uv = vec2(UV.x - sway * k * k, UV.y);
		COLOR = (uv.x < 0.0 || uv.x > 1.0) ? vec4(0.0) : texture(TEXTURE, uv) * v_mod;
	}
	vec2 gp = v_world;
	vec3 n = vec3(0.0, 0.0, 1.0);
	if (standing) {
		gp = vec2(v_world.x, mix(v_world.y, v_foot.y, 0.75));
		n = normalize(vec3(0.0, -0.35, 0.95));
	}
	vec3 light = fs_ambient.rgb + fs_lights(gp, v_world, n, standing);
	vec3 c = COLOR.rgb * light + COLOR.rgb * emission;
	if (glow_pick > 0.0) {
		float cyan = smoothstep(0.30, 0.65, min(COLOR.g, COLOR.b) - COLOR.r * 0.6) * smoothstep(0.45, 0.85, COLOR.b);
		c += COLOR.rgb * cyan * glow_pick;
	}
	COLOR = vec4(fs_tonemap(fs_atmosphere(c, v_world, SCREEN_UV)), COLOR.a);
}
