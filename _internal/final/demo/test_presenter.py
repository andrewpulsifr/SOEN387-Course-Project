"""Presenter catalogue and navigation at the console seam."""

from io import StringIO
import os
from pathlib import Path
import pty
import select
import subprocess
import sys
import termios
import time

import pytest

import presenter


def test_catalogue_links_and_approved_browser_sequence():
    links = presenter.link_inventory(8387, 8388)
    steps = presenter.catalogue()
    assert links["workspace"] == "http://127.0.0.1:8387/"
    assert links["api"] == "http://127.0.0.1:8387/docs"
    assert links["operator"] == "http://127.0.0.1:8388/"
    assert "passcode" in links
    assert len({step.title for step in steps}) == len(steps)
    for step in steps:
        assert all((step.title, step.reason, step.action, step.evidence, step.link))
        assert "CP-23" in step.reason or "CP-33" in step.reason or "DoD 1" in step.reason
        assert step.link in links
    browser = " ".join(step.action + " " + step.evidence for step in steps if step.browser)
    positions = [browser.index(text) for text in (
        "BUY 1 C", "Analyze proposal", "Request changes", "SELL 1 A",
        "revision 2", "403", "CAD190")]
    assert positions == sorted(positions)
    review_cue = next(step for step in steps if step.title == "B requests changes; A revises")
    assert "refresh lists" in review_cue.action
    for title in ("B approves and is refused Apply", "A applies and reloads"):
        assert "Apply trade" in next(step for step in steps if step.title == title).action
    for value in links.values():
        if value.startswith("file:"):
            assert Path(value.removeprefix("file://").split("#")[0]).is_file()


def test_back_does_not_repeat_commands_retry_does_and_quit_stops():
    steps = [step for step in presenter.catalogue() if not step.browser][:2]
    calls = []
    keys = iter([" ", " ", "b", "r", "q"])
    output = StringIO()
    result = presenter.present(steps, presenter.link_inventory(9387, 9388),
                               lambda step: calls.append(step.title),
                               key=lambda: next(keys), output=output)
    assert result == 0
    assert calls == [steps[0].title, steps[1].title, steps[0].title]
    assert "9387" in output.getvalue() and "9388" in output.getvalue()


def test_failure_requires_retry_or_explicit_skip_and_auto_fails():
    step = presenter.catalogue()[1]
    calls = []

    def fail_once(step):
        calls.append(step.title)
        if len(calls) == 1:
            raise RuntimeError("observed command failure, exit 7")

    output = StringIO()
    keys = iter([" ", " ", "r", " "])
    assert presenter.present([step], {}, fail_once, key=lambda: next(keys), output=output) == 0
    assert len(calls) == 2
    assert "exit 7" in output.getvalue() and "retry" in output.getvalue()
    assert presenter.present([step], {}, lambda _: (_ for _ in ()).throw(RuntimeError("bad")),
                             auto=True, output=StringIO()) == 1
    keys = iter([" ", "s"])
    assert presenter.present([step], {}, lambda _: (_ for _ in ()).throw(RuntimeError("bad")),
                             key=lambda: next(keys), output=StringIO()) == 1


def test_auto_labels_browser_cues_without_executing_them():
    steps = presenter.catalogue()
    calls = []
    output = StringIO()
    assert presenter.present(steps, {}, lambda step: calls.append(step.title),
                             auto=True, output=output) == 0
    assert calls == [step.title for step in steps if not step.browser]
    assert "NOT PERFORMED" in output.getvalue()


def test_retry_pause_requires_the_later_resume_to_run_again():
    catalogue = presenter.catalogue()
    steps = [next(step for step in catalogue if step.command == command)
             for command in ("pause", "resume")]
    steps.append(catalogue[-1])
    keys = iter([" ", " ", " ", "b", "b", "r", " ", " ", "q"])
    calls = []
    assert presenter.present(steps, {}, lambda step: calls.append(step.command),
                             key=lambda: next(keys), output=StringIO()) == 0
    assert calls == ["pause", "resume", "pause", "resume"]


def test_skip_restores_staged_work_before_advancing():
    keys = iter([" ", "s"])
    cleanup = []
    assert presenter.present([presenter.catalogue()[1]], {},
                             lambda _: (_ for _ in ()).throw(RuntimeError("fault setup unavailable")),
                             key=lambda: next(keys), output=StringIO(),
                             on_skip=lambda: cleanup.append("restored")) == 1
    assert cleanup == ["restored"]


def test_evidence_subprocess_cannot_consume_queued_terminal_keys():
    code = f"""import sys
sys.path.insert(0, {str(Path(__file__).parent)!r})
import presenter
presenter.demo.compose_command = lambda *args: [sys.executable, '-c', 'import sys; print(repr(sys.stdin.read()))']
with presenter.terminal_input():
    print('READY', flush=True)
    value = presenter.LiveEvidence('clearfolio-demo-test', 9387, 9388).compose('logs')
    print('COMMAND_DONE ' + value, flush=True)
    assert presenter.keypress() == 'q'
"""
    master, slave = pty.openpty()
    original = termios.tcgetattr(slave)
    process = subprocess.Popen([sys.executable, "-c", code], stdin=slave, stdout=slave, stderr=slave)
    output = ""
    sent = False
    try:
        deadline = time.monotonic() + 5
        while process.poll() is None and time.monotonic() < deadline:
            ready, _, _ = select.select([master], [], [], 0.1)
            if ready:
                output += os.read(master, 65536).decode()
            if "READY" in output and not sent:
                os.write(master, b"q")
                sent = True
        assert process.poll() == 0, "Evidence command consumed or waited on the console key: " + output
        assert "COMMAND_DONE ''" in output
        input_flags = termios.ICANON | termios.ECHO
        assert termios.tcgetattr(slave)[3] & input_flags == original[3] & input_flags
    finally:
        if process.poll() is None:
            process.terminate()
            process.wait(timeout=3)
        os.close(master)
        os.close(slave)


def test_retry_after_failed_stop_really_pauses_the_worker():
    worker = {"running": True, "fail_stop": True}

    def command(*args):
        if args[0] == "ps":
            return "worker" if worker["running"] else ""
        if args[0] == "stop":
            if worker.pop("fail_stop", False):
                raise RuntimeError("stop transport failed")
            worker["running"] = False
        if args[0] == "start":
            worker["running"] = True
        return ""

    evidence = presenter.LiveEvidence("clearfolio-demo-test", 9387, 9388)
    evidence.compose = command
    with pytest.raises(RuntimeError, match="stop transport failed"):
        evidence.pause()
    assert worker["running"]
    evidence.pause()
    assert not worker["running"]
    evidence.resume()
    assert worker["running"]
