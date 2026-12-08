# CertiGrade ZD 1.4 database dictionary

Schema version 5. Generated directly from the shipped SQL using SQLite introspection. JSON columns have application validation documented in the corresponding module. Do not edit records directly; use the authorized GUI or API.

## Complete schema sources

- `certigrade/schema.sql`
- `certigrade/academic_schema.sql`
- `certigrade/ingestion_schema.sql`
- `certigrade/integrations_schema.sql`
- `certigrade/security_schema.sql`
- `certigrade/workflow_schema.sql`
- `certigrade/delivery_schema.sql`
- `certigrade/governance_schema.sql`
- `certigrade/curriculum_schema.sql`
- `certigrade/selective_schema.sql`
- `certigrade/study_schema.sql`
- `certigrade/assurance_schema.sql`
- `certigrade/research_schema.sql`

## academic_governed_approvals

| Column | Type | Required | Primary key | Default | Reference |
|---|---|---|---|---|---|
| plan_id | INTEGER | False | 1 |  | academic_governed_plans.id |
| approved_by | INTEGER | True | 0 |  | users.id |
| approved_at | TEXT | True | 0 |  |  |

## academic_governed_plans

| Column | Type | Required | Primary key | Default | Reference |
|---|---|---|---|---|---|
| id | INTEGER | False | 1 |  |  |
| course_id | INTEGER | True | 0 |  | courses.id |
| kind | TEXT | True | 0 |  |  |
| title | TEXT | True | 0 |  |  |
| version_label | TEXT | True | 0 |  |  |
| config | TEXT | True | 0 |  |  |
| revision | INTEGER | True | 0 | 1 |  |
| author_id | INTEGER | True | 0 |  | users.id |
| created_at | TEXT | True | 0 |  |  |

## academic_plan_approvals

| Column | Type | Required | Primary key | Default | Reference |
|---|---|---|---|---|---|
| plan_id | INTEGER | False | 1 |  | academic_plans.id |
| approved_by | INTEGER | True | 0 |  | users.id |
| approved_at | TEXT | True | 0 |  |  |

## academic_plans

| Column | Type | Required | Primary key | Default | Reference |
|---|---|---|---|---|---|
| id | INTEGER | False | 1 |  |  |
| course_id | INTEGER | True | 0 |  | courses.id |
| kind | TEXT | True | 0 |  |  |
| title | TEXT | True | 0 |  |  |
| version_label | TEXT | True | 0 |  |  |
| config | TEXT | True | 0 |  |  |
| revision | INTEGER | True | 0 | 1 |  |
| author_id | INTEGER | True | 0 |  | users.id |
| created_at | TEXT | True | 0 |  |  |

## academic_question_approvals

| Column | Type | Required | Primary key | Default | Reference |
|---|---|---|---|---|---|
| entry_id | INTEGER | False | 1 |  | academic_questions.id |
| approved_by | INTEGER | True | 0 |  | users.id |
| approved_at | TEXT | True | 0 |  |  |

## academic_questions

| Column | Type | Required | Primary key | Default | Reference |
|---|---|---|---|---|---|
| id | INTEGER | False | 1 |  |  |
| plan_id | INTEGER | True | 0 |  | academic_plans.id |
| candidate_code | TEXT | True | 0 |  |  |
| question_id | TEXT | True | 0 |  |  |
| status | TEXT | True | 0 |  |  |
| reason | TEXT | True | 0 |  |  |
| revision | INTEGER | True | 0 |  |  |
| author_id | INTEGER | True | 0 |  | users.id |
| created_at | TEXT | True | 0 |  |  |

## academic_roster

| Column | Type | Required | Primary key | Default | Reference |
|---|---|---|---|---|---|
| id | INTEGER | False | 1 |  |  |
| plan_id | INTEGER | True | 0 |  | academic_plans.id |
| candidate_code | TEXT | True | 0 |  |  |
| status | TEXT | True | 0 |  |  |
| reason | TEXT | True | 0 |  |  |
| revision | INTEGER | True | 0 |  |  |
| author_id | INTEGER | True | 0 |  | users.id |
| created_at | TEXT | True | 0 |  |  |

## academic_roster_approvals

| Column | Type | Required | Primary key | Default | Reference |
|---|---|---|---|---|---|
| roster_id | INTEGER | False | 1 |  | academic_roster.id |
| approved_by | INTEGER | True | 0 |  | users.id |
| approved_at | TEXT | True | 0 |  |  |

## academic_survey_approvals

| Column | Type | Required | Primary key | Default | Reference |
|---|---|---|---|---|---|
| survey_id | INTEGER | False | 1 |  | academic_surveys.id |
| approved_by | INTEGER | True | 0 |  | users.id |
| approved_at | TEXT | True | 0 |  |  |

## academic_surveys

| Column | Type | Required | Primary key | Default | Reference |
|---|---|---|---|---|---|
| id | INTEGER | False | 1 |  |  |
| plan_id | INTEGER | True | 0 |  | academic_governed_plans.id |
| outcome_id | TEXT | True | 0 |  |  |
| population_count | INTEGER | True | 0 |  |  |
| respondent_count | INTEGER | True | 0 |  |  |
| attained_count | INTEGER | True | 0 |  |  |
| reason | TEXT | True | 0 |  |  |
| evidence_reference | TEXT | True | 0 |  |  |
| revision | INTEGER | True | 0 |  |  |
| author_id | INTEGER | True | 0 |  | users.id |
| created_at | TEXT | True | 0 |  |  |

## appeals

| Column | Type | Required | Primary key | Default | Reference |
|---|---|---|---|---|---|
| id | INTEGER | False | 1 |  |  |
| response_id | INTEGER | True | 0 |  | responses.id |
| cycle | INTEGER | True | 0 |  |  |
| opened_by | INTEGER | True | 0 |  | users.id |
| reason | TEXT | True | 0 |  |  |
| status | TEXT | True | 0 |  |  |
| created_at | TEXT | True | 0 |  |  |
| resolved_at | TEXT | False | 0 |  |  |

## assurance_evidence_links

| Column | Type | Required | Primary key | Default | Reference |
|---|---|---|---|---|---|
| id | INTEGER | False | 1 |  |  |
| response_id | INTEGER | True | 0 |  | responses.id |
| course_id | INTEGER | True | 0 |  | courses.id |
| cycle | INTEGER | True | 0 |  |  |
| criterion_id | TEXT | True | 0 |  |  |
| version | INTEGER | True | 0 |  |  |
| prior_link_id | INTEGER | False | 0 |  | assurance_evidence_links.id |
| body | TEXT | True | 0 |  |  |
| reason_code | TEXT | True | 0 |  |  |
| reason | TEXT | True | 0 |  |  |
| actor_id | INTEGER | True | 0 |  | users.id |
| created_at | TEXT | True | 0 |  |  |

## assurance_monitor_runs

