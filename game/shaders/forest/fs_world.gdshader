// FS-1: shared material for every standing sprite in the forest (props, plants, creatures, the forager).
// Sprite2D.texture is a CanvasTexture: diffuse = colour, normal = normal map (+Y up),
// specular slot = emission (specular_color black when the sprite has no emission).
// The node's origin must be the sprite's foot point; mirroring uses scale.x = -1.
shader_type canvas_item;
render_mode unshaded;

#include "res://shaders/forest/fs_light.gdshaderinc"

global uniform vec4 fs_moon_rim;     // rim colour * strength
uniform float ground_compress = 0.25;
uniform float emission_k = 0.9;

varying vec2 v_world;
varying vec2 v_foot;
varying float v_flip;

void vertex() {
	v_world = (MODEL_MATRIX * vec4(VERTEX, 0.0, 1.0)).xy;
	v_foot = MODEL_MATRIX[3].xy;
	v_flip = MODEL_MATRIX[0].x < 0.0 ? -1.0 : 1.0;
}

void fragment() {
	vec4 alb = COLOR;
	vec3 nt = texture(NORMAL_TEXTURE, UV).rgb * 2.0 - 1.0;
	vec3 n = normalize(vec3(nt.x * v_flip, -nt.y, max(nt.z, 0.05)));
	float gy = v_foot.y + (v_world.y - v_foot.y) * ground_compress;
	vec3 light = fs_ambient.rgb + fs_lights(vec2(v_world.x, gy), v_world, n, true);
	float rim = pow(clamp(-n.x * 0.6 - n.y * 0.8, 0.0, 1.0), 1.5);
	light += rim * fs_moon_rim.rgb;
	vec3 e = SPECULAR_SHININESS.rgb / max(alb.a, 0.02);
	COLOR = vec4(fs_tonemap(fs_atmosphere(alb.rgb * light + e * emission_k, v_world, SCREEN_UV)), alb.a);
}
