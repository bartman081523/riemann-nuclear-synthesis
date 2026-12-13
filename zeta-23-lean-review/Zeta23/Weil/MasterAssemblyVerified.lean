/-
Copyright (c) 2026 riemann-nuclear-synthesis research consortium. All rights reserved.
Released under Apache 2.0 license.

Zeta23/Weil/MasterAssemblyVerified.lean — the Master Assembly Reduction, corrected.

## Why this file exists

`Zeta23/Weil/MasterKernel.lean` carried a `sorry` at
`master_assembly_tight_bound`, stating

    2 * c * r - (r + c^2 * b) = (∑ j, if m j = 1 then 3 else 4) + c^2 * b.

That statement is **false**, for two independent reasons:

  1. It drops the pair blocks' trace contribution. The trace of the
     certificate is `(∑ m_j) + c·b`, not `r`. With `r = 0` and `b = 1` the left
     side evaluates to `-4` while the right side is `4`.
  2. It prices every multiplicity `≥ 2` as a double zero, so it is also wrong
     for on-line multiplicities that are not all `1`: at `r = 1`, `m = (2,)`
     the left side is `3` and the right side `4`.

A `sorry` hides both. Rather than delete the claim, this module states the
content it was reaching for, correctly, and proves it. The file is import-free,
so it is checkable by `lean`, `leanchecker` and `nanoda_bin` alone — the same
three-kernel treatment the other `*Verified.lean` modules get.

## What is actually true

With `tr = (∑ m_j) + c·b` and `‖·‖² = (∑ m_j²) + c²·b`, the certificate

    2c·tr − ‖·‖²  =  ∑_j (2c·m_j − m_j²)  +  c²·b

is an identity in `ℤ`, for every `c`, every `b` and every finite list of
multiplicities. The per-atom penalty `k_c(m) = 2c·m − m²` is exactly Lemma R's
`k_c`, and at `c = 2` it specialises to `k_2(1) = 3` and `k_2(2) = 4` — the two
extremal values the architecture relies on.

The pair-block contribution is written `pairSq c b = c * (c * b)` throughout,
never `c * c * b`. That is not cosmetic: it keeps the block a single atom, which
is what lets `omega` see the induction hypothesis as a literal subterm.
-/

namespace Zeta23.Weil.MasterAssembly

/-- The per-atom rank-trace penalty `k_c(m) = 2·c·m − m²`.

    This is Lemma R's `k_c` (`Zeta23/ZeroSide/TightMult.lean`), here in integer
    arithmetic so that the identity below is a statement about the integers and
    needs no analysis. -/
def kc (c m : Int) : Int := 2 * c * m - m * m

/-- Sum of the per-atom penalties over a list of on-line multiplicities. -/
def penalties (c : Int) (ms : List Int) : Int :=
  ms.foldr (fun m acc => kc c m + acc) 0

/-- `∑ m_j` over a list of multiplicities. -/
def sumL (ms : List Int) : Int := ms.foldr (· + ·) 0

/-- `∑ m_j²` over a list of multiplicities. -/
def sqSum (ms : List Int) : Int := ms.foldr (fun m acc => m * m + acc) 0

/-- The pair blocks' contribution to `‖·‖²`: `b` blocks of eigenvalue `c`.

    Written `c * (c * b)` and not `c * c * b` so that it stays one atom. -/
def pairSq (c b : Int) : Int := c * (c * b)

/-- The certificate's trace: the on-line atoms plus the pair blocks. -/
def tr (c b : Int) (ms : List Int) : Int := sumL ms + c * b

/-- The certificate's squared Frobenius norm. -/
def frobSq (c b : Int) (ms : List Int) : Int := sqSum ms + pairSq c b

/-- The certificate `2c·tr − ‖·‖²`. -/
def cert (c b : Int) (ms : List Int) : Int := 2 * c * tr c b ms - frobSq c b ms

/-- Distributivity, spelled out as a `calc` so that the associativity is
    discharged explicitly rather than left to a normaliser that is not
    available in an import-free file. -/
private theorem mul_add_triple (c b m S : Int) :
    2 * c * ((m + S) + c * b) = 2 * c * m + 2 * c * (S + c * b) := by
  calc 2 * c * ((m + S) + c * b)
      = 2 * c * (m + S) + 2 * c * (c * b) := by rw [Int.mul_add]
    _ = (2 * c * m + 2 * c * S) + 2 * c * (c * b) := by rw [Int.mul_add]
    _ = 2 * c * m + (2 * c * S + 2 * c * (c * b)) := by omega
    _ = 2 * c * m + 2 * c * (S + c * b) := by rw [Int.mul_add]

/-- Adding one atom changes the certificate by exactly that atom's penalty. -/
private theorem increment (c b m S Q : Int) :
    2 * c * ((m + S) + c * b) - ((m * m + Q) + pairSq c b)
      = (2 * c * (S + c * b) - (Q + pairSq c b)) + kc c m := by
  rw [mul_add_triple]
  unfold kc
  omega

