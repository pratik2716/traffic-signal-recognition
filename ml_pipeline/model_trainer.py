"""
Classical Machine Learning Model Training & Evaluation Engine
for Traffic Signal & Sign Recognition.

Trains and evaluates:
1. Support Vector Machine (SVM with RBF kernel & calibrated probabilities)
2. Random Forest Classifier (Ensemble decision trees)
3. K-Nearest Neighbors (k-NN distance-weighted)

Saves trained weights, scaler, confusion matrix plots, and classification reports.
"""

import os
import sys
import json
import time

# Ensure project root is in sys.path
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import seaborn as sns
import joblib

from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler, LabelEncoder
from sklearn.svm import SVC
from sklearn.ensemble import RandomForestClassifier
from sklearn.neighbors import KNeighborsClassifier
from sklearn.metrics import classification_report, confusion_matrix, accuracy_score

from ml_pipeline.feature_extractor import TrafficFeatureExtractor
from ml_pipeline.dataset_generator import CLASSES



def load_dataset_and_extract_features(dataset_dir="data/dataset"):
    """
    Scans dataset directories, loads images, and extracts combined ML features.
    """
    extractor = TrafficFeatureExtractor()
    features_list = []
    labels_list = []
    image_paths = []

    classes = [d for d in os.listdir(dataset_dir) if os.path.isdir(os.path.join(dataset_dir, d))]
    classes.sort()

    print(f"Loading dataset from: {dataset_dir}")
    print(f"Discovered {len(classes)} classes: {classes}")

    start_time = time.time()
    for class_idx, class_name in enumerate(classes):
        class_folder = os.path.join(dataset_dir, class_name)
        img_files = [f for f in os.listdir(class_folder) if f.lower().endswith(('.jpg', '.jpeg', '.png'))]
        print(f"[{class_idx+1}/{len(classes)}] Extracting HOG + Color + LBP for {class_name} ({len(img_files)} images)...")

        for img_name in img_files:
            img_path = os.path.join(class_folder, img_name)
            try:
                feat = extractor.extract_features(img_path, visualize=False)
                features_list.append(feat)
                labels_list.append(class_name)
                image_paths.append(img_path)
            except Exception as e:
                print(f"Error processing {img_path}: {e}")

    total_time = time.time() - start_time
    X = np.array(features_list, dtype=np.float32)
    y = np.array(labels_list)

    print(f"\nFeature extraction completed in {total_time:.2f}s.")
    print(f"Feature matrix X shape: {X.shape}")
    print(f"Label vector y shape: {y.shape}")
    return X, y, classes


