import joblib
import pandas as pd
import numpy as np

# Charger le modèle et le scaler une seule fois au démarrage de l'API (pour être performant)
model = joblib.load('models/anomaly_detector_model.pkl')
scaler = joblib.load('models/scaler.pkl')

def predict_performance_anomaly(data: dict):
    """
    Prend un dictionnaire contenant les 9 métriques du test et retourne la prédiction.
    """
    # 1. Convertir en DataFrame
    df_new = pd.DataFrame([data])
    
    # 2. Normaliser avec le scaler entraîné
    X_scaled = scaler.transform(df_new)
    
    # 3. Prédire (0 = Normal, 1 = Anomalie)
    prediction = int(model.predict(X_scaled)[0])
    probability = float(model.predict_proba(X_scaled)[0][prediction]) * 100
    
    return {
        "is_anomaly": prediction,
        "status": "ANOMALIE" if prediction == 1 else "NORMAL",
        "confidence_score": round(probability, 2)
    }