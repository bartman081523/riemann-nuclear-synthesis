/-!
Elementary p-adic valuation bridge for the ABC/Witt experiment.

For positive integers divisible by p, the magnitude of the signed
p-derivation (n - n^p) / p loses exactly one power of p.
The statements use only divisibility of natural numbers. In fact they
hold for every integer base p >= 2; at prime p this is the usual
p-adic valuation. No global ABC or rational Witt-vector theorem is claimed.
-/

namespace Zeta23.Weil.WittValuationVerified

def ExactPower (p n k : Nat) : Prop :=
  p ^ k ∣ n ∧ ¬ p ^ (k + 1) ∣ n

def deltaMagnitude (p n : Nat) : Nat :=
  (n ^ p - n) / p

theorem exactPower_iff_factor {p n k : Nat} (hp : 0 < p) :
    ExactPower p n k ↔ ∃ u : Nat, n = p ^ k * u ∧ ¬ p ∣ u := by
  constructor
  · intro h
    obtain ⟨u, hu⟩ := h.1
    refine ⟨u, hu, ?_⟩
    intro hpu
    obtain ⟨v, hv⟩ := hpu
    apply h.2
    refine ⟨v, ?_⟩
    rw [hu, hv, Nat.pow_succ, Nat.mul_assoc]
  · rintro ⟨u, hu, hnot⟩
    refine ⟨⟨u, hu⟩, ?_⟩
    intro h
    apply hnot
    rw [hu, Nat.pow_succ] at h
    exact Nat.dvd_of_mul_dvd_mul_left (Nat.pow_pos hp) h

theorem exactPower_nonzero {p n k : Nat} (h : ExactPower p n k) :
    0 < n := by
  cases n with
  | zero => exact False.elim (h.2 (Nat.dvd_zero _))
  | succ n => omega

theorem divisor_dvd_positive_power {p n m : Nat} (h : p ∣ n)
    (hm : 0 < m) : p ∣ n ^ m := by
  cases m with
  | zero => omega
  | succ k =>
    rw [Nat.pow_succ]
    exact Nat.dvd_trans h (Nat.dvd_mul_left n (n ^ k))

theorem nondivisible_factor_after_sub_one {p u x : Nat} (hx : 0 < x)
    (hpx : p ∣ x) (hpu : ¬ p ∣ u) : ¬ p ∣ u * (x - 1) := by
  intro hbad
  have hdiv : p ∣ u * x := Nat.dvd_trans hpx (Nat.dvd_mul_left x u)
  have heq : u * (x - 1) + u = u * x := by
    calc
      u * (x - 1) + u = u * ((x - 1) + 1) := by
        rw [Nat.mul_add, Nat.mul_one]
      _ = u * x := by rw [Nat.sub_add_cancel (by omega)]
  have hs := Nat.dvd_sub hdiv hbad
  have hdiff : u * x - u * (x - 1) = u := by omega
  exact hpu (hdiff ▸ hs)

