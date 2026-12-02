# Adversarial verification against live provider output

Fixture tests prove the code matches your fixture. They cannot prove the
provider matches your fixture. When integrating an external API, at least one
assertion must run against a REAL response.

## The failure this prevents

A typed response validator asserted `abs(score - weighted_mean(probabilities)) <= 0.001`.
The fixture was built to satisfy that exactly. The live provider rounded `score`
AND each probability to 2dp independently, so the drift reached 0.02.

Every real score answer was rejected with `invalid_score`. The feature was
unreachable in production while 10/10 fixture tests passed green — and the
paid gate was blamed for it first, because a closed gate produces the same
symptom (`unavailable`).

## Procedure

1. Call the live route with the EXACT question shape production sends. Not a
   simplified one-question probe; the dimension count changes the response.
2. Feed the raw response into the real validator unchanged.
3. Where it fails, MEASURE the actual spread over >=3 independent calls. Do not
   widen a tolerance to whatever makes one sample pass.
4. Fix the root cause. Prefer DERIVING the value from inputs you already
   trust over trusting a rounded derived field (`weighted = sum(i*p_i)`) and
   keep the provider's raw value alongside as evidence.
5. Re-run against live output, then attempt to REFUTE the loosened check with
   mutations that are genuinely bad. Every one must still be rejected.

## Refutation set used

| Mutation | Must still reject with |
|---|---|
| score far from weighted mean | `invalid_score` |
| probabilities not summing to 1 | `invalid_answer_distribution` |
| answer key missing | `answer_coverage_mismatch` |
| legend labels altered | `invalid_score` |
| model id wrong | `invalid_model` |
| confidence > 1 or NaN | `invalid_answer_distribution` |

A widened tolerance that accepts any of these is a leak, not a fix.

## Distinguishing gate failures from real failures

When an integration reports a single generic `unavailable`:

- Closed config gate -> reason is explicit and constant (`paid_route_not_claimed`,
  `missing_<key>`), byte-identical across calls.
- Real defect -> appears only after the gate is open, often as a distinct
  sub-reason (`invalid_score`).

Same top-level state, completely different root cause. Read `reason`, never
just `status`. Confirm with a direct authenticated call to the provider before
concluding the integration is fine.

## Assertion to leave behind

Pin the OBSERVED shape, not the ideal one:

```python
probs = {"0": 0.79, "1": 0.02, "2": 0.12, "3": 0.07}
weighted = sum(int(k) * float(v) for k, v in probs.items())
response["answers"][key]["probabilities"] = probs
response["answers"][key]["score"] = round(weighted - 0.02, 2)  # measured drift
cleaned, _ = validate_answers(response, questions)
self.assertAlmostEqual(cleaned[key]["score"], weighted, places=6)
self.assertAlmostEqual(cleaned[key]["reported_score"], weighted - 0.02, places=6)

far = copy.deepcopy(response); far["answers"][key]["score"] = 2.99
with self.assertRaises(ValueError):
    validate_answers(far, questions)
```

Both halves are required: one proves live-shaped input is accepted, the other
proves the loosened check is not a hole.

## Cost note

These probes cost fractions of a cent (~$0.00003/call at JEV/OpenRouter rates).
Run three, not one — a single sample cannot separate systematic rounding from
per-call noise, and guessing the tolerance is how you ship a 0.5 that only
happened to work on your screen.
