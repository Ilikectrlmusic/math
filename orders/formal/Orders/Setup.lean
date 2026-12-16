import Mathlib.Data.Fintype.BigOperators
import Mathlib.Data.Finset.BooleanAlgebra
import Mathlib.Data.Finset.Powerset
import Mathlib.Data.Finset.SymmDiff
import Mathlib.Data.Finset.Image
import Mathlib.Data.Fintype.Sets
import Mathlib.Data.Fintype.Powerset
import Mathlib.Data.Finset.Prod
import Mathlib.Data.Fintype.Pi
import Mathlib.Data.Fintype.Option
import Mathlib.Data.Fintype.Prod
import Mathlib.Data.Fintype.EquivFin
import Mathlib.Data.Finset.SDiff
import Mathlib.Data.Nat.Prime.Basic
import Mathlib.Tactic.Linarith
import Mathlib.Tactic.FinCases
import Mathlib.Tactic.Ring
import Mathlib.Tactic.IntervalCases

/-!
A display has a distinguished first order and k further orders.
An unordered pair is represented by its comparison bits relative to the
first order.  The colour type can be renamed by any equivalence.
-/
namespace Profiles
open Finset
noncomputable section

abbrev Tail := Bool × Bool
abbrev Next (C : Type) := C × Tail

def gtB (a b : ℤ) : Bool := decide (a > b)

theorem gtB_rev {a b : ℤ} (h : a ≠ b) : gtB a b = !(gtB b a) := by
  unfold gtB
  by_cases lt : a < b
  · simp [lt, not_lt_of_gt lt]
  · have t : b < a := by omega
    simp [lt,t]

structure Display (X C : Type) (k : ℕ) where
  base : X → ℤ
  row : Fin k → X → ℤ
  key : C ≃ (Fin k → Bool)
  hbase : Function.Injective base
  hrow : ∀ i, Function.Injective (row i)

namespace Display
variable {X Y C : Type} {k : ℕ} (d : Display X C k)

def dir (x y : X) : Bool := gtB (d.base x) (d.base y)
def col (x y : X) : C :=
  d.key.symm (fun i => gtB (d.row i x) (d.row i y) ^^ d.dir x y)

theorem col_bit (x y : X) (i : Fin k) :
    d.key (d.col x y) i = (gtB (d.row i x) (d.row i y) ^^ d.dir x y) := by
  simp [col]

theorem dir_rev {x y : X} (h : x ≠ y) : d.dir x y = !d.dir y x :=
  gtB_rev (d.hbase.ne h)

theorem col_comm (x y : X) : d.col x y = d.col y x := by
  by_cases h : x=y
  · rw [h]
  apply d.key.injective
  funext i
  rw [col_bit,col_bit,gtB_rev ((d.hrow i).ne h),d.dir_rev h]
  cases gtB (d.row i y) (d.row i x) <;> cases d.dir y x <;> rfl

def pull (π : Y → X) (h : Function.Injective π) : Display Y C k where
  base := d.base ∘ π
  row i := d.row i ∘ π
  key := d.key
  hbase := d.hbase.comp h
  hrow i := (d.hrow i).comp h

@[simp] theorem pull_dir (π : Y → X) (h : Function.Injective π) (x y : Y) :
    (d.pull π h).dir x y = d.dir (π x) (π y) := rfl
@[simp] theorem pull_col (π : Y → X) (h : Function.Injective π) (x y : Y) :
    (d.pull π h).col x y = d.col (π x) (π y) := rfl

include d in
theorem card [Fintype C] : Fintype.card C = 2^k := by
  simpa using Fintype.card_congr d.key

def signature (xy : X × X) : C × Bool :=
  (d.col xy.1 xy.2, d.dir xy.1 xy.2)

theorem both {x y : X} (h : x ≠ y) (b : Bool) :
    ∃ u v, u ≠ v ∧ (u=x ∧ v=y ∨ u=y ∧ v=x) ∧ d.signature (u,v) = (d.col x y,b) := by
  by_cases e : d.dir x y=b
  · exact ⟨x,y,h,.inl ⟨rfl,rfl⟩,Prod.ext rfl e⟩
  · refine ⟨y,x,Ne.symm h,.inr ⟨rfl,rfl⟩,Prod.ext (d.col_comm y x) ?_⟩
    change d.dir y x=b
    rw [d.dir_rev (Ne.symm h)]
    cases b <;> cases h' : d.dir x y <;> simp_all

end Display

def bit (u : Bool) : ℤ := if u then 1 else 0

theorem bitRange (u : Bool) : 0 ≤ bit u ∧ bit u ≤ 1 := by
  cases u <;> decide

theorem liftGT {a b : ℤ} (h : a ≠ b) (s t : Bool) :
    gtB (2*a+bit s) (2*b+bit t) = gtB a b := by
  have := bitRange s
  have := bitRange t
  apply Bool.eq_iff_iff.mpr
  simp only [gtB, decide_eq_true_eq]
  omega

