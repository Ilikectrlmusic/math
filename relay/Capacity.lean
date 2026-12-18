import Lean.Elab.Tactic.Omega

/-!
Arithmetic after the six joint exclusions. This file uses no SAT result as
an axiom: it relates three predicates on arbitrary natural number budgets.
-/
namespace Relay.Capacity

def Covers (a b c d e i j k l m : Nat) : Prop :=
  i ≤ a ∧ j ≤ b ∧ k ≤ c ∧ l ≤ d ∧ m ≤ e

def Pass (a b c d e : Nat) : Prop :=
  Covers a b c d e 4 6 7 7 7 ∧
  (e = 7 →
    ¬ (c ≤ 7) ∧
    ¬ (b ≤ 6 ∧ c ≤ 8) ∧
    ¬ (a ≤ 4 ∧ b ≤ 7 ∧ c ≤ 8) ∧
    ¬ (a ≤ 4 ∧ b ≤ 6 ∧ c ≤ 9) ∧
    ¬ (b ≤ 6 ∧ d ≤ 7) ∧
    ¬ (a ≤ 4 ∧ b ≤ 6 ∧ d ≤ 8))

def Region (a b c d e : Nat) : Prop :=
  let r := (7 + (if a = 4 then 1 else 0)) - b
  Covers a b c d e 4 6 7 7 7 ∧
  (e = 7 → 8 + r ≤ c ∧ 7 + (if b = 6 then r else 0) ≤ d)

def Witness (a b c d e : Nat) : Prop :=
  Covers a b c d e 4 6 7 7 8 ∨
  Covers a b c d e 4 8 8 7 7 ∨
  Covers a b c d e 5 7 8 7 7 ∨
  Covers a b c d e 4 7 9 7 7 ∨
  Covers a b c d e 5 6 9 8 7 ∨
  Covers a b c d e 4 6 10 9 7

variable {a b c d e : Nat}

theorem formula : Pass a b c d e ↔ Region a b c d e := by
  unfold Pass Region Covers
  by_cases ha : a = 4 <;> by_cases hb : b = 6 <;> simp [ha, hb] <;> omega

theorem exact : Region a b c d e ↔ Witness a b c d e := by
  unfold Region Witness Covers
  by_cases ha : a = 4 <;> by_cases hb : b = 6 <;> simp [ha, hb] <;> omega

theorem leastSum (h : Pass a b c d e) :
    32 ≤ a+b+c+d+e ∧
    (a+b+c+d+e = 32 → a = 4 ∧ b = 6 ∧ c = 7 ∧ d = 7 ∧ e = 8) ∧
    (e = 7 → 34 ≤ a+b+c+d+e) := by
  have w := exact.mp (formula.mp h)
  unfold Witness Covers at w
  omega

theorem mono {i j k l m : Nat} (h : Covers a b c d e i j k l m) :
    i*j*k*l*m ≤ a*b*c*d*e :=
  Nat.mul_le_mul (Nat.mul_le_mul (Nat.mul_le_mul
    (Nat.mul_le_mul h.1 h.2.1) h.2.2.1) h.2.2.2.1) h.2.2.2.2

theorem leastProduct (h : Pass a b c d e) :
    9408 ≤ a*b*c*d*e ∧ (e = 7 → 12348 ≤ a*b*c*d*e) := by
  have w := exact.mp (formula.mp h)
  rcases w with p|p|p|p|p|p <;> have bnd := mono p <;>
    unfold Covers at p <;> omega

theorem firstMinimizer : Region 4 6 7 7 8 := by unfold Region Covers; decide
theorem conditionalMinimizer : Region 4 7 9 7 7 := by unfold Region Covers; decide
theorem separateFail : ¬Region 4 6 7 7 7 := by unfold Region Covers; decide

#print axioms formula
#print axioms exact
#print axioms leastSum
#print axioms leastProduct
end Relay.Capacity