/-- **The Master Assembly Reduction.**

    The certificate is exactly the sum of the per-atom penalties plus `c²` per
    pair block. This is the identity `master_assembly_tight_bound` was trying to
    state; the version with `r` in place of `∑ m_j` and with every `m ≥ 2`
    priced as `2` is not an identity and is refuted in
    `old_form_refuted_no_pairs` and `old_form_refuted_double_zero` below. -/
theorem cert_eq_penalties (c b : Int) (ms : List Int) :
    cert c b ms = penalties c ms + pairSq c b := by
  induction ms with
  | nil =>
    unfold cert tr frobSq sumL sqSum penalties
    simp only [List.foldr_nil, Int.zero_add]
    unfold pairSq
    have h : 2 * c * (c * b) = 2 * (c * (c * b)) := by ac_rfl
    rw [h]; omega
  | cons m rest ih =>
    unfold cert tr frobSq sumL sqSum penalties at *
    simp only [List.foldr_cons]
    rw [increment c b m _ _, ih]
    omega

/-- **The `c = 2` certificate.** For simple zeros (`m = 1`) the penalty is `3`
    and for double zeros (`m = 2`) it is `4`, so the certificate counts them. -/
theorem cert_two_of_simple_and_double (ms : List Int)
    (h : ∀ m ∈ ms, m = 1 ∨ m = 2) :
    penalties 2 ms
      = 3 * (ms.filter (fun m => m = 1)).length
        + 4 * (ms.filter (fun m => m = 2)).length := by
  induction ms with
  | nil => simp [penalties]
  | cons m rest ih =>
    have hm : m = 1 ∨ m = 2 := h m (List.mem_cons_self ..)
    have hrest : ∀ x ∈ rest, x = 1 ∨ x = 2 :=
      fun x hx => h x (List.mem_cons_of_mem _ hx)
    have ih' := ih hrest
    unfold penalties at *
    simp only [List.foldr_cons, List.filter_cons]
    rcases hm with rfl | rfl <;> simp [kc] at * <;> omega

/-- `k_2(1) = 3`: a simple zero. -/
theorem kc_two_one : kc 2 1 = 3 := by decide

/-- `k_2(2) = 4`: a double zero. -/
theorem kc_two_two : kc 2 2 = 4 := by decide

/-- `k_3(3) = 9`: the triple-zero value used in the `c = 3` bookkeeping. -/
theorem kc_three_three : kc 3 3 = 9 := by decide

/-- **Refutation 1: the old form ignored the pair blocks' trace contribution.**

    With no on-line zeros (`r = 0`) and one pair block (`b = 1`), the old left
    side `2·c·r − (r + c²·b)` gives `−4` at `c = 2`, while the old right side
    `(∑ over no atoms) + c²·b` gives `4`. So the old statement is not an identity
    in `b`. -/
theorem old_form_refuted_no_pairs :
    (2 * 2 * 0 - (0 + 2 * 2 * 1) : Int) ≠ (0 + 2 * 2 * 1) := by decide

/-- **Refutation 2: the old form priced every `m ≥ 2` as a double zero.**

    With one on-line zero of multiplicity `2` and no pair blocks, the old left
    side `2·c·r − (r + c²·b)` gives `3` at `c = 2` (it only sees `r = 1`), while
    the penalty sum `k_2(2) = 4` gives `4`. The two differ, so the old statement
    is not an identity in the multiplicities either. -/
theorem old_form_refuted_double_zero :
    (2 * 2 * 1 - (1 + 2 * 2 * 0) : Int) ≠ (kc 2 2 + 2 * 2 * 0) := by decide

/-- The certificate's per-atom penalty is non-negative within the rank bound
    `m ≤ c`, which is Lemma R's hypothesis. -/
theorem kc_nonneg_of_le {c m : Int} (h0 : 0 ≤ m) (hle : m ≤ c) : 0 ≤ kc c m := by
  unfold kc
  have h2 : 0 ≤ 2 * c - m := by omega
  have hmul : 0 ≤ m * (2 * c - m) := Int.mul_nonneg h0 h2
  rw [Int.mul_sub] at hmul
  rw [Int.mul_comm m (2 * c)] at hmul
  exact hmul

#print axioms cert_eq_penalties
#print axioms cert_two_of_simple_and_double
#print axioms kc_two_one
#print axioms kc_two_two
#print axioms kc_three_three
#print axioms old_form_refuted_no_pairs
#print axioms old_form_refuted_double_zero
#print axioms kc_nonneg_of_le

def main : IO Unit :=
  IO.println "Lean 4 MasterAssemblyVerified: identity proved, old form refuted."

end Zeta23.Weil.MasterAssembly

def main : IO Unit := Zeta23.Weil.MasterAssembly.main