theorem deltaMagnitude_factor {p n k u : Nat} (hp : 2 ≤ p)
    (hn : n = p ^ (k + 1) * u) :
    deltaMagnitude p n = p ^ k * (u * (n ^ (p - 1) - 1)) := by
  have hpow : n ^ p = n * n ^ (p - 1) := by
    calc
      n ^ p = n ^ ((p - 1) + 1) := by congr 1 <;> omega
      _ = n * n ^ (p - 1) := Nat.pow_succ'
  have hdiff : n ^ p - n = n * (n ^ (p - 1) - 1) := by
    calc
      n ^ p - n = n * n ^ (p - 1) - n * 1 := by rw [hpow, Nat.mul_one]
      _ = n * (n ^ (p - 1) - 1) := (Nat.mul_sub _ _ _).symm
  have hn' : n = p * (p ^ k * u) := by
    rw [hn, Nat.pow_succ', Nat.mul_assoc]
  have hm : n * (n ^ (p - 1) - 1) =
      p * (p ^ k * (u * (n ^ (p - 1) - 1))) := by
    calc
      n * (n ^ (p - 1) - 1) =
          (p * (p ^ k * u)) * (n ^ (p - 1) - 1) :=
        congrArg (fun x => x * (n ^ (p - 1) - 1)) hn'
      _ = _ := by rw [Nat.mul_assoc, Nat.mul_assoc]
  unfold deltaMagnitude
  rw [hdiff, hm, Nat.mul_div_cancel_left _ (by omega)]

theorem deltaMagnitude_exactPower_drop {p n k : Nat} (hp : 2 ≤ p)
    (h : ExactPower p n (k + 1)) : ExactPower p (deltaMagnitude p n) k := by
  have hp0 : 0 < p := by omega
  have hn0 := exactPower_nonzero h
  obtain ⟨u, hn, hpu⟩ := (exactPower_iff_factor hp0).mp h
  have hpn : p ∣ n := by
    refine ⟨p ^ k * u, ?_⟩
    rw [hn, Nat.pow_succ', Nat.mul_assoc]
  have hdiv := divisor_dvd_positive_power hpn (m := p - 1) (by omega)
  have hx : 0 < n ^ (p - 1) := Nat.pow_pos hn0
  exact (exactPower_iff_factor hp0).mpr
    ⟨u * (n ^ (p - 1) - 1), deltaMagnitude_factor hp hn,
      nondivisible_factor_after_sub_one hx hdiv hpu⟩

def signedDelta (p n : Nat) : Int :=
  ((n : Int) - (n : Int) ^ p) / (p : Int)

theorem deltaMagnitude_mul_eq_sub {p n : Nat} (hp : 2 ≤ p) (hpn : p ∣ n) :
    p * deltaMagnitude p n = n ^ p - n := by
  unfold deltaMagnitude
  exact Nat.mul_div_cancel' (Nat.dvd_sub (divisor_dvd_positive_power hpn (by omega)) hpn)

theorem signedDelta_eq_neg_magnitude {p n : Nat} (hp : 2 ≤ p) (hn : 0 < n)
    (hpn : p ∣ n) :
    signedDelta p n = -(deltaMagnitude p n : Int) := by
  have hnle : n ≤ n ^ p := by
    have hexp : p = (p - 1) + 1 := by omega
    calc
      n ≤ n * n ^ (p - 1) := Nat.le_mul_of_pos_right _ (Nat.pow_pos hn)
      _ = n ^ ((p - 1) + 1) := Nat.pow_succ'.symm
      _ = n ^ p := congrArg (fun k => n ^ k) hexp.symm
  have hc := congrArg Int.ofNat (deltaMagnitude_mul_eq_sub hp hpn)
  change ((p * deltaMagnitude p n : Nat) : Int) = ((n ^ p - n : Nat) : Int) at hc
  rw [Int.natCast_mul, Int.ofNat_sub hnle, Int.natCast_pow] at hc
  unfold signedDelta
  apply Int.ediv_eq_of_eq_mul_right (by omega)
  calc
    (n : Int) - (n : Int) ^ p = -((n : Int) ^ p - (n : Int)) := (Int.neg_sub _ _).symm
    _ = -((p : Int) * (deltaMagnitude p n : Int)) := congrArg Neg.neg hc.symm
    _ = (p : Int) * -(deltaMagnitude p n : Int) := (Int.mul_neg _ _).symm

theorem signedDelta_exactPower_drop {p n k : Nat} (hp : 2 ≤ p)
    (h : ExactPower p n (k + 1)) :
    ExactPower p (signedDelta p n).natAbs k := by
  have hn := exactPower_nonzero h
  have hpn : p ∣ n := by
    apply Nat.dvd_trans _ h.1
    rw [Nat.pow_succ']
    exact Nat.dvd_mul_right _ _
  rw [signedDelta_eq_neg_magnitude hp hn hpn, Int.natAbs_neg]
  simpa using deltaMagnitude_exactPower_drop hp h

def iterDelta (p : Nat) : Nat → Nat → Nat
  | 0, n => n
  | j + 1, n => iterDelta p j (deltaMagnitude p n)

theorem iterDelta_exactPower {p j k n : Nat} (hp : 2 ≤ p)
    (h : ExactPower p n (j + k)) : ExactPower p (iterDelta p j n) k := by
  induction j generalizing n with
  | zero => simpa [iterDelta] using h
  | succ j ih =>
    have h' : ExactPower p n ((j + k) + 1) := by
      simpa [Nat.succ_add] using h
    have hd := deltaMagnitude_exactPower_drop hp h'
    exact ih hd

theorem exactPower_of_power {p k : Nat} (hp : 2 ≤ p) :
    ExactPower p (p ^ k) k := by
  apply (exactPower_iff_factor (by omega : 0 < p)).mpr
  refine ⟨1, (Nat.mul_one _).symm, ?_⟩
  intro h
  have := Nat.le_of_dvd (by decide : 0 < 1) h
  omega

theorem power_dvd_power_of_le (p : Nat) {k m : Nat} (h : k ≤ m) :
    p ^ k ∣ p ^ m := by
  refine ⟨p ^ (m - k), ?_⟩
  rw [← Nat.pow_add]
  congr 1 <;> omega

theorem power_dvd_residue_iff (p n : Nat) {k m : Nat} (h : k ≤ m) :
    p ^ k ∣ n % (p ^ m) ↔ p ^ k ∣ n := by
  have hd : p ^ k ∣ p ^ m * (n / (p ^ m)) :=
    Nat.dvd_trans (power_dvd_power_of_le p h) (Nat.dvd_mul_right _ _)
  calc
    p ^ k ∣ n % (p ^ m) ↔ p ^ k ∣ n % (p ^ m) + p ^ m * (n / (p ^ m)) :=
      Nat.dvd_add_iff_left hd
    _ ↔ p ^ k ∣ n := by rw [Nat.mod_add_div]

theorem residue_preserves_exactPower {p n k m : Nat} (hkm : k < m)
    (h : ExactPower p n k) : ExactPower p (n % (p ^ m)) k := by
  refine ⟨(power_dvd_residue_iff p n (Nat.le_of_lt hkm)).mpr h.1, ?_⟩
  intro hb
  exact h.2 ((power_dvd_residue_iff p n (by omega)).mp hb)

theorem no_fixed_residue_valuation {p m : Nat} (hp : 2 ≤ p)
    (f : Nat → Nat) :
    ¬ (∀ n k : Nat, ExactPower p n k → f (n % p ^ m) = k) := by
  intro h
  have h0 := h (p ^ m) m (exactPower_of_power hp)
  have h1 := h (p ^ (m + 1)) (m + 1) (exactPower_of_power hp)
  have hmod : p ^ (m + 1) % p ^ m = 0 := by
    apply Nat.mod_eq_zero_of_dvd
    rw [Nat.pow_succ]
    exact Nat.dvd_mul_right _ _
  rw [Nat.mod_self] at h0
  rw [hmod] at h1
  omega

#print axioms exactPower_iff_factor
#print axioms exactPower_nonzero
#print axioms divisor_dvd_positive_power
#print axioms nondivisible_factor_after_sub_one
#print axioms deltaMagnitude_factor
#print axioms deltaMagnitude_exactPower_drop
#print axioms deltaMagnitude_mul_eq_sub
#print axioms signedDelta_eq_neg_magnitude
#print axioms signedDelta_exactPower_drop
#print axioms iterDelta_exactPower
#print axioms exactPower_of_power
#print axioms power_dvd_power_of_le
#print axioms power_dvd_residue_iff
#print axioms residue_preserves_exactPower
#print axioms no_fixed_residue_valuation

end Zeta23.Weil.WittValuationVerified