| Column | Type | Required | Primary key | Default | Reference |
|---|---|---|---|---|---|
| id | INTEGER | False | 1 |  |  |
| schedule_id | INTEGER | True | 0 |  | assurance_monitor_schedules.id |
| course_id | INTEGER | True | 0 |  | courses.id |
| due_slot | INTEGER | True | 0 |  |  |
| status | TEXT | True | 0 |  |  |
| window_id | INTEGER | False | 0 |  | governance_windows.id |
| body | TEXT | True | 0 |  |  |
| created_at | TEXT | True | 0 |  |  |

## assurance_monitor_schedules

| Column | Type | Required | Primary key | Default | Reference |
|---|---|---|---|---|---|
| id | INTEGER | False | 1 |  |  |
| asset_id | INTEGER | True | 0 |  | governance_assets.id |
| course_id | INTEGER | True | 0 |  | courses.id |
| interval_minutes | INTEGER | True | 0 |  |  |
| author_id | INTEGER | True | 0 |  | users.id |
| reason | TEXT | True | 0 |  |  |
| created_at | TEXT | True | 0 |  |  |

## assurance_review_corrections

| Column | Type | Required | Primary key | Default | Reference |
|---|---|---|---|---|---|
| id | INTEGER | False | 1 |  |  |
| review_id | INTEGER | True | 0 |  | reviews.id |
| response_id | INTEGER | True | 0 |  | responses.id |
| course_id | INTEGER | True | 0 |  | courses.id |
| cycle | INTEGER | True | 0 |  |  |
| version | INTEGER | True | 0 |  |  |
| prior_correction_id | INTEGER | False | 0 |  | assurance_review_corrections.id |
| mark | REAL | True | 0 |  |  |
| criterion_marks | TEXT | True | 0 |  |  |
| reason_code | TEXT | True | 0 |  |  |
| reason | TEXT | True | 0 |  |  |
| feedback | TEXT | True | 0 |  |  |
| actor_id | INTEGER | True | 0 |  | users.id |
| created_at | TEXT | True | 0 |  |  |
| payload_sha256 | TEXT | True | 0 |  |  |

## assurance_review_seals

| Column | Type | Required | Primary key | Default | Reference |
|---|---|---|---|---|---|
| review_id | INTEGER | False | 1 |  | reviews.id |
| initial_action | TEXT | True | 0 | 'independent_review' |  |
| reason_code | TEXT | True | 0 |  |  |
| created_at | TEXT | True | 0 |  |  |

## assurance_schedule_approvals

| Column | Type | Required | Primary key | Default | Reference |
|---|---|---|---|---|---|
| schedule_id | INTEGER | False | 1 |  | assurance_monitor_schedules.id |
| approved_by | INTEGER | True | 0 |  | users.id |
| approved_at | TEXT | True | 0 |  |  |

## assurance_schedule_disables

| Column | Type | Required | Primary key | Default | Reference |
|---|---|---|---|---|---|
| schedule_id | INTEGER | False | 1 |  | assurance_monitor_schedules.id |
| actor_id | INTEGER | True | 0 |  | users.id |
| reason | TEXT | True | 0 |  |  |
| created_at | TEXT | True | 0 |  |  |

## audit

| Column | Type | Required | Primary key | Default | Reference |
|---|---|---|---|---|---|
| seq | INTEGER | False | 1 |  |  |
| timestamp | TEXT | True | 0 |  |  |
| actor_id | INTEGER | False | 0 |  | users.id |
| action | TEXT | True | 0 |  |  |
| entity | TEXT | True | 0 |  |  |
| course_id | INTEGER | False | 0 |  | courses.id |
| payload | TEXT | True | 0 |  |  |
| prev_hash | TEXT | True | 0 |  |  |
| event_hash | TEXT | True | 0 |  |  |

## candidate_requests

| Column | Type | Required | Primary key | Default | Reference |
|---|---|---|---|---|---|
| id | INTEGER | False | 1 |  |  |
| course_id | INTEGER | True | 0 |  | courses.id |
| candidate_code | TEXT | True | 0 |  |  |
| response_id | INTEGER | True | 0 |  | responses.id |
| cycle | INTEGER | True | 0 |  |  |
| source_released_at | TEXT | True | 0 |  |  |
| reason | TEXT | True | 0 |  |  |
| token_id | INTEGER | True | 0 |  | candidate_tokens.id |
| idempotency_key | TEXT | True | 0 |  |  |
| request_hash | TEXT | True | 0 |  |  |
| status | TEXT | True | 0 | 'pending' |  |
| decision_reason | TEXT | False | 0 |  |  |
| decided_by | INTEGER | False | 0 |  | users.id |
| decided_at | TEXT | False | 0 |  |  |
| appeal_id | INTEGER | False | 0 |  | appeals.id |
| created_at | TEXT | True | 0 |  |  |

## candidate_tokens

| Column | Type | Required | Primary key | Default | Reference |
|---|---|---|---|---|---|
| id | INTEGER | False | 1 |  |  |
| course_id | INTEGER | True | 0 |  | courses.id |
| candidate_code | TEXT | True | 0 |  |  |
| token_hash | TEXT | True | 0 |  |  |
| issued_by | INTEGER | True | 0 |  | users.id |
| created_at | TEXT | True | 0 |  |  |
| expires_at | REAL | True | 0 |  |  |
| revoked_at | TEXT | False | 0 |  |  |
| revoked_by | INTEGER | False | 0 |  | users.id |
| revoke_reason | TEXT | False | 0 |  |  |

## course_members

| Column | Type | Required | Primary key | Default | Reference |
|---|---|---|---|---|---|
| course_id | INTEGER | True | 1 |  | courses.id |
| user_id | INTEGER | True | 2 |  | users.id |

## courses

| Column | Type | Required | Primary key | Default | Reference |
|---|---|---|---|---|---|
| id | INTEGER | False | 1 |  |  |
| code | TEXT | True | 0 |  |  |
| title | TEXT | True | 0 |  |  |
| created_at | TEXT | True | 0 |  |  |

## curriculum_chunks

| Column | Type | Required | Primary key | Default | Reference |
|---|---|---|---|---|---|
| id | INTEGER | False | 1 |  |  |
| source_id | INTEGER | True | 0 |  | curriculum_sources.id |
| chunk_key | TEXT | True | 0 |  |  |
| ordinal | INTEGER | True | 0 |  |  |
| anchor | TEXT | True | 0 |  |  |
| start_offset | INTEGER | True | 0 |  |  |
| end_offset | INTEGER | True | 0 |  |  |
| text | TEXT | True | 0 |  |  |
| text_sha256 | TEXT | True | 0 |  |  |
| tags_json | TEXT | True | 0 |  |  |

## curriculum_gold_approvals

| Column | Type | Required | Primary key | Default | Reference |
|---|---|---|---|---|---|
| gold_id | INTEGER | False | 1 |  | curriculum_gold_sets.id |
| approved_by | INTEGER | True | 0 |  | users.id |
| reason | TEXT | True | 0 |  |  |
| approved_at | TEXT | True | 0 |  |  |

