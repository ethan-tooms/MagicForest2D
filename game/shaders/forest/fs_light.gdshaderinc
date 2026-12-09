// FS-1 forest lighting: VF-B's grade (tools/art/paintkit/forest_still.py grade()) evaluated live per pixel.
// Lights live in a small float texture written by scripts/forest/fs_lighting.gd, one row per light:
//   texel 0 = pool centre (world px) + pool radii, texel 1 = light position + height + power, texel 2 = colour.
// Pools are evaluated on the ground plane: sprite pixels use a "ground y" squashed toward their foot point,
// so a tall sprite is lit as a whole by the pool it stands in (VF-B's ground-y buffer).

global uniform sampler2D fs_light_data : filter_nearest;
global uniform int fs_light_count;
global uniform vec4 fs_ambient;
// Atmosphere, applied BEFORE the tonemap like VF-B (forest_still.atmosphere): far fog by screen height + world mist.
global uniform sampler2D fs_mist : filter_linear;
global uniform vec4 fs_mist_rect;     // world px: position.xy, size.zw
global uniform vec4 fs_fog;           // rgb = fog colour, a = far-fog strength
global uniform int fs_mist_layers;    // 1 normally, 2 in the stress tier

float fs_fog_amount(vec2 world, vec2 screen_uv) {
	float y = screen_uv.y * 1080.0;
	float far = (1.0 - smoothstep(-40.0, 420.0, y)) * fs_fog.a;
	vec2 uv = (world - fs_mist_rect.xy) / fs_mist_rect.zw;
	float mist = fs_mist_layers > 0 ? texture(fs_mist, uv).a : 0.0;
	if (fs_mist_layers > 1) {
		mist += texture(fs_mist, uv - vec2(260.0, 90.0) / fs_mist_rect.zw).a;
	}
	return clamp(far + mist, 0.0, 0.75);
}

vec3 fs_atmosphere(vec3 c, vec2 world, vec2 screen_uv) {
	return mix(c, fs_fog.rgb, fs_fog_amount(world, screen_uv));
}

vec3 fs_tonemap(vec3 x) {
	return x / (1.0 + x * 0.35) * 1.18;
}

// gp: point on the ground plane for the pool; wp: pixel position for N.L; n: normal (x right, y down, z to camera)
vec3 fs_lights(vec2 gp, vec2 wp, vec3 n, bool sprite) {
	vec3 acc = vec3(0.0);
	for (int i = 0; i < fs_light_count; i++) {
		vec4 a = texelFetch(fs_light_data, ivec2(0, i), 0);
		vec2 q = (gp - a.xy) / a.zw;
		float d = dot(q, q);
		if (d > 40.0) {
			continue;
		}
		vec4 b = texelFetch(fs_light_data, ivec2(1, i), 0);
		vec4 c = texelFetch(fs_light_data, ivec2(2, i), 0);
		float f = exp(-d * 1.6) * 0.7 + 0.3 / (1.0 + d * 6.0);
		float fac = 1.0;
		if (sprite) {
			vec3 l = vec3(b.xy - wp, b.z);
			fac = 0.35 + 0.95 * clamp(dot(n, l) / (length(l) + 0.001), 0.0, 1.0);
		}
		acc += f * fac * b.w * c.rgb;
	}
	return acc;
}
