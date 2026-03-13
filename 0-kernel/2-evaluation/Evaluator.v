(* Evaluator.v - Court evaluator function *)

Require Import kernel.core.definitions.NormativeIR.
Require Import kernel.core.basic.CourtOutcome.
Require Import kernel.core.basic.Scenario.
Require Import kernel.core.definitions.GenericClauses.
Require Import Coq.Arith.PeanoNat.
Require Import Coq.Arith.Min.
Require Import Coq.Bool.Bool.
Require Import Coq.Lists.List.
Require Import Coq.Strings.String.
Import ListNotations.

(* Helper to get hours from deadline *)
Definition deadline_hours (d : dead_type) : nat :=
  match d with
  | DURATION h => h
  | FIXED _ => 0
  end.

(* Core "must notify" obligation *)
Definition base_obligation_exists (a : atom) (s : scenario) : bool :=
  match a.(modality), s.(awareness_time) with
  | MUST, Some _ => true
  | _, _ => false
  end.

(* Core notification breach *)
Definition base_breach (a : atom) (s : scenario) : bool :=
  match s.(awareness_time) with
  | Some awt =>
      match s.(notification_time) with
      | Some nt => negb (Nat.leb nt (awt + deadline_hours a.(deadline)))
      | None => true
      end
  | None => false
  end.

(* Confidentiality branch driven from conf_info *)
Definition confidentiality_breach (a : atom) (s : scenario) : bool :=
  match a.(conf_info), s.(disclosure_time) with
  | Some conf, Some _ =>
      negb (existsb (fun t => trig_eq t a.(trigger)) conf.(disclosure_triggers))
  | _, _ => false
  end.

Definition clause_contribution (a : atom) (jur : jurisdiction_type) (s : scenario) : ClauseContribution :=
  fold_left merge_contrib (map (fun ck => evaluate_clause ck jur s) a.(clauses)) empty_contrib.

(* Evaluate one atom by combining base evaluator + generic clause contributions *)
Definition evaluate_single (a : atom) (jur : jurisdiction_type) (s : scenario) : outcome :=
  let contrib := clause_contribution a jur s in
  let ob_exists := orb (base_obligation_exists a s) contrib.(obligation_contrib) in
  let br := orb (orb (base_breach a s) (confidentiality_breach a s)) contrib.(breach_contrib) in
  let liab := orb br contrib.(obligation_contrib) in
  let rem :=
    if liab
    then if orb (confidentiality_breach a s) contrib.(breach_contrib) then INJUNCTIVE_RELIEF else DAMAGES
    else NONE
  in
  let base_amount := if Nat.eqb contrib.(amount_contrib) 0 then s.(claimed_damages) else contrib.(amount_contrib) in
  let amount := contrib.(modifier_contrib) base_amount in
  let def := if br then DEFENSE_WAIVED else DEFENSE_PRESERVED in
  mk_outcome ob_exists br liab rem amount def.

(* Evaluate IR (v1: first atom semantics) *)
Definition evaluate (ir : normative_ir) (s : scenario) : outcome :=
  match ir.(atoms) with
  | [] => mk_outcome false false false NONE 0 DEFENSE_PRESERVED
  | a :: _ => evaluate_single a ir.(jurisdiction) s
  end.
