"""
Script para crear modelos placeholder para desarrollo.
Ejecutar: python -m app.ml.create_models
"""

import os
import joblib
import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.preprocessing import StandardScaler


def create_placeholder_models():
    """
    Crea archivos model.pkl y scaler.pkl placeholder.
    En producción, estos serían reemplazados por modelos entrenados.
    """
    print("Creando modelos placeholder...")
    
    # Crear directorio si no existe
    ml_dir = os.path.join(os.path.dirname(__file__))
    os.makedirs(ml_dir, exist_ok=True)
    
    # Crear datos de entrenamiento sintéticos
    # Features: [epss_mm, tapse_mm, vd_vi_ratio]
    X_train = np.array([
        [8, 25, 0.4],    # Normal
        [10, 22, 0.5],   # Normal
        [12, 20, 0.6],   # Borderline
        [15, 18, 0.7],   # Borderline
        [18, 16, 0.8],   # Abnormal
        [20, 15, 0.9],   # Abnormal
        [25, 12, 1.0],   # High risk
        [30, 10, 1.2],   # High risk
        [7, 28, 0.35],   # Very normal
        [9, 24, 0.45],   # Normal
        [11, 21, 0.55],  # Normal
        [14, 19, 0.65],  # Borderline
        [16, 17, 0.75],  # Abnormal
        [19, 15, 0.85],  # Abnormal
        [22, 14, 0.95],  # High risk
    ])
    
    # Labels: 0 = normal, 1 = DVI
    y_train = np.array([
        0, 0, 0, 0, 1, 1, 1, 1,  # First 8
        0, 0, 0, 0, 1, 1, 1      # Remaining 7
    ])
    
    # Entrenar scaler
    scaler = StandardScaler()
    scaler.fit(X_train)
    
    # Entrenar modelo
    model = RandomForestClassifier(
        n_estimators=100,
        max_depth=5,
        random_state=42,
        class_weight='balanced'
    )
    model.fit(X_train, y_train)
    
    # Evaluar modelo (opcional)
    train_score = model.score(X_train, y_train)
    print(f"Precisión en entrenamiento: {train_score:.2%}")
    
    # Probar predicción
    test_case = np.array([[15, 18, 0.7]])
    prob = model.predict_proba(test_case)[0][1]
    print(f"Predicción de prueba (epss=15, tapse=18, vd_vi=0.7): {prob:.4f}")
    
    # Guardar modelos
    model_path = os.path.join(ml_dir, "model.pkl")
    scaler_path = os.path.join(ml_dir, "scaler.pkl")
    
    joblib.dump(model, model_path)
    joblib.dump(scaler, scaler_path)
    
    print(f"Modelo guardado en: {model_path}")
    print(f"Scaler guardado en: {scaler_path}")
    print("Modelos placeholder creados exitosamente!")


if __name__ == "__main__":
    create_placeholder_models()
