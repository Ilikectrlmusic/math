import Mathlib.Data.Int.Basic

/-!
The parent-child corner inequality and the induction from boxes to the
terminal grid. Boolean true means positive sign in this file. The number
of coordinates and the family at depth one are arbitrary. The argument
uses all sign vectors, so it does not assume a quotient by reflection.
-/
namespace TerminalGrid

variable {ι : Type}
abbrev Mask (ι : Type) := ι → Bool
abbrev Pt (ι : Type) := ι → ℤ
def opp (s : Mask ι) : Mask ι := fun a => !(s a)
def le (s : Mask ι) (x y : Pt ι) := ∀ a, if s a then x a ≤ y a else y a ≤ x a

structure Box (ι : Type) where
  lo : Pt ι
  hi : Pt ι
  valid : ∀ a, lo a ≤ hi a

def corner (s : Mask ι) (B : Box ι) : Pt ι :=
  fun a => if s a then B.lo a else B.hi a

def Inside (B : Box ι) (z : Pt ι) := ∀ a, B.lo a ≤ z a ∧ z a ≤ B.hi a

theorem corner_inside (s : Mask ι) (B : Box ι) : Inside B (corner s B) := by
  intro a
  cases e : s a <;> simp [corner, e, B.valid a]

-- The argument of U and V is false at gain q and true at gain 1.
structure Profile (ι : Type) where
  U : Bool → Pt ι
  V : Bool → Pt ι

def Bound (t : Mask ι) (x : Profile ι) (B : Box ι) :=
  ∀ a, x.U (!(t a)) a ≤ B.hi a ∧ B.lo a ≤ x.V (t a) a

def Match (s : Mask ι) (x y : Profile ι) (B : Box ι) :=
  ∀ a, if s a then
     (B.hi a = x.U true a ∧ B.lo a = y.V false a ∧
      y.V false a ≤ x.U false a ∧ y.V true a ≤ x.U true a)
    else
     (B.hi a = y.U false a ∧ B.lo a = x.V true a ∧
      x.V false a ≤ y.U false a ∧ x.V true a ≤ y.U true a)

theorem child {s t : Mask ι} {x y : Profile ι} {B X Y : Box ι}
    (m : Match s x y B) (hx : Bound t x X) (hy : Bound t y Y) :
    le s (corner s Y) (corner (opp t) B) ∧ le s (corner t B) (corner (opp s) X) := by
  constructor <;> intro a <;>
    specialize m a <;> specialize hx a <;> specialize hy a <;>
    cases es : s a <;> cases et : t a <;>
    simp [opp, corner, es, et] at m hx hy ⊢ <;> omega

abbrev Family (ι : Type) := Mask ι → Pt ι → Prop

def Hull (s : Mask ι) (D : Pt ι → Prop) (z : Pt ι) :=
  ∃ x y, D x ∧ D y ∧ le s x z ∧ le s z y

def Step (D : Family ι) (s : Mask ι) (z : Pt ι) :=
  ∃ B : Box ι, Inside B z ∧ ∀ t, Hull s (D t) (corner t B)

def Layer (D : Family ι) : ℕ → Family ι
  | 0 => D
  | n+1 => Step (Layer D n)

theorem reverse_le (s : Mask ι) (x y : Pt ι) : le (opp s) x y ↔ le s y x := by
  unfold le
  apply forall_congr'
  intro a
  cases e : s a <;> simp [opp, e]

theorem hull_symm (s : Mask ι) (d : Pt ι → Prop) (z : Pt ι) :
    Hull (opp s) d z ↔ Hull s d z := by
  constructor
  · rintro ⟨x,y,hx,hy,l,r⟩
    exact ⟨y,x,hy,hx,(reverse_le _ _ _).mp r,(reverse_le _ _ _).mp l⟩
  · rintro ⟨x,y,hx,hy,l,r⟩
    exact ⟨y,x,hy,hx,(reverse_le _ _ _).mpr r,(reverse_le _ _ _).mpr l⟩

theorem symm {D : Family ι} (base : ∀ s z, D (opp s) z ↔ D s z)
    (n : ℕ) (s : Mask ι) (z : Pt ι) :
    Layer D n (opp s) z ↔ Layer D n s z := by
  cases n with
  | zero => exact base _ _
  | succ n =>
    simp only [Layer, Step, hull_symm]

/-- A finite relay tree, abstracted to its alternating extrema. The base
    case is exactly the one-hop separation; n counts the extra hops. -/
inductive Tree (D : Family ι) : ℕ → Mask ι → Box ι → Prop
  | leaf {s B} (ok : ∀ z, Inside B z → D s z) : Tree D 0 s B
  | fork {n s B} (x y : Profile ι) (X Y : Mask ι → Box ι)
      (matched : Match s x y B)
      (hX : ∀ t, Bound t x (X t)) (hY : ∀ t, Bound t y (Y t))
      (left : ∀ t, Tree D n t (X t)) (right : ∀ t, Tree D n t (Y t)) :
      Tree D (n+1) s B

theorem necessary {D : Family ι} (base : ∀ s z, D (opp s) z ↔ D s z)
    {n : ℕ} {s : Mask ι} {B : Box ι} (tr : Tree D n s B) :
    ∀ z, Inside B z → Layer D n s z := by
  induction tr with
  | leaf ok => exact ok
  | @fork n s B x y X Y m hX hY _ _ ihX ihY =>
    intro z inside
    refine ⟨B, inside, ?_⟩
    intro t
    have upper := (child m (hX t) (hY t)).2
    have lower := (child m (hX (opp t)) (hY (opp t))).1
    have oppopp : opp (opp t) = t := by funext a; simp [opp]
    rw [oppopp] at lower
    exact ⟨corner s (Y (opp t)), corner (opp s) (X t),
           (symm base n t _).mp (ihY (opp t) _ (corner_inside _ _)),
           ihX t _ (corner_inside _ _), lower, upper⟩

end TerminalGrid

#print axioms TerminalGrid.child
#print axioms TerminalGrid.symm
#print axioms TerminalGrid.necessary
