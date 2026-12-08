# Faculty corrections, evidence links, monitoring and benchmarks (1.4)

This module implements the faculty correction/reason-code and operational monitoring parts of dissertation requirements FR-17, FR-18 and FR-21. It preserves the summative workflow: two independent faculty reviews, independent moderation, separate release. Every machine result remains an aid to faculty; institution-approved formative routing is a separately governed workflow.

## What students install and run

Use the main 1.4 installation instructions to create a virtual environment, install the package and initialize or upgrade the SQLite database. The new `assurance_schema.sql` is applied automatically by `init`/`upgrade`; students must not paste SQL manually or modify a production database with a database editor. Existing 1.3 reviews remain valid historical reviews; their blindness cannot be retroactively certified.

After starting the web server and assessment worker, start the monitoring worker in another terminal from the project directory:

```console
python -m certigrade --db vcet.db monitor-worker --interval 30
```

The interval here is how often the worker looks for due schedules. Each approved schedule separately defines its monitoring interval in minutes. For an operating-system scheduled job, run:

```console
python -m certigrade --db vcet.db monitor-worker --once
```

Repeated invocations within the same schedule slot are safe. A unique `(schedule_id, due_slot)` database constraint and serialized transaction prevent duplicate monitoring windows. Stopping the worker does not keep formative acceptance enabled indefinitely: decision/publication gates check whether monitoring has expired.

## Correct a faculty review without losing its original record

1. Sign in as the assigned reviewer, open **Submissions & review**, then open the response.
2. Inspect the approved rubric and response and submit criterion marks and the independent review reason. A new review is sealed as a review recorded under the 1.4 blind workflow. An initial reason category defaults to `manual_assessment` when an older client does not supply one.
3. Until the second reviewer submits, machine output and other reviews remain hidden. Your own review is available in **Corrections & assurance**.
4. If you discover an error during that blind window, reopen the response and choose **Correct blind review**. Enter all corrected criterion marks; the GUI computes their total. Select a reason category, explain the correction and update feedback.
5. Submit once. The server checks course membership, current response revision, review author, correction version, criterion bounds, exact total, assignment expiry and conflicts. It appends a new correction and advances the response revision. The original row remains unchanged.
6. Once the second review exists, an adjudication exists, the response cycle changes or an assignment expires, blind correction is closed. Resolve differences through the independent moderator; after release, use the formal appeal workflow. Completed review assignments are not renewed to reopen a closed correction window.
7. The moderator and authorized reports see the latest effective review values. Original participant IDs remain the basis for independent-moderator and release exclusions. The correction report retains every previous value, reason, actor, predecessor ID and digest.

A migrated 1.3 review is deliberately **unsealed**. It may already have exposed the machine result under the former workflow; it therefore cannot be corrected while claiming continued blindness. Independent adjudication/appeal remains available.

## Relink supporting evidence

1. Open the response as an authorized assigned reviewer or moderator and choose **Link faculty evidence**.
2. Select the rubric criterion and exact approved source. Read both the stored answer and the source text displayed in the dialog.
3. Enter a start and end offset for the answer and source excerpts. Offsets use Unicode code points, start inclusive and end exclusive. For the first nine characters in `Isolation and virtual memory.`, use start `0`, end `9`; the exact extracted text is `Isolation`.
4. Choose `supports`, `contradicts` or `insufficient`, choose a reason category and write the justification.
5. The server checks exact text equality, authorized package source membership, the source's effective date and optional inclusive end date, criterion ID and current response cycle. Unknown or fabricated IDs, malformed ranges and stale edits fail.
6. The original model trace remains unchanged. A new immutable faculty annotation stores the exact spans, source and answer digests, relation, actor and whether the annotation was entered while blind. A later annotation supersedes only that actor's prior link for that criterion; it does not overwrite peers' annotations.
7. Peer annotations stay hidden during independent review. A user's own annotations remain inspectable. Evidence links do not change marks, response status, or publication state.

Reason categories are `manual_assessment`, `arithmetic`, `rubric_application`, `misread_response`, `alternative_valid`, `missing_evidence`, `mislinked_evidence`, `span_boundary` and `contradiction`. A category never replaces the explanatory comment.

## Configure scheduled calibration monitoring

Monitoring is possible only after actual double-marked, independently adjudicated reference labels have been registered and approved in **Calibration & monitoring**, and an exact-provenance calibration asset has independent approval. Demo model results cannot become real calibration assets. The unit-test fixtures are explicitly synthetic and are not VCET evidence.

