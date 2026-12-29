"""The existing A6 alarm listens for one daily sum, with no dimensions."""

import json
from datetime import datetime, timedelta, timezone
from io import BytesIO
from unittest.mock import Mock

import boto3
import pytest

from src.common import s3layout
from src.common.models import ChangeEvent, ChangeEventType
from src.report import handler as report

NOW = datetime(2026, 12, 1, 14, tzinfo=timezone.utc)
DAY = NOW.date().isoformat()
START = NOW - timedelta(hours=2)


def hold(source="p:a", **fields):
    event = dict(event_id="event", event_type=ChangeEventType.SOURCE_SUSPECT, source_id=source,
                 run_id=DAY, as_of=START + timedelta(seconds=1), snapshot_id="snapshot")
    return ChangeEvent(**{**event, **fields})


def inputs(*events, **fields):
    sources = ["p:a", "p:b"]
    base = dict(run_id=DAY, dt=DAY, run_started_at=START, expected_sources=sources,
                succeeded_sources=sources, events=list(events))
    return report.ReportInput(**{**base, **fields})


def test_exact_daily_series_counts_distinct_confirmed_sources_only(capsys):
    inp = inputs(hold(), hold(), hold("p:b"), hold("p:x"), evaluation={"complete": False})
    report._emit_source_suspect(inp, NOW)
    assert json.loads(capsys.readouterr().out) == {
        "_aws": {
            "Timestamp": int(NOW.timestamp() * 1000),
            "CloudWatchMetrics": [{
                "Namespace": "JPRS", "Dimensions": [[]],
                "Metrics": [{"Name": "SourceSuspect", "Unit": "Count", "StorageResolution": 60}],
            }],
        },
        "SourceSuspect": 2,
    }


@pytest.mark.parametrize("inp,expected", [
    (inputs(), 0),
    (inputs(hold(event_type="source-segment-closed")), 0),
    (inputs(hold(job_id="posting")), 0),
    (inputs(hold("p:c")), 0),
    (inputs(hold("p:a"), succeeded_sources=["p:b"]), 0),
    (inputs(hold(run_id="2026-11-30")), 0),
    (inputs(hold(as_of=START - timedelta(seconds=1))), 0),
    (inputs(hold(as_of=NOW + timedelta(seconds=1))), 0),
    (inputs(hold(as_of=NOW.replace(tzinfo=None))), 0),
    (inputs(hold(), hold("p:b"), succeeded_sources=["p:b"]), 1),
    (inputs(hold(), hold("p:b"), hold(event_type="source-fetch-failed")), 1),
    (inputs(hold(event_type="source-response-partial"), hold(), hold("p:b")), 1),
])
def test_only_current_valid_holds_count(inp, expected, capsys):
    report._emit_source_suspect(inp, NOW)
    assert json.loads(capsys.readouterr().out)["SourceSuspect"] == expected


@pytest.mark.parametrize("inp", [
    inputs(hold(), manifest_present=False),
    inputs(hold(), run_id="2026-11-30"),
    inputs(hold(), dt="2026-11-30"),
    inputs(hold(), run_started_at=START - timedelta(days=1)),
    inputs(hold(), run_started_at=NOW + timedelta(seconds=1)),
    inputs(hold(), run_started_at=None),
    inputs(hold(), succeeded_sources=[]),
    inputs(expected_sources=[], succeeded_sources=[]),
    inputs(hold(event_type="source-fetch-failed"), hold("p:b", event_type="source-response-partial")),
])
def test_no_sample_for_an_unknown_or_replayed_round(inp, capsys):
    report._emit_source_suspect(inp, NOW)
    assert capsys.readouterr().out == ""


@pytest.mark.parametrize("outcome", ["sent", "disabled", "failed", "log_failure"])
def test_sample_only_after_first_delivery_and_no_publication_dependency(monkeypatch, outcome):
    objects = {}
    s3 = Mock()
    s3.put_object.side_effect = lambda **kw: objects.update({kw["Key"]: kw["Body"]})
    s3.get_object.side_effect = lambda **kw: {"Body": BytesIO(objects[kw["Key"]])}
    s3.list_objects_v2.side_effect = lambda **kw: {"Contents": [{"Key": k} for k in objects]}
    ses = Mock()
    ses.send_email.return_value = {"MessageId": "test"}
    if outcome == "failed":
        ses.send_email.side_effect = RuntimeError("delivery failed")
    monkeypatch.setattr(boto3, "client", {"s3": s3, "ses": ses}.__getitem__)
    monkeypatch.setenv("JPRS_BUCKET", "test")
    for key in ["SES_SENDER", "DIGEST_RECIPIENT"]:
        monkeypatch.setenv(key, "" if outcome == "disabled" else "test@example.invalid")
    monkeypatch.setattr(report, "assemble_report_input", lambda *a, **kw: inputs(hold()))
    marker = s3layout.digest_delivery_key(DAY)
    calls = []

    def emit(inp, now):
        calls.append(set(objects))
        if outcome == "log_failure":
            raise OSError("log unavailable")

    monkeypatch.setattr(report, "_emit_source_suspect", emit)
    event = {"run_id": DAY}
    if outcome == "failed":
        with pytest.raises(RuntimeError, match="delivery failed"):
            report.handler(event, None)
        assert not calls and marker not in objects
    elif outcome == "disabled":
        assert report.handler(event, None)["digest_delivery"] == "disabled"
        assert not calls and not ses.send_email.called
    else:
        assert report.handler(event, None)["digest_delivery"] == "sent"
        assert report.handler(event, None)["digest_delivery"] == "already-sent"
        assert ses.send_email.call_count == 1
        assert calls == [{marker, s3layout.report_md_key(DAY), s3layout.report_json_key(DAY)}]
