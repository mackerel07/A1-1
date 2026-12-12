# 쇼핑몰 단골 찾기

[시각화 6종](figures/README.md) · [데이터 설명](data/README.md) · [원본 Excel](data/raw/online-retail.xlsx) · [분석 노트북](notebooks/analysis_report.ipynb) · [분석 코드](src/pipeline.py) · [검증 코드](tests/test_pipeline.py)

2010년 12월 1일부터 2011년 12월 9일까지 영국 온라인 상점의 구매 기록을 분석했다. **최근까지 자주 산 VIP 642명이 식별 가능한 고객의 총상품 구매액 중 60.96%를 차지했다.** 반면 34번 주문했어도 마지막 구매가 372일 전인 고객도 있었다. 주문 횟수와 마지막 구매일을 함께 살피는 이유다.

|원본 상품 행|유효 구매 행|서로 다른 주문|고객|환불 차감 전 상품 구매액|
|---:|---:|---:|---:|---:|
|541,909|396,337|18,402|4,334|£8,761,066.65|

## 실행

데이터와 출력이 저장되어 있다. 새 데이터 다운로드나 인증은 필요 없다. Python 3.11 이상을 권장한다. Python 3.14, NumPy 2.4.6, pandas 3.0.3, Matplotlib 3.11.0에서 검증했다. 분석에는 NumPy, pandas, Matplotlib을 쓰며 Jupyter는 노트북 실행 환경이다.

```bash
git clone https://github.com/mackerel07/A1-1.git
cd A1-1
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
python -m jupyterlab notebooks/analysis_report.ipynb
```

Windows PowerShell에서는 활성화 명령으로 `.venv\Scripts\Activate.ps1`을 사용한다. 노트북을 열고 **Restart Kernel and Run All Cells**를 실행한다. 마지막에 인원·주문 수·구매액 일치 검사가 통과한다. 루트 또는 notebooks 폴더에서 실행할 수 있다.

## 데이터 선택과 한계

