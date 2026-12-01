"""
Traffic Signal & Sign Inference Engine.

Performs fast Classical Machine Learning inference with:
- Model selection (Random Forest, SVM, k-NN)
- Dynamic feature extraction (HOG + Color + LBP)
- Chromatic sign prescience check & open-set confidence gating
  (Prevents plain roads from false triggering signals/signs)
- Comprehensive Indian Motor Vehicles Act & IRC:67 regulatory metadata
- Explainable visual outputs (HOG gradient map, Canny edge map, HSV distribution)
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
        if img_array is None:
            return None
        
        if img_array.dtype in [np.float32, np.float64]:
            norm_img = np.clip(img_array * 255.0, 0, 255).astype(np.uint8)
        else:
            norm_img = img_array.astype(np.uint8)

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
        if isinstance(img_input, str):
            if img_input.startswith("data:image"):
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

    def check_sign_chroma(self, img_rgb):
        """
        Analyzes HSV color saturation and edge profiles to determine
        if an authentic sign or illuminated signal exists in the field of view.
        Prevents barren roads/asphalt from triggering false positive signals.
        """
        hsv = cv2.cvtColor(img_rgb, cv2.COLOR_RGB2HSV)
        h, s, v = cv2.split(hsv)
        
        # Red / Amber / Green / Blue saturated pigments
        mask_red = ((h <= 12) | (h >= 162)) & (s > 60) & (v > 55)
        mask_amber = (h >= 15) & (h <= 38) & (s > 65) & (v > 65)
        mask_green = (h >= 40) & (h <= 95) & (s > 55) & (v > 55)
        mask_blue = (h >= 98) & (h <= 135) & (s > 65) & (v > 55)
        
        total_pixels = img_rgb.shape[0] * img_rgb.shape[1]
        chroma_pixels = np.sum(mask_red | mask_amber | mask_green | mask_blue)
        return float(chroma_pixels / (total_pixels + 1e-6))

    def is_human_dominant(self, img_rgb):
        """
        Detects prominent human skin tones (selfies, human faces, portraits)
        to reject out-of-distribution non-traffic images.
        Requires high skin saturation and significant central face coverage.
        """
        H, W = img_rgb.shape[:2]
        hsv = cv2.cvtColor(img_rgb, cv2.COLOR_RGB2HSV)
        h, s, v = cv2.split(hsv)
        ycrcb = cv2.cvtColor(img_rgb, cv2.COLOR_RGB2YCrCb)
        y, cr, cb = cv2.split(ycrcb)
        skin_mask = (
            (h >= 0) & (h <= 25) & (s >= 55) & (s <= 180) & (v >= 65) &
            (cr >= 135) & (cr <= 175) & (cb >= 85) & (cb <= 128)
        )
        skin_ratio = float(np.sum(skin_mask)) / (H * W + 1e-6)
        center_skin = skin_mask[int(H * 0.25):int(H * 0.75), int(W * 0.25):int(W * 0.75)]
        center_ratio = float(np.sum(center_skin)) / (center_skin.size + 1e-6)
        return skin_ratio > 0.32 or center_ratio > 0.40

    def _build_non_traffic_result(self, latency_ms, explain=True, vis_dict=None):
        """
        Builds standardized response when input is rejected as non-traffic.
        """
        meta = self.class_metadata.get("Non_Traffic_Image", {
            "category": "unrecognized",
            "display_name": "No Traffic Sign or Rule Detected",
            "marathi_name": "कोणतेही वाहतूक चिन्ह किंवा नियम आढळले नाही",
            "irc_code": "N/A - Non-Traffic Image",
            "mva_section": "Rule 119 CMV - Upload valid traffic sign or signal",
            "penalty": "N/A",
            "action": "UPLOAD VALID TRAFFIC SIGN OR ROAD SIGNAL",
            "meaning": "The provided image does not match any recognized Indian traffic sign, road marking, or signal. Please upload a clear photo of an official traffic sign or road signal.",
            "shape": "Irrelevant / Non-traffic",
            "color": "#64748b"
        })
        result = {
            "predicted_class": "Non_Traffic_Image",
            "display_name": meta.get("display_name", "No Traffic Sign or Rule Detected"),
            "marathi_name": meta.get("marathi_name", "कोणतेही वाहतूक चिन्ह किंवा नियम आढळले नाही"),
            "irc_code": meta.get("irc_code", "N/A"),
            "mva_section": meta.get("mva_section", "Rule 119"),
            "penalty": meta.get("penalty", "N/A"),
            "category": "unrecognized",
            "action": meta.get("action", "UPLOAD VALID TRAFFIC SIGN OR ROAD SIGNAL"),
            "meaning": meta.get("meaning", "The provided image does not match any recognized Indian traffic sign, road marking, or signal."),
            "shape": meta.get("shape", "Non-traffic"),
            "confidence": 0.0,
            "confidence_pct": "0.0%",
            "theme_color": "#64748b",
            "model_key": "rf",
            "model_name": "Traffic Signal Recognition AI",
            "latency_ms": round(latency_ms, 2),
            "top_predictions": [
                {
                    "class_name": "Non_Traffic_Image",
                    "display_name": meta.get("display_name", "No Traffic Sign or Rule Detected"),
                    "marathi_name": meta.get("marathi_name", "कोणतेही वाहतूक चिन्ह किंवा नियम आढळले नाही"),
                    "probability": 1.0,
                    "confidence_pct": "100%"
                }
            ]
        }
        if explain and vis_dict:
            result["visualizations"] = {
                "preprocessed_b64": self._mat_to_base64_png(vis_dict.get("preprocessed")),
                "hog_map_b64": self._mat_to_base64_png(vis_dict.get("hog_image")),
                "edges_b64": self._mat_to_base64_png(vis_dict.get("edges"), is_rgb=False),
                "feature_dimension": vis_dict.get("feature_dim", 1815)
            }
        return result

    def find_sign_rois(self, img_rgb):
        """
        Locates candidate traffic sign and signal bounding boxes in a road scene
        using color segmentation and morphological shape analysis.
        """
        H, W = img_rgb.shape[:2]
        hsv = cv2.cvtColor(img_rgb, cv2.COLOR_RGB2HSV)
        h, s, v = cv2.split(hsv)

        # Focused sign color masks (Yellow, Red, Blue, and bright Signal Green)
        mask_yellow = (h >= 14) & (h <= 36) & (s > 60) & (v > 70)
        mask_red = ((h <= 12) | (h >= 165)) & (s > 60) & (v > 60)
        mask_blue = (h >= 95) & (h <= 135) & (s > 60) & (v > 60)
        mask_green_signal = (h >= 70) & (h <= 95) & (s > 140) & (v > 120)

        combined = (mask_yellow | mask_red | mask_blue | mask_green_signal).astype(np.uint8) * 255
        kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (5, 5))
        closed = cv2.morphologyEx(combined, cv2.MORPH_CLOSE, kernel)

        contours, _ = cv2.findContours(closed, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        min_area = (H * W) * 0.0008
        candidates = []

        for c in contours:
            area = cv2.contourArea(c)
            if area > min_area:
                x, y, w, h_box = cv2.boundingRect(c)
                aspect = float(w) / float(h_box)
                if 0.45 <= aspect <= 2.2:
                    pad_w = int(w * 0.12)
                    pad_h = int(h_box * 0.12)
                    x1 = max(0, x - pad_w)
                    y1 = max(0, y - pad_h)
                    x2 = min(W, x + w + pad_w)
                    y2 = min(H, y + h_box + pad_h)
                    crop = img_rgb[y1:y2, x1:x2]
                    candidates.append((crop, x1, y1, x2 - x1, y2 - y1, area))

        # Sort candidate regions by area descending
        candidates.sort(key=lambda item: item[5], reverse=True)
        return candidates[:6]

    def predict(self, img_input, model_key="rf", explain=True):
        t_start = time.perf_counter()

        if model_key not in self.models:
            model_key = "rf"
        active_model = self.models[model_key]

        # 1. Decode image
        raw_rgb = self.decode_input_image(img_input)
        H, W = raw_rgb.shape[:2]

        # 1B. Rejection of human selfie / portrait
        if self.is_human_dominant(raw_rgb):
            full_feat, full_vis = self.extractor.extract_features(raw_rgb, visualize=True)
            latency_ms = (time.perf_counter() - t_start) * 1000.0
            return self._build_non_traffic_result(latency_ms=latency_ms, explain=explain, vis_dict=full_vis)

        # 1C. Rejection of blank / uniform / solid color non-traffic images
        gray_frame = cv2.cvtColor(raw_rgb, cv2.COLOR_RGB2GRAY)
        if float(np.var(gray_frame)) < 15.0:
            full_feat, full_vis = self.extractor.extract_features(raw_rgb, visualize=True)
            latency_ms = (time.perf_counter() - t_start) * 1000.0
            return self._build_non_traffic_result(latency_ms=latency_ms, explain=explain, vis_dict=full_vis)

        # 2. Evaluate full frame first
        full_feat, full_vis = self.extractor.extract_features(raw_rgb, visualize=True)
        full_scaled = self.scaler.transform([full_feat])
        full_probs = active_model.predict_proba(full_scaled)[0]
        full_top_idx = int(np.argmax(full_probs))
        full_label = self.label_encoder.inverse_transform([full_top_idx])[0]
        full_prob = float(full_probs[full_top_idx])

        # If full frame is a focused traffic sign or signal, recognize it immediately
        if full_label != "Normal_Road_No_Sign":
            pred_label = full_label
            raw_confidence = full_prob
            probabilities = full_probs
            vis_dict = full_vis
            p_top3_sum = sum(np.sort(probabilities)[::-1][:3]) + 1e-6
            confidence = min(0.98, max(0.48, raw_confidence / p_top3_sum))
        else:
            # 3. Full frame is road/uncertain; scan candidate sign ROIs in the scene
            best_candidate = None
            best_sign_prob = -1.0

            if H >= 120 and W >= 120:
                candidates = self.find_sign_rois(raw_rgb)
                for crop, cx, cy, cw, ch, carea in candidates:
                    aspect = float(cw) / float(ch)
                    if not (0.60 <= aspect <= 1.65):
                        continue
                    crop_chroma = self.check_sign_chroma(crop)
                    if crop_chroma < 0.025:
                        continue

                    cfeat, cvis = self.extractor.extract_features(crop, visualize=True)
                    cscaled = self.scaler.transform([cfeat])
                    cprobs = active_model.predict_proba(cscaled)[0]
                    ctop_idx = int(np.argmax(cprobs))
                    clabel = self.label_encoder.inverse_transform([ctop_idx])[0]
                    cprob = float(cprobs[ctop_idx])
                    sorted_cp = np.sort(cprobs)[::-1]
                    margin = sorted_cp[0] - sorted_cp[1]

                    if clabel != "Normal_Road_No_Sign" and cprob >= 0.25 and margin >= 0.08:
                        if cprob > best_sign_prob:
                            best_sign_prob = cprob
                            best_candidate = (clabel, cprob, cprobs, cvis, crop)

            if best_candidate is not None:
                pred_label, raw_confidence, probabilities, vis_dict, active_crop = best_candidate
                p_top3_sum = sum(np.sort(probabilities)[::-1][:3]) + 1e-6
                confidence = min(0.96, max(0.55, raw_confidence / p_top3_sum))
            else:
                # 4. Check if it is a genuine road scene (Normal_Road_No_Sign)
                hsv = cv2.cvtColor(raw_rgb, cv2.COLOR_RGB2HSV)
                s = hsv[:, :, 1]
                low_sat = float(np.mean(s < 70))

                if (full_label == "Normal_Road_No_Sign" and full_prob >= 0.22 and (low_sat >= 0.35 or full_prob >= 0.35)) or low_sat >= 0.65:
                    pred_label = "Normal_Road_No_Sign"
                    raw_confidence = full_prob
                    probabilities = full_probs
                    vis_dict = full_vis
                    confidence = min(0.96, max(0.70, raw_confidence * 2.8))
                else:
                    # Non-traffic image rejection
                    latency_ms = (time.perf_counter() - t_start) * 1000.0
                    return self._build_non_traffic_result(latency_ms=latency_ms, explain=explain, vis_dict=full_vis)

        # 6. Top-3 predictions
        top_indices = np.argsort(probabilities)[::-1][:3]
        top_predictions = []
        for idx in top_indices:
            name = self.label_encoder.inverse_transform([idx])[0]
            m = self.class_metadata.get(name, {})
            top_predictions.append({
                "class_name": name,
                "display_name": m.get("display_name", name.replace('_', ' ')),
                "marathi_name": m.get("marathi_name", ""),
                "probability": float(probabilities[idx]),
                "confidence_pct": f"{probabilities[idx] * 100:.1f}%"
            })

        # 7. Lookup rich Indian traffic law & IRC:67 metadata
        meta = self.class_metadata.get(pred_label, {
            "category": "general",
            "display_name": pred_label.replace('_', ' '),
            "marathi_name": "",
            "irc_code": "IRC:67",
            "mva_section": "Sec 119 MVA",
            "penalty": "Standard Road Discipline",
            "action": "EXERCISE CAUTION",
            "meaning": pred_label.replace('_', ' '),
            "shape": "Standard Indian Sign",
            "color": "#3b82f6"
        })

        t_end = time.perf_counter()
        latency_ms = (t_end - t_start) * 1000.0

        result = {
            "predicted_class": pred_label,
            "display_name": meta.get("display_name", pred_label.replace('_', ' ')),
            "marathi_name": meta.get("marathi_name", ""),
            "irc_code": meta.get("irc_code", "IRC:67"),
            "mva_section": meta.get("mva_section", "Sec 119 MVA"),
            "penalty": meta.get("penalty", "Standard"),
            "category": meta.get("category", "sign"),
            "action": meta.get("action", "PROCEED WITH CAUTION"),
            "meaning": meta.get("meaning", ""),
            "shape": meta.get("shape", ""),
            "confidence": confidence,
            "confidence_pct": f"{confidence * 100:.1f}%",
            "theme_color": meta.get("color", "#3b82f6"),
            "model_key": model_key,
            "model_name": self.model_labels.get(model_key, model_key),
            "latency_ms": round(latency_ms, 2),
            "top_predictions": top_predictions
        }

        # 8. Add visual explanations
        if explain and vis_dict:
            result["visualizations"] = {
                "preprocessed_b64": self._mat_to_base64_png(vis_dict["preprocessed"]),
                "hog_map_b64": self._mat_to_base64_png(vis_dict["hog_image"]),
                "edges_b64": self._mat_to_base64_png(vis_dict["edges"], is_rgb=False),
                "feature_dimension": vis_dict["feature_dim"]
            }

        return result
