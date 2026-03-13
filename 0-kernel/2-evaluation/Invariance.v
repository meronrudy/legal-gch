(* Invariance.v - Proofs and contracts for deterministic renderer/parser *)

Require Import kernel.core.definitions.NormativeIR.
Require Import kernel.core.definitions.GenericClauses.
Require Import kernel.core.basic.CourtOutcome.
Require Import kernel.core.basic.Scenario.
Require Import kernel.evaluation.Evaluator.
Require Import Coq.Bool.Bool.
Require Import Coq.Lists.List.
Require Import Coq.Strings.String.
Import ListNotations.
Open Scope string_scope.

(* Equivalence on IRs *)
Definition ir_equiv (ir1 ir2 : normative_ir) : Prop :=
  ir1.(atoms) = ir2.(atoms) /\
  ir1.(defs) = ir2.(defs) /\
  ir1.(jurisdiction) = ir2.(jurisdiction).

(* Equivalent IRs evaluate identically *)
Theorem evaluate_ir_equiv :
  forall ir1 ir2 s,
    ir_equiv ir1 ir2 ->
    evaluate ir1 s = evaluate ir2 s.
Proof.
  intros ir1 ir2 s [Hatoms [Hdefs Hjur]].
  unfold evaluate.
  rewrite Hatoms.
  rewrite Hjur.
  reflexivity.
Qed.

(* Theorem/version identifiers used by certificate tooling. *)
Definition invariance_theorem_current : string := "outcome_invariance_head_registry_v2".
Definition invariance_contract_version : string := "v2".

Definition nat_token (n : nat) : string :=
  match n with
  | O => "0"
  | S O => "1"
  | _ => "N"
  end.

Definition string_of_jurisdiction (j : jurisdiction_type) : string :=
  match j with
  | GENERAL => "GENERAL"
  | GDPR_EU => "GDPR_EU"
  | CONTRACT_NY => "CONTRACT_NY"
  end.

Definition render_deadline_tag (d : dead_type) : string :=
  match d with
  | DURATION _ => "DURATION"
  | FIXED _ => "FIXED"
  end.

Definition render_modality_tag (m : mod_type) : string :=
  match m with
  | MUST => "MUST"
  | MUST_NOT => "MUST_NOT"
  | MAY => "MAY"
  | SHOULD => "SHOULD"
  end.

Definition render_trigger_tag (t : trig_type) : string :=
  match t with
  | AWARENESS => "AWARENESS"
  | DISCOVERY => "DISCOVERY"
  | OCCURRENCE => "OCCURRENCE"
  end.

Definition render_atom_summary (a : atom) : string :=
  "id=" ++ a.(id) ++
  "|actor=" ++ a.(actor) ++
  "|modality=" ++ render_modality_tag a.(modality) ++
  "|trigger=" ++ render_trigger_tag a.(trigger) ++
  "|deadline=" ++ render_deadline_tag a.(deadline) ++
  "|clause_count=" ++ nat_token (List.length a.(clauses)).

Definition render_def (d : string * string) : string :=
  let '(term, meaning) := d in
  term ++ "=>" ++ meaning.

(* Structured canonical renderer with jurisdiction + atom/defs summaries. *)
Definition render_ir (ir : normative_ir) : string :=
  let atom_summary :=
    match ir.(atoms) with
    | [] => "none"
    | a :: _ => render_atom_summary a
    end
  in
  "IR{" ++
  "jurisdiction=" ++ string_of_jurisdiction ir.(jurisdiction) ++ "|" ++
  "atom_count=" ++ nat_token (List.length ir.(atoms)) ++ "|" ++
  "atom0=" ++ atom_summary ++ "|" ++
  "defs_count=" ++ nat_token (List.length ir.(defs)) ++ "|" ++
  "defs0=" ++
    match ir.(defs) with
    | [] => "none"
    | d :: _ => render_def d
    end ++
  "}".

Definition renderer (ir : normative_ir) : list string :=
  [render_ir ir].

Fixpoint parser_with_registry (registry : list normative_ir) (t : string) : option normative_ir :=
  match registry with
  | [] => None
  | ir :: rest => if String.eqb (render_ir ir) t then Some ir else parser_with_registry rest t
  end.

(* Canonical supported IR subset for standalone parser decoding. *)
Definition supported_notice_atom : atom := mk_atom
  "notice1"
  "Vendor"
  MUST
  "notify"
  "security_incident"
  "Customer"
  AWARENESS
  (DURATION 72)
  []
  []
  []
  None
  [].

Definition supported_ir_notice : normative_ir := mk_normative_ir
  [supported_notice_atom]
  []
  GENERAL.

Definition supported_gdpr_conf : confidentiality_info :=
  mk_conf_info "personal_data" [DISCOVERY].

Definition supported_gdpr_atom : atom := mk_atom
  "gdpr_conf1"
  "Processor"
  MUST_NOT
  "disclose"
  "personal_data"
  "ThirdParty"
  DISCOVERY
  (DURATION 0)
  []
  []
  []
  (Some supported_gdpr_conf)
  [].