- **거래**　Daqing Chen (2015), [Online Retail, UCI](https://archive.ics.uci.edu/dataset/352/online+retail), [DOI](https://doi.org/10.24432/C5BW33), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). 원본 Excel 전체 8열을 순서대로 날짜·코드 형식을 정리한 UTF-8 CSV로 변환해 gzip 압축했다. [H&M](https://www.kaggle.com/competitions/h-and-m-personalized-fashion-recommendations/data)은 상품 이미지가 풍부하지만 여기서는 주문별 번호로 재구매를 판별할 수 있고 원자료를 함께 배포할 수 있는 UCI를 택했다.
- **데이터 사전**　InvoiceNo → order_id, StockCode → stock_code, Description → product_name, Quantity → qty, InvoiceDate → order_date, UnitPrice → price(GBP), CustomerID → customer_id, Country → country. 상품명에서 연속된 공백 이외 문자열의 수를 센다. 단가는 개당 가격이고 amount는 수량을 곱한 행 금액이다.
- **품목 이미지**　UCI에 사진은 없다. [OpenMoji 제작진](https://openmoji.org/)의 [72×72 컬러 PNG](https://github.com/hfg-gmuend/openmoji/tree/master/color/72x72) 36장을 RGBA 배열로 묶었다. 이미지와 그 변환물은 [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)을 따른다. 각 원본 파일은 [분류표](data/categories.csv)의 code에 .png를 붙여 찾는다. 상품명에서 먼저 맞는 규칙을 쓰며, 일치하지 않으면 Other 상자 아이콘을 배정한다. 원본 중 265,726행이 Other다. 흰 배경 합성과 가중 밝기 변환 후 image_mean과 image_std를 계산한다. 같은 범주의 이미지는 공유하므로 개별 상품의 외관이나 판매 효과를 설명하지 못한다.
- **실제 상품 사진**　[Rex London · Red Retrospot Design Lunch Bag, 20725](https://www.rexlondon.com/red-retrospot-design-lunch-bag) 대표 사진 한 장에서 100×100 화소 블록의 평균 밝기를 구한 10×10 수치 격자만 수록했다. 밝기는 0.299R + 0.587G + 0.114B다. 원사진은 배포하지 않는다. 이미지 배열은 data/images.npz에 함께 저장했다. photo_mean과 photo_std는 해당 상품 코드의 원본 1,639행에만 연결한다. 나머지는 미관측으로 둔다. 2010~2011년 당시의 진열 사진과 같은지는 알 수 없다.

## 분석 기준

1. 결측 상품명의 단어 수는 같은 코드 중앙값으로 1,342건, 근거가 없을 때 전체 중앙값으로 112건을 채운다. 고객 번호 누락 135,080행은 고객 집계에서 제외한다. 원본과 대치 출처를 보존한다.
2. 고객·주문·시각이 확인되고, 취소 C로 시작하지 않으며, 수량과 단가가 양수인 상품만 집계한다. 상품 코드는 다섯 자리 숫자와 선택적 영문 접미사로 정의해 운임·수수료 등을 제외한다. 이는 실제 상품도 일부 누락할 수 있는 규칙이다. 동일한 행을 삭제하면 총액이 £23,839.01 줄지만 고유 행 번호가 없어 원기록 기준을 택했다.
3. IQR의 1.5배 규칙으로 단가 £7.50 초과 33,025행을 표시했다. 그래프 비교용 값만 제한한다. RFM에는 원 단가를 쓴다. 취소행을 제외해도 원구매가 남으므로 반품 차감 후 순매출 및 이익과 구별한다.
4. 기준일은 2011-12-09다. 고객별로 R은 마지막 구매 후 일수, F는 고유 주문번호 수, M은 상품 구매액 합계다. 25·50·75% 경계는 R이 17·50·142일, F가 1·2·5건, M이 £305.56·£668.125·£1,631.6225다. 경계와 같은 값은 작은 원값 구간에 배정한다. 작은 순으로 F·M은 1~4점, R은 4~1점을 준다.

|집단|분류 규칙|고객 수|R 중앙값(일)|평균 F(건)|평균 M(£)|구매액 비중|
|---|---|---:|---:|---:|---:|---:|
|VIP|R≤50, F≥6, M>1,631.6225|642|9|14.43|8,319.17|60.96%|
|Active repeat|R≤50, F≥2 중 VIP 제외|1,163|19|3.60|1,292.95|17.16%|
|Recent single|R≤50, F=1|365|25|1|343.55|1.43%|
|Cooling repeat|50<R≤142, F≥2|659|77|3.65|1,365.63|10.27%|
|At risk|R>142, F≥2|365|198|2.85|1,061.76|4.42%|
|Older single|R>50, F=1|1,140|200.5|1|441.73|5.75%|

관측 기간 1회 구매를 생애 첫 구매로, 장기 공백을 확정 이탈로 해석하지 않는다. 2011년 12월은 9일까지여서 완전한 월 비교에서만 제외한다.

## 실행할 수 있는 세 가지 실험

### 1. 장기 미구매 단골의 복귀를 먼저 시험한다

- **근거**　At risk 365명은 과거 평균 2.85건을 주문했고 마지막 구매 후 중앙값 198일이 지났다. 과거 총구매액은 £387,542.10이다.
- **실행**　수신 동의와 반품 여부를 확인한 뒤 해당 고객의 이전 구매 품목에 맞춰 재입고 소식을 1회 전달한다. 30일 내 복귀율 향상이 목표다.
- **검증**　고객 단위 무작위 미발송 대조군과 비교한다. 발송비·반품·원가를 뺀 고객당 이익이 늘지 않거나 수신 거부가 증가하면 확대하지 않는다. 계절성 주문인지 이전 연도 이력도 확인한다.

### 2. VIP의 구매 기회를 지킨다

- **근거**　VIP는 642명(14.8%)으로 총구매액 £5,340,905.05를 기록했다. 최근 구매 경과일 중앙값은 9일이다.
- **실행**　자주 산 품목이 다시 들어오면 VIP 일부에 먼저 알림을 보내 품절에 따른 구매 이탈을 줄인다.
- **검증**　재고·알림 발송·정상가 주문 기록으로 60일 고객당 이익과 재구매율을 무작위 대조군과 비교한다. 기존 주문 시점만 앞당겼다면 장기 이익은 늘지 않는다.

### 3. 최근 한 번 구매한 고객의 두 번째 주문을 돕는다

- **근거**　Recent single 365명의 R 중앙값은 25일, M 중앙값은 £248.08이다.
- **실행**　구매 품목과 함께 쓰는 보완재를 안내해 두 번째 주문으로 이어지는 비율을 높인다.
- **검증**　이전 구매 이력을 확보하고 발송 후 30일을 모두 관찰한 고객끼리 비교한다. 무작위 미발송군 대비 두 번째 주문 비율과 반품 차감 후 이익이 함께 개선되는지 확인한다.

세 제안은 검증할 가설이다. 고객별 구매 이력만으로 실제 캠페인 효과를 추정할 수 없다.
