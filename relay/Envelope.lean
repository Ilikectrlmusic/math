import Mathlib.Data.Real.Basic
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.LinearCombination
import Mathlib.Tactic.Ring

/-!
Scalar conditional-interval estimates from the three-axis construction.
P = a/b is the common conditional gain ratio.  The polynomial formulation
avoids division, including at the pilot value u=0 and at the endpoint L=5.
-/
namespace Envelope
variable {q P a b u α w R s : ℝ}

def major (q P u : ℝ) := 2*P + (P*(1+q)-2*q)*u

theorem interval (hq : 0 < q) (qa : q ≤ a) (ab : a ≤ b) (hb : b ≤ 1)
    (ratio : P*b = a) (hu : 0 ≤ u) (low : b*u-1 ≤ α) (high : α ≤ a*u+1)
    (center : w = 2*α-(1+q)*u) :
    q ≤ P ∧ P ≤ 1 ∧ P*|w| ≤ major q P u := by
  have pb : 0 < b := by linarith
  have pp : 0 < P := pos_of_mul_pos_left (by rw [ratio]; linarith : 0 < P*b) pb.le
  have ap : a ≤ P := by linarith [mul_le_mul_of_nonneg_left hb pp.le]
  have qp := qa.trans ap
  have p1 : P ≤ 1 := by nlinarith
  refine ⟨qp, p1, ?_⟩
  rw [← abs_of_pos pp, ← abs_mul, abs_of_pos pp, abs_le]
  change -major q P u ≤ P*w ∧ P*w ≤ major q P u
  unfold major
  constructor
  · have h : 2*b*u-2-(1+q)*u ≤ w := by linarith
    have r : q ≤ P*b := by linarith
    linarith only [mul_le_mul_of_nonneg_left h pp.le, mul_le_mul_of_nonneg_right r hu]
  · have h : w ≤ 2*P*u+2-(1+q)*u := by linarith [mul_le_mul_of_nonneg_right ap hu]
    have t := mul_nonneg (sub_nonneg.mpr p1) (sub_nonneg.mpr qp)
    linarith only [mul_le_mul_of_nonneg_left h pp.le, mul_nonneg t hu]

theorem bracket (h5 : 1 ≤ 5*q) (h3 : 3*q ≤ 1) (hu : 0 ≤ u)
    (pilot : (3-q)*(1-q)*u ≤ 2*(1-3*q)) (hp : q ≤ P) :
    0 ≤ 2*P + 2*q*P*u - (1+q)*u := by
  have hq : 0 < q := by linarith
  have base : 0 ≤ 2*q + 2*q*q*u - (1+q)*u := by
    apply nonneg_of_mul_nonneg_right _ (by linarith : 0 < 3-q)
    linarith only [mul_le_mul_of_nonneg_left pilot (by linarith : 0 ≤ 1+2*q),
                   mul_nonneg (sub_nonneg.mpr h5) (by linarith : 0 ≤ 1+q)]
  linarith only [base, hp,
    mul_nonneg (mul_nonneg hq.le (sub_nonneg.mpr hp)) hu]

theorem conditional (h5 : 1 ≤ 5*q) (h3 : 3*q ≤ 1) (hu : 0 ≤ u)
    (pilot : (3-q)*(1-q)*u ≤ 2*(1-3*q)) (hp : q ≤ P) (p1 : P ≤ 1)
    (bound : P*|w| ≤ major q P u) (res : (1+P)*R = (1-P)*w)
    (hs : (1+q)*s = (1-q)*(2-(1-q)*u)) : |R| ≤ s := by
  have pp : 0 < P := by linarith
  have pq : 0 < 1+q := by linarith
  have pl : 0 < 1+P := by linarith
  have gap := mul_nonneg (sub_nonneg.mpr hp) (bracket h5 h3 hu pilot hp)
  have scaled : (1-P)*major q P u ≤ (1+P)*P*s := by
    apply le_of_mul_le_mul_left _ pq
    unfold major
    linarith only [gap, congrArg (fun z => (1+P)*P*z) hs]
  have r : (1+P)*|R| = (1-P)*|w| := by
    have := congrArg abs res
    simpa only [abs_mul, abs_of_pos pl, abs_of_nonneg (sub_nonneg.mpr p1)] using this
  apply le_of_mul_le_mul_left _ (mul_pos pl pp)
  linarith only [congrArg (fun z => P*z) r, scaled,
                 mul_le_mul_of_nonneg_left bound (sub_nonneg.mpr p1)]

/-- A positive-send and a negative-send half satisfy the edge margin. -/
theorem mixed {A G δ F H x y : ℝ} (gap : 2*s-G = δ) (like : s+2*A ≤ G)
    (hs : 0 ≤ s) (arc : max F (q*F) + δ ≤ min H (q*H))
    (xp : -A ≤ x ∧ x ≤ s+max F (q*F))
    (yn : -s+min H (q*H) ≤ y ∧ y ≤ A) :
    |x-y| ≤ G := by
  rw [abs_le]
  constructor <;> linarith

theorem same {A G x y : ℝ} (like : s+2*A ≤ G)
    (xp : -A ≤ x ∧ x ≤ s+A) (yp : -A ≤ y ∧ y ≤ s+A) :
    |x-y| ≤ G := by
  rw [abs_le]
  constructor <;> linarith

end Envelope
#print axioms Envelope.interval
#print axioms Envelope.bracket
#print axioms Envelope.conditional
#print axioms Envelope.mixed
#print axioms Envelope.same
