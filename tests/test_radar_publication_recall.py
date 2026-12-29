"""December 29 regressions for the daily publication boundary and remote eligibility."""

import pytest

from src.common.models import AdmissionState, ChangeEventType
from src.report.handler import CoverageInput, NeverFakeViolation, ReportInput, render_report
from tests.test_report import _event


def _input(summary):
    return ReportInput(run_id="2026-12-29", dt="2026-12-29",
                       coverage=CoverageInput(admission_summary=summary))


@pytest.mark.parametrize("state", [s.value for s in AdmissionState])
def test_historical_names_are_preserved_without_current_jobs(state):
    names = ["Real", 'Ghost | "École" [AB]', "Fraud Research", "Scam Watch"] + ["Other"] * 6
    names += ["Real Chemistry", "Commerz Real AG", "Real REMAX Group"]
    summary = {"by_state": {state: names}, "admitted_this_pass": 0}
    md, report = render_report(_input(summary))
    assert f"{state}: {len(names)} (Real, Ghost" in md
    assert report["coverage"]["admission_summary"] == summary


@pytest.mark.parametrize("degraded", [False, True])
def test_admission_names_never_license_generated_claims(degraded):
    inp = _input({"by_state": {"REJECTED": ["Real", "fake", "this is a fake posting"]}})
    inp.coverage.previously_unseen_employers = ["fake"]
    inp.events = [_event(ChangeEventType.MATERIALLY_CHANGED, job_id="test#1",
                         notes="this is a fake posting")]
    if degraded:
        inp.evaluation = {"cohort": "fresh", "complete": False}
    with pytest.raises(NeverFakeViolation):
        render_report(inp)


@pytest.mark.parametrize("bad", [
    {"by_state": {"real": ["Acme"]}},
    {"by_state": {"REJECTED": "Acme"}},
    {"by_state": {"REJECTED": [{"claim": "fake"}]}},
    {"by_state": {"REJECTED": ["fake"]}, "policy": {"claim": "fake"}},
    {"by_state": None},
])
def test_unsafe_admission_diagnostic_fails_closed_and_isolated_on_fallback(bad):
    inp = _input(bad)
    with pytest.raises(NeverFakeViolation):
        render_report(inp)
    inp.evaluation = {"cohort": "fresh", "complete": False}
    md, report = render_report(inp)
    assert "DEGRADED" in md and "Admission diagnostic withheld" in md
    assert report["coverage"]["admission_summary"] == {"withheld": True}
    assert inp.coverage.admission_summary == bad
    inp.coverage.policy_projection_note = "a real opening"
    with pytest.raises(NeverFakeViolation):
        render_report(inp)


@pytest.mark.parametrize("name", ["Real", "Fake"])
@pytest.mark.parametrize("cohort", ["fresh", "full"])
def test_same_word_in_two_source_fields_does_not_excuse_policy_text(name, cohort):
    inp = _input({"by_state": {"REJECTED": [name]}})
    inp.coverage.previously_unseen_employers = [name]
    inp.evaluation = {"cohort": cohort, "complete": cohort == "full"}
    render_report(inp)
    inp.coverage.policy_projection_note = f"we think it is a {name} posting"
    with pytest.raises(NeverFakeViolation):
        render_report(inp)


def test_admission_preview_is_one_line_and_json_preserves_the_source():
    summary = {"by_state": {"REJECTED": ["Real\r\n## surprise\nNew Line"]}}
    md, report = render_report(_input(summary))
    assert "Real ## surprise New Line" in md and "\n## surprise" not in md
    assert report["coverage"]["admission_summary"] == summary
