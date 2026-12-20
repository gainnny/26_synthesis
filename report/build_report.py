#!/usr/bin/env python3
"""
Gefitinib AI 역합성·조건·물성 통합 보고서 생성 (skill.md v4)
산출물: report/report.docx
동반 파일: build_report.py (사용자가 첨부 요청)

v4 변경사항 반영:
- 섹션 6 캡션: "단일 기하 descriptor, 반응 속도·장벽·실험 선택성의 증거가 아님." (한 번만)
- 섹션 7 본문: "수치는 앞 섹션에서 기재했으므로 여기서는 요약만 남긴다" 삭제
- 표 7 열: 사례 / 문제·현상 / 원인 / 대응·의의 (4열, 표가 자체완결)
- 그 외 레이아웃·표·이미지·문체·용어·출처 규칙은 v3와 실질적으로 동일
"""

import os
from docx import Document
from docx.shared import Pt, Inches, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_ALIGN_VERTICAL
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
from PIL import Image as PILImage

BASE = "/home/user/project/26_synthesis"
FIGS = BASE + "/experiment/figures"
DS_FIGS = BASE + "/experiment/extra/discovery_studio/figures"
OUT_DIR = BASE + "/report"
os.makedirs(OUT_DIR, exist_ok=True)
OUT = OUT_DIR + "/report.docx"

def fig(name): return os.path.join(FIGS, name)
def ds_fig(name): return os.path.join(DS_FIGS, name)

doc = Document()

# 기본 스타일: 맑은 고딕 11pt
st = doc.styles['Normal']
st.font.name = '맑은 고딕'; st.font.size = Pt(11)
rPr = st.element.get_or_add_rPr()
rFonts = OxmlElement('w:rFonts')
rFonts.set(qn('w:eastAsia'), '맑은 고딕')
rFonts.set(qn('w:ascii'), '맑은 고딕')
rFonts.set(qn('w:hAnsi'), '맑은 고딕')
rPr.insert(0, rFonts)

for s in doc.sections:
    s.top_margin = Inches(1.0); s.bottom_margin = Inches(1.0)
    s.left_margin = Inches(1.2); s.right_margin = Inches(1.2)

PAGE_W = doc.sections[0].page_width
LM = doc.sections[0].left_margin
RM = doc.sections[0].right_margin
BW = (PAGE_W - LM - RM) / 914400  # 본문 폭 inch

def sfont(run, size=11, bold=False, color=None):
    run.font.name = '맑은 고딕'
    run.font.size = Pt(size)
    run.bold = bold
    if color: run.font.color.rgb = RGBColor(*color)
    rPr = run._r.get_or_add_rPr()
    rf = OxmlElement('w:rFonts')
    for a in ('w:eastAsia','w:ascii','w:hAnsi'):
        rf.set(qn(a), '맑은 고딕')
    rPr.insert(0, rf)

def body(text, bold=False, align=WD_ALIGN_PARAGRAPH.LEFT, sb=0, sa=4, ill=None):
    p = doc.add_paragraph()
    p.alignment = align
    p.paragraph_format.space_before = Pt(sb)
    p.paragraph_format.space_after = Pt(sa)
    if ill: p.paragraph_format.first_line_indent = Inches(ill)
    run = p.add_run(text); sfont(run, 11, bold)
    return p

def h1(text):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(10)
    p.paragraph_format.space_after = Pt(5)
    run = p.add_run(text); sfont(run, 14, True)
    return p

def cap(text):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(2)
    p.paragraph_format.space_after = Pt(7)
    run = p.add_run(text); sfont(run, 9); run.italic = True
    return p

def img1(path, pct=None, tw=None, mh=None):
    """단독 1열 이미지. width만 지정(높이 미지정→원본 비율 100% 유지)."""
    with PILImage.open(path) as im:
        wpx, hpx = im.size
    aspect = wpx / hpx
    if pct is not None:
        target_w = BW * pct / 100
    elif tw is not None:
        target_w = tw
    else:
        target_w = BW * 0.95
    if mh is not None:
        max_h = mh
        target_h = target_w / aspect
        if target_h > max_h:
            target_w = max_h * aspect
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(4)
    p.paragraph_format.space_after = Pt(2)
    p.paragraph_format.keep_with_next = True
    run = p.add_run()
    run.add_picture(path, width=Inches(target_w))
    return p

def img2_1x2(p1, p2, cap_txt=None, max_h=3.0):
    """정사각형 3D 그림 3쌍 전용.""" 
    tbl = doc.add_table(rows=1, cols=2)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl.style = 'Table Grid'
    with PILImage.open(p1) as i1: w1,h1=i1.size
    with PILImage.open(p2) as i2: w2,h2=i2.size
    tbw = BW * 0.90
    cw = tbw / 2
    for i,(pa,wp,hp) in enumerate([(p1,w1,h1),(p2,w2,h2)]):
        cell = tbl.cell(0,i)
        cp = cell.paragraphs[0]
        cp.alignment = WD_ALIGN_PARAGRAPH.CENTER
        cp.paragraph_format.space_before = Pt(0)
        cp.paragraph_format.space_after = Pt(0)
        aspect = wp/hp
        lim_h = Inches(max_h)
        target_h = lim_h
        target_w = target_h * aspect
        if target_w > cw:
            target_w = cw
            target_h = target_w / aspect
        run = cp.add_run()
        run.add_picture(pa, width=Inches(target_w))
        # 테두리 제거
        tc = cell._tc
        tcPr = tc.find(qn('w:tcPr'))
        if tcPr is None:
            tcPr = OxmlElement('w:tcPr'); tc.insert(0, tcPr)
        tb = OxmlElement('w:tcBorders')
        for side in ('top','left','bottom','right'):
            b = OxmlElement(f'w:{side}'); b.set(qn('w:val'), 'nil'); tb.append(b)
        tcPr.append(tb)
    for row in tbl.rows:
        for c in row.cells:
            c.vertical_alignment = WD_ALIGN_VERTICAL.TOP
    if cap_txt: cap(cap_txt)
    return tbl

