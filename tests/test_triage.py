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
