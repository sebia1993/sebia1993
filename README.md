# 현상일 | Wireless Network Operations Engineer

기업 무선망과 접속 인증을 운영합니다. 장애 범위를 좁히고 복구 결과를 확인하는 과정에서 반복되는 조회와 비교를 자동화합니다.

- 3개 사업장 WLAN/NAC 직접 운영
- 최대 2.5K+ AP / 250+ Access Switch 규모의 Enterprise Campus 경험
- Aruba WLAN · ClearPass · Campus Switching · Troubleshooting
- 반복 CLI 조회·상태 비교·보고를 Network Automation으로 개선

**[🚀 통합 기술 포트폴리오](https://sebia1993.github.io/portfolio.html)** · [🌐 웹 이력서](https://sebia1993.github.io) · [🛠 프로젝트 상세](https://sebia1993.github.io/projects.html) · [🔍 장애분석 방식](https://sebia1993.github.io/troubleshooting.html) · [📚 학습 로드맵](https://sebia1993.github.io/roadmap.html)

---

## 30초 요약

| 구분 | 내용 |
|---|---|
| 현재 역할 | Wireless Network Operations Engineer |
| 주력 영역 | Aruba WLAN, ClearPass, Enterprise Campus 운영 |
| 운영 범위 | 모니터링 → 분석 → 설정 변경 → 복구 → 검증 → 근거 기반 이관 |
| 차별점 | 반복 네트워크 운영 절차를 자동 수집·분석·HTML 보고 방식으로 개선 |
| 작업 방식 | 운영 문제 정의, 수집 항목과 판정 기준 결정, 시안 검토 및 현장 확인 범위 설정 |

## 대표 프로젝트

운영자가 어떤 근거로 판단을 내리고 언제 결론을 보류하는지 보여 주는 공개 프로젝트입니다. 무선 품질, 백본 변경, 접근 정책 순으로 먼저 살펴보세요.

| 프로젝트 | 운영 질문 | 판단 기준 |
|---|---|---|
| [Aruba Wireless Quality Monitor](https://github.com/sebia1993/Aruba-Wireless-Quality-Monitor) | AP가 켜져 있는데 단말이 급감했다면? | 직전 유효 표본 5개의 중앙값과 현재 단말 수를 비교합니다. 수집에 실패한 시점은 0대로 세지 않습니다. |
| [HPE Comware Change Validator](https://github.com/sebia1993/hpe-comware-change-validator) | 절체 작업 후 어떤 변화부터 확인할까? | 같은 장비의 작업 전후 상태를 비교합니다. 계획한 장비 단절과 다른 장비의 예상 밖 변화를 따로 표시합니다. |
| [Aruba Wireless Policy Mapper](https://github.com/sebia1993/aruba-wireless-policy-mapper) | 뒤에 허용 규칙이 있으면 통과할까? | SSID에서 AAA 프로필, 기본 Role, ACL, Alias까지 추적합니다. 먼저 적용될 수 있는 규칙의 조건부터 확인합니다. |
| [Aruba 2930F Config Backup](https://github.com/sebia1993/aruba-2930f-config-backup) | 여러 번 실행한 Ping 결과를 어떻게 구분할까? | Ping 결과를 내보낼 때 작업 ID와 선택한 항목을 함께 확인합니다. 같은 대상도 측정 시점에 따라 결과가 달라집니다. |
| [Aruba Client Live Tracker](https://github.com/sebia1993/aruba-client-live-tracker-) | 창이 닫힌 시험도 성공으로 볼 수 있을까? | 접속 AP와 무선 품질의 변화를 시간순으로 기록합니다. 장시간 시험에서 관찰이 끝난 이유도 결과와 함께 확인합니다. |
| [Aruba Cluster Health Dashboard](https://github.com/sebia1993/aruba-cluster-health-dashboard) | 수집에 실패하면 기존 장애를 닫아도 될까? | 컨트롤러 응답과 단말 분포를 반복 관찰합니다. 장애 확인, 기준선 변경 승인, 복구 판정을 구분합니다. |

[AWQM 합성 시연 30초](https://github.com/sebia1993/Aruba-Wireless-Quality-Monitor/blob/main/docs/demo/AWQM_AP_Hang_Demo_30s.mp4) · [합성 시나리오 실행](https://sebia1993.github.io/projects/network-demos/) · [판정 시험 및 화면](PORTFOLIO_GUIDE_KO.md)

**기여 범위**  현장 증상과 점검 절차를 바탕으로 요구사항과 판정 기준을 정하고 시안을 검토합니다. AI를 이용한 구현과 자동 시험은 개별 프로젝트의 검증 기록에 따라 설명합니다.

### 기술 스택

`Aruba WLAN` · `Controller / MM` · `ClearPass` · `802.1X` · `RADIUS` · `VLAN` · `Trunk` · `STP` · `LACP` · `Wireshark` · `DHCP` · `DNS` · `ARP` · `TCP/IP` · `Python` · `C#` · `SSH` · `Git`

<details>
<summary><strong>추가 네트워크 운영 프로젝트 보기</strong></summary>

| 프로젝트 | 목적 |
|---|---|
| [Aruba Wireless Policy Mapper](https://github.com/sebia1993/aruba-wireless-policy-mapper) | Alias·Role·ACL 관계와 참조 상태 분석 |
| [Aruba MM Session Cleanup](https://github.com/sebia1993/aruba-mm-session-cleanup) | 세션 정리 대상 고정, 승인, 재시도, 사후 검증을 포함한 안전한 상태 변경 |
| [Multi-target Ping Monitor](https://github.com/sebia1993/multi-target-ping-monitor) | 다수 대상의 지연·손실 실시간 관측과 기록 |
| [Samsung IES Switch Watch](https://github.com/sebia1993/samsung-ies-switch-watch) | 스위치 상태를 Agent/Viewer 구조로 중앙 확인 |
| [Internal Network Transfer Diagnostics](https://github.com/sebia1993/internal-network-transfer-diagnostics) | 사내망 파일 전달과 HTTP/TCP 처리량 진단 |

</details>

## 안전한 상태 변경 자동화

읽기 전용 수집과 실제 장비 상태를 변경하는 자동화는 같은 기준으로 다루지 않습니다.

- [Aruba MM Session Cleanup](https://github.com/sebia1993/aruba-mm-session-cleanup): 삭제 대상을 최초 조회 결과로 고정하고, 승인·재시도·사후 검증 절차를 분리합니다.
- 운영 자동화는 빠른 실행보다 **대상 식별, 입력 검증, 실패 격리, 결과 검증**을 우선합니다.

## 무선 네트워크 진단과 정책 분석

- [Aruba Wireless Policy Mapper](https://github.com/sebia1993/aruba-wireless-policy-mapper): Role·ACL·Alias 관계와 참조 누락을 읽기 전용으로 분석합니다.
- [WLAN Troubleshooter KO](https://github.com/sebia1993/wlan-troubleshooter-ko): 관찰된 명시적 실패와 단순 미관찰을 구분해 과도한 장애 단정을 피합니다.
- [WLAN Live Path Tester KO](https://github.com/sebia1993/wlan-live-path-tester-ko): 단말의 무선 연결 이후 IP·DNS·TCP·HTTP 경로를 단계적으로 확인합니다.

## 검증 결과를 읽는 방법

프로젝트의 자동 테스트, 합성 데이터, 실제 환경 검증은 서로 구분합니다. 테스트 통과를 실제 현장 성과로 표현하지 않고, 공개할 수 없는 운영 수치를 임의로 만들지 않습니다.

<details>
<summary><strong>검증 원칙과 전체 프로젝트 확인</strong></summary>

- 실제 장비 또는 운영환경에서 확인한 범위와 자동 테스트로 확인한 범위를 구분합니다.
- 합성 데이터와 예시 화면을 실제 장애 해결 실적으로 표현하지 않습니다.
- 상태 변경 기능은 가능한 경우 승인·사후 검증·실패 시 중단 원칙을 적용합니다.
- 상세 설계와 검증 근거는 각 저장소 README 및 [기술 검토 가이드](PORTFOLIO_GUIDE_KO.md)에서 확인할 수 있습니다.

전체 네트워크 관련 공개 프로젝트:

- [Aruba Wireless Quality Monitor](https://github.com/sebia1993/Aruba-Wireless-Quality-Monitor)
- [Aruba AirWave AP Monitor](https://github.com/sebia1993/aruba-airwave-ap-monitor)
- [Multi-target Ping Monitor](https://github.com/sebia1993/multi-target-ping-monitor)
- [Aruba Cluster Health Dashboard](https://github.com/sebia1993/aruba-cluster-health-dashboard)
- [Internal Network Transfer Diagnostics](https://github.com/sebia1993/internal-network-transfer-diagnostics)
- [HPE Comware Change Validator](https://github.com/sebia1993/hpe-comware-change-validator)
- [Aruba 2930F Config Backup](https://github.com/sebia1993/aruba-2930f-config-backup)
- [Samsung IES Switch Watch](https://github.com/sebia1993/samsung-ies-switch-watch)
- [Aruba MM Session Cleanup](https://github.com/sebia1993/aruba-mm-session-cleanup)
- [Aruba Wireless Policy Mapper](https://github.com/sebia1993/aruba-wireless-policy-mapper)
- [Aruba Session Tracker](https://github.com/sebia1993/aruba-session-tracker-1)
- [WLAN Live Path Tester KO](https://github.com/sebia1993/wlan-live-path-tester-ko)
- [WLAN Troubleshooter KO](https://github.com/sebia1993/wlan-troubleshooter-ko)

</details>
