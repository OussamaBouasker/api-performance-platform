from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from services.ml_service import predict_performance_anomaly

router = APIRouter()

# Définir le schéma des données attendues par l'API
class TestMetrics(BaseModel):
    number_of_users: int
    spawn_rate: int
    duration: int
    average_response_time: float
    throughput: float
    total_requests: int
    load_intensity: float
    requests_per_ms: float
    calculated_failure_rate: float

@router.post("/predict-anomaly")
def predict_anomaly(metrics: TestMetrics):
    try:
        # Convertir le modèle Pydantic en dictionnaire
        data_dict = metrics.dict()
        
        # Appeler la fonction de prédiction
        result = predict_performance_anomaly(data_dict)
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))