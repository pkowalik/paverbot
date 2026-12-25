"""Tests that need no robot."""
import json
import math
import threading
import urllib.error
import urllib.request

import numpy as np
import pytest

from paverbot.cli import length, main
from paverbot.config import RobotConfig
from paverbot.job import Job, Leg, Trouble, plan
from paverbot.sim import Floor, World, joint_points, run
from paverbot.vision import find_crossing, find_line, prepare
from paverbot.web import serve

CFG = RobotConfig()


def make(legs=None, seed=1, look="concrete", start=(3.0, -2.0, 0.03), slip=0.04, **floor):
    f = Floor(look=look, seed=seed, **{"leaf": 0.02, **floor})
    w = World(CFG, f, seed, start, slip)
    return f, w, Job(CFG, legs or plan(300, 300, 3, 1, 1), w, w, clock=lambda: w.now)


# Seeing

@pytest.mark.parametrize("look", ["concrete", "charcoal", "stone", "clay"])
def test_finds_the_line_and_the_crossing(look):
    dark, misses = look != "charcoal", 0
    for seed in range(4):
        f = Floor(look=look, seed=seed, leaf=0.02)
        for y in (150, 161, 172):
            w = World(CFG, f, seed, (2.0, float(y), 0.02))
            q = find_line(w.photo(), CFG, dark, (0, 0))
            assert q and q.at == pytest.approx(-2.0 + 139 * 0.02, abs=1.0) and math.degrees(abs(q.angle + 0.02)) < 1.5
            x = find_crossing(w.photo(), CFG, -0.02, dark)
            if x:
                assert x.at == pytest.approx(300 - y - 139, abs=1.5)
            else:
                misses += 1
    assert misses <= 1


@pytest.mark.parametrize("look", ["concrete", "charcoal", "stone", "clay"])
def test_no_line_on_a_plain_tile(look):
    for seed in range(4):
        w = World(CFG, Floor(look=look, seed=seed, leaf=0.02), seed, (150.0, -30.0, 0.0))
        w.floor.across = w.floor.along = 1e6
        w.x = w.y = 5000.0
        assert find_line(w.photo(), CFG) is None
        assert find_crossing(w.photo(), CFG, 0.0) is None


def test_photo_is_cut_to_size():
    assert prepare(np.zeros((432, 768), np.uint8), CFG).shape == (160, 325)
    assert prepare(np.zeros((432, 768, 3), np.uint8), CFG).shape == (160, 325)


# Planning

def test_plan_snakes():
    legs = plan(300, 200, 5, 2, 2)
    assert [x.kind for x in legs] == ["scrub", "turn", "cross", "turn", "scrub", "turn", "cross", "turn", "scrub"]
    assert [round(x.length / (math.pi / 2)) for x in legs if x.kind == "turn"] == [-1, -1, 1, 1]
    assert legs[0].length == 1500 and legs[2].length == 200


@pytest.mark.parametrize("across", [1, 2, 3])
@pytest.mark.parametrize("side", ["left", "right"])
def test_the_route_stays_on_the_grid(across, side):
    x = y = 0.0
    h, seen = 0.0, set()
    s = 1 if side == "right" else -1
    for leg in plan(300, 400, 4, across, 1, True, side):
        if leg.kind == "turn":
            h += leg.length
        else:
            x, y = x - leg.length * math.sin(h), y + leg.length * math.cos(h)
            assert -1 <= s * x <= 400 * across + 1 and -1 <= y <= 1201
            if leg.kind == "scrub":
                seen.add(("up", round(x)) if abs(math.cos(h)) > 0.5 else ("over", round(y)))
    assert len(seen) == across + 1 + 5


def test_bad_plans():
    for bad in ((50, 300, 4, 2), (300, 300, 0, 2), (100, 100, 2, 1)):
        with pytest.raises(ValueError):
            plan(*bad)


# Whole jobs

@pytest.mark.parametrize("look, seed", [("concrete", 1), ("charcoal", 2), ("clay", 3)])
def test_brushes_the_joints(look, seed):
    f, w, j = make(plan(300, 300, 3, 1, 2), seed, look)
    off = []

    def watch(w, j):
        if w.brush:
            bx, by = w.trail[-1][4:6]
            off.append(min(abs((bx + 150) % 300 - 150), abs((by + 150) % 300 - 150)))
    run(j, w, watch=watch)
    assert j.state == "finished", j.message
    assert f.scrubbed(joint_points(300, 300, 3, 1)) > 0.97
    assert np.percentile(off, 95) < 2.5
    assert w.cmd == (0.0, 0.0) and not w.want_brush


