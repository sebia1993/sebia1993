# 검증 기록 · 2026년 12월 27일 한국시간

Debian 13 x86-64 Linux에서 합성 관측 6건을 사용했다. 실제 내부망 데이터와 장비는 사용하지 않았다. 기준 답은 정상 3대, 급감 후보 2대, 수집 실패 1대다.

| 검사 | 확인 결과 |
|---|---|
| Python 3.12.16 | 표준 라이브러리와 보조 패키지가 있는 두 환경에서 동일한 13개 시험을 모두 통과했다. |
| 실제 로컬 HTTP | 화면, 상태 확인, JSON, 지표, 잘못된 경로의 404 응답을 확인했다. |
| 분류 경계 | 0대와 미수집 분리, 30% 경계값, 8대 감소 조건, 음수·잘못된 형식·중복 ID 거부를 확인했다. |
| 브라우저 | Chromium에서 320·390·768·1,440px 너비로 표의 6개 행이 표시되고 가로 넘침이 없었다. |
| Ansible Core 2.20.12 | localhost에서 5개 작업을 실행했다. 성공 5건, 변경·실패·건너뜀 각 0건이다. CLI와 실제 API의 JSON이 일치했다. |
| Docker Compose v2.39.4 | 로컬에서 서비스 3개와 필수 비밀번호 변수의 구문을 확인했다. 첫 CI에서 내부 전용 네트워크에 포트가 게시되지 않아 호스트 접속이 실패했다. 프로젝트 브리지와 127.0.0.1 전용 포트 매핑을 적용하고 자동 검사에서 실제 바인딩도 대조한다. 이 Linux 작업 환경에는 Docker 데몬이 없다. 별도 컨테이너 실행 결과는 해당 커밋의 [자동 검사](https://github.com/sebia1993/sebia1993/actions/workflows/netops-lab.yml)에서 확인한다. |
| Prometheus 3.5.0 | promtool로 설정 및 실제 지표 구문을 확인했다. Linux 프로세스에서 앱을 직접 수집해 정상 3, 급감 2, 실패 1을 조회했다. |
| Grafana 12.1.1 | 데이터 소스와 대시보드 netops-ap-lab을 자동 등록했다. Grafana API를 통해 단일값 패널 3개의 값 3·2·1과 시계열 패널의 세 계열을 확인했다. |
| 모델 연동 시험 | 기본 무호출, 합성 집계값 전송, 원격 모델·클라우드 이름 차단, 시간 초과 시 규칙 문구 대체, 잘못된 요약 거부를 시험했다. |
| 실제 로컬 모델 | Ollama 0.13.5와 Qwen2.5 0.5B Instruct Q4_K_M을 Linux CPU에서 실행했다. 초기 자유 형식 응답은 숫자를 누락하거나 근거 없는 추세를 언급했다. 출력 형식과 숫자 검증을 추가한 뒤 ‘정상 3대, 급감 후보 2대, 수집 실패 1대’를 확인했다. |

## 검사 환경 구분

Docker 구성 검증과 Linux 프로세스 연동 시험을 별도로 수행했다. Linux 시험은 구성 파일의 복사본에서 호스트명과 디렉터리를 로컬 환경에 맞췄다. 앱은 8765번, Prometheus는 19090번, Grafana는 13000번을 사용했다. 시계열의 첫 데이터가 아직 없을 때는 수집 주기가 지난 뒤 다시 확인했다. 대시보드 JSON, PromQL, 앱의 분류 규칙은 그대로 사용했다.

실습 폴더에서 다음 명령으로 기본 결과를 재현한다.

```bash
python3 -B -m unittest discover -s tests -v
python3 netops.py report
```

전체 구성에서는 README 순서에 따라 서비스가 올라온 뒤 `python3 verify_stack.py`를 실행한다. 이 스크립트는 고정된 로컬 주소에서만 동작하며 결과가 다르면 0이 아닌 종료 코드를 반환한다. 이 기록으로 현장 장애 탐지 정확도, 시간 절감률, 연속 운영 안정성을 산출하지 않는다.

## 로컬 모델 시험의 범위

임시 저장소에 공식 GGUF 모델을 가져와 ChatML 메시지 형식과 2,048 토큰 문맥을 사용했다. 모델과 실행 도구는 패키지에 포함하지 않는다. 요청은 루프백으로만 보내고 클라우드를 비활성화했다. 숫자 누락, 자리 바꿈, 추가 숫자, 시간 초과 시 모델 초안을 폐기하는지 시험했다. 추가 회귀 검증에서 숫자가 맞아도 임의의 추세나 부정문이 붙을 수 있어 전체 문장과 JSON 키를 대조하도록 보강했다. 실제 모델의 앞선 정상 응답을 최종 검증 함수로 다시 확인했다. 이 예제 한 건의 검증 결과로 모델의 일반적인 정확도나 운영 로그 분석 역량을 주장할 수 없다.

## 최종 실행 출력 발췌

```text
Ran 13 tests in 0.061s

OK
Compose validation PASS ['grafana', 'lab', 'prometheus']
promtool metrics PASS
localhost                  : ok=5    changed=0    unreachable=0    failed=0    skipped=0    rescued=0    ignored=0
Prometheus scrape PASS {'normal': 3, 'drop': 2, 'failed': 1}
Grafana provision PASS netops-ap-lab
Grafana query PASS [[3], [2], [1], [1, 2, 3]]
REST API, Prometheus, Grafana 4개 패널 일치 {'normal': 3.0, 'drop': 2.0, 'failed': 1.0}
lab dashboard 320 390 768 1440 PASS
ollama version is 0.13.5
{'normal': 3, 'drop': 2, 'failed': 1} {'source': 'ollama', 'text': '정상 3대, 급감 후보 2대, 수집 실패 1대'}
```
