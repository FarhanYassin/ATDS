# app/detection/model.py
# Modul untuk Isolation Forest ML model
"""
Isolation Forest Model
======================
Implementasi Isolation Forest untuk anomaly detection.
Model ini belajar corak normal dan mengesan request yang menyimpang.
"""

import os
import joblib
import numpy as np
import pandas as pd
from datetime import datetime
from typing import Optional, Tuple, Dict, Any, List
from sklearn.ensemble import IsolationForest
from sklearn.preprocessing import StandardScaler
from pathlib import Path

from app.config import settings


class IsolationForestModel:
    """
    Wrapper class untuk Isolation Forest model.
    Menyediakan interface untuk training, prediction, dan persistence.
    """
    
    def __init__(
        self,
        contamination: float = 0.1,
        n_estimators: int = 100,
        random_state: int = 42
    ):
        """
        Inisialisasi model.
        
        Args:
            contamination: Jangkaan peratusan anomali dalam data (0.0 - 0.5)
            n_estimators: Bilangan trees dalam forest
            random_state: Seed untuk reproducibility
        """
        self.contamination = contamination
        self.n_estimators = n_estimators
        self.random_state = random_state
        
        # Model dan scaler akan dicipta semasa training
        self.model: Optional[IsolationForest] = None
        self.scaler: Optional[StandardScaler] = None
        
        # Metadata
        self.is_trained = False
        self.training_date: Optional[str] = None
        self.feature_names: List[str] = []
        self.training_samples: int = 0
    
    def train(
        self, 
        X: pd.DataFrame,
        feature_names: Optional[List[str]] = None
    ) -> Dict[str, Any]:
        """
        Train model dengan data features.
        
        Args:
            X: DataFrame atau array dengan features
            feature_names: Senarai nama features (optional)
            
        Returns:
            Dictionary dengan training results
        """
        # Validate input
        if len(X) < 10:
            raise ValueError("Perlukan sekurang-kurangnya 10 samples untuk training")
        
        # Simpan feature names
        if feature_names:
            self.feature_names = feature_names
        elif isinstance(X, pd.DataFrame):
            self.feature_names = X.columns.tolist()
        
        # Convert ke numpy array jika perlu
        X_array = X.values if isinstance(X, pd.DataFrame) else np.array(X)
        
        # Handle NaN values
        X_array = np.nan_to_num(X_array, nan=0.0)
        
        # Inisialisasi dan fit scaler
        self.scaler = StandardScaler()
        X_scaled = self.scaler.fit_transform(X_array)
        
        # Inisialisasi dan train Isolation Forest
        self.model = IsolationForest(
            contamination=self.contamination,
            n_estimators=self.n_estimators,
            random_state=self.random_state,
            n_jobs=-1  # Guna semua CPU cores
        )
        
        self.model.fit(X_scaled)
        
        # Update metadata
        self.is_trained = True
        self.training_date = datetime.now().isoformat()
        self.training_samples = len(X_array)
        
        # Dapatkan predictions untuk evaluate
        predictions = self.model.predict(X_scaled)
        anomaly_count = np.sum(predictions == -1)
        
        return {
            "status": "success",
            "training_samples": self.training_samples,
            "anomaly_count_in_training": int(anomaly_count),
            "anomaly_percentage": round(anomaly_count / len(X_array) * 100, 2),
            "training_date": self.training_date,
            "feature_count": len(self.feature_names)
        }
    
    def predict(self, X: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
        """
        Buat prediction untuk data baru.
        
        Args:
            X: Features untuk prediction
            
        Returns:
            Tuple of (predictions, anomaly_scores)
            - predictions: 1 untuk normal, -1 untuk anomaly
            - anomaly_scores: Skor anomali (lebih negatif = lebih anomalous)
        """
        if not self.is_trained or self.model is None or self.scaler is None:
            raise ValueError("Model belum dilatih. Sila train model terlebih dahulu.")
        
        # Handle NaN values
        X = np.nan_to_num(X, nan=0.0)
        
        # Scale features
        X_scaled = self.scaler.transform(X)
        
        # Get predictions dan scores
        predictions = self.model.predict(X_scaled)
        anomaly_scores = self.model.decision_function(X_scaled)
        
        return predictions, anomaly_scores
    
    def predict_proba(self, X: np.ndarray) -> float:
        """
        Dapatkan probability-like score untuk satu sample.
        
        Args:
            X: Single sample features (1D atau 2D array)
            
        Returns:
            Anomaly score (lebih negatif = lebih anomalous)
        """
        if X.ndim == 1:
            X = X.reshape(1, -1)
        
        _, scores = self.predict(X)
        return float(scores[0])
    
    def is_anomaly(self, X: np.ndarray, threshold: Optional[float] = None) -> bool:
        """
        Check sama ada sample adalah anomaly.
        
        Args:
            X: Single sample features
            threshold: Custom threshold (default: guna settings)
            
        Returns:
            True jika anomaly, False jika normal
        """
        threshold = threshold or settings.anomaly_threshold
        score = self.predict_proba(X)
        return score < threshold
    
    def save(self, path: Optional[str] = None):
        """
        Simpan model ke fail.
        
        Args:
            path: Path untuk simpan model (default: guna settings)
        """
        if not self.is_trained:
            raise ValueError("Tiada model untuk disimpan. Sila train terlebih dahulu.")
        
        path = path or settings.model_path
        model_path = Path(path)
        
        # Cipta folder jika perlu
        model_path.parent.mkdir(parents=True, exist_ok=True)
        
        # Simpan semua komponen dalam satu fail
        model_data = {
            'model': self.model,
            'scaler': self.scaler,
            'metadata': {
                'is_trained': self.is_trained,
                'training_date': self.training_date,
                'feature_names': self.feature_names,
                'training_samples': self.training_samples,
                'contamination': self.contamination,
                'n_estimators': self.n_estimators
            }
        }
        
        joblib.dump(model_data, model_path)
        print(f"[Model] Saved to {model_path}")
    
    def load(self, path: Optional[str] = None) -> bool:
        """
        Load model dari fail.
        
        Args:
            path: Path ke model file (default: guna settings)
            
        Returns:
            True jika berjaya load, False jika fail load
        """
        path = path or settings.model_path
        model_path = Path(path)
        
        if not model_path.exists():
            print(f"[Model] File not found: {model_path}")
            return False
        
        try:
            model_data = joblib.load(model_path)
            
            self.model = model_data['model']
            self.scaler = model_data['scaler']
            
            metadata = model_data['metadata']
            self.is_trained = metadata['is_trained']
            self.training_date = metadata['training_date']
            self.feature_names = metadata['feature_names']
            self.training_samples = metadata['training_samples']
            self.contamination = metadata['contamination']
            self.n_estimators = metadata['n_estimators']
            
            print(f"[Model] Loaded from {model_path}")
            return True
            
        except Exception as e:
            print(f"[Model] Error loading: {str(e)}")
            return False
    
    def get_status(self) -> Dict[str, Any]:
        """
        Dapatkan status model semasa.
        
        Returns:
            Dictionary dengan status information
        """
        return {
            "is_trained": self.is_trained,
            "training_date": self.training_date,
            "training_samples": self.training_samples,
            "feature_count": len(self.feature_names),
            "feature_names": self.feature_names,
            "contamination": self.contamination,
            "n_estimators": self.n_estimators
        }


# Singleton instance untuk global access
isolation_forest_model = IsolationForestModel()
