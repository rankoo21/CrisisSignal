# CrisisSignal

**Consensus incident command for DAOs.** CrisisSignal turns a raw operational report into an on-chain, validator-reviewed response record. New evidence can reopen the analysis without erasing earlier rounds, and the incident can only be closed with a permanent resolution note.

## Why it exists

DAO incident response is usually scattered across chat rooms and private documents. CrisisSignal creates a shared command surface where the response policy, every reassessment, the recommended action, and the final resolution remain tied to one incident ID.

## Live deployment

- Network: GenLayer Studionet
- Contract: `0xBb95A6646fe1081653e5A8b8931b6f09893a41c7`
- Deploy transaction: `0xba44ce374e6012a6e0aa969dbf7f00cdc1abbd20d8226160bb1ea5529561222a`
- Web app: https://crisis-signal-genlayer.vercel.app

## Real verified lifecycle

The deployed contract was exercised end to end with incident `INC-2026-014`:

1. A treasury signer exposure was reported and classified `CRITICAL` with 95% confidence.
2. Forensic containment evidence was appended, producing a second independent assessment at 97% confidence.
3. The incident was resolved after signer rotation, treasury pause, monitoring, and adoption of a disclosure-response policy.

Accepted transactions:

- Report: `0x9b7d6e11fb9b4effaabb92e67b8a184ecd393f0b42afb90ee0900038fd7866f0`
- Reassess: `0x6c10d4759f5adc6c1204698a2f552f90ad96eff705b7cd256b4f6c79d0a02d64`
- Resolve: `0x05ef3deb1891981547551563f1da382ea045b84753d7ee80d27f7f98b09dc6b7`

Final on-chain state: `RESOLVED`, with two preserved triage rounds.

## Contract model

The Intelligent Contract owns the complete decision lifecycle. The browser never fabricates severity or confidence.

- `report_incident` creates a unique case and asks GenLayer validators to evaluate it against the stored runbook.
- `add_evidence` appends case-specific evidence and creates a new immutable assessment round.
- `resolve_incident` closes the case while preserving the full history.
- Seven view methods expose the runbook, incident dossier, rounds, last ID, and live counters.

Consensus output is normalized into deterministic fields: severity, confidence, domain, action, and reason. This makes validator intelligence useful to both the contract state and the interface.

## Interface

The frontend is an original three-panel incident command center: intake and evidence controls on the left, an animated threat field in the center, and an on-chain dossier on the right. It includes wallet connection, network enforcement, transaction progress, error recovery, incident history, response metrics, round comparison, and resolution controls.

No external URL is required for analysis; reports and evidence are submitted as text.

## Run locally

Serve `site/` with any static server, connect MetaMask to GenLayer Studionet, and use a funded account. The deployed address is set in `site/config.js`.

```bash
python -m http.server 8080 --directory site
```

Open `http://localhost:8080`.

## Tests

```bash
python -m unittest discover -s tests -v
node --check site/app.js
genvm-lint contract/crisis_signal.py
```

The tests cover output parsing, normalization, confidence bounds, invalid model output, and severity handling.

## Structure

```text
contract/crisis_signal.py  GenLayer Intelligent Contract
site/index.html            Dense command-center interface
site/app.js                Wallet, reads, writes, and UI state
site/config.js             Network and deployed address
tests/test_triage.py       Deterministic parser tests
```

## License

MIT
