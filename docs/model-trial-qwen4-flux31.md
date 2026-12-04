# Model trial: Qwen4-35B-A3B and FLUX 3.1 (2026-12-04)

Two models released this week, checked against what the pipeline runs now.

**Short answer:** neither changes the pipeline today. FLUX 3.1 cannot run
locally; do not adopt. Qwen4 is still untested because its download fails on the
second laptop; keep the current model until it has run the same tests.

| New model | Role it would take | Current model | State of this trial |
| --- | --- | --- | --- |
| Qwen4-35B-A3B | delegated coding and vision checks (second laptop) | `qwen/qwen3.8-27b` Q4_K_M in LM Studio | baseline measured; Qwen4 not run: download fails on the laptop |
| FLUX 3.1 Image | background redraws, references, image edits | Qwen-Image-Edit 2511 (PC, ComfyUI); FLUX.2 klein 4B (laptop image server) | not run: no open weights |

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

### Fit

The second laptop is an M5 Max with 128 GB (107.5 GiB usable by the GPU,
LM Studio's own survey). The current model, loaded with a 262k context and four
slots, is estimated at 49.3 GiB (33.8 GiB at 131k). A Q4 build of Qwen4 should
fit beside it; speed tests should still run one model at a time. The laptop's
free disk could not be read from here; its models already take 241 GB. Whether
its llama.cpp runtime (2.84.0) loads `qwen4_moe` is untested.

### Setup: blocked on the download

| Attempt (all aimed at the laptop) | Result |
| --- | --- |
| LM Studio REST download, `ggml-org` Q4_K_M | job accepted, failed with 0 bytes |
| LM Studio REST download, `lmstudio-community` Q4_K_M | "Timed-out"; job `job_b6fc98c4a8` failed with 0 bytes, also after a restart |
| `lms get --host` | refused: the remote client lacks `plugins.install` permission |
| SSH | port 22 refused |

This Mac downloads from Hugging Face normally (about 21 MB/s), but its 32 GB
cannot run the model. The fetch has to be started on the laptop itself:

```bash
hf download lmstudio-community/Qwen4-35B-A3B-GGUF Qwen4-35B-A3B-Q4_K_M.gguf mmproj-Qwen4-35B-A3B-BF16.gguf --local-dir ~/.lmstudio/models/lmstudio-community/Qwen4-35B-A3B-GGUF
```

LM Studio may still hold a partial file of the same name from the failed jobs;
cancel that download in its window first.

### Baseline: `qwen/qwen3.8-27b` (measured 2026-12-04)

Setup as in production: Q4_K_M GGUF, 262k context, MTP draft of 3 tokens,
thinking off.

**Delegated coding.** Three past delegate tasks, replayed twice each: the tree
is exported at the commit that added the reviewed module, the module is
deleted, and OpenCode gets the task's original prompt and acceptance test.

| Task | Run 1 | Run 2 | Original run (2026-11-21/22) |
| --- | --- | --- | --- |
| `it8-1-maptiles` (tiling and seam blending) | pass, 776 s, 86 tool calls, 27k tokens out | pass, 510 s, 56, 19k | pass, 260 s |
| `p3-1-propagate` (optical-flow propagation) | pass, 610 s, 57, 20k | pass, 425 s, 36, 15k | pass, 340 s |
| `p3-4-grades` (palette colour fit, CLI) | pass, 403 s, 52, 14k | pass, 223 s, 23, 6k | pass, 809 s |

6 of 6 passed and no test file was edited. Wall time for the same task and
model varies by up to 2x, so a new model needs at least two runs per task, and
only a large difference means anything.

**Speed** (LM Studio's own figures, three runs, prompt cache defeated):

| Prompt | Prompt processing | Generation |
| --- | --- | --- |
| short (60 tokens in, 800 out) | first token after 0.3 s | 58 to 63 tokens/s |
| long (15.3k tokens in, 600 out) | about 625 tokens/s (first token after 24 to 25 s) | 44 to 45 tokens/s |

**Vision**, on crops from the November background fixes:

- Sign lettering (scene 36, three redraws and the unfixed original): 4 of 4
  right. It kept both misspellings ("evelvated", "evelivated") and said the
  garbled lines were unreadable. On the scene-74 stencil, whose letters really
  are broken, it read "LIGITER THAN AIM CLUB" and said some were distorted.
- "What changed between these two pictures" (6 pairs): it named the intended
  edit in 6 of 6, but 5 answers also reported changes that are not there (a
  vase added, jars removed, a new hinge, objects on the floor, a face that the
  original already had). It is usable to confirm that an edit happened, not to
  certify that nothing else changed.
- 2 to 7 s per call.
- Contact sheets of the pictures used (local only):
  `work/model-trial/images/vision-signs-edits.jpg` and
  `work/model-trial/images/vision-diff-pairs.jpg`. There are no FLUX 3.1
  comparison images, because nothing was run on it.

**One thing seen in the runs:** `opencode --auto` is not confined to the task's
directory. In one run the agent, working in a scratch export, looked up the
same module in the main checkout (checksum only, it did not read it) and
deleted `__pycache__` folders under the main checkout's `tools/`.

### Recommendation: no change yet

Keep `qwen/qwen3.8-27b`. Qwen4 has not run here, so there is nothing to compare
it with. On paper it is worth the trial: Apache-2.0, vision input, and few
active parameters for its size. Adopt it for delegation if it passes the same
six runs in clearly less time, and for vision checks only if it keeps the 4 of 4
sign readings and reports fewer changes that are not there.

### To finish the trial once the model is on the laptop

The scripts and all raw outputs are local, in `work/model-trial/`.

1. Check it loads: `lms load <key> -c 131072 --estimate-only --host 10.0.0.26`.
   Turn on the MTP draft if LM Studio offers it, to match the baseline.
2. Add the model to `tools/opencode/opencode.json` next to the 3.8 entry.
3. `llm_bench.py <key> qwen4` (speed and vision), then `llm_delegate.py
   lmstudio-remote/<key> qwen4-r1` and `... qwen4-r2`, with `SCRATCH` and
   `WORKTREE` set; `transcript_stats.py` prints the table figures.
