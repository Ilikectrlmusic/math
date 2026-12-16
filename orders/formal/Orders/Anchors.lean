import Orders.Geometry
namespace Profiles
noncomputable section
variable {X C : Type} {k : ℕ}
abbrev Display.edge (d : Display (Option X) C k) (i : X) := d.col none (some i)
abbrev Display.sign (d : Display (Option X) C k) (i : X) := d.dir none (some i)

/-- A group constrains its internal comparison only when the anchor
lies inside it in both new orders. -/
abbrev Request := Option Bool

def accepts (p : Request) (t : Tail) : Prop := ∀ a, p=some a → parity t=a

def face (s : Bool) (u : Request) (b : Bool) : Tail :=
  (b,match u with
     | none => !s
     | some q => q ^^ b)

def inward (u : X → Request) (i : X) : Bool := (u i).isSome

def flip (s t b : Bool) := (!(t ^^ b)) ^^ s

theorem flip_id (s t b : Bool) : flip s t (flip s t b) = b := by
  cases s <;> cases t <;> cases b <;> rfl

namespace Radius
variable {z : X → Bool} (r : Radius X z) (F : X → Next C) (w : C)
    (d : Display (Option X) C k)

lemma regular (i : X) (b : Bool) :
    (r.drawing false F w d).col (aux false) (cp i b) =
      (d.edge i,flip (d.sign i) (F i).2.1 b,
       if z i then flip (d.sign i) (F i).2.2 b else !(d.sign i)) := by
  rw [drawing,Lift.cross _ _ (a:=aux false) (b:=cp i b) (by simp [build,aux,cp])]
  have p := r.pos i
  have h := r.bounded i
  have s := r.sep_pos
  have t := r.cuts i
  have l := signed_bound p ((F i).2.2 ^^ b)
  simp only [build,aux,cp,place,Bool.false_eq_true,if_false]
  rw [smaller (x:=r.cap-r.r i) (y:=0) (by omega) (by omega)]
  split
  · rw [smaller (x:=r.r i) (y:=r.sep) (by split at t <;> omega) (by split at t <;> omega)]
    rfl
  · rw [if_neg (by assumption)] at t
    have e : gtB r.sep (signed (r.r i) ((F i).2.2 ^^ b))=true := by
      simp [gtB]
      omega
    rw [e,Bool.true_xor]
    rfl

lemma opposite {i : X} (h : z i=false) (b : Bool) :
    (r.drawing false F w d).col (aux true) (cp i b) =
      (d.edge i,flip (d.sign i) (F i).2.1 b,d.sign i) := by
  rw [drawing,Lift.cross _ _ (a:=aux true) (b:=cp i b) (by simp [build,aux,cp])]
  have p := r.pos i
  have s := r.bounded i
  have t := r.cuts i
  simp only [h,Bool.false_eq_true,if_false] at t
  have l := signed_bound p ((F i).2.2 ^^ b)
  have e : gtB (-r.sep) (signed (r.r i) ((F i).2.2 ^^ b))=false := by simp [gtB]; omega
  simp only [build,aux,cp,place,Bool.false_eq_true,if_false]
  rw [smaller (x:=r.cap-r.r i) (y:=1) (by omega) (by omega),e,Bool.false_xor]
  rfl

lemma weak (i : X) (t : Bool) (hi : z i=false) :
    ∃ b, (r.drawing false F w d).col (aux false) (cp i b) =
      (d.edge i,t,!(d.sign i)) := by
  refine ⟨flip (d.sign i) (F i).2.1 t,?_⟩
  rw [r.regular,hi,flip_id]
  rfl

lemma first (i : X) (b : Bool) :
    (r.drawing true F w d).col (aux false) (cp i b) =
      (d.edge i,d.sign i,flip (d.sign i) (F i).2.2 b) := by
  rw [drawing,Lift.cross _ _ (a:=aux false) (b:=cp i b) (by simp [build,aux,cp])]
  have p := r.pos i
  have s := r.bounded i
  have l := signed_bound (x:=r.cap-r.r i) (by omega) ((F i).2.1 ^^ b)
  have e : gtB (-r.cap) (signed (r.cap-r.r i) ((F i).2.1 ^^ b))=false := by
    simp [gtB]; omega
  simp only [build,aux,cp,place,if_true]
  rw [smaller (x:=r.r i) (y:=0) (by omega) (by omega),e,Bool.false_xor]
  rfl

lemma second (i : X) (b : Bool) :
    (r.drawing true F w d).col (aux true) (cp i b) =
      (d.edge i,!(d.sign i),if z i then flip (d.sign i) (F i).2.2 b else !(d.sign i)) := by
  rw [drawing,Lift.cross _ _ (a:=aux true) (b:=cp i b) (by simp [build,aux,cp])]
  have p := r.pos i
  have s := r.bounded i
  have ls := r.sep_pos
  have t := r.cuts i
  have l := signed_bound (x:=r.cap-r.r i) (by omega) ((F i).2.1 ^^ b)
  have e : gtB r.cap (signed (r.cap-r.r i) ((F i).2.1 ^^ b))=true := by
    simp [gtB]; omega
  have j := signed_bound p ((F i).2.2 ^^ b)
  simp only [build,aux,cp,place,if_true]
  rw [e,Bool.true_xor]
  split
  · rw [smaller (x:=r.r i) (y:=r.sep) (by split at t <;> omega) (by split at t <;> omega)]
    rfl
  · rw [if_neg (by assumption)] at t
    have g : gtB r.sep (signed (r.r i) ((F i).2.2 ^^ b))=true := by
      simp [gtB]; omega
    rw [g,Bool.true_xor]

lemma split_pair :
    (r.drawing true F w d).col (aux false) (aux true) = (w,false,false) := by
  rw [drawing,Lift.internal _ _ (a:=aux false) (b:=aux true) rfl rfl rfl]
  have := r.large
  have := r.sep_pos
  simp [build,aux,place,gtB]; omega

lemma regular_form {u : X → Request} (R : Radius X (inward u))
    (hh : ∀ i, accepts (u i) (F i).2) (i : X) (b : Bool) :
    (R.drawing false F w d).col (aux false) (cp i b) =
      (d.edge i,face (d.sign i) (u i) (flip (d.sign i) (F i).2.1 b)) := by
  rw [R.regular]
  have h := hh i
  unfold accepts at h
  unfold inward
  cases eq : u i with
  | none => rfl
  | some q =>
    have hz := h q eq
    subst q
    simp only [parity,face,flip,Option.isSome_some,if_true]
    cases (F i).2.1 <;> cases (F i).2.2 <;> cases b <;> cases d.sign i <;> rfl

end Radius
end
end Profiles
