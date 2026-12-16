import Orders.Matching

namespace Profiles
open Finset
open scoped Classical
noncomputable section
variable {X C : Type} {k : ℕ}

abbrev slots (H : Finset C) := H ×ˢ (univ : Finset Tail)
theorem card_slots (H : Finset C) : (slots H).card=4*H.card := by
  simp [slots,mul_comm]

namespace Stage
variable [Fintype X] [Fintype C] {d : Display (Option X) C k} {H : Finset C}
    (g : Stage d H)
include g

lemma double_balance {N : Finset (Next C)} (h : N.card + Fintype.card X=4*H.card) :
    Fintype.card (X×Bool) * Fintype.card (X×Bool) + 2*N.card =
      Fintype.card (X×Bool) + 2*Fintype.card (Next C) := by
  simp only [Next,Tail,Fintype.card_prod,Fintype.card_bool]
  nlinarith [g.balance]

theorem up_weak (l : Fintype.card X ≤ 4*H.card) (h : 2*H.card < Fintype.card X) :
    Achieved (k+2) := by
  have hne : H.Nonempty := card_pos.mp g.pos
  obtain ⟨w,hw⟩ := hne
  let pick (c : H) := Classical.choose (g.reserve c c.property)
  have hp (c : H) : d.edge (pick c) = c := Classical.choose_spec (g.reserve c c.property)
  let J : H × Bool → Next C := fun x => (x.1.val,x.2,!(d.sign (pick x.1)))
  let R := univ.image J
  have hj : Function.Injective J := by
    rintro ⟨i,b⟩ ⟨j,t⟩ eq
    exact Prod.ext (Subtype.ext (congrArg Prod.fst eq)) (congrArg (fun x => x.2.1) eq)
  have hR : R ⊆ slots H := image_subset_iff.mpr fun x _ =>
    mem_product.mpr ⟨x.1.property,mem_univ _⟩
  have cr : R.card = 2*H.card := by
    unfold R
    rw [card_image_of_injective _ hj]
    simp [mul_comm]
  have ts := card_sdiff_add_card_eq_card hR
  rw [cr,card_slots] at ts
  obtain ⟨T,ht,hT,ct⟩ := exists_subsuperset_card_eq (n:=Fintype.card X)
    (sdiff_subset (s:=slots H) (t:=R)) (by omega) (by rw [card_slots]; exact l)
  obtain ⟨F,hF⟩ := assign_exact (X:=X) T ct
  let N := slots H \ T
  have hn : N.card + Fintype.card X=4*H.card := by
    have := card_sdiff_add_card_eq_card hT
    rwa [ct,card_slots] at this
  let r := makeRadius (fun _ : X => false)
  let a := r.small false F w d
  refine ⟨X × Bool,Next C,inferInstance,inferInstance,a,N,⟨by omega,?_,g.double_balance hn,?_,?_,?_,?_⟩⟩
  · simp only [Fintype.card_prod,Fintype.card_bool]; have := g.large; omega
  · simp only [Fintype.card_prod,Fintype.card_bool]; omega
  · rintro ⟨c,t⟩ hc
    by_cases old : c∈H
    · have ht' : (c,t)∈T := by
        by_contra ha; exact hc (mem_sdiff.mpr ⟨mem_product.mpr ⟨old,mem_univ _⟩,ha⟩)
      obtain ⟨x,hx⟩ := hF _ ht'
      rw [← hx]; exact r.local_hit false F w d x
    · exact r.inherited false F w d _ (g.cover _ old)
  · intro c hc
    have hit : c∈R := by
      by_contra h'
      exact (mem_sdiff.mp hc).2 (ht (mem_sdiff.mpr ⟨(mem_sdiff.mp hc).1,h'⟩))
    obtain ⟨⟨i,b⟩,_,rfl⟩ := mem_image.mp hit
    obtain ⟨e,he⟩ := r.weak F w d (pick i) b rfl
    exact ⟨(pick i,e),he.trans (by simp [J,hp])⟩
  · simp only [Fintype.card_prod,Fintype.card_bool]
    intro hl; omega

end Stage
end
end Profiles