theorem liftEq (a b : ℤ) (s t : Bool) (h : 2*a+bit s = 2*b+bit t) :
    a=b ∧ s=t := by
  cases s <;> cases t <;> simp [bit] at * <;> omega

theorem liftInj {X Y : Type} {u : X → ℤ} (hu : Function.Injective u)
    {π : Y → X} {e : Y → Bool} (he : Function.Injective (fun i => (π i,e i))) (c : X → Bool) :
    Function.Injective (fun i => 2*u (π i)+bit (e i ^^ c (π i))) := by
  intro i j eq
  obtain ⟨a,b⟩ := liftEq _ _ _ _ eq
  have h := hu a
  rw [h] at b
  exact he (Prod.ext h (Bool.xor_left_inj.mp b))

def addKey {C : Type} {k : ℕ} (e : C ≃ (Fin k → Bool)) :
    Next C ≃ (Fin (k+2) → Bool) where
  toFun t := Fin.cons t.2.1 (Fin.cons t.2.2 (e t.1))
  invFun f := (e.symm (fun i => f i.succ.succ),f 0,f 1)
  left_inv := by
    rintro ⟨c,a,b⟩
    change (e.symm (fun i => e c i),a,b) = (c,a,b)
    simp
  right_inv := by
    intro f
    funext i
    cases i using Fin.cases with
    | zero => simp
    | succ j =>
      cases j using Fin.cases with
      | zero => simp
      | succ t => simp

structure Lift (X Y C : Type) where
  π : Y → X
  e : Y → Bool
  inner : X → C
  u : Y → ℤ
  v : Y → ℤ
  fibers : Function.Injective (fun i => (π i,e i))
  hu : Function.Injective u
  hv : Function.Injective v

namespace Lift
variable {X Y C : Type} {k : ℕ} (l : Lift X Y C) (d : Display X C k)

def draw : Display Y (Next C) (k+2) where
  base i := 2*d.base (l.π i)+bit (l.e i ^^ false)
  row := Fin.cons l.u (Fin.cons l.v
    (fun t i => 2*d.row t (l.π i)+bit (l.e i ^^ d.key (l.inner (l.π i)) t)))
  key := addKey d.key
  hbase := liftInj d.hbase l.fibers (fun _ => false)
  hrow := by
    intro i
    cases i using Fin.cases with
    | zero => exact l.hu
    | succ j =>
      cases j using Fin.cases with
      | zero => exact l.hv
      | succ t =>
        exact liftInj (d.hrow t) l.fibers (fun x => d.key (l.inner x) t)

theorem direction {a b : Y} (h : l.π a ≠ l.π b) :
    (l.draw d).dir a b = d.dir (l.π a) (l.π b) :=
  liftGT (d.hbase.ne h) _ _

theorem cross {a b : Y} (h : l.π a ≠ l.π b) :
    (l.draw d).col a b =
      (d.col (l.π a) (l.π b),gtB (l.u a) (l.u b) ^^ d.dir (l.π a) (l.π b),
        gtB (l.v a) (l.v b) ^^ d.dir (l.π a) (l.π b)) := by
  apply (l.draw d).key.injective
  funext i
  rw [Display.col_bit,l.direction d h]
  cases i using Fin.cases with
  | zero => rfl
  | succ j =>
    cases j using Fin.cases with
    | zero => rfl
    | succ t =>
      change (gtB (2*d.row t (l.π a)+bit _) (2*d.row t (l.π b)+bit _) ^^ _) =
        d.key (d.col (l.π a) (l.π b)) t
      rw [d.col_bit,liftGT ((d.hrow t).ne h)]

theorem internal {a b : Y} (h : l.π a = l.π b) (ha : l.e a = false) (hb : l.e b = true) :
    (l.draw d).col a b = (l.inner (l.π a),gtB (l.u a) (l.u b),gtB (l.v a) (l.v b)) := by
  have hr : (l.draw d).dir a b = false := by
    simp [Display.dir,draw,h,ha,hb,gtB,bit]
  apply (l.draw d).key.injective
  funext i
  rw [Display.col_bit,hr,Bool.xor_false]
  cases i using Fin.cases with
  | zero => rfl
  | succ j =>
    cases j using Fin.cases with
    | zero => rfl
    | succ t =>
      change gtB (2*d.row t (l.π a)+bit (l.e a ^^ d.key (l.inner (l.π a)) t))
        (2*d.row t (l.π b)+bit (l.e b ^^ d.key (l.inner (l.π b)) t)) =
          d.key (l.inner (l.π a)) t
      rw [h,ha,hb]
      cases d.key (l.inner (l.π b)) t <;> simp [gtB,bit]
end Lift
end
end Profiles
