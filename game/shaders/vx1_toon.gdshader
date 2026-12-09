// VX-1 / P2 painterly toon shading.
// - Two-band light ramp whose terminator is broken up by brush noise (painted, not CG-smooth)
// - Shadows take on the ambient (blue-violet night) colour rather than going grey
// - Brush mottling in the albedo, a faint moonlit rim, optional emission for glowing things
shader_type spatial;
render_mode diffuse_lambert, specular_disabled;

uniform vec3 albedo : source_color = vec3(0.5);
uniform bool use_vertex_color = false;
uniform sampler2D brush_noise : repeat_enable, filter_linear_mipmap;
uniform float brush_strength = 0.14;
uniform float terminator_breakup = 0.35;
uniform vec3 emission_color : source_color = vec3(0.0);
uniform float emission_energy = 0.0;
uniform vec3 rim_color : source_color = vec3(0.55, 0.85, 0.85);
uniform float rim_strength = 0.18;

varying vec3 world_pos;

void vertex() {
	world_pos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

float brush(vec3 p) {
	return texture(brush_noise, p.xz * 0.45 + vec2(p.y * 0.31, p.y * 0.17)).r;
}

void fragment() {
	vec3 base = albedo;
	if (use_vertex_color) {
		base *= COLOR.rgb;
	}
	float n = brush(world_pos);
	ALBEDO = base * (1.0 + (n - 0.5) * brush_strength * 2.0);
	ROUGHNESS = 1.0;
	float rim = pow(1.0 - clamp(dot(NORMAL, VIEW), 0.0, 1.0), 3.0);
	EMISSION = emission_color * emission_energy + rim_color * rim * rim_strength * base;
}

void light() {
	float n = brush(world_pos * 1.7);
	float ndl = dot(NORMAL, LIGHT) + (n - 0.5) * terminator_breakup;
	float band1 = smoothstep(-0.02, 0.06, ndl);
	float band2 = smoothstep(0.5, 0.58, ndl) * 0.3;
	// Godot multiplies DIFFUSE_LIGHT by ALBEDO afterwards; LIGHT_COLOR already includes energy.
	DIFFUSE_LIGHT += LIGHT_COLOR * ATTENUATION * (band1 * 0.8 + band2) / PI * 2.4;
}