def cell_set(cell, text, size=9, bold=False, align=WD_ALIGN_PARAGRAPH.LEFT,
             shading=None, color=None, sb=2, sa=2):
    for p in list(cell.paragraphs):
        for r in list(p.runs): r.text = ''
    p = cell.paragraphs[0]
    p.alignment = align
    p.paragraph_format.space_before = Pt(sb)
    p.paragraph_format.space_after = Pt(sa)
    p.paragraph_format.line_spacing = Pt(11)
    run = p.add_run(str(text)); sfont(run, size, bold, color)
    cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
    if shading:
        tcPr = cell._tc.get_or_add_tcPr()
        shd = OxmlElement('w:shd')
        shd.set(qn('w:val'),'clear'); shd.set(qn('w:color'),'auto'); shd.set(qn('w:fill'),shading)
        tcPr.append(shd)

def hdr_row(tbl, headers, size=9, shading='D9E2F3'):
    row = tbl.rows[0]
    for i,h in enumerate(headers):
        cell_set(row.cells[i], h, size, True, WD_ALIGN_PARAGRAPH.CENTER, shading)

def tbl_opts(tbl):
    tblPr = tbl._tbl.find(qn('w:tblPr'))
    if tblPr is None:
        tblPr = OxmlElement('w:tblPr'); tbl._tbl.insert(0, tblPr)
    cs = OxmlElement('w:cantSplit'); cs.set(qn('w:val'),'1'); tblPr.append(cs)
    th = OxmlElement('w:tblHeader'); th.set(qn('w:val'),'1'); tblPr.append(th)

def pgbreak():
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(0)
    r = p.add_run()
    br = OxmlElement('w:br'); br.set(qn('w:type'),'page')
    r._r.append(br)

def bullet(text):
    p = doc.add_paragraph(style='List Bullet')
    p.paragraph_format.space_before = Pt(2)
    p.paragraph_format.space_after = Pt(2)
    run = p.add_run(text); sfont(run, 11)
    return p


# ═══════════════════════════════════════════════════════════════
# 1페이지: Executive Summary + 파이프라인
# ═══════════════════════════════════════════════════════════════
es = [
 ("표적 물질·선정 이유",
  "게피티닙은 EGFR-TKI 약물이다. SNAr·Williamson SN2 2단계 골격으로 AI 역합성·조건·수율·양자·입체 분석 연결에 적합"),
 ("합성 경로·조건 핵심",
  "AiZynthFinder 4.4.1(solved 7/181): 2단계 0.9940398539;Step1 iPrOH, Step2 DMF/K₂CO₃"),
 ("수율 모델·보조 분석",
  "Yield-BERT·DRFP+RF: BH 불일치 비적용. EPI MP/BP, MOPAC PM6 오비탈·pKa·ΔH·q, DS 3D·CPK"),
 ("핵심 결론·적용 범위",
  "CN105085417A(96%) 아세테이트 유사체, WO2015188318A1(87%) 게피티닙 예(비직접 실험값)")
]

tbl_es = doc.add_table(rows=1+len(es), cols=2)
tbl_es.alignment = WD_TABLE_ALIGNMENT.CENTER
tbl_es.style = 'Table Grid'
hdr_row(tbl_es, ["항목", "핵심 요약"], 9)
for i,(k,v) in enumerate(es):
    r = tbl_es.rows[i+1]
    cell_set(r.cells[0], k, 9, True, WD_ALIGN_PARAGRAPH.CENTER, 'F2F2F2')
    cell_set(r.cells[1], v, 9, None, WD_ALIGN_PARAGRAPH.LEFT)
tbl_opts(tbl_es)
for row in tbl_es.rows:
    row.cells[0].width = Inches(1.5)
    row.cells[1].width = Inches(4.8)
cap("표. Executive Summary – 게피티닙 AI 역합성·조건·물성 분석 요약")

# 파이프라인 이미지: 가로폭 90-95%, 최대 높이 3.3 inch
img1(fig("project_pipeline_overview.png"), pct=91, mh=3.3)

pgbreak()


# ═══════════════════════════════════════════════════════════════
# 섹션 1. 연구 질문 및 표적 물질 선정 (단독 1열)
# ═══════════════════════════════════════════════════════════════
h1("1. 연구 질문 및 표적 물질(Gefitinib) 선정 근거")

body("이 분석은 두 질문을 다룬다. 첫째, AI 역합성 도구(AiZynthFinder 4.4.1)가 게피티닙에 대해 생성·선택한 2단계 경로가 화학적으로 해석 가능한 메커니즘과 어떻게 연결되는가이다. 둘째, 조건 예측(ASKCOS v2, Parrot), 수율 예측(Yield-BERT, DRFP+RF), 물성·양자·입체 보조 계산(EPI Suite MPBPWIN, MOPAC PM6, Discovery Studio Visualizer 2025)이 각각 어떤 증거를 제공하며 그 한계는 무엇인가이다.")

body("표적 물질로 게피티닙(CAS 184475-35-2, SMILES COc1cc2ncnc(Nc3ccc(F)c(Cl)c3)c2cc1OCCCN1CCOCC1)을 선정했다. 게피티닙은 EGFR 티로신 키나제 저해제(EGFR-TKI)로 승인된 소분자 약물이며, 4-클로로퀴나졸린 친전자체와 아닐린 친핵체 사이의 방향족 친핵성 치환(SNAr, nucleophilic aromatic substitution)으로 C4–N 결합을 형성한 뒤, 페녹사이드(phenoxide)와 1차 할로겐화알킬 사이의 Williamson 에터 합성(SN2)으로 O–C 에터 결합을 형성하는 2단계 골격을 갖는다.")

