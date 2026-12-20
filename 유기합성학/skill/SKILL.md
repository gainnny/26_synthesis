---
name: gefitinib-retrosynthesis-report
description: Gefitinib(게피티닙) AI 역합성 경로·조건·수율 진단 및 양자(MOPAC)·물성(EPI Suite)·입체(Discovery Studio) 산출물을 바탕으로 20페이지 이내 한국어 학술 보고서 DOCX(report/report.docx)를 생성한다.
---

# Gefitinib AI 역합성·조건·물성 통합 보고서 생성 지침

이 지침은 보고서 생성 스크립트를 작성·실행하기 위한 **내부 실행 규칙**이다.
**중요:** 지침 문장, 작업 안내문, 메모성 문구(`— 본문 기술`, `본문 참조`, `목표 5개`, `OK`), 그리고 **`자체 점검 결과` 섹션은 최종 DOCX 본문·표·캡션·각주 어디에도 절대 포함하지 않는다.** 자체 점검 결과는 실행 완료 후 터미널/채팅으로만 출력한다.

---

## 1. 결과물 및 실행 규칙

1. **스크립트 새로 작성 및 실행:** 기존 보고서 생성 스크립트나 이전 `report/report.docx`가 있으면 재사용하지 말고, 이 지침에 맞춰 처음부터 새로 작성해 직접 실행한다.
2. **출력 경로:** 최종 파일은 **`report/report.docx` 1부만** 저장한다. 스크립트·로그·임시 파일은 `report/`에 두지 않는다.
3. **글꼴 및 분량:** 한국어 본문(`맑은 고딕`, **11 pt 고정**, 필요한 전문 용어·약어·단위 영문 병기), **최대 20페이지 이내**. 표·캡션만 `8.5–9 pt`로 구성한다.
4. **원본 보존:** `data/` 원본 입력, 기존 분석·계산·검증 스크립트, 완료된 계산 결과는 읽기 전용으로 유지한다.
5. **오류 보고:** `python-docx` 미설치나 실행 오류가 발생하면 성공으로 보고하지 않고 정확한 에러 메시지만 보고한다.
6. **중단 없는 완결 실행:** 실행 중 경미한 해석 차이가 생겨도 사용자에게 되묻지 말고, 이 지침을 우선해 최종 `report/report.docx` 생성까지 완료한다.
7. **실행 환경 권장 설정:** 이 스킬은 `solar-pro-4` 모델, **`reasoning_effort: high`** 설정을 기준으로 작성한다. (단, 이 LLM 모델명과 추론 레벨 설정은 최종 `report/report.docx` 본문·표·각주에 적지 않는다.)

---

## 2. 레이아웃 · 표 · 이미지 배치 규칙

1. **1페이지 구성:** 첫 페이지에 `Executive Summary` 표(`9 pt`, **4행 각 1–2줄 / 60–80자 이내**, 셀 상하 여백 축소)와 `project_pipeline_overview.png`(가로폭 `90–95%`, 원본 비율 유지, 최대 높이 `3.3 inch`)를 함께 배치하고, 직후에만 페이지 나눔을 1회 넣는다.
2. **자연스러운 흐름:** 이후 섹션 제목이나 본문에는 강제 페이지 나눔(`page_break_before=True`)을 넣지 않는다.
3. **표 설계 (데이터 표 총 5개 고정, 중복 표·중복 제목 금지):**
   - 표 글자 크기는 `8.5–9 pt`로 통일하고, 셀 내용은 명사형·핵심 키워드(최대 2줄)로 간결하게 작성한다.
   - **표 제목(캡션)은 표 아래 1회만 작성**한다(표 위와 아래에 중복 작성하지 않는다).
   - **빈 칸(`—`)이 연속으로 생기는 행은 표에 넣지 말고 표 아래 짧은 1줄 문장으로 뺀다.** (`표 1` 특허 선례, `표 2` 전체 경로 미계산 포함)
   - 모든 표에 `cantSplit`(행 분리 금지)과 `tblHeader`(머리글 반복)를 적용한다.
   - 생성 후 모든 표의 행별 열 개수가 헤더와 일치하는지 `assert`로 검증한다.
