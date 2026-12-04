/-
Copyright (c) 2026 riemann-nuclear-synthesis research consortium. All rights reserved.
Released under Apache 2.0 license.

Zeta23/Weil/Kernel7UniversalVerified.lean — Universal (∀ q ≥ 2) Formal Verification
of the Kernel-7 Metaplectic Rank-2, FFT-Gram, Trace-Gauss, and Householder Identities.

Whereas numerical Kernel 7 verifies finite primes (e.g. q ≤ 20,000) in IEEE-754 arithmetic,
this module proves the exact underlying operator, Gram-matrix, Gauss-sum, and compressed
2x2 Householder identities universally for ALL dimensions q ≥ 2 (and ALL odd q ≥ 3 for
|G_q|^2 = q and |Tr(W_q)|^2 = |det(M_q)|^2) over any commutative involutive ring
(`CommStarRing`) equipped with a primitive q-th root of unity.

Via Negativa: At composite q = 4 with non-primitive ω = -1 (where 1+ω+ω^2+ω^3 = 0 still
holds!), row 0 and row 2 have inner product 4 ≠ 0, proving `h_omega_prim` cannot be relaxed.

Zero `sorry`, zero Mathlib imports, verified under `lean -t 0`, `leanchecker`, and `nanoda_bin`.
-/

namespace Zeta23.Weil.Kernel7Universal

/-! ## 1. Commutative Involutive Ring & Finite Sums -/

/-- Commutative ring with an involutive star conjugation. -/
structure CommStarRing (α : Type) where
  zero : α
  one : α
  add : α → α → α
  neg : α → α
  mul : α → α → α
  star : α → α
  h_add_assoc : ∀ a b c : α, add (add a b) c = add a (add b c)
  h_add_comm : ∀ a b : α, add a b = add b a
  h_zero_add : ∀ a : α, add zero a = a
  h_add_neg : ∀ a : α, add a (neg a) = zero
  h_mul_assoc : ∀ a b c : α, mul (mul a b) c = mul a (mul b c)
  h_mul_comm : ∀ a b : α, mul a b = mul b a
  h_one_mul : ∀ a : α, mul one a = a
  h_left_distrib : ∀ a b c : α, mul a (add b c) = add (mul a b) (mul a c)
  h_star_star : ∀ a : α, star (star a) = a
  h_star_add : ∀ a b : α, star (add a b) = add (star a) (star b)
  h_star_mul : ∀ a b : α, star (mul a b) = mul (star b) (star a)

namespace CommStarRing

variable {α : Type} (R : CommStarRing α)

def sub (a b : α) : α := R.add a (R.neg b)

def nsmul : Nat → α → α
  | 0, _ => R.zero
  | n + 1, a => R.add (nsmul n a) a

def pow (a : α) : Nat → α
  | 0 => R.one
  | n + 1 => R.mul (pow a n) a

def finSum : Nat → (Nat → α) → α
  | 0, _ => R.zero
  | n + 1, f => R.add (finSum n f) (f n)

theorem add_zero (a : α) : R.add a R.zero = a := by
  rw [R.h_add_comm, R.h_zero_add]

theorem neg_add (a : α) : R.add (R.neg a) a = R.zero := by
  rw [R.h_add_comm, R.h_add_neg]

theorem add_right_cancel {a b c : α} (h : R.add a c = R.add b c) : a = b := by
  have h1 : R.add (R.add a c) (R.neg c) = R.add (R.add b c) (R.neg c) :=
    congrArg (fun x => R.add x (R.neg c)) h
  rw [R.h_add_assoc, R.h_add_assoc, R.h_add_neg, add_zero, add_zero] at h1
  exact h1

theorem neg_zero : R.neg R.zero = R.zero := by
  have h : R.add (R.neg R.zero) R.zero = R.add R.zero R.zero := by
    rw [neg_add, R.h_zero_add]
  exact add_right_cancel R h

theorem neg_add_distrib (a b : α) : R.neg (R.add a b) = R.add (R.neg a) (R.neg b) := by
  have h : R.add (R.neg (R.add a b)) (R.add a b) =
      R.add (R.add (R.neg a) (R.neg b)) (R.add a b) := by
    rw [neg_add, R.h_add_assoc, ← R.h_add_assoc (R.neg b) a b,
        R.h_add_comm (R.neg b) a, R.h_add_assoc a (R.neg b) b, neg_add, add_zero, neg_add]
  exact add_right_cancel R h

theorem mul_one (a : α) : R.mul a R.one = a := by
  rw [R.h_mul_comm, R.h_one_mul]

theorem mul_swap_right (a b c : α) :
    R.mul (R.mul a b) c = R.mul (R.mul a c) b := by
  rw [R.h_mul_assoc, R.h_mul_comm b c, ← R.h_mul_assoc]

theorem mul4_reorder (a b c d : α) :
    R.mul (R.mul a b) (R.mul c d) = R.mul (R.mul a c) (R.mul b d) := by
  rw [R.h_mul_assoc a b (R.mul c d), ← R.h_mul_assoc b c d,
      R.h_mul_comm b c, R.h_mul_assoc c b d, ← R.h_mul_assoc]

theorem mul4_inner_pair (a b c d : α) :
    R.mul (R.mul a b) (R.mul c d) = R.mul (R.mul a (R.mul c b)) d := by
  rw [R.h_mul_assoc a b (R.mul c d), ← R.h_mul_assoc b c d,
      R.h_mul_comm b c, ← R.h_mul_assoc]

theorem right_distrib (a b c : α) :
    R.mul (R.add a b) c = R.add (R.mul a c) (R.mul b c) := by
  rw [R.h_mul_comm, R.h_left_distrib, R.h_mul_comm c a, R.h_mul_comm c b]

theorem mul_zero (a : α) : R.mul a R.zero = R.zero := by
  have h : R.add (R.mul a R.zero) R.zero = R.add (R.mul a R.zero) (R.mul a R.zero) := by
    calc R.add (R.mul a R.zero) R.zero
        = R.mul a R.zero := add_zero R _
      _ = R.mul a (R.add R.zero R.zero) := by rw [R.h_zero_add]
      _ = R.add (R.mul a R.zero) (R.mul a R.zero) := R.h_left_distrib a R.zero R.zero
  rw [R.h_add_comm (R.mul a R.zero) R.zero, R.h_add_comm (R.mul a R.zero) (R.mul a R.zero)] at h
  exact (add_right_cancel R h).symm

theorem zero_mul (a : α) : R.mul R.zero a = R.zero := by
  rw [R.h_mul_comm, mul_zero]

theorem mul_neg (a b : α) : R.mul a (R.neg b) = R.neg (R.mul a b) := by
  have h : R.add (R.mul a (R.neg b)) (R.mul a b) = R.add (R.neg (R.mul a b)) (R.mul a b) := by
    calc R.add (R.mul a (R.neg b)) (R.mul a b)
        = R.mul a (R.add (R.neg b) b) := (R.h_left_distrib a (R.neg b) b).symm
      _ = R.mul a R.zero := by rw [neg_add]
      _ = R.zero := mul_zero R a
      _ = R.add (R.neg (R.mul a b)) (R.mul a b) := (neg_add R _).symm
  exact add_right_cancel R h

theorem neg_mul (a b : α) : R.mul (R.neg a) b = R.neg (R.mul a b) := by
  rw [R.h_mul_comm, mul_neg, R.h_mul_comm]

theorem neg_neg (a : α) : R.neg (R.neg a) = a := by
  have h : R.add (R.neg (R.neg a)) (R.neg a) = R.add a (R.neg a) := by
    rw [neg_add, R.h_add_neg]
  exact add_right_cancel R h

theorem star_zero : R.star R.zero = R.zero := by
  have h : R.add (R.star R.zero) R.zero = R.add (R.star R.zero) (R.star R.zero) := by
    calc R.add (R.star R.zero) R.zero
        = R.star R.zero := add_zero R _
      _ = R.star (R.add R.zero R.zero) := by rw [R.h_zero_add]
      _ = R.add (R.star R.zero) (R.star R.zero) := R.h_star_add _ _
  rw [R.h_add_comm (R.star R.zero) R.zero] at h
  exact (add_right_cancel R h).symm

theorem star_one : R.star R.one = R.one := by
  calc R.star R.one
      = R.mul (R.star R.one) R.one := (mul_one R _).symm
    _ = R.mul (R.star R.one) (R.star (R.star R.one)) := by rw [R.h_star_star]
    _ = R.star (R.mul (R.star R.one) R.one) := (R.h_star_mul _ _).symm
    _ = R.star (R.star R.one) := by rw [mul_one]
    _ = R.one := R.h_star_star _

theorem star_neg (a : α) : R.star (R.neg a) = R.neg (R.star a) := by
  have h : R.add (R.star (R.neg a)) (R.star a) = R.add (R.neg (R.star a)) (R.star a) := by
    calc R.add (R.star (R.neg a)) (R.star a)
        = R.star (R.add (R.neg a) a) := (R.h_star_add _ _).symm
      _ = R.star R.zero := by rw [neg_add]
      _ = R.zero := star_zero R
      _ = R.add (R.neg (R.star a)) (R.star a) := (neg_add R _).symm
  exact add_right_cancel R h

theorem star_sub (a b : α) : R.star (sub R a b) = sub R (R.star a) (R.star b) := by
  dsimp [sub]
  rw [R.h_star_add, star_neg]

theorem sub_self (a : α) : sub R a a = R.zero := R.h_add_neg a

theorem left_distrib_sub (a b c : α) :
    R.mul a (sub R b c) = sub R (R.mul a b) (R.mul a c) := by
  dsimp [sub]
  rw [R.h_left_distrib, mul_neg]

theorem right_distrib_sub (a b c : α) :
    R.mul (sub R a b) c = sub R (R.mul a c) (R.mul b c) := by
  dsimp [sub]
  rw [right_distrib, neg_mul]

/-! ### Powers & `nsmul` -/

theorem pow_add (a : α) : ∀ m n : Nat, pow R a (m + n) = R.mul (pow R a m) (pow R a n)
  | m, 0 => by simp [pow, mul_one]
  | m, n + 1 => by
      have ih := pow_add a m n
      show pow R a ((m + n) + 1) = R.mul (pow R a m) (R.mul (pow R a n) a)
      dsimp [pow]
      rw [ih, R.h_mul_assoc]

theorem pow_mul (a : α) : ∀ m n : Nat, pow R a (m * n) = pow R (pow R a m) n
  | _, 0 => by simp [pow]
  | m, n + 1 => by
      have ih := pow_mul a m n
      rw [Nat.mul_succ, pow_add, ih]
      rfl

theorem pow_one_base : ∀ n : Nat, pow R R.one n = R.one
  | 0 => rfl
  | n + 1 => by dsimp [pow]; rw [pow_one_base n, R.h_one_mul]

theorem pow_mod (a : α) {q : Nat} (_hq : q > 0) (ha : pow R a q = R.one) (k : Nat) :
    pow R a (k % q) = pow R a k := by
  have hdiv : k = q * (k / q) + k % q := (Nat.div_add_mod k q).symm
  have hrew : pow R a k = pow R a (q * (k / q) + k % q) := congrArg (pow R a) hdiv
  rw [hrew, pow_add, pow_mul, ha, pow_one_base, R.h_one_mul]

theorem star_pow (a : α) : ∀ n : Nat, R.star (pow R a n) = pow R (R.star a) n
  | 0 => star_one R
  | n + 1 => by
      dsimp [pow]
      rw [R.h_star_mul, star_pow a n, R.h_mul_comm]

theorem nsmul_succ_split {n : Nat} (hn : n ≥ 1) (a : α) :
    nsmul R n a = R.add (nsmul R (n - 1) a) a := by
  have hrew : nsmul R n a = nsmul R ((n - 1) + 1) a :=
    congrArg (fun m => nsmul R m a) (Nat.sub_add_cancel hn).symm
  rw [hrew]
  rfl

theorem nsmul_one_add : ∀ m n : Nat, R.add (nsmul R m R.one) (nsmul R n R.one) = nsmul R (m + n) R.one
  | m, 0 => by simp [nsmul, add_zero]
  | m, n + 1 => by
      dsimp [nsmul]
      rw [← R.h_add_assoc, nsmul_one_add m n]

theorem nsmul_mul (a : α) : ∀ n : Nat, nsmul R n a = R.mul (nsmul R n R.one) a
  | 0 => by simp [nsmul, zero_mul]
  | n + 1 => by
      dsimp [nsmul]
      rw [nsmul_mul a n, right_distrib, R.h_one_mul]

theorem nsmul_star (a : α) (ha : R.star a = a) : ∀ n : Nat, R.star (nsmul R n a) = nsmul R n a
  | 0 => star_zero R
  | n + 1 => by
      dsimp [nsmul]
      rw [R.h_star_add, nsmul_star a ha n, ha]

theorem star_nsmul_one (n : Nat) : R.star (nsmul R n R.one) = nsmul R n R.one :=
  nsmul_star R R.one (star_one R) n

theorem nsmul_mul_nsmul_one (m n : Nat) :
    R.mul (nsmul R m R.one) (nsmul R n R.one) = nsmul R (m * n) R.one := by
  induction n with
  | zero => simp [nsmul, mul_zero]
  | succ k ih =>
      dsimp [nsmul]
      rw [R.h_left_distrib, ih, mul_one, nsmul_one_add, Nat.mul_succ]

