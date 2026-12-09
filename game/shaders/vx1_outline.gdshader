// Inverted-hull ink outline (next_pass of the toon material).
// Width is in metres and scaled up slightly with distance so it stays visible.
shader_type spatial;
render_mode cull_front, unshaded, shadows_disabled;

uniform vec3 ink : source_color = vec3(0.08, 0.06, 0.12);
uniform float width = 0.018;

void vertex() {
	VERTEX += NORMAL * width;
}

void fragment() {
	ALBEDO = ink;
}