4. **이미지 배치 (자르기·클리핑 절대 금지):**
   - **PIL 등으로 이미지를 자르거나(crop) 셀 밖으로 클리핑하지 않는다.** `python-docx` 삽입 시 `width`와 `height`를 동시에 강제 지정하지 말고, **원본 픽셀 비율(aspect ratio)을 100% 유지한 채 `width` 또는 `height` 중 하나만 지정**한다.
   - **가로로 긴 경로·도식 이미지 4장은 `1×2` 배치를 금지**하고 반드시 **단독 1열(본문 가로폭 `95–100%`, 원본 비율 유지)**로 배치한다:
     - `fig1_retrosynthesis_tree.png`
     - `fig_synthex_route.png`
     - `reaction_step1_snar.png`
     - `reaction_step2_williamson.png`
   - **단독 일반 이미지:** `route_compound_structures.png`, `gefitinib_route_mechanism.png`도 단독 1열(본문 폭 `90–95%`, 원본 비율 유지)로 배치한다.
   - **`1×2` 나란히 배치는 정사각형에 가까운 3D 그림 3쌍에만 허용**한다:
     - `fig_cpk_gefitinib.png` + `fig_ds_cpk_gefitinib.png`
     - `fig_ds_cpk_step1.png` + `fig_ds_cpk_step2.png`
     - `fig_ds_dist_step1.png` + `fig_ds_dist_step2.png`
   - 테두리 없는 `1×2` 이미지 배치용 표는 데이터 표 개수(`5개`) 산정에서 제외한다.
   - 그림 문단에 `keep_with_next=True`를 적용해 캡션과 분리되지 않게 한다.

---

## 3. 문체 · 면책 문구 절제 · 용어 · 단위 원칙

1. **문체:** 모든 본문 문장은 해라체(`~했다.`, `~이었다.`, `~이다.`)로 통일한다. 한 문장은 2줄(약 80자 내외) 이내로 간결하게 쓰고, 능동형 서술을 우선한다.
2. **과다 면책 문구 절대 금지 (완성도·설득력 확보):**
   - 보고서 곳곳에 `~이 아니다`, `~을 대체하지 않는다`, `~의 증거가 아니다`, `~을 입증하지 않는다`, `~로 해석하지 않는다` 같은 방어·면책 문구를 반복하지 않는다.
   - **원칙:** 분석의 전제나 적용 범위(예: 기체상 단일 conformer, 학습 도메인 불일치, 비동일 기질 특허 수율)는 **해당 절에서 가장 자연스러운 위치에 사실적으로 1회만** 명시하고, 그림 캡션·불릿·다른 문단에서 똑같은 면책 문구를 되풀이하지 않는다.
   - **긍정·근거 중심 서술:** 도구가 "할 수 없는 것"만 강조하기보다, **각 도구가 제공한 핵심 단서와 이를 다음 단계 의사결정에 어떻게 연결했는지**를 설득력 있게 서술한다.