1. As the course owner, open **Corrections & assurance** and choose **Create monitoring schedule**.
2. Select an active approved calibration asset, enter an interval from 5 to 43,200 minutes and justify the schedule. The schedule is immutable and pending approval.
3. A different authorized moderator opens the same page and independently approves the schedule.
4. Run the monitoring worker. The first run becomes due one schedule interval after approval.
5. Each run uses every currently registered, unused monitoring label for the exact asset binding. A favourable subset cannot be selected. Pending approval, fewer than the required distinct students or stale labels make a window invalid.
6. The worker rechecks the persisted author's active owner role and course membership. It does not invent a service user or borrow another account's authority.
7. A valid run stores the existing governance metrics and immutable schedule-run evidence. A missing-label, invalid, failed or blocked run suspends the asset. Existing calibration error/coverage breach rules also suspend the asset and may pause the course according to its approved policy.
8. Formative acceptance additionally requires a current successful scheduled window. Missing or disabled schedules, missing initial windows, failed runs, stale timestamps, corrected monitoring labels and changed reference cycles fail closed at the routing gate, even if the worker has stopped.
9. To recover, investigate the recorded reason, correct and independently approve real reference labels as needed, independently reactivate the appropriate asset under existing governance controls and obtain a new valid monitoring run. Do not reactivate by editing SQL.
10. Use **Disable** to stop a schedule immediately. Its history remains available. To change its interval, disable it and create/approve a replacement; an old approval is not reused for changed terms.

Scheduled runs are labeled `completed`, `invalid`, `no_labels`, `blocked` or `failed`. `completed` means the required monitoring calculation ran on a valid registered window; it is not an institutional acceptance certificate. Scope excludes unregistered population outcomes.

## Export records

**Reports & exports** adds three course-scoped reports, each available as CSV, XLSX, PDF and JSON:

| Report | Contents |
|---|---|
| `assurance_corrections` | Append-only review correction chain, criterion values, reasons, actor and digest |
| `assurance_evidence` | Faculty exact-span links, source/answer hashes, relation, reasons and version history |
| `assurance_monitoring` | Scheduled execution slots, status, underlying monitoring-window ID and retained result |

Blind-review restrictions apply to report rows as well as the GUI. Authorized marking roles do not gain hidden peer content through an export. Detailed scheduled monitoring bodies are withheld from moderators who are marking; authorized owner/analysis/audit roles can inspect the operational evidence.

## Reproduce performance measurements

The benchmark is separate from correctness/academic accuracy tests. It performs actual calls to the selected engine and records failed attempts in the denominator. Prepare a permitted package JSON and a cases file:

```json
[
  {"id":"complete-1","answer":"Isolation separates processes. Virtual memory maps addresses."},
  {"id":"partial-1","answer":"Isolation separates processes."}
]
```

Run a explicitly synthetic demonstration measurement:

```console
python tools/v14_benchmark.py --package examples/assessment_package.json --cases examples/v14_benchmark_cases.json --mode demo --workers 2 --repetitions 3 --warmups 1 --output artifacts/v14_benchmark_demo.json
```

Both example files are included. For an approved course package, export the package's `data` object to a local JSON file and supply that path. The package report wraps this object with report metadata and must not be passed wholesale.

For real measurements, install the chosen model locally and record its actual SHA-256 digest from the model inventory; use the exact installed model name and digest, not example values:

```console
python tools/v14_benchmark.py --package approved_package.json --cases examples/v14_benchmark_cases.json --mode live --model YOUR_INSTALLED_MODEL --expected-digest YOUR_ACTUAL_MODEL_DIGEST --workers 1 --repetitions 3 --warmups 1 --output artifacts/v14_benchmark_live.json
```

A missing service, wrong digest, invalid output or stopped score is recorded as a failure; live mode never silently substitutes the demo provider. The command returns exit status 1 if any measured request fails. Warmups remain visible in a separate section and are excluded from measured throughput. Latencies include provider initialization, retrieval, judge views and deterministic scoring. Output includes hardware/runtime metadata, input hashes, all-attempt and successful-only p50/p95/p99 latency, throughput, failure rate and each attempt's flags/provider manifest. Answer text is not copied into the output. RAM peak covers the benchmark client process, not the external model server. GPU utilization is explicitly unmeasured. A production web/database load test and measured model-server memory remain separate experiments.

## Verification

```console
python -m unittest tests.test_v14_assurance tests.test_v14_benchmark -v
```

These tests execute persisted SQLite transactions, immutable-history triggers, author/course permissions, blind-review gates, stale edits, exact spans, assignment expiry, all four exports, scheduled monitoring on approved synthetic faculty reference fixtures, duplicate-slot prevention, failed/lost-authority suspension, stale monitoring and benchmark failure accounting. They do not claim that synthetic labels establish model accuracy or VCET approval.