def test_both_ways():
    f, w, j = make(plan(300, 300, 2, 1, 1, True, "left"), look="stone")
    run(j, w)
    assert j.state == "finished", j.message


def test_stops_when_the_wheels_slip():
    f, w, j = make(slip=1.0)
    w.slip = 1.0
    run(j, w, watch=lambda w, j: setattr(w, "y", min(w.y, 60.0)))
    assert j.state == "stopped" and ("slipping" in j.message or "lost" in j.message)


def test_stops_when_the_line_ends():
    f, w, j = make()

    def watch(w, j):
        if w.now > 6:
            w.floor.across = 1e6
            w.floor.along = 1e6
            w.floor.joint_at = lambda x, y: np.zeros_like(x, bool)
    run(j, w, watch=watch)
    assert j.state == "stopped" and "lost the joint" in j.message


def test_tries_again_after_a_jam_then_gives_up():
    f, w, j = make(lippage=[(0.0, 400.0)])
    run(j, w)
    assert j.state == "stopped" and "jamming" in j.message
    f, w, j = make(lippage=[(0.0, 400.0)])

    def watch(w, j):
        if j.tries == 2:
            f.lippage = ()
    run(j, w, watch=watch)
    assert j.state == "finished", j.message


@pytest.mark.parametrize("flag, value, words", [("power", False, "red button"), ("tipped", True, "tilted"), ("stalled", True, "stuck"), ("bumped", True, "touched"), ("drop", True, "ground in front")])
def test_faults(flag, value, words):
    f, w, j = make()
    run(j, w, watch=lambda w, j: w.flags.update({flag: value}) if w.now > 5 else None)
    assert j.state == "stopped" and words in j.message and not w.want_brush


def test_a_dead_motor_board_is_reported():
    f, w, j = make()

    def dead(*a):
        raise TimeoutError("No reply from the motor board")

    def watch(w, j):
        if w.now > 5:
            j.link = type("X", (), {"status": dead, "drive": dead, "scrub": dead, "clear": dead, "slide": dead})()
    run(j, w, watch=watch)
    assert j.state == "stopped" and "red button" in j.message


def test_refuses_to_start_off_the_line():
    for start in ((150.0, -30.0, 0.0), (0.0, 0.0, 0.5)):
        f, w, j = make(start=start, leaf=0.0)
        with pytest.raises(Trouble):
            j.start()


def test_pause():
    f, w, j = make()
    j.start()
    for _ in range(80):
        w.tick()
        j.step()
    j.pause()
    where = w.y
    for _ in range(50):
        w.tick()
        j.step()
    assert j.state == "paused" and abs(w.y - where) < 10 and not w.want_brush
    j.start()
    run_on = j
    while run_on.state == "working" and w.now < 900:
        w.tick()
        run_on.step()
    assert j.state == "finished", j.message


# Commands and page

def test_lengths():
    assert length("12in") == pytest.approx(304.8) and length("305") == 305 and length("30cm") == 300
    with pytest.raises(ValueError):
        length("wide")


def test_simulate_command(capsys):
    assert main(["simulate", "--along", "2", "--across", "0", "--passes", "1"]) == 0
    assert "simulation" in capsys.readouterr().out
    assert main(["simulate", "--paver-length", "2in"]) == 1


def test_web_page_needs_the_key():
    f, w, j = make()
    server, key = serve(j, "127.0.0.1", 0)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{server.server_address[1]}"

    def ask(path, k=key, method="GET"):
        return urllib.request.urlopen(urllib.request.Request(base + path, method=method, headers={"X-PaverBot-Key": k})).read()
    with pytest.raises(urllib.error.HTTPError):
        ask("/start", "", "POST")
    assert j.state == "ready"
    ask("/start", method="POST")
    w.tick()
    j.step()
    assert json.loads(ask("/state"))["state"] == "working"
    assert ask("/view.jpg")[:2] == b"\xff\xd8"
    ask("/stop", method="POST")
    assert j.state == "stopped"
    server.shutdown()


def test_leg_defaults():
    assert Leg("turn", 1.0).passes == 1
