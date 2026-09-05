import pandas as pd

MANY_STATIONS_GU = ['은평구', '용산구', '강동구', '노원구', '영등포구', '마포구', '성동구',
                     '중구', '동작구', '서초구', '강서구', '송파구', '강남구']

STATION_COMPLEXITY_GU = ['성북구', '영등포구', '성동구', '종로구', '강서구', '동작구',
                          '서초구', '중구', '송파구', '강남구']

COMMERCIAL_MANY_GU = ['강동구', '구로구', '송파구', '서대문구', '서초구', '중랑구', '관악구',
                       '은평구', '마포구', '동대문구', '강서구', '강남구', '성북구', '영등포구']

TOUR_SPOT_MANY_GU = ['강남구', '용산구', '마포구', '중구', '종로구']

COMMERCIAL_AREA_BIG_GU = ['광진구', '동작구', '관악구', '금천구', '종로구', '송파구', '은평구',
                          '성북구', '양천구', '구로구', '용산구', '중랑구', '강서구', '도봉구']

SCORE_COLS_PARTIAL = ['many_stations', 'station_complex', 'commercial_many',
                       'tour_spot_many', 'commercial_area_big', 'flr_over_16']


def create_derived_features(df: pd.DataFrame, feature_stats: dict) -> pd.DataFrame:

    df = df.copy()

    df['many_stations'] = df['cgg_nm'].isin(MANY_STATIONS_GU).astype(int)
    df['station_complex'] = df['cgg_nm'].isin(STATION_COMPLEXITY_GU).astype(int)
    df['commercial_many'] = df['cgg_nm'].isin(COMMERCIAL_MANY_GU).astype(int)
    df['tour_spot_many'] = df['cgg_nm'].isin(TOUR_SPOT_MANY_GU).astype(int)
    df['commercial_area_big'] = df['cgg_nm'].isin(COMMERCIAL_AREA_BIG_GU).astype(int)

# 16층 이상인가? 
    df['flr_over_16'] = (df['flr'] > 16).astype(int)

# 거래일 기준 해당 아파트의 나이는?
    df['apt_age'] = df['year'] - df['arch_yr']

# 노인 비율이 높은 구인가? / 외국인 비율이 높은 구인가?
    df['foreigner_over_mean'] = df['cgg_cd'].isin(feature_stats['foreigner_over_mean_gu_list']).astype(int)
    df['over_65_over_mean'] = df['cgg_cd'].isin(feature_stats['over_65_gu_list']).astype(int)

# 집의 면적이 서울 시 평균 이상인가? 집의 나이가 서울 시 집 나이의 평균 이하인가?
    df['area_over_mean'] = (df['arch_area'] > feature_stats['area_mean']).astype(int)
    df['house_young'] = (df['apt_age'] < feature_stats['age_mean']).astype(int)

# 위에 파생변수들의 점수를 다 합친, 집 퀄리티 proxy
    score_cols = SCORE_COLS_PARTIAL + ['area_over_mean', 'house_young']
    df['apt_score'] = df[score_cols].sum(axis=1)

    return df