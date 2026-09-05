from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from typing import List
import pandas as pd
import numpy as np
import mlflow
import joblib

from feature_engineering import create_derived_features


model = mlflow.pyfunc.load_model("docker_model")
feature_stats = joblib.load("feature_stats.pkl")
preprocessor = joblib.load("preprocessor.pkl")  

app = FastAPI(title="seoul_house_price_prediction")

NUM_COLS = ['arch_area', 'flr', 'year', 'arch_yr', 'ko_male', 'ko_female', 'for_male',
            'for_female', 'pop_by_house', 'age_mort_than_65', 'apt_age', 'apt_score']

OHE_COLS = ['cgg_cd', 'stdg_cd', 'dclr_se', 'quarter', 'foreigner_over_mean', 'over_65_over_mean']

FEATURES = NUM_COLS + OHE_COLS


class Input(BaseModel):
    cgg_cd: int = Field(..., description='자치구 코드 (예: 11680=강남구)')
    cgg_nm: str = Field(..., description='자치구 이름 (예: 강남구)')
    stdg_cd: int = Field(..., description='법정동 코드')
    dclr_se: str = Field(..., description='신고구분 (중개거래 또는 직거래)')
    arch_area: float = Field(..., gt=0, description='전용면적(㎡)')
    flr: float = Field(..., description='층')
    arch_yr: float = Field(..., description='건축연도')
    year: int = Field(..., description='거래연도')
    quarter: int = Field(..., ge=1, le=4, description='거래분기')
    ko_male: float = Field(..., description='내국인 남성 인구 (거래 년도 / 분기 시점)')
    ko_female: float = Field(..., description='내국인 여성 인구 (거래 년도 / 분기 시점)')
    for_male: float = Field(..., description='외국인 남성 인구')
    for_female: float = Field(..., description='외국인 여성 인구')
    pop_by_house: float = Field(..., description='가구당 인구')
    age_mort_than_65: float = Field(..., description='65세 이상 인구')


class BatchInput(BaseModel):
    features: List[Input]


@app.get("/")
def root():
    return {"message": "seoul house price Prediction API is running"}


def preprocess_input(features: List[Input]) -> pd.DataFrame:
    df = pd.DataFrame([f.model_dump() for f in features])
    df = create_derived_features(df, feature_stats)
    return df


@app.post("/predict/batch")
def predict_batch(batch: BatchInput):
    try:
        df = preprocess_input(batch.features)

        X = preprocessor.transform(df[FEATURES])

        preds_log = model.predict(X)
        preds = np.expm1(preds_log)  

        results = []
        for i in range(len(df)):
            results.append({
                "index": i,
                "house_price_man_won": round(float(preds[i]), 4)
            })

        return {"count": len(results), "results": results}

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"배치 예측 중 오류 발생: {str(e)}")