(* InvarianceRegression.v - Regression proofs on representative IR fixtures *)

Require Import kernel.core.definitions.NormativeIR.
Require Import kernel.core.definitions.GenericClauses.
Require Import kernel.core.basic.CourtOutcome.
Require Import kernel.core.basic.Scenario.
Require Import kernel.evaluation.Evaluator.
Require Import kernel.evaluation.Invariance.
Require Import Coq.Strings.String.
Require Import Coq.Lists.List.
Import ListNotations.
Open Scope string_scope.

Definition notice_atom : atom := mk_atom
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

Definition ir_notice : normative_ir := mk_normative_ir
  [notice_atom]
  []
  GENERAL.

Definition gdpr_conf_info : confidentiality_info :=
  mk_conf_info "personal_data" [DISCOVERY].

Definition gdpr_atom : atom := mk_atom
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
  (Some gdpr_conf_info)
  [].

Definition ir_gdpr : normative_ir := mk_normative_ir
  [gdpr_atom]
  [("processor", "entity_processing_data")]
  GDPR_EU.

Definition contract_lim_info : limitation_info := mk_lim_info 1000.

Definition contract_atom : atom := mk_atom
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
  [Limitation contract_lim_info].

Definition ir_contract_ny : normative_ir := mk_normative_ir
  [contract_atom]
  [("cap", "liability_cap")]
  CONTRACT_NY.

Theorem regression_invariance_notice :
  forall s t1 t2,
    In t1 (renderer ir_notice) ->
    In t2 (renderer ir_notice) ->
    evaluate_opt (parser_with_registry (ir_notice :: ir_gdpr :: ir_contract_ny :: nil) t1) s =
    evaluate_opt (parser_with_registry (ir_notice :: ir_gdpr :: ir_contract_ny :: nil) t2) s.
Proof.
  intros s t1 t2 H1 H2.
  apply outcome_invariance_head_registry_v2; assumption.
Qed.

Theorem regression_invariance_gdpr :
  forall s t1 t2,
    In t1 (renderer ir_gdpr) ->
    In t2 (renderer ir_gdpr) ->
    evaluate_opt (parser_with_registry (ir_gdpr :: ir_notice :: ir_contract_ny :: nil) t1) s =
    evaluate_opt (parser_with_registry (ir_gdpr :: ir_notice :: ir_contract_ny :: nil) t2) s.
Proof.
  intros s t1 t2 H1 H2.
  apply outcome_invariance_head_registry_v2; assumption.
Qed.

Theorem regression_invariance_contract_ny :
  forall s t1 t2,
    In t1 (renderer ir_contract_ny) ->
    In t2 (renderer ir_contract_ny) ->
    evaluate_opt (parser_with_registry (ir_contract_ny :: ir_notice :: ir_gdpr :: nil) t1) s =
    evaluate_opt (parser_with_registry (ir_contract_ny :: ir_notice :: ir_gdpr :: nil) t2) s.
Proof.
  intros s t1 t2 H1 H2.
  apply outcome_invariance_head_registry_v2; assumption.
Qed.
