"""Offline AP classification lab. All HTTP routes are read-only."""
import argparse
from html import escape
from http.client import HTTPConnection, HTTPException
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import re

SAMPLE = Path(__file__).with_name("sample.json")
PAGE = Path(__file__).with_name("dashboard.html")
OLLAMA_PORT = 11434
LABEL = {"normal": "정상", "drop": "급감 후보", "failed": "수집 실패"}
REASON = {
    "normal": "급감 기준에 해당하지 않음",
    "drop": "사용자 영향과 주변 AP 이동 확인",
    "failed": "수집 상태부터 재확인",
}


def valid_number(value):
    return type(value) is int and value >= 0


def analyze(data):
    """Validate a synthetic snapshot. A failed reading never becomes a zero."""
    if (not isinstance(data, dict) or set(data) != {"source", "observations"}
            or data["source"] != "synthetic" or not isinstance(data["observations"], list)
            or not data["observations"]):
        raise ValueError("합성 예제의 형식을 확인하세요.")
    counts = dict.fromkeys(LABEL, 0)
    seen = set()
    aps = []
    for row in data["observations"]:
        if not isinstance(row, dict) or set(row) != {"id", "before", "after", "collected"}:
            raise ValueError("지원하지 않는 필드입니다.")
        key, before, after, ok = (row[k] for k in ("id", "before", "after", "collected"))
        if (not isinstance(key, str) or not re.fullmatch("AP-[0-9]{2,4}", key) or key in seen
                or type(ok) is not bool or not valid_number(before)
                or (not valid_number(after) and (ok or after is not None))):
            raise ValueError("AP 식별자 또는 측정값 오류")
        seen.add(key)
        if not ok:
            state, after = "failed", None
        elif before >= 10 and before - after >= 8 and 10 * after <= 3 * before:
            state = "drop"
        else:
            state = "normal"
        counts[state] += 1
        aps.append({"id": key, "before": before, "after": after,
                    "delta": after - before if ok else None, "state": state})
    return {"source": "synthetic", "counts": counts, "aps": aps}


def metrics(report):
    lines = ["# HELP netops_lab_aps Simulated access points by observed state.",
             "# TYPE netops_lab_aps gauge"]
    lines.extend(f'netops_lab_aps{{state="{key}"}} {value}'
                 for key, value in report["counts"].items())
    return "\n".join(lines) + "\n"


def consistent(text, counts):
    if not isinstance(text, str) or len(text) > 150 or "\n" in text.strip():
        return False
    # A small model may omit a count, swap labels, or invent more numbers.
    pairs = re.findall(r"(정상|급감 후보|수집 실패)\s*[:：]?\s*(\d+)\s*대", text)
    return (len(pairs) == len(re.findall(r"\d+", text)) == 3
            and dict(pairs) == {LABEL[k]: str(n) for k, n in counts.items()})


