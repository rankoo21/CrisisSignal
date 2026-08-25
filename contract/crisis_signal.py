# v0.1.0
# { "Depends": "py-genlayer:1jb45aa8ynh2a9c9xn3b7qqh8sm5q93hwfp7jqmwsfhh8jpz09h6" }
"""CrisisSignal — consensus incident triage and response lifecycle."""
from genlayer import *

SEVERITIES = ("LOW", "MEDIUM", "HIGH", "CRITICAL")


def _field(line, key):
    prefix = key + ":"
    return line[len(prefix):].strip() if line.upper().startswith(prefix) else ""


def parse_triage(raw):
    severity, domain, action, reason = "", "unknown", "manual review", ""
    confidence = 0
    for source in raw.splitlines():
        line = source.strip()
        value = _field(line, "SEVERITY")
        if value:
            candidate = value.upper().split()[0]
            if candidate in SEVERITIES:
                severity = candidate
            continue
        value = _field(line, "CONFIDENCE")
        if value:
            try:
                confidence = max(0, min(100, int("".join(c for c in value if c.isdigit() or c == "-"))))
            except Exception:
                confidence = 0
            continue
        value = _field(line, "DOMAIN")
        if value:
            domain = value
            continue
        value = _field(line, "ACTION")
        if value:
            action = value
            continue
        value = _field(line, "REASON")
        if value:
            reason = value
    return severity or "HIGH", confidence, domain, action, reason


def normalize_triage(raw):
    severity, confidence, domain, action, reason = parse_triage(raw)
    return ("SEVERITY: " + severity + "\nCONFIDENCE: " + str(confidence)
            + "\nDOMAIN: " + domain + "\nACTION: " + action + "\nREASON: " + reason)


def response_consequence(severity):
    """Deterministic operational consequence attached to validator severity."""
    if severity == "CRITICAL": return "EMERGENCY_HALT"
    if severity == "HIGH": return "RESTRICTED_OPERATIONS"
    if severity == "MEDIUM": return "HEIGHTENED_MONITORING"
    return "STANDARD_MONITORING"


def evidence_entry(source_ref, submitter, evidence):
    return "SOURCE: " + source_ref.strip() + "\nATTESTED_BY: " + str(submitter) + "\nEVIDENCE: " + evidence.strip()


def append_dossier(current, entry):
    return entry if not current else current + "\n---\n" + entry


def address_key(address):
    return str(address).lower()


