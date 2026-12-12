# 데이터 출처

UCI Online Retail은 영국 온라인 소매업체의 2010년 12월 1일~2011년 12월 9일 거래 데이터다. 한 행은 주문에 담긴 상품 항목 한 줄이다. 원본은 541,909행과 8열이고 가격은 영국 파운드(GBP)로 기록돼 있다. 고객 번호와 상품명이 누락된 행 및 취소 전표가 포함된다.

| 파일 | 용도 |
|---|---|
| [online-retail.xlsx](raw/online-retail.xlsx) | UCI 배포 ZIP에서 추출한 원본 Excel. 파일명만 바꿨다. |
| [retail.csv.gz](retail.csv.gz) | 노트북 실행용 압축 CSV. 원본 행과 열을 유지하고 날짜와 코드의 저장 형식을 정리했다. 구매 필터는 실행 시 적용한다. |
| [categories.csv](categories.csv), [images.npz](images.npz) | 상품명 분류 규칙과 이미지 피처 계산용 배열. 출처와 처리 방식은 [프로젝트 설명](../README.md#데이터-선택과-한계)에 있다. |

| 원본 열 | 의미 |
|---|---|
| `InvoiceNo` | 주문 전표 번호. C로 시작하면 취소 전표다. |
| `StockCode` | 상품 코드 |
| `Description` | 상품명 |
| `Quantity` | 상품 수량 |
| `InvoiceDate` | 거래 일시 |
| `UnitPrice` | 상품 1개 가격(GBP) |
| `CustomerID` | 고객 식별 번호 |
| `Country` | 고객 국가 |

[UCI 데이터셋 페이지](https://archive.ics.uci.edu/dataset/352/online+retail) · [UCI 배포 ZIP](https://archive.ics.uci.edu/static/public/352/online+retail.zip)

Chen, D. (2015). *Online Retail* [Data set]. UCI Machine Learning Repository. [DOI 10.24432/C5BW33](https://doi.org/10.24432/C5BW33). 거래 데이터의 라이선스는 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)이다.
