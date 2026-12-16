import Orders.Setup

namespace Profiles
open Finset
noncomputable section
variable {X C : Type} {k : ℕ}

def parity (b : Tail) : Bool := b.1 ^^ b.2
abbrev Twin (X : Type) := Option X × Bool
abbrev cp (x : X) (b : Bool) : Twin X := (some x,b)
abbrev aux (b : Bool) : Twin X := (none,b)

def signed (x : ℤ) (u : Bool) : ℤ := if u then x else -x
lemma signed_bound {x : ℤ} (h : 0 < x) (a : Bool) :
    -x ≤ signed x a ∧ signed x a ≤ x := by
  cases a <;> simp [signed] <;> omega

lemma bigger {x y : ℤ} (l : -x < y) (u : y < x) (a : Bool) :
    gtB (signed x a) y = a := by
  cases a <;> simp [signed,gtB] <;> omega
lemma smaller {x y : ℤ} (l : -x < y) (u : y < x) (a : Bool) :
    gtB y (signed x a) = !a := by
  cases a <;> simp [signed,gtB] <;> omega

lemma same_rad {x : ℤ} (hx : 0 < x) (a : Bool) :
    gtB (signed x (a ^^ false)) (signed x (a ^^ true)) = a := by
  cases a <;> simp [signed,gtB] <;> omega

structure Radius (X : Type) (z : X → Bool) where
  r : X → ℤ
  sep : ℤ
  cap : ℤ
  sep_pos : 0 < sep
  large : sep + 1 < cap
  inj : Function.Injective r
  pos : ∀ x, 0 < r x
  bounded : ∀ x, r x + 1 < cap
  cuts : ∀ x, if z x then sep < r x else r x < sep

def makeRadius [Fintype X] (z : X → Bool) : Radius X z where
  r x := 2*(Fintype.equivFin X x).val+2+if z x then 2*(Fintype.card X : ℤ) else 0
  sep := 2*(Fintype.card X : ℤ)+1
  cap := 4*(Fintype.card X : ℤ)+4
  sep_pos := by omega
  large := by omega
  inj := by
    intro x y e
    have hx := (Fintype.equivFin X x).isLt
    have hy := (Fintype.equivFin X y).isLt
    apply (Fintype.equivFin X).injective
    apply Fin.ext
    dsimp only at e
    split_ifs at e <;> omega
  pos x := by split <;> omega
  bounded x := by
    have := (Fintype.equivFin X x).isLt
    split <;> omega
  cuts x := by
    have := (Fintype.equivFin X x).isLt
    split <;> omega

def place (r : X → ℤ) (a b : ℤ) (s : X → Bool) : Twin X → ℤ
  | (none,false) => a
  | (none,true) => b
  | (some i,u) => signed (r i) (s i ^^ u)

lemma place_inj (r : X → ℤ) (a b : ℤ) (s : X → Bool)
    (hi : Function.Injective r) (hp : ∀ x, 0 < r x)
    (hd : a ≠ b) (avoid : ∀ x, a ≠ r x ∧ a ≠ -r x ∧ b ≠ r x ∧ b ≠ -r x) :
    Function.Injective (place r a b s) := by
  rintro ⟨_ | x,u⟩ ⟨_ | y,v⟩ eq
  · cases u <;> cases v <;> simp_all [place,Ne.symm hd]
  · have := avoid y
    cases u <;> simp [place,signed] at eq <;> split at eq <;> omega
  · have := avoid x
    cases v <;> simp [place,signed] at eq <;> split at eq <;> omega
  · have px := hp x
    have py := hp y
    have hx : r x = r y := by simp only [place,signed] at eq; split_ifs at eq <;> omega
    obtain rfl := hi hx
    have : (s x ^^ u)=(s x ^^ v) := by
      simp only [place] at eq
      cases ha : s x ^^ u <;> cases hb : s x ^^ v <;>
        rw [ha,hb] at eq <;> simp [signed] at eq ⊢ <;> omega
    rw [Bool.xor_right_inj.mp this]

namespace Radius
variable {z : X → Bool} (r : Radius X z) (splitMode : Bool) (F : X → Next C) (w : C)