body("이 구조는 역합성 경로 예측, 반응 조건 추천, 수율 모델 적용 가능성 판정, 그리고 프론티어 오비탈·pKa·열형성·전하·3차원 거리 분석을 하나의 유기적 서사로 연결할 수 있어, AI 화학 도구들의 출력과 한계를 한 보고서 안에서 비교할 수 있다.")

# route_compound_structures.png: 단독 1열, 본문 폭 90-95%
img1(fig("route_compound_structures.png"), pct=91)
cap("그림 1. 게피티닙 및 전구체 3종과 중간체·생성물 5종 구조식. 왼쪽부터 4-chloro-7-methoxyquinazolin-6-ol, 3-chloro-4-fluoroaniline, anilino-quinazolinol 중간체, 4-(3-chloropropyl)morpholine, 게피티닙 최종 구조.")


# ═══════════════════════════════════════════════════════════════
# 섹션 2. AI 역합성 경로 예측 및 단계별 메커니즘 해석 (가로 도식 5장 단독 1열)
# ═══════════════════════════════════════════════════════════════
h1("2. AI 역합성 경로 예측 및 단계별 메커니즘 해석")

body("AiZynthFinder 4.4.1(USPTO expansion/filter, 로컬 ZINC stock, MCTS 100회, USPTO expansion 640회)은 게피티닙 SMILES를 입력으로 총 181개 역합성 경로를 생성했고, 이 중 7개가 solved로 분류되었다. 선택된 경로는 rank 1위, 선택 경로 점수는 0.9940398539이었다. 선택 경로는 2단계, 전구체 3개로 구성되며 전구체 3개 모두 로컬 ZINC stock 표시였다.")

body("이 경로는 연구자가 구조 기반으로 메커니즘을 해석했다. Step 1은 4-chloro-7-methoxyquinazolin-6-ol의 C4–Cl 친전자체와 3-chloro-4-fluoroaniline의 아닐린 친핵체 사이에서 C4–N 새 결합이 형성되는 방향족 친핵성 치환(SNAr, addition–elimination)으로 해석했다. Step 2는 Step 1 생성물인 anilino-quinazolinol에서 유도된 페녹사이드와 4-(3-chloropropyl)morpholine(1차 chloride) 사이에서 O–C 새 에터 결합이 형성되는 Williamson 에터 합성(SN2)으로 해석했다. 이 해석은 연구자가 구조 기반으로 수행한 것이며, AiZynthFinder가 메커니즘 유형 라벨을 출력한 것은 아니다.")

# ── fig1_retrosynthesis_tree.png 단독 1열 95-100%
img1(fig("fig1_retrosynthesis_tree.png"), pct=97)
cap("그림 2. AiZynthFinder 4.4.1 역합성 트리(USPTO expansion/filter, 로컬 ZINC stock, MCTS 100회) — 전구체 3종 모두 ZINC stock 표시.")

# ── fig_synthex_route.png 단독 1열 95-100%
img1(fig("fig_synthex_route.png"), pct=97)
cap("그림 3. SynthEx(gemini-3.5-flash, Docker/Snakemake) 역합성 경로 트리 — 전구체 stock 상태는 미확인임.")

# ── gefitinib_route_mechanism.png 단독 1열 90-95%
img1(fig("gefitinib_route_mechanism.png"), pct=91)
cap("그림 4. 게피티닙 2단계 합성 경로 개요. Step 1 SNAr: C4–Cl 결합 이탈, 새 C4–N 결합 형성. Step 2 Williamson SN2: 페녹사이드 O와 1차 chloride 사이 새 O–C 에터 결합 형성, C–Cl 결합 이탈.")

# ── reaction_step1_snar.png 단독 1열 95-100%
img1(fig("reaction_step1_snar.png"), pct=97)
cap("그림 5. Step 1 SNAr 도식: 4-chloro-7-methoxyquinazolin-6-ol + 3-chloro-4-fluoroaniline → 4-anilino-7-methoxyquinazolin-6-ol, C4–Cl 이탈과 새 C4–N 결합 형성.")

# ── reaction_step2_williamson.png 단독 1열 95-100%
img1(fig("reaction_step2_williamson.png"), pct=97)
cap("그림 6. Step 2 Williamson SN2 도식: 페녹사이드 + 4-(3-chloropropyl)morpholine → 게피티닙, 새 O–C 에터 결합 형성 및 C–Cl 이탈.")


# ═══════════════════════════════════════════════════════════════
# 섹션 3. 합성 조건 예측 및 특허 선례 비교
# ═══════════════════════════════════════════════════════════════
h1("3. 합성 조건 예측 및 특허 선례 비교")

body("합성 조건 예측에는 ASKCOS v2(context_recommender, /api/v2/condition/FP, 반응당 3개)와 Parrot(Parrot_train_in_USPTO_Condition_enhance, use_temperature=false)을 사용했다. ASKCOS 점수는 시약 확률 곱(product of predicted reagent probabilities)으로 ASKCOS 내부 해석용이며, Parrot 점수는 beam-search ranking score로 두 척도 간 직접 비교는 하지 않는다.")

