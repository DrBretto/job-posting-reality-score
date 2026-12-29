"""Contracts for the two sparse, daily production heartbeats."""
from pathlib import Path

import pytest

from scripts.check_release_change_set import _load_template


RESOURCES = _load_template(Path(__file__).resolve().parents[1] / "infra/template.yaml")["Resources"]


@pytest.mark.parametrize("logical_id,name,namespace,metric,dimension,target", [
    ("A2MissedRun", "jprs-A2-missed-run", "AWS/Lambda", "Invocations",
     "FunctionName", "CollectorFunction"),
    ("A3ReportNotAssembled", "jprs-A3-report-not-assembled", "AWS/States",
     "ExecutionsSucceeded", "StateMachineArn", "DailyAssembleStateMachine"),
])
def test_hourly_heartbeat(logical_id, name, namespace, metric, dimension, target):
    alarm = RESOURCES[logical_id]["Properties"]
    assert alarm["AlarmName"] == name
    assert alarm["AlarmActions"] == [{"__tag__": "Ref", "value": "OpsAlertTopic"}]
    assert alarm.get("ActionsEnabled", True)
    assert not {"Namespace", "MetricName", "Statistic", "Period"} & alarm.keys()
    source, result = alarm["Metrics"]
    assert source == {
        "Id": "activity", "ReturnData": False,
        "MetricStat": {
            "Metric": {
                "Namespace": namespace, "MetricName": metric,
                "Dimensions": [{"Name": dimension, "Value": {"__tag__": "Ref", "value": target}}],
            },
            "Stat": "Sum", "Period": 3600,
        },
    }
    assert result == {"Id": "hourly", "Expression": "FILL(activity, 0)", "ReturnData": True}
    assert alarm["EvaluationPeriods"] == alarm["DatapointsToAlarm"] == 27
    assert alarm["Threshold"] == 1
    assert alarm["ComparisonOperator"] == "LessThanThreshold"
    assert alarm["TreatMissingData"] == "breaching"

    def breach(*completed_hours):
        window = completed_hours[-alarm["EvaluationPeriods"]:]
        return sum((value or 0) < alarm["Threshold"] for value in window) >= alarm["DatapointsToAlarm"]

    # No activity, a zero success count, and old activity outside the window.
    assert breach(*([None] * 27))
    assert breach(1, *([None] * 26), 0)
    # Daily cadence, DST, a late run, and the first recovery after a long outage.
    for gap in (23, 24, 25, 26, 27):
        history = [None] * 27 + [1] + [None] * (gap - 1)
        assert not breach(*history)
        assert not breach(*history, 1)
    assert not breach(*([None] * 80), 1)


def test_success_metric_covers_fallback_and_is_independent_of_failure_alarm():
    import json

    definition = Path(__file__).resolve().parents[1] / "infra/statemachine/jprs-daily-assemble.asl.json"
    states = json.loads(definition.read_text())["States"]
    assert states["BuildReport"]["End"] and states["ReportIncomplete"]["End"]
    assert RESOURCES["A7AssemblyExecutionsFailed"]["Properties"]["MetricName"] == "ExecutionsFailed"