/-! ### Finite Sum Algebra -/

theorem finSum_congr {n : Nat} {f g : Nat → α} (h : ∀ k : Nat, k < n → f k = g k) :
    finSum R n f = finSum R n g := by
  induction n with
  | zero => rfl
  | succ m ih =>
      dsimp [finSum]
      rw [ih (fun k hk => h k (Nat.lt_succ_of_lt hk)), h m (Nat.lt_succ_self m)]

theorem finSum_zero (n : Nat) : finSum R n (fun _ => R.zero) = R.zero := by
  induction n with
  | zero => rfl
  | succ m ih => dsimp [finSum]; rw [ih, R.h_zero_add]

theorem finSum_add (n : Nat) (f g : Nat → α) :
    finSum R n (fun k => R.add (f k) (g k)) = R.add (finSum R n f) (finSum R n g) := by
  induction n with
  | zero => simp [finSum, R.h_zero_add]
  | succ m ih =>
      dsimp [finSum]
      rw [ih, R.h_add_assoc, R.h_add_assoc]
      congr 1
      rw [← R.h_add_assoc (finSum R m g) (f m) (g m), R.h_add_comm (finSum R m g) (f m), R.h_add_assoc]

theorem finSum_neg (n : Nat) (f : Nat → α) :
    finSum R n (fun k => R.neg (f k)) = R.neg (finSum R n f) := by
  induction n with
  | zero => exact (neg_zero R).symm
  | succ m ih =>
      dsimp [finSum]
      rw [ih, neg_add_distrib]

theorem finSum_sub (n : Nat) (f g : Nat → α) :
    finSum R n (fun k => sub R (f k) (g k)) = sub R (finSum R n f) (finSum R n g) := by
  dsimp [sub]
  rw [finSum_add, finSum_neg]

theorem finSum_mul_left (a : α) (n : Nat) (f : Nat → α) :
    R.mul a (finSum R n f) = finSum R n (fun k => R.mul a (f k)) := by
  induction n with
  | zero => simp [finSum, mul_zero]
  | succ m ih =>
      dsimp [finSum]
      rw [R.h_left_distrib, ih]

theorem finSum_mul_right (n : Nat) (f : Nat → α) (b : α) :
    R.mul (finSum R n f) b = finSum R n (fun k => R.mul (f k) b) := by
  rw [R.h_mul_comm, finSum_mul_left]
  exact finSum_congr R (fun k _ => R.h_mul_comm b (f k))

theorem finSum_star (n : Nat) (f : Nat → α) :
    R.star (finSum R n f) = finSum R n (fun k => R.star (f k)) := by
  induction n with
  | zero => exact star_zero R
  | succ m ih =>
      dsimp [finSum]
      rw [R.h_star_add, ih]

theorem finSum_const (n : Nat) (c : α) :
    finSum R n (fun _ => c) = nsmul R n c := by
  induction n with
  | zero => rfl
  | succ m ih => dsimp [finSum, nsmul]; rw [ih]

theorem finSum_swap (m n : Nat) (f : Nat → Nat → α) :
    finSum R m (fun i => finSum R n (fun j => f i j)) =
      finSum R n (fun j => finSum R m (fun i => f i j)) := by
  induction m with
  | zero =>
      dsimp [finSum]
      exact (finSum_zero R n).symm
  | succ k ih =>
      dsimp [finSum]
      rw [ih, ← finSum_add]

theorem finSum_split_head (n : Nat) (f : Nat → α) :
    finSum R (n + 1) f = R.add (f 0) (finSum R n (fun k => f (k + 1))) := by
  induction n with
  | zero =>
      dsimp [finSum]
      rw [R.h_zero_add, add_zero]
  | succ m ih =>
      show R.add (finSum R (m + 1) f) (f (m + 1)) =
        R.add (f 0) (R.add (finSum R m (fun k => f (k + 1))) (f (m + 1)))
      rw [ih, R.h_add_assoc]

theorem finSum_eq_split_head {q : Nat} (hq : q ≥ 1) (f : Nat → α) :
    finSum R q f = R.add (f 0) (finSum R (q - 1) (fun k => f (k + 1))) := by
  have hrew : finSum R q f = finSum R ((q - 1) + 1) f :=
    congrArg (fun n => finSum R n f) (Nat.sub_add_cancel hq).symm
  rw [hrew, finSum_split_head]

theorem finSum_shift_one (q : Nat) (hq : q > 0) (f : Nat → α)
    (hper : ∀ k : Nat, f (k % q) = f k) :
    finSum R q (fun k => f (k + 1)) = finSum R q f := by
  cases q with
  | zero => exact absurd hq (Nat.lt_irrefl 0)
  | succ m =>
      have hsplit : finSum R (m + 1) f = R.add (f 0) (finSum R m (fun k => f (k + 1))) :=
        finSum_split_head R m f
      have hlast : f (m + 1) = f 0 := by
        calc f (m + 1) = f ((m + 1) % (m + 1)) := (hper (m + 1)).symm
          _ = f 0 := by simp [Nat.mod_self]
      calc finSum R (m + 1) (fun k => f (k + 1))
          = R.add (finSum R m (fun k => f (k + 1))) (f (m + 1)) := rfl
        _ = R.add (finSum R m (fun k => f (k + 1))) (f 0) := by rw [hlast]
        _ = R.add (f 0) (finSum R m (fun k => f (k + 1))) := R.h_add_comm _ _
        _ = finSum R (m + 1) f := hsplit.symm

theorem finSum_shift_mod (q : Nat) (hq : q > 0) (f : Nat → α)
    (hper : ∀ k : Nat, f (k % q) = f k) :
    ∀ y : Nat, finSum R q (fun k => f (k + y)) = finSum R q f
  | 0 => by simp
  | y + 1 => by
      have ih := finSum_shift_mod q hq f hper y
      have hcongr : finSum R q (fun k => f (k + (y + 1))) =
          finSum R q (fun k => f ((k + 1) + y)) :=
        finSum_congr R (fun k _ => congrArg f (Nat.add_right_comm k y 1))
      rw [hcongr]
      let g : Nat → α := fun k => f (k + y)
      have hgper : ∀ k : Nat, g (k % q) = g k := by
        intro k
        dsimp [g]
        rw [← hper (k % q + y), Nat.mod_add_mod, hper (k + y)]
      have hstep : finSum R q (fun k => g (k + 1)) = finSum R q g :=
        finSum_shift_one R q hq g hgper
      exact hstep.trans ih

theorem finSum_kronecker_left (n : Nat) (i : Nat) (hi : i < n) (f : Nat → α) :
    finSum R n (fun k => if i = k then f k else R.zero) = f i := by
  induction n with
  | zero => exact absurd hi (Nat.not_lt_zero i)
  | succ m ih =>
      dsimp [finSum]
      cases Nat.eq_or_lt_of_le (Nat.lt_succ_iff.mp hi) with
      | inl heq =>
          subst heq
          have h0 : finSum R i (fun k => if i = k then f k else R.zero) = R.zero := by
            have hc : finSum R i (fun k => if i = k then f k else R.zero) =
                finSum R i (fun _ => R.zero) :=
              finSum_congr R (fun k hk => if_neg (Nat.ne_of_gt hk))
            rw [hc, finSum_zero]
          rw [h0, R.h_zero_add, if_pos rfl]
      | inr hlt =>
          have hne : i ≠ m := Nat.ne_of_lt hlt
          rw [ih hlt, if_neg hne, add_zero]

/-! ## 2. Root-of-Unity Geometric Orthogonality -/

theorem geom_telescoping (r : α) :
    ∀ n : Nat, R.mul (sub R R.one r) (finSum R n (pow R r)) = sub R R.one (pow R r n)
  | 0 => by simp [finSum, pow, mul_zero, sub_self]
  | n + 1 => by
      have ih := geom_telescoping r n
      dsimp [finSum, pow]
      rw [R.h_left_distrib, ih]
      dsimp [sub]
      rw [R.h_add_assoc]
      congr 1
      have h_expand : R.mul (R.add R.one (R.neg r)) (pow R r n) =
          R.add (pow R r n) (R.neg (R.mul (pow R r n) r)) := by
        rw [right_distrib, R.h_one_mul, neg_mul, R.h_mul_comm r (pow R r n)]
      rw [h_expand, ← R.h_add_assoc, neg_add, R.h_zero_add]

theorem root_sum_zero_of_cancel {q : Nat} (r : α)
    (hq_pow : pow R r q = R.one)
    (h_nzd : ∀ x : α, R.mul (sub R R.one r) x = R.zero → x = R.zero) :
    finSum R q (pow R r) = R.zero := by
  apply h_nzd
  rw [geom_telescoping, hq_pow, sub_self]

theorem root_fluct_sum_neg_one {q : Nat} (hq : q ≥ 2) (r : α)
    (hsum : finSum R q (pow R r) = R.zero) :
    finSum R (q - 1) (fun k => pow R r (k + 1)) = R.neg R.one := by
  have hq1 : 1 ≤ q := Nat.le_trans (by decide : 1 ≤ 2) hq
  have hsplit : finSum R q (pow R r) =
      R.add (pow R r 0) (finSum R (q - 1) (fun k => pow R r (k + 1))) :=
    finSum_eq_split_head R hq1 (pow R r)
  rw [hsum] at hsplit
  have hpow0 : pow R r 0 = R.one := rfl
  rw [hpow0] at hsplit
  have h1 : R.add (R.neg R.one) R.zero =
      R.add (R.neg R.one) (R.add R.one (finSum R (q - 1) (fun k => pow R r (k + 1)))) :=
    congrArg (fun x => R.add (R.neg R.one) x) hsplit
  rw [add_zero, ← R.h_add_assoc, neg_add, R.h_zero_add] at h1
  exact h1.symm

end CommStarRing

/-! ## 3. Concrete Kernel-7 Operator Packaging for Arbitrary q ≥ 2 -/

open CommStarRing

/-- Minimal concrete operator parameters at dimension `q ≥ 2` over a `CommStarRing`. -/
structure Kernel7Params {α : Type} (R : CommStarRing α) (q : Nat) where
  hq : q ≥ 2
  omega : α
  h_omega_pow : pow R omega q = R.one
  h_omega_unit : R.mul (R.star omega) omega = R.one
  h_omega_prim : ∀ d : Nat, 1 ≤ d → d < q →
    ∀ x : α, R.mul (sub R R.one (pow R omega d)) x = R.zero → x = R.zero
  inv_sqrt_q : α
  h_sq_star : R.star inv_sqrt_q = inv_sqrt_q
  h_sq_inv : nsmul R q (R.mul inv_sqrt_q inv_sqrt_q) = R.one
  inv_sqrt_qm1 : α
  h_sqm1_star : R.star inv_sqrt_qm1 = inv_sqrt_qm1
  h_sqm1_inv : nsmul R (q - 1) (R.mul inv_sqrt_qm1 inv_sqrt_qm1) = R.one

namespace Kernel7

section Ops

variable {α : Type} (R : CommStarRing α)

def kronecker (a b : Nat) : α := if a = b then R.one else R.zero

def e0 (i : Nat) : α := if i = 0 then R.one else R.zero

def matMul (n : Nat) (A B : Nat → Nat → α) (i j : Nat) : α :=
  finSum R n (fun k => R.mul (A i k) (B k j))

def matAdj (A : Nat → Nat → α) (i j : Nat) : α := R.star (A j i)

def matSub (A B : Nat → Nat → α) (i j : Nat) : α := sub R (A i j) (B i j)

def matTrace (n : Nat) (A : Nat → Nat → α) : α := finSum R n (fun j => A j j)

def dot (n : Nat) (x y : Nat → α) : α := finSum R n (fun k => R.mul (R.star (x k)) (y k))

theorem e0_star (i : Nat) : R.star (e0 R i) = e0 R i := by
  dsimp [e0]
  by_cases hi : i = 0
  · subst hi; rw [if_pos rfl, star_one]
  · rw [if_neg hi, star_zero]

theorem matMul_assoc (n : Nat) (A B C : Nat → Nat → α) (i j : Nat) :
    matMul R n (matMul R n A B) C i j = matMul R n A (matMul R n B C) i j := by
  dsimp [matMul]
  have hL : finSum R n (fun m => R.mul (finSum R n (fun k => R.mul (A i k) (B k m))) (C m j)) =
      finSum R n (fun m => finSum R n (fun k => R.mul (A i k) (R.mul (B k m) (C m j)))) := by
    apply finSum_congr R
    intro m _
    rw [finSum_mul_right]
    exact finSum_congr R (fun k _ => R.h_mul_assoc (A i k) (B k m) (C m j))
  rw [hL, finSum_swap]
  apply finSum_congr R
  intro k _
  rw [← finSum_mul_left]

theorem matMul_kronecker_left {n : Nat} (A : Nat → Nat → α) {i j : Nat} (hi : i < n) :
    matMul R n (kronecker R) A i j = A i j := by
  dsimp [matMul, kronecker]
  have ht : finSum R n (fun k => R.mul (if i = k then R.one else R.zero) (A k j)) =
      finSum R n (fun k => if i = k then A k j else R.zero) := by
    apply finSum_congr R
    intro k _
    split
    · rw [R.h_one_mul]
    · rw [zero_mul]
  rw [ht, finSum_kronecker_left R n i hi]