body("Step 1에서 ASKCOS rank 1은 isopropanol(2-propanol), 예측 온도 323.7548 K(50.6048 °C 환산), 점수 0.3847833이었다. Parrot rank 1도 isopropanol(score −0.4903, 온도 미예측)이었다. Step 2에서 ASKCOS rank 1은 DMF/K₂CO₃/TBAI, 예측 온도 360.2427 K(87.0927 °C), 점수 0.0844329였고, rank 3(DMF/K₂CO₃ 단독)은 357.9816 K(84.8316 °C), 점수 0.0162499였다. Parrot rank 1은 DMF/K₂CO₃(score −0.6723, 온도 미예측)였다. 이에 따라 screening 조건으로 Step 1은 isopropanol, Step 2는 DMF/K₂CO₃(첨가염 TBAI 없음)를 채택했다.")

# 표 1. 단계별 합성 조건 예측 요약 (특허 선례 행은 표에 넣지 않음, 표 아래 별도 문단)
tbl1 = doc.add_table(rows=1+4, cols=6)
tbl1.style = 'Table Grid'
tbl1.alignment = WD_TABLE_ALIGNMENT.CENTER
hdr_row(tbl1, ["단계", "모델·순위", "예측 조건", "예측 온도", "점수", "채택 여부"], 9)

t1 = [
 ("Step 1\nSNAr",
  "ASKCOS v2\nrank 1",
  "isopropanol",
  "323.7548 K\n(50.6048 °C)",
  "0.3847833",
  "채택"),
 ("Step 1\nSNAr",
  "Parrot\nrank 1",
  "isopropanol",
  "온도 미예측\n(use_temperature=false)",
  "−0.4903",
  "채택\n※ 두 점수 척도 달라 직접 비교하지 않음"),
 ("Step 2\nWilliamson SN2",
  "ASKCOS v2\nrank 1",
  "DMF + K₂CO₃\n+ TBAI",
  "360.2427 K\n(87.0927 °C)",
  "0.0844329",
  "TBAI는 제외\n(채택 조건: rank 3 단독 DMF/K₂CO₃)"),
 ("Step 2\nWilliamson SN2",
  "Parrot\nrank 1",
  "DMF + K₂CO₃",
  "온도 미예측\n(use_temperature=false)",
  "−0.6723",
  "채택"),
]
for i,rd in enumerate(t1):
    row = tbl1.rows[i+1]
    for j,val in enumerate(rd):
        align = WD_ALIGN_PARAGRAPH.CENTER if j in [0,1,3,4,5] else WD_ALIGN_PARAGRAPH.LEFT
        cell_set(row.cells[j], val, 9, None, align)
tbl_opts(tbl1)
cap("표 1. 단계별 합성 조건 예측 요약. ASKCOS 온도는 원시 K 값을 °C로 환산한 값이다. Parrot은 use_temperature=false 설정으로 온도를 예측하지 않았다. 채택 screening 조건: Step 1 isopropanol, Step 2 DMF/K₂CO₃.")

# 특허 선례 설명 (표 아래 별도 문단 — 표에 — 행 넣지 않음)
body("특허 선례로는 보호된 acetate 유사체 96%(CN105085417A, 직접 동일 기질 아님)와 게피티닙 87%(WO2015188318A1 Example 5)가 기록되어 있다. CN105085417A의 96% 수율은 대상 기질의 직접 실험값으로 쓸 수 없으며, WO2015188318A1의 87%는 게피티닙 자체의 합성 예이다.")


# ═══════════════════════════════════════════════════════════════
# 섹션 4. 수율 예측 모델 결과 및 적용 가능성 판정
# ═══════════════════════════════════════════════════════════════
h1("4. 수율 예측 모델 결과 및 적용 가능성 판정")

body("수율 예측에는 Yield-BERT(RXN-yields, Buchwald–Hartwig FullCV_01 checkpoint, rxnfp 0.0.7)와 DRFP + Random Forest(2048-bit, radius 3, 1,000 trees, AstraZeneca ELN BH 10-fold 벤치마크)를 사용했다. 두 반응(Step 1 SNAr, Step 2 Williamson SN2)은 모두 학습 도메인인 Buchwald–Hartwig Pd 촉매 C–N 커플링 반응 밖에 있다. 따라서 4개 모델-단계 조합 모두 applicable_as_yield=false로 판정했으며, 모델 출력값은 진단 원시 출력(수율 추정치로 비적용)으로만 취급하고 전체 경로 수율은 계산하지 않았다.")

body("Yield-BERT의 Step 1 원시 출력은 13.0919%, Step 2는 10.7756%였다. BH in-domain holdout(n=1,188) 참고 지표는 MAE 4.2272 pp, RMSE 6.2542 pp, R² 0.9485였다. DRFP+RF의 Step 1 원시 출력은 34.0278%, Step 2는 27.5342%였다. 10-fold 평균 MAE는 20.7781 pp(SD 0.6563), 평균 R²는 0.2338(SD 0.0374)였다. DRFP fold 평균 tree 출력 표준편차는 Step 1 28.6091 pp, Step 2 29.6305 pp로, 이는 앙상블 분산일 뿐 보정된 예측 불확실성이 아니다.")

body("높은 in-domain 성능(Yield-BERT R²=0.9485)이 타 반응 유형으로의 적용 가능성을 회복시키지 않는다. DRFP+RF의 낮은 in-domain R²(0.2338) 또한 SNAr·Williamson 반응에 대한 예측 신뢰도를 지지하지 않는다.")

# 표 2. 수율 모델 진단 원시 출력 및 도메인 한계 (전체 경로 미계산 행 없음 — 표 아래 1줄)
tbl2 = doc.add_table(rows=1+4, cols=7)
tbl2.style = 'Table Grid'
tbl2.alignment = WD_TABLE_ALIGNMENT.CENTER
hdr_row(tbl2, ["모델", "단계", "반응 유형", "진단 원시 출력(%)", "도메인 일치",
               "in-domain 참고 지표", "적용 판정"], 9)

