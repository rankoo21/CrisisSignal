# CrisisSignal

**Consensus incident command for DAOs.** CrisisSignal turns a raw operational report into an on-chain, validator-reviewed response record. New evidence can reopen the analysis without erasing earlier rounds, and the incident can only be closed with a permanent resolution note.

## Why it exists

DAO incident response is usually scattered across chat rooms and private documents. CrisisSignal creates a shared command surface where the response policy, every reassessment, the recommended action, and the final resolution remain tied to one incident ID.

## Live deployment

- Network: GenLayer Studionet
- Contract: `0x05bAcedEb7e9edC161eeacC96e20f10B08ACba58`
- Deploy transaction: `0x5a0dedfd2ee2761989b100183be8289d203e916562e12049427cff97b19b7be6`
- Web app: https://crisis-signal-genlayer.vercel.app

## Real verified lifecycle

Version 2 was exercised with clearly labeled synthetic data. `DEMO-INC-026` preserves two independently evaluated rounds and a complete accumulated dossier containing both `INITIAL_REPORT` and `EXERCISE-FORENSICS-026`. Each evidence item records its source reference and the authorized wallet that attested it. Validators explicitly cited both sources during round-two reassessment.

`DEMO-INC-025` verified the consequence gate end to end: the contract assigned `STANDARD_MONITORING`, rejected direct closure until response execution was recorded, and then reached `RESOLVED` with both execution proof and resolution stored on-chain.

## Contract model

The Intelligent Contract owns the complete decision lifecycle. The browser never fabricates severity or confidence.

- `set_trusted_reporter` lets only the incident authority authorize or revoke evidence wallets.
- `report_incident` rejects permissionless callers and binds the initial report to its submitting wallet.
- `add_evidence` requires a source reference, appends an authenticated entry, and reassesses the full accumulated dossier.
- Every severity deterministically assigns an operational consequence from `STANDARD_MONITORING` through `EMERGENCY_HALT`.
- `acknowledge_response` records execution proof for the latest round; new evidence invalidates older acknowledgements.
- `resolve_incident` refuses closure until the latest required consequence has been executed.
- View methods expose the runbook, full evidence dossier, incident, rounds, and counters.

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

The tests cover output parsing, normalization, confidence bounds, severity-to-consequence mapping, wallet attribution, stable address keys, and full dossier accumulation.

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