## curriculum_gold_runs

| Column | Type | Required | Primary key | Default | Reference |
|---|---|---|---|---|---|
| id | INTEGER | False | 1 |  |  |
| gold_id | INTEGER | True | 0 |  | curriculum_gold_sets.id |
| source_id | INTEGER | True | 0 |  | curriculum_sources.id |
| result_json | TEXT | True | 0 |  |  |
| result_sha256 | TEXT | True | 0 |  |  |
| passed | INTEGER | True | 0 |  |  |
| actor_id | INTEGER | True | 0 |  | users.id |
| created_at | TEXT | True | 0 |  |  |

## curriculum_gold_sets

| Column | Type | Required | Primary key | Default | Reference |
|---|---|---|---|---|---|
| id | INTEGER | False | 1 |  |  |
| source_id | INTEGER | True | 0 |  | curriculum_sources.id |
| version_label | TEXT | True | 0 |  |  |
| config_json | TEXT | True | 0 |  |  |
| config_sha256 | TEXT | True | 0 |  |  |
| source_sha256 | TEXT | True | 0 |  |  |
| author_id | INTEGER | True | 0 |  | users.id |
| created_at | TEXT | True | 0 |  |  |

## curriculum_package_activations

| Column | Type | Required | Primary key | Default | Reference |
|---|---|---|---|---|---|
| id | INTEGER | False | 1 |  |  |
| course_id | INTEGER | True | 0 |  | courses.id |
| assessment_key | TEXT | True | 0 |  |  |
| package_id | INTEGER | True | 0 |  | packages.id |
| gold_run_id | INTEGER | False | 0 |  | curriculum_package_gold_runs.id |
| status | TEXT | True | 0 |  |  |
| reason | TEXT | True | 0 |  |  |
| actor_id | INTEGER | True | 0 |  | users.id |
| created_at | TEXT | True | 0 |  |  |

## curriculum_package_gold_approvals

| Column | Type | Required | Primary key | Default | Reference |
|---|---|---|---|---|---|
| gold_id | INTEGER | False | 1 |  | curriculum_package_gold_sets.id |
| approved_by | INTEGER | True | 0 |  | users.id |
| reason | TEXT | True | 0 |  |  |
| approved_at | TEXT | True | 0 |  |  |

## curriculum_package_gold_runs

| Column | Type | Required | Primary key | Default | Reference |
|---|---|---|---|---|---|
| id | INTEGER | False | 1 |  |  |
| gold_id | INTEGER | True | 0 |  | curriculum_package_gold_sets.id |
| package_id | INTEGER | True | 0 |  | packages.id |
| result_json | TEXT | True | 0 |  |  |
| result_sha256 | TEXT | True | 0 |  |  |
| passed | INTEGER | True | 0 |  |  |
| actor_id | INTEGER | True | 0 |  | users.id |
| created_at | TEXT | True | 0 |  |  |

## curriculum_package_gold_sets

| Column | Type | Required | Primary key | Default | Reference |
|---|---|---|---|---|---|
| id | INTEGER | False | 1 |  |  |
| package_id | INTEGER | True | 0 |  | packages.id |
| version_label | TEXT | True | 0 |  |  |
| config_json | TEXT | True | 0 |  |  |
| config_sha256 | TEXT | True | 0 |  |  |
| package_sha256 | TEXT | True | 0 |  |  |
| author_id | INTEGER | True | 0 |  | users.id |
| created_at | TEXT | True | 0 |  |  |

## curriculum_source_approvals

| Column | Type | Required | Primary key | Default | Reference |
|---|---|---|---|---|---|
| source_id | INTEGER | False | 1 |  | curriculum_sources.id |
| approved_by | INTEGER | True | 0 |  | users.id |
| reason | TEXT | True | 0 |  |  |
| approved_at | TEXT | True | 0 |  |  |

## curriculum_source_events

| Column | Type | Required | Primary key | Default | Reference |
|---|---|---|---|---|---|
| id | INTEGER | False | 1 |  |  |
| source_id | INTEGER | True | 0 |  | curriculum_sources.id |
| action | TEXT | True | 0 |  |  |
| gold_run_id | INTEGER | False | 0 |  | curriculum_gold_runs.id |
| reason | TEXT | True | 0 |  |  |
| actor_id | INTEGER | True | 0 |  | users.id |
| created_at | TEXT | True | 0 |  |  |

## curriculum_sources

| Column | Type | Required | Primary key | Default | Reference |
|---|---|---|---|---|---|
| id | INTEGER | False | 1 |  |  |
| course_id | INTEGER | True | 0 |  | courses.id |
| source_key | TEXT | True | 0 |  |  |
| title | TEXT | True | 0 |  |  |
| version_label | TEXT | True | 0 |  |  |
| filename | TEXT | True | 0 |  |  |
| format | TEXT | True | 0 |  |  |
| original | BLOB | True | 0 |  |  |
| original_sha256 | TEXT | True | 0 |  |  |
| rights_basis | TEXT | True | 0 |  |  |
| rights_reference | TEXT | True | 0 |  |  |
| access_class | TEXT | True | 0 |  |  |
| effective_from | TEXT | True | 0 |  |  |
| effective_until | TEXT | False | 0 |  |  |
| parser_json | TEXT | True | 0 |  |  |
| content_sha256 | TEXT | True | 0 |  |  |
| author_id | INTEGER | True | 0 |  | users.id |
| created_at | TEXT | True | 0 |  |  |

## decisions

| Column | Type | Required | Primary key | Default | Reference |
|---|---|---|---|---|---|
| id | INTEGER | False | 1 |  |  |
| response_id | INTEGER | True | 0 |  | responses.id |
| cycle | INTEGER | True | 0 |  |  |
| actor_id | INTEGER | True | 0 |  | users.id |
| mark | REAL | True | 0 |  |  |
| reason | TEXT | True | 0 |  |  |
| feedback | TEXT | True | 0 |  |  |
| kind | TEXT | True | 0 |  |  |
| created_at | TEXT | True | 0 |  |  |

## delivery_attempts

| Column | Type | Required | Primary key | Default | Reference |
|---|---|---|---|---|---|
| id | INTEGER | False | 1 |  |  |
| job_id | INTEGER | True | 0 |  | delivery_jobs.id |
| attempt | INTEGER | True | 0 |  |  |
| lease_token | TEXT | True | 0 |  |  |
| started_at | TEXT | True | 0 |  |  |
| finished_at | TEXT | False | 0 |  |  |
| outcome | TEXT | True | 0 | 'sending' |  |
| receipt | TEXT | True | 0 | '' |  |

## delivery_contacts

