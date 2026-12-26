# 네트워크 판정 검증 기록

2026년 12월 27일 01:57 KST · 3단계 실적 근거 · 합성 회귀 시험

## 무엇을 검증했나

공개 저장소 3곳의 판정 모듈에 각 12개씩, 서로 다른 합성 입력 36개를 넣었다. 고정한 기대 상태와 36건 모두 일치했다. 그중 5건은 정보가 모자랄 때 판정을 보류해야 하는 사례다. 이 결과로 **운영망 탐지 정확도나 업무 시간 절감률을 추정할 수 없다.**

| 모듈 | 일치 | 양성 | 음성 | 보류 | 건별 중앙값 | 95백분위 |
|---|---:|---:|---:|---:|---:|---:|
| AWQM | 12/12 | 4 | 6 | 2 | 100.659 µs | 259.055 µs |
| HPE Comware | 12/12 | 7 | 5 | 0 | 302.500 µs | 698.674 µs |
| Policy Mapper | 12/12 | 4 | 5 | 3 | 92.463 µs | 296.880 µs |

세 그룹의 양성 정의는 다르다. 그룹별 기대 양성에서 미탐은 각각 0/4, 0/7, 0/4였다. 기대 음성에서 오탐은 각각 0/6, 0/5, 0/5였다. 보류를 요구하는 입력은 모두 보류했고, 판정 가능한 31건 중 불필요한 보류는 없었다. 세 그룹 모두 오탐·미탐·보류를 분리해 집계했다.

## 세 가지 인터뷰 사례

### 1. AP가 살아 있어도 접속 단말이 줄어든다

A01은 AP가 Up이고 직전 5회 단말 수가 10대다. 다음 관측이 2대이면 조사 후보인 WATCH에 들어간다. 같은 조건에서 3대가 관측된 A02에는 신호가 없다. A09는 수집 미완료, A10은 AP가 Up이 아니므로 둘 다 단말 급감 여부를 UNKNOWN으로 남긴다. A11과 A12는 120초 간격을 값으로 넣어 지속과 회복 단계를 검사한다. 이 시간은 합성 시계로 진행한다.

- 양성은 마지막 상태가 WATCH 또는 SUSTAINED인 경우다.
- 음성은 마지막 상태가 OBSERVED 또는 RECOVERED인 경우다. OBSERVED는 이 측정에서 급감 조사 신호가 없다는 의미이며 기준 자료 부족도 포함한다. 무선 서비스 전체의 정상 여부는 판정하지 않는다.
- 보류는 관측 품질이 UNKNOWN인 경우다. 관측 프레임은 메모리에서 생성했다. SSH 수집과 원문 파싱은 검증 범위에서 제외했다.

