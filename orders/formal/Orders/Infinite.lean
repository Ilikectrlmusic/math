import Mathlib.SetTheory.Cardinal.Arithmetic
import Mathlib.Data.Prod.Lex

/-!
For any infinite indexing set I, a family of orders indexed by I
can be dense for finite restrictions on X iff X embeds in the I-cube.
This is density in the finite-coordinate topology on relations.
-/
namespace Profiles.InfiniteOrders
open Finset Cardinal
open scoped Classical
noncomputable section
universe u v
variable {I X : Type u}

def before (o : LinearOrder X) (x y : X) := o.lt x y

def Dense (d : I → LinearOrder X) : Prop :=
  ∀ (s : Finset X) (o : LinearOrder X), ∃ i, ∀ x∈s, ∀ y∈s, before o x y ↔ before (d i) x y

def Separates {I : Type v} (d : I → LinearOrder X) : Prop :=
  ∀ x y a b : X, x≠y → a≠b → (∀ i, before (d i) x y ↔ before (d i) a b) → x=a ∧ y=b

def byScore (f : X → ℕ) : LinearOrder X :=
  letI := linearOrderOfSTO (WellOrderingRel (α:=X))
  LinearOrder.lift' (fun x => toLex (f x,x))
    (fun _ _ h => congrArg Prod.snd (toLex.injective h))

theorem byScore_lt {f : X → ℕ} {x y : X} (h : f x < f y) :
    before (byScore f) x y := by
  letI := linearOrderOfSTO (WellOrderingRel (α:=X))
  exact Prod.Lex.toLex_lt_toLex.mpr (.inl h)

lemma order_asymm (o : LinearOrder X) {x y : X} (e : before o x y) :
    ¬ before o y x := by
  letI := o
  exact lt_asymm e

lemma dense_separates {d : I → LinearOrder X} (h : Dense d) : Separates d := by
  intro x y a b ne nf same
  have forbid (f : X → ℕ) (xy : f x<f y) (ba : f b<f a) : False := by
    obtain ⟨i,t⟩ := h {x,y,a,b} (byScore f)
    have fa := (t x (by simp) y (by simp)).mp (byScore_lt xy)
    have fb := (t b (by simp) a (by simp)).mp (byScore_lt ba)
    exact order_asymm (d i) fb ((same i).mp fa)
  by_cases hx : x=a
  · refine ⟨hx,?_⟩
    by_contra hy
    subst a
    apply forbid (fun t => if t=b then 0 else if t=y then 2 else 1)
    · simp [ne,nf,hy]
    · simp [ne,nf]
  · exfalso
    apply forbid (fun t => if t=x then 0 else if t=a then 2 else 1)
    · by_cases hy : y=a <;> simp [Ne.symm ne,Ne.symm hx,hy]
    · by_cases hb : b=x <;> simp [Ne.symm hx,Ne.symm nf,hb]

lemma separates_embed [Nontrivial X] {d : I → LinearOrder X} (h : Separates d) :
    Nonempty (X ↪ (I → Bool)) := by
  choose y hy using (fun x : X => exists_ne x)
  let f (x : X) (i : I) := decide (before (d i) x (y x))
  refine ⟨⟨f,?_⟩⟩
  intro x a eq
  have hs (i : I) : before (d i) x (y x) ↔ before (d i) a (y a) := by
    simpa only [f,decide_eq_true_eq] using Bool.eq_iff_iff.mp (congrFun eq i)
  exact (h _ _ _ _ (Ne.symm (hy _)) (Ne.symm (hy _)) hs).1

abbrev Packet (I : Type u) := Finset I × Finset (Finset I × ℕ)