def summary(counts, model):
    """Optional plain-text draft using aggregate counts on loopback only."""
    fallback = {"source": "rules",
                "text": f"급감 후보 {counts['drop']}대의 영향을 확인하고 "
                        f"수집 실패 {counts['failed']}대는 별도로 재조회하세요."}
    if not re.fullmatch(r"[A-Za-z0-9._:/-]{1,100}", model) or "cloud" in model.lower():
        return fallback
    conn = None
    try:
        # Avoid inherited proxy settings. Do not follow redirects.
        conn = HTTPConnection("127.0.0.1", OLLAMA_PORT, timeout=30)
        conn.request("POST", "/api/show", json.dumps({"model": model}).encode(),
                     {"Content-Type": "application/json"})
        metadata = conn.getresponse()
        if metadata.status != 200:
            return fallback
        details = json.loads(metadata.read(1_000_000))
        if (not isinstance(details, dict) or not details.get("model_info")
                or details.get("remote_model") or details.get("remote_host")):
            return fallback
        digits = "[0-9]{1," + str(len(str(sum(counts.values())))) + "}"
        pattern = f"^정상 {digits}대, 급감 후보 {digits}대, 수집 실패 {digits}대$"
        payload = {"model": model, "stream": False, "options": {"temperature": 0, "num_predict": 64, "num_thread": 2},
                   "format": {"type": "object", "properties": {"text": {"type": "string",
                              "pattern": pattern}},
                              "required": ["text"], "additionalProperties": False},
                   "prompt": "JSON text에 한국어 집계문만 출력하세요. 원인이나 설명 없이 세 숫자를 그대로 사용하세요. "
                             "형식은 '정상 N대, 급감 후보 N대, 수집 실패 N대'입니다. "
                             "N은 해당 분류의 대수입니다. 입력 "
                             + json.dumps({LABEL[k]: n for k, n in counts.items()}, ensure_ascii=False)}
        conn.request("POST", "/api/generate", json.dumps(payload).encode(),
                     {"Content-Type": "application/json"})
        response = conn.getresponse()
        if response.status == 200:
            result = json.loads(response.read(64_000))
            if isinstance(result, dict) and result.get("done") is True:
                raw = result.get("response")
                draft = json.loads(raw) if isinstance(raw, str) else None
                text = draft.get("text") if isinstance(draft, dict) else None
                if consistent(text, counts):
                    return {"source": "ollama", "text": text.strip()}
    except (OSError, ValueError, HTTPException):
        pass
    finally:
        if conn is not None:
            conn.close()
    return fallback


def dashboard(report):
    page = PAGE.read_text(encoding="utf-8")
    for state, value in report["counts"].items():
        page = page.replace("{{" + state + "}}", str(value))
    rows = []
    for ap in report["aps"]:
        key = escape(ap["id"])
        state = ap["state"]
        before = ap["before"]
        after = ap["after"] if ap["after"] is not None else "미수집"
        delta = f"{ap['delta']:+d}" if ap["delta"] is not None else "—"
        rows.append(f'<tr><th scope="row">{key}</th><td>{before}</td><td>{after}</td>'
                    f'<td>{delta}</td><td><span class="{state}">{LABEL[state]}</span></td>'
                    f'<td>{REASON[state]}</td></tr>')
    return page.replace("{{rows}}", "".join(rows))


def make_server(report, port=8765, host="127.0.0.1"):
    mime_json = "application/json; charset=utf-8"
    responses = {
        "/": ("text/html; charset=utf-8", dashboard(report)),
        "/healthz": (mime_json, '{"status":"ok"}'),
        "/api/v1/report": (mime_json, json.dumps(report, ensure_ascii=False, indent=2)),
        "/metrics": ("text/plain; version=0.0.4; charset=utf-8", metrics(report)),
    }

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            if self.path not in responses:
                self.send_error(404, "not found")
                return
            content_type, content = responses[self.path]
            body = content.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Security-Policy", "default-src 'none'; style-src 'unsafe-inline'")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.end_headers()
            self.wfile.write(body)

    return ThreadingHTTPServer((host, port), Handler)


def main(argv=None):
    parser = argparse.ArgumentParser(description="합성 AP 관측값 분류 실습")
    sub = parser.add_subparsers(dest="command", required=True)
    cli = sub.add_parser("report", help="합성 예제를 JSON으로 출력합니다.")
    cli.add_argument("--ollama-model", help="선택 사항. 이미 설치한 로컬 모델명")
    web = sub.add_parser("serve", help="읽기 전용 웹 화면과 API를 엽니다.")
    web.add_argument("--port", type=int, default=8765)
    web.add_argument("--container", action="store_true", help="격리된 Compose 네트워크 전용")
    args = parser.parse_args(argv)
    report = analyze(json.loads(SAMPLE.read_text(encoding="utf-8")))
    if args.command == "report":
        if args.ollama_model:
            report["draft"] = summary(report["counts"], args.ollama_model)
        print(json.dumps(report, ensure_ascii=False, indent=2))
        return
    host = "0.0.0.0" if args.container else "127.0.0.1"
    with make_server(report, args.port, host) as server:
        print(f"Listening on {host}:{server.server_port}", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