t2 = [
 ("Yield-BERT\n(RXN-yields\nFullCV_01)",
  "Step 1", "SNAr\n(퀴나졸린 C4 amination)",
  "13.0919\n(진단 원시 출력\n수율 추정치로 비적용)",
  "불일치\n(Buchwald–Hartwig\n학습 도메인)",
  "BH holdout n=1,188\nMAE 4.2272 pp\nRMSE 6.2542 pp\nR² 0.9485",
  "applicable_\nas_yield=false\n적용 불가"),
 ("Yield-BERT\n(RXN-yields\nFullCV_01)",
  "Step 2", "Williamson SN2\n(O-alkylation)",
  "10.7756\n(진단 원시 출력\n수율 추정치로 비적용)",
  "불일치\n(Buchwald–Hartwig\n학습 도메인)",
  "BH holdout n=1,188\nMAE 4.2272 pp\nRMSE 6.2542 pp\nR² 0.9485",
  "applicable_\nas_yield=false\n적용 불가"),
 ("DRFP + RF\n(2048-bit\nradius 3\n1,000 trees)",
  "Step 1", "SNAr\n(퀴나졸린 C4 amination)",
  "34.0278\n(진단 원시 출력\n수율 추정치로 비적용)",
  "불일치\n(AZ ELN BH\n벤치마크 도메인)",
  "10-fold 평균 MAE 20.7781 pp (SD 0.6563)\n평균 R² 0.2338 (SD 0.0374)\nfold 평균 tree std: 28.6091 pp",
  "applicable_\nas_yield=false\n적용 불가"),
 ("DRFP + RF\n(2048-bit\nradius 3\n1,000 trees)",
  "Step 2", "Williamson SN2\n(O-alkylation)",
  "27.5342\n(진단 원시 출력\n수율 추정치로 비적용)",
  "불일치\n(AZ ELN BH\n벤치마크 도메인)",
  "10-fold 평균 MAE 20.7781 pp (SD 0.6563)\n평균 R² 0.2338 (SD 0.0374)\nfold 평균 tree std: 29.6305 pp",
  "applicable_\nas_yield=false\n적용 불가"),
]
for i,rd in enumerate(t2):
    row = tbl2.rows[i+1]
    for j,val in enumerate(rd):
        align = WD_ALIGN_PARAGRAPH.CENTER if j in [1,3,4,6] else WD_ALIGN_PARAGRAPH.LEFT
        cell_set(row.cells[j], val, 9, None, align)
tbl_opts(tbl2)
cap("표 2. 수율 예측 모델 진단 원시 출력 및 도메인 한계. 두 모델 모두 학습 도메인이 Buchwald–Hartwig(Pd 촉매 C–N 커플링)로, SNAr 및 Williamson SN2 반응에는 applicable_as_yield=false로 판정했다.")

# 표 아래 1줄 (전체 경로 미계산 — 표 2 행이 아닌 별도 문장)
body("두 반응 모두 학습 도메인 밖이므로 전체 경로 수율은 계산하지 않았다.")


# ═══════════════════════════════════════════════════════════════
# 섹션 5. EPI Suite 물리적 상태 분석
# ═══════════════════════════════════════════════════════════════
h1("5. EPI Suite 물리적 상태 분석")

body("EPI Suite 4.11의 MPBPWIN v1.43으로 7개 구조(반응물·중간체·생성물·용매)에 대해 녹는점(MP)과 끓는점(BP) 추정치를 계산했다. 퀴나졸린 계열 고분자량 화합물은 실험 DB 일치값이 없어 MPBPWIN 추정치와 실측·외부 값을 명확히 구분했다. carbonate와 TBAI는 이 batch에 포함되지 않았다.")

body("예측 온도는 각 용매의 MPBPWIN BP 추정치 아래이나, 이것만으로 고체 기질의 용해·균일 혼합이 입증되지는 않는다. 3-chloro-4-fluoroaniline(MP 예측 29.67 °C vs 기록 45.5 °C)과 isopropanol(MP 예측 −89.16 °C vs 기록 −89.5 °C, BP 예측 66.97 °C vs 기록 82.3 °C), DMF(MP 예측 −31.98 °C vs 기록 −60.4 °C, BP 예측 117.42 °C vs 기록 153.0 °C)에서 MPBPWIN 추정치와 기록 비교값 사이 차이가 관찰되었다.")

# 표 3. EPI Suite MPBPWIN v1.43 예측값 및 비교값
tbl3 = doc.add_table(rows=1+7, cols=6)
tbl3.style = 'Table Grid'
tbl3.alignment = WD_TABLE_ALIGNMENT.CENTER
hdr_row(tbl3, ["번호", "화합물", "역할", "MPBPWIN 예측 MP (°C)",
               "MPBPWIN 예측 BP (°C)", "기록 비교값 (MP / BP, °C)"], 9)

t3 = [
 ("1", "4-chloro-7-methoxyquinazolin-6-ol", "Step 1 친전자체",
  "132.27", "345.46", "실험 비교값 없음"),
 ("2", "3-chloro-4-fluoroaniline", "Step 1 친핵체",
  "29.67", "211.61", "MP 45.5 / BP 227.5"),
 ("3", "4-anilino-7-methoxyquinazolin-6-ol (중간체)", "Step 1 생성물·Step 2 기질",
  "188.60", "448.63", "실험 비교값 없음"),
 ("4", "4-(3-chloropropyl)morpholine", "Step 2 친전자체",
  "25.89", "222.13", "실험 비교값 없음"),
 ("5", "Gefitinib (최종 생성물)", "표적 물질",
  "233.10", "543.89", "실험 비교값 없음"),
 ("6", "Isopropanol (Step 1 용매)", "용매",
  "−89.16", "66.97", "MP −89.5 / BP 82.3"),
 ("7", "DMF (Step 2 용매)", "용매",
  "−31.98", "117.42", "MP −60.4 / BP 153.0"),
]
for i,rd in enumerate(t3):
    row = tbl3.rows[i+1]
    for j,val in enumerate(rd):
        align = WD_ALIGN_PARAGRAPH.CENTER if j in [0,3,4,5] else WD_ALIGN_PARAGRAPH.LEFT
        cell_set(row.cells[j], val, 9, None, align)
