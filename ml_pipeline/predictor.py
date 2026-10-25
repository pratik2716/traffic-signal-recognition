"""
Traffic Signal & Sign Inference Engine.

Performs fast Classical Machine Learning inference with:
- Model selection (Random Forest, SVM, k-NN)
- Dynamic feature extraction (HOG + Color + LBP)
- Explainable visual outputs (HOG gradient map, Canny edge map, HSV distribution)
- Actionable traffic intelligence and recommended vehicle control decisions
"""

import os
import sys
import json
import time
import base64
import io
import numpy as np
import cv2
from PIL import Image
import joblib

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from ml_pipeline.feature_extractor import TrafficFeatureExtractor


class TrafficSignalPredictor:
    def __init__(self, models_dir="models"):
        self.models_dir = models_dir
        self.extractor = TrafficFeatureExtractor()

        # Load scalers, encoders, and metadata
        self.scaler = joblib.load(os.path.join(models_dir, "scaler.joblib"))
        self.label_encoder = joblib.load(os.path.join(models_dir, "label_encoder.joblib"))

        with open(os.path.join(models_dir, "class_names.json"), "r", encoding="utf-8") as f:
            self.class_names = json.load(f)

        with open(os.path.join(models_dir, "class_metadata.json"), "r", encoding="utf-8") as f:
            self.class_metadata = json.load(f)

        # Cache models in memory
        self.models = {
            "rf": joblib.load(os.path.join(models_dir, "random_forest_model.joblib")),
            "svm": joblib.load(os.path.join(models_dir, "svm_model.joblib")),
            "knn": joblib.load(os.path.join(models_dir, "knn_model.joblib"))
        }

        # Model display labels
        self.model_labels = {
            "rf": "Random Forest (Default)",
            "svm": "Support Vector Machine (RBF)",
            "knn": "K-Nearest Neighbors"
        }

    def _mat_to_base64_png(self, img_array, is_rgb=True):
        """
        Encodes a numpy image array to base64 PNG data URL.
        """
        if img_array is None:
            return None
        
        # Normalize if floating point
        if img_array.dtype in [np.float32, np.float64]:
            norm_img = np.clip(img_array * 255.0, 0, 255).astype(np.uint8)
        else:
            norm_img = img_array.astype(np.uint8)

        # Convert to BGR for cv2 imencode
        if len(norm_img.shape) == 2:
            encoded_img = norm_img
        elif is_rgb:
            encoded_img = cv2.cvtColor(norm_img, cv2.COLOR_RGB2BGR)
        else:
            encoded_img = norm_img

        success, buffer = cv2.imencode('.png', encoded_img)
        if not success:
            return None
        b64_str = base64.b64encode(buffer).decode('utf-8')
        return f"data:image/png;base64,{b64_str}"

    def decode_input_image(self, img_input):
        """
        Parses filepath, bytes, base64 data URL, or PIL Image into RGB numpy array.
        """
        if isinstance(img_input, str):
            if img_input.startswith("data:image"):
                # Base64 data URL (e.g. from webcam canvas)
                header, encoded = img_input.split(",", 1)
                img_data = base64.b64decode(encoded)
                pil_img = Image.open(io.BytesIO(img_data)).convert("RGB")
                return np.array(pil_img)
            elif os.path.exists(img_input):
                img = cv2.imread(img_input)
                if img is None:
                    raise ValueError(f"Could not read image file: {img_input}")
                return cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
            else:
                raise ValueError(f"Invalid string image path/URL: {img_input[:30]}...")
        elif isinstance(img_input, bytes):
            pil_img = Image.open(io.BytesIO(img_input)).convert("RGB")
            return np.array(pil_img)
        elif isinstance(img_input, Image.Image):
            return np.array(img_input.convert("RGB"))
        elif isinstance(img_input, np.ndarray):
            return img_input
        else:
            raise TypeError(f"Unsupported image input type: {type(img_input)}")

    def predict(self, img_input, model_key="rf", explain=True):
        """
        Executes classical ML inference on image.
        Returns comprehensive prediction dictionary.
        """
        t_start = time.perf_counter()

        if model_key not in self.models:
            model_key = "rf"
        active_model = self.models[model_key]

        # 1. Decode image
        raw_rgb = self.decode_input_image(img_input)

        # 2. Extract features and visual explanations
        feat_vector, vis_dict = self.extractor.extract_features(raw_rgb, visualize=True)

        # 3. Scale feature vector
        feat_scaled = self.scaler.transform([feat_vector])

        # 4. Predict probabilities
        probabilities = active_model.predict_proba(feat_scaled)[0]
        pred_idx = int(np.argmax(probabilities))
        pred_label = self.label_encoder.inverse_transform([pred_idx])[0]
        confidence = float(probabilities[pred_idx])

        # 5. Top-3 predictions
        top_indices = np.argsort(probabilities)[::-1][:3]
        top_predictions = []
        for idx in top_indices:
            name = self.label_encoder.inverse_transform([idx])[0]
            top_predictions.append({
                "class_name": name,
                "display_name": name.replace('_', ' '),
                "probability": float(probabilities[idx]),
                "confidence_pct": f"{probabilities[idx] * 100:.1f}%"
            })

        # 6. Lookup action and regulatory semantics
        meta = self.class_metadata.get(pred_label, {
            "type": "general",
            "action": "EXERCISE NORMAL DRIVING CAUTION",
            "desc": pred_label.replace('_', ' '),
            "color": "#3b82f6"
        })

        t_end = time.perf_counter()
        latency_ms = (t_end - t_start) * 1000.0

        result = {
            "predicted_class": pred_label,
            "display_name": pred_label.replace('_', ' '),
            "confidence": confidence,
            "confidence_pct": f"{confidence * 100:.1f}%",
            "type": meta.get("type", "sign"),
            "action": meta.get("action", "PROCEED WITH CAUTION"),
            "description": meta.get("desc", ""),
            "theme_color": meta.get("color", "#3b82f6"),
            "model_key": model_key,
            "model_name": self.model_labels.get(model_key, model_key),
            "latency_ms": round(latency_ms, 2),
            "top_predictions": top_predictions
        }

        # 7. Add visual explanations if requested
        if explain and vis_dict:
            result["visualizations"] = {
                "preprocessed_b64": self._mat_to_base64_png(vis_dict["preprocessed"]),
                "hog_map_b64": self._mat_to_base64_png(vis_dict["hog_image"]),
                "edges_b64": self._mat_to_base64_png(vis_dict["edges"], is_rgb=False),
                "feature_dimension": vis_dict["feature_dim"]
            }

        return result


# Self-test block
if __name__ == "__main__":
    predictor = TrafficSignalPredictor()
    test_sample = "data/samples/Red_Signal.jpg"
    if os.path.exists(test_sample):
        res = predictor.predict(test_sample, model_key="rf")
        print("\n--- INFERENCE RESULT ---")
        print(f"Sample: {test_sample}")
        print(f"Predicted Class: {res['display_name']} ({res['confidence_pct']})")
        print(f"Action: {res['action']}")
        print(f"Latency: {res['latency_ms']} ms")
        print(f"Visualizations ready: {list(res.get('visualizations', {}).keys())}")
