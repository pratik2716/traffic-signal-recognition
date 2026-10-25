"""
Classical Machine Learning Feature Extraction Pipeline
for Traffic Signal & Sign Recognition.

Implements:
1. Histogram of Oriented Gradients (HOG) - captures shape, edge orientations, and contours.
2. Color Distribution & Spatial Zone Histograms (HSV) - captures signal light states & sign colors.
3. Local Binary Patterns (LBP) - captures surface texture patterns.
"""

import numpy as np
import cv2
from skimage.feature import hog, local_binary_pattern
from PIL import Image


class TrafficFeatureExtractor:
    def __init__(self, target_size=(64, 64)):
        self.target_size = target_size
        self.hog_orientations = 9
        self.hog_pixels_per_cell = (8, 8)
        self.hog_cells_per_block = (2, 2)
        self.lbp_points = 8
        self.lbp_radius = 1

    def preprocess(self, img_input):
        """
        Loads and standardizes an image to RGB, target dimensions,
        and applies illumination balancing (CLAHE on L channel).
        """
        if isinstance(img_input, str):
            # Read from file path
            img = cv2.imread(img_input)
            if img is None:
                raise ValueError(f"Could not read image from {img_input}")
            img_rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
        elif isinstance(img_input, Image.Image):
            img_rgb = np.array(img_input.convert("RGB"))
        elif isinstance(img_input, np.ndarray):
            if len(img_input.shape) == 2:
                img_rgb = cv2.cvtColor(img_input, cv2.COLOR_GRAY2RGB)
            elif img_input.shape[2] == 4:
                img_rgb = cv2.cvtColor(img_input, cv2.COLOR_RGBA2RGB)
            else:
                img_rgb = img_input.copy()
        else:
            raise TypeError(f"Unsupported image type: {type(img_input)}")

        # Resize to fixed standard size
        resized = cv2.resize(img_rgb, self.target_size, interpolation=cv2.INTER_AREA)

        # Enhance contrast with CLAHE in LAB color space
        lab = cv2.cvtColor(resized, cv2.COLOR_RGB2LAB)
        l, a, b = cv2.split(lab)
        clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(4, 4))
        l_eq = clahe.apply(l)
        enhanced_lab = cv2.merge((l_eq, a, b))
        enhanced_rgb = cv2.cvtColor(enhanced_lab, cv2.COLOR_LAB2RGB)

        return enhanced_rgb

    def extract_hog(self, img_rgb, visualize=False):
        """
        Extracts Histogram of Oriented Gradients (HOG) features.
        """
        # Convert to grayscale for gradient orientations
        gray = cv2.cvtColor(img_rgb, cv2.COLOR_RGB2GRAY)
        
        if visualize:
            features, hog_image = hog(
                gray,
                orientations=self.hog_orientations,
                pixels_per_cell=self.hog_pixels_per_cell,
                cells_per_block=self.hog_cells_per_block,
                visualize=True,
                block_norm='L2-Hys'
            )
            return features, hog_image
        else:
            features = hog(
                gray,
                orientations=self.hog_orientations,
                pixels_per_cell=self.hog_pixels_per_cell,
                cells_per_block=self.hog_cells_per_block,
                visualize=False,
                block_norm='L2-Hys'
            )
            return features

    def extract_color_features(self, img_rgb):
        """
        Extracts HSV color histograms and vertical spatial region color cues
        (essential for differentiating Red, Amber, Green traffic light positions).
        """
        hsv = cv2.cvtColor(img_rgb, cv2.COLOR_RGB2HSV)

        # Global HSV Histograms
        # H: 16 bins (0-180), S: 8 bins (0-256), V: 8 bins (0-256)
        hist_h = cv2.calcHist([hsv], [0], None, [16], [0, 180]).flatten()
        hist_s = cv2.calcHist([hsv], [1], None, [8], [0, 256]).flatten()
        hist_v = cv2.calcHist([hsv], [2], None, [8], [0, 256]).flatten()

        # Normalize histograms
        hist_h = hist_h / (hist_h.sum() + 1e-6)
        hist_s = hist_s / (hist_s.sum() + 1e-6)
        hist_v = hist_v / (hist_v.sum() + 1e-6)

        # Vertical Spatial Zones (Top 1/3, Middle 1/3, Bottom 1/3)
        # In standard traffic signals: Top = Red, Middle = Yellow/Amber, Bottom = Green
        h, w, _ = img_rgb.shape
        zone_h = h // 3
        top_zone = img_rgb[0:zone_h, :]
        mid_zone = img_rgb[zone_h:2*zone_h, :]
        bot_zone = img_rgb[2*zone_h:, :]

        def get_dominant_light_color(crop):
            # Calculate average intensity of Red, Green, and Amber components
            r = np.mean(crop[:, :, 0])
            g = np.mean(crop[:, :, 1])
            b = np.mean(crop[:, :, 2])
            total = r + g + b + 1e-6
            return [r / total, g / total, b / total]

        top_stats = get_dominant_light_color(top_zone)
        mid_stats = get_dominant_light_color(mid_zone)
        bot_stats = get_dominant_light_color(bot_zone)

        spatial_stats = np.array(top_stats + mid_stats + bot_stats, dtype=np.float32)

        return np.concatenate([hist_h, hist_s, hist_v, spatial_stats])

    def extract_lbp(self, img_rgb):
        """
        Extracts Local Binary Pattern (LBP) texture descriptors.
        """
        gray = cv2.cvtColor(img_rgb, cv2.COLOR_RGB2GRAY)
        lbp = local_binary_pattern(
            gray,
            P=self.lbp_points,
            R=self.lbp_radius,
            method="uniform"
        )
        # Uniform LBP with P=8 has P+2 = 10 bins
        n_bins = int(self.lbp_points + 2)
        hist, _ = np.histogram(lbp.ravel(), bins=n_bins, range=(0, n_bins), density=True)
        return hist.astype(np.float32)

    def extract_features(self, img_input, visualize=False):
        """
        Combined feature extractor: HOG + Color + Spatial Zone + LBP.
        """
        img_preprocessed = self.preprocess(img_input)

        if visualize:
            hog_feat, hog_vis = self.extract_hog(img_preprocessed, visualize=True)
        else:
            hog_feat = self.extract_hog(img_preprocessed, visualize=False)
            hog_vis = None

        color_feat = self.extract_color_features(img_preprocessed)
        lbp_feat = self.extract_lbp(img_preprocessed)

        # Concatenate all classical ML features into one vector
        feature_vector = np.concatenate([hog_feat, color_feat, lbp_feat])

        if visualize:
            # Build diagnostic visualizations for the user/admin UI
            gray = cv2.cvtColor(img_preprocessed, cv2.COLOR_RGB2GRAY)
            canny_edges = cv2.Canny(gray, 50, 150)
            hsv = cv2.cvtColor(img_preprocessed, cv2.COLOR_RGB2HSV)

            vis_dict = {
                "preprocessed": img_preprocessed,
                "hog_image": hog_vis,
                "edges": canny_edges,
                "hsv_hue": hsv[:, :, 0],
                "feature_dim": len(feature_vector)
            }
            return feature_vector, vis_dict

        return feature_vector


# Self-test block
if __name__ == "__main__":
    extractor = TrafficFeatureExtractor()
    dummy_img = np.zeros((64, 64, 3), dtype=np.uint8)
    cv2.circle(dummy_img, (32, 32), 20, (255, 0, 0), -1)
    
    feats, vis = extractor.extract_features(dummy_img, visualize=True)
    print(f"Extraction successful! Total feature vector length: {len(feats)}")
    print(f"HOG feature shape: {feats[:extractor.hog_orientations * 4 * 7 * 7].shape}")
    print(f"Visualization items generated: {list(vis.keys())}")
