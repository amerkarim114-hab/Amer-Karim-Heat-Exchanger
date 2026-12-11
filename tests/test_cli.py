"""Tests for the command line interface."""
import json
import subprocess
import sys

import pytest


def run(*args):
    return subprocess.run([sys.executable, "-m", "heatex", *args],
                          capture_output=True, text=True, check=False)


def test_rate_mode_json():
    proc = run("--m-hot", "2", "--m-cold", "3", "--th-in", "90", "--tc-in", "20",
               "--u", "500", "--area", "5", "--json")
    assert proc.returncode == 0, proc.stderr
    d = json.loads(proc.stdout)
    assert d["status"] == "ok"
    assert d["q"] == pytest.approx(139996.6, abs=1.0)
    assert d["flow"] == "counter"


def test_size_mode_json():
    from heatex import solve_lmtd
    r = solve_lmtd(2.0, 4180.0, 3.0, 4180.0, 90.0, 20.0, 500.0, 5.0)
    proc = run("--mode", "size", "--m-hot", "2", "--m-cold", "3", "--th-in", "90",
               "--tc-in", "20", "--th-out", repr(r.th_out), "--tc-out", repr(r.tc_out),
               "--u", "500", "--json")
    assert proc.returncode == 0, proc.stderr
    d = json.loads(proc.stdout)
    assert d["method"] == "ntu"
    assert 4.9 < d["area"] < 5.1


def test_text_output():
    proc = run("--m-hot", "2", "--m-cold", "3", "--th-in", "90", "--tc-in", "20",
               "--u", "500", "--area", "5")
    assert proc.returncode == 0
    assert "Amer Karim Heat Exchanger" in proc.stdout
    assert "effectiveness" in proc.stdout


def test_missing_area_exits_two():
    proc = run("--m-hot", "2", "--m-cold", "3", "--th-in", "90", "--tc-in", "20")
    assert proc.returncode == 2
    assert "area" in proc.stderr


def test_bad_temperatures_exit_two_with_json():
    proc = run("--m-hot", "2", "--m-cold", "3", "--th-in", "20", "--tc-in", "90",
               "--area", "5", "--json")
    assert proc.returncode == 2
    d = json.loads(proc.stdout)
    assert d["status"] == "error"
