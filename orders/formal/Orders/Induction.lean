import Orders.Minus
import Orders.Strong

namespace Profiles
open Finset
noncomputable section

def square : Display (Option Bool) (Fin 1 → Bool) 1 where
  base := fun i => i.elim 2 bit
  row := fun _ i => i.elim 2 (fun b => bit (!b))
  key := Equiv.refl _
  hbase := by
    change ∀ ⦃x y : Option Bool⦄, x.elim (2:ℤ) bit=y.elim 2 bit → x=y
    decide
  hrow := by
    intro i
    unfold Function.Injective
    decide

def cube : Display (Option (Fin 3)) (Fin 2 → Bool) 2 where
  base := fun i => i.elim 3 (fun j => (j.val:ℤ))
  row := fun k i => i.elim (-1 : ℤ) (fun j =>
    if k.val=0 then (if j.val=0 then 0 else 3-j.val)
    else (if j.val=2 then 2 else 1-j.val))
  key := Equiv.refl _
  hbase := by unfold Function.Injective; decide
  hrow := by
    unfold Function.Injective
    decide

set_option maxRecDepth 4096 in
theorem start1 : Achieved 1 := by
  let H : Finset (Fin 1 → Bool) := {fun _ => false}
  refine ⟨Bool,Fin 1 → Bool,inferInstance,inferInstance,square,H,
    ⟨by decide,by decide,?_,?_,?_,?_,?_⟩⟩
  · simp [H]
  · simp [H]
  · unfold Display.hits
    decide
  · decide
  · intro _
    unfold Rich
    decide

set_option maxRecDepth 4096 in
theorem start2 : Achieved 2 := by
  let H : Finset (Fin 2 → Bool) := {fun _ => true}
  refine ⟨Fin 3,Fin 2 → Bool,inferInstance,inferInstance,cube,H,
    ⟨by decide,by decide,?_,?_,?_,?_,?_⟩⟩
  · simp [H]
  · simp [H]
  · unfold Display.hits
    decide
  · decide
  · simp [H]

theorem extend {k : ℕ} (h : Achieved k) : Achieved (k+2) := by
  obtain ⟨X,C,ix,ic,d,H,g⟩ := h
  by_cases l : 4*H.card < Fintype.card X
  · exact g.up_minus l
  · exact g.up (by omega)

theorem induction (k : ℕ) (hk : 0<k) : Achieved k := by
  induction k using Nat.strong_induction_on with
  | h k ih =>
    by_cases a : k=1
    · exact a.symm ▸ start1
    by_cases b : k=2
    · exact b.symm ▸ start2
    have step := extend (ih (k-2) (by omega) (by omega))
    rwa [Nat.sub_add_cancel (by omega : 2 ≤ k)] at step
end
end Profiles