tbl_opts(tbl3)
cap("표 3. EPI Suite / MPBPWIN v1.43 예측값 및 기록 비교값(7개 구조). MPBPWIN 추정치는 실험값이 확보된 경우 기록 비교값과 구분했다.")


# ═══════════════════════════════════════════════════════════════
# 섹션 6. MOPAC 양자 계산 및 Discovery Studio (v4: 본문 2-3문장, 수치 불릿 1회만, 캡션 "반응 속도·장벽·실험 선택성의 증거가 아님")
# ═══════════════════════════════════════════════════════════════
h1("6. MOPAC 양자 계산 및 Discovery Studio 3차원 구조 분석")

body("MOPAC 23.2.5(PM6 PRECISE, 일부 GNORM=0.1)로 각 단계 반응물·중간체·생성물과 O/N 알킬화 선택성 비교 4종을 계산해 모든 계산이 정상 종료되었다. Discovery Studio Visualizer 2025로는 반응 중심 주변 3차원 접근성·거리를 CPK 렌더링과 거리 표시로 시각화했다.")

body("분리 분자 기준 프론티어 오비탈은 Step 1에서 아닐린 HOMO −8.833 eV, 퀴나졸린 LUMO −1.327 eV(차이 7.506 eV); Step 2에서 페녹사이드 HOMO −4.337 eV, alkyl chloride LUMO +0.971 eV(차이 5.308 eV)였다. PM6 pKa는 phenolic O–H 7.163, HCO₃⁻(K₂CO₃ 짝산) 9.406으로 ΔpKa 2.243이며, 짝산의 pKa가 더 큰 탄산염(CO₃²⁻)이 페놀을 탈양성자화해 페녹사이드를 형성하는 방향이 이상화된 기준에서 유리하다.")

body("O vs N 알킬화 비교(단일 conformer gas-phase PM6)에서 열형성은 게피티닙 O-알킬 −88.94027 kcal mol⁻¹, N1-alkyl zwitterion −84.92532(+4.01495), N3-alkyl zwitterion −77.59479(+11.34548)로 O-알킬화가 가장 안정했다. Discovery Studio probe 거리(2.00 Å 가상 probe)로 Step 1 반응 중심 주변 heavy atom 6개, 최소 scaffold 거리 0.772 Å, Step 2는 heavy atom 5개, 최소 scaffold 거리 3.243 Å였다.")

# 불릿: MOPAC·DS 수치 단 1회만 (본문 중복 없음)
body("MOPAC·Discovery Studio 계산 요약:", bold=True, sb=5, sa=2)
for b in [
    "Step 1 프론티어 오비탈(분리 분자): 아닐린 HOMO −8.833 eV, 퀴나졸린 LUMO −1.327 eV(차이 7.506 eV)",
    "Step 2 프론티어 오비탈(분리 분자): 페녹사이드 HOMO −4.337 eV, alkyl chloride LUMO +0.971 eV(차이 5.308 eV)",
    "PM6 pKa: phenolic O–H 7.163 < HCO₃⁻ 9.406 (탄산염 CO₃²⁻가 페놀 탈양성자화 방향, ΔpKa 2.243)",
    "이상화 진단 K ≈ 174.985 (정량 평형상수 아님)",
    "Mulliken partial charge (phenoxide): O −0.689547 e, N1 −0.367476 e, N3 −0.461311 e",
    "열형성(heat of formation, kcal mol⁻¹): O-alkyl −88.94027, N1-alkyl zwitterion −84.92532(+4.01495), N3-alkyl zwitterion −77.59479(+11.34548)",
    "Discovery Studio probe 거리(단일 기하): Step 1 scaffold 최소 0.772 Å (heavy atom 6개), Step 2 scaffold 최소 3.243 Å (heavy atom 5개)",
]:
    bullet(b)

# ── 1×2: fig_cpk_gefitinib + fig_ds_cpk_gefitinib ──
img2_1x2(fig("fig_cpk_gefitinib.png"), ds_fig("fig_ds_cpk_gefitinib.png"),
          cap_txt="그림 7. (좌) 게피티닙 3D ball-and-stick/CPK 렌더링. (우) Discovery Studio Visualizer 2025 스타일 CPK 렌더링.")

# ── 1×2: fig_ds_cpk_step1 + fig_ds_cpk_step2 ──
img2_1x2(ds_fig("fig_ds_cpk_step1.png"), ds_fig("fig_ds_cpk_step2.png"),
          cap_txt="그림 8. (좌) Step 1 퀴나졸린 친전자체 CPK 렌더링(반응 중심 C9 표시). (우) Step 2 페녹사이드 CPK 렌더링(O22 표시).")

# ── 1×2: fig_ds_dist_step1 + fig_ds_dist_step2 ──
img2_1x2(ds_fig("fig_ds_dist_step1.png"), ds_fig("fig_ds_dist_step2.png"),
          cap_txt="그림 9. (좌) Step 1 원자 간 거리 표시(1.729 Å, 1.398 Å 등). (우) Step 2 페녹사이드 주변 거리 표시(2.595 Å, 2.904 Å, 1.243 Å 등). Discovery Studio 측정 거리로 반응 중심 3차원 접근성 시각 자료.")


