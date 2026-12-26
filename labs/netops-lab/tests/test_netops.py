import contextlib
import copy
import io
import json
import threading
import unittest
from http.client import HTTPConnection
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from unittest.mock import patch

import netops


def fixture():
    return json.loads(netops.SAMPLE.read_text(encoding="utf-8"))


@contextlib.contextmanager
def running(server):
    with server:
        thread = threading.Thread(target=server.serve_forever, kwargs={"poll_interval": 0.02})
        thread.start()
        try:
            yield server.server_port
        finally:
            server.shutdown()
            thread.join(3)


class RuleTests(unittest.TestCase):
    def test_known_fixture(self):
        report = netops.analyze(fixture())
        self.assertEqual(report["counts"], {"normal": 3, "drop": 2, "failed": 1})
        self.assertEqual([a["state"] for a in report["aps"]],
                         ["normal", "drop", "failed", "normal", "drop", "normal"])
        self.assertEqual(sum(report["counts"].values()), len(report["aps"]))

    def test_failure_is_not_zero(self):
        data = fixture()
        ap = data["observations"][0]
        ap.update(collected=False, after=0)
        result = netops.analyze(data)["aps"][0]
        self.assertIsNone(result["after"])
        self.assertIsNone(result["delta"])
        self.assertEqual(result["state"], "failed")
        ap["collected"] = True
        result = netops.analyze(data)["aps"][0]
        self.assertEqual((result["delta"], result["state"]), (-18, "drop"))

    def test_exact_thresholds(self):
        d = fixture()
        for previous, current, expected in [(9, 0, "normal"), (10, 3, "normal"),
                (10, 2, "drop"), (40, 12, "drop"), (40, 13, "normal"), (0, 0, "normal")]:
            with self.subTest(previous=previous, current=current):
                d["observations"][0].update(before=previous, after=current)
                self.assertEqual(netops.analyze(d)["aps"][0]["state"], expected)

    def test_strict_fixture(self):
        for key, value in [("id", "<AP>"), ("id", "AP-02"), ("before", True),
                           ("before", None), ("after", -1), ("after", None),
                           ("after", "1"), ("after", 1.0), ("collected", "false"),
                           ("notes", "not a lab field")]:
            with self.subTest(key=key, value=value):
                d = fixture()
                d["observations"][0][key] = value
                with self.assertRaises(ValueError):
                    netops.analyze(d)

    def test_synthetic_only(self):
        for bad in [None, [], {}, {"source": "production", "observations": fixture()["observations"]},
                    {"source": "synthetic", "observations": []}]:
            with self.assertRaises(ValueError):
                netops.analyze(bad)

    def test_zero_metrics_present(self):
        data = fixture()
        data["observations"] = data["observations"][:1]
        metrics = netops.metrics(netops.analyze(data))
        self.assertIn('netops_lab_aps{state="failed"} 0\n', metrics)
        self.assertIn('netops_lab_aps{state="drop"} 0\n', metrics)
        self.assertNotIn("AP-01", metrics)


class ApiTests(unittest.TestCase):
    def test_loopback_http(self):
        report = netops.analyze(fixture())
        with running(netops.make_server(report, port=0)) as port:
            for endpoint, status, fragment in [
                ("/", 200, "AP-06"), ("/healthz", 200, '"ok"'), ("/missing", 404, "not found"),
                ("/metrics", 200, 'netops_lab_aps{state="drop"} 2'),
                ("/api/v1/report", 200, '"synthetic"')]:
                with self.subTest(url=endpoint):
                    with contextlib.closing(HTTPConnection("127.0.0.1", port, timeout=3)) as conn:
                        conn.request("GET", endpoint)
                        response = conn.getresponse()
                        self.assertEqual(response.status, status)
                        body = response.read().decode()
                        self.assertIn(fragment, body)
                        if endpoint == "/api/v1/report":
                            self.assertEqual(json.loads(body), report)
                        elif endpoint == "/metrics":
                            self.assertIn("version=0.0.4", response.headers["Content-Type"])
                            try:
                                from prometheus_client.parser import text_string_to_metric_families
                            except ImportError:
                                continue
                            metric = list(text_string_to_metric_families(body))[0]
                            self.assertEqual({s.labels["state"]: int(s.value) for s in metric.samples},
                                             report["counts"])


class SummaryTests(unittest.TestCase):
    def test_default_is_offline(self):
        with patch.object(netops, "HTTPConnection", side_effect=AssertionError("network")), \
             contextlib.redirect_stdout(io.StringIO()) as buf:
            netops.main(["report"])
        self.assertEqual(json.loads(buf.getvalue()), netops.analyze(fixture()))

    def test_model_sees_only_counts(self):
        messages = []

        class Stub(BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass

            def do_POST(self):
                body = self.rfile.read(int(self.headers["Content-Length"]))
                if self.path == "/api/show":
                    self.send_response(200)
                    self.end_headers()
                    self.wfile.write(b'{"model_info":{"general.architecture":"test"}}')
                    return
                messages.append((self.path, body))
                self.send_response(200)
                self.end_headers()
                self.wfile.write(json.dumps({"response": json.dumps({"text": "정상 3대, 급감 후보 2대, 수집 실패 1대"}), "done": True}).encode())

        report = netops.analyze(fixture())
        original = copy.deepcopy(report)
        with running(ThreadingHTTPServer(("127.0.0.1", 0), Stub)) as port, \
             patch.object(netops, "OLLAMA_PORT", port):
            note = netops.summary(report["counts"], "mock")
        self.assertEqual(messages[0][0], "/api/generate")
        self.assertNotIn(b"AP-", messages[0][1])
        self.assertEqual(note, {"source": "ollama", "text": "정상 3대, 급감 후보 2대, 수집 실패 1대"})
        self.assertEqual(report, original)

    def test_cloud_name_is_refused_without_contact(self):
        with patch.object(netops, "HTTPConnection", side_effect=AssertionError("network")):
            draft = netops.summary(netops.analyze(fixture())["counts"], "example:cloud")
        self.assertEqual(draft["source"], "rules")

    def test_remote_model_is_refused(self):
        with patch.object(netops, "HTTPConnection") as connection:
            response = connection.return_value.getresponse.return_value
            response.status = 200
            response.read.return_value = b'{"model_info":{"x":"y"},"remote_model":"example"}'
            draft = netops.summary(netops.analyze(fixture())["counts"], "example")
            self.assertEqual(connection.return_value.request.call_count, 1)
            self.assertEqual(draft["source"], "rules")

    def test_mismatched_model_drafts_are_rejected(self):
        counts = netops.analyze(fixture())["counts"]
        for reply in ["AP 수량이 증가합니다", "정상 2대, 급감 후보 3대, 수집 실패 1대",
                      "정상 3대, 급감 후보 2대, 수집 실패 1대, 추가 5대", "정상 3대",
                      "정상 3대, 급감 후보 2대, 수집 실패 1대, 장애가 증가 중입니다.",
                      "정상 3대, 급감 후보 2대, 수집 실패 1대\n",
                      "정상 3대, 급감 후보 2대, 수집 실패 1대는 아닙니다."]:
            self.assertFalse(netops.consistent(reply, counts))

    def test_disconnected_fallback(self):
        with patch.object(netops, "HTTPConnection", side_effect=TimeoutError):
            result = netops.summary(netops.analyze(fixture())["counts"], "mock")
        self.assertEqual(result["source"], "rules")
        self.assertIn("2", result["text"])