3. **어휘:** 강조 부사(`매우`, `상당히`, `획기적으로`, `압도적으로`)와 과장 표현(`최적의`, `가장 유망한`, `완벽한`)을 쓰지 않는다. 수치와 관찰 결과를 바탕으로 `예측치 기준`, `진단 출력`, `관찰되었다`, `시사한다`, `부합한다`로 담백하고 전문적으로 기술한다.
4. **영문 병기:** 처음 등장할 때만 `방향족 친핵성 치환(SNAr)`, `페녹사이드(phenoxide)`처럼 병기하고, 이후에는 한국어 또는 약어(`SNAr`, `SN2`, `DMF`, `TBAI`, `MP`, `BP`, `HOMO`, `LUMO`, `CPK`, `페녹사이드`) 하나로 통일한다.
5. **출처 표기 (내부 경로 금지):** 본문·표·캡션에는 로컬 절대경로(`C:\Users\user\...`), 프로젝트 디렉터리명(`experiment/raw`, `experiment/extra`, `experiment/parsed`, `experiment/tools`, `chemistry-ml`, `Desktop/20251272_synthesis`), 검증·구현 파일명(`validation_summary.json`, `model_versions.json`, `attempt_log.md`, `failures.md`, `validate_completion.py`, 원시 JSON/CSV, `.out`, `.arc`, `.aux`, `.mop`, `.sdf`, `integrity manifest`), 브라우저 프로필(`chrome-profile-*`, `Cookies`, `Login Data`, `History`), SHA-256 전체값·컨테이너 ID·내부 checkpoint 경로를 **절대 쓰지 않는다.** 본문에는 도구명·버전·설정·공식 URL과 핵심 결과만 기재한다.
6. **화학 용어·오타 방지 및 단위 표기 엄수:**
   - **오타·중복 표기 금지:** `carbonate`(오타 `carbonte` 금지), `페녹사이드`(혼용 오타 `phenol레이트`, 중복 `페녹사이드 phenoxide` 금지), `gemini-3.5-flash`(오타 `germi-3.5-flash` 금지), `Williamson 에터 합성(SN2)`(중복 `Williamson ether 합성/Williamson SN2` 금지).
   - **산염기(pKa) 방향 엄수:** phenolic O–H(`7.163`) < `HCO₃⁻`(`9.406`, `K₂CO₃`의 짝산)이므로 **짝산의 pKa가 더 큰 탄산염(`CO₃²⁻`)이 페녹사이드보다 더 강한 염기**이다. 따라서 이상화된 기준에서는 `K₂CO₃`가 페놀을 탈양성자화해 페녹사이드를 형성하는 방향임을 정확히 서술한다.
   - **반응 해석 구분:** Step 1 `SNAr(방향족 친핵성 치환)` C4–N 결합 형성, Step 2 `Williamson 에터 합성(SN2)` O–C 결합 형성을 일관되게 쓴다. AI 모델의 전구체 제안과 연구자의 메커니즘 해석을 구분한다.
   - **수율 표현 구분 (중복 괄호 금지):** 실험/특허 선례 수율과 모델 원시 출력을 구분한다. 수율 모델 수치는 `%`만 단독 표기하지 말고 **1회만 `진단 원시 출력(비적용)`** 또는 `진단 원시 출력(수율 추정치로 비적용)`이라고 병기한다. 이중 중첩(`진단 원시 출력(진단 원시 출력(...))`) 금지. 오차 단위는 `percentage points (pp)`.
   - **특허 선례 구분 엄수:** `CN105085417A(96%)`는 보호된 acetate 유사체(비동일 기질)이며, `WO2015188318A1 Example 5(87%)`는 게피티닙 자체 합성 특허 선례(본 연구 직접 실험값 아님)로 구분해 `Executive Summary`·본문·`표 5`에서 모두 일관되게 표기한다.
   - **온도·시약 표기:** 온도는 `°C` 또는 `K`를 명시하고, ASKCOS 원시 `K`를 `°C`로 환산한 값임을 밝힌다. 시약 표기는 `K₂CO₃`, `TBAI`, `DMF`, `2-propanol`(또는 `isopropanol`).
   - **에너지·전하·거리 단위:** orbital 값은 `eV`, 열형성은 `kcal mol⁻¹`, 전하는 `e`, 거리는 `Å`를 붙인다. **orbital `ΔE`를 활성화 에너지나 반응 장벽으로 부르지 않는다.**
   - **비교 금지:** `Parrot` beam score와 `ASKCOS` probability product score는 척도가 달라 직접 비교하지 않는다.

---

## 4. 실제 폴더 산출물 교차 검증 및 핵심 기준

보고서의 수치는 `experiment/validation_summary.json`과 저장된 실행 기록(`experiment/model_versions.json`, `experiment/raw/aizynth_summary.json`, MOPAC integrity manifest)을 대조해 작성한다. 체크포인트가 없는 `ASKCOS`/`Parrot`의 공식 릴리스 버전 번호를 임의로 추정·보충하지 않는다(확인된 로컬 커밋·설정만 그대로 기재).

1. **역합성 경로 (`AiZynthFinder 4.4.1`, `SynthEx`):**
   - `AiZynthFinder 4.4.1`: USPTO expansion/filter, 로컬 ZINC stock, MCTS 100회. 총 생성 경로 **181개**, solved **7개**, 선택 경로 **2단계**, 전구체 **3개** 전부 로컬 ZINC stock 표시, 최고 점수 **`0.9940398539`**.
   - Step 1: `4-chloro-7-methoxyquinazolin-6-ol`(C4–Cl 친전자체) + `3-chloro-4-fluoroaniline`(친핵체) → `SNAr`, 새 C4–N 결합 형성.
   - Step 2: `anilino-quinazolinol` 유래 `페녹사이드` + `4-(3-chloropropyl)morpholine`(1차 chloride) → `Williamson 에터 합성(SN2)`, 새 O–C ether 결합 형성.
   - `SynthEx`: 성공 실행은 `synthex-code`의 `gemini-3.5-flash`(Docker/Snakemake). 별도 체크아웃(`0.1.0`)에서 `gemini-3.1-pro-preview`(429 quota)·`gemini-3.7-flash`(503 과부하) 실패 이력이 있으며, 그림(`fig_synthex_route.png`)의 전구체 stock 상태는 미확인이다.