lemma packet_size (I : Type u) [Infinite I] : #(Packet I) = #I := by
  haveI : Infinite (Finset I) := Infinite.of_injective (fun i : I => ({i} : Finset I))
    (by intro x y e; simpa using e)
  haveI : Infinite (Finset I × ℕ) := Infinite.of_injective (fun s : Finset I => (s,0))
    (by intro x y e; exact congrArg Prod.fst e)
  simp only [Packet,mk_prod,lift_id,lift_id'.{0,u},mk_finset_of_infinite,mk_nat,lift_aleph0]
  rw [mul_aleph0_eq (aleph0_le_mk I),mul_eq_self (aleph0_le_mk I)]

def trace (e : X ↪ (I → Bool)) (s : Finset I) (x : X) :=
  s.filter (fun i => e x i=true)

lemma separates_finite (e : X ↪ (I → Bool)) (s : Finset X) :
    ∃ u : Finset I, Set.InjOn (trace e u) ↑s := by
  have chooseCoord (p : ↥s.offDiag) : ∃ i, e p.val.1 i ≠ e p.val.2 i := by
    by_contra! h
    exact (mem_offDiag.mp p.property).2.2 (e.injective (funext h))
  choose coord hc using chooseCoord
  let u := univ.image coord
  refine ⟨u,?_⟩
  intro x hx y hy eq
  by_contra ne
  let p : ↥s.offDiag := ⟨(x,y),mem_offDiag.mpr ⟨hx,hy,ne⟩⟩
  have mem : coord p ∈ u := mem_image.mpr ⟨p,mem_univ _,rfl⟩
  have same : coord p ∈ trace e u x ↔ coord p ∈ trace e u y := by rw [eq]
  simp only [trace,mem_filter,mem,true_and] at same
  exact hc p (Bool.eq_iff_iff.mpr same)

def score (e : X ↪ (I → Bool)) (w : Packet I) (x : X) : ℕ :=
  if h : ∃ a, (trace e w.1 x,a) ∈ w.2 then h.choose else 0

theorem realizes (e : X ↪ (I → Bool)) (s : Finset X) (f : X → ℕ) :
    ∃ w : Packet I, ∀ x∈s, score e w x=f x := by
  obtain ⟨t,h⟩ := separates_finite e s
  let w : Packet I := (t,s.image (fun x => (trace e t x,f x)))
  refine ⟨w,?_⟩
  intro x hx
  have ex : ∃ a, (trace e w.1 x,a)∈w.2 := ⟨f x,mem_image.mpr ⟨x,hx,rfl⟩⟩
  rw [score,dif_pos ex]
  obtain ⟨y,hy,eq⟩ := mem_image.mp ex.choose_spec
  have hyx := h hy hx (congrArg Prod.fst eq)
  exact (show f y=ex.choose from congrArg Prod.snd eq).symm.trans (congrArg f hyx)

lemma rank_order (s : Finset X) (o : LinearOrder X) :
    ∃ f : X → ℕ, ∀ x∈s, ∀ y∈s, before o x y → f x < f y := by
  letI := o
  refine ⟨fun a => (s.filter (· < a)).card,?_⟩
  intro x hx y _ h
  change x<y at h
  apply card_lt_card
  apply (ssubset_iff_of_subset _).mpr
  · exact ⟨x,mem_filter.mpr ⟨hx,h⟩,by simp⟩
  · intro i hi
    exact mem_filter.mpr ⟨(mem_filter.mp hi).1,lt_trans (mem_filter.mp hi).2 h⟩

lemma well_byScore (f : X → ℕ) : WellFounded (before (byScore f)) := by
  have r : WellFounded (WellOrderingRel (α:=X)) := IsWellFounded.wf
  have t : WellFounded (fun a b : ℕ => a < b) := wellFounded_lt
  exact InvImage.wf (fun x => (f x,x)) (t.prod_lex r)

lemma embed_well_dense [Infinite I] (e : X ↪ (I → Bool)) :
    ∃ d : I → LinearOrder X, (∀ i, WellFounded (before (d i))) ∧ Dense d := by
  obtain ⟨g⟩ := Cardinal.eq.mp (packet_size I)
  let d (i : I) := byScore (score e (g.symm i))
  refine ⟨d,fun i => well_byScore _,?_⟩
  intro s o
  obtain ⟨f,h⟩ := rank_order s o
  obtain ⟨w,t⟩ := realizes e s f
  refine ⟨g w,?_⟩
  have forward (x) (hx : x∈s) (y) (hy : y∈s) (a : before o x y) :
      before (d (g w)) x y := by
    unfold d
    rw [Equiv.symm_apply_apply]
    exact byScore_lt (by rw [t x hx,t y hy]; exact h x hx y hy a)
  intro x hx y hy
  refine ⟨forward _ hx _ hy,?_⟩
  intro u
  letI := o
  rcases lt_trichotomy x y with a|a|a
  · exact a
  · subst y; exact (order_asymm _ u u).elim
  · exact (order_asymm _ u (forward _ hy _ hx a)).elim

lemma embed_dense [Infinite I] (e : X ↪ (I → Bool)) :
    ∃ d : I → LinearOrder X, Dense d := by
  obtain ⟨d,_,h⟩ := embed_well_dense e
  exact ⟨d,h⟩

theorem dense_iff (X I : Type u) [Nontrivial X] [Infinite I] :
    (∃ d : I → LinearOrder X, Dense d) ↔ Nonempty (X ↪ (I → Bool)) :=
  ⟨fun ⟨_,h⟩ => separates_embed (dense_separates h), fun ⟨e⟩ => embed_dense e⟩

theorem separates_iff (X I : Type u) [Nontrivial X] [Infinite I] :
    (∃ d : I → LinearOrder X, Separates d) ↔ Nonempty (X ↪ (I → Bool)) := by
  refine ⟨fun ⟨_,h⟩ => separates_embed h,?_⟩
  intro e
  obtain ⟨d,h⟩ := (dense_iff X I).mpr e
  exact ⟨d,dense_separates h⟩

end
end Profiles.InfiniteOrders
