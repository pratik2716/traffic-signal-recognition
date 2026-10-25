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

    def test_06_normal_road_background_rejection(self):
        """Verify normal road scenes without signals/signs predict Normal_Road_No_Sign and NOT signals."""
        road_sample = "data/samples/Normal_Road_No_Sign.jpg"
        self.assertTrue(os.path.exists(road_sample), f"Road sample missing: {road_sample}")

        result = self.predictor.predict(road_sample, model_key="rf")
        self.assertEqual(result["predicted_class"], "Normal_Road_No_Sign",
                         f"Normal road should predict Normal_Road_No_Sign, got: {result['predicted_class']}")
        self.assertNotIn("Signal", result["predicted_class"])
        self.assertIn("NORMAL ROADWAY", result["action"].upper())
        print(f"[PASS] Open-set background test passed (Correctly identified: {result['display_name']} - {result['confidence_pct']}).")

    def test_07_indian_traffic_encyclopedia_and_gallery(self):
        """Verify 35+ classes, gallery elements, and law encyclopedia modal."""
        from ml_pipeline.dataset_generator import CLASSES as INDIAN_SIGNS_METADATA
        self.assertGreaterEqual(len(INDIAN_SIGNS_METADATA), 35, "Expected at least 35 Indian sign/signal classes")
        self.assertGreaterEqual(len(self.predictor.class_metadata), 35, "Predictor metadata should have >= 35 classes")

        response = self.app_client.get('/')
        self.assertEqual(response.status_code, 200)
        html = response.get_data(as_text=True)

        self.assertIn('id="signDetailModal"', html)
        self.assertIn('id="gallerySearchInput"', html)
        self.assertIn('id="galleryFilterPills"', html)
        self.assertIn('id="btnOpenSignModal"', html)
        self.assertIn('data-filter="signal"', html)
        self.assertIn('data-filter="mandatory"', html)
        self.assertIn('data-filter="cautionary"', html)
        self.assertIn('data-filter="informatory"', html)
        print(f"[PASS] Indian Sign Encyclopedia and Gallery verified ({len(INDIAN_SIGNS_METADATA)} metadata classes present).")

    def test_08_scene_with_visible_signs_detection(self):
        """Verify that road scenes containing visible signs (e.g. Indian_Road_Test_Scene.jpg) detect the sign."""
        scene_sample = "data/samples/Indian_Road_Test_Scene.jpg"
        self.assertTrue(os.path.exists(scene_sample), f"Scene sample missing: {scene_sample}")

        result = self.predictor.predict(scene_sample, model_key="rf")
        # Must detect a sign (NOT Normal_Road_No_Sign) because prominent signs exist in this scene!
        self.assertNotEqual(result["predicted_class"], "Normal_Road_No_Sign",
                            "Should detect visible traffic sign in scene, not plain road")
        self.assertIn(result["predicted_class"], ["Pedestrian_Crossing", "Men_At_Work", "Speed_Limit_40", "Right_Turn_Prohibited"])
        print(f"[PASS] Visible roadside sign detection verified (Detected: {result['display_name']} - {result['confidence_pct']}).")

    def test_09_admin_multi_junction_and_gallery_crud(self):
        """Verify Admin multi-junction control, absence of prediction logs table, and gallery CRUD."""
        # 1. Login
        self.app_client.post('/admin/login', data={'username': 'admin', 'password': 'admin'})

        # 2. Check dashboard HTML
        admin_resp = self.app_client.get('/admin')
        self.assertEqual(admin_resp.status_code, 200)
        admin_html = admin_resp.get_data(as_text=True)

        # Prediction logs table must NOT be shown on admin dashboard
        self.assertNotIn('id="logsTableBody"', admin_html)
        self.assertNotIn('Audit trail of all images processed', admin_html)

        # Multi-junction controls must be present
        self.assertIn('jcard-JN-MAIN', admin_html)
        self.assertIn('jcard-JN-EXPRESS', admin_html)
        self.assertIn('jcard-JN-TECH', admin_html)
        self.assertIn('jcard-JN-HERITAGE', admin_html)
        self.assertIn('btnCityEmergency', admin_html)
        self.assertIn('addSignModal', admin_html)
        self.assertIn('btnAdminHome', admin_html)

        # 3. Test citywide all-red override
        city_halt_resp = self.app_client.post('/admin/api/signals/override', json={'action': 'emergency_all_city'})
        self.assertEqual(city_halt_resp.status_code, 200)
        halt_data = json.loads(city_halt_resp.get_data(as_text=True))
        self.assertTrue(all(j["emergency_mode"] == 1 for j in halt_data["junctions"]))

        # 4. Test citywide auto sync restoration
        city_auto_resp = self.app_client.post('/admin/api/signals/override', json={'action': 'auto_all_city'})
        self.assertEqual(city_auto_resp.status_code, 200)
        auto_data = json.loads(city_auto_resp.get_data(as_text=True))
        self.assertTrue(all(j["mode"] == "AUTO" for j in auto_data["junctions"]))

        # 5. Test gallery delete API
        gallery_items = db.get_all_gallery_items()
        initial_count = len(gallery_items)
        if initial_count > 0:
            test_item = gallery_items[0]
            del_resp = self.app_client.post(f'/admin/api/gallery/delete/{test_item["id"]}')
            self.assertEqual(del_resp.status_code, 200)
            self.assertEqual(len(db.get_all_gallery_items()), initial_count - 1)
            # Re-insert the item back so gallery remains complete
            db.add_gallery_item(
                filename=test_item["filename"],
                class_key=test_item["class_key"],
                display_name=test_item["display_name"],
                hindi_name=test_item["hindi_name"],
                category=test_item["category"],
                action=test_item["action"],
                meaning=test_item["meaning"],
                penalty=test_item["penalty"],
                irc_code=test_item["irc_code"],
                mva_section=test_item["mva_section"],
                shape=test_item["shape"],
                color=test_item["color"]
            )

        print("[PASS] Admin multi-junction controls and gallery management verified.")


if __name__ == '__main__':
    unittest.main()