2. **반응 조건 예측 (`ASKCOS context_recommender v2`, `Parrot`):**
   - `ASKCOS` (`/api/v2/condition/FP`, 반응당 3개):
     - Step 1 rank 1: `isopropanol`, 예측 온도 **`323.7548 K` (`50.6048 °C`)**, 점수 **`0.3847833`**
     - Step 2 rank 1: `DMF/K₂CO₃/TBAI`, 예측 온도 **`360.2427 K` (`87.0927 °C`)**, 점수 **`0.0844329`**
     - Step 2 rank 3: `DMF/K₂CO₃` 단독, 예측 온도 **`357.9816 K` (`84.8316 °C`)**, 점수 **`0.0162499`**
   - `Parrot` (`Parrot_train_in_USPTO_Condition_enhance`, `use_temperature: false`):
     - Step 1 rank 1: **`isopropanol`**, score **`−0.4903`** (온도 미예측)
     - Step 2 rank 1: **`DMF/K₂CO₃`**, score **`−0.6723`** (온도 미예측)
   - 채택 screening 조건: Step 1 `isopropanol`, Step 2 `DMF/K₂CO₃`.
   - 특허 선례 수율: 보호된 acetate 유사체 **`96%`**(`CN105085417A`, 비동일 기질), `Gefitinib` **`87%`**(`WO2015188318A1 Example 5`, 게피티닙 자체 합성 특허 예; 본 연구 직접 실험값 아님).

3. **수율 예측 모델 (`Yield-BERT`, `DRFP + RF`) — 전원 비적용(`applicable_as_yield=false`):**
   - `Yield-BERT` (`FullCV_01`): Step 1 **`13.0919%`**, Step 2 **`10.7756%`** (진단 원시 출력). 참고용 BH holdout(`n=1,188`): MAE **`4.2272 pp`**, RMSE **`6.2542 pp`**, R² **`0.9485`**.
   - `DRFP + Random Forest` (`2048-bit`, radius 3, 1,000 trees): Step 1 **`34.0278%`**, Step 2 **`27.5342%`** (진단 원시 출력). 참고용 AZ ELN BH 10-fold 평균 MAE **`20.7781 pp`**(SD `0.6563`), 평균 R² **`0.2338`**(SD `0.0374`). fold 평균 tree 출력 표준편차는 각각 `28.6091 pp`, `29.6305 pp`.

4. **물리적 상태 분석 (`EPI Suite 4.11 / MPBPWIN v1.43`, 7개 구조 batch):**
   - `carbonate`/`TBAI`는 batch 미포함. 고분자량 quinazoline 계열은 실험 DB 일치값이 없어 추정치와 외부 기록 비교값을 분리 표기한다.
   - `4-chloro-7-methoxyquinazolin-6-ol`: MP `132.27 °C`, BP `345.46 °C` (실험 비교값 없음)
   - `3-chloro-4-fluoroaniline`: MP `29.67 °C`, BP `211.61 °C` (기록 비교값: MP `45.5 °C`, BP `227.5 °C`)
   - `anilino-quinazolinol intermediate`: MP `188.60 °C`, BP `448.63 °C` (실험 비교값 없음)
   - `4-(3-chloropropyl)morpholine`: MP `25.89 °C`, BP `222.13 °C` (실험 비교값 없음)
   - `Gefitinib`: MP `233.10 °C`, BP `543.89 °C` (실험 비교값 없음)
   - `isopropanol`: MP `−89.16 °C`, BP `66.97 °C` (기록 비교값: MP `−89.5 °C`, BP `82.3 °C`)
   - `DMF`: MP `−31.98 °C`, BP `117.42 °C` (기록 비교값: MP `−60.4 °C`, BP `153.0 °C`)

