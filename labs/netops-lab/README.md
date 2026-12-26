# NetOps Lab · AP 관측 비교

한 AP에서 접속 단말이 10대에서 2대로 줄었다. 다른 AP는 이번 조회에 실패했다. 두 AP를 같은 장애로 묶으면 어느 쪽부터 확인해야 하는지 알기 어렵다. 이 실습에서는 관측 성공 여부를 먼저 확인하고, 유효한 관측값에만 급감 판정을 적용한다.

합성 AP 6대의 두 시점 자료만 사용한다. 운영망 접속, 실장비 설정 변경, 실제 주소나 계정 입력은 필요 없다. 이 예제의 임계값은 독립적인 실습 기준이다. AWQM의 제품 규칙이나 고객사 기준으로 해석하지 않는다.

## 1. Linux에서 시작

Python 3.11 이상을 권장한다. 앱과 기본 시험은 표준 라이브러리만 사용한다. 이 폴더를 터미널에서 열고 아래 명령을 실행한다.

```bash
python3 -B -m unittest discover -s tests -v
python3 netops.py report
python3 netops.py serve
```

브라우저에서 [대시보드](http://127.0.0.1:8765/)를 열거나, 새 터미널에서 읽기 전용 API를 조회한다. 종료하려면 서버를 실행한 터미널에서 Ctrl+C를 누른다.

```bash
curl -fsS http://127.0.0.1:8765/healthz
curl -fsS http://127.0.0.1:8765/api/v1/report
curl -fsS http://127.0.0.1:8765/metrics
```

앱을 시작할 때 `sample.json`에서 한 번 계산한 결과를 제공한다. 파일을 수정한 경우 서버를 다시 시작해야 한다. `--container` 옵션은 이 실습의 Compose 컨테이너 안에서만 사용한다. 세 서비스의 포트는 호스트의 127.0.0.1에만 연결한다. 이 브리지 구성은 컨테이너의 외부 송신까지 차단하지 않는다.

## 2. 판정 근거 읽기

급감 후보가 되려면 직전 접속 단말이 **10대 이상**, 감소폭이 **8대 이상**, 현재 값이 직전의 **30% 이하**여야 한다. 세 조건을 모두 만족해도 실제 이용자 영향은 추가 확인이 필요하다. 여기서 정상은 급감 조건을 벗어났다는 뜻이다.

| AP | 이전 → 현재 | 판정 | 확인할 점 |
|---|---|---|---|
| AP-01 | 18 → 19 | 정상 | 직전보다 한 대 늘었다. |
| AP-02 | 10 → 2 | 급감 후보 | 8대 감소했다. 주변 AP로 이동했는지, 이용자 영향이 있었는지 확인한다. |
| AP-03 | 20 → 미수집 | 수집 실패 | 증감도 비워 둔다. 수집 상태를 재확인한다. |
| AP-04 | 4 → 0 | 정상 | 0대는 유효한 관측이다. 이전 값이 기준보다 작다. |
| AP-05 | 30 → 9 | 급감 후보 | 30% 경계가 조건에 포함된다. |
| AP-06 | 10 → 3 | 정상 | 감소폭이 7대로 기준에 미달한다. |

연습할 때는 원본의 복사본에서 AP-03의 `collected`를 `true`, `after`를 `0`으로 바꾼 뒤 CLI를 다시 실행한다. 실패 1대가 급감 후보로 이동하면 정상 3대, 급감 후보 3대, 실패 0대가 된다. 아래 통합 시험 전에 원본으로 복원한다.

## 3. Ansible로 같은 결과 확인

아래 예시는 Python 3.12에서 실행했다. Ansible이 이미 설치된 경우 설치 명령을 건너뛴다. 설치 시 패키지 저장소 연결이 필요하다. 플레이북은 localhost만 대상으로 하며 장비와의 SSH 연결을 사용하지 않는다.

```bash
python3 -m venv .venv
. .venv/bin/activate
python -m pip install ansible-core==2.20.12
ansible-playbook -i localhost, verify.yml
```

API가 기본 포트에서 실행 중이라면 다음 명령으로 CLI와 API의 모든 판정값도 대조한다. 검증 성공 시 `ok=5 changed=0 failed=0 skipped=0`이 표시된다.

```bash
ansible-playbook -i localhost, verify.yml -e verify_http=true
```

## 4. Docker Compose로 관측 구성 실행

개별 Python 서버가 사용하던 8765 포트를 먼저 비운다. Docker 엔진과 Compose v2가 필요하며, 첫 실행에는 이미지 다운로드가 필요하다. 실습 전용 비밀번호를 설정한다. 모든 포트는 호스트의 127.0.0.1에만 게시한다.

```bash
export GRAFANA_ADMIN_PASSWORD="$(python3 -c 'import secrets; print(secrets.token_urlsafe(24))')"
docker compose config -q
docker compose up -d --build
docker compose ps
python3 verify_stack.py
```

- [앱](http://127.0.0.1:8765/)은 상태별 AP 수를 `netops_lab_aps` 게이지로 제공한다. 장비 식별자를 지표 라벨로 사용하지 않는다.
- [Prometheus](http://127.0.0.1:9090/)에서 `netops_lab_aps{job="netops-lab"}`을 조회한다. 10초마다 같은 합성 스냅샷을 읽는다.
- [Grafana](http://127.0.0.1:3000/d/netops-ap-lab)에서 `admin` 계정과 위 비밀번호로 로그인한다. 로컬 터미널에서만 `printenv GRAFANA_ADMIN_PASSWORD`로 확인한다. NetOps 폴더의 정상·급감·실패 세 패널과 시계열 한 패널을 확인한다. 최초 수집 전에는 그래프가 비어 있을 수 있다.
- `verify_stack.py`는 로컬 서비스에만 연결한다. 앱 보고서, Prometheus 관측값, Grafana에 등록된 패널 4개의 질의 결과를 최대 90초간 대조한다. 고정 입력을 반복 조회하는 실습이므로 이 그래프를 실제 시계열이나 장기 운영 증거로 쓰지 않는다.

종료 시 아래 명령으로 실습 환경을 정리한다. Grafana에 따로 저장한 내용은 백업하지 않는다.

```bash
docker compose down
unset GRAFANA_ADMIN_PASSWORD
```

## 5. 선택적 로컬 AI 요약

기본 명령은 모델을 호출하지 않는다. 선택적으로 로컬 Ollama에서 클라우드 기능을 끄고 이미 내려받아 설치한 로컬 모델을 사용한다. 네트워크가 차단된 로컬 모드에서 합성 입력만 사용한다. 모델 파일과 Ollama 실행 파일은 포함하지 않는다.

```bash
ollama list
python3 netops.py report --ollama-model YOUR_LOCAL_MODEL
```

`YOUR_LOCAL_MODEL`을 `ollama list`에 나온 모델명으로 바꾼다. 앱은 127.0.0.1의 11434 포트로만 접근한다. 모델 메타데이터에서 원격 모델이 확인되거나 모델명에 cloud가 포함되면 호출을 중단한다. 요약에 보내는 동적 데이터는 세 상태의 집계값뿐이다. 응답을 구조화한 뒤 정상, 급감 후보, 수집 실패의 각 대수를 다시 대조한다. 모델이 없거나 요청이 실패하거나 세 숫자가 분류별로 일치하지 않으면 `draft.source`는 `rules`로 표시된다. `ollama`라고 표시된 문장은 검토용 초안이다. 숫자를 원본 JSON과 대조하고 문장만으로 원인을 단정하지 않는다. 모델 응답은 AP 판정, 지표, 자동 조치에 사용하지 않는다.

[실행 결과와 남은 검증 범위](VERIFICATION.md)