| Column | Type | Required | Primary key | Default | Reference |
|---|---|---|---|---|---|
| id | INTEGER | False | 1 |  |  |
| course_id | INTEGER | True | 0 |  | courses.id |
| candidate_code | TEXT | True | 0 |  |  |
| email | TEXT | True | 0 |  |  |
| revision | INTEGER | True | 0 |  |  |
| active | INTEGER | True | 0 |  |  |
| verified_by | INTEGER | True | 0 |  | users.id |
| verified_at | TEXT | True | 0 |  |  |
| reason | TEXT | True | 0 |  |  |

## delivery_events

| Column | Type | Required | Primary key | Default | Reference |
|---|---|---|---|---|---|
| id | INTEGER | False | 1 |  |  |
| job_id | INTEGER | True | 0 |  | delivery_jobs.id |
| actor_id | INTEGER | False | 0 |  | users.id |
| action | TEXT | True | 0 |  |  |
| reason | TEXT | True | 0 |  |  |
| created_at | TEXT | True | 0 |  |  |

## delivery_jobs

| Column | Type | Required | Primary key | Default | Reference |
|---|---|---|---|---|---|
| id | INTEGER | False | 1 |  |  |
| course_id | INTEGER | True | 0 |  | courses.id |
| channel | TEXT | True | 0 |  |  |
| batch_id | INTEGER | False | 0 |  | release_export_batches.id |
| notification_id | INTEGER | False | 0 |  | integration_notifications.id |
| contact_id | INTEGER | False | 0 |  | delivery_contacts.id |
| contact_revision | INTEGER | False | 0 |  |  |
| created_by | INTEGER | True | 0 |  | users.id |
| created_at | TEXT | True | 0 |  |  |
| idempotency_key | TEXT | True | 0 |  |  |
| request_hash | TEXT | True | 0 |  |  |
| send_key | TEXT | True | 0 |  |  |
| payload_sha256 | TEXT | True | 0 |  |  |
| status | TEXT | True | 0 | 'queued' |  |
| attempts | INTEGER | True | 0 | 0 |  |
| lease_token | TEXT | False | 0 |  |  |
| lease_until | REAL | False | 0 |  |  |
| receipt | TEXT | True | 0 | '' |  |
| last_outcome | TEXT | True | 0 | '' |  |
| updated_at | TEXT | True | 0 |  |  |
| target_hash | TEXT | True | 0 | '' |  |

## governance_asset_approvals

| Column | Type | Required | Primary key | Default | Reference |
|---|---|---|---|---|---|
| asset_id | INTEGER | False | 1 |  | governance_assets.id |
| approved_by | INTEGER | True | 0 |  | users.id |
| approved_at | TEXT | True | 0 |  |  |

## governance_asset_events

| Column | Type | Required | Primary key | Default | Reference |
|---|---|---|---|---|---|
| id | INTEGER | False | 1 |  |  |
| asset_id | INTEGER | True | 0 |  | governance_assets.id |
| status | TEXT | True | 0 |  |  |
| reason | TEXT | True | 0 |  |  |
| actor_id | INTEGER | True | 0 |  | users.id |
| created_at | TEXT | True | 0 |  |  |

## governance_assets

| Column | Type | Required | Primary key | Default | Reference |
|---|---|---|---|---|---|
| id | INTEGER | False | 1 |  |  |
| course_id | INTEGER | True | 0 |  | courses.id |
| package_id | INTEGER | True | 0 |  | packages.id |
| title | TEXT | True | 0 |  |  |
| version_label | TEXT | True | 0 |  |  |
| target | TEXT | True | 0 |  |  |
| body | TEXT | True | 0 |  |  |
| body_sha256 | TEXT | True | 0 |  |  |
| author_id | INTEGER | True | 0 |  | users.id |
| reason | TEXT | True | 0 |  |  |
| created_at | TEXT | True | 0 |  |  |

## governance_label_approvals

| Column | Type | Required | Primary key | Default | Reference |
|---|---|---|---|---|---|
| label_id | INTEGER | False | 1 |  | governance_labels.id |
| approved_by | INTEGER | True | 0 |  | users.id |
| approved_at | TEXT | True | 0 |  |  |

## governance_labels

| Column | Type | Required | Primary key | Default | Reference |
|---|---|---|---|---|---|
| id | INTEGER | False | 1 |  |  |
| course_id | INTEGER | True | 0 |  | courses.id |
| package_id | INTEGER | True | 0 |  | packages.id |
| response_id | INTEGER | True | 0 |  | responses.id |
| result_id | INTEGER | True | 0 |  | results.id |
| cycle | INTEGER | True | 0 |  |  |
| partition | TEXT | True | 0 |  |  |
| snapshot | TEXT | True | 0 |  |  |
| snapshot_sha256 | TEXT | True | 0 |  |  |
| author_id | INTEGER | True | 0 |  | users.id |
| reason | TEXT | True | 0 |  |  |
| created_at | TEXT | True | 0 |  |  |
| revision | INTEGER | True | 0 | 1 |  |
| replaces_label_id | INTEGER | False | 0 |  | governance_labels.id |

## governance_quick_assignments

| Column | Type | Required | Primary key | Default | Reference |
|---|---|---|---|---|---|
| id | INTEGER | False | 1 |  |  |
| course_id | INTEGER | True | 0 |  | courses.id |
| asset_id | INTEGER | True | 0 |  | governance_assets.id |
| response_id | INTEGER | True | 0 |  | responses.id |
| result_id | INTEGER | True | 0 |  | results.id |
| cycle | INTEGER | True | 0 |  |  |
| assigned_to | INTEGER | True | 0 |  | users.id |
| assigned_by | INTEGER | True | 0 |  | users.id |
| reason | TEXT | True | 0 |  |  |
| assessment | TEXT | True | 0 |  |  |
| created_at | TEXT | True | 0 |  |  |

## governance_quick_decisions

| Column | Type | Required | Primary key | Default | Reference |
|---|---|---|---|---|---|
| assignment_id | INTEGER | False | 1 |  | governance_quick_assignments.id |
| outcome | TEXT | True | 0 |  |  |
| reason | TEXT | True | 0 |  |  |
| evidence | TEXT | True | 0 |  |  |
| checked_by | INTEGER | True | 0 |  | users.id |
| checked_at | TEXT | True | 0 |  |  |

## governance_window_labels

| Column | Type | Required | Primary key | Default | Reference |
|---|---|---|---|---|---|
| window_id | INTEGER | True | 0 |  | governance_windows.id |
| asset_id | INTEGER | True | 1 |  | governance_assets.id |
| label_id | INTEGER | True | 2 |  | governance_labels.id |

## governance_windows

| Column | Type | Required | Primary key | Default | Reference |
|---|---|---|---|---|---|
| id | INTEGER | False | 1 |  |  |
| asset_id | INTEGER | True | 0 |  | governance_assets.id |
| course_id | INTEGER | True | 0 |  | courses.id |
| body | TEXT | True | 0 |  |  |
| body_sha256 | TEXT | True | 0 |  |  |
| actor_id | INTEGER | True | 0 |  | users.id |
| created_at | TEXT | True | 0 |  |  |