def build : Lift (Option X) (Twin X) C where
  π := Prod.fst
  e := Prod.snd
  inner := fun i => match i with
    | none => w
    | some x => (F x).1
  u := place (fun x => r.cap-r.r x) (if splitMode then -r.cap else 0)
      (if splitMode then r.cap else 1) (fun i => (F i).2.1)
  v := place r.r (if splitMode then 0 else r.sep)
      (if splitMode then r.sep else -r.sep) (fun i => (F i).2.2)
  fibers := fun _ _ h => h
  hu := by
    have := r.large
    have := r.sep_pos
    apply place_inj
    · intro x y h
      dsimp only at h
      apply r.inj
      omega
    · intro i; have := r.bounded i; omega
    · split <;> omega
    · intro i; have := r.pos i; have := r.bounded i; split_ifs <;> omega
  hv := by
    have := r.sep_pos
    apply place_inj _ _ _ _ r.inj r.pos
    · split <;> omega
    · intro i; have := r.pos i; have := r.cuts i
      split_ifs at * <;> omega

variable (d : Display (Option X) C k)

abbrev drawing := (r.build splitMode F w).draw d

lemma internal (i : X) :
    (r.drawing splitMode F w d).col (cp i false) (cp i true) = F i := by
  rw [drawing,Lift.internal _ _ (a := cp i false) (b := cp i true) rfl rfl rfl]
  have hi := r.bounded i
  exact Prod.ext rfl (Prod.ext (same_rad (x:=r.cap-r.r i) (by omega) _) (same_rad (r.pos i) _))

lemma side (i : X) (a b : Bool) :
    (r.drawing splitMode F w d).dir (aux a) (cp i b) = d.dir none (some i) :=
  Lift.direction _ _ (by exact Option.noConfusion)

lemma direct_cross {i j : X} (h : r.r i < r.r j) (b c : Bool) :
    (r.drawing splitMode F w d).col (cp i b) (cp j c) =
      (d.col (some i) (some j), ((F i).2.1 ^^ b) ^^ d.dir (some i) (some j),
          !((F j).2.2 ^^ c) ^^ d.dir (some i) (some j)) := by
  have ne : i ≠ j := fun e => by subst j; exact lt_irrefl _ h
  rw [drawing,Lift.cross _ _ (a:=cp i b) (b:=cp j c) (by simp [build,cp,ne])]
  have rj := r.bounded j
  have bi := signed_bound (r.pos i) ((F i).2.2 ^^ b)
  have bj := signed_bound (x:=r.cap-r.r j) (by omega) ((F j).2.1 ^^ c)
  simp only [build,cp,place]
  rw [bigger (x:=r.cap-r.r i) (y:=signed (r.cap-r.r j) ((F j).2.1 ^^ c)) (by omega) (by omega),
    smaller (x:=r.r j) (y:=signed (r.r i) ((F i).2.2 ^^ b)) (by omega) (by omega)]

theorem lift_cross (i j : X) (hne : i ≠ j) (t : Tail) :
    ∃ a b : X × Bool, a ≠ b ∧
    (r.drawing splitMode F w d).col (some a.1,a.2) (some b.1,b.2) =
      (d.col (some i) (some j),t) := by
  have f : ∀ u v, r.r u < r.r v → ∃ a b : X × Bool, a ≠ b ∧
      (r.drawing splitMode F w d).col (some a.1,a.2) (some b.1,b.2) =
        (d.col (some u) (some v),t) := by
    intro u v h
    let e := d.dir (some u) (some v)
    let b := (F u).2.1 ^^ t.1 ^^ e
    let c := (F v).2.2 ^^ (!t.2) ^^ e
    refine ⟨(u,b),(v,c),fun eq => ?_,?_⟩
    · have hv : u=v := congrArg Prod.fst eq
      subst v; exact lt_irrefl _ h
    change (r.drawing splitMode F w d).col (cp u b) (cp v c) = _
    rw [r.direct_cross splitMode F w d h]
    simp only [b,c,e]
    congr 1
    apply Prod.ext
    · change (_ ^^ _) = _
      cases (F u).2.1 <;> cases t.1 <;> cases d.dir (some u) (some v) <;> rfl
    · change (_ ^^ _) = _
      cases (F v).2.2 <;> cases t.2 <;> cases d.dir (some u) (some v) <;> rfl
  rcases lt_or_gt_of_ne (r.inj.ne hne) with h|h
  · exact f i j h
  · rw [d.col_comm]; exact f j i h

end Radius
end
end Profiles