5. **양자·기하·입체 분석 (`MOPAC 23.2.5 PM6`, `Discovery Studio Visualizer 2025`):**
   - **Frontier orbital (분리 분자 descriptor):**
     - Step 1: `aniline` HOMO **`−8.833 eV`**, `quinazoline` LUMO **`−1.327 eV`**, `ΔE` **`7.506 eV`**
     - Step 2: `phenoxide` HOMO **`−4.337 eV`**, `alkyl chloride` LUMO **`+0.971 eV`**, `ΔE` **`5.308 eV`**
   - **PM6 pKa 추정:** phenolic O–H **`7.163`**, `HCO₃⁻` **`9.406`**, `ΔpKa` **`2.243`**, 이상화 진단 `K` ≈ **`174.985`** (DMF 정량 평형상수가 아닌 이상화 지표)
   - **O vs N 알킬화 비교 (단일 conformer gas-phase PM6):**
     - Mulliken charge: phenoxide O **`−0.689547 e`**, quinazoline N1 **`−0.367476 e`**, N3 **`−0.461311 e`**
     - 열형성(`kcal mol⁻¹`): `Gefitinib` O-alkyl **`−88.94027`**, N1-alkyl zwitterion **`−84.92532`**(`+4.01495`), N3-alkyl zwitterion **`−77.59479`**(`+11.34548`)
   - **Discovery Studio / PM6 geometry probe (단일 기하 descriptor):**
     - Step 1 반응 중심 주변 heavy atom **6개**, `2.00 Å` 가상 probe 최소 scaffold 거리 **`0.772 Å`**
     - Step 2 반응 중심 주변 heavy atom **5개**, `2.00 Å` 가상 probe 최소 scaffold 거리 **`3.243 Å`**

---

## 5. 핵심 서사 및 의사결정 논리

각 절은 단순 결과 나열 대신 **질문 → 근거 → 의사결정** 흐름으로 작성한다.

1. **표적 물질 선정 (`Gefitinib`):** EGFR-TKI 임상 승인 약물로서 `4-chloroquinazoline` + `aniline`(`SNAr`)와 `phenoxide` + `alkyl chloride`(`Williamson SN2`)의 교과서적 2단계 골격을 지녀, 경로·조건·수율·양자·입체 분석을 하나의 유기적 서사로 연결하기에 적합하다.
2. **역합성 경로 선택과 교차 검증:** `AiZynthFinder`의 181개 경로 중 2단계·최고 점수(`0.9940398539`)·전구체 3개 로컬 `ZINC stock` 표시 경로를 채택하고, `SynthEx` 실행 결과와 교차 비교해 경로의 일관성을 확인했다.
3. **조건 합의와 모델 적용 범위 판정:** `ASKCOS`와 `Parrot`이 공통으로 지목한 Step 1 `isopropanol`, Step 2 `DMF/K₂CO₃`를 screening 조건으로 확정했다. 반면 학습 도메인이 `Buchwald–Hartwig`인 `Yield-BERT`·`DRFP+RF`는 적용 불가(`applicable_as_yield=false`)로 정직하게 판정해 무리한 수율 추정치를 배제했다.
4. **보조 계산의 유기적 통합:** `EPI Suite`(액상 온도 구간), `MOPAC PM6`(오비탈·`pKa`·O/N 상대 열형성·전하), `Discovery Studio`(반응 중심 3D 접근성)를 조합해 각 단계의 메커니즘 해석을 입체적으로 뒷받침했다.
5. **실패와 시행착오의 가치화:** `8절(표 4)`에서는 자산 누락, LLM 호출 제한(429/503), 모델 도메인 불일치, 실험 DB 결측을 **단순 한계 나열이 아니라 다양한 도구와 대안을 직접 검증하고 해결한 엔지니어링·연구 과정의 근거**로 제시한다.

---

## 6. 보고서 고정 순서 및 표 구성 (데이터 표 총 5개)

보고서는 아래 **정확히 9개 구성**만 순서대로 작성한다. **`통합 해석 및 한계`**, **`핵심 한계`**, **`자체 점검 결과`** 섹션은 절대 작성하지 않는다.