## ingestion_documents

| Column | Type | Required | Primary key | Default | Reference |
|---|---|---|---|---|---|
| id | INTEGER | False | 1 |  |  |
| course_id | INTEGER | True | 0 |  | courses.id |
| package_id | INTEGER | True | 0 |  | packages.id |
| candidate_code | TEXT | True | 0 |  |  |
| filename | TEXT | True | 0 |  |  |
| mime_type | TEXT | True | 0 |  |  |
| kind | TEXT | True | 0 |  |  |
| original | BLOB | True | 0 |  |  |
| sha256 | TEXT | True | 0 |  |  |
| page_count | INTEGER | True | 0 |  |  |
| uploaded_by | INTEGER | True | 0 |  | users.id |
| idempotency_key | TEXT | True | 0 |  |  |
| request_hash | TEXT | True | 0 |  |  |
| status | TEXT | True | 0 | 'draft' |  |
| revision | INTEGER | True | 0 | 1 |  |
| created_at | TEXT | True | 0 |  |  |
| updated_at | TEXT | True | 0 |  |  |

## ingestion_drafts

| Column | Type | Required | Primary key | Default | Reference |
|---|---|---|---|---|---|
| id | INTEGER | False | 1 |  |  |
| document_id | INTEGER | True | 0 |  | ingestion_documents.id |
| revision | INTEGER | True | 0 |  |  |
| text | TEXT | True | 0 |  |  |
| sha256 | TEXT | True | 0 |  |  |
| source | TEXT | True | 0 |  |  |
| actor_id | INTEGER | True | 0 |  | users.id |
| created_at | TEXT | True | 0 |  |  |

## ingestion_ocr_runs

| Column | Type | Required | Primary key | Default | Reference |
|---|---|---|---|---|---|
| id | INTEGER | False | 1 |  |  |
| document_id | INTEGER | True | 0 |  | ingestion_documents.id |
| document_revision | INTEGER | True | 0 |  |  |
| engine | TEXT | True | 0 |  |  |
| language | TEXT | True | 0 |  |  |
| status | TEXT | True | 0 |  |  |
| mean_confidence | REAL | False | 0 |  |  |
| word_count | INTEGER | True | 0 |  |  |
| text_sha256 | TEXT | False | 0 |  |  |
| pages_json | TEXT | True | 0 |  |  |
| error | TEXT | False | 0 |  |  |
| actor_id | INTEGER | True | 0 |  | users.id |
| created_at | TEXT | True | 0 |  |  |

## ingestion_pages

| Column | Type | Required | Primary key | Default | Reference |
|---|---|---|---|---|---|
| document_id | INTEGER | True | 1 |  | ingestion_documents.id |
| page_number | INTEGER | True | 2 |  |  |
| png | BLOB | True | 0 |  |  |
| sha256 | TEXT | True | 0 |  |  |
| width | INTEGER | True | 0 |  |  |
| height | INTEGER | True | 0 |  |  |

## ingestion_verifications

| Column | Type | Required | Primary key | Default | Reference |
|---|---|---|---|---|---|
| document_id | INTEGER | False | 1 |  | ingestion_documents.id |
| response_id | INTEGER | True | 0 |  | responses.id |
| draft_id | INTEGER | True | 0 |  | ingestion_drafts.id |
| verified_by | INTEGER | True | 0 |  | users.id |
| statement | TEXT | True | 0 |  |  |
| created_at | TEXT | True | 0 |  |  |
| request_hash | TEXT | True | 0 |  |  |

## integration_notification_reads

| Column | Type | Required | Primary key | Default | Reference |
|---|---|---|---|---|---|
| notification_id | INTEGER | True | 1 |  | integration_notifications.id |
| reader_key | TEXT | True | 2 |  |  |
| read_at | TEXT | True | 0 |  |  |

## integration_notifications

| Column | Type | Required | Primary key | Default | Reference |
|---|---|---|---|---|---|
| id | INTEGER | False | 1 |  |  |
| course_id | INTEGER | True | 0 |  | courses.id |
| candidate_code | TEXT | False | 0 |  |  |
| audience | TEXT | True | 0 |  |  |
| kind | TEXT | True | 0 |  |  |
| entity_id | INTEGER | True | 0 |  |  |
| message | TEXT | True | 0 |  |  |
| created_at | TEXT | True | 0 |  |  |

## jobs

| Column | Type | Required | Primary key | Default | Reference |
|---|---|---|---|---|---|
| id | INTEGER | False | 1 |  |  |
| response_id | INTEGER | True | 0 |  | responses.id |
| attempt | INTEGER | True | 0 |  |  |
| status | TEXT | True | 0 |  |  |
| lease_token | TEXT | False | 0 |  |  |
| lease_until | REAL | False | 0 |  |  |
| created_at | TEXT | True | 0 |  |  |
| started_at | TEXT | False | 0 |  |  |
| finished_at | TEXT | False | 0 |  |  |
| error | TEXT | False | 0 |  |  |

## login_limits

| Column | Type | Required | Primary key | Default | Reference |
|---|---|---|---|---|---|
| username_hash | TEXT | False | 1 |  |  |
| failures | INTEGER | True | 0 |  |  |
| locked_until | REAL | True | 0 |  |  |

## metadata

| Column | Type | Required | Primary key | Default | Reference |
|---|---|---|---|---|---|
| key | TEXT | False | 1 |  |  |
| value | TEXT | True | 0 |  |  |

## mfa_credentials

| Column | Type | Required | Primary key | Default | Reference |
|---|---|---|---|---|---|
| user_id | INTEGER | False | 1 |  | users.id |
| secret_ciphertext | TEXT | True | 0 |  |  |
| enabled | INTEGER | True | 0 | 0 |  |
| expires_at | REAL | True | 0 |  |  |
| last_step | INTEGER | True | 0 | -1 |  |
| failures | INTEGER | True | 0 | 0 |  |
| locked_until | REAL | True | 0 | 0 |  |
| created_at | TEXT | True | 0 |  |  |

## package_review_events

| Column | Type | Required | Primary key | Default | Reference |
|---|---|---|---|---|---|
| id | INTEGER | False | 1 |  |  |
| package_id | INTEGER | True | 0 |  | packages.id |
| actor_id | INTEGER | True | 0 |  | users.id |
| outcome | TEXT | True | 0 |  |  |
| reason | TEXT | True | 0 |  |  |
| created_at | TEXT | True | 0 |  |  |

## packages

| Column | Type | Required | Primary key | Default | Reference |
|---|---|---|---|---|---|
| id | INTEGER | False | 1 |  |  |
| course_id | INTEGER | True | 0 |  | courses.id |
| title | TEXT | True | 0 |  |  |
| version_label | TEXT | True | 0 |  |  |
| data | TEXT | True | 0 |  |  |
| status | TEXT | True | 0 |  |  |
| author_id | INTEGER | True | 0 |  | users.id |
| approved_by | INTEGER | False | 0 |  | users.id |
| created_at | TEXT | True | 0 |  |  |
| approved_at | TEXT | False | 0 |  |  |