# ═══════════════════════════════════════════════════════════════
# 섹션 7. 시행착오, 예측 실패 및 비적용 사례 (v4: 4열 - 사례/문제·현상/원인/대응·의의, "수치는 앞 섹션에서..." 문장 삭제, 표 자체완결)
# ═══════════════════════════════════════════════════════════════
h1("7. 시행착오, 예측 실패 및 비적용 사례")

body("분석 과정에서 다음과 같은 구현 예외·모델·화학적 한계가 확인되었다. 각 사례의 핵심 사실과 대응·의의는 아래 표에 정리했다.")

# 표 4(또는 표 7). 구현 예외·예측 실패 및 대응 정리 (4열: 사례 / 문제·현상 / 원인 / 대응·의의)
tbl7 = doc.add_table(rows=1+4, cols=4)
tbl7.style = 'Table Grid'
tbl7.alignment = WD_TABLE_ALIGNMENT.CENTER
hdr_row(tbl7, ["사례", "문제·현상", "원인", "대응·의의"], 9)

t7 = [
 ("① ASKCOS\nstage0·1·2·3\n자산 누락 및 복구",
  "로컬 ASKCOS v2 추론 시 stage0·stage1·stage2·stage3 자산 디렉터리 일부가 누락되어 추론 재현이 중단될 뻔함",
  "Docker 이미지 context-recommender:1.0-cpu의 모델 아카이브와 로컬 자산 디렉터리 간 경로 불일치",
  "공식 v2 모델 아카이브 복원, Docker 이미지 재활성화로 /api/v2/condition/FP 추론 성공. 두 단계 모두 예측값 확보"),
 ("② SynthEx\nGemini 모델\n실패 및 성공 분리",
  "SynthEx로 게피티닙 경로 예측 시도: gemini-3.1-pro-preview(429 RESOURCE_EXHAUSTED), gemini-3.7-flash(503 UNAVAILABLE) 실패. gemini-3.5-flash(Docker/Snakemake)는 성공",
  "무료 티어 할당량 소진(429) 및 모델 과부하(503). 별도 synthex-code 체크아웃에서 gemini-3.5-flash로 성공",
  "SynthEx 성공 실행 결과는 gemini-3.5-flash 기반이며 전구체 stock 상태는 미확인. 실패 시도의 모델·오류 유형을 구분 기록. AiZynthFinder 경로·특허 경로를 SynthEx 결과로 귀속하지 않음"),
 ("③ 수율 모델\nBuchwald–Hartwig\n도메인 불일치\n비적용",
  "Yield-BERT·DRFP+RF 모두 Step 1(SNAr)·Step 2(Williamson SN2) 반응이 학습 도메인 밖",
  "Yield-BERT FullCV_01은 Pd 촉매 BH 커플링, DRFP+RF는 AZ ELN BH 10-fold 벤치마크로 학습. SNAr·Williamson은 Pd 촉매 사이클이 없는 다른 반응 유형",
  "4개 모델-단계 조합 모두 applicable_as_yield=false 판정. 진단 원시 출력(수율 추정치로 비적용)만 남기고 수율 추정치·전체 경로 수율로 사용하지 않음"),
 ("④ 고분자\n퀴나졸린 EPI\n실험값 부재\n및 PM6 보조 계산 도입",
  "MPBPWIN 추정치와 실측값 불일치(isopropanol, DMF, 3-chloro-4-fluoroaniline). O/N 알킬화 선택성 실험값 없음. 고분자량 quinazoline은 실험 DB 매칭 부족",
  "고분자량 퀴나졸린은 실험 DB 매칭 부족. O/N 선택성은 실제 DMF/K₂CO₃ 조건 실험 미수행. PM6는 단일 conformer gas-phase",
  "MPBPWIN 추정치와 실측·외부 값을 명확히 구분 표기. O/N 열형성·전하는 보조 descriptor로만 기술. PM6 보조 계산을 도입해 오비탈·pKa·전하·열형성 정보를 확보. 실험 선택성·용해도·활성화 장벽은 별도 검증이 필요하다"),
]
for i,rd in enumerate(t7):
    row = tbl7.rows[i+1]
    for j,val in enumerate(rd):
        cell_set(row.cells[j], val, 9, None, WD_ALIGN_PARAGRAPH.LEFT,
                 shading='F9F9F9' if i%2==0 else None)
tbl_opts(tbl7)
cap("표 7. 구현 예외·예측 실패 및 대응 정리. ASKCOS 자산 복구, SynthEx Gemini 모델 실패·성공 분리, 수율 모델 도메인 불일치에 따른 비적용, EPI·PM6 보조 계산 도입을 4개 열로 정리했다.")


# ═══════════════════════════════════════════════════════════════
# 섹션 8. 재현성 정보 및 출처 (v4: MOPAC, EPI(EPA), RDKit, ZINC, 특허 포함)
# ═══════════════════════════════════════════════════════════════
h1("8. 재현성 정보 및 출처")

body("보고서에 사용된 모델·도구·DB의 공식 저장소와 버전·설정 정보는 아래 표와 같다. ASKCOS·Parrot은 체크포인트가 로컬에 있어 공식 저장소 커밋 번호를 보강하지 않았다.")

# 표 5. 사용 모델·도구·DB 공식 저장소 및 버전 (5열: 역할 / 이름 / 공식 URL / 버전·설정 / 비고)
tbl5 = doc.add_table(rows=1+12, cols=5)
tbl5.style = 'Table Grid'
tbl5.alignment = WD_TABLE_ALIGNMENT.CENTER
hdr_row(tbl5, ["역할", "이름", "공식 URL", "버전·설정", "비고"], 9)

