# Release verification — 2026-11-29

The MIT license for the isolated EvidenceGate release and demo publication were approved by the project owner. This package is prepared for publication but has not been published or entered in the competition.

- The 29 original files excluding README and the proposed license match the prior candidate ZIP byte-for-byte. The README now links to the bundled demo and the approved MIT license. Original demo MP4 SHA-256: `14b796ea760e81fb59c8084e762576b8746a71affb1988c2ce77438fc9d5295b` (20 seconds, 1280×800, H.264).
- Reran all 31 tests (13 v3, 10 mock HTTP connector, 8 recovery); 31 passed, no failures on Linux. No external AI inference was used.
- Reran the synthetic unattended demo: one reading candidate, two review-required documents, one duplicate, zero rejected input; exit 2 expected. Existing outputs in `demo/result` and traces are the original captured run.
- Inspected sampled video frames at 5-second intervals; no private workspace or credentials visible in these samples. Text scan found no common token/private-key/email/private-project-path patterns. This is a limited scan, not proof that every possible secret or visual detail is absent.
- The four official Research & Study fixtures were evaluated after inspection, not blind; all were routed for review. No official pass score claimed; raw fixture files are excluded. The earlier 20-fixture baseline was a separate incomplete implementation. The optional HTTP connector has not been tested with a real local LLM.
- Remaining limits are documented in README.md and SAFETY.md, including unverified facts, English-only classification, no Windows integration verification, and stop-to-publication race. The demo does not show the kill switch. No paid API, no user credentials, no external publication or submission yet.

Reproduce with `PYTHONPATH=src python -m unittest discover -s tests -v` and `python src/library.py demo/inbox NEW_DIRECTORY --as-of 2026-11-29`.
