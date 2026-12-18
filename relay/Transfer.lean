import Mathlib.Data.Real.Basic
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.Ring

/-!
Local real inequalities for the two types of comparisons. "false" means
gain q and "true" means gain 1.  A shift belongs to the physical node,
not to an incoming letter or an observed sign vector.
-/
namespace Relay

structure Shift where
  plus : ℝ
  minus : ℝ

structure Bounds where
  low : ℝ
  high : ℝ

def Support (q : ℝ) (a : Shift) (x : Bounds) : Prop :=
  q * x.low + a.plus ≤ x.high ∧ x.low ≤ q * x.high + a.minus

def Adj (p a : Shift) : Prop := a.minus < p.plus ∧ p.minus < a.plus

def R (q : ℝ) (p : Shift) (b : Bool) (x y : Bounds) : Prop :=
  if b then y.high < q * x.low + p.minus else q * y.high + p.plus < x.low

def High (q : ℝ) (a : Shift) (k : Bool) (x u : Bounds) : Prop :=
  if k then x.low < q * u.low + a.minus else q * x.low + a.plus < u.low

def Low (q : ℝ) (a : Shift) (l : Bool) (y v : Bounds) : Prop :=
  if l then q * v.high + a.plus < y.high else v.high < q * y.high + a.minus

variable {q : ℝ} {p a : Shift} {x y u v : Bounds} {b k l : Bool}

theorem spans (hq : 0 < q) (ha : a.minus ≤ a.plus) (hs : Support q a x) :
    x.low ≤ x.high := by
  by_contra! h
  obtain ⟨h₁,h₂⟩ := hs
  linarith [mul_lt_mul_of_pos_left h hq]

theorem initial (hq : 0 < q) (H D : ℝ) (hh : H < x.low) (hd : y.high < D)
    (ray : if b then D = q * H + p.minus else H = q * D + p.plus) :
    R q p b x y := by
  cases b <;> simp [R] at ray ⊢
  · linarith [mul_lt_mul_of_pos_left hd hq]
  · linarith [mul_lt_mul_of_pos_left hh hq]

theorem ordered (hq : 0 < q) (adj : Adj p a)
    (sx : Support q a x) (sy : Support q a y) (rel : R q p b x y) :
    y.low < x.low ∧ y.high < x.high := by
  obtain ⟨h₁,h₂⟩ := adj
  obtain ⟨hx,hx'⟩ := sx
  obtain ⟨hy,hy'⟩ := sy
  cases b <;> simp [R] at rel
  · refine ⟨by linarith, ?_⟩
    by_contra! h
    linarith [mul_le_mul_of_nonneg_left h hq.le]
  · refine ⟨?_, by linarith⟩
    by_contra! h
    linarith [mul_le_mul_of_nonneg_left h hq.le]

theorem close (hq : 0 < q) (rel : R q p b x y)
    (hx : x.low ≤ u.low) (hy : v.high ≤ y.high) : R q p b u v := by
  cases b <;> simp [R] at rel ⊢
  · linarith [mul_le_mul_of_nonneg_left hy hq.le]
  · linarith [mul_le_mul_of_nonneg_left hx hq.le]

/-- The two equal-gain cases and the alternating case, for both incoming types. -/
theorem propagate (hq : 0 < q) (adj : Adj p a) (rel : R q p b x y)
    (hi : High q a k x u) (lo : Low q a l y v) (allowed : k = l ∨ k ≠ b) :
    R q a (if k = l then b else !b) u v := by
  obtain ⟨h₁,h₂⟩ := adj
  cases b <;> cases k <;> cases l <;> simp [R, High, Low] at rel hi lo allowed ⊢
  · have t : v.high < x.low := by linarith
    linarith [mul_lt_mul_of_pos_left t hq]
  · linarith
  · have t : y.high < u.low := by
      by_contra! h
      linarith [mul_le_mul_of_nonneg_left h hq.le]
    linarith
  · have t : y.high < u.low := by linarith
    linarith [mul_lt_mul_of_pos_left t hq]
  · linarith
  · have t : v.high < x.low := by
      by_contra! h
      linarith [mul_le_mul_of_nonneg_left h hq.le]
    linarith

/-- A pilot edge budget implies the strict separation of both local shifts. -/
theorem shifts {c d z w Z S G : ℝ} (hq : q < 1) (gap : G < S)
    (budget : S - G + |c-d|/2 ≤ 2*Z-z-w) :
    Adj ⟨(1-q)*c + 2*(1-q)*(Z-z), (1-q)*c - 2*(1-q)*(Z-z)⟩
        ⟨(1-q)*d + 2*(1-q)*(Z-w), (1-q)*d - 2*(1-q)*(Z-w)⟩ := by
  have hp : 0 < 1-q := by linarith
  have e : 0 < 2*(2*Z-z-w) + (c-d) := by linarith [neg_le_abs (c-d)]
  have f : 0 < 2*(2*Z-z-w) - (c-d) := by linarith [le_abs_self (c-d)]
  unfold Adj
  constructor
  · dsimp
    linarith [mul_pos hp e]
  · dsimp
    linarith [mul_pos hp f]

theorem endpoints (P w F R : ℝ) (h : (1+P)*R = (1-P)*w) :
    w + P*(-R+F-w) = R+P*F ∧ w+(-R+F-w) = -R+F := by
  constructor
  · linarith
  · ring

end Relay

#print axioms Relay.spans
#print axioms Relay.initial
#print axioms Relay.ordered
#print axioms Relay.close
#print axioms Relay.propagate
#print axioms Relay.shifts
#print axioms Relay.endpoints
