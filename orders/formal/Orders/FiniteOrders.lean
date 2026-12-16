import Orders.Conclusion
import Orders.Infinite
/-!
The finite statement for families of actual linear orders.
A profile bit is true exactly when the first object precedes the second.
-/
namespace Profiles.FiniteOrders
open Profiles.InfiniteOrders
open Finset
open scoped Classical
noncomputable section
universe u
variable {X : Type u} [Fintype X] {p : ℕ}

def vector (d : Fin p → LinearOrder X) (xy : X × X) : Fin p → Bool :=
  fun i => decide (before (d i) xy.1 xy.2)

def realized (d : Fin p → LinearOrder X) : Finset (Fin p → Bool) :=
  univ.offDiag.image (vector d)

def Full (d : Fin p → LinearOrder X) : Prop :=
  ∀ b : Fin p → Bool, ∃ x y, x ≠ y ∧ vector d (x,y) = b

def orders {m : ℕ} (e : X ≃ Fin m) {a : Fin p → Fin m → ℤ} (ha : Admissible a) :
    Fin p → LinearOrder X :=
  fun i => LinearOrder.lift' (fun x => a i (e x)) ((ha i).comp e.injective)

omit [Fintype X] in
lemma profile_eq {m : ℕ} (e : X ≃ Fin m) {a : Fin p → Fin m → ℤ}
    (ha : Admissible a) (x y : X) :
    vector (orders e ha) (x,y) = profile a (e y,e x) := by
  funext i
  apply Bool.eq_iff_iff.mpr
  simp only [vector,profile,decide_eq_true_eq]
  rfl

lemma realized_eq {m : ℕ} (e : X ≃ Fin m) {a : Fin p → Fin m → ℤ}
    (ha : Admissible a) : realized (orders e ha) = observed a := by
  ext b
  simp only [realized,observed,mem_image,Prod.exists,mem_offDiag,mem_univ,true_and]
  constructor
  · rintro ⟨x,y,h,rfl⟩
    exact ⟨e y,e x,e.injective.ne (Ne.symm h),(profile_eq e ha x y).symm⟩
  · rintro ⟨x,y,h,rfl⟩
    refine ⟨e.symm y,e.symm x,e.symm.injective.ne (Ne.symm h),?_⟩
    rw [profile_eq]
    simp

lemma count (d : Fin p → LinearOrder X) :
    (realized d).card ≤ min (Fintype.card X * (Fintype.card X - 1)) (2^p) := by
  apply le_min
  · simpa only [offDiag_card,card_univ,Nat.mul_sub,Nat.mul_one] using
      (card_image_le (s:=(univ : Finset X).offDiag) (f:=vector d))
  · simpa using (card_le_univ (realized d))

theorem maximum (X : Type u) [Fintype X] (p : ℕ) :
    ∃ d : Fin p → LinearOrder X,
      (realized d).card = min (Fintype.card X * (Fintype.card X - 1)) (2^p) := by
  obtain ⟨a,ha,t⟩ := Profiles.maximum (Fintype.card X) p
  exact ⟨orders (Fintype.equivFin X) ha,by rw [realized_eq,t]⟩

theorem separation_iff (X : Type u) [Fintype X] (p : ℕ) :
    (∃ d : Fin p → LinearOrder X, Separates d) ↔
    Fintype.card X * (Fintype.card X - 1) ≤ 2^p := by
  constructor
  · rintro ⟨d,hd⟩
    have eq : (realized d).card = (univ : Finset X).offDiag.card := by
      apply card_image_iff.mpr
      rintro ⟨x,y⟩ xy ⟨a,b⟩ ab h
      obtain ⟨e,f⟩ := hd x y a b (mem_offDiag.mp xy).2.2 (mem_offDiag.mp ab).2.2
        (fun i => by simpa only [vector,decide_eq_true_eq] using Bool.eq_iff_iff.mp (congrFun h i))
      exact Prod.ext e f
    have r := (le_min_iff.mp (count d)).2
    simpa only [eq,offDiag_card,card_univ,Nat.mul_sub,Nat.mul_one] using r
  · intro h
    obtain ⟨a,ha,s⟩ := (Profiles.separation_iff _ p).mpr h
    let e := Fintype.equivFin X
    refine ⟨orders e ha,?_⟩
    intro x y v w ne nf t
    have eq : vector (orders e ha) (x,y) = vector (orders e ha) (v,w) := by
      funext i
      apply Bool.eq_iff_iff.mpr
      simpa only [vector,decide_eq_true_eq] using t i
    rw [profile_eq,profile_eq] at eq
    have z := s _ _ _ _ (e.injective.ne (Ne.symm ne)) (e.injective.ne (Ne.symm nf)) eq
    exact ⟨e.injective z.2,e.injective z.1⟩

theorem coverage_iff (X : Type u) [Fintype X] (p : ℕ) :
    (∃ d : Fin p → LinearOrder X, Full d) ↔
    2^p ≤ Fintype.card X * (Fintype.card X - 1) := by
  constructor
  · rintro ⟨d,h⟩
    have eq : realized d = univ := by
      apply eq_univ_of_forall
      intro b
      obtain ⟨x,y,ne,rfl⟩ := h b
      exact mem_image.mpr ⟨(x,y),mem_offDiag.mpr ⟨mem_univ _,mem_univ _,ne⟩,rfl⟩
    have le := (le_min_iff.mp (count d)).1
    simpa [eq] using le
  · intro h
    obtain ⟨a,ha,t⟩ := (Profiles.coverage_iff _ p).mpr h
    let e := Fintype.equivFin X
    refine ⟨orders e ha,?_⟩
    intro b
    obtain ⟨x,y,ne,rfl⟩ := t b
    refine ⟨e.symm y,e.symm x,e.symm.injective.ne (Ne.symm ne),?_⟩
    rw [profile_eq]
    simp

end
end Profiles.FiniteOrders
