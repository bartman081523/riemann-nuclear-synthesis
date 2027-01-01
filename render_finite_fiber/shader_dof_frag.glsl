// Add inside FILAMENT_FRAG (soft focus + exponential depth fog):
in float v_view_z;
in float v_coc;

float fog = exp(-0.085 * max(0.0, v_view_z - 2.0));
float softness = mix(18.0, 4.2, v_coc);     // sharp in focus, soft in bokeh
float energy_att = mix(1.0, 0.36, v_coc) * fog;
float core = exp(-softness * dist * dist);
float halo = 0.26 * exp(-3.2 * dist * dist);
float intensity = (core + halo) * v_energy * energy_att * mix(0.85, 1.0, cap);
