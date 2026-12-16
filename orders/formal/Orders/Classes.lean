import Orders.Weak

namespace Profiles
open Finset
open scoped Classical
noncomputable section

variable {X C : Type} {k : ℕ}

/-- A representative for each missing colour, and a second
representative for the colours that occur twice. -/
structure Representatives (H : Finset C) (d : Display (Option X) C k) where
  D : Finset C
  f : C → X
  g : C → X
  sub : D ⊆ H
  first : ∀ c∈H, d.edge (f c) = c
  second : ∀ c∈D, d.edge (g c) = c
  diff : ∀ c∈D, f c ≠ g c
  rich : Rich H d.edge d.sign

theorem reps [Fintype X] [Fintype C] {H : Finset C} {d : Display (Option X) C k}
    (h : Stage d H) (hr : 2*H.card ≥ Fintype.card X) :
    ∃ t : Representatives H d, t.D.card + H.card = Fintype.card X := by
  have : Nonempty X := Fintype.card_pos_iff.mp (lt_of_lt_of_le (by decide) h.large)
  let f := Function.invFunOn d.edge Set.univ
  have hf (c) (hc : c∈H) : d.edge (f c) = c := by
    apply Function.invFunOn_eq
    obtain ⟨i,e⟩ := h.reserve c hc
    exact ⟨i,Set.mem_univ _,e⟩
  have fi : Set.InjOn f ↑H := by
    intro i hi j hj eq
    rw [← hf i hi,← hf j hj,eq]
  let U := univ \ H.image f
  let D := U.image d.edge
  let g := Function.invFunOn d.edge ↑U
  have hg (c) (hc : c∈D) : g c ∈ U ∧ d.edge (g c) = c :=
    Function.invFunOn_pos (mem_image.mp hc)
  have rich := h.strong hr
  have hs : D ⊆ H := image_subset_iff.mpr fun i _ => rich.1 i
  have n (c) (hc : c∈H) (i) (hi : i∈U) : f c ≠ i :=
    fun eq => (mem_sdiff.mp hi).2 (mem_image.mpr ⟨c,hc,eq⟩)
  have ui : Set.InjOn d.edge ↑U := by
    intro i hi j hj e
    have hu := rich.1 i
    have ht := hf _ hu
    exact (rich.2.2 (f (d.edge i)) i j ht (ht.trans e)).resolve_left (n _ hu i hi)
      |>.resolve_left (n _ hu j hj)
  refine ⟨⟨D,f,g,hs,hf,fun c hc => (hg c hc).2,
    fun c hc => n c (hs hc) _ (hg c hc).1,rich⟩,?_⟩
  change D.card+H.card=_
  unfold D
  rw [card_image_of_injOn ui]
  simpa only [card_image_of_injOn fi,card_univ] using
    card_sdiff_add_card_eq_card (subset_univ (H.image f))

namespace Representatives
variable {H : Finset C} {d : Display (Option X) C k}
    (t : Representatives H d)

lemma in_first {A : Finset C} (ha : A ⊆ H) (i : X) :
    i∈A.image t.f ↔ d.edge i ∈ A ∧ i=t.f (d.edge i) := by
  constructor
  · intro h
    obtain ⟨c,hc,rfl⟩ := mem_image.mp h
    rw [t.first c (ha hc)]
    exact ⟨hc,rfl⟩
  · rintro ⟨h,r⟩; exact mem_image.mpr ⟨_,h,r.symm⟩

lemma in_second {B : Finset C} (hb : B ⊆ t.D) (i : X) :
    i∈B.image t.g ↔ d.edge i ∈ B ∧ i=t.g (d.edge i) := by
  constructor
  · intro h
    obtain ⟨c,hc,rfl⟩ := mem_image.mp h
    rw [t.second c (hb hc)]
    exact ⟨hc,rfl⟩
  · rintro ⟨h,r⟩; exact mem_image.mpr ⟨_,h,r.symm⟩

def demand (A B : Finset C) (i : X) : Request :=
  if i∈A.image t.f then some false else if i∈B.image t.g then some true else none

