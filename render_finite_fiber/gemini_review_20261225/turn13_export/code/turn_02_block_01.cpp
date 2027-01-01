// Double-Double Struktur für phasenstabile Berechnung bei t ~ 1e12
struct dd { double hi, lo; };

// Error-Free Transformation: TwoProd via Hardware-FMA
__device__ inline dd two_prod(double a, double b) {
    double p = a * b;
    double e = fma(a, b, -p);
    return {p, e};
}

// Exakte Phasenreduktion: frac( (t / 2pi) * ln(k) )
__device__ inline double compute_phase_cycles(dd t_over_2pi, uint64_t k) {
    dd ln_k = dd_log_u64(k);              // Hochpräziser Logarithmus (~106 Bit)
    dd prod = dd_mul(t_over_2pi, ln_k);   // Exaktes Produkt
    dd frac = dd_sub(prod, dd_floor(prod));
    return frac.hi + frac.lo;             // Exakt in [0, 1)
}

// Kernel für exakten Nahbereich (Close-up / The Weave)
__global__ void zeta_walk_segment(
    dd t_over_2pi, uint64_t k_start, uint32_t count,
    double2 base_sum, double2* out_vertices
) {
    // 1. Jeder Thread berechnet seinen Einzelvektor v_k
    uint32_t idx = blockIdx.x * blockDim.x + threadIdx.x;
    if (idx >= count) return;
    uint64_t k = k_start + idx;

    double phi = compute_phase_cycles(t_over_2pi, k);
    double angle = -6.28318530717958647692 * phi;
    double inv_sqrt_k = rsqrt((double)k);

    double2 step = { inv_sqrt_k * cos(angle), inv_sqrt_k * sin(angle) };

    // 2. Paralleler Prefix-Sum (Scan) über den Block / das Segment
    //    (in Kahan- oder Double-Double-Akkumulation gegen Drift)
    double2 local_sum = block_inclusive_scan_dd(step);
    out_vertices[idx] = { base_sum.x + local_sum.x, base_sum.y + local_sum.y };
}