## policies

| Column | Type | Required | Primary key | Default | Reference |
|---|---|---|---|---|---|
| course_id | INTEGER | False | 1 |  | courses.id |
| paused | INTEGER | True | 0 | 0 |  |
| reason | TEXT | True | 0 |  |  |
| updated_by | INTEGER | True | 0 |  | users.id |
| updated_at | TEXT | True | 0 |  |  |

## release_export_batches

| Column | Type | Required | Primary key | Default | Reference |
|---|---|---|---|---|---|
| id | INTEGER | False | 1 |  |  |
| course_id | INTEGER | True | 0 |  | courses.id |
| package_id | INTEGER | False | 0 |  | packages.id |
| format | TEXT | True | 0 |  |  |
| destination | TEXT | True | 0 |  |  |
| content | TEXT | True | 0 |  |  |
| content_sha256 | TEXT | True | 0 |  |  |
| manifest | TEXT | True | 0 |  |  |
| row_count | INTEGER | True | 0 |  |  |
| created_by | INTEGER | True | 0 |  | users.id |
| created_at | TEXT | True | 0 |  |  |
| idempotency_key | TEXT | True | 0 |  |  |
| request_hash | TEXT | True | 0 |  |  |
| status | TEXT | True | 0 | 'pending' |  |

## release_export_events

| Column | Type | Required | Primary key | Default | Reference |
|---|---|---|---|---|---|
| id | INTEGER | False | 1 |  |  |
| batch_id | INTEGER | True | 0 |  | release_export_batches.id |
| actor_id | INTEGER | True | 0 |  | users.id |
| action | TEXT | True | 0 |  |  |
| reason | TEXT | True | 0 |  |  |
| receipt | TEXT | True | 0 | '' |  |
| idempotency_key | TEXT | True | 0 |  |  |
| request_hash | TEXT | True | 0 |  |  |
| created_at | TEXT | True | 0 |  |  |

## replay_export_permissions

| Column | Type | Required | Primary key | Default | Reference |
|---|---|---|---|---|---|
| id | INTEGER | False | 1 |  |  |
| package_id | INTEGER | True | 0 |  | packages.id |
| grantee_id | INTEGER | True | 0 |  | users.id |
| package_sha256 | TEXT | True | 0 |  |  |
| purpose | TEXT | True | 0 |  |  |
| rights_reference | TEXT | True | 0 |  |  |
| expires_at | TEXT | True | 0 |  |  |
| requested_by | INTEGER | True | 0 |  | users.id |
| requested_at | TEXT | True | 0 |  |  |
| approved_by | INTEGER | False | 0 |  | users.id |
| approved_at | TEXT | False | 0 |  |  |
| revoked_at | TEXT | False | 0 |  |  |

## research_dataset_approvals

| Column | Type | Required | Primary key | Default | Reference |
|---|---|---|---|---|---|
| dataset_id | INTEGER | False | 1 |  | research_datasets.id |
| approved_by | INTEGER | True | 0 |  | users.id |
| reason | TEXT | True | 0 |  |  |
| approved_at | TEXT | True | 0 |  |  |

## research_datasets

| Column | Type | Required | Primary key | Default | Reference |
|---|---|---|---|---|---|
| id | INTEGER | False | 1 |  |  |
| course_id | INTEGER | True | 0 |  | courses.id |
| title | TEXT | True | 0 |  |  |
| source_reference | TEXT | True | 0 |  |  |
| ethics_reference | TEXT | True | 0 |  |  |
| body | TEXT | True | 0 |  |  |
| body_sha256 | TEXT | True | 0 |  |  |
| author_id | INTEGER | True | 0 |  | users.id |
| created_at | TEXT | True | 0 |  |  |

## research_run_attempts

| Column | Type | Required | Primary key | Default | Reference |
|---|---|---|---|---|---|
| id | INTEGER | False | 1 |  |  |
| run_id | INTEGER | True | 0 |  | research_runs.id |
| attempt | INTEGER | True | 0 |  |  |
| outcome | TEXT | True | 0 |  |  |
| body | TEXT | False | 0 |  |  |
| body_sha256 | TEXT | False | 0 |  |  |
| error | TEXT | False | 0 |  |  |
| started_at | TEXT | True | 0 |  |  |
| finished_at | TEXT | True | 0 |  |  |

## research_runs

| Column | Type | Required | Primary key | Default | Reference |
|---|---|---|---|---|---|
| id | INTEGER | False | 1 |  |  |
| dataset_id | INTEGER | True | 0 |  | research_datasets.id |
| course_id | INTEGER | True | 0 |  | courses.id |
| config | TEXT | True | 0 |  |  |
| config_sha256 | TEXT | True | 0 |  |  |
| requested_by | INTEGER | True | 0 |  | users.id |
| idempotency_key | TEXT | True | 0 |  |  |
| request_sha256 | TEXT | True | 0 |  |  |
| status | TEXT | True | 0 |  |  |
| lease_token | TEXT | False | 0 |  |  |
| lease_until | REAL | False | 0 |  |  |
| attempt | INTEGER | True | 0 | 0 |  |
| created_at | TEXT | True | 0 |  |  |
| updated_at | TEXT | True | 0 |  |  |

## response_replacements

| Column | Type | Required | Primary key | Default | Reference |
|---|---|---|---|---|---|
| original_id | INTEGER | False | 1 |  | responses.id |
| replacement_id | INTEGER | True | 0 |  | responses.id |
| reason | TEXT | True | 0 |  |  |
| actor_id | INTEGER | True | 0 |  | users.id |
| created_at | TEXT | True | 0 |  |  |

## responses

| Column | Type | Required | Primary key | Default | Reference |
|---|---|---|---|---|---|
| id | INTEGER | False | 1 |  |  |
| package_id | INTEGER | True | 0 |  | packages.id |
| course_id | INTEGER | True | 0 |  | courses.id |
| candidate_code | TEXT | True | 0 |  |  |
| answer | TEXT | True | 0 |  |  |
| answer_hash | TEXT | True | 0 |  |  |
| source_type | TEXT | True | 0 |  |  |
| transcription_confirmed | INTEGER | True | 0 |  |  |
| submitted_by | INTEGER | True | 0 |  | users.id |
| idempotency_key | TEXT | True | 0 |  |  |
| request_hash | TEXT | True | 0 |  |  |
| status | TEXT | True | 0 |  |  |
| final_mark | REAL | False | 0 |  |  |
| feedback | TEXT | True | 0 | '' |  |
| revision | INTEGER | True | 0 | 1 |  |
| cycle | INTEGER | True | 0 | 0 |  |
| created_at | TEXT | True | 0 |  |  |
| updated_at | TEXT | True | 0 |  |  |
| released_at | TEXT | False | 0 |  |  |

