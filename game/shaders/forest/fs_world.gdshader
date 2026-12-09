// FS-1: shared material for every standing sprite in the forest (props, plants, creatures, the forager).
// Sprite2D.texture is a CanvasTexture: diffuse = colour, normal = normal map (+Y up),
// specular slot = emission (specular_color black when the sprite has no emission).
// The node's origin is the sprite's sort point (normally its foot point); mirroring uses scale.x = -1.
// FS-4: foot_dy moves the lighting foot from the sort point (sliced long props: each strip sorts at its own point but
// lights from the prop's real foot).  Occluders (props >= 150 px tall, set per material) drawn in front of an actor
// turn see-through in a soft window around it, and draw the forager's silhouette rim/fill where they cover her.
shader_type canvas_item;
render_mode unshaded;

#include "res://shaders/forest/fs_light.gdshaderinc"

global uniform vec4 fs_moon_rim;     // rim colour * strength
uniform float ground_compress = 0.25;
uniform float emission_k = 0.9;
uniform float foot_dy = 0.0;         // lighting foot = sort point + (0, foot_dy)
uniform bool occluder = false;
// FS-6 motion (0 = none): sway x = px at the top, y = speed (rad/s), z = reference height (px; shorter sprites sway less)
uniform vec4 sway = vec4(0.0);
// drape (the willow's hanging strands, fragment stage): x = px at the tips, y = speed, z = canopy line (uv y),
// w = trunk half-width (uv x, little motion there)
uniform vec4 drape = vec4(0.0);
uniform vec4 pulse = vec4(0.0);      // emission: x = amount, y = period (s), z = phase, w = mode (0 breath, 1 flicker)
uniform float twinkle = 0.0;
uniform float rim_k = 1.0;           // FS-7: moon-rim strength (the snoutroot is a little stronger, to separate it from the floor)         // emission twinkle per 5 px column (willow tips)

// FS-4 occlusion (set every frame by scripts/forest/fs_occlusion.gd)
global uniform vec4 fs_occ0;         // actor windows: centre x, y, radius x, y (world px)
global uniform vec4 fs_occ1;
global uniform vec4 fs_occ2;
global uniform vec4 fs_occ3;
global uniform vec4 fs_occ_foot;     // each actor's foot y (its sort y)
global uniform vec4 fs_occ_k;        // each actor's window strength (0 = no actor)
global uniform vec4 fs_occ_style;    // x: occluder alpha at the window centre, y: depth ramp px, z: fill, w: rim
global uniform sampler2D fs_sil_tex; // the forager's current sheet (actor 0)
global uniform vec4 fs_sil_rect;     // current frame in uv: x0, y0, w, h
global uniform vec4 fs_sil_xf;       // her origin x, y, mirror (+-1), enabled (0/1)
global uniform vec4 fs_sil_frame;    // her foot inside the frame (px), frame w, h (px)
global uniform vec4 fs_sil_fill;
global uniform vec4 fs_sil_rim;
global uniform vec4 fs_hl;           // FS-5 harvestable in range: its sort point x, y, strength (0 = none)
global uniform vec4 fs_hl_col;       // the reserved interactive colour (warm amber)
global uniform vec4 fs_hl_style;     // x: rim alpha, y: warm lift, z: ring width, w: halo width (texels)

varying vec2 v_world;
varying vec2 v_sort;
varying float v_flip;

void vertex() {
	v_sort = MODEL_MATRIX[3].xy;
	v_flip = MODEL_MATRIX[0].x < 0.0 ? -1.0 : 1.0;
	if (sway.x > 0.0 && fs_env.y > 0.0) {
		// a shear: 0 at the bottom of the quad (the roots / where a crown meets its trunk), full at the top
		float hgt = 1.0 / TEXTURE_PIXEL_SIZE.y;
		float amp = sway.x * clamp(hgt / sway.z, 0.4, 1.0) * fs_env.y;
		VERTEX.x += amp * (1.0 - UV.y) * fs_sway(v_sort, sway.y) * v_flip;
	}
	v_world = (MODEL_MATRIX * vec4(VERTEX, 0.0, 1.0)).xy;
}

float occ_window(vec4 e, float foot_y, float k) {
	if (k <= 0.0) {
		return 0.0;
	}
	float ramp = smoothstep(0.0, fs_occ_style.y, v_sort.y - foot_y);
	float d = length((v_world - e.xy) / e.zw);
	return k * ramp * (1.0 - smoothstep(0.55, 1.0, d));
}

float sil_alpha(vec2 p) {
	// p: pixel inside her current frame; 0 outside it
	if (p.x < 0.0 || p.y < 0.0 || p.x >= fs_sil_frame.z || p.y >= fs_sil_frame.w) {
		return 0.0;
	}
	return texture(fs_sil_tex, fs_sil_rect.xy + p / fs_sil_frame.zw * fs_sil_rect.zw).a;
}

