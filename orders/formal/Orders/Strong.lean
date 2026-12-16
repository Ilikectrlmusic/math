import Orders.Edges

namespace Profiles
open Finset
open scoped Classical
noncomputable section

variable {X C : Type} {k : ℕ} {H : Finset C} {d : Display (Option X) C k}

lemma Representatives.sub_slots (t : Representatives H d) (A B : Finset C) :
    t.available A B ⊆ slots H := by
  rintro ⟨c,a,b⟩ m
  exact mem_product.mpr ⟨((t.in_slot a b c).mp m).1,mem_univ _⟩

lemma before_opposite (t : Representatives H d) (F : X → Next C) (w : C)
    (r : Radius X (inward (t.demand t.D t.D))) (c : Next C)
    (m : c∈t.available t.D t.D) :
    ∃ i, (r.big false F w d).edge i=c := by
  rcases c with ⟨c,a,b⟩
  obtain ⟨hc,eb,out⟩ := (t.in_slot a b c).mp m
  simp only [ite_self] at out
  have hh := t.forced₀ (Subset.refl t.D) (Subset.refl t.D) hc
  rw [if_neg out] at hh
  have hz : inward (t.demand t.D t.D) (t.f c)=false := by rw [inward,hh]; rfl
  refine ⟨some (t.f c,flip (d.sign (t.f c)) (F (t.f c)).2.1 a),?_⟩
  change (r.drawing false F w d).col (aux true) (cp (t.f c) _) = _
  rw [r.opposite F w d hz,flip_id,t.first c hc,eb]

namespace Stage
variable [Fintype X] [Fintype C] (g : Stage d H)
include g

theorem up_middle (lo : 2*H.card ≥ Fintype.card X) (hi : 4*H.card < 3*Fintype.card X) :
    Achieved (k+2) := by
  obtain ⟨t,td⟩ := reps g lo
  obtain ⟨w,_⟩ := card_pos.mp g.pos
  let q := 2*H.card - Fintype.card X
  obtain ⟨A,ha,ca⟩ := exists_subset_card_eq (s:=t.D) (n:=(q+1)/2) (by unfold q; omega)
  obtain ⟨B,hb,cb⟩ := exists_subset_card_eq (s:=A) (n:=q/2) (by omega)
  have hs := t.stocks ha hb
  have hn := t.needs ha hb
  let T := t.available A B
  let u := t.demand A B
  have cs : T.card=Fintype.card X := by
    have := hs.2.2
    unfold T
    unfold q at *
    omega
  have req (b : Bool) : (need u b).card ≤ (stock T b).card := by
    have h := g.bound
    unfold u T
    unfold q at *
    cases b <;> omega
  obtain ⟨F,ok,hF⟩ := match_all u T cs req
  let r := makeRadius (inward u)
  let a := r.small false F w d
  let N := slots H \ T
  have cn : N.card + Fintype.card X = 4*H.card := by
    have hh := card_sdiff_add_card_eq_card (t.sub_slots A B)
    change N.card + T.card = (slots H).card at hh
    rwa [cs,card_slots] at hh
  refine ⟨X×Bool,Next C,inferInstance,inferInstance,a,N,⟨by omega,?_,g.double_balance cn,?_,?_,?_,?_⟩⟩
  · simp only [Fintype.card_prod,Fintype.card_bool]; have := g.large; omega
  · simp only [Fintype.card_prod,Fintype.card_bool]; omega
  · rintro ⟨c,v⟩ hc
    by_cases old : c∈H
    · have ht : (c,v)∈T := by
        by_contra h; exact hc (mem_sdiff.mpr ⟨mem_product.mpr ⟨old,mem_univ _⟩,h⟩)
      obtain ⟨x,hx⟩ := hF _ ht
      rw [← hx]; exact r.local_hit false F w d x
    · exact r.inherited false F w d _ (g.cover _ old)
  · rintro ⟨c,e,f⟩ hc
    have m : c∈H := (mem_product.mp (mem_sdiff.mp hc).1).1
    exact (can_iff r w ok _).mp ((t.can_comp ha hb c e f m).mpr (mem_sdiff.mp hc).2)
  · intro _
    apply rich_transfer r w ok t.rich
    rintro ⟨c,e,f⟩ h
    have m : c∈H := by
      obtain ⟨i,b,hi⟩ := h
      exact (show d.edge i=c from congrArg Prod.fst hi) ▸ t.rich.1 i
    exact mem_sdiff.mpr ⟨mem_product.mpr ⟨m,mem_univ _⟩,(t.can_comp ha hb c e f m).mp h⟩

theorem up_plus (lo : 3*Fintype.card X ≤ 4*H.card) : Achieved (k+2) := by
  obtain ⟨t,td⟩ := reps g (by omega)
  obtain ⟨w,_⟩ := card_pos.mp g.pos
  have ha : t.D ⊆ t.D := Subset.refl _
  have hs := t.stocks ha ha
  have hn := t.needs ha ha
  let T := t.available t.D t.D
  let u := t.demand t.D t.D
  have cs : T.card=4*H.card-2*Fintype.card X := by
    have := hs.2.2
    unfold T
    omega
  have req (b : Bool) : (need u b).card ≤ (stock T b).card := by
    unfold u T
    cases b <;> omega
  obtain ⟨F,inj,tf,ok⟩ := match_parity u T (by omega) req
  let r := makeRadius (inward u)
  let a := r.big false F w d
  let N := T \ univ.image F
  have cn : N.card + 3*Fintype.card X = 4*H.card := by
    have hh := card_sdiff_add_card_eq_card
      (show univ.image F ⊆ T from image_subset_iff.mpr (fun _ _ => tf _))
    rw [card_image_of_injective _ inj,card_univ] at hh
    unfold N; omega
  have h := g.bound
  refine ⟨Option (X×Bool),Next C,inferInstance,inferInstance,a,N,⟨by omega,?_,?_,?_,?_,?_,?_⟩⟩
  · simp only [Fintype.card_option,Fintype.card_prod,Fintype.card_bool]; omega
  · simp only [Next,Tail,Fintype.card_option,Fintype.card_prod,Fintype.card_bool]
    nlinarith [g.balance]
  · simp only [Fintype.card_option,Fintype.card_prod,Fintype.card_bool]; omega
  · rintro ⟨c,i,j⟩ hc
    by_cases old : c∈H
    · by_cases ht : (c,i,j)∈T
      · have hit : (c,i,j) ∈ univ.image F :=
          by by_contra ne; exact hc (mem_sdiff.mpr ⟨ht,ne⟩)
        obtain ⟨x,_,e⟩ := mem_image.mp hit
        rw [← e]
        exact r.from_small false F w d (r.local_hit false F w d x)
      · exact r.from_edge false F w d
          ((can_iff r w ok _).mp ((t.can_comp ha ha c i j old).mpr ht))
    · exact r.from_small false F w d (r.inherited false F w d _ (g.cover _ old))
  · intro c hc
    exact before_opposite t F w r c (mem_sdiff.mp hc).1
  · simp only [Fintype.card_option,Fintype.card_prod,Fintype.card_bool]
    intro; omega

theorem up (m : Fintype.card X ≤ 4*H.card) : Achieved (k+2) := by
  by_cases lo : 2*H.card < Fintype.card X
  · exact g.up_weak m lo
  by_cases hi : 4*H.card < 3*Fintype.card X
  · exact g.up_middle (by omega) hi
  exact g.up_plus (by omega)

end Stage
end
end Profiles