## results

| Column | Type | Required | Primary key | Default | Reference |
|---|---|---|---|---|---|
| id | INTEGER | False | 1 |  |  |
| response_id | INTEGER | True | 0 |  | responses.id |
| job_id | INTEGER | True | 0 |  | jobs.id |
| result_json | TEXT | False | 0 |  |  |
| error | TEXT | False | 0 |  |  |
| created_at | TEXT | True | 0 |  |  |

## reviews

| Column | Type | Required | Primary key | Default | Reference |
|---|---|---|---|---|---|
| id | INTEGER | False | 1 |  |  |
| response_id | INTEGER | True | 0 |  | responses.id |
| cycle | INTEGER | True | 0 |  |  |
| reviewer_id | INTEGER | True | 0 |  | users.id |
| mark | REAL | True | 0 |  |  |
| reason | TEXT | True | 0 |  |  |
| criterion_marks | TEXT | True | 0 |  |  |
| feedback | TEXT | True | 0 |  |  |
| created_at | TEXT | True | 0 |  |  |

## selective_assignments

| Column | Type | Required | Primary key | Default | Reference |
|---|---|---|---|---|---|
| id | INTEGER | False | 1 |  |  |
| route_id | INTEGER | True | 0 |  | selective_routes.id |
| version | INTEGER | True | 0 |  |  |
| assigned_to | INTEGER | True | 0 |  | users.id |
| assigned_by | INTEGER | True | 0 |  | users.id |
| reason | TEXT | True | 0 |  |  |
| created_at | TEXT | True | 0 |  |  |

## selective_checks

| Column | Type | Required | Primary key | Default | Reference |
|---|---|---|---|---|---|
| route_id | INTEGER | False | 1 |  | selective_routes.id |
| assignment_id | INTEGER | True | 0 |  | selective_assignments.id |
| outcome | TEXT | True | 0 |  |  |
| mark | REAL | False | 0 |  |  |
| criterion_marks | TEXT | True | 0 |  |  |
| critical_error_missed | INTEGER | True | 0 |  |  |
| audit_error | INTEGER | True | 0 |  |  |
| feedback | TEXT | True | 0 |  |  |
| evidence | TEXT | True | 0 |  |  |
| reason | TEXT | True | 0 |  |  |
| checked_by | INTEGER | True | 0 |  | users.id |
| created_at | TEXT | True | 0 |  |  |

## selective_exposures

| Column | Type | Required | Primary key | Default | Reference |
|---|---|---|---|---|---|
| response_id | INTEGER | True | 1 |  | responses.id |
| user_id | INTEGER | True | 2 |  | users.id |
| first_route_id | INTEGER | True | 0 |  | selective_routes.id |
| created_at | TEXT | True | 0 |  |  |

## selective_policies

| Column | Type | Required | Primary key | Default | Reference |
|---|---|---|---|---|---|
| id | INTEGER | False | 1 |  |  |
| course_id | INTEGER | True | 0 |  | courses.id |
| package_id | INTEGER | True | 0 |  | packages.id |
| asset_id | INTEGER | True | 0 |  | governance_assets.id |
| context | TEXT | True | 0 |  |  |
| title | TEXT | True | 0 |  |  |
| version | INTEGER | True | 0 |  |  |
| body | TEXT | True | 0 |  |  |
| body_sha256 | TEXT | True | 0 |  |  |
| author_id | INTEGER | True | 0 |  | users.id |
| reason | TEXT | True | 0 |  |  |
| created_at | TEXT | True | 0 |  |  |

## selective_policy_approvals

| Column | Type | Required | Primary key | Default | Reference |
|---|---|---|---|---|---|
| policy_id | INTEGER | False | 1 |  | selective_policies.id |
| approved_by | INTEGER | True | 0 |  | users.id |
| approved_at | TEXT | True | 0 |  |  |

## selective_policy_events

| Column | Type | Required | Primary key | Default | Reference |
|---|---|---|---|---|---|
| id | INTEGER | False | 1 |  |  |
| policy_id | INTEGER | True | 0 |  | selective_policies.id |
| status | TEXT | True | 0 |  |  |
| actor_id | INTEGER | True | 0 |  | users.id |
| reason | TEXT | True | 0 |  |  |
| created_at | TEXT | True | 0 |  |  |

## selective_routes

| Column | Type | Required | Primary key | Default | Reference |
|---|---|---|---|---|---|
| id | INTEGER | False | 1 |  |  |
| course_id | INTEGER | True | 0 |  | courses.id |
| response_id | INTEGER | True | 0 |  | responses.id |
| result_id | INTEGER | False | 0 |  | results.id |
| policy_id | INTEGER | True | 0 |  | selective_policies.id |
| cycle | INTEGER | True | 0 |  |  |
| version | INTEGER | True | 0 |  |  |
| route | TEXT | True | 0 |  |  |
| body | TEXT | True | 0 |  |  |
| body_sha256 | TEXT | True | 0 |  |  |
| actor_id | INTEGER | False | 0 |  | users.id |
| actor_key | TEXT | True | 0 |  |  |
| idempotency_key | TEXT | True | 0 |  |  |
| request_hash | TEXT | True | 0 |  |  |
| created_at | TEXT | True | 0 |  |  |

## sessions

| Column | Type | Required | Primary key | Default | Reference |
|---|---|---|---|---|---|
| token_hash | TEXT | False | 1 |  |  |
| user_id | INTEGER | True | 0 |  | users.id |
| csrf | TEXT | True | 0 |  |  |
| expires_at | REAL | True | 0 |  |  |

## study_assignments

| Column | Type | Required | Primary key | Default | Reference |
|---|---|---|---|---|---|
| id | INTEGER | False | 1 |  |  |
| protocol_id | INTEGER | True | 0 |  | study_protocols.id |
| participant_id | INTEGER | True | 0 |  | users.id |
| case_id | INTEGER | True | 0 |  | study_cases.id |
| condition | TEXT | True | 0 |  |  |
| position | INTEGER | True | 0 |  |  |
| started_at | REAL | False | 0 |  |  |
| revealed_at | REAL | False | 0 |  |  |
| finished_at | REAL | False | 0 |  |  |

## study_cases

| Column | Type | Required | Primary key | Default | Reference |
|---|---|---|---|---|---|
| id | INTEGER | False | 1 |  |  |
| protocol_id | INTEGER | True | 0 |  | study_protocols.id |
| response_id | INTEGER | True | 0 |  | responses.id |
| result_id | INTEGER | True | 0 |  | results.id |
| snapshot | TEXT | True | 0 |  |  |
| snapshot_sha256 | TEXT | True | 0 |  |  |

## study_events

