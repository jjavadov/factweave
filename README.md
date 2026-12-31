# FactWeave

Retrieve linked evidence without silently dropping one side of a disagreement.

**When does connecting facts through shared entities justify spending more context?**

## Try it locally

The decision tool works offline with standard Python 3.10 or later. Start in this directory.

```sh
python3 strategy.py example.json
python3 -m unittest -v test_strategy
```

The schedule and the design note share a member tag. The addendum contradicts the note without sharing the query words. Lower the budget from 200 to 100 and the result flags the missing pair instead of returning a one sided answer.

The sample is synthetic. The expected output includes `policy` set to `"linked"`. Run `python3 strategy.py -` to accept JSON on standard input. Invalid inputs return a nonzero exit status.

## How it works

Each fact links a set of entities, a statement and its source. Compare three retrieval strategies. Text counts overlapping body terms. Entities also rewards matching tags. Linked adds a smaller bonus to facts connected by a shared tag to a direct match.

Rank by overlap, breaking ties by shorter entries then ID. Pack whole facts into a character budget. Choose the policy with highest mean recall on distinct validation queries and break ties by smaller total context. If no policy retrieves any expected evidence, abstain. Run the selected policy once on the requested query.

This tool chooses a retrieval policy over a supplied hypergraph. It does not validate a source or generate new facts. Terms use Unicode word boundaries. The character budget includes source labels and line breaks, and is not a token estimate.

## What this project adds

A short context window can accidentally hide contradictory evidence. Tag statements on the same question with an identical `issue` and different `position` values. If any statement in a disputed group matches, the packer keeps the whole group or withholds every member. This rule applies during validation and final retrieval. Even a competing statement with no query term travels with its counterpart.

Inspect `disputes` for included disagreements and `suppressed` for the space each omitted bundle needed. The instruction asks the agent to abstain on unresolved omissions. The budget applies to the evidence string. Diagnostic metadata is separate. Conflicts must be supplied explicitly. The tool does not decide which document has authority.

## Connect an agent

```python
import json
from pathlib import Path
from strategy import evaluate

experiment = json.loads(Path("example.json").read_text())
result = evaluate(experiment)
print(result["directive"])
```

Replace the sample with measurements from your own runs. The function returns a structured decision and a short instruction for the next action. The caller controls whether to use that instruction.

## Research basis

This independent adaptation explores one mechanism from [HarnessKG](https://arxiv.org/abs/2612.19018), a December 2026 preprint. The HarnessKG authors report the highest average accuracy among the harness optimization methods they compared under a shared three benchmark protocol. Their selected memory also improved a second frozen model on average. Those findings concern the original method. This implementation has no measured benchmark score.

## Optional PLE adapter

The [Physical Engineering’s Last Exam kit](https://github.com/google-research/ple) can launch `serve.py` using `submission.yaml`. The adapter provides workspace commands, file operations, application tools and a dedicated experiment tool. It passes the resulting guidance into the agent's next tool observations. The agent supplies experiment data and can omit the tool when it does not apply. State stays within one session.

To run the adapter tests in a Python 3.12 environment, install the pinned packages first.

```sh
python3 -m pip install -r requirements.txt
python3 -m unittest -v
```

The tests use a simulated model gateway and local WebSocket connections. They check the decision, file transfer, usage frames, cancellation and an application tool exchange. They send no model requests to an external service.

The manifest declares Gemini 4 Neon for the PLE evaluator. Live evaluation requires its authorized gateway and can incur costs. This project includes no credentials, dev set artifacts or competition results. A competition entry would require a real evaluator run and its exported artifacts under the [official rules](https://github.com/google-research/ple/blob/main/docs/rules.md).

## Third party code

`taskbridge.py` is the unmodified [Google Research PLE bridge](https://github.com/google-research/ple/blob/5cf736f8b6e6f28eea71cae52de0c3bedaa88fa2/sample_submissions/taskbridge.py), copyright 2026 Google LLC. Its Apache 2.0 terms are in [APACHE-2.0.txt](APACHE-2.0.txt).
