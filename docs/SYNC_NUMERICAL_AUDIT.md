# Numerical and controller synchronization audit

This audit compares the supplied dissertation method and worked example with
the executable numerical engine in the synchronized project. It covers
`certigrade/engine.py`, `fuzzy.py`, `adaptive.py`, `diagnostics.py`, their focused
tests, and their interfaces to retrieval and independent calibration. It does
not establish live-model accuracy, view independence or VCET acceptance.

## Reproduced defects and corrections

| Defect or unsupported inference | Correction and regression evidence |
|---|---|
| Floating-point cancellation made the overlap of an extremely narrow triangle exceed its own area. For vertices `[.5-1e-16,.5,.5+1e-16]`, the previous overlap was approximately `1.6653e-16` instead of `1.1102e-16`. | Degree-of-match geometry now uses exact rational arithmetic on validated binary64 vertices. Intersections, lower-envelope areas and ratios are computed before conversion to reporting floats. Tests cover adjacent vertices, positive subnormal supports, true zero area, symmetry, identical matches and overlap/union bounds over 75 deterministic generated pairs. |
| A positive exact area smaller than the minimum reporting float could be confused with a zero denominator. | Normalization uses the exact denominator. Reporting underflow retains exact fraction strings and a flag. A genuine singleton area remains zero and an area-normalized match remains undefined. |
| The finite-sample conformal order statistic could round down under a low-precision ambient Decimal context. With two residuals and alpha `.333`, the required rank is 3. | The numerical helper computes the ceiling using exact decimal-string rational semantics. Rank beyond the calibration count yields full bounded support; it is never clipped to the largest observed residual. Empty calibration also returns safe full range without representing a validated fit. |
| Analytic Decimal calculations inherited caller rounding and inexact traps despite setting precision. | Criterion expectations and totals now use an explicit precision-50, half-even Decimal context. A regression changes ambient precision, rounding and the Inexact trap and confirms identical retained decimal arithmetic. |
| Reranker reservations counted one generation per criterion, although actual candidate pools can require several batches. Long or escaped documents can require more batches than `ceil(count/8)`. | Retrieval exposes shared exact batch counting; the engine reserves all forthcoming reranker calls and output-token allowances before any reranker generation. Tests show 9 short documents across 2 criteria reserve 4 reranker generations, plus 3 judge calls, and replay reproduces the reservation. An oversized pool starts zero reranker calls. Retrieval's own tests separately cover actual HTTP batch counts and escaped-payload limits. |
| A reservation larger than the absolute validator bound raised generic ValueError before the declared budget failure. | Nonnegative integer reservation inputs are validated first; configured admission limits then raise BudgetExceeded without mutating reservations. |
| The first verifier was prevented from sharing judge weights, but a fallback could reuse those weights. A different alias could also reuse the initial verifier's weights. | Every attempt must differ from the judge digest, and a configured fallback must also differ from the initial verifier digest. Tests confirm the forbidden fallback never executes. Distinct weights do not establish statistical independence. |
| A single observed view was reported as perfectly stable. | Dispersion and stability are unavailable with fewer than two views. If adaptive evidence is adequate and a frozen extra is available, the controller obtains the next view before estimating dispersion; otherwise unresolved uncertainty remains explicit. |
| An unavailable component could hide another invalid present diagnostic. | All present composite inputs are validated before returning the missing-component result. NaN, infinity, boolean and out-of-range observations are rejected even when another input is null. |

No algorithm was changed merely to force the printed example or a favorable
monotonicity result. New code-path regressions are in
`tests/test_sync_numerical.py`; existing worked-example tests remain in
`tests/test_v14_method.py`.

## Executed verification

The following combined focused run completed successfully:

```sh
python -m unittest tests.test_engine tests.test_retrieval tests.test_v14_method tests.test_v14_diagnostics tests.test_sync_numerical tests.test_curriculum_v14 tests.test_experiments -q
```

Result: **266 tests passed in 10.350 seconds**, including the 16 new numerical
and controller regressions. This is the focused run recorded for this audit;
the independent release assurance report records any subsequent full-suite run.
The test providers and HTTP fixtures are deterministic local fixtures. Their
passing results are not empirical academic assessment performance.

## Dissertation statements requiring synchronization

