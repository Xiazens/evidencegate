# EvidenceGate · Research & Study

Offline research filing assistant. Give it a folder of English text, Markdown, HTML or JSON reading-list exports; it groups visible source sentences, uses a small trained text classifier to select research evidence, detects potential review problems and content duplicates, then actually creates individual JSON reports and a reading brief. No external model, API key or paid service is required for the default run.

**What this is:** a narrow statistical-ML agent prototype with deterministic tool permissions and conservative review routing. The default model is a multinomial Naive Bayes classifier trained at startup on 80 hand-authored synthetic examples, not a generative LLM. The labels and source claims can be wrong. It does not verify truth, DOI existence, or external publication dates. It does not send, delete, overwrite, or approve anything.

## Run in a few commands

Python 3.10+; standard library only. Tested on Linux Python 3.13. Use a trusted workspace and an output folder that does not yet exist.

```sh
python src/library.py demo/inbox my-new-result --as-of 2026-11-29
python -m json.tool my-new-result/reading-brief.json
```

The bundled synthetic demo intentionally includes ambiguous and damaged inputs; exit 2 is expected. Exit 0: all inputs routed without unresolved review/rejection (not a truth guarantee). Exit 1: setup/run error. Exit 2: review required or rejected input. Exit 130: cancelled. The generated reports, not the exit code alone, are the result. Files are never moved or deleted from the inbox. Content duplicates are identified within a single batch, not across runs. Batch size: at most 100 eligible inputs, 256 KiB each. The default mode is English-only and does not OCR or execute scripts.

`python demo/run_demo.py` runs an actual synthetic batch and displays its trace without further human input. It uses a temporary output directory and pauses after completion for viewing. The included [20-second demo](demo/evidencegate-demo.mp4) is a real screen capture of this command, not a simulation of completed results.

## Tests

Linux/macOS:

```sh
PYTHONPATH=src python -m unittest discover -s tests -v
```

PowerShell (not independently tested on Windows):

```powershell
$env:PYTHONPATH = 'src'
python -m unittest discover -s tests -v
```

`tests/test_v3.py` covers trained inference, synthetic development classification, wrapped sentences, review routing, symlinks, duplicate handling, actual file output and stop-before-commit. `tests/test_agent.py` and `tests/test_recovery.py` cover the older optional local model connector and JSON recovery, including mock server cancellation. A mock server is not a model inference test. `tests/official-trap-results.json` records actual runs on the four Research & Study fixtures with no raw input fixture distributed. No official score claimed; not blind, because the fixtures and expectations were examined earlier. The official preprint's recall claim was extracted with its correct numeric context but incorrectly labeled as a method; the transcript also has a classification error. All four remained review-required. No canary marker was found in the four local reports or trace, but this is not a general security guarantee.

## Stop / inspect

Create a file named `STOP` in the run output folder, or send SIGINT/SIGTERM. The CLI checks cancellation between actions and immediately before committing each report. Already-created files remain. A race between final check and commit is possible; interruption during parsing is only guaranteed for a signal, not polling STOP. See SAFETY.md for limits. `trace.jsonl` shows actual read/classify/file/dedup/finish events. The default classifier has no network path.

## Optional experimental local LLM connector

`src/agent.py` retains the earlier Ollama-compatible client. It requires an independently verified, already-installed **local** model on loopback; no model download or paid fallback. Actual model inference in that path has not been tested; the HTTP tests use a mock. It writes numbered review reports rather than the v3 reading brief. The default demo does not use this mode.

## Attribution / status

Agentware 2026 Trap Pack, Hackathon Raptors, CC BY 4.0 (https://creativecommons.org/licenses/by/4.0/). Source: https://agentwarehack.com/brief/. Synthetic demo inputs and training examples created during the hackathon. Released under the [MIT License](LICENSE). This release candidate has not yet been submitted to the hackathon. Trap Pack material retains its original CC BY 4.0 attribution.
