// Add inside FILAMENT_VERT:
uniform float u_focus_dist;   // Act 3: 4.6 | Act 4: 5.8 | Act 5: 3.1 | Act 6: 5.4
out float v_view_z;
out float v_coc;

// After vec4 clip_pos = mix(clip0, clip1, in_quad.x);
v_view_z = clip_pos.w;
v_coc = clamp(abs(v_view_z - u_focus_dist) / 3.2, 0.0, 1.0);
// Minimum width of 1.35 px against aliasing flicker during distant camera flights:
float min_ndc_w = 1.35 / u_resolution.y;
float width_eff = max(in_width, min_ndc_w * clip_pos.w) * (1.0 + 1.35 * v_coc);
vec2 offset = normal * in_quad.y * width_eff;
