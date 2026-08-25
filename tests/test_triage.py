import importlib.util, pathlib, sys, types
fake=types.ModuleType("genlayer"); identity=lambda fn:fn
class G:
    def __class_getitem__(cls,item): return cls
fake.gl=types.SimpleNamespace(Contract=object,public=types.SimpleNamespace(write=identity,view=identity))
fake.u256=int; fake.Address=str; fake.TreeMap=G; fake.__all__=["gl","u256","Address","TreeMap"]
sys.modules["genlayer"]=fake
p=pathlib.Path(__file__).parents[1]/"contract"/"crisis_signal.py"
s=importlib.util.spec_from_file_location("crisis_signal",p); m=importlib.util.module_from_spec(s); s.loader.exec_module(m)

def test_valid(): assert m.parse_triage("SEVERITY: CRITICAL\nCONFIDENCE: 94\nDOMAIN: Treasury\nACTION: Pause transfers\nREASON: Key leak") == ("CRITICAL",94,"Treasury","Pause transfers","Key leak")
def test_safe_default(): assert m.parse_triage("nonsense")[0] == "HIGH"
def test_clamp(): assert m.parse_triage("SEVERITY: LOW\nCONFIDENCE: 999")[1] == 100
def test_roundtrip():
    raw="SEVERITY: MEDIUM\nCONFIDENCE: 72\nDOMAIN: Governance\nACTION: Freeze vote\nREASON: Duplicate ballots"
    assert m.parse_triage(m.normalize_triage(raw)) == m.parse_triage(raw)

def test_severity_has_concrete_consequence():
    assert m.response_consequence("CRITICAL") == "EMERGENCY_HALT"
    assert m.response_consequence("HIGH") == "RESTRICTED_OPERATIONS"
    assert m.response_consequence("MEDIUM") == "HEIGHTENED_MONITORING"
    assert m.response_consequence("LOW") == "STANDARD_MONITORING"

def test_evidence_is_attributed_to_wallet_and_source():
    entry=m.evidence_entry("SIEM-ALERT-44","0xReporter","confirmed signer misuse")
    assert "SOURCE: SIEM-ALERT-44" in entry
    assert "ATTESTED_BY: 0xReporter" in entry

def test_dossier_accumulates_every_evidence_round():
    first=m.evidence_entry("INITIAL_REPORT","0xA","initial observation")
    second=m.evidence_entry("FORENSICS-2","0xB","independent forensic result")
    dossier=m.append_dossier(first,second)
    assert first in dossier and second in dossier and dossier.index(first) < dossier.index(second)

def test_reporter_address_key_is_stable():
    assert m.address_key("0xAbC123") == "0xabc123"
