# 원본 분석 노트북

프로젝트 기간에 작성한 노트북 36개(코드 셀 1,262개)를 분석 순서와 저장된 결과 그대로 수록했다. 핵심 결과는 [정리본](../notebooks)에서 먼저 확인할 수 있다.

## 1. 데이터 품질과 통합

| 노트북 | 내용 | 정리본 |
| --- | --- | --- |
| [01_data_quality](01_data_quality.ipynb) | 5개 원본 테이블의 구조, 결측, 중복, 시간대 정합성 진단 | [00 품질 진단](../notebooks/00_data_quality.ipynb) |
| [02_business_discovery](02_business_discovery.ipynb) | 행동·결제 데이터로 검증 가능한 비즈니스 문제 탐색 |  |
| [03_preprocessing](03_preprocessing.ipynb) | 자료형, 중복, 결측 처리와 테이블별 전처리 | [00 품질 진단](../notebooks/00_data_quality.ipynb) |
| [04_eda](04_eda.ipynb) | 변수 분포와 행동 변수 후보 탐색 |  |
| [05_data_integration](05_data_integration.ipynb) | 신청, 방문, 출입, 결제 상태의 통합 테이블 구축 | [01 기록 통합](../notebooks/01_data_integration.ipynb) |

## 2. 행동 변수와 군집 모델

| 노트북 | 내용 | 정리본 |
| --- | --- | --- |
| [06_feature_engineering](06_feature_engineering.ipynb) | 행동 변수 설계와 모델링용 심화 EDA |  |
| [07_clustering_baseline](07_clustering_baseline.ipynb) | 방문일 기반 K-means 기준 모델 |  |
| [07_clustering_full](07_clustering_full.ipynb) | 변수 조합, 전처리, 군집 수에 대한 전체 실험 |  |
| [08_behavior_extension](08_behavior_extension.ipynb) | 일별 이용 패턴 변수의 추가 가치 검증 |  |
| [09_conditional_clustering](09_conditional_clustering.ipynb) | 방문 횟수에 따른 조건부 군집화 |  |
| [10_segment_selection](10_segment_selection.ipynb) | 07~09 후보의 동일 조건 비교 |  |
| [10_segment_finalization](10_segment_finalization.ipynb) | 방문일 기준 후보의 분리 품질 검증 (이후 세션 기준으로 재설계) |  |
| [10-1_session_exploration](10-1_session_exploration.ipynb) | 출입 이벤트의 이용 세션 복원 탐색 |  |
| [10-2_session_finalization](10-2_session_finalization.ipynb) | 세션 V2 기준 확정과 V1 비교 |  |
| [10-3_modeling_data_integration](10-3_modeling_data_integration.ipynb) | 세션과 기존 통합 테이블의 결합 |  |
| [10-4_session_feature_engineering](10-4_session_feature_engineering.ipynb) | 세션 기반 행동 변수 설계 |  |
| [10-5_session_clustering](10-5_session_clustering.ipynb) | 방문일 모델과 세션 모델 비교 |  |
| [10-6_clustering_algorithm_comparison](10-6_clustering_algorithm_comparison.ipynb) | K-means, GMM, K-medoids와 조건부 구조 비교 | [02 고객 세분화](../notebooks/02_customer_segmentation.ipynb) |
| [10-7_calendar_feature_extension](10-7_calendar_feature_extension.ipynb) | 요일, 휴일 변수의 품질 검증 |  |
| [10-8_clustering_feature_extension](10-8_clustering_feature_extension.ipynb) | 확장 변수의 군집 성능 비교 |  |

## 3. 미재방문 예측과 운영 정책

| 노트북 | 내용 | 정리본 |
| --- | --- | --- |
| [11-1_integration_data_audit](11-1_integration_data_audit.ipynb) | 군집과 예측 결합 전 데이터 정합성 감사 |  |
| [11-2_revisit_model_and_policy](11-2_revisit_model_and_policy.ipynb) | 미재방문 예측과 동일 인원 조건의 규칙·모델 비교 | [03 규칙·모델 비교](../notebooks/03_policy_comparison.ipynb) |
| [11-3_initial_behavior_types](11-3_initial_behavior_types.ipynb) | 첫 방문 행동에 따른 안내 유형 정의 |  |
| [11-4_B_segment_2023](11-4_B_segment_2023.ipynb) | 최종 군집의 2023년 적용과 결제 연관성 |  |
| [11-5_integrated_decision_system](11-5_integrated_decision_system.ipynb) | 군집, 예측, 개입 시점의 의사결정 구조 통합 |  |
| [11-6_business_policy_evaluation](11-6_business_policy_evaluation.ipynb) | 개입 정책의 손익분기와 경제성 시나리오 |  |
| [11-7_AB_test_design](11-7_AB_test_design.ipynb) | 표본 크기, 층화 배정, 판단 기준 설계 | [04 실험 설계](../notebooks/04_ab_test_design.ipynb) |
| [11-8_extension_and_uplift](11-8_extension_and_uplift.ipynb) | 외부 환경 변수와 지속 학습 구조 검토 |  |

## 4. 독립 검증과 종합

| 노트북 | 내용 | 정리본 |
| --- | --- | --- |
| [11-9_integration_review](11-9_integration_review.ipynb) | 11-1~11-8 결과의 재계산과 검수 |  |
| [11-10_independent_segment_audit](11-10_independent_segment_audit.ipynb) | 최종 군집과 3군집 대안의 독립 비교 |  |
| [11-11_outing_and_dynamic_policy](11-11_outing_and_dynamic_policy.ipynb) | 외출 행동 변수와 시점별 정책 검증 |  |
| [11-12_business_evidence](11-12_business_evidence.ipynb) | 규칙의 위험 집중도와 군집의 설명력 검증 |  |
| [11-13_decision_engine_replay](11-13_decision_engine_replay.ipynb) | 일별 용량 제약을 반영한 과거 시점 재생 |  |
| [11-14_experiment_protocol](11-14_experiment_protocol.ipynb) | 실험 결과 저장 규약과 ITT 분석 코드 검증 |  |
| [11-15_project_closure](11-15_project_closure.ipynb) | 초기 EDA와 결제 상태를 연결한 결론 검증 | [02 고객 세분화](../notebooks/02_customer_segmentation.ipynb) |
| [11-16_business_policy_value_evaluation](11-16_business_policy_value_evaluation.ipynb) | 운영 정책의 비즈니스 가치 평가 |  |

## 수록 기준

- **데이터 보호** · 원본 데이터와 고객 식별자, 개별 기록이 표시된 출력, 기업을 유추할 수 있는 참고 자료를 제외했다. 연도, 집계 결과, 차트는 원본 그대로다.
- **역할 구분** · 세션 V2(10-1, 10-2)는 팀 공동 작업이다. 11-1의 기준 예측 모델(HGB)은 팀원의 사양을 재현한 비교 기준이며, 11-11은 팀원의 외출 행동 분석을 재현하고 확장했다. 팀원이 작성한 노트북은 포함하지 않았다.
- **실행** · 비공개 데이터가 필요해 저장된 결과로 열람한다.
