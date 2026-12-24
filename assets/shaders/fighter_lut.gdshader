shader_type canvas_item;
render_mode unshaded;

// O(1) 17-index red-channel LUT shader for DEAD WEIGHT.
// Zero loops, filter_nearest, safe for GL Compatibility mobile GPUs.
uniform sampler2D palette_lut : filter_nearest, repeat_disable;
uniform float flash_amount : hint_range(0.0, 1.0) = 0.0;
uniform vec4 flash_color : source_color = vec4(1.0, 1.0, 1.0, 1.0);

void fragment() {
	vec4 idx_tex = texture(TEXTURE, UV);
	if (idx_tex.a < 0.5) {
		discard;
	}
	// Snap red-channel index byte (i * 15 + 7) cleanly to texel center in 17x1 LUT.
	float idx = floor(idx_tex.r * 17.0);
	float lut_u = (clamp(idx, 0.0, 16.0) + 0.5) / 17.0;
	vec4 pal = texture(palette_lut, vec2(lut_u, 0.5));
	vec3 out_rgb = mix(pal.rgb, flash_color.rgb, flash_amount);
	COLOR = vec4(out_rgb, pal.a * idx_tex.a);
}
