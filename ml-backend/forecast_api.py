from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import pandas as pd
from prophet import Prophet
import uvicorn

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Change this in production!
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class AttendanceRecord(BaseModel):
    date: str
    attendance: int

class AttendanceHistory(BaseModel):
    records: list[AttendanceRecord]

@app.post("/api/forecasts/attendance")
def forecast_attendance(history: AttendanceHistory):
    df = pd.DataFrame([r.dict() for r in history.records])
    if df.empty:
        return {"labels": [], "predicted": []}
    df['ds'] = pd.to_datetime(df['date'])
    df['y'] = df['attendance']

    # Prophet Forecast
    model = Prophet()
    model.fit(df[['ds', 'y']])
    future = model.make_future_dataframe(periods=6, freq='W')
    forecast = model.predict(future)

    last_actual = df['ds'].max()
    preds = forecast[forecast['ds'] > last_actual].head(6)
    labels = preds['ds'].dt.strftime('%b %d').tolist()
    pred_values = preds['yhat'].round().astype(int).tolist()

    return {"labels": labels, "predicted": pred_values}

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)