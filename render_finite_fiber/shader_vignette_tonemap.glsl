// Add inside TONEMAP_FRAG before gamma (subtle radial vignette):
vec2 uv_c = v_uv * 2.0 - 1.0;
float vignette = clamp(1.0 - 0.22 * dot(uv_c, uv_c), 0.72, 1.0);
vec3 hdr = (bg + texture(u_scene, v_uv).rgb + u_bloom_strength * texture(u_bloom, v_uv).rgb) * vignette;
