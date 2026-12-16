import Orders.Induction
/-!
The statements at the end contain just integer ranks, ordinary strict
comparison, and the cardinality of sets of profiles of distinct ordered pairs.
No additional hypotheses on the orders are used.
-/
namespace Profiles
open Finset
open scoped Classical
noncomputable section

variable {X Y C : Type} {k p m : ℕ}

def profile (a : Fin p → X → ℤ) (xy : X × X) : Fin p → Bool :=
  fun i => decide (a i xy.1 > a i xy.2)

def Separating (a : Fin p → X → ℤ) : Prop :=
  ∀ x y u v, x ≠ y → u ≠ v → profile a (x,y) = profile a (u,v) → x=u ∧ y=v

def Covering (a : Fin p → X → ℤ) : Prop :=
  ∀ b : Fin p → Bool, ∃ x y, x ≠ y ∧ profile a (x,y) = b

def Admissible (a : Fin p → X → ℤ) : Prop := ∀ i, Function.Injective (a i)

theorem restrict_sep (e : Y ↪ X) {a : Fin p → X → ℤ} (ha : Admissible a)
    (sep : Separating a) :
    ∃ b : Fin p → Y → ℤ, Admissible b ∧ Separating b := by
  refine ⟨fun i y => a i (e y),fun i => (ha i).comp e.injective,?_⟩
  intro x y u v ne h eq
  have t := sep _ _ _ _ (e.injective.ne ne) (e.injective.ne h) eq
  exact ⟨e.injective t.1,e.injective t.2⟩

theorem extend_cov [Fintype Y] (e : X ↪ Y) {a : Fin p → X → ℤ}
    (ha : Admissible a) (cov : Covering a) :
    ∃ b : Fin p → Y → ℤ, Admissible b ∧ Covering b := by
  let b (i : Fin p) (y : Y) := if h : ∃ x, e x=y then 2*a i h.choose
    else 2*(Fintype.equivFin Y y).val+1
  have hb (x : X) (i : Fin p) : b i (e x)=2*a i x := by
    have hh : ∃ t, e t=e x := ⟨x,rfl⟩
    dsimp only [b]
    rw [dif_pos hh,e.injective hh.choose_spec]
  refine ⟨b,?_,?_⟩
  · intro i x y eq
    dsimp only [b] at eq
    split_ifs at eq with h u v
    · have aeq := ha i (show a i h.choose=a i u.choose by omega)
      exact h.choose_spec.symm.trans ((congrArg e aeq).trans u.choose_spec)
    · omega
    · omega
    · exact (Fintype.equivFin Y).injective (Fin.ext (by omega))
  · intro t
    obtain ⟨x,y,ne,rfl⟩ := cov t
    refine ⟨e x,e y,e.injective.ne ne,?_⟩
    funext i
    apply Bool.eq_iff_iff.mpr
    simp only [profile,hb,decide_eq_true_eq]
    omega

namespace Display
variable (d : Display X C k)

def orders : Fin (k+1) → X → ℤ := Fin.cons d.base d.row

theorem valid : Admissible d.orders := by
  intro i
  cases i using Fin.cases with
  | zero => exact d.hbase
  | succ i => exact d.hrow i

theorem col_of_profile {x y u v : X}
    (h : profile d.orders (x,y) = profile d.orders (u,v)) :
    d.signature (x,y)=d.signature (u,v) := by
  have e : d.dir x y = d.dir u v := congrFun h 0
  refine Prod.ext ?_ e
  apply d.key.injective
  funext i
  change d.key (d.col x y) i = d.key (d.col u v) i
  rw [col_bit,col_bit,e]
  exact congrArg (fun b => b ^^ d.dir u v) (congrFun h i.succ)