class CrisisSignal(gl.Contract):
    authority: Address
    runbook_name: str
    runbook_version: str
    runbook_text: str
    trusted_reporters: TreeMap[str, bool]
    incidents_title: TreeMap[str, str]
    incidents_report: TreeMap[str, str]
    incidents_status: TreeMap[str, str]
    incidents_rounds: TreeMap[str, u256]
    round_severity: TreeMap[str, str]
    round_confidence: TreeMap[str, u256]
    round_domain: TreeMap[str, str]
    round_action: TreeMap[str, str]
    round_reason: TreeMap[str, str]
    round_evidence: TreeMap[str, str]
    evidence_dossier: TreeMap[str, str]
    required_consequence: TreeMap[str, str]
    acknowledged_round: TreeMap[str, u256]
    response_proof: TreeMap[str, str]
    resolutions: TreeMap[str, str]
    last_incident_id: str
    total_incidents: u256
    critical_incidents: u256
    resolved_incidents: u256

    def __init__(self, runbook_name: str, runbook_version: str, runbook_text: str):
        runbook_name, runbook_version, runbook_text = runbook_name.strip(), runbook_version.strip(), runbook_text.strip()
        if len(runbook_name) < 3 or len(runbook_name) > 100:
            raise Exception("runbook_name must be 3-100 characters")
        if len(runbook_version) < 1 or len(runbook_version) > 40:
            raise Exception("runbook_version must be 1-40 characters")
        if len(runbook_text) < 80 or len(runbook_text) > 8000:
            raise Exception("runbook_text must be 80-8000 characters")
        self.authority = gl.message.sender_address
        self.trusted_reporters[address_key(gl.message.sender_address)] = True
        self.runbook_name = runbook_name
        self.runbook_version = runbook_version
        self.runbook_text = runbook_text
        self.last_incident_id = ""
        self.total_incidents = u256(0)
        self.critical_incidents = u256(0)
        self.resolved_incidents = u256(0)

    def _triage(self, report: str, dossier: str) -> str:
        runbook = str(self.runbook_text)
        def evaluate():
            prompt = (
                "You are an incident commander. Apply only the supplied response runbook. Assess impact, scope, "
                "reversibility, and urgency. Every evidence item is authenticated by its submitting wallet; distinguish "
                "direct observations from inference. Reassess the complete accumulated dossier, not only the newest item. "
                "Missing material facts must increase severity, never reduce it. Return exactly five lines:\n"
                "SEVERITY: LOW | MEDIUM | HIGH | CRITICAL\nCONFIDENCE: <integer 0-100>\n"
                "DOMAIN: <one concise incident domain>\nACTION: <immediate containment action>\n"
                "REASON: <one concise evidence-grounded paragraph>\n\nRUNBOOK:\n" + runbook
                + "\n\nINITIAL REPORT:\n" + report + "\n\nAUTHENTICATED ACCUMULATED DOSSIER:\n" + (dossier or "none")
            )
            return normalize_triage(gl.nondet.exec_prompt(prompt).strip())
        return gl.eq_principle.prompt_comparative(
            evaluate,
            "SEVERITY must match exactly. CONFIDENCE may differ by 15. DOMAIN and ACTION must be materially equivalent."
        )

    def _store_round(self, incident_id: str, round_number: u256, result: str, evidence: str):
        severity, confidence, domain, action, reason = parse_triage(result)
        key = incident_id + ":" + str(round_number)
        self.round_severity[key] = severity
        self.round_confidence[key] = u256(confidence)
        self.round_domain[key] = domain
        self.round_action[key] = action
        self.round_reason[key] = reason
        self.round_evidence[key] = evidence
        self.incidents_rounds[incident_id] = round_number
        self.last_incident_id = incident_id
        if severity == "CRITICAL":
            self.critical_incidents = u256(int(self.critical_incidents) + 1)
        self.required_consequence[incident_id] = response_consequence(severity)
        self.acknowledged_round[incident_id] = u256(0)

    @gl.public.write
    def set_trusted_reporter(self, reporter: Address, trusted: bool) -> None:
        if gl.message.sender_address != self.authority:
            raise Exception("only incident authority may manage reporters")
        self.trusted_reporters[address_key(reporter)] = trusted

    @gl.public.write
    def report_incident(self, incident_id: str, title: str, report: str) -> None:
        incident_id, title, report = incident_id.strip(), title.strip(), report.strip()
        if not self.trusted_reporters.get(address_key(gl.message.sender_address), False):
            raise Exception("reporter wallet is not authorized")
        if len(incident_id) < 3 or len(incident_id) > 80:
            raise Exception("incident_id must be 3-80 characters")
        if self.incidents_rounds.get(incident_id, u256(0)) != u256(0):
            raise Exception("incident_id already exists")
        if len(title) < 3 or len(title) > 120 or len(report) < 50 or len(report) > 4000:
            raise Exception("invalid title or report length")
        initial = evidence_entry("INITIAL_REPORT", gl.message.sender_address, report)
        result = self._triage(report, initial)
        self.incidents_title[incident_id] = title
        self.incidents_report[incident_id] = report
        self.incidents_status[incident_id] = "ACTIVE"
        self.evidence_dossier[incident_id] = initial
        self.total_incidents = u256(int(self.total_incidents) + 1)
        self._store_round(incident_id, u256(1), result, initial)

    @gl.public.write
    def add_evidence(self, incident_id: str, source_ref: str, evidence: str) -> None:
        incident_id, source_ref, evidence = incident_id.strip(), source_ref.strip(), evidence.strip()
        if not self.trusted_reporters.get(address_key(gl.message.sender_address), False):
            raise Exception("evidence submitter wallet is not authorized")
        current = self.incidents_rounds.get(incident_id, u256(0))
        if current == u256(0) or self.incidents_status.get(incident_id, "") == "RESOLVED":
            raise Exception("incident is unknown or resolved")
        if int(current) >= 5 or len(source_ref) < 3 or len(source_ref) > 160 or len(evidence) < 30 or len(evidence) > 3000:
            raise Exception("invalid evidence or maximum rounds reached")
        entry = evidence_entry(source_ref, gl.message.sender_address, evidence)
        dossier = append_dossier(self.evidence_dossier.get(incident_id, ""), entry)
        result = self._triage(str(self.incidents_report[incident_id]), dossier)
        self.evidence_dossier[incident_id] = dossier
        self.incidents_status[incident_id] = "ACTIVE"
        self._store_round(incident_id, u256(int(current) + 1), result, entry)

    @gl.public.write
    def acknowledge_response(self, incident_id: str, execution_proof: str) -> None:
        if gl.message.sender_address != self.authority:
            raise Exception("only incident authority may acknowledge response")
        incident_id, execution_proof = incident_id.strip(), execution_proof.strip()
        current = self.incidents_rounds.get(incident_id, u256(0))
        if current == u256(0) or self.incidents_status.get(incident_id, "") != "ACTIVE":
            raise Exception("incident is unknown or inactive")
        if len(execution_proof) < 30 or len(execution_proof) > 2000:
            raise Exception("execution proof must be 30-2000 characters")
        self.response_proof[incident_id] = execution_proof
        self.acknowledged_round[incident_id] = current
        self.incidents_status[incident_id] = "RESPONSE_EXECUTED"

    @gl.public.write
    def resolve_incident(self, incident_id: str, resolution: str) -> None:
        if gl.message.sender_address != self.authority:
            raise Exception("only incident authority may resolve")
        incident_id, resolution = incident_id.strip(), resolution.strip()
        if self.incidents_rounds.get(incident_id, u256(0)) == u256(0):
            raise Exception("unknown incident")
        if self.incidents_status.get(incident_id, "") == "RESOLVED" or len(resolution) < 30:
            raise Exception("incident already resolved or resolution too short")
        if self.acknowledged_round.get(incident_id, u256(0)) != self.incidents_rounds[incident_id]:
            raise Exception("latest required response must be executed before resolution")
        self.incidents_status[incident_id] = "RESOLVED"
        self.resolutions[incident_id] = resolution
        self.resolved_incidents = u256(int(self.resolved_incidents) + 1)

    @gl.public.view
    def get_runbook(self) -> str:
        return "NAME: " + self.runbook_name + "\nVERSION: " + self.runbook_version + "\nTEXT: " + self.runbook_text

    @gl.public.view
    def get_incident(self, incident_id: str) -> str:
        incident_id = incident_id.strip()
        rounds = self.incidents_rounds.get(incident_id, u256(0))
        if rounds == u256(0): return ""
        return ("INCIDENT_ID: " + incident_id + "\nTITLE: " + self.incidents_title[incident_id]
                + "\nSTATUS: " + self.incidents_status[incident_id] + "\nROUNDS: " + str(rounds)
                + "\nREQUIRED_CONSEQUENCE: " + self.required_consequence.get(incident_id, "")
                + "\nRESPONSE_PROOF: " + self.response_proof.get(incident_id, "")
                + "\nRESOLUTION: " + self.resolutions.get(incident_id, ""))

    @gl.public.view
    def get_evidence_dossier(self, incident_id: str) -> str:
        return self.evidence_dossier.get(incident_id.strip(), "")

    @gl.public.view
    def get_round(self, incident_id: str, round_number: u256) -> str:
        key = incident_id.strip() + ":" + str(round_number)
        severity = self.round_severity.get(key, "")
        if not severity: return ""
        return normalize_triage("SEVERITY: " + severity + "\nCONFIDENCE: " + str(self.round_confidence[key])
            + "\nDOMAIN: " + self.round_domain[key] + "\nACTION: " + self.round_action[key]
            + "\nREASON: " + self.round_reason[key]) + "\nEVIDENCE: " + self.round_evidence[key]

    @gl.public.view
    def get_last_incident_id(self) -> str: return self.last_incident_id
    @gl.public.view
    def get_total_incidents(self) -> u256: return self.total_incidents
    @gl.public.view
    def get_critical_incidents(self) -> u256: return self.critical_incidents
    @gl.public.view
    def get_resolved_incidents(self) -> u256: return self.resolved_incidents
