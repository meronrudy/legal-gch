# Catala Doctrine Packs and Input Contract

This directory contains doctrine pack programs consumed by `6-processing/neural/catala_wrapper.py`.

## Active Packs
- `general.catala_en` (`general_v1`)
- `gdpr_eu.catala_en` (`gdpr_eu_v1`)
- `contract_ny.catala_en` (`contract_ny_v1`)

## Typed Input Payload Contract (`schema_version = "1"`)

Top-level object:
- `schema_version: string`
- `jurisdiction: string`
- `defs: array`
- `atoms: array`
- `scenario: object`

`atoms[]` object:
- `id, actor, modality, action, object, recipient, trigger`
- `deadline` object (`DURATION` or `FIXED`)
- `exceptions` array
- `confidentiality` object:
  - `object: string`
  - `disclosure_triggers: array[string]`
- `clauses` array

`scenario` object:
- `incident_time: integer`
- `awareness_time: integer|null`
- `notification_time: integer|null`
- `disclosure_time: integer|null`
- `breach_by_other_time: integer|null`
- `claimed_damages: integer`

## Strict Execution Modes

- Contract mode (default): deterministic schema + rule contract checks without requiring Catala exec output.
- Exec mode: set `CATALA_ENABLE_EXEC=1` to force `catala check`/`catala interpret`.
- CI merge/nightly MUST run exec mode with executable presence required.

## Error Taxonomy

`catala_wrapper.py` emits deterministic codes:
- `CATALA_EXEC_MISSING`
- `CATALA_VALIDATE_FAIL`
- `CATALA_INTERPRET_FAIL`
- `CATALA_INPUT_SCHEMA_FAIL`
