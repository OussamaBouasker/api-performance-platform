# from fastapi import FastAPI

# app = FastAPI(
#     title="AI Service - API Performance Platform",
#     version="1.0.0"
# )

# @app.get("/")
# def home():
#     return {
#         "message": "AI Service is running"
#     }


# @app.post("/analyze")
# def analyze(data: dict):
#     return {
#         "anomaly_detected": False,
#         "recommendation": "Performance normale",
#         "data_received": data
#     }


from fastapi import FastAPI
from routers.prediction_router import router as prediction_router

app = FastAPI(
    title="AI Service - API Performance Platform",
    version="1.0.0"
)

@app.get("/")
def home():
    return {
        "message": "AI Service is running"
    }

# Inclure le routeur de ML
app.include_router(prediction_router, prefix="/api", tags=["Machine Learning"])