/*
 * Exporter and Streaming Engine for 455,052,511 Primes (up to 10^10)
 * Copyright (c) 2026 riemann-nuclear-synthesis research consortium.
 *
 * Supported Export Formats:
 *   1. bitset  : 625 MB (1 bit per odd integer up to 10^10, enables O(1) membership lookup)
 *   2. gaps    : ~455 MB (compact delta encoding of prime differences)
 *   3. bin     : ~3.64 GB (raw little-endian uint64_t binary stream)
 *   4. text    : ~4.95 GB (plain ASCII decimal numbers, one per line)
 */

#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <stdbool.h>
#include <string.h>
#include <math.h>
#include <omp.h>

#define BASE_LIMIT 1000000

int main(int argc, char **argv) {
    const char *format = "bitset";
    const char *out_path = "primes_10e10.bitset";
    uint64_t target = 10000000000ULL; // 10^10

    if (argc > 1) format = argv[1];
    if (argc > 2) out_path = argv[2];
    if (argc > 3) target = strtoull(argv[3], NULL, 10);

    printf("=================================================================\n");
    printf("Exporter for 455 Million Primes (Conductor Ceiling: %lu)\n", target);
    printf("Target Format: %s\n", format);
    printf("Output Path:   %s\n", out_path);
    printf("=================================================================\n");

    double t0 = omp_get_wtime();

    // 1. Base Sieve up to sqrt(target)
    int sqrt_lim = (int)sqrt(target) + 1;
    if (sqrt_lim < BASE_LIMIT) sqrt_lim = BASE_LIMIT;

    bool *is_prime = (bool*)malloc((sqrt_lim + 1) * sizeof(bool));
    for (int i = 0; i <= sqrt_lim; i++) is_prime[i] = true;
    is_prime[0] = is_prime[1] = false;
    for (int p = 2; p * p <= sqrt_lim; p++) {
        if (is_prime[p]) {
            for (int i = p * p; i <= sqrt_lim; i += p)
                is_prime[i] = false;
        }
    }

    int base_count = 0;
    for (int i = 2; i <= sqrt_lim; i++) if (is_prime[i]) base_count++;
    int *base_primes = (int*)malloc(base_count * sizeof(int));
    int idx = 0;
    for (int i = 2; i <= sqrt_lim; i++) if (is_prime[i]) base_primes[idx++] = i;
    free(is_prime);

    // 2. Export according to format
    FILE *fp = fopen(out_path, "wb");
    if (!fp) {
        fprintf(stderr, "Error: cannot open output file %s for writing\n", out_path);
        free(base_primes);
        return 1;
    }

    uint64_t segment_size = 4000000ULL;
    uint64_t total_primes = 0;

    if (strcmp(format, "bitset") == 0) {
        // Bitset: odd numbers up to target -> (target / 2) bits = target / 16 bytes
        uint64_t num_odds = target / 2;
        uint64_t byte_count = (num_odds + 7) / 8;
        uint8_t *bitset = (uint8_t*)calloc(byte_count, 1);

        printf("Allocated %lu MB for bitset in RAM...\n", byte_count / (1024 * 1024));

        #pragma omp parallel for schedule(dynamic)
        for (uint64_t low = 3; low < target; low += segment_size) {
            uint64_t high = low + segment_size - 1;
            if (high >= target) high = target - 1;
            uint64_t len = high - low + 1;

            bool *seg = (bool*)malloc(len * sizeof(bool));
            for (uint64_t i = 0; i < len; i++) seg[i] = true;

            for (int i = 0; i < base_count; i++) {
                uint64_t p = base_primes[i];
                if (p * p > high) break;
                uint64_t start = ((low + p - 1) / p) * p;
                if (start < p * p) start = p * p;
                for (uint64_t j = start; j <= high; j += p) {
                    seg[j - low] = false;
                }
            }

            for (uint64_t i = 0; i < len; i++) {
                uint64_t q = low + i;
                if (q >= 3 && (q % 2 == 1) && seg[i]) {
                    uint64_t odd_idx = (q - 1) / 2;
                    uint64_t byte_idx = odd_idx / 8;
                    uint8_t bit_mask = (uint8_t)(1 << (odd_idx % 8));
                    #pragma omp atomic
                    bitset[byte_idx] |= bit_mask;
                }
            }
            free(seg);
        }

        // Count ones in bitset + add 2 (which is the only even prime)
        total_primes = 1; // for p = 2
        for (uint64_t i = 0; i < byte_count; i++) {
            total_primes += __builtin_popcount(bitset[i]);
        }

        fwrite(bitset, 1, byte_count, fp);
        free(bitset);

    } else if (strcmp(format, "gaps") == 0) {
        // Gap-encoding: sequence of half-gaps (p_{n+1} - p_n) / 2
        uint64_t prev_prime = 2;
        total_primes = 1;

        for (uint64_t low = 2; low < target; low += segment_size) {
            uint64_t high = low + segment_size - 1;
            if (high >= target) high = target - 1;
            uint64_t len = high - low + 1;

            bool *seg = (bool*)malloc(len * sizeof(bool));
            for (uint64_t i = 0; i < len; i++) seg[i] = true;

            for (int i = 0; i < base_count; i++) {
                uint64_t p = base_primes[i];
                if (p * p > high) break;
                uint64_t start = ((low + p - 1) / p) * p;
                if (start < p * p) start = p * p;
                for (uint64_t j = start; j <= high; j += p) {
                    seg[j - low] = false;
                }
            }

            for (uint64_t i = 0; i < len; i++) {
                uint64_t q = low + i;
                if (q >= 2 && seg[i]) {
                    if (q > 2) {
                        uint64_t gap = q - prev_prime;
                        uint64_t half_gap = gap / 2;
                        if (half_gap <= 254) {
                            uint8_t byte_val = (uint8_t)half_gap;
                            fputc(byte_val, fp);
                        } else {
                            // Escape code 255 followed by 16-bit gap
                            fputc(255, fp);
                            uint16_t hg16 = (uint16_t)half_gap;
                            fwrite(&hg16, sizeof(uint16_t), 1, fp);
                        }
                        prev_prime = q;
                        total_primes++;
                    }
                }
            }
            free(seg);
        }

    } else if (strcmp(format, "bin") == 0) {
        // Raw uint64_t binary stream
        for (uint64_t low = 2; low < target; low += segment_size) {
            uint64_t high = low + segment_size - 1;
            if (high >= target) high = target - 1;
            uint64_t len = high - low + 1;

            bool *seg = (bool*)malloc(len * sizeof(bool));
            for (uint64_t i = 0; i < len; i++) seg[i] = true;

            for (int i = 0; i < base_count; i++) {
                uint64_t p = base_primes[i];
                if (p * p > high) break;
                uint64_t start = ((low + p - 1) / p) * p;
                if (start < p * p) start = p * p;
                for (uint64_t j = start; j <= high; j += p) {
                    seg[j - low] = false;
                }
            }

            for (uint64_t i = 0; i < len; i++) {
                uint64_t q = low + i;
                if (q >= 2 && seg[i]) {
                    fwrite(&q, sizeof(uint64_t), 1, fp);
                    total_primes++;
                }
            }
            free(seg);
        }
    } else {
        // Plain text ASCII
        for (uint64_t low = 2; low < target; low += segment_size) {
            uint64_t high = low + segment_size - 1;
            if (high >= target) high = target - 1;
            uint64_t len = high - low + 1;

            bool *seg = (bool*)malloc(len * sizeof(bool));
            for (uint64_t i = 0; i < len; i++) seg[i] = true;

            for (int i = 0; i < base_count; i++) {
                uint64_t p = base_primes[i];
                if (p * p > high) break;
                uint64_t start = ((low + p - 1) / p) * p;
                if (start < p * p) start = p * p;
                for (uint64_t j = start; j <= high; j += p) {
                    seg[j - low] = false;
                }
            }

            for (uint64_t i = 0; i < len; i++) {
                uint64_t q = low + i;
                if (q >= 2 && seg[i]) {
                    fprintf(fp, "%lu\n", q);
                    total_primes++;
                }
            }
            free(seg);
        }
    }

    fclose(fp);
    double t1 = omp_get_wtime();

    printf("Successfully exported %lu primes to %s\n", total_primes, out_path);
    printf("Total Elapsed Time: %.3f seconds on %d OpenMP threads\n", t1 - t0, omp_get_max_threads());
    printf("=================================================================\n");

    free(base_primes);
    return 0;
}
