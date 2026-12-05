# Model trial: Qwen4-35B-A3B and FLUX 3.1 (2026-12-04)

Two models released this week, checked against what the pipeline runs now.

**Short answer:** Qwen4 is worth adopting for delegated coding: it passed the
same six runs in about half the time. Keep `qwen3.8-27b` for vision checks.
Switching the default waits for approval (LMY-165). FLUX 3.1 cannot run
locally; do not adopt.

| New model | Role | Current model | Verdict |
| --- | --- | --- | --- |
| Qwen4-35B-A3B | delegated coding (second laptop) | `qwen/qwen3.8-27b` Q4_K_M | adopt (needs approval) |
| Qwen4-35B-A3B | vision checks | `qwen/qwen3.8-27b` Q4_K_M | not worth switching |
| FLUX 3.1 Image | redraws, references, image edits | Qwen-Image-Edit 2511 (PC, ComfyUI); FLUX.2 klein 4B (laptop image server) | not worth it now: no open weights; not run |

## FLUX 3.1 Image

### What was released (2026-12-03)

- Sources: the [release post](https://bfl.ai/blog/flux-3-1) and the
  [API docs](https://docs.bfl.ai/flux_3_1/flux31_image_overview).
- **API and BFL's Image Studio only.** No weights are on the
  `black-forest-labs` Hugging Face page (checked 2026-12-04), no parameter
  count, VRAM figure, quantised build or ComfyUI repackaging is published, and
  the post names no date for open weights. The newest open BFL image model is
  still FLUX 3 Image Klein (October), which the pipeline already has as an
  option. (A `flung-8b` repo added the same day is a text model.)
- Price: $0.015 per 1 MP image in `fast` mode, $0.030 in `quality` mode,
  input images included.
- Features: up to 10 reference images, painted masks, up to 32 bounding boxes,
  0.25 to 16.8 MP output.
- Terms ([API service terms](https://bfl.ai/legal/flux-api-service-terms),
  non-EU version): BFL gets a perpetual, irrevocable, sublicensable licence to
  inputs and outputs, and may train on them. No retention limit for image
  inputs is stated.

So it cannot be set up on the PC. Trying it means a paid BFL account and
sending crops of the pack and of the 1996 art to BFL under those terms. Neither
was done: **no image left this machine.**

### Comparison from published material only

Nothing below was measured here.

| | FLUX 3.1 (BFL's claims) | Qwen-Image-Edit 2511 Q4 + 4-step LoRA (measured here) |
| --- | --- | --- |
| Where | BFL's servers | PC, RTX 4070 Ti 12 GB |
| Speed, ~1 MP edit | 4.0 s fast, 4.5 s quality | 36 to 54 s |
| Peak VRAM | not applicable | 10.5 to 10.8 GB |
| Cost per edit | $0.015 to $0.030 | none |
| References | up to 10 | 2 as wired in `run.py backref` |
| Local edits | painted mask or boxes; "Everything outside that area stays intact" | whole crop regenerated; `pcedit.py` pastes it back with a feathered edge |
| Sign lettering | claims to match existing lettering (showcase images only) | unreliable: on the scene-36 sign, seeds 23 and 37 both misspelled "evaluated" |
| Evidence | curated examples, an Elo claim (Artificial Analysis; "14 places" above FLUX 3 Image) | our own outputs in `work/r2c7/bgfix/` |

The PC figures are from `work/r2c7/bgfix-run.log` (the seven `pcedit.py`
background edits, seed 11). BFL's speed claims have no stated hardware or
method, and the post's own 16 MP figures disagree with each other.

Two claims would matter to us if they hold: masked edits that leave the rest of
the crop alone, and exact sign lettering. Neither has a published measurement.

### Recommendation: do not adopt now

It is not a local model, so it does not fit the pipeline (local, free,
re-runnable with fixed seeds), and the terms hand BFL a permanent licence to
whatever is sent, which here would be art derived from a commercial game.
Revisit if BFL publishes open weights (a "klein" or "dev" variant). A small
paid API trial on sign edits is possible, but only if the user decides to
accept the cost and the terms.

## Qwen4-35B-A3B

### What was released (2026-12-04)

- Sources: the [model card](https://huggingface.co/Qwen/Qwen4-35B-A3B), the
  [Hugging Face post](https://huggingface.co/blog/qwen4) and the
  [ggml-org GGUF repo](https://huggingface.co/ggml-org/Qwen4-35B-A3B-GGUF).
- Apache-2.0. A mixture-of-experts model: about 35B main parameters, about 3.8B
  active per token (the card says 3B), plus a 20.5B per-layer n-gram table.
  1M token context. Text, image and video input, so it can also be tried as
  the vision judge. Thinking can be switched off.
- Builds: GGUF Q4_K_M (33.5 GB from ggml-org; 36.1 GB plus a 0.9 GB vision
  projector from `lmstudio-community`), Q6_K, Q8_0 and speculative-decoding
  (MTP) drafts; MLX and FP8 builds also exist. llama.cpp needs `qwen4_moe`
  support (llama.cpp PR 33626). The ggml-org build reads the n-gram table from
  disk, so it does not occupy RAM.

### Fit and setup

The second laptop is an M5 Max with 128 GB (107.5 GiB usable by the GPU,
LM Studio's own survey). LM Studio's load estimates:

| Context (4 slots) | Qwen4 Q4_K_M | `qwen3.8-27b` Q4_K_M |
| --- | --- | --- |
| 131k | 39.8 GiB | 33.8 GiB |
| 262k | 44.1 GiB | 49.3 GiB |
| 1M | 69.9 GiB | beyond its maximum |

So both models fit together at 131k (73.6 GiB). Its llama.cpp runtime loads the
model (architecture `qwen4exp`, 37.0 GB with the vision projector).

LM Studio's own download of the model failed repeatedly from here (REST jobs
ended with 0 bytes, `lms get --host` lacks permission, SSH is closed); the
download was completed on the laptop itself. The model is in
`tools/opencode/opencode.json` as `lmstudio-remote/qwen/qwen4-35b-a3b`, thinking
off (`reasoning_effort: "none"`; the value `off` that LM Studio lists is
rejected by its OpenAI-style endpoint). LM Studio flags the model as not
trained for tool use, but tool calls worked in all runs.

### Results against `qwen/qwen3.8-27b`

Measured 2026-12-04, one model at a time, thinking off on both. The current
model ran as in production (262k context, MTP draft of 3 tokens). Qwen4 ran as
it had been loaded (1M context, 4 slots, **no draft model**).

**Delegated coding.** Three past delegate tasks, replayed twice each: the tree
is exported at the commit that added the reviewed module, the module is
deleted, and OpenCode gets the task's original prompt and acceptance test.
All 12 runs passed and no test file was edited.

| Task | 3.8, runs 1 / 2 | Qwen4, runs 1 / 2 | Original run (2026-11-21/22) |
| --- | --- | --- | --- |
| `it8-1-maptiles` (tiling and seam blending) | 776 / 510 s | 397 / 428 s | 260 s |
| `p3-1-propagate` (optical-flow propagation) | 610 / 425 s | 169 / 315 s | 340 s |
| `p3-4-grades` (palette colour fit, CLI) | 403 / 223 s | 111 / 121 s | 809 s |
| **All six** | **2947 s** | **1542 s** | |

| Per run (tool calls, tokens out) | 3.8 | Qwen4 |
| --- | --- | --- |
| maptiles | 86, 27k / 56, 19k | 89, 32k / 78, 36k |
| propagate | 57, 20k / 36, 15k | 31, 12k / 19, 15k |
| grades | 52, 14k / 23, 6k | 29, 6k / 45, 8k |

Qwen4 beat the current model's faster run on every task. The gain comes mostly
from speed: it wrote a similar number of tokens (110k against 102k). Time for
the same task and model still varies by up to 2x, and three tasks are a small
sample. Only the acceptance tests judged the code; the implementations were
not reviewed line by line.

**Speed** (LM Studio's own figures, three runs, prompt cache defeated):

| | 3.8 | Qwen4 |
| --- | --- | --- |
| Generation, short prompt (60 tokens in) | 58 to 63 tokens/s | 102 tokens/s |
| Generation, long prompt (15.3k tokens in) | 44 to 45 tokens/s | 97 to 99 tokens/s |
| First token, long prompt | 24 to 25 s (about 625 tokens/s) | 8.1 to 8.4 s (about 1850 tokens/s) |

**Vision**, on crops from the November background fixes:

| | 3.8 | Qwen4 |
| --- | --- | --- |
| Sign lettering, scene 36 (3 redraws and the unfixed original) | 4 of 4 | 3 of 4: read "BRAINS EVELVATED" as "BRAIN EVELATED" |
| Scene-74 stencil, whose letters really are broken | "LIGITER THAN AIM CLUB", said some letters were distorted | "LIGITER THAN ATH CLUB", no warning |
| "What changed" (6 before/after pairs): intended edit named | 6 of 6 | 6 of 6 |
| Answers that also reported changes that are not there | 5 of 6 | 5 of 6 |
| Time per call | 2 to 7 s | 1 to 3 s |

Qwen4 also ignored letter case in two of the sign readings. Its false changes
included "CLUB" turning into "CUUB" on a door that did not change, and a
different chandelier. Both models are usable to confirm that an edit happened,
not to certify that nothing else changed. (On the scene-38 pair one floor joint
mark really is new; both models described the marks wrongly.)

Contact sheets of the pictures used (local only):
`work/model-trial/images/vision-signs-edits.jpg` and
`work/model-trial/images/vision-diff-pairs.jpg`. There are no FLUX 3.1
comparison images, because nothing was run on it.

**One thing seen in the runs:** `opencode --auto` is not confined to the task's
directory. In one `qwen3.8` run the agent, working in a scratch export, looked
up the same module in the main checkout (checksum only, it did not read it) and
deleted `__pycache__` folders under the main checkout's `tools/`. No Qwen4 run
touched the main checkout's `tools/` or `.claude/`.

### Recommendation

**Delegated coding: adopt Qwen4.** Same six of six passes in 52% of the time,
Apache-2.0, and it fits the laptop. The default stays `qwen/qwen3.8-27b` until
the switch is approved (LMY-165). Until then a task can opt in with
`model = "lmstudio-remote/qwen/qwen4-35b-a3b"` in its TOML. Switching means
changing that default in `tools/remaster/stages/delegate.py`, `model` in
`tools/opencode/opencode.json` and the notes in `docs/local-models.md`, and
loading it at 131k or 262k instead of 1M to save memory.

**Vision checks: keep `qwen3.8-27b`.** Qwen4 is faster but read one sign wrong,
and it is no better at spotting changes.

Not tested: Qwen4 with an MTP draft model, with thinking on, with parallel
requests, or on video input.

Scripts and raw outputs are local, in `work/model-trial/` (`llm_bench.py`,
`llm_delegate.py`, `transcript_stats.py`).
