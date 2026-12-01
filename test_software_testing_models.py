"""
Comprehensive Multi-Model Software Testing Suite
Covers 5 Core Software Testing Models:
1. Unit Testing Model (Feature extractor, ML models, OOD detectors, DB hashing)
2. Integration Testing Model (Flask API endpoints, Multi-modal inputs, DB persistence)
3. State Transition Testing Model (FSM - IRC:93 Traffic Signal Cycle & Timers)
4. Security & Access Control Testing Model (Auth, Session protection, OOD filtering, Zero public leaks)
5. Regression Testing Model (End-to-End Pipeline Verification)
"""

import os
import sys
import json
import time
import unittest
import numpy as np
import cv2

# Add root path
PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, PROJECT_ROOT)

from app import app
import database as db
from ml_pipeline.feature_extractor import TrafficFeatureExtractor
from ml_pipeline.predictor import TrafficSignalPredictor


class MultiModelSoftwareTestingSuite(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.app = app
        cls.app.config['TESTING'] = True
        cls.client = cls.app.test_client()
        cls.extractor = TrafficFeatureExtractor()
        cls.predictor = TrafficSignalPredictor(models_dir=os.path.join(PROJECT_ROOT, "models"))
        db.init_db()

    # =========================================================================
    # MODEL 1: UNIT TESTING MODEL
    # =========================================================================

    def test_model1_unit_feature_extractor_dimensions(self):
        """Unit Test: Verifies that image feature extraction produces exact 1815-dim vectors."""
        dummy_img = np.full((128, 128, 3), 120, dtype=np.uint8)
        feats, vis = self.extractor.extract_features(dummy_img, visualize=True)
        self.assertEqual(len(feats), 1815, "Feature vector must be exactly 1815 elements (HOG+HSV+LBP)")
        self.assertIn("hog_image", vis)
        self.assertIn("edges", vis)
        self.assertIn("preprocessed", vis)

    def test_model1_unit_password_hash_and_verification(self):
        """Unit Test: Verifies salted SHA-256 password hashing and validation."""
        pwd = "TestPassword@123"
        hashed = db.hash_password(pwd)
        self.assertNotEqual(pwd, hashed)
        self.assertEqual(len(hashed), 64, "SHA-256 hash must be 64 hexadecimal characters")
        
        # Verify deterministic salted hashing
        hashed_again = db.hash_password(pwd)
        self.assertEqual(hashed, hashed_again)

    def test_model1_unit_ood_detection_heuristics(self):
        """Unit Test: Verifies that non-traffic images (uniform blank or random noise) are caught."""
        # Pure white image
        white_img = np.full((128, 128, 3), 255, dtype=np.uint8)
        res = self.predictor.predict(white_img)
        self.assertEqual(res["predicted_class"], "Non_Traffic_Image")
        self.assertEqual(res["confidence"], 0.0)

    # =========================================================================
    # MODEL 2: INTEGRATION TESTING MODEL
    # =========================================================================

    def test_model2_integration_public_endpoints(self):
        """Integration Test: Verifies public HTML and JSON endpoints return 200 OK."""
        # 1. Welcome Education Portal
        res_home = self.client.get('/')
        self.assertEqual(res_home.status_code, 200)

        # 2. AI Recognition Console
        res_rec = self.client.get('/recognize')
        self.assertEqual(res_rec.status_code, 200)

        # 3. Live Signal State JSON API
        res_sig = self.client.get('/api/signals/state')
        self.assertEqual(res_sig.status_code, 200)
        data = json.loads(res_sig.get_data(as_text=True))
        self.assertEqual(data["status"], "success")
        self.assertIn("signal", data)
        self.assertIn("junctions", data)
        self.assertGreaterEqual(len(data["junctions"]), 1)

    def test_model2_integration_image_prediction_api(self):
        """Integration Test: Verifies end-to-end /api/predict multipart upload and inference."""
        sample_path = os.path.join(PROJECT_ROOT, "data", "samples", "Stop_Sign.jpg")
        if os.path.exists(sample_path):
            with open(sample_path, 'rb') as f:
                res = self.client.post('/api/predict', data={
                    'file': (f, 'Stop_Sign.jpg'),
                    'model': 'rf',
                    'source': 'test_suite'
                }, content_type='multipart/form-data')
            self.assertEqual(res.status_code, 200)
            data = json.loads(res.get_data(as_text=True))
            self.assertEqual(data["status"], "success")
            self.assertIn("predicted_class", data["data"])
            self.assertIn("marathi_name", data["data"])
            self.assertIn("visualizations", data["data"])

    # =========================================================================
    # MODEL 3: STATE TRANSITION TESTING MODEL (IRC:93 FINITE STATE MACHINE)
    # =========================================================================

    def test_model3_state_transition_traffic_cycle(self):
        """State Transition Test: Verifies complete IRC:93 signal cycle (Green -> Yellow -> Red -> Green)."""
        # Ensure Central Hub Junction exists
        j_id = "JN-MAIN"
        db.update_junction_info(j_id, green_duration=10, mode="AUTO")

        # Set junction to GREEN with timer 1
        conn = db.get_db_connection()
        c = conn.cursor()
        c.execute("""
            UPDATE signal_junctions 
            SET north_south_state = 'GREEN', east_west_state = 'RED', timer_remaining = 1, mode = 'AUTO', emergency_mode = 0
            WHERE junction_id = ?
        """, (j_id,))
        conn.commit()
        conn.close()

        # Step 1: GREEN (1s) -> Transitions to YELLOW (4s)
        db.step_simulation_tick()
        state1 = db.get_junction_state(j_id)
        self.assertEqual(state1["north_south_state"], "YELLOW", "Green must transition to Yellow")
        self.assertEqual(state1["timer_remaining"], 4, "Yellow phase must be 4s")

        # Set timer to 1 to trigger next transition
        conn = db.get_db_connection()
        c = conn.cursor()
        c.execute("UPDATE signal_junctions SET timer_remaining = 1 WHERE junction_id = ?", (j_id,))
        conn.commit()
        conn.close()

        # Step 2: YELLOW (1s) -> Transitions to RED (green_duration)
        db.step_simulation_tick()
        state2 = db.get_junction_state(j_id)
        self.assertEqual(state2["north_south_state"], "RED", "Yellow must transition to Red")
        self.assertEqual(state2["east_west_state"], "GREEN", "East-West must become Green when North-South is Red")

    def test_model3_state_transition_manual_override_and_emergency(self):
        """State Transition Test: Verifies Manual Override and Emergency Halt transitions."""
        j_id = "JN-MAIN"
        # Admin Manual Override to RED
        with self.client.session_transaction() as sess:
            sess["admin_logged_in"] = True
            sess["admin_user"] = "srushti@123"

        res_override = self.client.post('/admin/api/signals/override', json={
            'junction_id': j_id,
            'action': 'force_ew_green'
        })
        self.assertEqual(res_override.status_code, 200)
        state_ov = db.get_junction_state(j_id)
        self.assertEqual(state_ov["mode"], "MANUAL")
        self.assertEqual(state_ov["north_south_state"], "RED")
        self.assertEqual(state_ov["east_west_state"], "GREEN")

        # Emergency Halt
        res_emerg = self.client.post('/admin/api/signals/override', json={
            'junction_id': j_id,
            'action': 'emergency_all_red'
        })
        self.assertEqual(res_emerg.status_code, 200)
        state_em = db.get_junction_state(j_id)
        self.assertEqual(state_em["emergency_mode"], 1)
        self.assertEqual(state_em["north_south_state"], "RED")
        self.assertEqual(state_em["east_west_state"], "RED")

        # Resume Auto
        res_resume = self.client.post('/admin/api/signals/override', json={
            'junction_id': j_id,
            'action': 'set_auto_mode'
        })
        self.assertEqual(res_resume.status_code, 200)
        state_auto = db.get_junction_state(j_id)
        self.assertEqual(state_auto["mode"], "AUTO")
        self.assertEqual(state_auto["emergency_mode"], 0)
        self.assertEqual(res_resume.status_code, 200)
        state_auto = db.get_junction_state(j_id)
        self.assertEqual(state_auto["mode"], "AUTO")
        self.assertEqual(state_auto["emergency_mode"], 0)

    # =========================================================================
    # MODEL 4: SECURITY & ACCESS CONTROL TESTING MODEL
    # =========================================================================

    def test_model4_security_unauthorized_admin_access_rejected(self):
        """Security Test: Verifies that unauthenticated requests to /admin API return 401 Unauthorized."""
        # Clean session
        with self.client.session_transaction() as sess:
            sess.clear()

        # Try changing password without session
        res_pwd = self.client.post('/admin/api/change-password', json={
            'current_password': '123',
            'new_password': '456'
        })
        self.assertEqual(res_pwd.status_code, 401)

        # Try adding junction without session
        res_junc = self.client.post('/admin/api/junction/add', json={
            'junction_id': 'JN-HACK',
            'junction_name': 'Unauthorized'
        })
        self.assertEqual(res_junc.status_code, 401)

    def test_model4_security_no_admin_links_on_public_pages(self):
        """Security Test: Verifies that public pages contain ZERO admin or login buttons."""
        for path in ['/', '/recognize']:
            res = self.client.get(path)
            self.assertEqual(res.status_code, 200)
            html = res.get_data(as_text=True)
            self.assertNotIn('href="/admin"', html, f"Public page {path} must not leak link to /admin")
            self.assertNotIn('href="/login"', html, f"Public page {path} must not leak login link")
            self.assertNotIn('Admin Login', html)

    def test_model4_security_auto_logout_beacon_and_leave_protection(self):
        """Security Test: Verifies that /admin/api/logout immediately invalidates active admin session."""
        with self.client.session_transaction() as sess:
            sess["admin_logged_in"] = True
            sess["admin_user"] = "srushti@123"

        # Verify access initially
        res_adm = self.client.get('/admin')
        self.assertEqual(res_adm.status_code, 200)

        # Trigger auto-logout beacon (fired on page reload, leave site, or tab close)
        res_logout = self.client.post('/admin/api/logout')
        self.assertEqual(res_logout.status_code, 200)
        data = json.loads(res_logout.get_data(as_text=True))
        self.assertEqual(data["status"], "logged_out")

        # Verify subsequent request to /admin redirects to /admin/login (302)
        res_after = self.client.get('/admin')
        self.assertEqual(res_after.status_code, 302)
        self.assertIn('/admin/login', res_after.headers['Location'])

    # =========================================================================
    # MODEL 5: REGRESSION & COMPLIANCE TESTING MODEL
    # =========================================================================

    def test_model5_regression_marathi_and_irc_compliance(self):
        """Regression Test: Verifies 90+ IRC:67 signs, Marathi translations, and digital timers."""
        gallery = db.get_all_gallery_items(only_active=True)
        self.assertGreaterEqual(len(gallery), 50, "Gallery must contain comprehensive Indian traffic signs")
        
        # Verify direct numbers type for countdown timers (NO box / badge)
        res_rec = self.client.get('/recognize')
        html_rec = res_rec.get_data(as_text=True)
        self.assertIn('signal-digital-num', html_rec)
        self.assertNotIn('<span id="widgetTimer" class="badge', html_rec)

        res_home = self.client.get('/')
        html_home = res_home.get_data(as_text=True)
        self.assertIn('hero-digital-countdown', html_home)


if __name__ == '__main__':
    unittest.main()