void fragment() {
	vec4 alb = COLOR;
	vec2 uv = UV;
	vec3 spec = SPECULAR_SHININESS.rgb;
	if (drape.x > 0.0 && fs_env.y > 0.0) {
		// hanging strands: displaced more toward their tips, each 6 px column in its own phase, little at the trunk
		float below = smoothstep(drape.z, 1.0, UV.y);
		float col = floor(UV.x / TEXTURE_PIXEL_SIZE.x / 6.0);
		float trunk = mix(0.15, 1.0, smoothstep(drape.w * 0.6, drape.w, abs(UV.x - 0.5)));
		float s = fs_sway(v_sort, drape.y) * 0.7 + 0.3 * sin(fs_env.x * drape.y * 1.3 + fs_hash(vec2(col, 7.0)) * 6.2831853);
		uv.x -= drape.x * fs_env.y * below * below * trunk * s * TEXTURE_PIXEL_SIZE.x * v_flip;
		alb = texture(TEXTURE, uv);
		spec = texture(SPECULAR_SHININESS_TEXTURE, uv).rgb;
	}
	vec3 nt = texture(NORMAL_TEXTURE, uv).rgb * 2.0 - 1.0;
	vec3 n = normalize(vec3(nt.x * v_flip, -nt.y, max(nt.z, 0.05)));
	float foot_y = v_sort.y + foot_dy;
	float gy = foot_y + (v_world.y - foot_y) * ground_compress;
	vec3 light = fs_ambient.rgb + fs_lights(vec2(v_world.x, gy), v_world, n, true);
	float rim = pow(clamp(-n.x * 0.6 - n.y * 0.8, 0.0, 1.0), 1.5);
	light += rim * fs_moon_rim.rgb * rim_k;
	vec3 e = spec / max(alb.a, 0.02);
	if (pulse.x > 0.0) {
		e *= 1.0 + fs_pulse_at(pulse, v_sort);
	}
	if (twinkle > 0.0) {
		float c = floor(v_world.x / 5.0);
		e *= 1.0 + twinkle * fs_env.z * sin(fs_env.x * (1.6 + fs_hash(vec2(c, 3.0)) * 2.2) + fs_hash(vec2(c, 9.0)) * 6.2831853);
	}
	vec3 col = fs_tonemap(fs_atmosphere(alb.rgb * light + e * emission_k, v_world, SCREEN_UV));
	float a = alb.a;
	if (occluder && alb.a > 0.0) {
		float w = max(max(occ_window(fs_occ0, fs_occ_foot.x, fs_occ_k.x), occ_window(fs_occ1, fs_occ_foot.y, fs_occ_k.y)),
				max(occ_window(fs_occ2, fs_occ_foot.z, fs_occ_k.z), occ_window(fs_occ3, fs_occ_foot.w, fs_occ_k.w)));
		a = alb.a * mix(1.0, fs_occ_style.x, w);
		if (fs_sil_xf.w > 0.0) {
			float front = smoothstep(0.0, fs_occ_style.y, v_sort.y - fs_occ_foot.x) * fs_occ_k.x;
			if (front > 0.0) {
				vec2 p = v_world - fs_sil_xf.xy;
				p.x *= fs_sil_xf.z;
				p += fs_sil_frame.xy;
				float s = sil_alpha(p);
				float smax = max(max(sil_alpha(p + vec2(1.5, 0.0)), sil_alpha(p - vec2(1.5, 0.0))),
						max(sil_alpha(p + vec2(0.0, 1.5)), sil_alpha(p - vec2(0.0, 1.5))));
				float fill = s * (1.0 - w) * fs_occ_style.z * front;
				float edge = clamp(smax - s, 0.0, 1.0) * fs_occ_style.w * front;
				col = mix(col, fs_sil_fill.rgb, fill);
				col = mix(col, fs_sil_rim.rgb, edge);
				a = max(a, alb.a * edge);
			}
		}
	}
	if (fs_hl.z > 0.0 && distance(v_sort, fs_hl.xy) < 0.5) {
		// warm rim just outside the alpha edge + a slight warm lift: the reserved interactive signal (Art Bible §5)
		// a crisp ring (fs_hl_style.z texels) and a soft halo (w texels, 40%)
		float m = 0.0;
		float m2 = 0.0;
		for (int i = 0; i < 12; i++) {
			float ang = float(i) * 0.5235988;
			vec2 d = vec2(cos(ang), sin(ang)) * TEXTURE_PIXEL_SIZE;
			m = max(m, texture(TEXTURE, UV + d * fs_hl_style.z).a);
			m2 = max(m2, texture(TEXTURE, UV + d * fs_hl_style.w).a);
		}
		float edge = clamp(max(m, m2 * 0.4) - alb.a, 0.0, 1.0) * fs_hl_style.x * fs_hl.z;
		col += fs_hl_col.rgb * fs_hl_style.y * fs_hl.z;
		float oa = a + edge * (1.0 - a);
		col = (col * a + fs_hl_col.rgb * edge * (1.0 - a)) / max(oa, 1e-4);
		a = oa;
	}
	COLOR = vec4(col, a);
}