| Topic | Executable behavior and necessary interpretation |
|---|---|
| Ordinal levels | Five fixed numeric levels: 0, .25, .5, .75, 1. Descriptors and approved maxima are configurable; an arbitrary numeric level scale is not an existing package option. |
| Criterion dimensions | Each criterion belongs to exactly one macro dimension. Splitting its weight across dimensions is not implemented. |
| Controlled observations | Seven registered prompt/order views are selectable. The schedule does not implement evidence dropout or changing judge model families. These views can be dependent. |
| Rule assets | Schema 2 requires a separately versioned 5-by-5 table for every internal hierarchy path. The original example has different `root.L` and `root` tables. Schema 1 preserves the shared-table configuration. |
| Monotonicity | Ordered membership sets and monotone consequent indices do not prove monotonicity of the final height score. With the default monotone table, singleton inputs (.16,.11) and (.17,.11) produce 1/28 and 1/32. The counterexample is retained as a limitation. |
| Possibility construction | The configuration explicitly selects bootstrap, exact empirical bootstrap, point, mean/sample-SD, median/MAD, percentile triangle or percentile trapezoid. No automatic multimodality detector or direct empirical histogram is implemented. |
| Matching arithmetic | Exact rational intersections and integrals refer to the supplied binary64 vertices, not unknown ideal real-number inputs. Reporting and later propagation still use bounded floating-point values. Symmetric overlap is explicitly defined as fuzzy Jaccard. |
| Ties | Zero total support returns no fuzzy mark. A tied maximum returns a null linguistic label and hard review flag; a nonzero provisional height mark can remain visible. |
| Measured R/G/O | Retrieval quality requires independently authored relevance, anchors and source quality. Grounding uses independently labeled, pinned verifier-bin support rates with disjoint validation. The built-in O is a TRAIN-only TF-IDF lexical-shift percentile, not a true OOD probability. Missing inputs leave c0 null. |
| Contradictions | An operational contradiction stops machine scoring. The worked example's constructed F=.7 is not completed-run telemetry from a contradiction that was accepted. |
| Calibration formula | Executed logistic/composite calibration uses standardized selected observed features and L2 regularization; coefficient signs are unconstrained. Beta and isotonic have separate monotonic restrictions. The temperature/bias example is conceptual and unfitted, not the implementation of the logistic option. |
| Conformal unit | Application and research assets use each complete independent student's maximum normalized residual. Rank exceeding the number of calibration students gives full support. The conditional coverage interpretation concerns included answers of a new exchangeable student cluster; it is not a subgroup or shift guarantee. |
| Judge schema | Actual closed output uses criterion `id`, five `probabilities`, exact `answer_spans` and `evidence` with `text`, `rationale`, `critical_error` and `contradiction`. No `insufficient_evidence`, `relation` or output `misconception_ids` field is implemented. Runtime also checks exact criterion IDs, probability sums and Unicode substrings. |

The semantic verifier's distinct model digest is a provenance/separation
requirement, not proof of independent errors. Likewise, bootstrap variability
across controlled prompts is a diagnostic possibility construction, not an
empirically justified confidence interval.

## Worked-example arithmetic retained and corrected

The original two printed six-decimal DM matrices and the two original rule
tables still give **6.72318205204979 / 10**, with raw fuzzy support **0.607330**.
The seven macro observations and their exact empirical-bootstrap widths form a
separate golden case. A finite seeded bootstrap is not forced to reproduce an
exact theoretical empirical-bootstrap deviation.

The mechanism observations use unrounded center `2.13125/3.5` and offsets
`[-.06,-.03,-.01,0,.01,.03,.06]`; accuracy and relevance use
`[-.04,-.02,-.01,0,.01,.02,.04]`. The exact empirical-bootstrap mean deviations
are `sqrt(.0092)/7` and `sqrt(.0042)/7`, respectively. Rounded display values
must not be substituted into exact-equality arithmetic without qualification.

For the original constructed component values, the corrected arithmetic is:

| Quantity | Value |
|---|---:|
| s1 | 0.543299 |
| s2 | 0.1943543 |
| c0 | 0.700770635 |
| c0 rounded to six decimal places | 0.700771 |
| logit(c0) | 0.8509702502945042 |
| logit(c0)/1.25 - .15 | 0.5307762002356034 |
| Illustrative sigmoid result | 0.6296641301468849 |

The final three-decimal illustrative result remains .630. The chosen parameters
T=1.25 and b=-.15 are unfitted illustration values. Their result is not a
measured VCET acceptability probability.

## Reproducibility and operational limits

The editorial handoff supplies 35 exact, uniquely matched and sequentially
verified source replacements in `numerical_revisions.json`. The original
attached TeX is preserved; the parent revision process applies these changes
to its canonical revised source. Chapter 6/7 and Appendix A/B edits preserve
heading labels and explicitly distinguish implementation, arithmetic examples
and empirical work still required.

Numerical code changes alter the engine code digest. Previously approved
calibration/configuration assets must not be silently reused across a changed
engine identity. Historical replay requires the archived code and matching
assets. Current tests confirm the corrected code's offline replay for its own
records. Final release assurance and institutional approval remain distinct
from this numerical audit.
