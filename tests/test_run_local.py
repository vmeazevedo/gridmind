from unittest.mock import Mock

import pytest

from scripts import run_local


@pytest.fixture
def launcher(monkeypatch):
    monkeypatch.setenv("GRIDMIND_API_PORT", "8000")
    monkeypatch.setenv("GRIDMIND_DASHBOARD_PORT", "8501")
    start = Mock(side_effect=AssertionError("unexpected child process"))
    monkeypatch.setattr(run_local.subprocess, "Popen", start)
    return start


def test_running_stack_only_prints_links(launcher, monkeypatch, capsys):
    monkeypatch.setattr(run_local, "port_available", lambda port: False)
    health = Mock(return_value=True)
    monkeypatch.setattr(run_local, "healthy", health)
    run_local.main()
    output = capsys.readouterr().out
    assert "http://127.0.0.1:8501" in output
    assert "http://127.0.0.1:8000/docs" in output
    assert "Ctrl+C" not in output
    assert health.call_count == 2
    launcher.assert_not_called()


@pytest.mark.parametrize("busy", [{8000}, {8501}, {8000, 8501}])
def test_busy_ports_prevent_partial_startup(launcher, monkeypatch, busy):
    monkeypatch.setattr(run_local, "port_available", lambda port: port not in busy)
    monkeypatch.setattr(run_local, "healthy", lambda url, service: False)
    with pytest.raises(SystemExit) as error:
        run_local.main()
    for port in busy:
        assert str(port) in str(error.value)
    launcher.assert_not_called()
