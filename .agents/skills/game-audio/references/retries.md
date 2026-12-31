# Generation retries and recovery

Audio generation requests cover bounded recovery from transient service errors. Do not ask again merely because the first request returned HTTP 500. The Gemini and ElevenLabs runtime adapters default to **two retries after the initial attempt** (`max_retries: 2`, three attempts total per take). Set `0` when retries are unwanted; the validated range is 0–5. This applies to synthesis, not to creating or keeping a [character voice](elevenlabs-voices.md#design-a-voice): those are sent once, and even HTTP 500 counts as unclear. Sounds from `hub-soundgen` follow that skill's own recovery instead: look the job up, never resubmit it.

| Result | Action |
| --- | --- |
| HTTP 500, 502, 503, 504 | Retry the same failed take with backoff, preserving the request |
| HTTP 429 rate/concurrency limit | Wait, then retry within the same limit |
| Daily quota exhausted, payment, authentication, permission or invalid-request error | Report the actual prerequisite; do not repeat an unchanged request |
| Timeout/disconnect with no complete response, interrupted successful audio stream, malformed successful response | Inspect the existing receipt/result first; another POST could duplicate a completed generation |
| Provider WAV/MP3 or complete response already saved; export/finishing failed | Resume local work using that result; no new generation |

The usual delay is approximately 2 seconds, then 4 seconds. Honor `Retry-After` when longer. A provider cooldown exceeding 60 seconds is saved and reported with a resume time; do not bypass it by creating a new job. The same job can resume after that time with its remaining allowance.

Every attempt is recorded in `remote.json` before submission. The receipt retains cumulative `remote_posts`, its fixed `max_attempts`, and an `attempts` history with statuses and returned IDs. Resuming does not reset the cap. It also never changes provider, voice, model, text or host, and does not repeat completed takes in a batch. After exhausting the cap, report the failure and completed files; do not loop under fresh names.

Use `resume JOB_ID` (or `resume JOB_ID --async`) on the original execution host. Older Gemini/ElevenLabs audio receipts that recorded an explicit transient HTTP failure as `unknown` can now resume within the same bounded policy, provided no partial/successful output needs reconciliation. An old transport timeout remains uncertain. Preserve the old receipt in the attempt history; do not delete it to enable a retry.

Retries can still incur provider charges; an HTTP error is not a guarantee of zero billing. `plan` reports normal `remote_calls`, retry-inclusive `max_remote_calls`, and per-take `automatic_paid_retries`. ElevenLabs `estimated_credits` covers the requested takes and `estimated_max_credits` the worst case with every retry. `max_credits` blocks a request whose takes do not fit. While the job runs, an attempt without a bill counts as fully billed, and a retry or take that could pass the limit is not sent; the finished takes stay. Gemini billing is not measured in ElevenLabs credits. Existing music credit-estimation limits still apply.

For plugin generation, apply the same attempt cap and recorded error classification only when that tool exposes a clear HTTP failure and usable attempt identity. Prefer the tracked runtime when a plugin cannot support recovery. Do not treat a generic tool error or missing response as proof that generation failed, and do not switch transports to retry an uncertain request.

Checked 2026-10-07: [Google API errors](https://ai.google.dev/gemini-api/docs/api-errors) recommends retrying 500 and backing off for temporary 429/503; [ElevenLabs errors](https://elevenlabs.io/docs/eleven-api/resources/errors) describes transient server and rate-limit errors. The bounded attempt count is this skill's operating policy, not a guarantee of provider idempotency or quality.
