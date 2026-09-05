# Seoul Apartment Price Prediction

외부 API를 통해 수집한 데이터를 사용해 서울시 아파트 매매가 예측 모델을 만든다.

> 세부 EDA 과정, 테이블 조인 설계, 파생변수 1·2차 실험 상세 결과는 [docs/DETAILED_ANALYSIS.md](docs/DETAILED_ANALYSIS.md) 참고

---

## 핵심 결과

| 모델 | RMSE (만원) | MAPE |
|---|---|---|
| **XGBoost (채택)** | **19,707** | **9.12%** |
| MLP (2 hidden layers) | 25,709 | 12% |

- XGBoost가 MLP보다 뚜렷하게 우세했으나, MLP는 결측치 처리 방식 차이로 약 5,000행이 제외된 채 학습되어 완전히 공정한 비교는 아님
- **접목 변수와 파생변수의 실질적 기여는 기대보다 크지 않았음** — 마스터 테이블 변수만 썼을 때(RMSE 16,283.65)와 파생변수·접목 변수를 모두 더했을 때(RMSE 16,160.97~16,495.74)의 차이가 1~2% 안팎에 그침. API 5종을 수집하고 조인 키를 억지로 맞췄던 과정 대비 산출은 크지 않았음
- 핵심 교훈: **"구(cgg_nm)"라는 하나의 카테고리 변수가 이미 지역 관련 정보 대부분을 담고 있어서**, 지하철·상권·관광지 개수 같은 구 단위 통계는 그 정보를 다른 형태로 반복 제공하는 것에 가까웠음
- 다만 여러 조건을 합산한 `apt_score` 변수는 개별 변수들보다 안정적으로 기여했고(2차 실험 RMSE 16,160.97, 최고점), 다중공선성·데이터 누수·그룹 누수를 구분해 다루는 원칙을 세운 것 자체가 프로젝트 신뢰도를 높임

## 사용 데이터