theorem matSub_mul_right (n : Nat) (A B C : Nat → Nat → α) (i j : Nat) :
    matMul R n (matSub R A B) C i j = sub R (matMul R n A C i j) (matMul R n B C i j) := by
  dsimp [matMul, matSub]
  have ht : finSum R n (fun k => R.mul (sub R (A i k) (B i k)) (C k j)) =
      finSum R n (fun k => sub R (R.mul (A i k) (C k j)) (R.mul (B i k) (C k j))) :=
    finSum_congr R (fun k _ => right_distrib_sub R (A i k) (B i k) (C k j))
  rw [ht, finSum_sub]

end Ops

section Theorems

variable {α : Type} {R : CommStarRing α} {q : Nat} (K : Kernel7Params R q)
include K

def inv_qm1 : α := R.mul K.inv_sqrt_qm1 K.inv_sqrt_qm1

def inv_q : α := R.mul K.inv_sqrt_q K.inv_sqrt_q

/-- Unscaled √(q-1) = (q - 1) * q₁^{-1/2}, avoiding an extra carrier parameter. -/
def sqrt_qm1 : α := nsmul R (q - 1) K.inv_sqrt_qm1

def u (i : Nat) : α := if i = 0 then R.zero else K.inv_sqrt_qm1

/-- Concrete rank-2 Galois-orbit projector P_q = |e_0⟩⟨e_0| + |u⟩⟨u|. -/
def P_q (i j : Nat) : α :=
  R.add (R.mul (e0 R i) (e0 R j)) (R.mul (u K i) (u K j))

/-- Concrete DFT matrix F_q(j, k) = q^{-1/2} ω^{j k}. -/
def F_q (j k : Nat) : α :=
  R.mul K.inv_sqrt_q (pow R K.omega (j * k))

/-- Concrete quadratic chirp D_q(j, k) = δ_{j,k} ω^{j^2}. -/
def D_q (j k : Nat) : α :=
  if j = k then pow R K.omega (j * j) else R.zero

/-- Unitary factor U_q = D_q * F_q. -/
def U_q : Nat → Nat → α := matMul R q (D_q K) (F_q K)

/-- Discrete Metaplectic Master Operator W_q = P_q * U_q. -/
def W_q : Nat → Nat → α := matMul R q (P_q K) (U_q K)

/-- Kernel-7 rank-2 vectors v_0 and v_1 such that W_q = e_0 v_0^* + u v_1^*. -/
def v0 (j : Nat) : α := R.star (U_q K 0 j)

def v1 (j : Nat) : α :=
  R.star (finSum R q (fun m => R.mul (u K m) (U_q K m j)))

/-- Quadratic Gauss sum G_q = ∑_{m < q} ω^{m^2}. -/
def G_q : α := finSum R q (fun m => pow R K.omega (m * m))

/-- Spectral fluctuation factor γ_q = (G_q - 1) / (q - 1). -/
def gamma_q : α := R.mul (inv_qm1 K) (sub R (G_q K) R.one)

theorem omega_power_unit (k : Nat) :
    R.mul (pow R K.omega k) (R.star (pow R K.omega k)) = R.one := by
  rw [star_pow]
  induction k with
  | zero => simp [pow, R.h_one_mul]
  | succ m ih =>
      dsimp [pow]
      rw [mul4_reorder, ih, R.h_mul_comm K.omega (R.star K.omega), K.h_omega_unit, R.h_one_mul]

theorem omega_star_mul_power (k : Nat) :
    R.mul (R.star (pow R K.omega k)) (pow R K.omega k) = R.one := by
  rw [R.h_mul_comm]; exact omega_power_unit K k

theorem u_star (i : Nat) : R.star (u K i) = u K i := by
  dsimp [u]
  by_cases hi : i = 0
  · subst hi; rw [if_pos rfl, star_zero]
  · rw [if_neg hi, K.h_sqm1_star]

theorem qm1_mul_inv_qm1 : R.mul (nsmul R (q - 1) R.one) (inv_qm1 K) = R.one := by
  dsimp [inv_qm1]
  rw [← nsmul_mul]
  exact K.h_sqm1_inv

theorem q_mul_inv_q : R.mul (nsmul R q R.one) (inv_q K) = R.one := by
  dsimp [inv_q]
  rw [← nsmul_mul]
  exact K.h_sq_inv

theorem sqrt_qm1_star : R.star (sqrt_qm1 K) = sqrt_qm1 K :=
  nsmul_star R K.inv_sqrt_qm1 K.h_sqm1_star (q - 1)

theorem sqrt_qm1_sq : R.mul (sqrt_qm1 K) (sqrt_qm1 K) = nsmul R (q - 1) R.one := by
  dsimp [sqrt_qm1]
  rw [nsmul_mul R K.inv_sqrt_qm1 (q - 1), mul4_reorder, R.h_mul_assoc,
      ← nsmul_mul R (R.mul K.inv_sqrt_qm1 K.inv_sqrt_qm1) (q - 1), K.h_sqm1_inv, mul_one]

theorem U_q_eval (r s : Nat) (hr : r < q) :
    U_q K r s = R.mul K.inv_sqrt_q (pow R K.omega (r * r + r * s)) := by
  dsimp [U_q, matMul, D_q, F_q]
  have ht : ∀ m : Nat,
      R.mul (if r = m then pow R K.omega (r * r) else R.zero)
            (R.mul K.inv_sqrt_q (pow R K.omega (m * s))) =
      if r = m then R.mul K.inv_sqrt_q (pow R K.omega (r * r + r * s)) else R.zero := by
    intro m
    by_cases hrm : r = m
    · subst hrm
      rw [if_pos rfl, if_pos rfl, ← R.h_mul_assoc,
          R.h_mul_comm (pow R K.omega (r * r)) K.inv_sqrt_q, R.h_mul_assoc, ← pow_add]
    · rw [if_neg hrm, if_neg hrm, zero_mul]
  rw [finSum_congr R (fun m _ => ht m), finSum_kronecker_left R q r hr]

theorem G_q_split :
    G_q K = R.add R.one (finSum R (q - 1) (fun k => pow R K.omega ((k + 1) * (k + 1)))) := by
  have hq1 : 1 ≤ q := Nat.le_trans (by decide : 1 ≤ 2) K.hq
  dsimp [G_q]
  rw [finSum_eq_split_head R hq1]
  rfl

/-! ### Theorem 1: Orthonormality of `{e_0, u}` & Concrete Projector `P_q` for ALL q ≥ 2 -/

theorem dot_e0_e0 : dot R q (e0 R) (e0 R) = R.one := by
  have hq1 : 1 ≤ q := Nat.le_trans (by decide : 1 ≤ 2) K.hq
  dsimp [dot]
  rw [finSum_eq_split_head R hq1]
  have h0 : R.mul (R.star (e0 R 0)) (e0 R 0) = R.one := by
    dsimp [e0]; rw [star_one, R.h_one_mul]
  have hrest : finSum R (q - 1) (fun k => R.mul (R.star (e0 R (k + 1))) (e0 R (k + 1))) = R.zero := by
    have hc := finSum_congr (n := q - 1) R (fun k _ => by
      change R.mul (R.star (e0 R (k + 1))) (e0 R (k + 1)) = R.zero
      dsimp [e0]; exact mul_zero R _)
    rw [hc, finSum_zero]
  rw [h0, hrest, add_zero]

theorem dot_u_u : dot R q (u K) (u K) = R.one := by
  have hq1 : 1 ≤ q := Nat.le_trans (by decide : 1 ≤ 2) K.hq
  dsimp [dot]
  rw [finSum_eq_split_head R hq1]
  have h0 : R.mul (R.star (u K 0)) (u K 0) = R.zero := by
    dsimp [u]; rw [star_zero, zero_mul]
  have hrest : finSum R (q - 1) (fun k => R.mul (R.star (u K (k + 1))) (u K (k + 1))) = R.one := by
    have hc := finSum_congr (n := q - 1) R (fun k _ => by
      change R.mul (R.star (u K (k + 1))) (u K (k + 1)) = R.mul K.inv_sqrt_qm1 K.inv_sqrt_qm1
      dsimp [u]; rw [K.h_sqm1_star])
    rw [hc, finSum_const, K.h_sqm1_inv]
  rw [h0, R.h_zero_add, hrest]

theorem dot_e0_u : dot R q (e0 R) (u K) = R.zero := by
  dsimp [dot]
  have hz : finSum R q (fun k => R.mul (R.star (e0 R k)) (u K k)) = finSum R q (fun _ => R.zero) := by
    apply finSum_congr R
    intro k _
    by_cases hk : k = 0
    · subst hk; dsimp [e0, u]; exact mul_zero R _
    · dsimp [e0, u]; rw [if_neg hk, star_zero, zero_mul]
  rw [hz, finSum_zero]

theorem dot_u_e0 : dot R q (u K) (e0 R) = R.zero := by
  dsimp [dot]
  have hz : finSum R q (fun k => R.mul (R.star (u K k)) (e0 R k)) = finSum R q (fun _ => R.zero) := by
    apply finSum_congr R
    intro k _
    by_cases hk : k = 0
    · subst hk; dsimp [e0, u]; rw [star_zero, zero_mul]
    · dsimp [e0, u]; rw [if_neg hk, if_neg hk, mul_zero]
  rw [hz, finSum_zero]

theorem P_q_selfadjoint (i j : Nat) : matAdj R (P_q K) i j = P_q K i j := by
  dsimp [matAdj, P_q]
  rw [R.h_star_add, R.h_star_mul, R.h_star_mul, e0_star, e0_star, u_star, u_star]

theorem P_q_idempotent (i j : Nat) : matMul R q (P_q K) (P_q K) i j = P_q K i j := by
  dsimp [matMul, P_q]
  have h_term : ∀ k : Nat,
      R.mul (R.add (R.mul (e0 R i) (e0 R k)) (R.mul (u K i) (u K k)))
            (R.add (R.mul (e0 R k) (e0 R j)) (R.mul (u K k) (u K j))) =
      R.add
        (R.add
          (R.mul (R.mul (e0 R i) (R.mul (R.star (e0 R k)) (e0 R k))) (e0 R j))
          (R.mul (R.mul (e0 R i) (R.mul (R.star (e0 R k)) (u K k))) (u K j)))
        (R.add
          (R.mul (R.mul (u K i) (R.mul (R.star (u K k)) (e0 R k))) (e0 R j))
          (R.mul (R.mul (u K i) (R.mul (R.star (u K k)) (u K k))) (u K j))) := by
    intro k
    rw [e0_star, u_star, right_distrib, R.h_left_distrib, R.h_left_distrib]
    congr 1 <;> congr 1 <;> simp only [R.h_mul_assoc]
  rw [finSum_congr R (fun k _ => h_term k), finSum_add, finSum_add, finSum_add]
  have h1 : finSum R q (fun k => R.mul (R.mul (e0 R i) (R.mul (R.star (e0 R k)) (e0 R k))) (e0 R j)) =
      R.mul (R.mul (e0 R i) (dot R q (e0 R) (e0 R))) (e0 R j) := by
    dsimp [dot]; simp only [← finSum_mul_right, ← finSum_mul_left]
  have h2 : finSum R q (fun k => R.mul (R.mul (e0 R i) (R.mul (R.star (e0 R k)) (u K k))) (u K j)) =
      R.mul (R.mul (e0 R i) (dot R q (e0 R) (u K))) (u K j) := by
    dsimp [dot]; simp only [← finSum_mul_right, ← finSum_mul_left]
  have h3 : finSum R q (fun k => R.mul (R.mul (u K i) (R.mul (R.star (u K k)) (e0 R k))) (e0 R j)) =
      R.mul (R.mul (u K i) (dot R q (u K) (e0 R))) (e0 R j) := by
    dsimp [dot]; simp only [← finSum_mul_right, ← finSum_mul_left]
  have h4 : finSum R q (fun k => R.mul (R.mul (u K i) (R.mul (R.star (u K k)) (u K k))) (u K j)) =
      R.mul (R.mul (u K i) (dot R q (u K) (u K))) (u K j) := by
    dsimp [dot]; simp only [← finSum_mul_right, ← finSum_mul_left]
  rw [h1, h2, h3, h4, dot_e0_e0 K, dot_e0_u K, dot_u_e0 K, dot_u_u K]
  rw [mul_one, mul_zero, zero_mul, add_zero, mul_zero, zero_mul, R.h_zero_add, mul_one]

theorem P_q_trace : matTrace R q (P_q K) = R.add R.one R.one := by
  dsimp [matTrace, P_q]
  rw [finSum_add]
  have h1 : finSum R q (fun j => R.mul (e0 R j) (e0 R j)) = dot R q (e0 R) (e0 R) :=
    finSum_congr R (fun k _ => by rw [e0_star])
  have h2 : finSum R q (fun j => R.mul (u K j) (u K j)) = dot R q (u K) (u K) :=
    finSum_congr R (fun k _ => by rw [u_star])
  rw [h1, h2, dot_e0_e0 K, dot_u_u K]

/-! ### Theorem 2: Unitarity of `F_q`, `D_q`, `U_q` & Exact `W_q * W_q^* = P_q` for ALL q ≥ 2 -/

