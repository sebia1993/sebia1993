"""Read-only integration check for this lab's loopback Compose deployment."""
import base64
from http.client import HTTPConnection, HTTPException
import json
import os
import time
from urllib.parse import urlencode

EXPECTED = {"normal": 3, "drop": 2, "failed": 1}


def request(port, path, payload=None, password=None):
    conn = HTTPConnection("127.0.0.1", port, timeout=4)
    headers = {"Content-Type": "application/json"}
    if password:
        token = base64.b64encode(("admin:" + password).encode()).decode()
        headers["Authorization"] = "Basic " + token
    try:
        conn.request("POST" if payload else "GET", path,
                     json.dumps(payload).encode() if payload else None, headers)
        response = conn.getresponse()
        if response.status != 200:
            raise ValueError(f"{port} {path} HTTP {response.status}")
        return json.loads(response.read())
    finally:
        conn.close()


def check(password, lab_port=8765, prom_port=9090, grafana_port=3000):
    report = request(lab_port, "/api/v1/report")
    if report["source"] != "synthetic" or report["counts"] != EXPECTED:
        raise ValueError("예제 입력값 또는 앱의 판정이 정답표와 다릅니다.")
    expr = 'netops_lab_aps{job="netops-lab"}'
    samples = request(prom_port, "/api/v1/query?" + urlencode({"query": expr}))["data"]["result"]
    counts = {x["metric"]["state"]: float(x["value"][1]) for x in samples}
    if len(samples) != 3 or counts != EXPECTED:
        raise ValueError(f"Prometheus 관측값 확인 필요 {counts}")
    panels = request(grafana_port, "/api/dashboards/uid/netops-ap-lab",
                     password=password)["dashboard"]["panels"]
    if len(panels) != 4:
        raise ValueError("Grafana 대시보드 패널 수 불일치")
    # Allow the first 10-second Prometheus range boundary to pass before retrying.
    for panel, expected in zip(panels, ([3], [2], [1], [1, 2, 3])):
        query = {"from": "now-5m", "to": "now", "queries": panel["targets"]}
        result = request(grafana_port, "/api/ds/query", query, password)
        frames = result["results"]["A"]["frames"]
        values = sorted(f["data"]["values"][-1][-1] for f in frames)
        if values != expected:
            raise ValueError(f"Grafana {panel['title']} 값 확인 필요 {values}")
    print("REST API, Prometheus, Grafana 4개 패널 일치", counts)


if __name__ == "__main__":
    key = os.environ.get("GRAFANA_ADMIN_PASSWORD")
    if not key:
        raise SystemExit("Compose 실행에 사용한 GRAFANA_ADMIN_PASSWORD를 설정하세요.")
    end = time.monotonic() + 90
    while True:
        try:
            check(key)
            break
        except (HTTPException, OSError, ValueError, TypeError, KeyError, IndexError) as ex:
            if time.monotonic() >= end:
                raise SystemExit(f"확인 실패 · {ex}") from ex
            time.sleep(3)