[AWQM 판정 소스](https://github.com/sebia1993/Aruba-Wireless-Quality-Monitor/blob/9c85406f9887866e8d4d8ba47a67f5d788e3ea5a/awqm/hang_detection.py) · [저장소의 기존 시험](https://github.com/sebia1993/Aruba-Wireless-Quality-Monitor/blob/9c85406f9887866e8d4d8ba47a67f5d788e3ea5a/tests/test_hang_detection.py)

### 2. 계획 단절 중에 다른 백본의 OSPF도 변한다

H09와 H10은 같은 장비의 동일한 접속 실패에 대해 작업 단계만 달리했다. 계획된 OFF 단계에서는 Critical/expected, 계획 밖에서는 Critical/unexpected로 분류했다. H12에서는 3호기의 계획 단절과 4호기의 OSPF Full → Init 변화가 동시에 나타난다. 이 한 시나리오에서 두 결과가 각각 예상과 일치해야 통과한다.

- 양성은 비교 대상 중 하나라도 unexpected가 있는 경우다. 음성은 나머지다.
- HPE의 Info/unknown과 Unchanged/unknown은 정보 또는 변화 없음에 대한 기대성 분류다. 판정 보류에 합산하지 않았다.
- **오류를 발견한 과정**　최초 모의 입력에 명령 분류가 없었다. 모든 명령에 기본 분류 general을 넣으면 12건 중 8건만 맞았다. 실제 제품의 명령 설정을 읽도록 측정기를 수정했더니 정답표를 바꾸지 않고 12건이 모두 맞았다. 별도 대조군에서는 같은 분류 누락을 의도적으로 재현했다. H01, H04, H05, H12에서 차이가 발생했다. 이 4건은 모의 입력 구성의 오류였다. 제품 소스는 수정하지 않았다.
- 제품의 SnapshotStore로 로컬 임시 디렉터리에 만든 두 스냅샷을 비교한다. 실제 스위치에는 명령을 보내지 않는다.

[HPE 비교 소스](https://github.com/sebia1993/hpe-comware-change-validator/blob/373f5fe65244843217004bf5adbf53bbd45c89cb/core/diff_engine.py) · [명령 분류](https://github.com/sebia1993/hpe-comware-change-validator/blob/373f5fe65244843217004bf5adbf53bbd45c89cb/config/commands.yaml) · [계획된 변경 규칙](https://github.com/sebia1993/hpe-comware-change-validator/blob/373f5fe65244843217004bf5adbf53bbd45c89cb/config/analysis_rules.yaml)

### 3. 앞선 규칙의 상세 주소가 누락됐다

P01~03은 문서 예시용 주소 192.0.2.70에서 198.51.100.7로 향하는 동일한 HTTPS 질의다. 첫 규칙은 Alias를 대상으로 차단하며 그다음은 모든 주소를 허용한다. Alias 정보가 없으면 보류, 목적지가 일치하면 차단, 다른 주소라면 두 번째 규칙을 적용해 허용했다.

- 양성은 blocked, 음성은 allowed, 보류는 unknown이다.
- 결과는 같은 이름의 Role과 ACL에 대한 설정상 판정이다. 실제 단말에 동적으로 적용된 Role과 실통신 상태는 별도다.

[Policy Mapper 판정 소스](https://github.com/sebia1993/aruba-wireless-policy-mapper/blob/f24ec3432e305210faed1f5a2d8bb21d09208f08/src/wlc_role_acl_collector/acl_evaluator.py) · [저장소의 기존 시험](https://github.com/sebia1993/aruba-wireless-policy-mapper/blob/f24ec3432e305210faed1f5a2d8bb21d09208f08/tests/test_acl_evaluator.py)

## 계측 범위와 해석

- Linux x86_64, Python 3.12.16, PyYAML 6.0.3. 소스는 아래 명령으로 각 저장소에서 고정한 커밋을 따로 받아 실행했다.
- 사전 정의한 입력마다 한 번 예열했다. 순서는 난수 시드 1729로 섞었고 각 30회 반복했다. 프로젝트별 360회, 전체 1,080회의 시간 표본이다. 예열 36회와 별도 HPE 대조 실행 12회는 표본에서 제외했다. 같은 결과가 매번 반복되는지도 확인했다. 1,080회는 독립 사례 수가 아니다.
- 시간은 perf_counter_ns로 쟀다. 각 모듈의 360개 표본을 합쳐 중앙값과 95백분위 순서통계량(작은 값부터 342번째)을 계산했다. 1,000 µs는 1 ms다.
- AWQM은 새 규칙 객체 초기화와 한 사례의 모든 프레임 평가, HPE는 생성된 스냅샷 두 건의 파일 읽기와 비교, Policy Mapper는 규칙 데이터 구성과 질의 평가를 포함한다. 입력 준비, 임포트, 기대값 대조, 결과 파일 저장은 제외했다. 작업의 크기와 파일 접근 방식이 달라 수치로 제품 성능의 순위를 매길 수 없다.
- 소스의 규칙과 기존 회귀 시험을 참고해 작성한 사례다. 별도의 독립적인 현장 정답 데이터는 없다. 다시 실행하면 장비 부하와 환경에 따라 처리시간이 변한다. 24·72시간 연속 안정성, 운영 자동화율, 수동 작업과의 시간 비교는 수행하지 않았다.

## 재현

원본 결과를 검산할 때는 Python 3.12 표준 라이브러리만 필요하다. 압축을 푼 이 폴더에서 아래 명령을 실행하면 CSV와 JSON의 일치 여부, 36개 정답, 시간 표본 수, 중앙값, 95백분위, 대조 결과를 독립적으로 다시 계산한다.

```bash
python verify.py
```

모듈을 다시 실행할 때는 Git과 Python 3.12를 준비한다. 아래 예시는 Linux 또는 macOS에서 가상환경을 만들어 실행한다. 처음 실행할 때 패키지와 공개 저장소를 다운로드한다.

```bash
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python measure.py --fetch
python verify.py rerun
```

Windows PowerShell에서는 다음 명령을 사용한다.

```powershell
py -3.12 -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe measure.py --fetch
.venv\Scripts\python.exe verify.py rerun
```

이미 다운로드한 경우 `python measure.py`만 실행하면 외부 접속 없이 다시 검사한다. 별도 준비한 소스가 있다면 `python measure.py --src 경로`를 사용한다. 소스 폴더 구조는 `src/저장소명`이며, Git 커밋이 맞지 않거나 로컬 변경이 있으면 자동 덮어쓰기 없이 중단한다. 결과는 기본적으로 `rerun/`에 저장한다. 다른 경로를 쓰려면 `--out 새폴더`를 붙인다. HPE 저장소는 원래 폴더명을 유지하고 측정기에서만 모듈 경로를 지정한다.

## 증거 파일

| 파일 | 확인 내용 |
|---|---|
| cases.json | 시나리오 입력·정답표 |
| sources.json | 저장소 이름·전체 커밋 SHA·실행 모듈 |
| measure.py | 소스 검증, 합성 자료 생성, 실행, 계측 |
| verify.py | 결과와 시간 표본의 독립 검산 |
| reference/report.json | 환경, 실행 시각, SHA-256, 상세 판정, 통계 |
| reference/cases.csv | 36건의 기대값·실제값·근거 및 지연시간 |
| reference/times.csv | 순서와 시나리오 ID가 포함된 1,080개 시간 표본 |
| reference/hpe_control.csv | 명령 분류 누락을 재현한 별도 대조 결과 |
