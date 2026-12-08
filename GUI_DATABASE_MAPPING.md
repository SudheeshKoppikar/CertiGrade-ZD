# CertiGrade-ZD: GUI to Database Mapping (Phase 1)

This reference document details the complete end-to-end mapping between every GUI screen, frontend JavaScript component, HTTP API endpoint, backend service method, and SQLite database table in CertiGrade-ZD.

---

## 1. Authentication & Session Management

### Screen: Sign In / Welcome Screen
- **Frontend File**: [`certigrade/static/app.js`](file:///c:/Users/Sudheesh/OneDrive/Desktop/MajorProject/Certigrade_ZD_Implementation_Package/CertiGrade_ZD_Implementation_Package/certigrade/certigrade/static/app.js#L73-L78)
- **Component Function**: `loginPage()`
- **Button / Action**: "Sign in" (`<form>` submit)
- **HTTP Method & Endpoint**: `POST /api/login`
- **Service Function**: [`Service.login(username, password, otp)`](file:///c:/Users/Sudheesh/OneDrive/Desktop/MajorProject/Certigrade_ZD_Implementation_Package/CertiGrade_ZD_Implementation_Package/certigrade/certigrade/service.py#L310-L342)
- **Database Tables**:
  - `users`: Read user verification (`id`, `username`, `password_hash`, `role`, `active`)
  - `sessions`: Write new active session record (`token_hash`, `user_id`, `csrf`, `expires_at`)
  - `login_limits`: Track/reset failed attempts (`username_hash`, `failures`, `locked_until`)
  - `audit`: Append tamper-evident audit event (`action='login'`, `actor_id=user_id`)
- **Key Fields**: `username` (text), `password` (scrypt hash), `otp` (optional TOTP code), `token_hash` (SHA256 of session cookie), `csrf` (URL-safe token)
- **Relationships**: `sessions.user_id -> users.id`
- **CRUD Support**: Create session, Read user, Update login attempts
- **Status**: **IMPLEMENTED**

### Screen: Account Header / Logout
- **Frontend File**: [`certigrade/static/app.js`](file:///c:/Users/Sudheesh/OneDrive/Desktop/MajorProject/Certigrade_ZD_Implementation_Package/CertiGrade_ZD_Implementation_Package/certigrade/certigrade/static/app.js#L81)
- **Component Function**: `render()` (account header container)
- **Button / Action**: "Sign out"
- **HTTP Method & Endpoint**: `POST /api/logout`
- **Service Function**: [`Service.logout(token)`](file:///c:/Users/Sudheesh/OneDrive/Desktop/MajorProject/Certigrade_ZD_Implementation_Package/CertiGrade_ZD_Implementation_Package/certigrade/certigrade/service.py#L358-L363)
- **Database Tables**:
  - `sessions`: Delete session by `token_hash`
  - `audit`: Append audit event (`action='logout'`)
- **CRUD Support**: Delete session
- **Status**: **IMPLEMENTED**

### Screen: Change Password Dialog
- **Frontend File**: [`certigrade/static/app.js`](file:///c:/Users/Sudheesh/OneDrive/Desktop/MajorProject/Certigrade_ZD_Implementation_Package/CertiGrade_ZD_Implementation_Package/certigrade/certigrade/static/app.js#L254)
- **Component Function**: `passwordDialog()`
- **Button / Action**: "Change password"
- **HTTP Method & Endpoint**: `POST /api/password_change`
- **Service Function**: [`Service._action_password_change(db, user, data)`](file:///c:/Users/Sudheesh/OneDrive/Desktop/MajorProject/Certigrade_ZD_Implementation_Package/CertiGrade_ZD_Implementation_Package/certigrade/certigrade/service.py#L412-L422)
- **Database Tables**:
  - `users`: Update `password_hash`
  - `sessions`: Revoke all sessions for `user_id`
  - `audit`: Append audit event (`action='password_change'`)
- **CRUD Support**: Update password
- **Status**: **IMPLEMENTED**

---

## 2. Workspace Navigation & State Synchronization

### Screen: Global State & Scope Selector
- **Frontend File**: [`certigrade/static/app.js`](file:///c:/Users/Sudheesh/OneDrive/Desktop/MajorProject/Certigrade_ZD_Implementation_Package/CertiGrade_ZD_Implementation_Package/certigrade/certigrade/static/app.js#L43-L48)
- **Component Function**: `refresh()`, `render()`
- **HTTP Method & Endpoint**: `GET /api/state?course_id=...&page=...`
- **Service Function**: [`Service._action_state(db, user, data)`](file:///c:/Users/Sudheesh/OneDrive/Desktop/MajorProject/Certigrade_ZD_Implementation_Package/CertiGrade_ZD_Implementation_Package/certigrade/certigrade/service.py#L980-L1026)
- **Database Tables (Read-only)**:
  - `courses`, `course_members`, `users`, `packages`, `responses`, `results`, `reviews`, `decisions`, `appeals`, `jobs`, `policies`, `audit`, `curriculum_sources`, `academic_plans`
- **CRUD Support**: Read scoped application state
- **Status**: **IMPLEMENTED**

---

## 3. Administration (Admin Role)

### Screen: Administration -> Staff Accounts
- **Frontend File**: [`certigrade/static/app.js`](file:///c:/Users/Sudheesh/OneDrive/Desktop/MajorProject/Certigrade_ZD_Implementation_Package/CertiGrade_ZD_Implementation_Package/certigrade/certigrade/static/app.js#L248-L250)
- **Component Function**: `renderAdmin(target)`, `userDialog()`
- **Button / Action**: "+ Create account"
- **HTTP Method & Endpoint**: `POST /api/user_create`
- **Service Function**: [`Service._action_user_create(db, user, data)`](file:///c:/Users/Sudheesh/OneDrive/Desktop/MajorProject/Certigrade_ZD_Implementation_Package/CertiGrade_ZD_Implementation_Package/certigrade/certigrade/service.py#L385-L394)
- **Database Tables**:
  - `users`: Insert new user record (`id`, `username`, `password_hash`, `role`, `active`, `created_at`)
  - `audit`: Append audit event (`action='user_create'`, `entity_id=new_user_id`)
- **Key Fields**: `username` (alphanumeric 3-64 chars), `password` (scrypt hash, min 12 chars), `role` (one of 8 system roles)
- **CRUD Support**: Create User, Read Users, Update User (password reset / activate / deactivate)
- **Status**: **IMPLEMENTED**

### Screen: Administration -> Courses
- **Frontend File**: [`certigrade/static/app.js`](file:///c:/Users/Sudheesh/OneDrive/Desktop/MajorProject/Certigrade_ZD_Implementation_Package/CertiGrade_ZD_Implementation_Package/certigrade/certigrade/static/app.js#L248-L251)
- **Component Function**: `renderAdmin(target)`, `courseDialog()`
- **Button / Action**: "+ Create course"
- **HTTP Method & Endpoint**: `POST /api/course_create`
- **Service Function**: [`Service._action_course_create(db, user, data)`](file:///c:/Users/Sudheesh/OneDrive/Desktop/MajorProject/Certigrade_ZD_Implementation_Package/CertiGrade_ZD_Implementation_Package/certigrade/certigrade/service.py#L423-L430)
- **Database Tables**:
  - `courses`: Insert new course (`id`, `code`, `title`, `created_at`)
  - `audit`: Append audit event (`action='course_create'`, `entity_id=course_id`, `course_id=course_id`)
- **Key Fields**: `code` (string max 64 chars, e.g. `CS801-DIST`), `title` (text max 200 chars)
- **CRUD Support**: Create Course, Read Courses
- **Status**: **IMPLEMENTED**

### Screen: Administration -> Course Access
- **Frontend File**: [`certigrade/static/app.js`](file:///c:/Users/Sudheesh/OneDrive/Desktop/MajorProject/Certigrade_ZD_Implementation_Package/CertiGrade_ZD_Implementation_Package/certigrade/certigrade/static/app.js#L248-L252)
- **Component Function**: `renderAdmin(target)`, `memberDialog(id)`
- **Button / Action**: "Grant access" / "Revoke access"
- **HTTP Method & Endpoint**: `POST /api/member_add` / `POST /api/member_remove`
- **Service Function**: [`Service._action_member_add`](file:///c:/Users/Sudheesh/OneDrive/Desktop/MajorProject/Certigrade_ZD_Implementation_Package/CertiGrade_ZD_Implementation_Package/certigrade/certigrade/service.py#L432-L444) / [`Service._action_member_remove`](file:///c:/Users/Sudheesh/OneDrive/Desktop/MajorProject/Certigrade_ZD_Implementation_Package/CertiGrade_ZD_Implementation_Package/certigrade/certigrade/service.py#L446-L458)
- **Database Tables**:
  - `course_members`: Insert or Delete `(course_id, user_id)`
  - `audit`: Append audit event (`action='member_add'` or `'member_remove'`)
- **Relationships**:
  - `course_members.course_id -> courses.id`
  - `course_members.user_id -> users.id`
- **CRUD Support**: Create Membership, Read Memberships, Delete Membership
- **Status**: **IMPLEMENTED**

---

## 4. Question Packages & Analytic Rubrics (Owner & Moderator Roles)

### Screen: Question Packages -> Create Question Package
- **Frontend File**: [`certigrade/static/app.js`](file:///c:/Users/Sudheesh/OneDrive/Desktop/MajorProject/Certigrade_ZD_Implementation_Package/CertiGrade_ZD_Implementation_Package/certigrade/certigrade/static/app.js#L108-L154)
- **Component Function**: `renderPackages(target)`, `packageDialog(existing)`
- **Button / Action**: "+ Create question package" -> "Save immutable draft"
- **HTTP Method & Endpoint**: `POST /api/package_save`
- **Service Function**: [`Service._action_package_save(db, user, data)`](file:///c:/Users/Sudheesh/OneDrive/Desktop/MajorProject/Certigrade_ZD_Implementation_Package/CertiGrade_ZD_Implementation_Package/certigrade/certigrade/service.py#L510-L558)
- **Database Tables**:
  - `packages`: Insert draft package record (`id`, `course_id`, `title`, `version_label`, `data`, `status='draft'`, `author_id`, `created_at`)
  - `audit`: Append audit event (`action='package_save'`, `entity_id=package_id`, `course_id=course_id`)
- **Key Fields in `packages.data` (JSON)**:
  - `question`: Complete exam question prompt text
  - `max_mark`: Total maximum marks (e.g. 10.0)
  - `co`: Course outcome identifier (e.g. `CO4`)
  - `bloom`: Bloom taxonomy level (`L1`-`L6`)
  - `exam_date`: ISO assessment date (`YYYY-MM-DD`)
  - `criteria`: Array of analytic rubric criteria (`id`, `label`, `max_mark`, `concepts`, `dimension`)
  - `evidence`: Array of permitted reference evidence excerpts (`id`, `title`, `text`, `effective_date`, `effective_until`)
  - `fuzzy`: 5-level linguistic membership sets, 5x5 rule table, and hierarchy
- **Relationships**:
  - `packages.course_id -> courses.id`
  - `packages.author_id -> users.id`
- **CRUD Support**: Create Draft Package, Read Packages
- **Status**: **IMPLEMENTED**

### Screen: Question Packages -> Inspect Package & Independent Approval
- **Frontend File**: [`certigrade/static/app.js`](file:///c:/Users/Sudheesh/OneDrive/Desktop/MajorProject/Certigrade_ZD_Implementation_Package/CertiGrade_ZD_Implementation_Package/certigrade/certigrade/static/app.js#L113-L124)
- **Component Function**: `packageInspect(id)`
- **Button / Action**: "Approve package" / "Reject package" / "Archive package"
- **HTTP Method & Endpoint**:
  - `POST /api/package_approve` (Moderator role; author prohibited from approving own package)
  - `POST /api/package_reject` (Moderator role)
  - `POST /api/package_archive` (Author/Owner role)
- **Service Functions**:
  - [`Service._action_package_approve`](file:///c:/Users/Sudheesh/OneDrive/Desktop/MajorProject/Certigrade_ZD_Implementation_Package/CertiGrade_ZD_Implementation_Package/certigrade/certigrade/service.py#L560-L567)
  - [`Service._action_package_reject`](file:///c:/Users/Sudheesh/OneDrive/Desktop/MajorProject/Certigrade_ZD_Implementation_Package/CertiGrade_ZD_Implementation_Package/certigrade/certigrade/service.py#L569-L578)
  - [`Service._action_package_archive`](file:///c:/Users/Sudheesh/OneDrive/Desktop/MajorProject/Certigrade_ZD_Implementation_Package/CertiGrade_ZD_Implementation_Package/certigrade/certigrade/service.py#L580-L583)
- **Database Tables**:
  - `packages`: Update `status='approved'`, `approved_by=moderator_id`, `approved_at=timestamp`
  - `package_review_events`: Insert governance event (`package_id`, `reviewer_id`, `outcome='approved'|'rejected'`, `reason`, `created_at`)
  - `audit`: Append audit event (`action='package_approve'|'package_reject'|'package_archive'`)
- **Relationships**:
  - `packages.approved_by -> users.id`
  - `package_review_events.package_id -> packages.id`
  - `package_review_events.reviewer_id -> users.id`
- **CRUD Support**: Update Package Status, Read Package Review History
- **Status**: **IMPLEMENTED**

---

## 5. Curriculum Sources & Activation (Owner & Moderator Roles)

### Screen: Curriculum sources -> Register Source Version
- **Frontend File**: [`certigrade/static/curriculum_ui.js`](file:///c:/Users/Sudheesh/OneDrive/Desktop/MajorProject/Certigrade_ZD_Implementation_Package/CertiGrade_ZD_Implementation_Package/certigrade/certigrade/static/curriculum_ui.js#L12-L28)
- **Component Function**: `upload()`
- **Button / Action**: "+ Register source version"
- **HTTP Method & Endpoint**: `POST /api/curriculum_upload`
- **Service Function**: [`curriculum.execute(svc, user, 'curriculum_upload', data)`](file:///c:/Users/Sudheesh/OneDrive/Desktop/MajorProject/Certigrade_ZD_Implementation_Package/CertiGrade_ZD_Implementation_Package/certigrade/certigrade/curriculum.py#L204-L217)
- **Database Tables**:
  - `curriculum_sources`: Insert source metadata (`id`, `course_id`, `source_key`, `title`, `version_label`, `filename`, `rights_basis`, `rights_reference`, `access_class`, `effective_from`, `effective_until`, `format`, `original`, `original_sha256`, `parser_json`, `content_sha256`, `author_id`, `created_at`)
  - `curriculum_chunks`: Insert extracted, bounded anchored chunks (`source_id`, `chunk_key`, `ordinal`, `anchor`, `start_offset`, `end_offset`, `text`, `text_sha256`, `tags_json`)
  - `audit`: Append audit event (`action='curriculum_upload'`)
- **Relationships**:
  - `curriculum_sources.course_id -> courses.id`
  - `curriculum_chunks.source_id -> curriculum_sources.id`
- **CRUD Support**: Create Curriculum Source, Read Curriculum Sources and Chunks
- **Status**: **IMPLEMENTED**

### Screen: Curriculum sources -> Source Approval
- **Frontend File**: [`certigrade/static/curriculum_ui.js`](file:///c:/Users/Sudheesh/OneDrive/Desktop/MajorProject/Certigrade_ZD_Implementation_Package/CertiGrade_ZD_Implementation_Package/certigrade/certigrade/static/curriculum_ui.js#L29-L32)
- **Component Function**: `approve(source)`
- **Button / Action**: "Approve source and extraction"
- **HTTP Method & Endpoint**: `POST /api/curriculum_source_approve`
- **Service Function**: `curriculum.action(svc, db, actor, 'curriculum_source_approve', data)`
- **Database Tables**:
  - `curriculum_source_approvals`: Insert approval record (`source_id`, `approved_by`, `reason`, `approved_at`)
  - `audit`: Append audit event (`action='curriculum_source_approve'`)
- **CRUD Support**: Create Source Approval
- **Status**: **IMPLEMENTED**

---

## 6. Submissions & Intake Workflow (Operator Role)

### Screen: Submissions & review -> Submit Answer
- **Frontend File**: [`certigrade/static/app.js`](file:///c:/Users/Sudheesh/OneDrive/Desktop/MajorProject/Certigrade_ZD_Implementation_Package/CertiGrade_ZD_Implementation_Package/certigrade/certigrade/static/app.js#L165-L170)
- **Component Function**: `submissionDialog()`
- **Button / Action**: "+ Submit answer"
- **HTTP Method & Endpoint**: `POST /api/submit`
- **Service Function**: [`Service._action_submit(db, user, data)`](file:///c:/Users/Sudheesh/OneDrive/Desktop/MajorProject/Certigrade_ZD_Implementation_Package/CertiGrade_ZD_Implementation_Package/certigrade/certigrade/service.py#L625-L626) -> `_submit(db, user, data)`
- **Database Tables**:
  - `responses`: Insert student response record (`id`, `package_id`, `course_id`, `candidate_code`, `answer`, `answer_hash`, `source_type`, `transcription_confirmed`, `submitted_by`, `idempotency_key`, `request_hash`, `status='submitted'`, `revision=1`, `cycle=0`, `created_at`, `updated_at`)
  - `audit`: Append audit event (`action='submit'`, `entity_id=response_id`, `course_id=course_id`)
- **Key Fields**: `candidate_code` (pseudonymous, e.g. `CAND-801-01`), `answer` (text up to 20,000 chars), `source_type` (`typed` or `verified_transcription`), `idempotency_key` (UUID)
- **Relationships**:
  - `responses.package_id -> packages.id`
  - `responses.course_id -> courses.id`
  - `responses.submitted_by -> users.id`
- **CRUD Support**: Create Submission, Read Submissions
- **Status**: **IMPLEMENTED**

### Screen: Submissions & review -> Intake Correction & Replacement
- **Frontend File**: [`certigrade/static/app.js`](file:///c:/Users/Sudheesh/OneDrive/Desktop/MajorProject/Certigrade_ZD_Implementation_Package/CertiGrade_ZD_Implementation_Package/certigrade/certigrade/static/app.js#L198-L215)
- **Component Function**: `replacementDialog(r)`
- **Button / Action**: "Withdraw submission" -> "Create corrected replacement"
- **HTTP Method & Endpoint**:
  - `POST /api/withdraw`
  - `POST /api/response_replace`
- **Service Functions**:
  - [`Service._action_withdraw`](file:///c:/Users/Sudheesh/OneDrive/Desktop/MajorProject/Certigrade_ZD_Implementation_Package/CertiGrade_ZD_Implementation_Package/certigrade/certigrade/service.py#L935-L945)
  - [`Service._action_response_replace`](file:///c:/Users/Sudheesh/OneDrive/Desktop/MajorProject/Certigrade_ZD_Implementation_Package/CertiGrade_ZD_Implementation_Package/certigrade/certigrade/service.py#L628-L652)
- **Database Tables**:
  - `responses`: Original marked `status='withdrawn'`; new response inserted
  - `response_replacements`: Insert linkage (`original_id`, `replacement_id`, `reason`, `user_id`, `created_at`)
  - `audit`: Append audit events (`action='withdraw'` and `action='response_replace'`)
- **Relationships**:
  - `response_replacements.original_id -> responses.id`
  - `response_replacements.replacement_id -> responses.id`
  - `response_replacements.user_id -> users.id`
- **CRUD Support**: Withdraw (Soft-delete from active workflow), Create Replacement Linkage
- **Status**: **IMPLEMENTED**

---

## 7. Faculty Independent Review, Moderation & Release

### Screen: Case Dialog -> Record Independent Review (Reviewer Role)
- **Frontend File**: [`certigrade/static/app.js`](file:///c:/Users/Sudheesh/OneDrive/Desktop/MajorProject/Certigrade_ZD_Implementation_Package/CertiGrade_ZD_Implementation_Package/certigrade/certigrade/static/app.js#L224-L231)
- **Component Function**: `reviewDialog(r, p)`
- **Button / Action**: "Record independent review"
- **HTTP Method & Endpoint**: `POST /api/review`
- **Service Function**: [`Service._action_review(db, user, data)`](file:///c:/Users/Sudheesh/OneDrive/Desktop/MajorProject/Certigrade_ZD_Implementation_Package/CertiGrade_ZD_Implementation_Package/certigrade/certigrade/service.py#L808-L845)
- **Database Tables**:
  - `reviews`: Insert faculty review (`id`, `response_id`, `cycle`, `reviewer_id`, `mark`, `reason`, `reason_code`, `feedback`, `criterion_marks_json`, `created_at`)
  - `responses`: Update `status` to `'awaiting_review'` (1 review) or `'reviewed'` (2 distinct reviews)
  - `audit`: Append audit event (`action='review'`)
- **CRUD Support**: Create Review, Read Reviews
- **Status**: **IMPLEMENTED** (Faculty review supported; machine pre-fill deferred to Phase 2)

### Screen: Case Dialog -> Adjudicate Reviews (Moderator Role)
- **Frontend File**: [`certigrade/static/app.js`](file:///c:/Users/Users/Sudheesh/OneDrive/Desktop/MajorProject/Certigrade_ZD_Implementation_Package/CertiGrade_ZD_Implementation_Package/certigrade/certigrade/static/app.js#L232-L236)
- **Component Function**: `decisionDialog(r, p, 'adjudicate')`
- **Button / Action**: "Adjudicate reviews"
- **HTTP Method & Endpoint**: `POST /api/adjudicate`
- **Service Function**: [`Service._action_adjudicate(db, user, data)`](file:///c:/Users/Sudheesh/OneDrive/Desktop/MajorProject/Certigrade_ZD_Implementation_Package/CertiGrade_ZD_Implementation_Package/certigrade/certigrade/service.py#L847-L878)
- **Database Tables**:
  - `decisions`: Insert moderation record (`id`, `response_id`, `cycle`, `kind='adjudication'`, `actor_id`, `mark`, `reason`, `feedback`, `created_at`)
  - `responses`: Update `status='adjudicated'`, `final_mark=mark`, `feedback=feedback`
  - `audit`: Append audit event (`action='adjudicate'`)
- **CRUD Support**: Create Moderation Decision
- **Status**: **IMPLEMENTED**

### Screen: Case Dialog -> Release Final Result (Release Officer Role)
- **Frontend File**: [`certigrade/static/app.js`](file:///c:/Users/Sudheesh/OneDrive/Desktop/MajorProject/Certigrade_ZD_Implementation_Package/CertiGrade_ZD_Implementation_Package/certigrade/certigrade/static/app.js#L203)
- **Button / Action**: "Release final result"
- **HTTP Method & Endpoint**: `POST /api/release`
- **Service Function**: [`Service._action_release(db, user, data)`](file:///c:/Users/Sudheesh/OneDrive/Desktop/MajorProject/Certigrade_ZD_Implementation_Package/CertiGrade_ZD_Implementation_Package/certigrade/certigrade/service.py#L880-L905)
- **Database Tables**:
  - `responses`: Update `status='released'`, `released_at=timestamp`
  - `audit`: Append audit event (`action='release'`)
- **CRUD Support**: Update Release Status
- **Status**: **IMPLEMENTED**

---

## 8. Reports & Governance

### Screen: Reports & Exports
- **Frontend File**: [`certigrade/static/app.js`](file:///c:/Users/Sudheesh/OneDrive/Desktop/MajorProject/Certigrade_ZD_Implementation_Package/CertiGrade_ZD_Implementation_Package/certigrade/certigrade/static/app.js#L237-L245)
- **Component Function**: `renderReports(target)`, `downloadReport(kind, format, planId)`
- **Buttons / Actions**: Format download buttons: "CSV", "JSON", "PDF", "XLSX"
- **HTTP Method & Endpoint**: `GET /api/report?kind=...&format=...&course_id=...`
- **Service Function**: [`reports.export(report, fmt)`](file:///c:/Users/Sudheesh/OneDrive/Desktop/MajorProject/Certigrade_ZD_Implementation_Package/CertiGrade_ZD_Implementation_Package/certigrade/certigrade/reports.py#L1-L150)
- **Database Tables (Read-only)**:
  - Scoped data from `courses`, `packages`, `responses`, `results`, `reviews`, `decisions`, `audit`
- **CRUD Support**: Read / Export
- **Status**: **IMPLEMENTED**

### Screen: Governance -> Processing Policy & Audit Verification
- **Frontend File**: [`certigrade/static/app.js`](file:///c:/Users/Sudheesh/OneDrive/Desktop/MajorProject/Certigrade_ZD_Implementation_Package/CertiGrade_ZD_Implementation_Package/certigrade/certigrade/static/app.js#L255-L260)
- **Component Function**: `renderGovernance(target)`
- **Buttons / Actions**: "Pause processing" / "Resume processing", "Verify audit chain"
- **HTTP Method & Endpoints**:
  - `POST /api/policy`
  - `POST /api/audit_verify`
- **Service Functions**:
  - [`Service._action_policy`](file:///c:/Users/Sudheesh/OneDrive/Desktop/MajorProject/Certigrade_ZD_Implementation_Package/CertiGrade_ZD_Implementation_Package/certigrade/certigrade/service.py#L960-L974)
  - [`Service._action_audit_verify`](file:///c:/Users/Sudheesh/OneDrive/Desktop/MajorProject/Certigrade_ZD_Implementation_Package/CertiGrade_ZD_Implementation_Package/certigrade/certigrade/service.py#L976-L978)
- **Database Tables**:
  - `policies`: Upsert course pause state (`course_id`, `paused`, `reason`, `updated_at`, `updated_by`)
  - `audit`: Verify cryptographic SHA-256 hash chain over all historical audit records
- **CRUD Support**: Create/Update Policy, Read & Cryptographically Verify Audit Chain
- **Status**: **IMPLEMENTED**
