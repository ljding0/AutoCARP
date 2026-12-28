"""Offline tests only. No host commands or model requests."""

import json
from pathlib import Path
import struct
import tempfile
import unittest
from unittest.mock import patch

from evaluation.ca22 import gate as g, report as r


def pair(name, args, data):
    event = dict(toolName="mcp__autocarp__" + name, toolCallId="call")
    return [
        dict(event, type="tool_execution_start", args=args),
        dict(
            event,
            type="tool_execution_end",
            isError=False,
            result={"content": [{"type": "text", "text": json.dumps(data)}]},
        ),
    ]


class GateTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.ws = Path(tmp.name).resolve()

    def test_balanced(self):
        slots = g.inventory()
        self.assertEqual(len(slots), 8)
        self.assertEqual({s["model"] for s in slots}, set(g.MODELS))
        self.assertEqual({s["trial"] for s in slots}, {1})
        self.assertEqual(
            [s["arm"] for s in slots],
            list(g.ARMS + g.ARMS[::-1] + g.ARMS[::-1] + g.ARMS),
        )
        for m in g.MODELS:
            self.assertEqual(
                [(s["task_id"], s["seconds"]) for s in slots if s["model"] == m],
                [(g.SUPPLIED, 300)] * 2 + [(g.WEAK, 240)] * 2,
            )

    def test_clarification(self):
        from unittest.mock import Mock

        tasks = [dict(id=t, prompt="frozen") for t in g.IDS]
        build = Mock(return_value=tasks + [dict(id="excluded")])
        with patch.object(g.ledger.catalog, "build", build):
            actual = g.tasks_for(dict(references="", mesh="", examples=""))
        self.assertEqual(actual, tasks)
        self.assertIn("org_t + i * inc_t", actual[0]["prompt"])
        self.assertIn("t0 = t[0]", actual[1]["prompt"])
        self.assertTrue(all(t["prompt"].startswith("frozen") for t in actual))

    def test_progression(self):
        rows = [
            dict(
                slot=s,
                passed=s["arm"] == "autocarp",
                integrity=True,
                observed=True,
                helper={"qualified": ["call"] if s["arm"] == "autocarp" else []},
                duration_s=1,
                tool_calls=1,
                usage_coverage={"complete": False},
                stop_reason="process_exit",
            )
            for s in g.inventory()
        ]
        result = r.summarize(rows)
        self.assertTrue(result["eligible_for_breadth_review"])
        self.assertFalse(result["breadth_authorized"])
        self.assertEqual(result["by_task"][g.WEAK]["autocarp"]["usage_complete"], 0)
        for i, row in enumerate(rows):
            if row["slot"]["arm"] == "native":
                continue
            for change in [
                dict(passed=False),
                dict(helper={"qualified": []}),
                dict(observed=False),
            ]:
                bad = rows.copy()
                bad[i] = row | change
                self.assertFalse(r.summarize(bad)["eligible_for_breadth_review"])
        rows[0]["integrity"] = False
        self.assertFalse(r.summarize(rows)["eligible_for_breadth_review"])
        with self.assertRaises(ValueError):
            r.summarize(rows[:-1])

    def test_final_check(self):
        (self.ws / "answer.json").write_text(json.dumps(dict.fromkeys(r.FIELDS)))
        args = dict(
            workspace=str(self.ws), answer="answer.json", fields=sorted(r.FIELDS)
        )
        out = dict(
            ok=True,
            artifacts=[dict(kind="answer", path="answer.json", ok=True, fields=4)],
        )
        valid = pair("check_artifacts", args, out)
        self.assertTrue(r.evidence(valid, g.WEAK, self.ws, {})["qualified"])
        for bad in [
            pair("check_artifacts", args, out | dict(ok=False)),
            pair("check_artifacts", args | dict(fields=[]), out),
            [valid[0], valid[1] | dict(isError=True)],
            [valid[0], valid[1] | dict(toolCallId="wrong")],
            valid[:1],
            valid
            + [
                dict(
                    type="tool_execution_start",
                    toolName="write",
                    args={},
                    toolCallId="later",
                )
            ],
        ]:
            self.assertFalse(r.evidence(bad, g.WEAK, self.ws, {})["qualified"])

    def test_route_requires_native_execution(self):
        cmd = "bench --imp tenTusscherPanfilov --stim-curr 5 --bin"
        start = dict(
            type="tool_execution_start",
            toolCallId="b",
            toolName="bash",
            args=dict(command=cmd),
        )
        route = pair(
            "route_study",
            dict(study_id="cell-pacing", parameters=dict(stim_curr=5)),
            dict(route="review", guidance="Use exact requested protocol"),
        )
        end = dict(
            type="tool_execution_end", toolCallId="b", toolName="bash", isError=False
        )
        self.assertTrue(
            r.evidence(route + [start, end], g.WEAK, self.ws, {})["qualified"]
        )
        for bad in [
            route,
            [start, end] + route,
            route + [start, end | dict(isError=True)],
            route + [start | dict(args=dict(command="echo " + cmd)), end],
            route + [start | dict(args=dict(command=cmd + " --help")), end],
        ]:
            self.assertFalse(r.evidence(bad, g.WEAK, self.ws, {})["qualified"])

    def test_probe_raw_link(self):
        try:
            __import__("numpy")
        except ImportError:
            self.skipTest("scientific supervisor required")
        directory = self.ws / "inputs"
        directory.mkdir()
        source = directory / "vm.igb"
        header = b"x:2 y:1 z:1 t:2 type:float systeme:little_endian org_t:4 inc_t:2 unites_t:ms"
        source.write_bytes(header.ljust(1024) + struct.pack("<4f", 1, 2, 3, 4))
        args = dict(recording_path=str(source), output_dir=str(self.ws), nodes=[0, 1])
        out = dict(
            source=dict(
                path=str(source), bytes=source.stat().st_size, sha256=g.sha(source)
            ),
            nodes=[0, 1],
            artifacts={
                n: str(self.ws / n) for n in ("traces.csv", "traces.png", "probes.json")
            },
        )
        (self.ws / "probes.json").write_text(json.dumps(out))
        (self.ws / "traces.csv").write_text(
            "time_ms,node_0_mV,node_1_mV\n4,1,2\n6,3,4\n"
        )
        from PIL import Image

        Image.new("RGB", (200, 200)).save(self.ws / "traces.png")

        def hits():
            return r.evidence(
                pair("probe_recording", args, out | dict(ok=True)),
                g.SUPPLIED,
                self.ws,
                dict(node_b=1),
            )["qualified"]

        self.assertTrue(hits())
        (self.ws / "traces.csv").write_text("header\n0,1,2\n2,3,4\n")
        self.assertFalse(hits())
        out["source"]["sha256"] = "wrong"
        self.assertFalse(hits())

    def test_fail_closed_before_admission(self):
        with patch.object(g, "ROOT", self.ws):
            with self.assertRaises(ValueError):
                g.binding({}, "bad")
            (self.ws / "slot-001").mkdir()
            with self.assertRaises(ValueError):
                g.prefix({"slots": g.inventory()}, {})
            (self.ws / "slot-001").rename(self.ws / "slot-000")
            with self.assertRaises(FileNotFoundError):
                g.prefix({"slots": g.inventory()}, {})

    def test_stop_no_actor(self):
        (self.ws / "STOP").touch()
        with (
            patch.object(g, "ROOT", self.ws),
            patch.object(g, "binding", return_value={}),
            patch.object(g.ledger, "run_cohort") as actor,
        ):
            g.execute(
                {"specs": dict.fromkeys(g.MODELS)}, dict(slots=g.inventory()), [], "pin"
            )
            actor.assert_not_called()
            self.assertFalse((self.ws / "slot-000").exists())

    def test_manager_binding(self):
        old = self.ws / "old"
        terminal = old / "phases/scored/complete.json"
        terminal.parent.mkdir(parents=True)
        plan = dict(slots=g.inventory(), inventory={})
        g.save(self.ws / "plan.json", plan)
        g.save(self.ws / "live22.json", [])
        g.save(
            terminal,
            dict(
                slots=240,
                receipts=[str(i) for i in range(240)],
                release="325fb0849105bdab26161c06a3e50d2b7ff7921af8f6d07711694aef0c569c34",
            ),
        )
        release = dict(
            campaign=g.CAMPAIGN,
            approved=True,
            plan_sha256=g.sha(self.ws / "plan.json"),
            live_sha256=g.sha(self.ws / "live22.json"),
            technical_verified=True,
            ca21_verified=True,
            ca21_complete_sha256=g.sha(terminal),
        )
        file = self.ws / "release.json"
        g.save(file, release)
        with patch.object(g, "ROOT", self.ws), patch.object(g, "OLD", old):
            with self.assertRaisesRegex(ValueError, "four distinct"):
                g.binding(plan, g.sha(file))
            with patch.object(g, "technical") as verify:
                self.assertEqual(g.binding(plan, g.sha(file))["release"], g.sha(file))
                verify.assert_called_once()
                for wrong in [
                    dict(approved=False),
                    dict(ca21_verified=False),
                    dict(technical_verified=False),
                    dict(campaign="CA-21"),
                    dict(plan_sha256="old"),
                    dict(live_sha256="old"),
                    dict(ca21_complete_sha256="old"),
                ]:
                    file.write_text(json.dumps(release | wrong))
                    with self.assertRaises(ValueError):
                        g.binding(plan, g.sha(file))
