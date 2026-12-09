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
// FS-6 environment motion (scripts/forest/fs_env.gd): x = motion clock (s, frozen when motion is off),
// y = sway strength, z = pulse strength, w = 0
global uniform vec4 fs_env;
global uniform vec4 fs_mist_move;     // xy = mist drift (world px), z = mist density factor

float fs_hash(vec2 p) {
	return fract(sin(dot(p, vec2(12.9898, 78.233))) * 43758.5453);
}

// Sway of a plant rooted at `root` (world px), -1..1-ish: its own rhythm (speed varies per plant) mixed with a slow
// wind field that travels across the clearing, scaled up by a gust that crosses it every ~12 s.
float fs_sway(vec2 root, float speed) {
	float t = fs_env.x;
	float h = fs_hash(root);
	float own = sin(t * speed * (0.8 + 0.4 * h) + h * 6.2831853);
	float wind = 0.6 * sin(t * 0.71 + root.x * 0.004) + 0.4 * sin(t * 0.37 + root.x * 0.0023 + 1.3);
	float g = 0.5 + 0.5 * sin(t * 0.53 - root.x * 0.0035 + 0.7 * sin(t * 0.21));
	return (own * 0.6 + wind * 0.4) * (0.75 + 0.9 * g * g * g);
}

// Glow pulse, -1..1: mode 0 = a slow breath (period s), mode 1 = a small flame's flicker (layered fast sines)
float fs_pulse(float period, float phase, float mode) {
	float t = fs_env.x;
	if (mode < 0.5) {
		return sin(6.2831853 * t / period + phase);
	}
	return 0.5 * sin(t * 13.1 + phase) + 0.3 * sin(t * 23.7 + phase * 2.0) + 0.2 * sin(t * 7.3 + phase * 0.5);
}

// The pulse of a sprite rooted at `root`: p = (amount, period, phase, mode). Each sprite's period and phase vary with
// its position the same way fs_lighting.gd computes them for its light, so a glow and the light it casts stay in step.
float fs_pulse_at(vec4 p, vec2 root) {
	float period = p.y * (0.85 + 0.3 * fract(abs(root.x) * 0.0137));
	return p.x * fs_env.z * fs_pulse(period, p.z + root.x * 0.013 + root.y * 0.021, p.w);
}

float fs_fog_amount(vec2 world, vec2 screen_uv) {
	float y = screen_uv.y * 1080.0;
	float far = (1.0 - smoothstep(-40.0, 420.0, y)) * fs_fog.a;
	vec2 uv = (world - fs_mist_move.xy - fs_mist_rect.xy) / fs_mist_rect.zw;
	float mist = fs_mist_layers > 0 ? texture(fs_mist, uv).a * fs_mist_move.z : 0.0;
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
