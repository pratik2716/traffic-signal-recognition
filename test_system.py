"""
Comprehensive Verification & Test Suite
for Traffic Signal Recognition System.

Checks line-by-line:
1. Feature extraction dimensions and visual matrices
2. Model loading & prediction output integrity
3. Database logging and junction states
4. Flask public endpoints (confirming absence of admin/login buttons)
5. Admin authentication, signal overrides, and log exports
"""

import os
import sys
import unittest
import json
import numpy as np

# Add project root to sys.path
PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

import database as db
from ml_pipeline.feature_extractor import TrafficFeatureExtractor
from ml_pipeline.predictor import TrafficSignalPredictor
from app import app


class TestTrafficSignalSystem(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.extractor = TrafficFeatureExtractor()
        cls.predictor = TrafficSignalPredictor()
        cls.app_client = app.test_client()
        app.testing = True

    def test_01_feature_extractor(self):
        """Verify HOG + Color + LBP feature extraction pipeline."""
        dummy_img = np.zeros((64, 64, 3), dtype=np.uint8)
        feats, vis = self.extractor.extract_features(dummy_img, visualize=True)
        
        self.assertEqual(len(feats), 1815, f"Expected 1815 features, got {len(feats)}")
        self.assertIn("preprocessed", vis)
        self.assertIn("hog_image", vis)
        self.assertIn("edges", vis)
        print("[PASS] Feature extraction test passed (Vector size: 1815).")

    def test_02_predictor_inference(self):
        """Verify classical ML predictor on real sample."""
        sample_path = "data/samples/Red_Signal.jpg"
        self.assertTrue(os.path.exists(sample_path), f"Sample missing: {sample_path}")
        
        result = self.predictor.predict(sample_path, model_key="rf")
        self.assertIn("predicted_class", result)
        self.assertIn("confidence", result)
        self.assertIn("action", result)
        self.assertIn("visualizations", result)
        self.assertGreater(result["confidence"], 0.4)
        print(f"[PASS] ML Inference test passed (Predicted: {result['display_name']} - {result['confidence_pct']}).")

    def test_03_database_and_junction_state(self):
        """Verify SQLite database, junction state, and prediction logging."""
        state = db.get_junction_state("JN-MAIN")
        self.assertIsNotNone(state)
        self.assertIn(state["north_south_state"], ["RED", "YELLOW", "GREEN"])

        log_id = db.log_prediction(
            client_ip="127.0.0.1",
            source="test_suite",
            image_name="test.jpg",
            predicted_class="Red_Signal",
            confidence=0.95,
            model_used="Random Forest",
            latency_ms=12.5,
            action="STOP IMMEDIATELY"
        )
        self.assertGreater(log_id, 0)
        logs = db.get_all_prediction_logs(limit=5)
        self.assertTrue(any(l["id"] == log_id for l in logs))
        print("[PASS] Database logging and junction state test passed.")

    def test_04_public_dashboard_no_admin_buttons(self):
        """Verify public index page has NO admin button and NO user login button."""
        response = self.app_client.get('/')
        self.assertEqual(response.status_code, 200)
        html = response.get_data(as_text=True)

        # Ensure no login or admin navigation buttons
        self.assertNotIn('href="/admin"', html)
        self.assertNotIn('href="/admin/login"', html)
        self.assertNotIn('id="adminLoginBtn"', html)
        self.assertNotIn('id="userLoginBtn"', html)
        self.assertIn("Central Hub Junction", html)
        print("[PASS] Public dashboard security verified (No admin or login buttons found).")

    def test_05_admin_authentication_and_override(self):
        """Verify admin login portal, protected session, and signal override API."""
        # 1. Unauthenticated access to /admin must redirect
        unauth_resp = self.app_client.get('/admin', follow_redirects=False)
        self.assertEqual(unauth_resp.status_code, 302)
        self.assertIn('/admin/login', unauth_resp.headers['Location'])

        # 2. Invalid login fails
        bad_login = self.app_client.post('/admin/login', data={'username': 'admin', 'password': 'wrongpassword'})
        self.assertIn('Invalid Admin credentials', bad_login.get_data(as_text=True))

        # 3. Valid login succeeds
        good_login = self.app_client.post('/admin/login', data={'username': 'admin', 'password': 'admin'}, follow_redirects=True)
        self.assertEqual(good_login.status_code, 200)
        self.assertIn('Traffic Management Authority', good_login.get_data(as_text=True))

        # 4. Signal override works in authenticated session
        override_resp = self.app_client.post('/admin/api/signals/override', json={'action': 'emergency_all_red'})
        self.assertEqual(override_resp.status_code, 200)
        data = json.loads(override_resp.get_data(as_text=True))
        self.assertEqual(data["signal"]["emergency_mode"], 1)
        self.assertEqual(data["signal"]["north_south_state"], "RED")
        self.assertEqual(data["signal"]["east_west_state"], "RED")

        # 5. Restore auto mode
        restore_resp = self.app_client.post('/admin/api/signals/override', json={'action': 'set_auto_mode'})
        self.assertEqual(restore_resp.status_code, 200)

        # 6. CSV Export works
        csv_resp = self.app_client.get('/admin/export/logs-csv')
        self.assertEqual(csv_resp.status_code, 200)
        self.assertIn('text/csv', csv_resp.headers['Content-Type'])
        print("[PASS] Admin authentication, signal handling, and export tests passed.")


if __name__ == '__main__':
    unittest.main()
