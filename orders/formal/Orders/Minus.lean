import Orders.Weak

namespace Profiles
open Finset
open scoped Classical
noncomputable section
variable {X C : Type} {k : ℕ}

abbrev Rest (x : X) := {i : X // i ≠ x}
def restore (x : X) (i : Option (Rest x)) := i.elim x Subtype.val

lemma restore_inj (x : X) : Function.Injective (restore x) := by
  rintro (_ | ⟨i,hi⟩) (_ | ⟨j,hj⟩) eq
  · rfl
  · exact False.elim (hj eq.symm)
  · exact False.elim (hi eq)
  · exact congrArg some (Subtype.ext eq)

def underlying (x : Option (X×Bool)) := x.map Prod.fst

lemma triples {i j l : Option (X×Bool)}
    (a : underlying i = underlying j) (b : underlying i=underlying l) :
    i=j ∨ i=l ∨ j=l := by
  rcases i with _|⟨i,e⟩ <;> rcases j with _|⟨j,f⟩ <;> rcases l with _|⟨l,g⟩ <;>
    simp_all [underlying]
  cases e <;> cases f <;> cases g <;> simp

theorem minus_aux [Fintype X] [Fintype C] {d : Display (Option X) C k}
    {H : Finset C} (hd : 0<k) (pos : 0<H.card)
    (bal : (Fintype.card X+1)*(Fintype.card X+1) + 2*H.card =
       Fintype.card X+1 + 2*Fintype.card C)
    (lt : 4*H.card < Fintype.card X+1)
    (inj : Function.Injective d.edge)
    (miss : ∀ i, d.edge i ∉ H)
    (orig : ∀ c, c ∉ H → d.core.hits c ∨ ∃ i, d.edge i=c) : Achieved (k+2) := by
  obtain ⟨w,hw⟩ := card_pos.mp pos
  let wc : Next C := (w,false,false)
  let J (i : X×Bool) : Next C := (d.edge i.1,!(d.sign i.1),i.2)
  let skip (i : X) := (i,d.sign i)
  have jinj : Function.Injective J := by
    rintro ⟨i,b⟩ ⟨t,a⟩ e
    exact Prod.ext (inj (congrArg Prod.fst e)) (congrArg (fun x => x.2.2) e)
  have sinj : Function.Injective skip := fun _ _ e => congrArg Prod.fst e
  have jw (i : X×Bool) : J i ≠ wc := by
    intro h; exact miss i.1 ((show d.edge i.1=w from congrArg Prod.fst h).symm ▸ hw)
  obtain ⟨U,_,cu⟩ := exists_subset_card_eq
    (s:=(univ : Finset X)) (n:=Fintype.card X+1-4*H.card) (by rw [card_univ]; omega)
  let K := U.image skip
  let V := univ \ K
  let T := (slots H).erase wc ∪ K.image J
  let N := insert wc (V.image J)
  have ks : K.card = Fintype.card X+1-4*H.card := (card_image_of_injective _ sinj).trans cu
  have hwc : wc ∈ slots H := mem_product.mpr ⟨hw,mem_univ _⟩
  have ds : Disjoint ((slots H).erase wc) (K.image J) := by
    apply disjoint_left.mpr
    intro c hc hk
    obtain ⟨i,_,rfl⟩ := mem_image.mp hk
    exact miss i.1 (mem_product.mp (mem_erase.mp hc).2).1
  have ct : T.card=Fintype.card X := by
    unfold T
    rw [card_union_of_disjoint ds,card_image_of_injective _ jinj,ks,card_erase_of_mem hwc,card_slots]
    omega
  have cn : N.card+1=Fintype.card X+1+4*H.card := by
    have n : wc∉V.image J := by simp [jw]
    unfold N V at *
    rw [card_insert_of_not_mem n,card_image_of_injective _ jinj,card_sdiff (subset_univ K),ks,
      card_univ,Fintype.card_prod,Fintype.card_bool]
    omega
  obtain ⟨F,hF⟩ := assign_exact (X:=X) T ct
  let z (i : X) := decide (i∉U)
  let r := makeRadius z
  let a := r.big true F w d
  have kw (i : X) (b : Bool) : (i,b)∈K ↔ i∈U ∧ b=d.sign i := by
    simp [K,skip,eq_comm]
  have edge0 : a.edge none=wc :=
    (Display.col_comm _ _ _).trans (r.split_pair F w d)
  have edge (i : X) (b : Bool) : a.edge (some (i,b)) =
      J (i,if z i then flip (d.sign i) (F i).2.2 b else !(d.sign i)) :=
    r.second F w d i b
  have side (i : X) (b : Bool) : a.sign (some (i,b))=d.sign i := r.side true F w d i true b
  have own (i j : Option (X×Bool)) (e : a.edge i=a.edge j) :
      underlying i=underlying j := by
    rcases i with _|⟨i,b⟩ <;> rcases j with _|⟨j,c⟩
    · rfl
    · rw [edge0,edge] at e; exact (jw _ e.symm).elim
    · rw [edge,edge0] at e; exact (jw _ e).elim
    · rw [edge,edge] at e
      exact congrArg some (inj (congrArg Prod.fst e))
  refine ⟨Option (X×Bool),Next C,inferInstance,inferInstance,a,N,
    ⟨by omega,?_,?_,?_,?_,?_,?_⟩⟩
  · simp only [Fintype.card_option,Fintype.card_prod,Fintype.card_bool]; omega
  · simp only [Next,Tail,Fintype.card_option,Fintype.card_prod,Fintype.card_bool]
    nlinarith
  · simp only [Fintype.card_option,Fintype.card_prod,Fintype.card_bool]; omega
  · rintro ⟨c,t,b⟩ hn
    have localH (h : (c,t,b)∈T) : a.core.hits (c,t,b) := by
      obtain ⟨x,hx⟩ := hF _ h
      rw [← hx]
      exact r.from_small true F w d (r.local_hit true F w d x)
    by_cases hh : c∈H
    · exact localH (mem_union_left _ (mem_erase.mpr
        ⟨fun h => hn (mem_insert.mpr (.inl h)),mem_product.mpr ⟨hh,mem_univ _⟩⟩))
    rcases orig c hh with hit|⟨i,ei⟩
    · exact r.from_small true F w d (r.inherited true F w d _ hit)
    subst c
    by_cases e : t=d.sign i
    · apply r.from_edge true F w d
      refine ⟨(i,flip (d.sign i) (F i).2.2 b),?_⟩
      change (r.drawing true F w d).col (aux false) (cp i _) = _
      rw [r.first,flip_id,e]
    · have et : t= !(d.sign i) := Bool.eq_not_of_ne e
      have h : (i,b)∈K := by
        by_contra he
        apply hn
        exact mem_insert.mpr (.inr (mem_image.mpr
          ⟨(i,b),mem_sdiff.mpr ⟨mem_univ _,he⟩,by simp [J,et]⟩))
      exact localH (mem_union_right _ (mem_image.mpr ⟨(i,b),h,by simp [J,et]⟩))
  · intro c hc
    rcases mem_insert.mp hc with eq|hit
    · exact ⟨none,edge0.trans eq.symm⟩
    obtain ⟨⟨i,b⟩,hv,rfl⟩ := mem_image.mp hit
    have hk := (mem_sdiff.mp hv).2
    rw [kw] at hk
    by_cases h : i ∈ U
    · have eq : b= !(d.sign i) := Bool.eq_not_of_ne (fun eq => hk ⟨h,eq⟩)
      exact ⟨some (i,false),by rw [edge]; simp [z,h,eq]⟩
    · exact ⟨some (i,flip (d.sign i) (F i).2.2 b),by rw [edge]; simp [z,h,flip_id]⟩
  · intro _
    refine ⟨?_,?_,fun i j l e f => triples (own i j e) (own i l f)⟩
    · rintro (_ | ⟨i,b⟩)
      · rw [edge0]; exact mem_insert_self _ _
      rw [edge]
      apply mem_insert.mpr
      refine .inr (mem_image.mpr ⟨_,mem_sdiff.mpr ⟨mem_univ _,?_⟩,rfl⟩)
      rw [kw]
      rintro ⟨hi,e⟩
      simp [z,hi] at e
    · intro i j e
      have h := own i j e
      rcases i with _|⟨i,b⟩ <;> rcases j with _|⟨j,c⟩ <;> simp [underlying] at h
      · rfl
      · rw [side,side,h]

namespace Stage
variable [Fintype X] [Fintype C] {d : Display (Option X) C k} {H : Finset C}
    (g : Stage d H)
include g

theorem up_minus (lt : 4*H.card < Fintype.card X) : Achieved (k+2) := by
  obtain ⟨x⟩ := Fintype.card_pos_iff.mp (show Fintype.card X > 0 from lt_of_lt_of_le (by decide) g.large)
  let e := d.core.pull (restore x) (restore_inj x)
  have hr : Fintype.card (Rest x)+1 = Fintype.card X := by
    unfold Rest
    rw [Fintype.card_subtype_compl (fun i => i=x),Fintype.card_subtype_eq]
    have := g.large
    omega
  apply minus_aux (d:=e) g.dim g.pos (by rw [hr]; exact g.balance) (by rwa [hr])
  · intro i j eq
    rcases g.ordered (Ne.symm i.property) (Ne.symm j.property) eq with ⟨_,b⟩|⟨_,b⟩
    · exact Subtype.ext b
    · exact (i.property b).elim
  · intro i; exact g.nohole (Ne.symm i.property)
  · intro c hc
    obtain ⟨i,j,ne,he⟩ := g.cover c hc
    by_cases hi : i=x
    · subst i; exact .inr ⟨⟨j,Ne.symm ne⟩,he⟩
    by_cases hj : j=x
    · subst j; exact .inr ⟨⟨i,ne⟩,(d.core.col_comm _ _).trans he⟩
    exact .inl ⟨⟨i,hi⟩,⟨j,hj⟩,fun e' => ne (congrArg Subtype.val e'),he⟩

end Stage
end
end Profiles
