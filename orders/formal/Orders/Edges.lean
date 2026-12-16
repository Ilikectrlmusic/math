import Orders.Classes

namespace Profiles
open Finset
open scoped Classical
noncomputable section
variable {X C : Type} {k : ℕ} {H : Finset C} {d : Display (Option X) C k}

def can (e : X → C) (s : X → Bool) (u : X → Request) (c : Next C) : Prop :=
  ∃ i b, (e i,face (s i) (u i) b) = c

lemma can_iff {u : X → Request} (r : Radius X (inward u)) (w : C) {F : X → Next C}
    (h : ∀ i, accepts (u i) (F i).2) (c : Next C) :
    can d.edge d.sign u c ↔ ∃ x, (r.small false F w d).edge x=c := by
  constructor
  · rintro ⟨i,b,e⟩
    refine ⟨(i,flip (d.sign i) (F i).2.1 b),?_⟩
    change (r.drawing false F w d).col (aux false) (cp i _) = _
    rw [r.regular_form F w d h,flip_id,e]
  · rintro ⟨⟨i,b⟩,e⟩
    change (r.drawing false F w d).col (aux false) (cp i b) = _ at e
    rw [r.regular_form F w d h] at e
    exact ⟨i,_,e⟩

lemma rich_transfer {u : X → Request} (r : Radius X (inward u)) (w : C) {F : X → Next C}
    (h : ∀ i, accepts (u i) (F i).2) (hr : Rich H d.edge d.sign)
    (S : Finset (Next C)) (hit : ∀ c, can d.edge d.sign u c → c∈S) :
    Rich S (r.small false F w d).edge (r.small false F w d).sign := by
  let a := r.small false F w d
  have eq (i : X) (b : Bool) : a.edge (i,b) =
      (d.edge i,face (d.sign i) (u i) (flip (d.sign i) (F i).2.1 b)) :=
    r.regular_form F w d h i b
  have eq₁ (x y : X×Bool) (e : a.edge x = a.edge y) : d.edge x.1 = d.edge y.1 := by
    rcases x with ⟨i,b⟩
    rcases y with ⟨j,c⟩
    rw [eq,eq] at e
    exact congrArg Prod.fst e
  have eq₂ (x y : X×Bool) (e : a.edge x = a.edge y) (first : x.1=y.1) : x=y := by
    rcases x with ⟨i,b⟩
    rcases y with ⟨j,c⟩
    change i=j at first
    subst j
    rw [eq,eq] at e
    have hc : flip (d.sign i) (F i).2.1 b=flip (d.sign i) (F i).2.1 c :=
      congrArg (fun t => t.2.1) e
    have hb := congrArg (flip (d.sign i) (F i).2.1) hc
    rw [flip_id,flip_id] at hb
    rw [hb]
  refine ⟨fun x => hit _ ((can_iff r w h _).mpr ⟨x,rfl⟩),?_,?_⟩
  · rintro ⟨i,b⟩ ⟨j,c⟩ e
    exact (r.side false F w d i false b).trans
      ((hr.2.1 _ _ (eq₁ _ _ e)).trans (r.side false F w d j false c).symm)
  · intro x y z e f
    rcases hr.2.2 _ _ _ (eq₁ x y e) (eq₁ x z f) with a|a|a
    · exact .inl (eq₂ x y e a)
    · exact .inr (.inl (eq₂ x z f a))
    · exact .inr (.inr (eq₂ y z (e.symm.trans f) a))

namespace Representatives
variable (t : Representatives H d) {A B : Finset C}
    (ha : A⊆t.D) (hb : B⊆A)

