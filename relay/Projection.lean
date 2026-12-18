import Mathlib.Data.Int.Basic

/-!
One axis. A state may include a layer number and the whole prior history.
Step x g u y means there exists an observation at x that goes to y at
gain g, taking the high side if u is true.  False gain = q, true gain = 1.
-/
namespace Projection

variable {α : Type}
abbrev Move (α : Type) := α → Bool → Bool → α → Prop
abbrev Rel (α : Type) := Bool → α → α → Prop

def Allowed (b g h : Bool) := g = h ∨ g ≠ b
def nextType (b g h : Bool) := if g = h then b else !b

theorem alternate {b g h : Bool} (p : Allowed b g h) :
    Allowed (nextType b g h) (!g) (!h) := by
  cases b <;> cases g <;> cases h <;> simp [Allowed, nextType] at *

def Transfers (step : Move α) (r : Rel α) : Prop :=
  ∀ ⦃b g h : Bool⦄ ⦃x y u v : α⦄, r b x y → Allowed b g h →
    step x g true u → step y h false v → r (nextType b g h) u v

inductive Walk (step : Move α) (high : Bool) : ℕ → Bool → α → α → Prop
  | nil {b x} : Walk step high 0 b x x
  | cons {n g x y z} : step x g high y → Walk step high n (!g) y z →
      Walk step high (n+1) g x z

variable {step : Move α} {r : Rel α} {b g h : Bool}
         {n : ℕ} {x y u v : α}

theorem along (tr : Transfers step r) (init : r b x y) (p : Allowed b g h)
    (left : Walk step true n g x u) (right : Walk step false n h y v) :
    ∃ c, r c u v := by
  induction left generalizing b h y v with
  | nil => cases right; exact ⟨_, init⟩
  | cons first _ ih =>
    cases right with
    | cons other tail => exact ih (tr init p first other) (alternate p) tail

/-- Apply the comparison to walks attaining the alternating extrema. -/
theorem projected (tr : Transfers step r) (init : r b x y) (p : Allowed b g h)
    (rank : α → ℤ) (finish : ∀ c, r c u v → rank v < rank u)
    (left : Walk step true n g x u) (right : Walk step false n h y v)
    (U V : ℤ) (hu : U = rank u) (hv : V = rank v + 1) : V ≤ U := by
  obtain ⟨c, hc⟩ := along tr init p left right
  have late := finish c hc
  omega

/-- The rule used when the gains on the skipped layer repeat. -/
theorem repeated (tr : Transfers step r) (init : r b x y)
    (left : Walk step true n g x u) (right : Walk step false n g y v) :
    ∃ c, r c u v :=
  along tr init (Or.inl rfl) left right

theorem twoSteps (tr : Transfers step r) {k l : Bool} {m w : α}
    (init : r b x y) (p : Allowed b g h) (q : Allowed (nextType b g h) k l)
    (l₁ : step x g true m) (r₁ : step y h false w)
    (l₂ : step m k true u) (r₂ : step w l false v) :
    r (nextType (nextType b g h) k l) u v :=
  tr (tr init p l₁ r₁) q l₂ r₂

end Projection

#print axioms Projection.along
#print axioms Projection.projected
#print axioms Projection.repeated
#print axioms Projection.twoSteps