t5 = [
 ("합성 경로", "AiZynthFinder",
  "https://github.com/MolecularAI/aizynthfinder",
  "4.4.1\nUSPTO expansion/filter\nZINC stock\nMCTS 100회 (USPTO expansion 640회)\nRDKit 2023.09.6",
  "181개 경로 생성, solved 7개, 선택 경로 2단계, 점수 0.9940398539, 전구체 3개 ZINC stock"),
 ("합성 경로", "SynthEx",
  "https://github.com/schwallergroup/synthex/tree/submission",
  "0.1.0; submission branch commit e4ff392ef0e9bdd58799922444901d6e76e5e6fd\ngemini-3.5-flash\n(Docker/Snakemake)",
  "gemini-3.5-flash 성공 실행. 별도 체크아웃 0.1.0에서 gemini-3.1-pro(429)·gemini-3.7-flash(503) 실패. 전구체 stock 상태 미확인. offline demo는 CCCC 예제(Gefitinib 아님)"),
 ("합성 조건", "ASKCOS v2\n(context_recommender)",
  "https://gitlab.com/mlpds_mit/askcosv2/context_recommender",
  "local source commit d3422bf7681d6dd62abec214ac2ddbb319d6031f\nofficial v2 model archive restored\nDocker image context-recommender:1.0-cpu\n/api/v2/condition/FP",
  "Step 1: isopropanol(50.60 °C) rank 1. Step 2: DMF/K₂CO₃/TBAI(87.09 °C) rank 1, DMF/K₂CO₃(84.83 °C) rank 3"),
 ("합성 조건", "Parrot",
  "https://github.com/wangxr0526/Parrot",
  "official wangxr0526/Parrot source tree\nParrot_train_in_USPTO_Condition_enhance\nconfig configs/config_inference_use_uspto.yaml\nuse_temperature=false",
  "Step 1 rank 1: isopropanol(score −0.4903). Step 2 rank 1: DMF/K₂CO₃(score −0.6723). 온도 미예측"),
 ("수율 예측", "RXN-yields\n/ Yield-BERT",
  "https://github.com/rxn4chemistry/rxn_yields",
  "FullCV_01 checkpoint\nrxnfp 0.0.7\nPyTorch 1.5.1+cpu\ntransformers 2.11.0",
  "Step 1 진단 원시 출력 13.0919%, Step 2 10.7756%. applicable_as_yield=false. BH in-domain holdout MAE 4.2272 pp, R² 0.9485"),
 ("수율 예측", "DRFP + Random Forest",
  "https://github.com/reymond-group/drfp",
  "2048-bit, radius 3\n1,000 trees\nscikit-learn 0.23.1\nNumPy 1.21.5",
  "Step 1 진단 원시 출력 34.0278%, Step 2 27.5342%. applicable_as_yield=false. 10-fold 평균 MAE 20.7781 pp, 평균 R² 0.2338"),
 ("보조 분석", "MOPAC",
  "https://github.com/openmopac/mopac",
  "23.2.5\nPM6 / PRECISE\n일부 GNORM=0.1\nRDKit 2026.03.6",
  "프론티어 오비탈, PM6 pKa, 열형성, Mulliken charge, O/N 알킬화 비교 4종 계산. 모든 계산 정상 종료"),
 ("보조 분석", "EPI Suite /\nMPBPWIN",
  "https://www.epa.gov/tsca-screening-tools/epi-suitetm-estimation-program-interface",
  "4.11 / MPBPWIN v1.43\n7개 구조 batch",
  "MP·BP 추정치 제공. 퀴나졸린 고분자량 구조는 실험 DB 일치값 없음. carbonate·TBAI batch 미포함"),
 ("보조 분석", "Discovery Studio\nVisualizer",
  "공식: BIOVIA\nDassault Systèmes\nDiscovery Studio",
  "2025\nCPK·거리 표시",
  "반응 중심 3차원 접근성·거리 시각화. 단일 기하 descriptor"),
 ("화학정보", "RDKit",
  "https://www.rdkit.org",
  "2026.03.6\n(보고서 생성 환경)\nAiZynth 환경: 2023.09.6",
  "SMILES·구조 처리, conformer 생성(ETKDGv3)"),
 ("화학정보", "ZINC",
  "https://zinc.docking.org/",
  "로컬 HDF5 stock\n(DB membership 표시)",
  "in_stock은 로컬 ZINC DB membership 표시일 뿐 현재 판매 재고·순도·구매 가능성 아님"),
 ("특허 선례", "특허 문헌",
  "공식 특허청 등록 문헌",
  "CN105085417A\nWO2015188318A1\nUS 9,617,227 B2",
  "CN105085417A 아세테이트 유사체 96%(직접 동일 기질 아님), WO2015188318A1 Example 5 게피티닙 87%, US 9,617,227 B2 게피티닙 O-알킬화 DMF/K₂CO₃ 80–85 °C"),
]
for i,rd in enumerate(t5):
    row = tbl5.rows[i+1]
    for j,val in enumerate(rd):
        align = WD_ALIGN_PARAGRAPH.LEFT if j in [2,4] else WD_ALIGN_PARAGRAPH.CENTER
        cell_set(row.cells[j], val, 9, None, align,
                 shading='F2F2F2' if i%2==0 else None)
tbl_opts(tbl5)
cap("표 5. 사용 모델·도구·DB 공식 저장소 및 버전. ASKCOS·Parrot은 체크포인트가 로컬에 있어 공식 버전 번호를 임의로 추정·보충하지 않았다.")

doc.save(OUT)
print(f"저장 완료: {OUT}")