lemma in_slot (a b : Bool) (c : C) :
    (c,a,b) ∈ t.available A B ↔
      c∈H ∧ b=d.sign (t.f c) ∧ c∉(if a ^^ b then B else A) := by
  have h (v : Bool) (T : Finset C) :
      (c,a,b)∈T.image (t.slot v) ↔ c∈T ∧ b=d.sign (t.f c) ∧ (a ^^ b)=v := by
    constructor
    · intro m
      obtain ⟨i,hi,e⟩ := mem_image.mp m
      have ec : i=c := congrArg Prod.fst e
      subst i
      exact ⟨hi,(congrArg (fun x => x.2.2) e).symm,
        (show parity (a,b)=v from (congrArg (fun x => parity x.2) e.symm).trans (t.slot_parity v c))⟩
    · rintro ⟨hc,e,rfl⟩
      exact mem_image.mpr ⟨c,hc,by subst b; simp [slot]⟩
  unfold available
  rw [mem_union,h,h,mem_sdiff,mem_sdiff]
  cases a ^^ b <;> simp <;> tauto

include ha hb
lemma forced₀ {c : C} (hc : c∈H) :
    t.demand A B (t.f c) = if c∈A then some false else none := by
  unfold demand
  simp only [t.in_first (ha.trans t.sub),t.in_second (hb.trans ha),t.first c hc]
  by_cases h : c∈A
  · simp [h]
  · simp [h,mt (@hb c) h]

lemma forced₁ {c : C} (hc : c∈t.D) :
    t.demand A B (t.g c) = if c∈B then some true else none := by
  unfold demand
  simp only [t.in_first (ha.trans t.sub),t.in_second (hb.trans ha),t.second c hc]
  simp [Ne.symm (t.diff c hc)]

lemma can_comp (c : C) (a b : Bool) (hc : c∈H) :
    can d.edge d.sign (t.demand A B) (c,a,b) ↔
       (c,a,b)∉t.available A B := by
  rw [t.in_slot]
  have sf (i) (e : d.edge i=c) : d.sign i=d.sign (t.f c) :=
    t.rich.2.1 _ _ (e.trans (t.first c hc).symm)
  constructor
  · rintro ⟨i,y,h⟩ ⟨_,eb,bad⟩
    have e : d.edge i=c := congrArg Prod.fst h
    have e' : face (d.sign i) (t.demand A B i) y=(a,b) := congrArg Prod.snd h
    have uy : y=a := congrArg Prod.fst e'
    have hy := congrArg Prod.snd e'
    rw [sf _ e,uy,← eb] at hy
    unfold face demand at hy
    simp only [t.in_first (ha.trans t.sub),t.in_second (hb.trans ha),e] at hy
    split_ifs at hy with h₁ h₂
    · have p : (a ^^ b)=false := by
        change (false ^^ a)=b at hy; simp at hy; rw [hy]; simp
      rw [if_neg (by simp [p])] at bad
      exact bad h₁.1
    · have p : (a ^^ b)=true := by
        change (true ^^ a)=b at hy; simp at hy; cases a <;> cases b <;> first | rfl | contradiction
      rw [if_pos p] at bad
      exact bad h₂.1
    · change (!b)=b at hy
      cases b <;> contradiction
  · intro hn
    by_cases h : c∈A
    · by_cases p : (a ^^ b)=false
      · refine ⟨t.f c,a,?_⟩
        rw [t.forced₀ ha hb hc,if_pos h,t.first c hc]
        cases a <;> cases b <;> first | rfl | contradiction
      · have q : (a ^^ b)=true := by cases h' : a ^^ b <;> first | rfl | exact (p h').elim
        refine ⟨t.g c,a,?_⟩
        rw [t.forced₁ ha hb (ha h),t.second c (ha h),sf _ (t.second c (ha h))]
        by_cases w : c∈B
        · rw [if_pos w]
          cases a <;> cases b <;> first | rfl | contradiction
        · rw [if_neg w]
          have bs : b ≠ d.sign (t.f c) := fun e => hn ⟨hc,e,by rw [if_pos q]; exact w⟩
          simp [face, Bool.eq_not_of_ne bs]
    · refine ⟨t.f c,a,?_⟩
      rw [t.forced₀ ha hb hc,if_neg h,t.first c hc]
      have bs : b ≠ d.sign (t.f c) := fun e => hn ⟨hc,e,by split; exact mt (@hb c) h; exact h⟩
      simp [face, Bool.eq_not_of_ne bs]

end Representatives
end
end Profiles