theorem omega_orthogonality {a b : Nat} (ha : a < q) (hb : b < q) :
    finSum R q (fun k => R.mul (pow R K.omega (a * k)) (R.star (pow R K.omega (b * k)))) =
      if a = b then nsmul R q R.one else R.zero := by
  by_cases hab : a = b
  · subst hab
    rw [if_pos rfl]
    have hc : finSum R q (fun k => R.mul (pow R K.omega (a * k)) (R.star (pow R K.omega (a * k)))) =
        finSum R q (fun _ => R.one) :=
      finSum_congr R (fun k _ => omega_power_unit K (a * k))
    rw [hc, finSum_const]
  · rw [if_neg hab]
    cases Nat.lt_or_gt_of_ne hab with
    | inl hlt =>
        let d := b - a
        have hd1 : 1 ≤ d := Nat.sub_pos_of_lt hlt
        have hdq : d < q := Nat.lt_of_le_of_lt (Nat.sub_le b a) hb
        have h_term : ∀ k : Nat,
            R.mul (pow R K.omega (a * k)) (R.star (pow R K.omega (b * k))) =
              R.star (pow R (pow R K.omega d) k) := by
          intro k
          have hbk : b * k = a * k + d * k := by
            rw [← Nat.add_mul, Nat.add_sub_cancel' (Nat.le_of_lt hlt)]
          rw [hbk, pow_add, R.h_star_mul, ← R.h_mul_assoc,
              R.h_mul_comm (pow R K.omega (a * k)) (R.star (pow R K.omega (d * k))),
              R.h_mul_assoc, omega_power_unit K (a * k), mul_one, ← pow_mul]
        rw [finSum_congr R (fun k _ => h_term k), ← finSum_star]
        have hpow_d : pow R (pow R K.omega d) q = R.one := by
          rw [← pow_mul, Nat.mul_comm d q, pow_mul, K.h_omega_pow, pow_one_base]
        have hzero : finSum R q (pow R (pow R K.omega d)) = R.zero :=
          root_sum_zero_of_cancel R (pow R K.omega d) hpow_d (K.h_omega_prim d hd1 hdq)
        rw [hzero, star_zero]
    | inr hgt =>
        let d := a - b
        have hd1 : 1 ≤ d := Nat.sub_pos_of_lt hgt
        have hdq : d < q := Nat.lt_of_le_of_lt (Nat.sub_le a b) ha
        have h_term : ∀ k : Nat,
            R.mul (pow R K.omega (a * k)) (R.star (pow R K.omega (b * k))) =
              pow R (pow R K.omega d) k := by
          intro k
          have hak : a * k = d * k + b * k := by
            rw [← Nat.add_mul, Nat.sub_add_cancel (Nat.le_of_lt hgt)]
          rw [hak, pow_add, R.h_mul_assoc, omega_power_unit K (b * k), mul_one, ← pow_mul]
        rw [finSum_congr R (fun k _ => h_term k)]
        have hpow_d : pow R (pow R K.omega d) q = R.one := by
          rw [← pow_mul, Nat.mul_comm d q, pow_mul, K.h_omega_pow, pow_one_base]
        exact root_sum_zero_of_cancel R (pow R K.omega d) hpow_d (K.h_omega_prim d hd1 hdq)

theorem F_q_unitary {a b : Nat} (ha : a < q) (hb : b < q) :
    matMul R q (F_q K) (matAdj R (F_q K)) a b = kronecker R a b := by
  dsimp [matMul, matAdj, F_q, kronecker]
  have h_term : ∀ k : Nat,
      R.mul (R.mul K.inv_sqrt_q (pow R K.omega (a * k)))
            (R.star (R.mul K.inv_sqrt_q (pow R K.omega (b * k)))) =
      R.mul (R.mul K.inv_sqrt_q K.inv_sqrt_q)
            (R.mul (pow R K.omega (a * k)) (R.star (pow R K.omega (b * k)))) := by
    intro k
    rw [R.h_star_mul, K.h_sq_star, R.h_mul_comm (R.star (pow R K.omega (b * k))) K.inv_sqrt_q,
        mul4_reorder]
  rw [finSum_congr R (fun k _ => h_term k), ← finSum_mul_left, omega_orthogonality K ha hb]
  split
  · rw [R.h_mul_comm, ← nsmul_mul, K.h_sq_inv]
  · exact mul_zero R _

theorem D_q_unitary {a b : Nat} (ha : a < q) (_hb : b < q) :
    matMul R q (D_q K) (matAdj R (D_q K)) a b = kronecker R a b := by
  dsimp [matMul, matAdj, D_q, kronecker]
  have h_term : ∀ k : Nat,
      R.mul (if a = k then pow R K.omega (a * a) else R.zero)
            (R.star (if b = k then pow R K.omega (b * b) else R.zero)) =
      if a = k then
        (if b = a then R.mul (pow R K.omega (a * a)) (R.star (pow R K.omega (a * a))) else R.zero)
      else R.zero := by
    intro k
    by_cases hak : a = k
    · subst hak
      rw [if_pos rfl, if_pos rfl]
      by_cases hba : b = a
      · subst hba; rw [if_pos rfl, if_pos rfl]
      · rw [if_neg hba, if_neg hba, star_zero, mul_zero]
    · rw [if_neg hak, if_neg hak, zero_mul]
  rw [finSum_congr R (fun k _ => h_term k), finSum_kronecker_left R q a ha]
  by_cases hab : a = b
  · subst hab; rw [if_pos rfl, if_pos rfl, omega_power_unit]
  · rw [if_neg hab, if_neg (Ne.symm hab)]

theorem U_q_unitary {a b : Nat} (ha : a < q) (hb : b < q) :
    matMul R q (U_q K) (matAdj R (U_q K)) a b = kronecker R a b := by
  dsimp [matMul, matAdj]
  have ht2 : ∀ k : Nat,
      R.mul (U_q K a k) (R.star (U_q K b k)) =
      R.mul (R.mul (pow R K.omega (a * a)) (R.star (pow R K.omega (b * b))))
            (R.mul (F_q K a k) (R.star (F_q K b k))) := by
    intro k
    rw [U_q_eval K a k ha, U_q_eval K b k hb]
    have hUa : R.mul K.inv_sqrt_q (pow R K.omega (a * a + a * k)) =
        R.mul (pow R K.omega (a * a)) (F_q K a k) := by
      dsimp [F_q]
      rw [pow_add, ← R.h_mul_assoc, R.h_mul_comm K.inv_sqrt_q, R.h_mul_assoc]
    have hUb : R.mul K.inv_sqrt_q (pow R K.omega (b * b + b * k)) =
        R.mul (pow R K.omega (b * b)) (F_q K b k) := by
      dsimp [F_q]
      rw [pow_add, ← R.h_mul_assoc, R.h_mul_comm K.inv_sqrt_q, R.h_mul_assoc]
    rw [hUa, hUb, R.h_star_mul, R.h_mul_comm (R.star (F_q K b k)), mul4_reorder]
  rw [finSum_congr R (fun k _ => ht2 k), ← finSum_mul_left]
  have hFF : finSum R q (fun k => R.mul (F_q K a k) (R.star (F_q K b k))) = kronecker R a b :=
    F_q_unitary K ha hb
  rw [hFF]
  dsimp [kronecker]
  by_cases hab : a = b
  · subst hab; rw [if_pos rfl, mul_one, omega_power_unit]
  · rw [if_neg hab, mul_zero]

/-! ### Theorem 3: Universal Rank-2 Factorization `W_q = e_0 v_0^* + u v_1^*` & `Gram = I_2` -/

theorem W_q_rank2_factorization (i j : Nat) :
    W_q K i j = R.add (R.mul (e0 R i) (R.star (v0 K j))) (R.mul (u K i) (R.star (v1 K j))) := by
  dsimp [W_q, matMul, P_q, v0, v1]
  rw [R.h_star_star, R.h_star_star]
  have ht : ∀ m : Nat,
      R.mul (R.add (R.mul (e0 R i) (e0 R m)) (R.mul (u K i) (u K m))) (U_q K m j) =
      R.add (R.mul (e0 R i) (R.mul (e0 R m) (U_q K m j)))
            (R.mul (u K i) (R.mul (u K m) (U_q K m j))) := by
    intro m
    rw [right_distrib, R.h_mul_assoc, R.h_mul_assoc]
  rw [finSum_congr R (fun m _ => ht m), finSum_add, ← finSum_mul_left, ← finSum_mul_left]
  congr 1
  have hq1 : 1 ≤ q := Nat.le_trans (by decide : 1 ≤ 2) K.hq
  rw [finSum_eq_split_head R hq1]
  have h0 : R.mul (e0 R 0) (U_q K 0 j) = U_q K 0 j := by
    dsimp [e0]; rw [R.h_one_mul]
  have hr : finSum R (q - 1) (fun k => R.mul (e0 R (k + 1)) (U_q K (k + 1) j)) = R.zero := by
    have hc := finSum_congr (n := q - 1) R (fun k _ => by
      change R.mul (e0 R (k + 1)) (U_q K (k + 1) j) = R.zero
      dsimp [e0]; exact zero_mul R _)
    rw [hc, finSum_zero]
  rw [h0, hr, add_zero]

theorem kernel7_gram_v0_v0 : dot R q (v0 K) (v0 K) = R.one := by
  dsimp [dot, v0]
  have h1 : finSum R q (fun k => R.mul (R.star (R.star (U_q K 0 k))) (R.star (U_q K 0 k))) =
      matMul R q (U_q K) (matAdj R (U_q K)) 0 0 :=
    finSum_congr R (fun k _ => by dsimp [matAdj]; rw [R.h_star_star])
  have h0q : 0 < q := Nat.lt_of_lt_of_le (by decide : 0 < 2) K.hq
  rw [h1, U_q_unitary K h0q h0q]
  dsimp [kronecker]

theorem kernel7_gram_v0_v1 : dot R q (v0 K) (v1 K) = R.zero := by
  dsimp [dot, v0, v1]
  have h_term : ∀ j : Nat,
      R.mul (R.star (R.star (U_q K 0 j)))
            (R.star (finSum R q (fun m => R.mul (u K m) (U_q K m j)))) =
      finSum R q (fun m => R.mul (u K m) (R.mul (U_q K 0 j) (R.star (U_q K m j)))) := by
    intro j
    rw [R.h_star_star, finSum_star, finSum_mul_left]
    exact finSum_congr R (fun m _ => by
      rw [R.h_star_mul, u_star, R.h_mul_comm (R.star (U_q K m j)) (u K m),
          ← R.h_mul_assoc, R.h_mul_comm (U_q K 0 j) (u K m), R.h_mul_assoc])
  rw [finSum_congr R (fun j _ => h_term j), finSum_swap]
  have h_inner : ∀ m : Nat, m < q →
      finSum R q (fun j => R.mul (u K m) (R.mul (U_q K 0 j) (R.star (U_q K m j)))) = R.zero := by
    intro m hm
    rw [← finSum_mul_left]
    have hU : finSum R q (fun j => R.mul (U_q K 0 j) (R.star (U_q K m j))) = kronecker R 0 m :=
      U_q_unitary K (Nat.lt_of_lt_of_le (by decide : 0 < 2) K.hq) hm
    rw [hU]
    dsimp [u, kronecker]
    by_cases hm0 : m = 0
    · subst hm0; rw [if_pos rfl, zero_mul]
    · rw [if_neg hm0, if_neg (Ne.symm hm0), mul_zero]
  rw [finSum_congr R h_inner, finSum_zero]

theorem kernel7_gram_v1_v0 : dot R q (v1 K) (v0 K) = R.zero := by
  have hconj : dot R q (v1 K) (v0 K) = R.star (dot R q (v0 K) (v1 K)) := by
    dsimp [dot]
    rw [finSum_star]
    exact finSum_congr R (fun k _ => by
      rw [R.h_star_mul, R.h_star_star, R.h_mul_comm (R.star (v1 K k)) (v0 K k)])
  rw [hconj, kernel7_gram_v0_v1 K, star_zero]

theorem kernel7_gram_v1_v1 : dot R q (v1 K) (v1 K) = R.one := by
  dsimp [dot, v1]
  have h_term : ∀ j : Nat,
      R.mul (R.star (R.star (finSum R q (fun m => R.mul (u K m) (U_q K m j)))))
            (R.star (finSum R q (fun n => R.mul (u K n) (U_q K n j)))) =
      finSum R q (fun m => R.mul (u K m)
        (finSum R q (fun n => R.mul (u K n) (R.mul (U_q K m j) (R.star (U_q K n j)))))) := by
    intro j
    rw [R.h_star_star, finSum_star, finSum_mul_right]
    apply finSum_congr R
    intro m _
    rw [finSum_mul_left, finSum_mul_left R (u K m)]
    apply finSum_congr R
    intro n _
    rw [R.h_star_mul, u_star, R.h_mul_comm (R.star (U_q K n j)) (u K n),
        R.h_mul_assoc (u K m) (U_q K m j), ← R.h_mul_assoc (U_q K m j) (u K n),
        R.h_mul_comm (U_q K m j) (u K n), R.h_mul_assoc (u K n)]
  rw [finSum_congr R (fun j _ => h_term j), finSum_swap]
  have h_swap_inner : ∀ m : Nat, m < q →
      finSum R q (fun j => R.mul (u K m)
        (finSum R q (fun n => R.mul (u K n) (R.mul (U_q K m j) (R.star (U_q K n j)))))) =
      R.mul (u K m) (u K m) := by
    intro m hm
    rw [← finSum_mul_left, finSum_swap]
    have h_inner_n : ∀ n : Nat, n < q →
        finSum R q (fun j => R.mul (u K n) (R.mul (U_q K m j) (R.star (U_q K n j)))) =
          if m = n then u K m else R.zero := by
      intro n hn
      rw [← finSum_mul_left]
      have hU : finSum R q (fun j => R.mul (U_q K m j) (R.star (U_q K n j))) = kronecker R m n :=
        U_q_unitary K hm hn
      rw [hU]
      dsimp [kronecker]
      by_cases hmn : m = n
      · subst hmn; rw [if_pos rfl, if_pos rfl, mul_one]
      · rw [if_neg hmn, if_neg hmn, mul_zero]
    rw [finSum_congr R h_inner_n, finSum_kronecker_left R q m hm]
  rw [finSum_congr R h_swap_inner]
  have h2 : finSum R q (fun m => R.mul (u K m) (u K m)) = dot R q (u K) (u K) :=
    finSum_congr R (fun m _ => by rw [u_star])
  rw [h2, dot_u_u K]

theorem W_q_gram_eq_P_q {a b : Nat} (_ha : a < q) (_hb : b < q) :
    matMul R q (W_q K) (matAdj R (W_q K)) a b = P_q K a b := by
  dsimp [matMul, matAdj]
  have h_term : ∀ j : Nat,
      R.mul (W_q K a j) (R.star (W_q K b j)) =
      R.add
        (R.add
          (R.mul (R.mul (e0 R a) (R.mul (R.star (v0 K j)) (v0 K j))) (e0 R b))
          (R.mul (R.mul (e0 R a) (R.mul (R.star (v0 K j)) (v1 K j))) (u K b)))
        (R.add
          (R.mul (R.mul (u K a) (R.mul (R.star (v1 K j)) (v0 K j))) (e0 R b))
          (R.mul (R.mul (u K a) (R.mul (R.star (v1 K j)) (v1 K j))) (u K b))) := by
    intro j
    rw [W_q_rank2_factorization K a j, W_q_rank2_factorization K b j]
    rw [R.h_star_add, R.h_star_mul, R.h_star_mul, e0_star, u_star, R.h_star_star, R.h_star_star]
    rw [right_distrib, R.h_left_distrib, R.h_left_distrib]
    congr 1
    · congr 1
      · rw [R.h_mul_assoc (e0 R a), ← R.h_mul_assoc (R.star (v0 K j)) (v0 K j), ← R.h_mul_assoc]
      · rw [R.h_mul_assoc (e0 R a), ← R.h_mul_assoc (R.star (v0 K j)) (v1 K j), ← R.h_mul_assoc]
    · congr 1
      · rw [R.h_mul_assoc (u K a), ← R.h_mul_assoc (R.star (v1 K j)) (v0 K j), ← R.h_mul_assoc]
      · rw [R.h_mul_assoc (u K a), ← R.h_mul_assoc (R.star (v1 K j)) (v1 K j), ← R.h_mul_assoc]
  rw [finSum_congr R (fun j _ => h_term j), finSum_add, finSum_add, finSum_add]
  have h1 : finSum R q (fun j => R.mul (R.mul (e0 R a) (R.mul (R.star (v0 K j)) (v0 K j))) (e0 R b)) =
      R.mul (R.mul (e0 R a) (dot R q (v0 K) (v0 K))) (e0 R b) := by
    dsimp [dot]; simp only [← finSum_mul_right, ← finSum_mul_left]
  have h2 : finSum R q (fun j => R.mul (R.mul (e0 R a) (R.mul (R.star (v0 K j)) (v1 K j))) (u K b)) =
      R.mul (R.mul (e0 R a) (dot R q (v0 K) (v1 K))) (u K b) := by
    dsimp [dot]; simp only [← finSum_mul_right, ← finSum_mul_left]
  have h3 : finSum R q (fun j => R.mul (R.mul (u K a) (R.mul (R.star (v1 K j)) (v0 K j))) (e0 R b)) =
      R.mul (R.mul (u K a) (dot R q (v1 K) (v0 K))) (e0 R b) := by
    dsimp [dot]; simp only [← finSum_mul_right, ← finSum_mul_left]
  have h4 : finSum R q (fun j => R.mul (R.mul (u K a) (R.mul (R.star (v1 K j)) (v1 K j))) (u K b)) =
      R.mul (R.mul (u K a) (dot R q (v1 K) (v1 K))) (u K b) := by
    dsimp [dot]; simp only [← finSum_mul_right, ← finSum_mul_left]
  rw [h1, h2, h3, h4, kernel7_gram_v0_v0 K, kernel7_gram_v0_v1 K, kernel7_gram_v1_v0 K, kernel7_gram_v1_v1 K]
  rw [mul_one, mul_zero, zero_mul, add_zero, mul_zero, zero_mul, R.h_zero_add, mul_one]
  rfl

/-! ### Theorem 4: Universal Fluctuation Annihilation `(I - P_q) W_q = 0` & Trace–Gauss Identity -/

theorem fluctuation_annihilation {a b : Nat} (ha : a < q) (_hb : b < q) :
    matMul R q (matSub R (kronecker R) (P_q K)) (W_q K) a b = R.zero := by
  rw [matSub_mul_right, matMul_kronecker_left R (W_q K) ha]
  have hPW : matMul R q (P_q K) (W_q K) a b = W_q K a b := by
    dsimp [W_q]
    rw [← matMul_assoc]
    dsimp [matMul]
    exact finSum_congr R (fun k _ => congrArg (fun x => R.mul x (U_q K k b)) (P_q_idempotent K a k))
  rw [hPW]
  exact sub_self R _

/-- Exact universal trace–Gauss formula:
    `Tr(W_q) = q^{-1/2} * (q - 1)^{-1} * (q - G_q)`. -/
theorem trace_gauss_identity :
    matTrace R q (W_q K) = R.mul K.inv_sqrt_q (R.mul (inv_qm1 K) (sub R (nsmul R q R.one) (G_q K))) := by
  have hq1 : 1 ≤ q := Nat.le_trans (by decide : 1 ≤ 2) K.hq
  have hq_eq : (q - 1) + 1 = q := Nat.sub_add_cancel hq1
  dsimp [matTrace, W_q, matMul]
  rw [finSum_swap]
  have hP : finSum R q (fun m => finSum R q (fun j => R.mul (P_q K j m) (U_q K m j))) =
      R.add (U_q K 0 0) (finSum R q (fun m => R.mul (u K m) (finSum R q (fun j => R.mul (u K j) (U_q K m j))))) := by
    have hsplit_inner : ∀ m : Nat,
        finSum R q (fun j => R.mul (P_q K j m) (U_q K m j)) =
        R.add (R.mul (e0 R m) (U_q K m 0))
              (R.mul (u K m) (finSum R q (fun j => R.mul (u K j) (U_q K m j)))) := by
      intro m
      dsimp [P_q]
      have ht : ∀ j : Nat,
          R.mul (R.add (R.mul (e0 R j) (e0 R m)) (R.mul (u K j) (u K m))) (U_q K m j) =
          R.add (R.mul (e0 R m) (R.mul (e0 R j) (U_q K m j)))
                (R.mul (u K m) (R.mul (u K j) (U_q K m j))) := by
        intro j
        rw [right_distrib, R.h_mul_comm (e0 R j) (e0 R m), R.h_mul_assoc,
            R.h_mul_comm (u K j) (u K m), R.h_mul_assoc]
      rw [finSum_congr R (fun j _ => ht j), finSum_add, ← finSum_mul_left, ← finSum_mul_left]
      congr 1
      rw [finSum_eq_split_head R hq1]
      have h0 : R.mul (e0 R 0) (U_q K m 0) = U_q K m 0 := by dsimp [e0]; rw [R.h_one_mul]
      have hr : finSum R (q - 1) (fun k => R.mul (e0 R (k + 1)) (U_q K m (k + 1))) = R.zero := by
        have hc : finSum R (q - 1) (fun k => R.mul (e0 R (k + 1)) (U_q K m (k + 1))) =
            finSum R (q - 1) (fun _ => R.zero) :=
          finSum_congr (n := q - 1) R (fun k _ => by dsimp [e0]; exact zero_mul R _)
        rw [hc, finSum_zero]
      rw [h0, hr, add_zero]
    rw [finSum_congr R (fun m _ => hsplit_inner m), finSum_add]
    congr 1
    rw [finSum_eq_split_head R hq1]
    have h0 : R.mul (e0 R 0) (U_q K 0 0) = U_q K 0 0 := by dsimp [e0]; rw [R.h_one_mul]
    have hr : finSum R (q - 1) (fun k => R.mul (e0 R (k + 1)) (U_q K (k + 1) 0)) = R.zero := by
      have hc : finSum R (q - 1) (fun k => R.mul (e0 R (k + 1)) (U_q K (k + 1) 0)) =
          finSum R (q - 1) (fun _ => R.zero) :=
        finSum_congr (n := q - 1) R (fun k _ => by dsimp [e0]; exact zero_mul R _)
      rw [hc, finSum_zero]
    rw [h0, hr, add_zero]
  rw [hP]
  have hU00 : U_q K 0 0 = K.inv_sqrt_q := by
    rw [U_q_eval K 0 0 (Nat.lt_of_lt_of_le (by decide : 0 < 2) K.hq)]
    simp [pow, mul_one]
  have h_fluct : ∀ k : Nat, k < q - 1 →
      finSum R (q - 1) (fun l => pow R K.omega ((k + 1) * (l + 1))) = R.neg R.one := by
    intro k hk
    have ha1 : 1 ≤ k + 1 := Nat.succ_le_succ (Nat.zero_le k)
    have haq : k + 1 < q := by
      have : k + 1 < (q - 1) + 1 := Nat.succ_lt_succ hk
      rwa [hq_eq] at this
    have hpow_a : pow R (pow R K.omega (k + 1)) q = R.one := by
      rw [← pow_mul, Nat.mul_comm (k + 1) q, pow_mul, K.h_omega_pow, pow_one_base]
    have hsum0 : finSum R q (pow R (pow R K.omega (k + 1))) = R.zero :=
      root_sum_zero_of_cancel R (pow R K.omega (k + 1)) hpow_a (K.h_omega_prim (k + 1) ha1 haq)
    have hneg1 := root_fluct_sum_neg_one R K.hq (pow R K.omega (k + 1)) hsum0
    have hcongr : finSum R (q - 1) (fun l => pow R K.omega ((k + 1) * (l + 1))) =
        finSum R (q - 1) (fun l => pow R (pow R K.omega (k + 1)) (l + 1)) :=
      finSum_congr R (fun l _ => pow_mul R K.omega (k + 1) (l + 1))
    rw [hcongr, hneg1]
  have h_second :
      finSum R q (fun m => R.mul (u K m) (finSum R q (fun j => R.mul (u K j) (U_q K m j)))) =
      R.mul K.inv_sqrt_q (R.mul (inv_qm1 K) (sub R R.one (G_q K))) := by
    rw [finSum_eq_split_head R hq1]
    have hm0 : R.mul (u K 0) (finSum R q (fun j => R.mul (u K j) (U_q K 0 j))) = R.zero := by
      dsimp [u]; rw [zero_mul]
    rw [hm0, R.h_zero_add]
    have h_inner_m : ∀ k : Nat, k < q - 1 →
        R.mul (u K (k + 1)) (finSum R q (fun j => R.mul (u K j) (U_q K (k + 1) j))) =
        R.neg (R.mul K.inv_sqrt_q (R.mul (inv_qm1 K) (pow R K.omega ((k + 1) * (k + 1))))) := by
      intro k hk
      have hk_lt : k + 1 < q := by
        have : k + 1 < (q - 1) + 1 := Nat.succ_lt_succ hk
        rwa [hq_eq] at this
      rw [finSum_eq_split_head R hq1]
      have hj0 : R.mul (u K 0) (U_q K (k + 1) 0) = R.zero := by
        dsimp [u]; rw [zero_mul]
      rw [hj0, R.h_zero_add]
      have h_sub_term : ∀ l : Nat,
          R.mul (u K (l + 1)) (U_q K (k + 1) (l + 1)) =
          R.mul (R.mul K.inv_sqrt_qm1 (R.mul K.inv_sqrt_q (pow R K.omega ((k + 1) * (k + 1)))))
                (pow R K.omega ((k + 1) * (l + 1))) := by
        intro l
        dsimp [u]
        rw [U_q_eval K (k + 1) (l + 1) hk_lt, pow_add,
            ← R.h_mul_assoc K.inv_sqrt_q, ← R.h_mul_assoc K.inv_sqrt_qm1]
      rw [finSum_congr R (fun l _ => h_sub_term l), ← finSum_mul_left, h_fluct k hk, mul_neg, mul_one]
      dsimp [u]
      rw [mul_neg]
      congr 1
      dsimp [inv_qm1]
      rw [← R.h_mul_assoc K.inv_sqrt_qm1 K.inv_sqrt_qm1,
          ← R.h_mul_assoc (R.mul K.inv_sqrt_qm1 K.inv_sqrt_qm1) K.inv_sqrt_q,
          R.h_mul_comm (R.mul K.inv_sqrt_qm1 K.inv_sqrt_qm1) K.inv_sqrt_q,
          R.h_mul_assoc K.inv_sqrt_q]
    rw [finSum_congr R h_inner_m, finSum_neg, ← finSum_mul_left, ← finSum_mul_left]
    have hGq_sub : sub R R.one (G_q K) =
        R.neg (finSum R (q - 1) (fun k => pow R K.omega ((k + 1) * (k + 1)))) := by
      dsimp [sub]
      rw [G_q_split K, neg_add_distrib, ← R.h_add_assoc, R.h_add_neg, R.h_zero_add]
    rw [hGq_sub, mul_neg, mul_neg]
  rw [hU00, h_second]
  have hq_split : nsmul R q R.one = R.add (nsmul R (q - 1) R.one) R.one :=
    nsmul_succ_split R hq1 R.one
  calc R.add K.inv_sqrt_q (R.mul K.inv_sqrt_q (R.mul (inv_qm1 K) (sub R R.one (G_q K))))
      = R.add (R.mul K.inv_sqrt_q (R.mul (inv_qm1 K) (nsmul R (q - 1) R.one)))
              (R.mul K.inv_sqrt_q (R.mul (inv_qm1 K) (sub R R.one (G_q K)))) := by
          rw [R.h_mul_comm (inv_qm1 K) (nsmul R (q - 1) R.one), qm1_mul_inv_qm1 K, mul_one]
    _ = R.mul K.inv_sqrt_q (R.mul (inv_qm1 K) (R.add (nsmul R (q - 1) R.one) (sub R R.one (G_q K)))) := by
          rw [← R.h_left_distrib, ← R.h_left_distrib]
    _ = R.mul K.inv_sqrt_q (R.mul (inv_qm1 K) (sub R (nsmul R q R.one) (G_q K))) := by
          congr 2
          dsimp [sub]
          rw [hq_split, R.h_add_assoc]

/-! ### Theorem 5: Universal Odd-q Gauss Magnitude `|G_q|^2 = q` & 2x2 Householder Compression -/

/-- Exact norm-squared of the quadratic Gauss sum `|G_q|^2 = q · 1` for EVERY odd dimension `q ≥ 3`
    (primes AND odd composites such as q = 9, 15, ...). -/
theorem gauss_sum_norm_sq_odd (hq_odd : q % 2 = 1) :
    R.mul (G_q K) (R.star (G_q K)) = nsmul R q R.one := by
  have hq_pos : q > 0 := Nat.lt_of_lt_of_le (by decide : 0 < 2) K.hq
  have hper : ∀ k : Nat, pow R K.omega ((k % q) * (k % q)) = pow R K.omega (k * k) := by
    intro k
    have hpow_lhs : pow R K.omega ((k % q) * (k % q)) = pow R K.omega (((k % q) * (k % q)) % q) :=
      (pow_mod R K.omega hq_pos K.h_omega_pow ((k % q) * (k % q))).symm
    have hpow_rhs : pow R K.omega (k * k) = pow R K.omega ((k * k) % q) :=
      (pow_mod R K.omega hq_pos K.h_omega_pow (k * k)).symm
    rw [hpow_lhs, hpow_rhs, Nat.mul_mod k k q]
  have hG_star : R.star (G_q K) = finSum R q (fun y => R.star (pow R K.omega (y * y))) :=
    finSum_star R q (fun y => pow R K.omega (y * y))
  rw [hG_star, finSum_mul_left]
  have h_shift_y : ∀ y : Nat,
      R.mul (G_q K) (R.star (pow R K.omega (y * y))) =
      finSum R q (fun d => R.mul (pow R K.omega (d * d)) (pow R K.omega (2 * d * y))) := by
    intro y
    have hG_shifted : G_q K = finSum R q (fun d => pow R K.omega ((d + y) * (d + y))) :=
      (finSum_shift_mod R q hq_pos (fun k => pow R K.omega (k * k)) hper y).symm
    rw [hG_shifted, finSum_mul_right]
    apply finSum_congr R
    intro d _
    have hexp : (d + y) * (d + y) = (d * d + 2 * d * y) + y * y := by
      calc (d + y) * (d + y)
          = (d * d + d * y) + (y * d + y * y) := by rw [Nat.add_mul, Nat.mul_add, Nat.mul_add]
        _ = d * d + (d * y + (y * d + y * y)) := Nat.add_assoc _ _ _
        _ = d * d + ((d * y + y * d) + y * y) := by rw [Nat.add_assoc (d * y) (y * d) (y * y)]
        _ = d * d + (2 * d * y + y * y) := by
              rw [Nat.mul_comm y d, ← Nat.two_mul (d * y), ← Nat.mul_assoc 2 d y]
        _ = (d * d + 2 * d * y) + y * y := (Nat.add_assoc _ _ _).symm
    rw [hexp, pow_add, pow_add, R.h_mul_assoc, omega_power_unit K (y * y), mul_one]
  rw [finSum_congr R (fun y _ => h_shift_y y), finSum_swap]
  have h_eval_d : ∀ d : Nat, d < q →
      finSum R q (fun y => R.mul (pow R K.omega (d * d)) (pow R K.omega (2 * d * y))) =
        if d = 0 then nsmul R q R.one else R.zero := by
    intro d hd
    rw [← finSum_mul_left]
    by_cases hd0 : d = 0
    · subst hd0
      rw [if_pos rfl]
      have h0 : finSum R q (fun y => pow R K.omega (2 * 0 * y)) = nsmul R q R.one := by
        have hc : finSum R q (fun y => pow R K.omega (2 * 0 * y)) = finSum R q (fun _ => R.one) :=
          finSum_congr (n := q) R (fun y _ => by rw [Nat.mul_zero, Nat.zero_mul]; rfl)
        rw [hc, finSum_const]
      rw [h0]
      change R.mul R.one (nsmul R q R.one) = nsmul R q R.one
      exact R.h_one_mul _
    · rw [if_neg hd0]
      let r := (2 * d) % q
      have hr_nz : r ≠ 0 := by
        intro hr0
        have hd_pos : 1 ≤ d := Nat.pos_of_ne_zero hd0
        have hlt2q : 2 * d < 2 * q := Nat.mul_lt_mul_of_pos_left hd (by decide : 0 < 2)
        have hdvd : q ∣ 2 * d := Nat.dvd_of_mod_eq_zero hr0
        rcases hdvd with ⟨k, hk⟩
        have hk_pos : k ≥ 1 := by
          cases k with
          | zero =>
              rw [Nat.mul_zero] at hk
              have h2d0 : 2 * d = 0 := hk
              have h2d_pos : 0 < 2 * d := Nat.mul_pos (by decide : 0 < 2) hd_pos
              rw [h2d0] at h2d_pos
              exact absurd h2d_pos (Nat.lt_irrefl 0)
          | succ m => exact Nat.succ_le_succ (Nat.zero_le m)
        have hk_lt2 : k < 2 := by
          rcases Nat.lt_or_ge k 2 with hlt | hge
          · exact hlt
          · have h1 : q * 2 ≤ q * k := Nat.mul_le_mul_left q hge
            rw [← hk, Nat.mul_comm q 2] at h1
            exact absurd h1 (Nat.not_le_of_gt hlt2q)
        have hk1 : k = 1 := Nat.le_antisymm (Nat.lt_succ_iff.mp hk_lt2) hk_pos
        subst hk1
        rw [Nat.mul_one] at hk
        have h2d_even : (2 * d) % 2 = 0 := Nat.mul_mod_right 2 d
        rw [hk] at h2d_even
        rw [h2d_even] at hq_odd
        cases hq_odd
      have hr1 : 1 ≤ r := Nat.pos_of_ne_zero hr_nz
      have hrq : r < q := Nat.mod_lt (2 * d) hq_pos
      have hpow_r : pow R (pow R K.omega r) q = R.one := by
        rw [← pow_mul, Nat.mul_comm r q, pow_mul, K.h_omega_pow, pow_one_base]
      have hsum_r : finSum R q (pow R (pow R K.omega r)) = R.zero :=
        root_sum_zero_of_cancel R (pow R K.omega r) hpow_r (K.h_omega_prim r hr1 hrq)
      have h_omega_2d : pow R K.omega r = pow R K.omega (2 * d) :=
        pow_mod R K.omega hq_pos K.h_omega_pow (2 * d)
      have hcongr : finSum R q (fun y => pow R K.omega (2 * d * y)) = finSum R q (pow R (pow R K.omega r)) := by
        apply finSum_congr R
        intro y _
        rw [pow_mul R K.omega (2 * d) y, ← h_omega_2d]
      rw [hcongr, hsum_r, mul_zero]
  rw [finSum_congr R h_eval_d]
  have hq1 : 1 ≤ q := Nat.le_trans (by decide : 1 ≤ 2) K.hq
  rw [finSum_eq_split_head R hq1]
  have h0 : (if (0 : Nat) = 0 then nsmul R q R.one else R.zero) = nsmul R q R.one := if_pos rfl
  have hrest : finSum R (q - 1) (fun k => if k + 1 = 0 then nsmul R q R.one else R.zero) = R.zero := by
    have hc : finSum R (q - 1) (fun k => if k + 1 = 0 then nsmul R q R.one else R.zero) =
        finSum R (q - 1) (fun _ => R.zero) :=
      finSum_congr (n := q - 1) R (fun k _ => if_neg (Nat.succ_ne_zero k))
    rw [hc, finSum_zero]
  rw [h0, hrest, add_zero]

/-- 2x2 matrix over `α` (indexed on `{0, 1}` as 4 explicit fields). -/
structure Mat2 (α : Type) where
  m00 : α
  m01 : α
  m10 : α
  m11 : α

def mat2Mul {α : Type} (R : CommStarRing α) (A B : Mat2 α) : Mat2 α where
  m00 := R.add (R.mul A.m00 B.m00) (R.mul A.m01 B.m10)
  m01 := R.add (R.mul A.m00 B.m01) (R.mul A.m01 B.m11)
  m10 := R.add (R.mul A.m10 B.m00) (R.mul A.m11 B.m10)
  m11 := R.add (R.mul A.m10 B.m01) (R.mul A.m11 B.m11)

def mat2Adj {α : Type} (R : CommStarRing α) (A : Mat2 α) : Mat2 α where
  m00 := R.star A.m00
  m01 := R.star A.m10
  m10 := R.star A.m01
  m11 := R.star A.m11

def mat2Det {α : Type} (R : CommStarRing α) (A : Mat2 α) : α :=
  sub R (R.mul A.m00 A.m11) (R.mul A.m01 A.m10)

def mat2Trace {α : Type} (R : CommStarRing α) (A : Mat2 α) : α :=
  R.add A.m00 A.m11

def householder2 : Mat2 α where
  m00 := K.inv_sqrt_q
  m01 := R.mul K.inv_sqrt_q (sqrt_qm1 K)
  m10 := R.mul K.inv_sqrt_q (sqrt_qm1 K)
  m11 := R.neg K.inv_sqrt_q

/-- Compressed 2x2 operator M_q = B^* W_q B = diag(1, γ_q) · R_q. -/
def compressed2x2 : Mat2 α :=
  mat2Mul R { m00 := R.one, m01 := R.zero, m10 := R.zero, m11 := gamma_q K } (householder2 K)

theorem compressed2x2_simp :
    compressed2x2 K =
      { m00 := K.inv_sqrt_q
      , m01 := R.mul K.inv_sqrt_q (sqrt_qm1 K)
      , m10 := R.mul (gamma_q K) (R.mul K.inv_sqrt_q (sqrt_qm1 K))
      , m11 := R.mul (gamma_q K) (R.neg K.inv_sqrt_q) } := by
  dsimp [compressed2x2, mat2Mul, householder2]
  simp only [R.h_one_mul, zero_mul, add_zero, R.h_zero_add]

theorem householder2_trace : mat2Trace R (householder2 K) = R.zero := by
  dsimp [mat2Trace, householder2]
  exact R.h_add_neg K.inv_sqrt_q

theorem householder2_unit_norm :
    R.add (R.mul K.inv_sqrt_q K.inv_sqrt_q)
      (R.mul (R.mul K.inv_sqrt_q (sqrt_qm1 K)) (R.mul K.inv_sqrt_q (sqrt_qm1 K))) = R.one := by
  have hq1 : 1 ≤ q := Nat.le_trans (by decide : 1 ≤ 2) K.hq
  have hq_sum : R.add (nsmul R (q - 1) R.one) R.one = nsmul R q R.one :=
    (nsmul_succ_split R hq1 R.one).symm
  have hmul : R.mul (R.mul K.inv_sqrt_q (sqrt_qm1 K)) (R.mul K.inv_sqrt_q (sqrt_qm1 K)) =
      R.mul (R.mul K.inv_sqrt_q K.inv_sqrt_q) (nsmul R (q - 1) R.one) := by
    rw [mul4_reorder, sqrt_qm1_sq]
  rw [hmul]
  calc R.add (R.mul K.inv_sqrt_q K.inv_sqrt_q)
             (R.mul (R.mul K.inv_sqrt_q K.inv_sqrt_q) (nsmul R (q - 1) R.one))
      = R.mul (R.mul K.inv_sqrt_q K.inv_sqrt_q) (R.add R.one (nsmul R (q - 1) R.one)) := by
          rw [R.h_left_distrib, mul_one]
    _ = R.mul (R.mul K.inv_sqrt_q K.inv_sqrt_q) (nsmul R q R.one) := by
          rw [R.h_add_comm R.one, hq_sum]
    _ = R.one := by rw [R.h_mul_comm, ← nsmul_mul, K.h_sq_inv]

theorem householder2_det : mat2Det R (householder2 K) = R.neg R.one := by
  dsimp [mat2Det, householder2, sub]
  rw [mul_neg, ← neg_add_distrib, householder2_unit_norm K]

theorem householder2_involutive :
    mat2Mul R (householder2 K) (householder2 K) =
      { m00 := R.one, m01 := R.zero, m10 := R.zero, m11 := R.one } := by
  dsimp [mat2Mul, householder2]
  have h00 := householder2_unit_norm K
  have h01 : R.add (R.mul K.inv_sqrt_q (R.mul K.inv_sqrt_q (sqrt_qm1 K)))
      (R.mul (R.mul K.inv_sqrt_q (sqrt_qm1 K)) (R.neg K.inv_sqrt_q)) = R.zero := by
    rw [mul_neg, R.h_mul_comm (R.mul K.inv_sqrt_q (sqrt_qm1 K)) K.inv_sqrt_q, R.h_add_neg]
  have h10 : R.add (R.mul (R.mul K.inv_sqrt_q (sqrt_qm1 K)) K.inv_sqrt_q)
      (R.mul (R.neg K.inv_sqrt_q) (R.mul K.inv_sqrt_q (sqrt_qm1 K))) = R.zero := by
    rw [neg_mul, R.h_mul_comm (R.mul K.inv_sqrt_q (sqrt_qm1 K)) K.inv_sqrt_q, R.h_add_neg]
  have h11 : R.add (R.mul (R.mul K.inv_sqrt_q (sqrt_qm1 K)) (R.mul K.inv_sqrt_q (sqrt_qm1 K)))
      (R.mul (R.neg K.inv_sqrt_q) (R.neg K.inv_sqrt_q)) = R.one := by
    rw [neg_mul, mul_neg, neg_neg, R.h_add_comm, h00]
  rw [h00, h01, h10, h11]

theorem compressed2x2_matches_operator :
    let M := compressed2x2 K
    (M.m00 = W_q K 0 0) ∧
    (M.m01 = finSum R q (fun j => R.mul (W_q K 0 j) (u K j))) ∧
    (M.m10 = finSum R q (fun i => R.mul (u K i) (W_q K i 0))) ∧
    (M.m11 = R.mul K.inv_sqrt_q (R.mul (inv_qm1 K) (sub R R.one (G_q K)))) ∧
    (mat2Trace R M = matTrace R q (W_q K)) := by
  have hq1 : 1 ≤ q := Nat.le_trans (by decide : 1 ≤ 2) K.hq
  have hq_eq : (q - 1) + 1 = q := Nat.sub_add_cancel hq1
  rw [compressed2x2_simp K]
  dsimp [mat2Trace]
  have hU0 : ∀ j : Nat, W_q K 0 j = K.inv_sqrt_q := by
    intro j
    rw [W_q_rank2_factorization]
    dsimp [e0, u, v0]
    rw [R.h_star_star, R.h_one_mul, zero_mul, add_zero,
        U_q_eval K 0 j (Nat.lt_of_lt_of_le (by decide : 0 < 2) K.hq)]
    simp [pow, mul_one]
  have hM00 : K.inv_sqrt_q = W_q K 0 0 := (hU0 0).symm
  have hM01 : R.mul K.inv_sqrt_q (sqrt_qm1 K) = finSum R q (fun j => R.mul (W_q K 0 j) (u K j)) := by
    rw [finSum_eq_split_head R hq1]
    have h0 : R.mul (W_q K 0 0) (u K 0) = R.zero := by dsimp [u]; rw [mul_zero]
    rw [h0, R.h_zero_add]
    have hrest := finSum_congr (n := q - 1) R (fun k _ => by
      change R.mul (W_q K 0 (k + 1)) (u K (k + 1)) = R.mul K.inv_sqrt_q K.inv_sqrt_qm1
      rw [hU0 (k + 1)]
      dsimp [u])
    rw [hrest, finSum_const, nsmul_mul]
    dsimp [sqrt_qm1]
    rw [nsmul_mul R K.inv_sqrt_qm1 (q - 1), ← R.h_mul_assoc K.inv_sqrt_q,
        R.h_mul_comm K.inv_sqrt_q (nsmul R (q - 1) R.one), R.h_mul_assoc]
  have hM10 : R.mul (gamma_q K) (R.mul K.inv_sqrt_q (sqrt_qm1 K)) =
      finSum R q (fun i => R.mul (u K i) (W_q K i 0)) := by
    have h_lhs : R.mul (gamma_q K) (R.mul K.inv_sqrt_q (sqrt_qm1 K)) =
        R.mul K.inv_sqrt_q (R.mul K.inv_sqrt_qm1 (sub R (G_q K) R.one)) := by
      dsimp [gamma_q, sqrt_qm1]
      rw [nsmul_mul R K.inv_sqrt_qm1 (q - 1),
          R.h_mul_comm K.inv_sqrt_q (R.mul (nsmul R (q - 1) R.one) K.inv_sqrt_qm1),
          ← R.h_mul_assoc (R.mul (inv_qm1 K) (sub R (G_q K) R.one)),
          mul4_reorder, R.h_mul_comm (inv_qm1 K) (nsmul R (q - 1) R.one), qm1_mul_inv_qm1 K,
          R.h_one_mul, R.h_mul_comm (R.mul (sub R (G_q K) R.one) K.inv_sqrt_qm1) K.inv_sqrt_q,
          R.h_mul_comm (sub R (G_q K) R.one) K.inv_sqrt_qm1]
    rw [h_lhs]
    have hW_i0 : ∀ k : Nat, k < q - 1 →
        W_q K (k + 1) 0 = R.mul K.inv_sqrt_q (R.mul (inv_qm1 K) (sub R (G_q K) R.one)) := by
      intro k _hk
      rw [W_q_rank2_factorization]
      dsimp [e0, v1]
      rw [zero_mul, R.h_zero_add, R.h_star_star]
      rw [finSum_eq_split_head R hq1]
      have h0 : R.mul (u K 0) (U_q K 0 0) = R.zero := by dsimp [u]; rw [zero_mul]
      rw [h0, R.h_zero_add]
      have h_inner := finSum_congr R (fun m hm => by
        have hm_lt : m + 1 < q := by
          have : m + 1 < (q - 1) + 1 := Nat.succ_lt_succ hm
          rwa [hq_eq] at this
        change R.mul (u K (m + 1)) (U_q K (m + 1) 0) =
          R.mul (R.mul K.inv_sqrt_qm1 K.inv_sqrt_q) (pow R K.omega ((m + 1) * (m + 1)))
        dsimp [u]
        rw [U_q_eval K (m + 1) 0 hm_lt]
        simp [R.h_mul_assoc])
      rw [h_inner, ← finSum_mul_left]
      have hG_tail : finSum R (q - 1) (fun m => pow R K.omega ((m + 1) * (m + 1))) = sub R (G_q K) R.one := by
        dsimp [sub]
        rw [G_q_split K, R.h_add_comm R.one, R.h_add_assoc, R.h_add_neg, add_zero]
      rw [hG_tail]
      dsimp [u, inv_qm1]
      rw [← R.h_mul_assoc K.inv_sqrt_qm1 (R.mul K.inv_sqrt_qm1 K.inv_sqrt_q),
          ← R.h_mul_assoc K.inv_sqrt_qm1 K.inv_sqrt_qm1 K.inv_sqrt_q,
          R.h_mul_comm (R.mul K.inv_sqrt_qm1 K.inv_sqrt_qm1) K.inv_sqrt_q,
          R.h_mul_assoc K.inv_sqrt_q (R.mul K.inv_sqrt_qm1 K.inv_sqrt_qm1)]
    rw [finSum_eq_split_head R hq1]
    have h0 : R.mul (u K 0) (W_q K 0 0) = R.zero := by dsimp [u]; rw [zero_mul]
    rw [h0, R.h_zero_add]
    have hrest := finSum_congr R (fun k hk => by
      change R.mul (u K (k + 1)) (W_q K (k + 1) 0) =
        R.mul K.inv_sqrt_qm1 (R.mul K.inv_sqrt_q (R.mul (inv_qm1 K) (sub R (G_q K) R.one)))
      rw [hW_i0 k hk]
      dsimp [u])
    rw [hrest, finSum_const, nsmul_mul]
    rw [← R.h_mul_assoc (nsmul R (q - 1) R.one) K.inv_sqrt_qm1,
        R.h_mul_comm (R.mul (nsmul R (q - 1) R.one) K.inv_sqrt_qm1)
          (R.mul K.inv_sqrt_q (R.mul (inv_qm1 K) (sub R (G_q K) R.one))),
        R.h_mul_assoc K.inv_sqrt_q,
        mul4_reorder R (inv_qm1 K) (sub R (G_q K) R.one) (nsmul R (q - 1) R.one) K.inv_sqrt_qm1,
        R.h_mul_comm (inv_qm1 K) (nsmul R (q - 1) R.one), qm1_mul_inv_qm1 K,
        R.h_one_mul, R.h_mul_comm (sub R (G_q K) R.one) K.inv_sqrt_qm1]
  have hM11 : R.mul (gamma_q K) (R.neg K.inv_sqrt_q) =
      R.mul K.inv_sqrt_q (R.mul (inv_qm1 K) (sub R R.one (G_q K))) := by
    dsimp [gamma_q, sub]
    rw [mul_neg, R.h_mul_comm (R.mul (inv_qm1 K) _) K.inv_sqrt_q,
        ← mul_neg R K.inv_sqrt_q, ← mul_neg R (inv_qm1 K),
        neg_add_distrib, neg_neg, R.h_add_comm]
  have hTr : R.add K.inv_sqrt_q (R.mul (gamma_q K) (R.neg K.inv_sqrt_q)) = matTrace R q (W_q K) := by
    rw [hM11, trace_gauss_identity K]
    have hq_split : nsmul R q R.one = R.add (nsmul R (q - 1) R.one) R.one :=
      nsmul_succ_split R hq1 R.one
    calc R.add K.inv_sqrt_q (R.mul K.inv_sqrt_q (R.mul (inv_qm1 K) (sub R R.one (G_q K))))
        = R.add (R.mul K.inv_sqrt_q (R.mul (inv_qm1 K) (nsmul R (q - 1) R.one)))
                (R.mul K.inv_sqrt_q (R.mul (inv_qm1 K) (sub R R.one (G_q K)))) := by
            rw [R.h_mul_comm (inv_qm1 K) (nsmul R (q - 1) R.one), qm1_mul_inv_qm1 K, mul_one]
      _ = R.mul K.inv_sqrt_q (R.mul (inv_qm1 K) (R.add (nsmul R (q - 1) R.one) (sub R R.one (G_q K)))) := by
            rw [← R.h_left_distrib, ← R.h_left_distrib]
      _ = R.mul K.inv_sqrt_q (R.mul (inv_qm1 K) (sub R (nsmul R q R.one) (G_q K))) := by
            congr 2; dsimp [sub]; rw [hq_split, R.h_add_assoc]
  exact ⟨hM00, hM01, hM10, hM11, hTr⟩

/-- Singular-value leakage identity for ALL q ≥ 2: `M_q M_q^* = diag(1, |γ_q|^2)`
    (first row is isometric inside V_2; second row retains norm-squared `|γ_q|^2`). -/
theorem compressed2x2_gram :
    mat2Mul R (compressed2x2 K) (mat2Adj R (compressed2x2 K)) =
      { m00 := R.one, m01 := R.zero, m10 := R.zero, m11 := R.mul (gamma_q K) (R.star (gamma_q K)) } := by
  have h00_R := householder2_unit_norm K
  rw [compressed2x2_simp K]
  dsimp [mat2Mul, mat2Adj]
  simp only [R.h_star_mul, star_neg, K.h_sq_star, sqrt_qm1_star K]
  rw [R.h_mul_comm (sqrt_qm1 K) K.inv_sqrt_q]
  rw [R.h_mul_comm (R.mul K.inv_sqrt_q (sqrt_qm1 K)) (R.star (gamma_q K)),
      R.h_mul_comm (R.neg K.inv_sqrt_q) (R.star (gamma_q K))]
  have e01 : R.add (R.mul K.inv_sqrt_q (R.mul (R.star (gamma_q K)) (R.mul K.inv_sqrt_q (sqrt_qm1 K))))
      (R.mul (R.mul K.inv_sqrt_q (sqrt_qm1 K)) (R.mul (R.star (gamma_q K)) (R.neg K.inv_sqrt_q))) = R.zero := by
    rw [← R.h_mul_assoc K.inv_sqrt_q, R.h_mul_comm K.inv_sqrt_q (R.star (gamma_q K)), R.h_mul_assoc (R.star (gamma_q K)),
        ← R.h_mul_assoc (R.mul K.inv_sqrt_q (sqrt_qm1 K)), R.h_mul_comm (R.mul K.inv_sqrt_q (sqrt_qm1 K)) (R.star (gamma_q K)),
        R.h_mul_assoc (R.star (gamma_q K)), ← R.h_left_distrib,
        mul_neg, R.h_mul_comm (R.mul K.inv_sqrt_q (sqrt_qm1 K)) K.inv_sqrt_q, R.h_add_neg, mul_zero]
  have e10 : R.add (R.mul (R.mul (gamma_q K) (R.mul K.inv_sqrt_q (sqrt_qm1 K))) K.inv_sqrt_q)
      (R.mul (R.mul (gamma_q K) (R.neg K.inv_sqrt_q)) (R.mul K.inv_sqrt_q (sqrt_qm1 K))) = R.zero := by
    rw [R.h_mul_assoc (gamma_q K), R.h_mul_assoc (gamma_q K), ← R.h_left_distrib,
        neg_mul, R.h_mul_comm (R.mul K.inv_sqrt_q (sqrt_qm1 K)) K.inv_sqrt_q, R.h_add_neg, mul_zero]
  have e11 : R.add
      (R.mul (R.mul (gamma_q K) (R.mul K.inv_sqrt_q (sqrt_qm1 K)))
             (R.mul (R.star (gamma_q K)) (R.mul K.inv_sqrt_q (sqrt_qm1 K))))
      (R.mul (R.mul (gamma_q K) (R.neg K.inv_sqrt_q))
             (R.mul (R.star (gamma_q K)) (R.neg K.inv_sqrt_q))) =
      R.mul (gamma_q K) (R.star (gamma_q K)) := by
    rw [mul4_reorder R (gamma_q K) (R.mul K.inv_sqrt_q (sqrt_qm1 K)) (R.star (gamma_q K)) (R.mul K.inv_sqrt_q (sqrt_qm1 K)),
        mul4_reorder R (gamma_q K) (R.neg K.inv_sqrt_q) (R.star (gamma_q K)) (R.neg K.inv_sqrt_q),
        ← R.h_left_distrib, neg_mul, mul_neg, neg_neg, R.h_add_comm, h00_R, mul_one]
  rw [h00_R, e01, e10, e11]

/-- Universal compressed determinant formula `det(M_q) = (1 - G_q) / (q - 1) = -γ_q` for ALL `q ≥ 2`. -/
theorem compressed2x2_det :
    mat2Det R (compressed2x2 K) = R.mul (inv_qm1 K) (sub R R.one (G_q K)) := by
  have h00_R := householder2_unit_norm K
  rw [compressed2x2_simp K]
  dsimp [mat2Det]
  have h_prod1 : R.mul K.inv_sqrt_q (R.mul (gamma_q K) (R.neg K.inv_sqrt_q)) =
      R.neg (R.mul (gamma_q K) (R.mul K.inv_sqrt_q K.inv_sqrt_q)) := by
    rw [mul_neg, mul_neg, R.h_mul_comm K.inv_sqrt_q, R.h_mul_assoc (gamma_q K)]
  have h_prod2 : R.mul (R.mul K.inv_sqrt_q (sqrt_qm1 K)) (R.mul (gamma_q K) (R.mul K.inv_sqrt_q (sqrt_qm1 K))) =
      R.mul (gamma_q K) (R.mul (R.mul K.inv_sqrt_q (sqrt_qm1 K)) (R.mul K.inv_sqrt_q (sqrt_qm1 K))) := by
    rw [R.h_mul_comm (gamma_q K) (R.mul K.inv_sqrt_q (sqrt_qm1 K)), ← R.h_mul_assoc,
        R.h_mul_comm _ (gamma_q K)]
  rw [h_prod1, h_prod2]
  dsimp [sub]
  rw [← neg_add_distrib, ← R.h_left_distrib, h00_R, mul_one]
  dsimp [gamma_q, sub]
  rw [← mul_neg, neg_add_distrib, neg_neg, R.h_add_comm]

/-- For ALL odd dimensions `q ≥ 3`, `|Tr(W_q)|^2 = |det_2(W_q)|^2` universally! -/
theorem trace_norm_sq_eq_det_norm_sq_odd (hq_odd : q % 2 = 1) :
    R.mul (matTrace R q (W_q K)) (R.star (matTrace R q (W_q K))) =
      R.mul (mat2Det R (compressed2x2 K)) (R.star (mat2Det R (compressed2x2 K))) := by
  have hG2 := gauss_sum_norm_sq_odd K hq_odd
  rw [trace_gauss_identity K, compressed2x2_det K]
  have h_inv_qm1_star : R.star (inv_qm1 K) = inv_qm1 K := by
    dsimp [inv_qm1]; rw [R.h_star_mul, K.h_sqm1_star]
  rw [R.h_star_mul, K.h_sq_star, R.h_star_mul, h_inv_qm1_star, star_sub, star_nsmul_one,
      R.h_star_mul, h_inv_qm1_star, star_sub, star_one]
  rw [R.h_mul_comm (R.mul (sub R (nsmul R q R.one) (R.star (G_q K))) (inv_qm1 K)) K.inv_sqrt_q,
      R.h_mul_comm (sub R (nsmul R q R.one) (R.star (G_q K))) (inv_qm1 K),
      R.h_mul_comm (sub R R.one (R.star (G_q K))) (inv_qm1 K)]
  have h_re_L : R.mul (R.mul K.inv_sqrt_q (R.mul (inv_qm1 K) (sub R (nsmul R q R.one) (G_q K))))
      (R.mul K.inv_sqrt_q (R.mul (inv_qm1 K) (sub R (nsmul R q R.one) (R.star (G_q K))))) =
      R.mul (R.mul (inv_qm1 K) (inv_qm1 K))
        (R.mul (inv_q K) (R.mul (sub R (nsmul R q R.one) (G_q K)) (sub R (nsmul R q R.one) (R.star (G_q K))))) := by
    dsimp [inv_q]
    rw [mul4_reorder R K.inv_sqrt_q _ K.inv_sqrt_q _,
        mul4_reorder R (inv_qm1 K) _ (inv_qm1 K) _,
        ← R.h_mul_assoc (R.mul K.inv_sqrt_q K.inv_sqrt_q),
        R.h_mul_comm (R.mul K.inv_sqrt_q K.inv_sqrt_q),
        R.h_mul_assoc (R.mul (inv_qm1 K) (inv_qm1 K))]
  have h_re_R : R.mul (R.mul (inv_qm1 K) (sub R R.one (G_q K)))
      (R.mul (inv_qm1 K) (sub R R.one (R.star (G_q K)))) =
      R.mul (R.mul (inv_qm1 K) (inv_qm1 K))
        (R.mul (sub R R.one (G_q K)) (sub R R.one (R.star (G_q K)))) :=
    mul4_reorder R (inv_qm1 K) _ (inv_qm1 K) _
  rw [h_re_L, h_re_R]
  congr 1
  let Q := nsmul R q R.one
  let G := G_q K
  let Gs := R.star G
  have hQ_lhs : R.mul (sub R Q G) (sub R Q Gs) =
      R.add (R.add (R.mul Q Q) (R.neg (R.mul Q Gs)))
            (R.add (R.neg (R.mul G Q)) Q) := by
    rw [right_distrib_sub, left_distrib_sub, left_distrib_sub]
    dsimp [sub]
    rw [neg_add_distrib, neg_neg, hG2]
  have hQ_rhs : R.mul Q (sub R (sub R (R.add Q R.one) G) Gs) =
      R.add (R.add (R.mul Q Q) (R.neg (R.mul Q Gs)))
            (R.add (R.neg (R.mul G Q)) Q) := by
    dsimp [sub]
    rw [R.h_left_distrib, R.h_left_distrib, R.h_left_distrib, mul_one, mul_neg, mul_neg]
    rw [R.h_mul_comm Q G]
    rw [R.h_add_assoc (R.mul Q Q) Q, R.h_add_comm Q (R.neg (R.mul G Q)),
        R.h_add_assoc (R.mul Q Q) (R.add (R.neg (R.mul G Q)) Q),
        R.h_add_comm (R.add (R.neg (R.mul G Q)) Q) (R.neg (R.mul Q Gs)),
        ← R.h_add_assoc]
  have hFactor : R.mul (sub R Q G) (sub R Q Gs) =
      R.mul Q (sub R (sub R (R.add Q R.one) G) Gs) := hQ_lhs.trans hQ_rhs.symm
  rw [hFactor, ← R.h_mul_assoc (inv_q K) Q, R.h_mul_comm (inv_q K) Q, q_mul_inv_q K, R.h_one_mul]
  rw [right_distrib_sub, left_distrib_sub, left_distrib_sub]
  dsimp [sub]
  rw [R.h_one_mul, R.h_one_mul (R.star (G_q K)), mul_one, neg_add_distrib, neg_neg, hG2]
  rw [R.h_add_comm Q R.one,
      R.h_add_assoc R.one Q (R.neg G),
      R.h_add_assoc R.one (R.add Q (R.neg G)) (R.neg Gs),
      R.h_add_comm (R.add Q (R.neg G)) (R.neg Gs),
      ← R.h_add_assoc R.one (R.neg Gs) (R.add Q (R.neg G)),
      R.h_add_comm Q (R.neg G)]

end Theorems

/-! ## 4. Via Negativa: Composite Counterexample Where Non-Primitive Root Breaks Unitarity -/

def intStarRing : CommStarRing Int where
  zero := 0
  one := 1
  add := (· + ·)
  neg := (- ·)
  mul := (· * ·)
  star := id
  h_add_assoc := Int.add_assoc
  h_add_comm := Int.add_comm
  h_zero_add := Int.zero_add
  h_add_neg := Int.add_right_neg
  h_mul_assoc := Int.mul_assoc
  h_mul_comm := Int.mul_comm
  h_one_mul := Int.one_mul
  h_left_distrib := Int.mul_add
  h_star_star := fun _ => rfl
  h_star_add := fun _ _ => rfl
  h_star_mul := fun a b => Int.mul_comm a b

/-- **Via Negativa (Falsifier at composite q = 4):**
    Taking `ω = -1` over `ℤ` satisfies `ω^4 = 1`, `ω^* ω = 1`, AND `1 + ω + ω^2 + ω^3 = 0`,
    YET `1 - ω^2 = 0` violates `h_omega_prim` at `d = 2`, causing row 0 and row 2 of the
    unnormalized DFT to have inner product `4 ≠ 0`. -/
theorem nonprimitive_root_breaks_unitarity_q4 :
    (pow intStarRing (-1 : Int) 4 = (1 : Int)) ∧
    (intStarRing.mul (intStarRing.star (-1 : Int)) (-1 : Int) = (1 : Int)) ∧
    (finSum intStarRing 4 (pow intStarRing (-1 : Int)) = (0 : Int)) ∧
    (sub intStarRing intStarRing.one (pow intStarRing (-1 : Int) 2) = (0 : Int)) ∧
    (finSum intStarRing 4 (fun k =>
      intStarRing.mul (pow intStarRing (-1 : Int) (0 * k))
        (intStarRing.star (pow intStarRing (-1 : Int) (2 * k)))) = (4 : Int)) := by
  decide

end Kernel7

end Zeta23.Weil.Kernel7Universal

open Zeta23.Weil.Kernel7Universal.Kernel7 in
#print axioms dot_e0_e0
open Zeta23.Weil.Kernel7Universal.Kernel7 in
#print axioms dot_u_u
open Zeta23.Weil.Kernel7Universal.Kernel7 in
#print axioms P_q_selfadjoint
open Zeta23.Weil.Kernel7Universal.Kernel7 in
#print axioms P_q_idempotent
open Zeta23.Weil.Kernel7Universal.Kernel7 in
#print axioms P_q_trace
open Zeta23.Weil.Kernel7Universal.Kernel7 in
#print axioms F_q_unitary
open Zeta23.Weil.Kernel7Universal.Kernel7 in
#print axioms D_q_unitary
open Zeta23.Weil.Kernel7Universal.Kernel7 in
#print axioms U_q_unitary
open Zeta23.Weil.Kernel7Universal.Kernel7 in
#print axioms W_q_rank2_factorization
open Zeta23.Weil.Kernel7Universal.Kernel7 in
#print axioms kernel7_gram_v0_v0
open Zeta23.Weil.Kernel7Universal.Kernel7 in
#print axioms kernel7_gram_v0_v1
open Zeta23.Weil.Kernel7Universal.Kernel7 in
#print axioms kernel7_gram_v1_v0
open Zeta23.Weil.Kernel7Universal.Kernel7 in
#print axioms kernel7_gram_v1_v1
open Zeta23.Weil.Kernel7Universal.Kernel7 in
#print axioms W_q_gram_eq_P_q
open Zeta23.Weil.Kernel7Universal.Kernel7 in
#print axioms fluctuation_annihilation
open Zeta23.Weil.Kernel7Universal.Kernel7 in
#print axioms trace_gauss_identity
open Zeta23.Weil.Kernel7Universal.Kernel7 in
#print axioms gauss_sum_norm_sq_odd
open Zeta23.Weil.Kernel7Universal.Kernel7 in
#print axioms householder2_trace
open Zeta23.Weil.Kernel7Universal.Kernel7 in
#print axioms householder2_det
open Zeta23.Weil.Kernel7Universal.Kernel7 in
#print axioms householder2_involutive
open Zeta23.Weil.Kernel7Universal.Kernel7 in
#print axioms compressed2x2_matches_operator
open Zeta23.Weil.Kernel7Universal.Kernel7 in
#print axioms compressed2x2_gram
open Zeta23.Weil.Kernel7Universal.Kernel7 in
#print axioms compressed2x2_det
open Zeta23.Weil.Kernel7Universal.Kernel7 in
#print axioms trace_norm_sq_eq_det_norm_sq_odd
open Zeta23.Weil.Kernel7Universal.Kernel7 in
#print axioms nonprimitive_root_breaks_unitarity_q4

def main : IO Unit := IO.println "OK"

