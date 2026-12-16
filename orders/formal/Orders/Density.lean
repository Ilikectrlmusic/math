import Orders.Infinite
import Mathlib.Topology.Constructions

namespace Profiles.InfiniteOrders
open Cardinal
open scoped Classical
noncomputable section
universe u
variable {I X : Type u}

def relation (o : LinearOrder X) (p : X × X) : Bool :=
  decide (before o p.1 p.2)

/-- The product topology on characteristic functions of relations.
All diagonal coordinates have the same fixed value. -/
def DenseInProduct (d : I → LinearOrder X) : Prop :=
  ∀ o : LinearOrder X, relation o ∈ closure (Set.range (fun i => relation (d i)))

theorem closure_iff (d : I → LinearOrder X) : DenseInProduct d ↔ Dense d := by
  have cyl (o : LinearOrder X) :
      relation o ∈ closure (Set.range (fun i => relation (d i))) ↔
      ∀ s : Set (X × X), s.Finite → ∃ i, ∀ p∈s, relation (d i) p = relation o p := by
    have h := Filter.hasBasis_pi_pure (relation o)
    rw [mem_closure_iff_nhds_basis
      (show (nhds (relation o)).HasBasis _ _ from by
        rw [nhds_pi]
        simp only [nhds_discrete Bool]
        exact h)]
    constructor
    · intro g s hs
      obtain ⟨_,⟨i,rfl⟩,e⟩ := g s hs
      exact ⟨i,e⟩
    · intro g s hs
      obtain ⟨i,e⟩ := g s hs
      exact ⟨_,⟨i,rfl⟩,e⟩
  constructor
  · intro h s o
    obtain ⟨i,e⟩ := (cyl o).mp (h o) _ (s.finite_toSet.prod s.finite_toSet)
    refine ⟨i,?_⟩
    intro x hx y hy
    have t := Bool.eq_iff_iff.mp (e (x,y) ⟨hx,hy⟩).symm
    simpa only [relation, decide_eq_true_eq] using t
  · intro h o
    apply (cyl o).mpr
    intro s hs
    have fs := (hs.image Prod.fst).union (hs.image Prod.snd)
    obtain ⟨i,e⟩ := h fs.toFinset o
    refine ⟨i,?_⟩
    rintro ⟨x,y⟩ hm
    have xh : x∈fs.toFinset :=
      fs.mem_toFinset.mpr (.inl ⟨(x,y),hm,rfl⟩)
    have yh : y∈fs.toFinset :=
      fs.mem_toFinset.mpr (.inr ⟨(x,y),hm,rfl⟩)
    apply Bool.eq_iff_iff.mpr
    simpa only [relation,decide_eq_true_eq] using (e x xh y yh).symm

lemma cube_size (X I : Type u) : Nonempty (X ↪ (I → Bool)) ↔ #X ≤ 2 ^ #I := by
  rw [← Cardinal.le_def,mk_arrow,mk_bool]
  simp [lift_id'.{0,u}]

lemma index_inf [Infinite X] (e : X ↪ (I → Bool)) : Infinite I := by
  haveI := Classical.decEq I
  cases finite_or_infinite I with
  | inr h => exact h
  | inl h =>
    letI := Fintype.ofFinite I
    haveI : Finite X := Finite.of_injective e e.injective
    exact False.elim (not_finite X)

theorem product_density (X I : Type u) [Infinite X] :
    (∃ d : I → LinearOrder X, DenseInProduct d) ↔ #X ≤ 2 ^ #I := by
  rw [← cube_size]
  constructor
  · rintro ⟨d,h⟩
    exact separates_embed (dense_separates ((closure_iff d).mp h))
  · rintro ⟨e⟩
    letI := index_inf e
    obtain ⟨d,h⟩ := embed_dense e
    exact ⟨d,(closure_iff d).mpr h⟩

theorem wellorder_density (X I : Type u) [Infinite X] :
    (∃ d : I → LinearOrder X,
      (∀ i, WellFounded (before (d i))) ∧ DenseInProduct d) ↔ #X ≤ 2 ^ #I := by
  constructor
  · rintro ⟨d,_,h⟩
    exact (product_density X I).mp ⟨d,h⟩
  · intro h
    obtain ⟨e⟩ := (cube_size X I).mpr h
    letI := index_inf e
    obtain ⟨d,w,t⟩ := embed_well_dense e
    exact ⟨d,w,(closure_iff _).mpr t⟩

theorem infinite_separation (X I : Type u) [Infinite X] :
    (∃ d : I → LinearOrder X, Separates d) ↔ #X ≤ 2 ^ #I := by
  constructor
  · rintro ⟨d,h⟩
    exact (cube_size X I).mp (separates_embed h)
  · intro k
    obtain ⟨d,h⟩ := (product_density X I).mpr k
    exact ⟨d,dense_separates ((closure_iff d).mp h)⟩
end
end Profiles.InfiniteOrders
