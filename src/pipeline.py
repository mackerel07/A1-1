"""UCI Online Retail · 원본 행, 상품 피처, 구매 행과 고객 표의 단위를 분리한다."""
from pathlib import Path
import numpy as np
import pandas as pd


class DataAnalyzer:
    """분석 한 건의 데이터와 그 결과를 함께 관리한다."""

    def __init__(self, data_path):
        self.data_path = Path(data_path)
        self.df = None

    def load_data(self):
        """CSV에 저장한 8개 원본 열을 읽고, 코드의 앞자리와 거래 시각을 보존한다."""
        self.df = pd.read_csv(
            self.data_path, parse_dates=['InvoiceDate'],
            dtype={'InvoiceNo': 'string', 'StockCode': 'string',
                   'CustomerID': 'string', 'Description': 'string', 'Country': 'category'}
        ).rename(columns={'InvoiceNo': 'order_id', 'StockCode': 'stock_code',
                          'Description': 'product_name', 'Quantity': 'qty',
                          'InvoiceDate': 'order_date', 'UnitPrice': 'price',
                          'CustomerID': 'customer_id', 'Country': 'country'})
        if not pd.api.types.is_datetime64_any_dtype(self.df.order_date):
            raise ValueError('거래 시각을 확인하세요.')
        return self.df

    @staticmethod
    def image_stats(gray):
        """(이미지, 세로, 가로) 배열에서 각 이미지의 픽셀 평균과 모집단 표준편차를 반환한다."""
        pixels = np.ascontiguousarray(gray, dtype=np.float32)
        if pixels.ndim != 3 or not pixels.size or not np.isfinite(pixels).all():
            raise ValueError('유한한 값의 (N,H,W) 배열이 필요합니다.')
        return pixels.mean(axis=(1, 2)), pixels.std(axis=(1, 2), ddof=0)

    def add_features(self, image_path=None, rules_path=None):
        """품목 아이콘과 실제 사진의 출처가 다르므로 별개의 열로 저장한다."""
        folder = self.data_path.parent
        rules = pd.read_csv(rules_path or folder / 'categories.csv', dtype='string')
        with np.load(image_path or folder / 'images.npz', allow_pickle=False) as data:
            rgba = data['rgba'].astype(np.float32) / 255
            # 흰 배경에 합성한 뒤 RGB를 밝기 한 값으로 바꾼다.
            alpha = rgba[..., 3:4]
            rgb = rgba[..., :3] * alpha + (1 - alpha)
            gray = 255 * (rgb @ np.array([.299, .587, .114], dtype=np.float32))
            means, stds = self.image_stats(gray)
            self.icons = pd.DataFrame({'image_mean': means, 'image_std': stds},
                                      index=data['keys'])
            photo_mean, photo_std = self.image_stats(data['photo_grid'])
            photos = pd.DataFrame({'photo_mean': photo_mean, 'photo_std': photo_std},
                                  index=data['photo_code'])
        if set(rules.code) != set(self.icons.index) or not rules.code.is_unique:
            raise ValueError('아이콘 코드와 분류표가 일치하지 않습니다.')
        df = self.df
        names = df.product_name.str.strip().str.upper().replace('', pd.NA)
        df['word_count'] = names.str.count(r'\S+').astype(float)
        # 상품명마다 한 번만 분류한다. 반복은 텍스트 규칙 구성에만 사용한다.
        unique = pd.Series(names.dropna().unique(), dtype='string')
        patterns = [unique.str.contains(r'\b(?:' + p + r')\b').to_numpy(dtype=bool)
                    for p in rules.pattern.iloc[:-1]]
        keys = np.select(patterns, rules.code.iloc[:-1].tolist(), default=rules.code.iloc[-1])
        df['image_code'] = names.map(pd.Series(keys, index=unique)).fillna(rules.code.iloc[-1])
        df['category'] = df.image_code.map(rules.set_index('code').category).astype('category')
        df['image_mean'] = df.image_code.map(self.icons.image_mean)
        df['image_std'] = df.image_code.map(self.icons.image_std)
        df['photo_mean'] = df.stock_code.map(photos.photo_mean)
        df['photo_std'] = df.stock_code.map(photos.photo_std)
        df['amount'] = df.price * df.qty
        return df

    def handle_missing_values(self, strategy='group_median', group_col='stock_code',
                              column='word_count'):
        """수치 피처의 빈칸만 채우고 보완 방법을 행마다 남긴다."""
        method = {'group_median': 'median', 'group_mean': 'mean'}.get(strategy)
        if method is None:
            raise ValueError('group_median 또는 group_mean을 지정하세요.')
        x = self.df[column]
        if not pd.api.types.is_numeric_dtype(x) or not x.notna().any():
            raise ValueError('관측값이 있는 수치 열이 필요합니다.')
        grouped = x.groupby(self.df[group_col], observed=True).transform(method)
        self.df[column + '_source'] = np.select(
            [x.notna(), grouped.notna()], ['observed', strategy], default='global_' + method)
        self.df[column] = x.astype(float).fillna(grouped).fillna(x.agg(method))
        return self.df

    def purchases(self, drop_duplicates=False):
        """식별 가능한 고객의 양수 상품 구매. 환불 차감 전 금액이다."""
        df = self.df
        keep = (df.customer_id.notna() & df.order_date.notna() & df.order_id.notna()
                & ~df.order_id.str.upper().str.startswith('C', na=False)
                & df.stock_code.str.match(r'^\d{5}[A-Za-z]*$', na=False)
                & df.qty.gt(0) & df.price.gt(0))
        valid = df.loc[keep].copy()
        if drop_duplicates:
            valid = valid.drop_duplicates(subset=list(df.columns[:8]))
        valid['amount'] = (valid.price * valid.qty).round(2)
        return valid

    def detect_outliers(self, column, threshold=1.5, frame=None):
        """Tukey 경계 밖을 표시한다. 원본 및 금액을 덮어쓰지 않는다."""
        x = (self.df if frame is None else frame)[column]
        if not np.isfinite(threshold) or threshold < 0 or not x.notna().any():
            raise ValueError('유효한 열과 0 이상의 배수가 필요합니다.')
        q1, q3 = x.quantile([.25, .75])
        iqr = q3 - q1
        lower, upper = q1 - threshold * iqr, q3 + threshold * iqr
        mask = (x < lower) | (x > upper)
        return pd.DataFrame({'before': x, 'flag': mask, 'after': x.clip(lower, upper)}), {
            'q1': q1, 'q3': q3, 'iqr': iqr, 'lower': lower, 'upper': upper}

    @staticmethod
    def describe(frame, columns):
        return frame[columns].describe().T.rename(columns={'50%': 'median',
                                                          '25%': 'Q1', '75%': 'Q3'})

    def calculate_rfm(self, customer_col='customer_id', date_col='order_date',
                      amount_col='amount', order_col='order_id', reference_date=None,
                      frame=None, quantiles=(.25, .50, .75)):
        """기준일 당일까지 집계한다. 같은 값에는 같은 점수를 부여한다."""
        sales = self.purchases() if frame is None else frame
        probs = np.asarray(quantiles, dtype=float)
        if probs.shape != (3,) or not np.all(np.diff(np.r_[0, probs, 1]) > 0):
            raise ValueError('0과 1 사이의 증가하는 경계 3개가 필요합니다.')
        day = pd.Timestamp(reference_date if reference_date is not None
                           else sales[date_col].max()).normalize()
        data = sales.loc[sales[date_col].dt.normalize() <= day].dropna(
            subset=[customer_col, order_col, amount_col]).copy()
        if data.empty:
            raise ValueError('기준일 이전 구매가 없습니다.')
        data['_pence'] = (data[amount_col] * 100).round().astype('int64')
        rfm = data.groupby(customer_col, observed=True).agg(
            last=(date_col, 'max'), F=(order_col, 'nunique'), M=('_pence', 'sum'))
        rfm['M'] = rfm.M / 100
        rfm['R'] = (day - rfm['last'].dt.normalize()).dt.days
        rfm = rfm[['R', 'F', 'M']]
        self.reference_date = day
        self.cutoffs = rfm.quantile(probs)
        for col in ('R', 'F', 'M'):
            # 정확히 경계인 값은 작은 값 구간에 둔다. R은 짧을수록 좋다.
            bucket = np.searchsorted(self.cutoffs[col], rfm[col], side='left')
            rfm[col + '_score'] = 4 - bucket if col == 'R' else 1 + bucket
        recent = rfm.R_score.ge(3)
        repeat = rfm.F.gt(1)
        rfm['segment'] = np.select(
            [recent & rfm.F_score.eq(4) & rfm.M_score.eq(4) & repeat,
             recent & repeat, recent, rfm.R_score.eq(1) & repeat, repeat],
            ['VIP', 'Active repeat', 'Recent single', 'At risk', 'Cooling repeat'],
            default='Older single')
        return rfm

    @staticmethod
    def segment_summary(rfm):
        g = rfm.groupby('segment').agg(customers=('R', 'size'), median_R=('R', 'median'),
                                      mean_F=('F', 'mean'), mean_M=('M', 'mean'),
                                      median_M=('M', 'median'), gross=('M', 'sum'))
        g['share_pct'] = g.gross / g.gross.sum() * 100
        return g.sort_values('gross', ascending=False)