def train_and_evaluate(dataset_dir="data/dataset", output_dir="models"):
    """
    Main training routine for Classical Machine Learning models.
    """
    os.makedirs(output_dir, exist_ok=True)

    # 1. Feature extraction
    X, y_raw, class_names = load_dataset_and_extract_features(dataset_dir)

    # 2. Encode labels
    label_encoder = LabelEncoder()
    y = label_encoder.fit_transform(y_raw)

    # 3. Train-Test Split (80% Train, 20% Test, Stratified)
    X_train, X_test, y_train, y_test = train_test_split(
        X, y,
        test_size=0.20,
        random_state=42,
        stratify=y
    )

    print(f"\nTraining set size: {X_train.shape[0]} samples")
    print(f"Testing set size: {X_test.shape[0]} samples")

    # 4. Feature Scaling (StandardScaler)
    scaler = StandardScaler()
    X_train_scaled = scaler.fit_transform(X_train)
    X_test_scaled = scaler.transform(X_test)

    # 5. Model Definitions
    models_to_train = {
        "svm": {
            "name": "Support Vector Machine (RBF Kernel)",
            "estimator": SVC(C=10.0, kernel='rbf', gamma='scale', probability=True, random_state=42)
        },
        "random_forest": {
            "name": "Random Forest Classifier",
            "estimator": RandomForestClassifier(n_estimators=150, max_depth=16, random_state=42, n_jobs=-1)
        },
        "knn": {
            "name": "K-Nearest Neighbors (k=5)",
            "estimator": KNeighborsClassifier(n_neighbors=5, weights='distance')
        }
    }

    comparison_results = {}
    best_acc = 0.0
    best_model_key = None

    print("\n" + "="*50)
    print("TRAINING & BENCHMARKING MACHINE LEARNING MODELS")
    print("="*50)

    for key, model_info in models_to_train.items():
        name = model_info["name"]
        clf = model_info["estimator"]

        print(f"\n--> Training {name}...")
        t0 = time.time()
        clf.fit(X_train_scaled, y_train)
        train_time = time.time() - t0

        t1 = time.time()
        y_pred = clf.predict(X_test_scaled)
        eval_time = time.time() - t1

        acc = accuracy_score(y_test, y_pred)
        latency_per_sample_ms = (eval_time / len(X_test)) * 1000.0

        print(f"    Completed in {train_time:.2f}s | Accuracy: {acc:.4%} | Latency: {latency_per_sample_ms:.2f}ms/sample")

        # Save individual model
        model_path = os.path.join(output_dir, f"{key}_model.joblib")
        joblib.dump(clf, model_path)

        # Get classification report dict
        rep = classification_report(
            y_test, y_pred,
            labels=list(range(len(class_names))),
            target_names=class_names,
            output_dict=True,
            zero_division=0
        )

        comparison_results[key] = {
            "name": name,
            "accuracy": float(acc),
            "macro_f1": float(rep["macro avg"]["f1-score"]),
            "weighted_f1": float(rep["weighted avg"]["f1-score"]),
            "train_time_sec": float(round(train_time, 2)),
            "eval_latency_ms": float(round(latency_per_sample_ms, 2)),
            "model_path": model_path
        }

        if acc > best_acc:
            best_acc = acc
            best_model_key = key
            best_predictions = y_pred

    print("\n" + "="*50)
    print("FINAL BENCHMARK COMPARISON:")
    for k, res in comparison_results.items():
        print(f"  {res['name']}: Accuracy = {res['accuracy']:.2%}, F1 = {res['weighted_f1']:.4f}, Latency = {res['eval_latency_ms']} ms")
    print(f"Top Performer: {comparison_results[best_model_key]['name']} ({best_acc:.2%})")
    print("="*50)

    # 6. Generate Confusion Matrix for Best Model
    cm = confusion_matrix(y_test, best_predictions)
    plt.figure(figsize=(11, 9))
    sns.heatmap(
        cm, annot=True, fmt='d', cmap='Blues',
        xticklabels=[c.replace('_', ' ') for c in class_names],
        yticklabels=[c.replace('_', ' ') for c in class_names]
    )
    plt.title(f"Confusion Matrix - {comparison_results[best_model_key]['name']} (Acc: {best_acc:.2%})", fontsize=14, fontweight='bold', pad=15)
    plt.xlabel("Predicted Class", fontsize=12, labelpad=10)
    plt.ylabel("Ground Truth Class", fontsize=12, labelpad=10)
    plt.xticks(rotation=45, ha='right', fontsize=9)
    plt.yticks(rotation=0, fontsize=9)
    plt.tight_layout()
    cm_plot_path = os.path.join(output_dir, "confusion_matrix.png")
    plt.savefig(cm_plot_path, dpi=200)
    plt.close()
    print(f"Saved confusion matrix visualization to: {cm_plot_path}")

    # 7. Save Transformer, Metadata & Metrics
    scaler_path = os.path.join(output_dir, "scaler.joblib")
    joblib.dump(scaler, scaler_path)

    encoder_path = os.path.join(output_dir, "label_encoder.joblib")
    joblib.dump(label_encoder, encoder_path)

    with open(os.path.join(output_dir, "class_names.json"), "w", encoding="utf-8") as f:
        json.dump(class_names, f, indent=2)

    with open(os.path.join(output_dir, "class_metadata.json"), "w", encoding="utf-8") as f:
        json.dump(CLASSES, f, indent=2)

    with open(os.path.join(output_dir, "model_comparison.json"), "w", encoding="utf-8") as f:
        json.dump(comparison_results, f, indent=2)

    full_report = classification_report(
        y_test, best_predictions,
        labels=list(range(len(class_names))),
        target_names=class_names,
        output_dict=True,
        zero_division=0
    )
    with open(os.path.join(output_dir, "classification_report.json"), "w", encoding="utf-8") as f:
        json.dump(full_report, f, indent=2)

    print(f"\nAll models and transformers successfully saved in '{output_dir}'.")
    return comparison_results


if __name__ == "__main__":
    train_and_evaluate()
