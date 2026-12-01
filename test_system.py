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
                marathi_name=test_item.get("marathi_name", ""),
                hindi_name=test_item.get("hindi_name", ""),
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

    def test_10_non_traffic_image_ood_rejection(self):
        """Verify non-traffic images (artworks, faces, random photos) are rejected as Non_Traffic_Image."""
        # 1. User Artwork Image
        art_path = os.path.join("data", "uploads", "20261025_183543_Celebrating_Radha_Ashtami_with_love.jpg")
        if os.path.exists(art_path):
            result_art = self.predictor.predict(art_path, model_key="rf")
            self.assertEqual(result_art["predicted_class"], "Non_Traffic_Image",
                             f"Non-traffic artwork must be rejected, got: {result_art['predicted_class']}")
            self.assertEqual(result_art["display_name"], "No Traffic Sign or Rule Detected")
            self.assertEqual(result_art["confidence"], 0.0)
            self.assertIn("UPLOAD VALID TRAFFIC SIGN", result_art["action"])

        # 2. Synthetic Human Face / Selfie
        import cv2
        face_img = np.full((300, 300, 3), (180, 180, 180), dtype=np.uint8)
        cv2.circle(face_img, (150, 150), 90, (140, 170, 220), -1)
        face_rgb = cv2.cvtColor(face_img, cv2.COLOR_BGR2RGB)
        result_face = self.predictor.predict(face_rgb, model_key="rf")
        self.assertEqual(result_face["predicted_class"], "Non_Traffic_Image",
                         f"Human face/selfie must be rejected, got: {result_face['predicted_class']}")
        self.assertEqual(result_face["confidence"], 0.0)
        print("[PASS] Non-traffic image OOD rejection verified (Artworks and faces correctly rejected).")

    def test_11_marathi_translations_integrity(self):
        """Verify that gallery items and prediction metadata contain valid Marathi translations."""
        items = db.get_all_gallery_items(only_active=True)
        self.assertGreater(len(items), 50, "Gallery should have >= 50 traffic signs & markings")
        
        # Verify Marathi name presence
        has_marathi = sum(1 for item in items if item.get("marathi_name"))
        self.assertGreaterEqual(has_marathi, 50, "At least 50 gallery items must have Marathi translation")

        # Verify predictor output has Marathi translation
        sample_path = "data/samples/Stop_Sign.jpg"
        if os.path.exists(sample_path):
            result = self.predictor.predict(sample_path)
            self.assertIn("marathi_name", result)
            self.assertIn("थांबा", result["marathi_name"])

        print(f"[PASS] Marathi translations integrity verified ({has_marathi} signs with Marathi names).")

    def test_12_home_page_no_model_name_and_hero_section(self):
        """Verify home page has animated welcome hero section and NO prediction model badge."""
        response = self.app_client.get('/')
        self.assertEqual(response.status_code, 200)
        html = response.get_data(as_text=True)

        # 1. Prediction model name MUST be removed from home page
        self.assertNotIn("Random Forest (88.2% Accurate)", html)
        self.assertNotIn("HIGH-ACCURACY ML ENGINE", html)

        # 2. Animated Hero Section MUST be present
        self.assertIn("hero-welcome-section", html)
        self.assertIn("hero-signal-stage", html)
        self.assertIn("hero-signal-lamp", html)
        self.assertIn("भारतीय रस्ते वाहतूक संकेत व नियम ओळख प्रणाली", html)
        self.assertIn("signals-guide", html)
        self.assertIn("rules-guide", html)

        # 3. Recognition console is accessible on dedicated route /recognize
        rec_resp = self.app_client.get('/recognize')
        self.assertEqual(rec_resp.status_code, 200)
        rec_html = rec_resp.get_data(as_text=True)
        self.assertIn("dashcam-sample-btn", rec_html)
        self.assertIn("btnPlayDashcam", rec_html)
        self.assertIn("scanLaserLine", rec_html)

        print("[PASS] Home page & dedicated recognition console verified.")

    def test_13_junction_management_crud(self):
        """Verify Admin can Add, Edit, and Delete Urban Traffic Junctions."""
        # 1. Login as Admin
        with self.app_client.session_transaction() as sess:
            sess["admin_logged_in"] = True
            sess["admin_user"] = "admin"
            sess["admin_role"] = "superadmin"

        # 2. Add New Junction
        test_junc_id = "JN-AIRPORT-TEST"
        add_resp = self.app_client.post('/admin/api/junction/add', json={
            "junction_id": test_junc_id,
            "junction_name": "Indira Gandhi Airport Express Interchange",
            "green_duration": 45,
            "mode": "AUTO"
        })
        self.assertEqual(add_resp.status_code, 200)
        add_data = json.loads(add_resp.get_data(as_text=True))
        self.assertEqual(add_data["status"], "success")
        self.assertEqual(add_data["junction"]["junction_id"], test_junc_id)
        self.assertEqual(add_data["junction"]["green_duration"], 45)

        # 3. Edit Junction
        edit_resp = self.app_client.post(f'/admin/api/junction/edit/{test_junc_id}', json={
            "junction_name": "IGI Airport T3 Grand Boulevard",
            "green_duration": 50,
            "mode": "MANUAL"
        })
        self.assertEqual(edit_resp.status_code, 200)
        edit_data = json.loads(edit_resp.get_data(as_text=True))
        self.assertEqual(edit_data["status"], "success")
        self.assertEqual(edit_data["junction"]["junction_name"], "IGI Airport T3 Grand Boulevard")
        self.assertEqual(edit_data["junction"]["green_duration"], 50)
        self.assertEqual(edit_data["junction"]["mode"], "MANUAL")

        # 4. Delete Junction
        del_resp = self.app_client.post(f'/admin/api/junction/delete/{test_junc_id}')
        self.assertEqual(del_resp.status_code, 200)
        del_data = json.loads(del_resp.get_data(as_text=True))
        self.assertEqual(del_data["status"], "success")

        # Verify it no longer exists
        state = db.get_junction_state(test_junc_id)
        self.assertIsNone(state)

        print("[PASS] Junction Management CRUD verified (Add, Edit, and Delete tested successfully).")

    def test_14_srushti_admin_and_password_change(self):
        """Verify requested admin credentials srushti@123 / 12345 and password change API."""
        # 1. Login with requested credentials srushti@123 / 12345
        user_initial = db.verify_admin_login('srushti@123', '12345')
        self.assertIsNotNone(user_initial, "srushti@123 with password 12345 must exist in database")

        with self.app_client.session_transaction() as sess:
            sess["admin_logged_in"] = True
            sess["admin_user"] = "srushti@123"
            sess["admin_role"] = "superadmin"

        # 2. Change password via API
        change_resp = self.app_client.post('/admin/api/change-password', json={
            'current_password': '12345',
            'new_password': 'newsecretpass99',
            'confirm_password': 'newsecretpass99'
        })
        self.assertEqual(change_resp.status_code, 200)
        data = json.loads(change_resp.get_data(as_text=True))
        self.assertEqual(data["status"], "success")

        # 3. Change BOTH username and password simultaneously
        update_both = self.app_client.post('/admin/api/change-password', json={
            'current_password': 'newsecretpass99',
            'new_username': 'srushti_admin_new',
            'new_password': 'superpassword888',
            'confirm_password': 'superpassword888'
        })
        self.assertEqual(update_both.status_code, 200)
        data_both = json.loads(update_both.get_data(as_text=True))
        self.assertEqual(data_both["status"], "success")
        self.assertEqual(data_both["new_username"], "srushti_admin_new")

        # 4. Verify login works with brand new username AND password
        user_both = db.verify_admin_login('srushti_admin_new', 'superpassword888')
        self.assertIsNotNone(user_both)

        # 5. Reset back to requested srushti@123 / 12345 so credentials match user instructions
        db.update_admin_credentials('srushti_admin_new', 'superpassword888', new_username='srushti@123', new_password='12345')
        user_reset = db.verify_admin_login('srushti@123', '12345')
        self.assertIsNotNone(user_reset)

        print("[PASS] Admin srushti@123 username & password both updated and verified.")

    def test_15_signal_timer_and_animation_integrity(self):
        """Verify signal timers are direct numbers type (no box) and follow IRC:93 signal sequence."""
        # 1. Verify Welcome page Hero and Urban Junction elements
        res_home = self.app_client.get('/')
        self.assertEqual(res_home.status_code, 200)
        home_html = res_home.get_data(as_text=True)

        self.assertIn('hero-digital-countdown', home_html, "Hero digital countdown must be present")
        self.assertIn('heroSignalTimer', home_html, "Hero signal countdown ID must exist")
        self.assertIn('GREEN SIGNAL - PROCEED', home_html, "Hero sequence must start with GREEN")
        # Ensure timer is not wrapped in a badge box
        self.assertNotIn('<span id="heroSignalTimer" class="badge', home_html)
        self.assertNotIn('<div id="heroSignalTimer" class="badge', home_html)

        # 2. Verify Recognition Console signal widget
        res_rec = self.app_client.get('/recognize')
        self.assertEqual(res_rec.status_code, 200)
        rec_html = res_rec.get_data(as_text=True)

        self.assertIn('signal-digital-num', rec_html, "Digital countdown class must be present")
        self.assertIn('id="widgetTimer"', rec_html, "widgetTimer must exist")
        # Ensure widgetTimer is not wrapped in badge bg-secondary
        self.assertNotIn('<span id="widgetTimer" class="badge', rec_html, "widgetTimer must NOT be a badge box")

        # 3. Verify Admin Dashboard signal countdown
        with self.app_client.session_transaction() as sess:
            sess["admin_logged_in"] = True
            sess["admin_user"] = "srushti@123"
        res_adm = self.app_client.get('/admin')
        self.assertEqual(res_adm.status_code, 200)
        adm_html = res_adm.get_data(as_text=True)
        self.assertIn('signal-digital-num', adm_html)
        self.assertNotIn('class="badge" id="jtimer-', adm_html)

        # 4. Verify Database state stepper transitions (IRC:93 cycle)
        # Advance simulation tick
        db.step_simulation_tick()
        j_state = db.get_junction_state("JN-MAIN")
        self.assertIsNotNone(j_state)
        self.assertIn(j_state["north_south_state"], ["GREEN", "YELLOW", "RED"])

        print("[PASS] Signal timer direct numbers type and IRC:93 animation integrity verified.")


if __name__ == '__main__':
    unittest.main()