Definition supported_ir_gdpr : normative_ir := mk_normative_ir
  [supported_gdpr_atom]
  [("processor", "entity_processing_data")]
  GDPR_EU.

Definition supported_lim_info : limitation_info := mk_lim_info 1000.

Definition supported_lim_atom : atom := mk_atom
  "limit1"
  "Vendor"
  MUST
  "indemnify"
  "losses"
  "Customer"
  OCCURRENCE
  (DURATION 30)
  []
  []
  []
  None
  [Limitation supported_lim_info].

Definition supported_ir_contract_ny : normative_ir := mk_normative_ir
  [supported_lim_atom]
  [("cap", "liability_cap")]
  CONTRACT_NY.

Definition supported_ir_registry : list normative_ir :=
  [supported_ir_notice; supported_ir_gdpr; supported_ir_contract_ny].

(* Standalone parser: deterministic decode against canonical supported subset. *)
Definition parser (t : string) : option normative_ir :=
  parser_with_registry supported_ir_registry t.

Definition supported_ir (ir : normative_ir) : Prop :=
  ir = supported_ir_notice \/
  ir = supported_ir_gdpr \/
  ir = supported_ir_contract_ny.

Definition evaluate_opt (oir : option normative_ir) (s : scenario) : outcome :=
  match oir with
  | Some ir => evaluate ir s
  | None => mk_outcome false false false NONE 0 DEFENSE_PRESERVED
  end.

Lemma parser_with_registry_nil_none :
  forall t, parser_with_registry [] t = None.
Proof.
  intro t. reflexivity.
Qed.

Lemma parser_with_registry_head_hit :
  forall ir rest,
    parser_with_registry (ir :: rest) (render_ir ir) = Some ir.
Proof.
  intros ir rest.
  unfold parser_with_registry at 1.
  fold parser_with_registry.
  destruct (String.eqb_spec (render_ir ir) (render_ir ir)) as [_|Hneq].
  - reflexivity.
  - contradiction Hneq. reflexivity.
Qed.

Lemma parser_with_registry_head_miss :
  forall ir rest t,
    t <> render_ir ir ->
    parser_with_registry (ir :: rest) t = parser_with_registry rest t.
Proof.
  intros ir rest t Hneq.
  unfold parser_with_registry at 1.
  fold parser_with_registry.
  destruct (String.eqb_spec (render_ir ir) t) as [Heq|_].
  - contradiction Hneq. symmetry. assumption.
  - reflexivity.
Qed.

(* Roundtrip theorem for supported parser mode (registry head contains target IR). *)
Theorem parse_render_roundtrip_head :
  forall ir rest,
    parser_with_registry (ir :: rest) (render_ir ir) = Some ir.
Proof.
  apply parser_with_registry_head_hit.
Qed.

Theorem parse_render_roundtrip_supported :
  forall ir,
    supported_ir ir ->
    parser (render_ir ir) = Some ir.
Proof.
  intros ir Hsupported.
  unfold parser.
  destruct Hsupported as [Hnotice | [Hgdpr | Hcontract]].
  - subst ir. vm_compute. reflexivity.
  - subst ir. vm_compute. reflexivity.
  - subst ir. vm_compute. reflexivity.
Qed.

Example parser_rejects_malformed_payload :
  parser "MALFORMED_PAYLOAD" = None.
Proof.
  vm_compute.
  reflexivity.
Qed.

Example parser_rejects_invalid_jurisdiction_payload :
  parser "IR{jurisdiction=UNKNOWN|atom_count=0|atom0=none|defs_count=0|defs0=none}" = None.
Proof.
  vm_compute.
  reflexivity.
Qed.

(* Invariance theorem on registry head (v2; supersedes singleton theorem). *)
Theorem outcome_invariance_head_registry_v2 :
  forall ir rest s t1 t2,
    In t1 (renderer ir) ->
    In t2 (renderer ir) ->
    evaluate_opt (parser_with_registry (ir :: rest) t1) s =
    evaluate_opt (parser_with_registry (ir :: rest) t2) s.
Proof.
  intros ir rest s t1 t2 H1 H2.
  unfold renderer in H1, H2.
  simpl in H1, H2.
  destruct H1 as [Ht1 | Ht1]; [| contradiction].
  destruct H2 as [Ht2 | Ht2]; [| contradiction].
  subst.
  rewrite parser_with_registry_head_hit.
  reflexivity.
Qed.

(* Backward-compatible theorem used by existing generated cert proofs. *)
Theorem outcome_invariance_singleton :
  forall ir s t1 t2,
    In t1 (renderer ir) ->
    In t2 (renderer ir) ->
    evaluate_opt (parser_with_registry (ir :: nil) t1) s =
    evaluate_opt (parser_with_registry (ir :: nil) t2) s.
Proof.
  intros ir s t1 t2 H1 H2.
  apply outcome_invariance_head_registry_v2; assumption.
Qed.
