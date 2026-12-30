# 공유오피스 고객 행동 분석 및 프로모션 의사결정 최적화

**Customer Segmentation & Data-Driven Promotion Strategy**

방문일만으로 구분하기 어려운 반복 이용을 세션 단위로 분석하고, 고객 유형과 안내 시점에 따라 운영 전략을 제안했습니다.

방세민 · 데이터 분석 부트캠프 팀 프로젝트 · 개인 담당은 행동 피처 설계와 고객 군집화  
Python · pandas · scikit-learn · 조건부 GMM · 시간 분리 검증

[발표자료 (9장)](deliverables/presentation.pdf) · [분석보고서 (6쪽)](deliverables/analysis-report.pdf) · [개인 분석 노트북](analysis/customer_segmentation.ipynb) · [상세 사례](docs/case.md)

## 어떤 판단을 내렸나

같은 날 잠깐씩 여러 번 이용한 고객과 한 번 오래 머문 고객은 방문일 수가 같습니다. 저는 방문일 기준 군집을 세션 기준으로 다시 비교하고, 반복 이용에만 의미가 있는 재실시간 변동폭을 따로 다뤘습니다.

분리도만 보면 더 높은 후보가 있었습니다. 저는 반복 단시간 이용을 별도로 설명할 수 있고 재표집에도 안정적인 조건부 GMM을 제안했습니다. 팀은 이 모델을 채택하고, 초기 위험 선별에는 기존 규칙을 유지했습니다. 전체 순위가 좋은 예측 모델도 같은 일별 인원에서 더 많은 위험 사례를 찾지는 못했습니다.

## 분석 설계와 역할

| 구간 | 판단 |
| --- | --- |
| 단회 이용 | 평균 재실시간 → log1p → StandardScaler → GMM 2성분 |
| 반복 이용 | 평균과 변동폭 → log1p → RobustScaler → GMM 2성분 |
| 첫 방문 전·후 | 이용 시작 지원과 초기 위험 검토 |
| 체험 종료 후 | 단회·반복과 단시간·장시간을 조합한 네 유형별 안내 가설 |

팀과 함께 세션 V2를 검증했고 팀원의 예측 모델 재현·확장, 경제성 검토와 발표 구성에 참여했습니다. 체험 종료 후의 유형은 초기 예측에 쓰지 않았습니다.

## 합성 데이터로 확인하기

![가상 고객의 세션 수와 평균 재실시간](assets/segments.png)

공개 예제는 가상의 세션을 생성해 K-means와 조건부 GMM을 비교합니다. 합성 검증 구간에서 K-means가 분리도와 안정성 모두 높았습니다. 조건부 모델은 단회와 반복을 명시적으로 나누고 경계 사례를 검토 대상으로 남깁니다.

Python 3.13.15 환경에서 `analysis` 폴더로 이동해 실행합니다.

```bash
python -m pip install -r requirements.txt
python -m unittest discover -s tests
python run_notebook.py
```

[분석 코드](analysis/src/segmentation.py) · [검증 코드](analysis/src/evaluation.py) · [테스트](analysis/tests/test_analysis.py)

### PDF 다시 만들기

프로젝트 루트에서 실행합니다. Windows에서는 설치된 Noto Sans KR 가변 글꼴을 사용합니다. 다른 환경에서는 `PORTFOLIO_FONT_DIR`에 Noto Sans CJK KR 글꼴 폴더를 지정합니다. 보고서의 합성 결과는 검증한 실행값을 고정해 표시하므로 실험을 바꾸면 결과표와 그림을 함께 갱신해야 합니다.

```bash
python -m pip install pymupdf==2.3 fonttools==4.69.1
python docs/build_pdf.py
```

## 데이터 보호와 한계

> 본 프로젝트는 데이터 분석 부트캠프에서 제공한 실제 기업의 마스킹된 데이터를 활용하여 수행했습니다. 데이터 보안 및 기업 정보 보호를 위해 실제 데이터, 기업 식별 정보 및 내부 운영 지표는 공개하지 않습니다. 공개된 구현 예제와 데이터 기반 시각화는 별도로 생성한 합성 데이터를 활용합니다.

저장된 세션부터 재학습한 군집 라벨은 기준과 일치했습니다. 원시 출입 기록부터의 전체 재현은 미확인이고 일부 탐색 모델의 저장 점수는 재현되지 않았습니다. 결제 시점과 금액이 없어 매출을 체험에 귀속할 수 없습니다. 안내 효과는 실제 A/B 테스트로 검증해야 합니다.