1. **[1페이지] `Executive Summary` 표** (**4행, 각 행 60–80자 이내 핵심 요약**)
   - `표적 물질·선정 이유` / `합성 경로·조건 핵심` / `수율 모델·보조 분석` / `핵심 결론·적용 범위`
   - `핵심 결론·적용 범위` 행에서는 **`CN105085417A(96%)`는 아세테이트 유사체, `WO2015188318A1(87%)`은 게피티닙 자체 합성 특허 예(본 연구 직접 실험값 아님)**로 정확히 구분한다.
   - 직후 `project_pipeline_overview.png` 배치 → **페이지 나눔 1회**
2. **연구 질문 및 표적 물질(`Gefitinib`) 선정 근거** + `route_compound_structures.png` (단독 1열; 캡션은 **실제 이미지 배치 순서**대로 기재)
3. **AI 역합성 경로 예측 및 단계별 메커니즘 해석** + `fig1_retrosynthesis_tree.png` (단독 1열) + `fig_synthex_route.png` (단독 1열) + `gefitinib_route_mechanism.png` (단독 1열) + `reaction_step1_snar.png` (단독 1열) + `reaction_step2_williamson.png` (단독 1열)
4. **합성 조건 예측 및 특허 선례 비교** + **`표 1. 단계별 합성 조건 예측 요약`** (Step 1 `ASKCOS rank 1`, `Parrot rank 1`, Step 2 `ASKCOS rank 1`, `ASKCOS rank 3`, `Parrot rank 1` 포함; `—` 연속 행 금지) + 표 아래 짧은 2줄 설명으로 특허 선례(`CN105085417A` 보호된 acetate 유사체 96%, `WO2015188318A1 Example 5` Gefitinib 87%) 기재
5. **수율 예측 모델 결과 및 적용 가능성 판정** + **`표 2. 수율 모델 진단 원시 출력 및 도메인 판정`** (`Yield-BERT`·`DRFP+RF`, Step 1/2만 포함; `—`가 연속으로 들어간 전체 경로 행 금지) + 표 아래 1줄 설명(`두 반응 모두 학습 도메인 밖이므로 전체 경로 수율은 계산하지 않았다.`)
6. **EPI Suite 물리적 상태 분석** + **`표 3. EPI Suite MPBPWIN v1.43 예측값 및 비교값`** (7개 구조 전체, 추정값과 기록 비교값 컬럼 분리)
7. **MOPAC 양자 계산 및 Discovery Studio 3차원 구조 분석** — 본문은 **핵심 화학적 해석 위주 2–3문장**으로 작성한다(특히 `K₂CO₃` 짝산 `HCO₃⁻`의 `pKa`가 더 커 탄산염이 페놀을 탈양성자화하는 방향임과, O-알킬화 열역학적 안정성 경향을 간결히 연결). **수치를 본문과 불릿에 중복 기재하지 않고 아래 요약 불릿에 단 1회만 빠짐없이 정리**한다. + `fig_cpk_gefitinib.png`·`fig_ds_cpk_gefitinib.png` (`1×2` 배치) + `fig_ds_cpk_step1.png`·`fig_ds_cpk_step2.png` (`1×2` 배치) + `fig_ds_dist_step1.png`·`fig_ds_dist_step2.png` (`1×2` 배치)
8. **시행착오 및 문제 해결 과정 (다각적 시도 기록)** + **`표 4. 구현 예외·예측 실패 및 대응 정리`** (4열: `사례 / 문제·현상 / 원인 / 대응·의의`, ① `ASKCOS` 자산 누락 및 복구 — **제목과 내용의 누락 stage 번호를 정확히 일치시킬 것(예: `stage0·1·2·3` 통일)**, ② `SynthEx` Gemini `3.1 Pro`(429)·`3.7 Flash`(503) 실패 및 `3.5 Flash` 성공 분리, ③ `Yield` 모델 `BH` 도메인 불일치 검증 및 배제, ④ 고분자 quinazoline `EPI` 실험값 부재 보완·PM6 보조 계산 도입)
9. **재현성 정보 및 출처** + **`표 5. 사용 모델·도구·DB 공식 저장소 및 버전`** (5열: `역할 / 이름 / 공식 URL / 버전·설정 / 비고`). 안내 문구는 *"ASKCOS·Parrot은 로컬 체크포인트 기반이므로 별도 버전 추정 없이 확인된 로컬 커밋·설정만 기재했다."*로 작성해 `표 5`의 `local source commit` 기재 사실과 모순되지 않게 한다.