서울 열린데이터광장에서 API로 수집:
- [아파트 계약 및 거래 매매가](https://data.seoul.go.kr/dataList/OA-21275/S/1/datasetView.do) (마스터 테이블)
- [구별 인구 밀도](https://data.seoul.go.kr/dataList/DT201004O020003/S/2/datasetView.do) (API 아닌 CSV 원본)
- [지역구 내 지하철역 연결 노드 수](https://data.seoul.go.kr/dataList/OA-21213/S/1/datasetView.do)
- [지역 상권](https://data.seoul.go.kr/dataList/OA-22159/S/1/datasetView.do)
- [지역 관광지](https://data.seoul.go.kr/dataList/OA-21050/S/1/datasetView.do)

### 주요 변수 (원본)

| 변수명 | 설명 |
|---|---|
| cgg_cd / cgg_nm | 자치구 코드 / 이름 |
| arch_area | 전용면적(㎡) |
| flr | 거래된 층수 |
| arch_yr | 건축 연도 |
| ctrt_day | 계약(거래) 날짜 (year/quarter/month/day 파생) |
| thing_amt | 아파트 매매가 (**타깃**) |
| ko_male/female, for_male/female | 한국인/외국인 인구 |
| num_stations, station_complexity_sum | 지하철역 개수 / 역세권 복잡도 |
| cnt_commercial, mean_commercial | 상권 개수 / 평균 면적 |
| cnt_tour_spot | 관광지 개수 |

> 거래 미완료 매물 예측이 목적일 경우, 거래일 기반 변수(year/quarter/month/day, apt_age)와 이를 조인 키로 쓰는 인구통계 변수는 사용 불가

## 테이블 설계 — 조인 키 문제와 해결

타깃(`thing_amt`)이 담긴 마스터 테이블에 다른 데이터를 붙이려 했으나, 접목 후보 테이블들이 마스터 테이블과 구조가 맞지 않아 애를 먹었습니다. 대부분의 외부 데이터가 좌표 기반이 아니라 구 단위 집계로만 제공되어 `cgg_nm`(구 이름)을 억지로 조인 키로 삼아야 했고, 그 결과 접목 변수 상당수가 사실상 `cgg_cd`와 동일한 정보를 담게 되는 구조적 한계가 있었습니다. 인구밀도 데이터만 `year`, `quarter`, `cgg_nm`을 함께 키로 써서 접목했고, 나머지(지하철·상권·관광지)는 지역구 단위로 미리 집계한 뒤 `cgg_nm` 기준으로 조인했습니다.

## 사용 모델

- **XGBoost**: 순차적으로 잔차를 학습하는 부스팅 모델. 결측치를 자체 처리할 수 있어 이번 데이터에 적합
- **MLP**: 은닉층당 128 유닛(ReLU), Dropout 20%로 과적합 방지, Adam 옵티마이저, 150 에폭

## 분석 흐름

1. 서울 열린데이터광장 API로 원본 데이터를 수집하고, 각 테이블을 정제해 BigQuery로 적재
2. BigQuery에서 마스터 테이블과 접목 테이블들을 조인해 EDA 및 모델링용 테이블을 형성
3. EDA를 통해 지역구별 거래량·매매가 편차·면적/층/건축연도와의 관계, 인구통계 추이 등을 확인하고 모델링에 유효할 것으로 예상되는 변수를 선별
4. 파생변수를 1차·2차에 걸쳐 생성하고, 각 변수 조합이 XGBoost 성능(RMSE)에 미치는 영향을 실험적으로 검증
5. 데이터 누수를 체크하며 최종 변수 세트를 확정
6. XGBoost와 MLP(딥러닝) 두 모델을 각각 튜닝하고 과적합 여부를 확인한 뒤 성능을 비교
7. 최종 선정된 모델을 MLflow로 레지스트리에 등록하고, FastAPI + Docker로 배포 가능한 형태로 포장

## EDA 핵심 발견

- 2023~2026년 거래 건수 최다 지역: 노원구(14,304건), 송파구(11,604건), 강동구(10,186건) 순
- 매매가 편차가 가장 큰 지역: 용산구, 강남구, 서초구, 송파구, 성동구 등
- 아파트 면적은 매매가와 매우 높은 상관관계, 층수는 약한 상관관계(16층 이상부터 집값 상승 경향)
- **지하철역 개수·역세권 복잡도가 클수록 집값 상승 경향** (상관관계 0.67)
- 관광지 개수 자체는 집값과 직접적 관계가 약하나, 집값 높은 지역은 대체로 관광지도 어느 정도 보유
- 최근(2025~2026년) 강남·서초 제외 대부분 지역 집값 우상향, 특히 성동구는 폭증 수준

## 결론 및 한계

이 프로젝트는 최종적으로 XGBoost 모델을 채택했습니다(RMSE 19,707만원, MAPE 9.12%). 다만 이 프로젝트의 진짜 교훈은 성능 수치보다 **"외부 데이터를 많이 모은다고 항상 예측력이 비례해서 오르지는 않는다"**는 확인 과정에 있습니다. 5개 외부 API를 수집하고 조인 키를 억지로 맞추는 데 상당한 시간을 들였지만, 결과적으로 `cgg_nm`이라는 하나의 카테고리 변수가 이미 지역 정보 대부분을 담고 있어 접목 변수들의 실질적 기여는 제한적이었습니다. 반면 여러 조건을 합산한 `apt_score` 같은 파생변수는 안정적으로 기여했고, 통계 계산을 반드시 train 기준으로, 시간 기반 변수는 거래 시점 기준으로 계산한다는 원칙을 일관되게 적용해 데이터 누수를 방지한 것이 프로젝트 전반의 신뢰도를 높였습니다. 한계로는 (1) train/test 고정 상태에서 나온 일부 실험 결과가 시드를 바꿔도 재현되는지 검증하지 않았고, (2) 좌표 기반 데이터 부재로 하버사인 거리 등 더 정밀한 입지 변수를 만들지 못했으며, (3) MLP와 XGBoost 비교가 결측치 처리 방식이 다른 조건에서 이뤄져 완전히 공정하지 않다는 점이 있습니다.

## Docker로 실행하기

```bash
cd docker
docker build -t seoul-apt-price .
docker run -p 8000:8000 seoul-apt-price
```

## 프로젝트 구조

```
seoul-apartment-price/
├── README.md
├── requirements.txt
├── .gitignore
├── docs/
│   └── DETAILED_ANALYSIS.md      # 상세 EDA, 테이블 조인 설계, 파생변수 1·2차 실험
├── 01_sql/
├── notebooks/
└── docker/
    ├── app.py
    ├── Dockerfile
    ├── feature_engineering.py
    ├── feature_stats.pkl
    ├── preprocessor.pkl
    └── docker_model/              # MLflow 모델 아티팩트
        ├── model.pkl
        ├── conda.yaml
        ├── python_env.yaml
        ├── MLmodel
        └── registered_model_meta
```
