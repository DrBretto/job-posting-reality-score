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


def _policy(location, *, description="", secondary=(), mode="REMOTE"):
    from datetime import datetime, timezone
    from src.candidate.screening import screen_job
    from src.common.models import RemoteMode
    from src.scoring.scoring import ScoreContext, score_job
    from tests.test_location_and_freshness_boundaries import _job, WORK, PROCESS_OK

    job = _job(location=location, mode=RemoteMode(mode), secondary_locations=list(secondary),
               description=f"{description} {WORK} {PROCESS_OK}")
    screen = screen_job(job)
    score = score_job(ScoreContext(job=job), today=datetime(2026, 12, 29, tzinfo=timezone.utc))
    return screen, score.brett_fit.detail


@pytest.mark.parametrize("location,secondary", [
    ("EMEA, USA", []), ("USA - Remote; EMEA - Remote", []),
    ("Mexico", ["Virgin Islands, U.S.", "United States"]),
    ("Canada", ["United States"]), ("United States", ["Canada"]), ("Canada & U.S.", []),
    ("Remote (US/Canada only)", []), ("LATAM, Canada, USA", []),
])
def test_remote_country_options_include_us_in_either_order(location, secondary):
    s, d = _policy(location, secondary=secondary,
                   description="Candidates must be based in Canada or the United States.")
    assert s.outcome == "ELIGIBLE" and not d["blocked_geography"]


@pytest.mark.parametrize("location", ["REMOTE (Americas & Europe)", "Europe / North America",
                                      "Remote worldwide", "Remote (Americas or Europe)"])
def test_regional_scope_is_a_check_not_a_claim(location):
    s, d = _policy(location)
    assert s.outcome == "PENDING_CHECK"
    assert any("New Hampshire" in h.reason for h in s.pending_checks)
    assert d["geography"] == "remote-eligibility-unconfirmed" and not d["blocked_geography"]


@pytest.mark.parametrize("location", ["EMEA", "Canada", "UK & Europe", "Remote (EEA)",
                                      "Mexico / Virgin Islands, U.S.", "US Virgin Islands",
                                      "United States Minor Outlying Islands",
                                      "Remote — South America & Europe", "Latin America only",
                                      "Canada (no US applicants)", "Worldwide excluding the US",
                                      "Canada, US applicants not eligible"])
def test_foreign_and_explicit_us_exclusions_still_block(location):
    s, d = _policy(location)
    assert s.excluded and d["blocked_geography"]


@pytest.mark.parametrize("limit", ["Candidates must reside in Canada.",
                                   "Applicants must be based in Canada.",
                                   "We are hiring only in Canada.", "Canada only.",
                                   "No US applicants.", "Open to Canadian residents only.",
                                   "Open to all US states except NH.", "Remote, except New Hampshire."])
def test_country_residency_overrides_mixed_location(limit):
    s, d = _policy("Canada, USA", description=limit)
    assert s.excluded and d["blocked_geography"]


def test_mixed_region_filters_still_respect_boston_nh_and_relocation():
    for text in ["Quarterly Boston travel required.",
                 "You must work in the Boston, MA office three days per week.",
                 "You must travel to Boston quarterly.", "Travel to Boston is required.",
                 "You must attend the Boston office three days per week.",
                 "This role may only employ residents of California or New York.",
                 "Responsibilities: build voice agents and telephony integrations."]:
        assert _policy("Canada, USA", description=text)[0].excluded, text
    for text in ["We support Canada-only customers and observe Canada-only holidays.",
                 "We serve Boston customers and operate across US time zones.",
                 "You may optionally attend a Boston holiday party.",
                 "Travel to Boston is not required.",
                 "Employment is limited to residents of New Hampshire, Maine and Vermont.",
                 "Remote - U.S. & Canada Only."]:
        assert _policy("Canada, USA", description=text)[0].outcome == "ELIGIBLE", text
    assert _policy("Boston, MA", mode="ONSITE")[0].excluded
    assert _policy("Laconia, NH", mode="ONSITE")[0].outcome == "PENDING_CHECK"
    assert _policy("USA, EMEA", description="Expect eventual relocation.")[0].outcome == "PENDING_CHECK"


@pytest.mark.parametrize("location,expected", [
    ("REMOTE (Americas & Europe)", 1),
    ("Remote (Canada only)", 0),
    ("Remote (United States)", 0),
])
def test_regional_review_keeps_threshold_and_exclusions_intact(location, expected):
    from datetime import datetime, timezone
    from src.candidate.screening import screen_job
    from src.scoring.scoring import ScoreContext, score_job
    from tests.test_location_and_freshness_boundaries import _job

    job = _job(location=location, title="AI Product Engineer",
               description="Responsibilities: write Python code.")
    card = score_job(ScoreContext(job=job), today=datetime(2026, 12, 29, tzinfo=timezone.utc))
    inp = _input({})
    inp.jobs, inp.scorecards = [job], [card]
    inp.screen_results[job.job_id] = screen_job(job)
    md, report = render_report(inp)
    assert card.brett_fit.score < 0.40 and not report["complete_candidate_list"]
    assert len(report["regional_eligibility_checks"]) == expected
    if expected:
        assert "Additional remote regions to verify" in md and job.title in md
        assert report["below_fit_threshold_job_ids"] == [job.job_id]
        assert report["regional_eligibility_checks"][0]["screen_outcome"] == "PENDING_CHECK"
