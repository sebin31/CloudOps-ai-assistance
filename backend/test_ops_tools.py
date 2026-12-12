import ops_tools


def test_health_question_runs_all_checks():
    assert ops_tools.pick_checks("Is my server healthy?") == list(ops_tools.CHECKS)


def test_status_command_runs_all_checks():
    assert ops_tools.pick_checks("/status") == list(ops_tools.CHECKS)


def test_specific_keywords_pick_matching_checks():
    assert ops_tools.pick_checks("How much disk space is left on my server?") == ["disk"]
    assert ops_tools.pick_checks("Check the memory on the instance") == ["resources"]
    assert ops_tools.pick_checks("Any alerts on my app?") == ["alerts"]


def test_general_questions_are_not_intercepted():
    assert ops_tools.pick_checks("Explain Docker containers.") == []
    assert ops_tools.pick_checks("What is disk space in Linux?") == []
    assert ops_tools.pick_checks("How do I check memory usage on a server?") == []


def test_disk_check_formats_value(monkeypatch):
    monkeypatch.setattr(
        ops_tools, "prom_query", lambda expr: [{"metric": {}, "value": [0, "48.04"]}]
    )
    assert "48.0%" in ops_tools.check_disk()


def test_status_reports_missing_container(monkeypatch):
    monkeypatch.setattr(
        ops_tools,
        "prom_query",
        lambda expr: [{"metric": {"name": "cloudops-backend"}, "value": [0, "5"]}],
    )
    text = ops_tools.check_status()
    assert "cloudops-backend: running" in text
    assert "cloudops-frontend: not reported" in text


def test_alerts_lists_only_firing(monkeypatch):
    monkeypatch.setattr(
        ops_tools,
        "prom_alerts",
        lambda: [
            {"state": "firing", "labels": {"alertname": "DiskAlmostFull"}},
            {"state": "pending", "labels": {"alertname": "BackendDown"}},
        ],
    )
    text = ops_tools.check_alerts()
    assert "DiskAlmostFull" in text
    assert "BackendDown" not in text


def test_run_checks_survives_a_failing_check(monkeypatch):
    def boom(expr):
        raise OSError("down")

    monkeypatch.setattr(ops_tools, "prom_query", boom)
    assert "could not be read" in ops_tools.run_checks(["disk"])