| Column | Type | Required | Primary key | Default | Reference |
|---|---|---|---|---|---|
| id | INTEGER | False | 1 |  |  |
| protocol_id | INTEGER | True | 0 |  | study_protocols.id |
| assignment_id | INTEGER | False | 0 |  | study_assignments.id |
| actor_id | INTEGER | True | 0 |  | users.id |
| kind | TEXT | True | 0 |  |  |
| payload | TEXT | True | 0 |  |  |
| recorded_at | REAL | True | 0 |  |  |

## study_feedback

| Column | Type | Required | Primary key | Default | Reference |
|---|---|---|---|---|---|
| protocol_id | INTEGER | True | 1 |  | study_protocols.id |
| participant_id | INTEGER | True | 2 |  | users.id |
| items | TEXT | True | 0 |  |  |
| comments | TEXT | True | 0 |  |  |
| comprehension | INTEGER | False | 0 |  |  |
| created_at | TEXT | True | 0 |  |  |

## study_judgments

| Column | Type | Required | Primary key | Default | Reference |
|---|---|---|---|---|---|
| assignment_id | INTEGER | True | 1 |  | study_assignments.id |
| stage | TEXT | True | 2 |  |  |
| criterion_marks | TEXT | True | 0 |  |  |
| mark | REAL | True | 0 |  |  |
| critical_error | INTEGER | True | 0 |  |  |
| reason | TEXT | True | 0 |  |  |
| intervention | TEXT | True | 0 |  |  |
| confidence | INTEGER | True | 0 |  |  |
| recorded_at | REAL | True | 0 |  |  |

## study_participants

| Column | Type | Required | Primary key | Default | Reference |
|---|---|---|---|---|---|
| protocol_id | INTEGER | True | 1 |  | study_protocols.id |
| user_id | INTEGER | True | 2 |  | users.id |
| invited_by | INTEGER | True | 0 |  | users.id |
| invited_at | TEXT | True | 0 |  |  |
| consented_at | TEXT | False | 0 |  |  |
| consent_digest | TEXT | False | 0 |  |  |
| withdrawn_at | TEXT | False | 0 |  |  |

## study_protocols

| Column | Type | Required | Primary key | Default | Reference |
|---|---|---|---|---|---|
| id | INTEGER | False | 1 |  |  |
| course_id | INTEGER | True | 0 |  | courses.id |
| title | TEXT | True | 0 |  |  |
| version_label | TEXT | True | 0 |  |  |
| approval_reference | TEXT | True | 0 |  |  |
| consent_notice | TEXT | True | 0 |  |  |
| config | TEXT | True | 0 |  |  |
| protocol_sha256 | TEXT | True | 0 |  |  |
| author_id | INTEGER | True | 0 |  | users.id |
| created_at | TEXT | True | 0 |  |  |
| approved_by | INTEGER | False | 0 |  | users.id |
| approved_at | TEXT | False | 0 |  |  |
| closed_at | TEXT | False | 0 |  |  |

## users

| Column | Type | Required | Primary key | Default | Reference |
|---|---|---|---|---|---|
| id | INTEGER | False | 1 |  |  |
| username | TEXT | True | 0 |  |  |
| password_hash | TEXT | True | 0 |  |  |
| role | TEXT | True | 0 |  |  |
| active | INTEGER | True | 0 | 1 |  |
| created_at | TEXT | True | 0 |  |  |

## workflow_assignment_events

| Column | Type | Required | Primary key | Default | Reference |
|---|---|---|---|---|---|
| id | INTEGER | False | 1 |  |  |
| response_id | INTEGER | True | 0 |  | responses.id |
| course_id | INTEGER | True | 0 |  | courses.id |
| cycle | INTEGER | True | 0 |  |  |
| slot | TEXT | True | 0 |  |  |
| user_id | INTEGER | False | 0 |  | users.id |
| due_at | TEXT | False | 0 |  |  |
| version | INTEGER | True | 0 |  |  |
| reason | TEXT | True | 0 |  |  |
| assigned_by | INTEGER | True | 0 |  | users.id |
| created_at | TEXT | True | 0 |  |  |

## workflow_conflicts

| Column | Type | Required | Primary key | Default | Reference |
|---|---|---|---|---|---|
| id | INTEGER | False | 1 |  |  |
| response_id | INTEGER | True | 0 |  | responses.id |
| course_id | INTEGER | True | 0 |  | courses.id |
| user_id | INTEGER | True | 0 |  | users.id |
| reason | TEXT | True | 0 |  |  |
| created_at | TEXT | True | 0 |  |  |

## workflow_issue_impacts

| Column | Type | Required | Primary key | Default | Reference |
|---|---|---|---|---|---|
| issue_id | INTEGER | True | 1 |  | workflow_issues.id |
| response_id | INTEGER | True | 2 |  | responses.id |
| source_cycle | INTEGER | True | 0 |  |  |
| source_status | TEXT | True | 0 |  |  |
| appeal_id | INTEGER | False | 0 |  | appeals.id |

## workflow_issue_inspections

| Column | Type | Required | Primary key | Default | Reference |
|---|---|---|---|---|---|
| issue_id | INTEGER | True | 1 |  | workflow_issues.id |
| user_id | INTEGER | True | 2 |  | users.id |
| created_at | TEXT | True | 0 |  |  |

## workflow_issues

| Column | Type | Required | Primary key | Default | Reference |
|---|---|---|---|---|---|
| id | INTEGER | False | 1 |  |  |
| package_id | INTEGER | True | 0 |  | packages.id |
| response_id | INTEGER | False | 0 |  | responses.id |
| course_id | INTEGER | True | 0 |  | courses.id |
| title | TEXT | True | 0 |  |  |
| reason | TEXT | True | 0 |  |  |
| opened_by | INTEGER | True | 0 |  | users.id |
| created_at | TEXT | True | 0 |  |  |
| status | TEXT | True | 0 | 'open' |  |
| version | INTEGER | True | 0 | 1 |  |
| resolution_reason | TEXT | False | 0 |  |  |
| replacement_package_id | INTEGER | False | 0 |  | packages.id |
| resolved_by | INTEGER | False | 0 |  | users.id |
| resolved_at | TEXT | False | 0 |  |  |

## workflow_policy_approvals

| Column | Type | Required | Primary key | Default | Reference |
|---|---|---|---|---|---|
| policy_id | INTEGER | False | 1 |  | workflow_policy_events.id |
| approved_by | INTEGER | True | 0 |  | users.id |
| approved_at | TEXT | True | 0 |  |  |

## workflow_policy_events

| Column | Type | Required | Primary key | Default | Reference |
|---|---|---|---|---|---|
| id | INTEGER | False | 1 |  |  |
| course_id | INTEGER | True | 0 |  | courses.id |
| version | INTEGER | True | 0 |  |  |
| required | INTEGER | True | 0 |  |  |
| reason | TEXT | True | 0 |  |  |
| actor_id | INTEGER | True | 0 |  | users.id |
| created_at | TEXT | True | 0 |  |  |