theorem full (h : ∀ c, d.hits c) : Covering d.orders := by
  intro b
  let c := d.key.symm (fun i => b i.succ ^^ b 0)
  obtain ⟨i,j,ne,eq⟩ := h c
  obtain ⟨x,y,hxy,_,he⟩ := d.both ne (b 0)
  have hd : d.dir x y=b 0 := congrArg Prod.snd he
  have hc : d.col x y=c := (show d.col x y=d.col i j from congrArg Prod.fst he).trans eq
  refine ⟨x,y,hxy,?_⟩
  funext i
  cases i using Fin.cases with
  | zero => exact hd
  | succ t =>
    have hh := d.col_bit x y t
    rw [hc,hd] at hh
    have hj : d.key c t=(b t.succ ^^ b 0) := by simp [c]
    rw [hj] at hh
    exact Bool.xor_left_inj.mp hh.symm
end Display

namespace Stage
variable [Fintype X] [Fintype C] {d : Display (Option X) C k} {H : Finset C} (g : Stage d H)
include g

theorem core_sep : Separating d.core.orders := by
  intro i j x y a b h
  have e : (i,j)=(x,y) :=
    g.packing.2 (by simp [a]) (by simp [b]) (d.core.col_of_profile h)
  exact Prod.mk.inj e

theorem all_cov : Covering d.orders := by
  apply d.full
  intro c
  by_cases hc : c∈H
  · obtain ⟨i,e⟩ := g.reserve c hc
    exact ⟨none,some i,by simp,e⟩
  obtain ⟨i,j,h,e⟩ := g.cover c hc
  exact ⟨some i,some j,by simpa using h,e⟩

theorem card_bounds :
    Fintype.card X * (Fintype.card X - 1) < 2^(k+1) ∧
     2^(k+1) < (Fintype.card X + 1)*Fintype.card X := by
  rw [pow_succ,← d.card,Nat.mul_sub,Nat.mul_one,add_mul,one_mul]
  have := g.balance
  have := g.bound
  have := g.pos
  have hle := card_le_univ H
  omega
end Stage

theorem mono_pairs {m n : ℕ} (h : m ≤ n) : m*(m-1) ≤ n*(n-1) :=
  Nat.mul_le_mul h (Nat.sub_le_sub_right h _)

theorem separates (h : m*(m-1) ≤ 2^p) :
    ∃ a : Fin p → Fin m → ℤ, Admissible a ∧ Separating a := by
  rcases p with _|_|k
  · have hl : m≤1 := by
      by_contra! lt; have := mono_pairs (show 2≤m by omega); norm_num at h this; omega
    refine ⟨fun _ x => (x.val:ℤ),fun i => Fin.elim0 i,?_⟩
    intro x y _ _ ne
    exact (ne (Fin.ext (by omega))).elim
  · have hl : m≤2 := by
      by_contra! lt; have := mono_pairs (show 3≤m by omega); norm_num at h this; omega
    refine ⟨fun _ x => (x.val:ℤ),fun _ x y e => Fin.ext (by simpa using e),?_⟩
    intro x y u v ne fne eq
    have hx : x.val ≠ y.val := fun e => ne (Fin.ext e)
    have hy : u.val ≠ v.val := fun e => fne (Fin.ext e)
    have he := Bool.eq_iff_iff.mp (congrFun eq 0)
    simp [profile] at he
    exact ⟨Fin.ext (by omega),Fin.ext (by omega)⟩
  · obtain ⟨X,C,ix,ic,d,H,g⟩ := induction (k+1) (by omega)
    have hm : Fintype.card (Fin m) ≤ Fintype.card X := by
      rw [Fintype.card_fin]
      by_contra! lt
      have t := mono_pairs (show Fintype.card X+1 ≤ m from lt)
      rw [Nat.add_sub_cancel] at t
      exact (not_lt.mpr (le_trans t h)) g.card_bounds.2
    obtain ⟨e⟩ := Function.Embedding.nonempty_of_card_le hm
    exact restrict_sep e d.core.valid g.core_sep