### 표 5 필수 포함 항목 및 공식 URL
- **합성 경로:**
  - `AiZynthFinder` (`4.4.1`, USPTO expansion/filter, MCTS 100회): `https://github.com/MolecularAI/aizynthfinder`
  - `SynthEx` (`gemini-3.5-flash` 성공 실행 / 별도 체크아웃 `0.1.0`): `https://github.com/schwallergroup/synthex/tree/submission`
- **합성 조건:**
  - `ASKCOS context_recommender v2` (`context-recommender:1.0-cpu`, `/api/v2/condition/FP`): `https://gitlab.com/mlpds_mit/askcosv2/context_recommender`
  - `Parrot` (`Parrot_train_in_USPTO_Condition_enhance`, `use_temperature: false`): `https://github.com/wangxr0526/Parrot`
- **산출율:**
  - `RXN-yields / Yield-BERT` (`FullCV_01`, `rxnfp 0.0.7`, `PyTorch 1.5.1+cpu`): `https://github.com/rxn4chemistry/rxn_yields`
  - `DRFP + Random Forest` (`2048-bit`, radius 3, 1,000 trees): `https://github.com/reymond-group/drfp`
- **보조 분석·화학정보:**
  - `MOPAC` (`23.2.5`, PM6/PRECISE, 일부 `GNORM=0.1`): `https://github.com/openmopac/mopac` *(주의: `https://www.pm6.com` 사용 금지)*
  - `EPI Suite / MPBPWIN` (`4.11` / `v1.43`, 7개 구조 batch): `https://www.epa.gov/tsca-screening-tools/epi-suitetm-estimation-program-interface`
  - `Discovery Studio Visualizer` (`2025`, CPK·거리 표시)
  - `RDKit` (`2026.03.6`; AiZynth 환경 별도 기록 `2023.09.6`): `https://www.rdkit.org`
  - `ZINC` (로컬 HDF5 stock, DB membership 표시): `https://zinc.docking.org/`
  - 특허 선례: `CN105085417A`, `WO2015188318A1`, `US 9,617,227 B2`

---

## 7. 그림 삽입 규칙 (고유 활성 그림 13장)

`fig1_aizynth_html.png`는 `fig1_retrosynthesis_tree.png`와 SHA-256이 동일한 중복 파일이므로 **삽입하지 않는다.** 아래 고유 활성 그림 **13장**을 모두 삽입하며, **자르기 없이 원본 비율을 유지**한다. 캡션은 그림 내용을 명확히 설명하는 1–2줄로 작성하고, 반복적인 면책 문구는 넣지 않는다.

1. `experiment/figures/project_pipeline_overview.png` — **단독 1열** (1페이지, 가로폭 `90–95%`, 최대 높이 `3.3 inch`)
2. `experiment/figures/route_compound_structures.png` — **단독 1열** (캡션 순서: **1행 좌: Gefitinib(표적 물질), 1행 우: 4-chloro-7-methoxyquinazolin-6-ol, 2행 좌: 3-chloro-4-fluoroaniline, 2행 우: Step 1 intermediate(phenol), 3행 좌: 4-(3-chloropropyl)morpholine**)
3. `experiment/figures/fig1_retrosynthesis_tree.png` — **단독 1열, 가로폭 `95–100%`** (AiZynthFinder 4.4.1 역합성 트리, USPTO/ZINC stock)
4. `experiment/figures/fig_synthex_route.png` — **단독 1열, 가로폭 `95–100%`** (SynthEx `gemini-3.5-flash`, Docker/Snakemake 역합성 경로 트리, 전구체 stock 상태 미확인)
5. `experiment/figures/gefitinib_route_mechanism.png` — **단독 1열** (2단계 경로 및 결합 생성·이탈 개요)
6. `experiment/figures/reaction_step1_snar.png` — **단독 1열, 가로폭 `95–100%`** (Step 1 SNAr 도식: C4–Cl + aniline → 새 C4–N 결합)
7. `experiment/figures/reaction_step2_williamson.png` — **단독 1열, 가로폭 `95–100%`** (Step 2 Williamson 에터 합성(SN2) 도식: 페녹사이드 + C–Cl → 새 O–C 결합)
8. `experiment/figures/fig_cpk_gefitinib.png` — **`1×2` 좌** (Gefitinib 3D ball-and-stick 렌더링)
9. `experiment/extra/discovery_studio/figures/fig_ds_cpk_gefitinib.png` — **`1×2` 우** (Discovery Studio 스타일 Gefitinib CPK 렌더링)
10. `experiment/extra/discovery_studio/figures/fig_ds_cpk_step1.png` — **`1×2` 좌** (Step 1 quinazoline electrophile CPK, 반응 중심 C9 표시)
11. `experiment/extra/discovery_studio/figures/fig_ds_cpk_step2.png` — **`1×2` 우** (Step 2 페녹사이드 CPK, O22 표시)
12. `experiment/extra/discovery_studio/figures/fig_ds_dist_step1.png` — **`1×2` 좌** (Step 1 원자 간 거리 표시: 1.729, 1.398 Å)
13. `experiment/extra/discovery_studio/figures/fig_ds_dist_step2.png` — **`1×2` 우** (Step 2 페녹사이드 주변 거리 표시: 2.595, 2.904, 1.243 Å)

