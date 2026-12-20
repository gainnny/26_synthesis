# 유기합성학: 게피티닙 역합성 및 반응 분석

이 프로젝트는 게피티닙의 2단계 합성 경로를 대상으로 역합성 탐색, 반응 조건 예측, 수율 모델 적용성 평가, 문헌 선례 비교를 수행한다. 계산 도구가 제안한 경로와 조건을 화학적 근거 및 특허 사례와 나란히 검토해, 각 판단의 근거가 따라가도록 구성했다.

## 경로 개요

선정한 경로는 (1) 클로로퀴나졸린의 친핵성 방향족 치환(SNAr)으로 아닐리노기를 도입하고, (2) 페놀의 Williamson형 SN2 O-알킬화로 게피티닙의 에터 결합을 형성하는 두 단계다.

경로 탐색 도구와 조건 예측 도구는 역할에 따라 구분했다. AiZynthFinder와 SynthEx는 출발물질로 거슬러 올라가는 경로 후보를 탐색하고, ASKCOS와 Parrot은 각 반응의 시약·용매·조건 후보를 제시한다.

## 분석 흐름

1. **표적 구조와 반응 정의** — `data/input.json`과 `experiment/route_reactions.json`에 게피티닙 구조 및 두 전방 반응을 정리했다.
2. **역합성 경로 탐색** — AiZynthFinder와 SynthEx의 경로 제안을 단계 수, 전구체 가용성, 반응 종류와 목표 연결 관계 기준으로 살펴봤다. AiZynthFinder는 181개 경로를 생성했고, 이 중 7개가 solved로 분류되었으며 최고 경로 점수는 0.9940398539였다. 선택 경로는 2단계이며 전구체 3개가 ZINC stock에서 확인되었다.
3. **반응별 조건 비교** — ASKCOS와 Parrot의 출력은 각 도구 내부 순위와 점수 정의를 유지해 비교했다. 1단계는 두 도구 모두 2-propanol을 상위 용매로 제안하지만 온도는 일치된 합의값으로 다루지 않았다. 2단계는 DMF/K₂CO₃ 조합을 Parrot 상위 제안, ASKCOS 제안, 게피티닙 특허 공정과 함께 검토했다.
4. **수율 모델 적용성 평가** — Yield-BERT와 DRFP+RF 원시 출력은 진단 자료로 보존했다. 두 반응 모두 모델의 Buchwald–Hartwig 학습 반응 영역과 다르므로, SNAr 및 Williamson SN2 반응의 수율 추정값으로 보고하지 않았다.
5. **문헌 수율과 계산 결과 구분** — 특허의 실험 수율, 모델 출력, 계산 화학 결과를 서로 다른 근거 유형으로 정리했다. 특허 수치를 프로젝트의 실험 수율이나 단계별 모델 예측값과 혼합하지 않았다.
6. **보조 물성·구조 분석** — EPI Suite MPBPWIN으로 7개 구조의 녹는점·끓는점 관련 추정값을 비교해 반응 온도에서의 상 상태와 취급 맥락을 검토했다. MOPAC PM6는 반응 중심 Mulliken 전하, pKa 관련 계산 자료, O/N 알킬화 대안 구조의 열형성 차이를 비교했다. Discovery Studio Visualizer의 CPK 구조 그림과 최적화 구조 기반 거리 지표는 입체 배치 및 접근 방향을 살펴보는 보조 자료로 사용했다.
7. **결과 시각화 및 검증** — 역합성 트리, 선택 경로, 반응별 구조, 분석 파이프라인과 보조 계산 그림을 생성하고 원시 출력·파싱 결과·검증 요약을 함께 보존했다.

## 핵심 결과와 문헌 근거

| Metric | Result | Note |
|---|---:|---|
| AiZynthFinder 탐색 | 181개 경로, solved 7개 | 최고 경로 점수 0.9940398539 |
| 선택 경로 | 2단계, 전구체 3개 | 모두 탐색 설정에서 ZINC stock으로 확인 |
| Step 1 문헌 선례 | CN105085417A, 96% | C6-acetate 보호 유사체의 isopropanol 반응 수율 |
| Step 2 문헌 선례 | WO2015188318A1 Example 5, 87% | 게피티닙 자체 O-알킬화 공정의 특허 보고 수율 |
| PM6 열형성 비교 | Gefitinib −88.940 kcal/mol | 모델링한 N1/N3 알킬화 zwitterion보다 각각 4.015/11.345 kcal/mol 낮음 |
| EPI Suite 입력 | 7개 구조 | MPBPWIN 추정치이며 고분자 퀴나졸린은 실험 데이터 매칭이 없음 |

CN105085417A의 96%는 보호된 아세테이트 유사체에 대한 결과다. WO2015188318A1 Example 5의 87%는 게피티닙 O-알킬화 공정 사례에 보고된 수율이다. 두 값은 기질 및 반응 단계가 다른 특허 근거로 구별해 제시했다.

## 시각화 및 저장소 구성

- `experiment/figures/fig1_retrosynthesis_tree.png`, `fig_synthex_route.png` — 역합성 트리와 경로 비교
- `experiment/figures/project_pipeline_overview.png`, `route_compound_structures.png` — 프로젝트 흐름과 주요 구조
- `experiment/extra/epi_suite/` — MP/BP 배치 입력·출력 및 비교표
- `experiment/extra/mopac/` — PM6 출력, 전하·pKa 요약, O/N 대안 비교
- `experiment/extra/discovery_studio/` — CPK 그림과 구조 기반 거리 분석
- `experiment/raw/`, `experiment/parsed/` — 도구 원시 출력과 파싱 결과
- `experiment/analysis/`, `experiment/`의 분석 CSV·스크립트 — 조건, 수율 적용성, 검증 자료
- `report/` — 생성 보고서와 빌드 스크립트
- `skill/` — 프로젝트 분석 가이드

## 해석과 재현

반응 조건은 모델 제안과 문헌을 바탕으로 선정한 검토 시작점이다. MPBPWIN의 물성은 group-contribution 추정치이며, PM6 결과는 선택한 분자 구조와 계산 조건에서 얻은 분자 수준 비교다. Discovery Studio 그림과 구조 기반 거리는 반응 경로 또는 선택성을 직접 측정한 결과가 아니라 구조 검토 자료다. 분석 스크립트는 저장소 루트에서 실행하고, 원시 출력·모델 버전·설정 파일 및 `experiment/validation_summary.json`을 함께 확인한다.

## External tools

SynthEx and its code reference were used for implementation context. They are not included as Git submodules:

- [SynthEx](https://github.com/schwallergroup/synthex) — commit e4ff392 (e4ff392ef0e9bdd58799922444901d6e76e5e6fd)
- [SynthEx code reference](https://github.com/schwallergroup/synthex-code) — commit d74f54e (d74f54edefaf3195627170e4884c51eb5aaea1fe)

