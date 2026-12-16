import Orders.Anchors
namespace Profiles
open Finset
open scoped Classical
noncomputable section
variable {X Y C : Type} {k : ℕ}

def Display.hits (d : Display X C k) (c : C) : Prop :=
  ∃ i j, i ≠ j ∧ d.col i j = c

abbrev Display.core (d : Display (Option X) C k) := d.pull some (Option.some_injective X)

def Rich (H : Finset C) (e : X → C) (s : X → Bool) : Prop :=
  (∀ i, e i ∈ H) ∧ (∀ i j, e i = e j → s i = s j) ∧
  ∀ i j l, e i = e j → e i = e l → i=j ∨ i=l ∨ j=l

structure Stage [Fintype X] [Fintype C] (d : Display (Option X) C k)
    (H : Finset C) : Prop where
  dim : 0 < k
  large : 2 ≤ Fintype.card X
  balance : Fintype.card X * Fintype.card X + 2*H.card = Fintype.card X + 2*Fintype.card C
  bound : H.card < Fintype.card X
  cover : ∀ c, c ∉ H → d.core.hits c
  reserve : ∀ c ∈ H, ∃ i, d.edge i = c
  strong : 2*H.card ≥ Fintype.card X → Rich H d.edge d.sign

namespace Stage
variable [Fintype X] [Fintype C] {d : Display (Option X) C k} {H : Finset C}
  (g : Stage d H)
include g

lemma pos : 0 < H.card := by
  by_contra! hh
  let m := Fintype.card X
  have lower : 2 ≤ m := g.large
  have hp : m*(m-1) = 2^(k+1) := by
    rw [pow_succ, ← d.card,Nat.mul_sub, Nat.mul_one]
    unfold m
    have := g.balance
    omega
  obtain ⟨u,_,hu⟩ := (Nat.dvd_prime_pow Nat.prime_two).mp
    (show m ∣ 2^(k+1) from ⟨m-1,hp.symm⟩)
  obtain ⟨v,_,hv⟩ := (Nat.dvd_prime_pow Nat.prime_two).mp
    (show m-1 ∣ 2^(k+1) from ⟨m,by rw [mul_comm,hp]⟩)
  cases u with
  | zero => simp at hu; omega
  | succ u =>
    rw [pow_succ] at hu
    cases v with
    | zero =>
      simp at hv
      have : m=2 := by omega
      rw [this] at hp
      have hd := g.dim
      have h := Nat.pow_le_pow_right (by decide : 2 > 0) (show 2 ≤ k+1 by omega)
      omega
    | succ v =>
      rw [pow_succ] at hv
      omega

lemma packing :
    let s := (univ : Finset X).offDiag
    s.image d.core.signature = (univ \ H) ×ˢ (univ : Finset Bool) ∧
      Set.InjOn d.core.signature ↑s := by
  let s := (univ : Finset X).offDiag
  let t := (univ \ H) ×ˢ (univ : Finset Bool)
  have hs : t ⊆ s.image d.core.signature := by
    rintro ⟨c,b⟩ h
    obtain ⟨i,j,hn,he⟩ := g.cover c (mem_sdiff.mp (mem_product.mp h).1).2
    obtain ⟨a,u,hne,_,hcol⟩ := d.core.both hn b
    exact mem_image.mpr ⟨(a,u),by simp [s,hne],by rw [hcol,he]⟩
  have hc : t.card=s.card := by
    simp only [t,s,card_product,card_sdiff (subset_univ H),card_univ,Fintype.card_bool,offDiag_card]
    have hb := g.balance
    omega
  have eq := (eq_of_subset_of_card_le hs (le_trans card_image_le hc.ge)).symm
  exact ⟨eq,card_image_iff.mp (by rw [eq,hc])⟩

lemma nohole {x y : X} (ne : x≠y) : d.core.col x y ∉ H := by
  have h : d.core.signature (x,y) ∈ (univ : Finset X).offDiag.image d.core.signature :=
    mem_image.mpr ⟨(x,y),by simp [ne],rfl⟩
  rw [g.packing.1] at h
  exact (mem_sdiff.mp (mem_product.mp h).1).2

lemma ordered {x y u v : X} (h : x ≠ y) (h' : u ≠ v)
    (eq : d.core.col x y = d.core.col u v) :
    (x=u ∧ y=v) ∨ (x=v ∧ y=u) := by
  obtain ⟨a,b,hn,hb,ht⟩ := d.core.both h' (d.core.dir x y)
  rw [← eq] at ht
  have e : (a,b)=(x,y) := g.packing.2
    (by simp [hn]) (by simp [h]) ht
  simp only [Prod.mk.injEq] at e
  simpa [e.1,e.2] using hb
end Stage

def Achieved (k : ℕ) : Prop :=
  ∃ (X C : Type) (_ : Fintype X) (_ : Fintype C)
    (d : Display (Option X) C k) (H : Finset C), Stage d H

namespace Radius
variable {z : X → Bool} (r : Radius X z) (s : Bool) (F : X → Next C) (w : C)
    (d : Display (Option X) C k)

def smallMap : Option (X × Bool) → Twin X
  | none => aux false
  | some (x,b) => cp x b

def bigMap : Option (Option (X × Bool)) → Twin X
  | none => aux true
  | some i => smallMap i

theorem smallInj : Function.Injective (smallMap (X:=X)) := by
  rintro (_|⟨x,b⟩) (_|⟨y,c⟩) e <;> simp_all [smallMap,cp,aux]

theorem bigInj : Function.Injective (bigMap (X:=X)) := by
  rintro (_|_|⟨x,b⟩) (_|_|⟨y,c⟩) e <;> simp_all [bigMap,smallMap,cp,aux]

abbrev small := (r.drawing s F w d).pull smallMap smallInj
abbrev big := (r.drawing s F w d).pull bigMap bigInj

theorem inherited {c : C} (t : Tail) (hc : d.core.hits c) :
    (r.small s F w d).core.hits (c,t) := by
  obtain ⟨i,j,h,eq⟩ := hc
  obtain ⟨a,b,hn,hab⟩ := r.lift_cross s F w d i j h t
  exact ⟨a,b,hn,hab.trans (congrArg (fun c => (c,t)) eq)⟩

theorem local_hit (x : X) : (r.small s F w d).core.hits (F x) :=
  ⟨(x,false),(x,true),by simp,r.internal s F w d x⟩

theorem from_small {c : Next C} (h : (r.small s F w d).core.hits c) :
    (r.big s F w d).core.hits c := by
  obtain ⟨x,y,ne,col⟩ := h
  exact ⟨some x,some y,by simpa using ne,col⟩

theorem from_edge {c : Next C} (h : ∃ x, (r.small s F w d).edge x = c) :
    (r.big s F w d).core.hits c := by
  obtain ⟨x,col⟩ := h
  exact ⟨none,some x,by simp,col⟩

end Radius
end
end Profiles