---

## 8. 완료 전 자동 점검 (채팅으로만 보고, DOCX에 기록 금지)

스크립트 실행 후 생성된 `report/report.docx`를 파이썬으로 다시 열어 아래 항목을 **전수 점검**하고, PDF로 변환해 실제 레이아웃과 이미지 잘림 여부까지 확인한 뒤 결과는 **채팅으로만 간결하게 보고**한다.

1. `report/report.docx` 생성 및 `report/` 내 단일 파일 유지 여부, PDF 변환 시 **`20페이지 이하`** 확인
2. 본문 `11 pt` 고정 여부 및 데이터 표 `5개`(표 1~5, 이미지 배치용 `1×2` 표 제외), 표 1·표 2에 `—` 연속 행 없음 확인
3. **금지 문자열·오류·내부 경로 전수 검사 (`0건` 필수):**
   - 경로/파일명/민감정보: `C:\Users`, `Desktop/20251272_synthesis`, `experiment/raw`, `experiment/extra`, `experiment/parsed`, `experiment/tools`, `chemistry-ml`, `validation_summary.json`, `model_versions.json`, `attempt_log.md`, `failures.md`, `validate_completion.py`, `.out`, `.arc`, `.aux`, `.mop`, `.sdf`, `chrome-profile-`
   - 오타/화학적 오류/잘못된 URL/중복 문구: `carbonte`, `phenol레이트`, `페녹사이드 phenoxide`, `germi-3.5-flash`, `Williamson ether 합성/Williamson SN2`, `schwallergroup/synthex-code`, `pm6.com`, `진단 원시 출력(진단 원시 출력`, `페녹사이드가 탄산염보다`, `필요하다.퀴나졸린`, `특허 선례 수율(96%, 87%)은 직접 동일 기질 실험값이 아니다`
   - 내부 지침/메모성 문구: `자체 점검 결과`, `본문 기술`, `통합 해석 및 한계`, `핵심 한계`, `목표 5개`
4. **정합성·과다 면책 문구 점검:**
   - `그림 1` 캡션 순서가 실제 1행 좌·우 / 2행 좌·우 / 3행 좌 배치와 일치하는지 확인
   - `표 4` ①번 행 제목과 본문의 `stage` 번호가 일치하는지 확인
   - `9절` 안내 문구가 `표 5`의 ASKCOS `local source commit` 기재와 모순되지 않는지 확인
   - 캡션과 본문 전체에서 `증거가 아니다`, `대체하지 않는다`, `입증하지 않는다` 등의 방어 문구가 반복되지 않고 간결한 사실 서술로 정리되었는지 확인
5. **공지 필수 GitHub URL 및 정정 URL 포함 여부:** `aizynthfinder`, `synthex/tree/submission`, `askcosv2/context_recommender`, `Parrot`, `rxn_yields`, `drfp`, `openmopac/mopac`
6. **그림 13장 전체 삽입 및 잘림 없음 확인:** `fig1_aizynth_html.png` 중복 제외, 가로 도식 4장 단독 1열 배치 및 비율 유지(잘림·클리핑 0건), 1페이지(`Executive Summary` + 전체 흐름도) 배치 확인
7. 전체 문단·표 셀 맞춤법, 조사, 중복 문장 최종 검토