theorem covers (h : 2^p ≤ m*(m-1)) :
    ∃ a : Fin p → Fin m → ℤ, Admissible a ∧ Covering a := by
  have hm : 2 ≤ m := by
    by_contra! hl
    have hh := mono_pairs (show m≤1 by omega)
    have : 0<2^p := Nat.pow_pos (by decide)
    omega
  rcases p with _|_|k
  · refine ⟨fun _ x => (x.val:ℤ),fun i => Fin.elim0 i,fun _ =>
      ⟨⟨0,by omega⟩,⟨1,by omega⟩,by simp,funext fun i => Fin.elim0 i⟩⟩
  · refine ⟨fun _ x => (x.val:ℤ),fun _ x y e => Fin.ext (by simpa using e),?_⟩
    intro b
    cases hb : b 0 with
    | false =>
      refine ⟨⟨0,by omega⟩,⟨1,by omega⟩,by simp,?_⟩
      funext i; fin_cases i; exact hb.symm
    | true =>
      refine ⟨⟨1,by omega⟩,⟨0,by omega⟩,by simp,?_⟩
      funext i; fin_cases i; exact hb.symm
  · obtain ⟨X,C,ix,ic,d,H,g⟩ := induction (k+1) (by omega)
    have hl : Fintype.card (Option X) ≤ Fintype.card (Fin m) := by
      rw [Fintype.card_option,Fintype.card_fin]
      by_contra! lt
      have t := mono_pairs (show m ≤ Fintype.card X by omega)
      exact (not_lt.mpr (le_trans h t)) g.card_bounds.1
    obtain ⟨e⟩ := Function.Embedding.nonempty_of_card_le hl
    exact extend_cov e d.valid g.all_cov

def observed (a : Fin p → Fin m → ℤ) : Finset (Fin p → Bool) :=
  (univ : Finset (Fin m)).offDiag.image (profile a)

theorem count_bound (a : Fin p → Fin m → ℤ) :
    (observed a).card ≤ min (m*(m-1)) (2^p) := by
  apply le_min
  · unfold observed
    apply le_trans card_image_le
    simp [offDiag_card,Nat.mul_sub]
  · simpa using (card_le_univ (observed a))

theorem sep_count {a : Fin p → Fin m → ℤ} (h : Separating a) :
    (observed a).card=m*(m-1) := by
  have ht : Set.InjOn (profile a) ↑(univ : Finset (Fin m)).offDiag := by
    rintro ⟨x,y⟩ hx ⟨u,v⟩ hu eq
    have e := h x y u v (mem_offDiag.mp hx).2.2 (mem_offDiag.mp hu).2.2 eq
    exact Prod.ext e.1 e.2
  unfold observed
  rw [card_image_of_injOn ht]
  simp [offDiag_card,Nat.mul_sub]

theorem cov_count {a : Fin p → Fin m → ℤ} (h : Covering a) :
    (observed a).card=2^p := by
  have eq : observed a=univ := by
    apply eq_univ_of_forall
    intro b
    obtain ⟨i,j,hn,he⟩ := h b
    exact mem_image.mpr ⟨(i,j),by simp [hn],he⟩
  simp [eq]

/-- Exact separation threshold for finite linear orders. -/
theorem separation_iff (m p : ℕ) :
    (∃ a : Fin p → Fin m → ℤ, Admissible a ∧ Separating a) ↔ m*(m-1) ≤ 2^p := by
  refine ⟨?_,separates⟩
  rintro ⟨a,_,h⟩
  exact le_trans (sep_count h).ge (le_trans (count_bound a) (min_le_right _ _))

/-- Exact saturation threshold for an error-free alphabet. -/
theorem coverage_iff (m p : ℕ) :
    (∃ a : Fin p → Fin m → ℤ, Admissible a ∧ Covering a) ↔ 2^p ≤ m*(m-1) := by
  refine ⟨?_,covers⟩
  rintro ⟨a,_,h⟩
  exact le_trans (cov_count h).ge (le_trans (count_bound a) (min_le_left _ _))

/-- Sharp number of distinct comparison profiles of ordered pairs. -/
theorem maximum (m p : ℕ) :
    ∃ a : Fin p → Fin m → ℤ, Admissible a ∧
      (observed a).card = min (m*(m-1)) (2^p) := by
  rcases le_total (m*(m-1)) (2^p) with h|h
  · obtain ⟨a,v,u⟩ := separates h
    exact ⟨a,v,(sep_count u).trans (min_eq_left h).symm⟩
  · obtain ⟨a,v,u⟩ := covers h
    exact ⟨a,v,(cov_count u).trans (min_eq_right h).symm⟩

end
end Profiles
