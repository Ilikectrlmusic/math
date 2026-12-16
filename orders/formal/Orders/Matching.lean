import Orders.Stage

namespace Profiles
open Finset
open scoped Classical
noncomputable section
variable {X C Y : Type}

lemma assign_exact [Fintype X] (T : Finset Y) (eq : T.card=Fintype.card X) :
    ∃ F : X → Y, ∀ y ∈ T, ∃ x, F x=y := by
  let e := Fintype.equivOfCardEq (α:=X) (β:=T) (by simp [eq])
  refine ⟨fun x => e x,?_⟩
  intro y hy
  exact ⟨e.symm ⟨y,hy⟩,by simp⟩

def need [Fintype X] (u : X → Request) (b : Bool) : Finset X :=
  univ.filter (fun x => u x = some b)
def stock (T : Finset (Next C)) (b : Bool) : Finset (Next C) :=
  T.filter (fun c => parity c.2=b)

lemma match_parity [Fintype X] (u : X → Request) (T : Finset (Next C))
    (size : Fintype.card X ≤ T.card) (req : ∀ b, (need u b).card ≤ (stock T b).card) :
    ∃ F : X → Next C, Function.Injective F ∧ (∀ x, F x ∈ T) ∧
      ∀ x, accepts (u x) (F x).2 := by
  let A := need u false
  let B := need u true
  let E := stock T false
  let O := stock T true
  have hz : E.card + O.card=T.card := by
    have h : O=T.filter (fun v => ¬parity v.2=false) := by ext; simp [O,stock]
    rw [h]; exact filter_card_add_filter_neg_card_eq_card (s:=T) _
  have ds : A ⊆ univ \ B := by
    intro i hi
    have a : u i = some false := (mem_filter.mp hi).2
    simp [B,need,a]
  have he : A.card ≤ E.card := req false
  have ho : B.card ≤ O.card := req true
  have hs := card_le_card ds
  rw [card_sdiff (subset_univ B), card_univ] at hs
  let k := max A.card (Fintype.card X - O.card)
  have h1 : k ≤ E.card := by unfold k; omega
  have h2 : k ≤ (univ \ B).card := by
    rw [card_sdiff (subset_univ B),card_univ]; unfold k; omega
  obtain ⟨U,ua,ub,uc⟩ := exists_subsuperset_card_eq (n:=k) ds (le_max_left _ _) h2
  let V := univ \ U
  have h3 : V.card ≤ O.card := by
    rw [show V = univ \ U from rfl,card_sdiff (subset_univ U),card_univ,uc]
    unfold k
    omega
  let e := Classical.choice (Function.Embedding.nonempty_of_card_le (α:=U) (β:=E) (by simpa only [Fintype.card_coe,uc] using h1))
  let o := Classical.choice (Function.Embedding.nonempty_of_card_le (α:=V) (β:=O) (by simpa using h3))
  have v (x : X) (h : x ∉ U) : x∈V := by simp [V,h]
  let F (x : X) := if h : x∈U then (e ⟨x,h⟩).val else (o ⟨x,v x h⟩).val
  have ef (x : X) (h : x ∈ U) : F x ∈ E := by
    simp only [F,dif_pos h]
    exact (e ⟨x,h⟩).property
  have of' (x : X) (h : x ∉ U) : F x ∈ O := by
    simp only [F,dif_neg h]
    exact (o ⟨x,v x h⟩).property
  have hf (x : X) : F x ∈ T ∧ (parity (F x).2=false ↔ x∈U) := by
    by_cases h : x∈U
    · obtain ⟨a,b⟩ := mem_filter.mp (ef x h)
      exact ⟨a,by simp [b,h]⟩
    · obtain ⟨a,b⟩ := mem_filter.mp (of' x h)
      exact ⟨a,by simp [b,h]⟩
  refine ⟨F,?_,fun x => (hf x).1,?_⟩
  · intro x y eq
    have iff : x∈U ↔ y∈U := by rw [← (hf x).2,eq,(hf y).2]
    by_cases h : x∈U
    · have i := iff.mp h
      simp only [F,dif_pos h,dif_pos i] at eq
      exact congrArg Subtype.val (e.injective (Subtype.ext eq))
    · have i := mt iff.mpr h
      simp only [F,dif_neg h,dif_neg i] at eq
      exact congrArg Subtype.val (o.injective (Subtype.ext eq))
  · intro x b hb
    cases b with
    | false => exact (hf x).2.mpr (ua (by simp [A,need,hb]))
    | true =>
      have h : x∉U := fun a => (mem_sdiff.mp (ub a)).2 (by simp [B,need,hb])
      exact (mem_filter.mp (of' x h)).2

lemma match_all [Fintype X] (u : X → Request) (T : Finset (Next C))
    (size : T.card=Fintype.card X) (req : ∀ b, (need u b).card ≤ (stock T b).card) :
    ∃ F : X → Next C, (∀ x, accepts (u x) (F x).2) ∧
      ∀ c ∈ T, ∃ x, F x=c := by
  obtain ⟨F,hj,ht,ha⟩ := match_parity u T size.ge req
  have eq : univ.image F = T :=
    eq_of_subset_of_card_le (image_subset_iff.mpr (fun _ _ => ht _))
      (by rw [card_image_of_injective _ hj,card_univ,size])
  refine ⟨F,ha,?_⟩
  rw [← eq]; simp

end
end Profiles