lemma sep {A B : Finset C} (ha : A ⊆ t.D) (hb : B ⊆ A) {i : X}
    (h : i∈B.image t.g) : i∉A.image t.f := by
  obtain ⟨c,hc,rfl⟩ := mem_image.mp h
  rw [t.in_first (ha.trans t.sub),t.second _ (ha (hb hc))]
  exact fun q => t.diff _ (ha (hb hc)) q.2.symm

lemma needs [Fintype X] {A B : Finset C} (ha : A⊆t.D) (hb : B⊆A) :
    (need (t.demand A B) false).card=A.card ∧ (need (t.demand A B) true).card=B.card := by
  have a : need (t.demand A B) false = A.image t.f := by
    ext i
    simp only [need,mem_filter,mem_univ,true_and,demand]
    split_ifs <;> simp_all only [not_true_eq_false,Option.some.injEq,Bool.true_eq_false,
      reduceCtorEq]
  have b : need (t.demand A B) true = B.image t.g := by
    ext i
    simp only [need,mem_filter,mem_univ,true_and,demand]
    by_cases h : i∈B.image t.g
    · rw [if_neg (t.sep ha hb h),if_pos h]
      exact iff_of_true rfl h
    rw [if_neg h]
    split <;> exact iff_of_false (by simp) h
  rw [a,b]
  constructor
  · apply card_image_of_injOn
    intro i hi j hj eq
    rw [← t.first i (t.sub (ha hi)),← t.first j (t.sub (ha hj)),eq]
  · apply card_image_of_injOn
    intro i hi j hj eq
    rw [← t.second i (ha (hb hi)),← t.second j (ha (hb hj)),eq]

def slot (b : Bool) (c : C) : Next C :=
  (c,b ^^ d.sign (t.f c),d.sign (t.f c))

def available (A B : Finset C) : Finset (Next C) :=
  (H \ A).image (t.slot false) ∪ (H \ B).image (t.slot true)

lemma slot_inj (b : Bool) : Function.Injective (t.slot b) :=
  fun _ _ h => congrArg Prod.fst h

lemma slot_parity (b : Bool) (c : C) : parity (t.slot b c).2=b := by
  simp [parity,slot]

lemma stocks {A B : Finset C} (ha : A⊆t.D) (hb : B⊆A) :
    (stock (t.available A B) false).card + A.card=H.card ∧
    (stock (t.available A B) true).card + B.card=H.card ∧
    (t.available A B).card + A.card + B.card=2*H.card := by
  have u : A⊆H := ha.trans t.sub
  have v : B⊆H := hb.trans u
  have filtereq (b : Bool) :
      stock (t.available A B) b = (H \ (if b then B else A)).image (t.slot b) := by
    ext i
    simp only [stock,available,mem_filter,mem_union,mem_image]
    constructor
    · rintro ⟨(⟨c,h,rfl⟩ | ⟨c,h,rfl⟩),e⟩ <;> rw [slot_parity] at e <;>
        subst b <;> exact ⟨c,h,rfl⟩
    · rintro ⟨c,h,rfl⟩
      exact ⟨by cases b; exact Or.inl ⟨c,h,rfl⟩; exact Or.inr ⟨c,h,rfl⟩,t.slot_parity b c⟩
  have a : (stock (t.available A B) false).card+A.card=H.card := by
    rw [filtereq,card_image_of_injective _ (t.slot_inj false)]
    exact card_sdiff_add_card_eq_card u
  have b : (stock (t.available A B) true).card+B.card=H.card := by
    rw [filtereq,card_image_of_injective _ (t.slot_inj true)]
    exact card_sdiff_add_card_eq_card v
  refine ⟨a,b,?_⟩
  have e : (stock (t.available A B) false).card + (stock (t.available A B) true).card =
      (t.available A B).card := by
    simpa [stock] using filter_card_add_filter_neg_card_eq_card (s:=t.available A B)
      (fun c => parity c.2=false)
  omega

end Representatives
end
end Profiles
