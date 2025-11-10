#!/usr/bin/env python3
"""
Forecast API: receives attendance history and returns short-term forecasts.

Features / fixes:
- stricter pydantic validation (date -> date)
- frequency inference (daily/weekly/monthly)
- small-data fallback (repeat-last-value for < 4 samples)
- prediction intervals (yhat_lower/yhat_upper)
- clip negative predictions to 0
- periods query param
- better error handling & logging
- CORS enabled (in production restrict origins)
"""
from typing import List, Optional
from datetime import date, timedelta
import logging
import os

from fastapi import FastAPI, Query, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, conint
import pandas as pd

# Prophet import - may be "prophet" or "fbprophet" depending on install
try:
    from prophet import Prophet
except Exception:
    # fallback import name (older installation)
    from fbprophet import Prophet  # type: ignore

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("forecast_api")


class AttendanceRecord(BaseModel):
    date: date
    attendance: conint(ge=0)


class AttendanceHistory(BaseModel):
    records: List[AttendanceRecord]


app = FastAPI(title="Qrky Forecast API", version="0.1.0")

# CORS: in production restrict allow_origins
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def infer_frequency(ds_series: pd.Series) -> str:
    """
    Infer frequency string for Prophet.make_future_dataframe
    Returns 'D', 'W' or 'M'
    """
    if len(ds_series) < 2:
        return "W"
    deltas = ds_series.sort_values().diff().dropna().dt.days.abs()
    if deltas.empty:
        return "W"
    med = deltas.median()
    if med <= 1.5:
        return "D"
    if 6 <= med <= 8:
        return "W"
    return "M"


@app.post("/api/forecasts/attendance")
async def forecast_attendance(history: AttendanceHistory, periods: int = Query(6, ge=1, le=52)):
    """
    Accepts:
      { records: [{ date: "YYYY-MM-DD", attendance: 23 }, ...] }
    Query params:
      periods=6 (how many future periods to forecast)

    Returns:
      { labels: [...], predicted: [...], lower: [...], upper: [...] }
    """
    # Build DataFrame
    try:
        if not history.records:
            return {"labels": [], "predicted": [], "lower": [], "upper": []}

        df = pd.DataFrame([r.dict() for r in history.records])
        df["ds"] = pd.to_datetime(df["date"])
        df["y"] = df["attendance"].astype(float)
        df = df.sort_values("ds").reset_index(drop=True)
    except Exception as e:
        logger.exception("Failed to parse input data")
        raise HTTPException(status_code=400, detail=f"Invalid input: {e}")

    if df["ds"].isna().any():
        raise HTTPException(status_code=400, detail="One or more dates could not be parsed.")
    if df["y"].isna().any():
        raise HTTPException(status_code=400, detail="One or more attendance values are invalid.")

    # Handle very small datasets: fall back to repeating last value to avoid Prophet overfitting/failing
    if len(df) < 4:
        last_date = df["ds"].max()
        freq = infer_frequency(df["ds"])
        if freq == "W":
            delta = timedelta(weeks=1)
            fmt = "%b %d"
        elif freq == "D":
            delta = timedelta(days=1)
            fmt = "%b %d"
        else:
            delta = timedelta(days=30)
            fmt = "%b %Y"

        labels = []
        preds = []
        lowers = []
        uppers = []
        last_value = int(round(float(df["y"].iloc[-1])))
        next_date = last_date + delta
        for _ in range(periods):
            labels.append(next_date.strftime(fmt))
            preds.append(last_value)
            lowers.append(last_value)
            uppers.append(last_value)
            next_date += delta
        return {"labels": labels, "predicted": preds, "lower": lowers, "upper": uppers}

    # Use Prophet for reasonable-sized data
    freq = infer_frequency(df["ds"])
    model = Prophet(daily_seasonality=False, weekly_seasonality=False, yearly_seasonality=True)
    # Add weekly/daily seasonality when appropriate
    if freq in ("D", "W"):
        model.add_seasonality(name="weekly", period=7, fourier_order=3)
    if freq == "D":
        model.add_seasonality(name="daily", period=1, fourier_order=3)

    try:
        model.fit(df[["ds", "y"]])
    except Exception as e:
        logger.exception("Prophet model fitting failed")
        raise HTTPException(status_code=500, detail=f"Model fitting failed: {e}")

    try:
        future = model.make_future_dataframe(periods=periods, freq=freq)
    except Exception:
        # fallback to weekly
        future = model.make_future_dataframe(periods=periods, freq="W")

    forecast = model.predict(future)

    last_actual = df["ds"].max()
    preds = forecast[forecast["ds"] > last_actual].head(periods)
    if len(preds) < periods:
        preds = forecast.tail(periods)

    if freq == "M":
        labels = preds["ds"].dt.strftime("%b %Y").tolist()
    else:
        labels = preds["ds"].dt.strftime("%b %d").tolist()

    pred_values = preds["yhat"].round().astype(int).clip(lower=0).tolist()
    lower_values = preds["yhat_lower"].round().astype(int).clip(lower=0).tolist()
    upper_values = preds["yhat_upper"].round().astype(int).clip(lower=0).tolist()

    return {"labels": labels, "predicted": pred_values, "lower": lower_values, "upper": upper_values}