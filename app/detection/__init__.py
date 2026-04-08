# app/detection/__init__.py
# Modul untuk ML-based threat detection
"""
Detection Module
================
Modul ini menguruskan pengesanan ancaman menggunakan Machine Learning.
Menggunakan Isolation Forest untuk anomaly detection.
"""

from .features import FeatureExtractor
from .model import IsolationForestModel
from .detector import ThreatDetector

__all__ = ["FeatureExtractor", "IsolationForestModel", "ThreatDetector"]
