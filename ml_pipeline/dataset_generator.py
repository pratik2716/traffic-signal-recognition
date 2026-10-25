"""
Dataset Generator & Real-World Augmentation Pipeline
for Indian Traffic Signals and Signs.

Extracts real road background textures from the Indian Traffic Dataset (ITD)
and generates realistic, varied samples with affine warps, illumination changes,
weather artifacts, and camera motion blur.
"""

import os
import random
import numpy as np
import cv2
from PIL import Image, ImageDraw, ImageFont

# Define Class Names and metadata
CLASSES = {
    "Red_Signal": {
        "type": "signal",
        "action": "STOP IMMEDIATELY",
        "desc": "Traffic Light Red - Vehicles must halt before stop line",
        "color": "#ef4444"
    },
    "Yellow_Signal": {
        "type": "signal",
        "action": "CAUTION / PREPARE TO STOP",
        "desc": "Traffic Light Amber - Clear junction if safe, do not accelerate",
        "color": "#f59e0b"
    },
    "Green_Signal": {
        "type": "signal",
        "action": "PROCEED WITH CAUTION",
        "desc": "Traffic Light Green - Proceed through intersection along road path",
        "color": "#10b981"
    },
    "Pedestrian_Signal_Stop": {
        "type": "signal",
        "action": "PEDESTRIAN HALT",
        "desc": "Pedestrian Red Signal - Do not cross roadway",
        "color": "#dc2626"
    },
    "Pedestrian_Signal_Walk": {
        "type": "signal",
        "action": "PEDESTRIAN CROSSING ALLOWED",
        "desc": "Pedestrian Green Signal - Safe crosswalk phase active",
        "color": "#059669"
    },
    "Stop_Sign": {
        "type": "sign",
        "action": "MANDATORY STOP",
        "desc": "Octagonal Stop Sign - Come to a complete stop and yield",
        "color": "#b91c1c"
    },
    "Give_Way": {
        "type": "sign",
        "action": "YIELD / GIVE WAY",
        "desc": "Inverted Triangular Sign - Give way to traffic on main road",
        "color": "#dc2626"
    },
    "Speed_Limit_40": {
        "type": "sign",
        "action": "MAX SPEED 40 KM/H",
        "desc": "Regulatory Speed Limit 40 - Urban / congested road corridor",
        "color": "#dc2626"
    },
    "Speed_Limit_60": {
        "type": "sign",
        "action": "MAX SPEED 60 KM/H",
        "desc": "Regulatory Speed Limit 60 - Arterial highway / bypass corridor",
        "color": "#dc2626"
    },
    "Pedestrian_Crossing": {
        "type": "sign",
        "action": "YIELD TO PEDESTRIANS",
        "desc": "Cautionary Sign - Pedestrian crossing ahead, reduce speed",
        "color": "#f59e0b"
    },
    "No_Entry": {
        "type": "sign",
        "action": "NO ENTRY / DO NOT ENTER",
        "desc": "Prohibitory Sign - Traffic prohibited in this direction",
        "color": "#b91c1c"
    },
    "Turn_Right_Mandatory": {
        "type": "sign",
        "action": "TURN RIGHT",
        "desc": "Mandatory Sign - Vehicles must take right turn ahead",
        "color": "#2563eb"
    }
}


def load_itd_backgrounds(itd_dir="itd_repo/static"):
    """
    Extracts diverse real-world background crops from the cloned ITD repository.
    """
    bg_patches = []
    if os.path.exists(itd_dir):
        image_files = [
            f for f in os.listdir(itd_dir)
            if f.lower().endswith(('.jpg', '.jpeg', '.png'))
        ]
        for img_name in image_files:
            img_path = os.path.join(itd_dir, img_name)
            try:
                full_img = cv2.imread(img_path)
                if full_img is None:
                    continue
                h, w, _ = full_img.shape
                # Extract multiple crops across road, sky, overpass, roadside
                crop_size = min(300, h // 2, w // 2)
                if crop_size >= 64:
                    for _ in range(8):
                        y = random.randint(0, h - crop_size)
                        x = random.randint(0, w - crop_size)
                        crop = full_img[y:y+crop_size, x:x+crop_size]
                        bg_patches.append(cv2.resize(crop, (128, 128)))
            except Exception as e:
                pass

    # If no ITD images found, generate realistic synthetic road/sky textures
    if not bg_patches:
        for _ in range(20):
            # Sky/cloud or road asphalt texture
            base_col = random.choice([(70, 75, 80), (120, 130, 140), (190, 200, 210), (40, 42, 45)])
            patch = np.full((128, 128, 3), base_col, dtype=np.uint8)
            noise = np.random.randint(-15, 15, (128, 128, 3), dtype=np.int16)
            patch = np.clip(patch.astype(np.int16) + noise, 0, 255).astype(np.uint8)
            bg_patches.append(patch)

    return bg_patches


def draw_master_template(class_name, size=(128, 128)):
    """
    Renders high-fidelity graphical prototype for each traffic signal/sign class
    with transparent background (RGBA).
    """
    w, h = size
    canvas = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(canvas)

    # 1. Traffic Signals (3-aspect vertical housing)
    if class_name in ["Red_Signal", "Yellow_Signal", "Green_Signal"]:
        # Dark signal housing
        housing_w = int(w * 0.44)
        housing_h = int(h * 0.92)
        hx1 = (w - housing_w) // 2
        hy1 = (h - housing_h) // 2
        hx2 = hx1 + housing_w
        hy2 = hy1 + housing_h

        # Rounded rectangular housing
        draw.rounded_rectangle([hx1, hy1, hx2, hy2], radius=10, fill=(28, 30, 34, 255), outline=(15, 15, 18, 255), width=2)
        
        # Sun visors over lights
        light_r = int(housing_w * 0.36)
        cx = w // 2
        
        y_red = hy1 + int(housing_h * 0.20)
        y_yellow = hy1 + int(housing_h * 0.50)
        y_green = hy1 + int(housing_h * 0.80)

        # Draw 3 circular light compartments
        # Default off state colors
        col_red = (60, 15, 15, 255)
        col_yellow = (60, 50, 10, 255)
        col_green = (10, 45, 25, 255)

        # Glow / Active light
        if class_name == "Red_Signal":
            col_red = (255, 30, 30, 255)
        elif class_name == "Yellow_Signal":
            col_yellow = (255, 200, 20, 255)
        elif class_name == "Green_Signal":
            col_green = (30, 255, 100, 255)

        # Draw Red light
        draw.ellipse([cx - light_r, y_red - light_r, cx + light_r, y_red + light_r], fill=col_red, outline=(20, 20, 20, 255), width=2)
        # Draw Yellow light
        draw.ellipse([cx - light_r, y_yellow - light_r, cx + light_r, y_yellow + light_r], fill=col_yellow, outline=(20, 20, 20, 255), width=2)
        # Draw Green light
        draw.ellipse([cx - light_r, y_green - light_r, cx + light_r, y_green + light_r], fill=col_green, outline=(20, 20, 20, 255), width=2)

    # 2. Pedestrian Signals (2-aspect housing)
    elif class_name in ["Pedestrian_Signal_Stop", "Pedestrian_Signal_Walk"]:
        housing_w = int(w * 0.46)
        housing_h = int(h * 0.82)
        hx1 = (w - housing_w) // 2
        hy1 = (h - housing_h) // 2
        hx2 = hx1 + housing_w
        hy2 = hy1 + housing_h

        draw.rounded_rectangle([hx1, hy1, hx2, hy2], radius=8, fill=(25, 27, 30, 255), outline=(10, 10, 12, 255), width=2)
        cx = w // 2
        light_r = int(housing_w * 0.35)
        y_top = hy1 + int(housing_h * 0.30)
        y_bot = hy1 + int(housing_h * 0.70)

        if class_name == "Pedestrian_Signal_Stop":
            # Red Standing figure / Hand
            draw.ellipse([cx - light_r, y_top - light_r, cx + light_r, y_top + light_r], fill=(250, 30, 30, 255))
            draw.ellipse([cx - light_r, y_bot - light_r, cx + light_r, y_bot + light_r], fill=(10, 35, 20, 255))
            # Figure outline inside red light
            draw.ellipse([cx - 4, y_top - 12, cx + 4, y_top - 4], fill=(255, 255, 255, 255))
            draw.rectangle([cx - 4, y_top - 3, cx + 4, y_top + 8], fill=(255, 255, 255, 255))
        else:
            # Green Walking figure
            draw.ellipse([cx - light_r, y_top - light_r, cx + light_r, y_top + light_r], fill=(50, 15, 15, 255))
            draw.ellipse([cx - light_r, y_bot - light_r, cx + light_r, y_bot + light_r], fill=(20, 240, 80, 255))
            # Walking figure outline
            draw.ellipse([cx - 3, y_bot - 12, cx + 5, y_bot - 4], fill=(255, 255, 255, 255))
            draw.line([(cx, y_bot - 3), (cx + 2, y_bot + 4), (cx + 8, y_bot + 12)], fill=(255, 255, 255, 255), width=3)
            draw.line([(cx, y_bot - 3), (cx - 4, y_bot + 6), (cx - 7, y_bot + 12)], fill=(255, 255, 255, 255), width=3)

    # 3. Stop Sign (Red Octagon)
    elif class_name == "Stop_Sign":
        margin = int(w * 0.12)
        cx, cy = w // 2, h // 2
        r = (w // 2) - margin
        # Compute 8 vertices
        pts = []
        for i in range(8):
            angle = np.deg2rad(i * 45 + 22.5)
            px = cx + r * np.cos(angle)
            py = cy + r * np.sin(angle)
            pts.append((px, py))
        draw.polygon(pts, fill=(210, 25, 25, 255))
        # Inner white border
        pts_in = []
        for i in range(8):
            angle = np.deg2rad(i * 45 + 22.5)
            px = cx + (r - 4) * np.cos(angle)
            py = cy + (r - 4) * np.sin(angle)
            pts_in.append((px, py))
        draw.line(pts_in + [pts_in[0]], fill=(255, 255, 255, 255), width=2)
        # Bold STOP text
        draw.text((cx - 24, cy - 10), "STOP", fill=(255, 255, 255, 255))

    # 4. Give Way / Yield Sign (Inverted Triangle)
    elif class_name == "Give_Way":
        pts = [(w // 2, int(h * 0.88)), (int(w * 0.12), int(h * 0.16)), (int(w * 0.88), int(h * 0.16))]
        draw.polygon(pts, fill=(220, 30, 30, 255))
        # Inner white triangle
        pts_in = [(w // 2, int(h * 0.76)), (int(w * 0.22), int(h * 0.24)), (int(w * 0.78), int(h * 0.24))]
        draw.polygon(pts_in, fill=(250, 250, 250, 255))

    # 5. Speed Limit 40 Sign
    elif class_name == "Speed_Limit_40":
        margin = int(w * 0.12)
        # Outer red circular border
        draw.ellipse([margin, margin, w - margin, h - margin], fill=(225, 28, 28, 255))
        # Inner white circle
        border_w = 9
        draw.ellipse([margin + border_w, margin + border_w, w - margin - border_w, h - margin - border_w], fill=(250, 250, 250, 255))
        # Black "40"
        cx, cy = w // 2, h // 2
        draw.text((cx - 14, cy - 10), "40", fill=(15, 15, 15, 255))

    # 6. Speed Limit 60 Sign
    elif class_name == "Speed_Limit_60":
        margin = int(w * 0.12)
        draw.ellipse([margin, margin, w - margin, h - margin], fill=(225, 28, 28, 255))
        border_w = 9
        draw.ellipse([margin + border_w, margin + border_w, w - margin - border_w, h - margin - border_w], fill=(250, 250, 250, 255))
        cx, cy = w // 2, h // 2
        draw.text((cx - 14, cy - 10), "60", fill=(15, 15, 15, 255))

    # 7. Pedestrian Crossing Sign (Triangular Warning)
    elif class_name == "Pedestrian_Crossing":
        pts = [(w // 2, int(h * 0.14)), (int(w * 0.12), int(h * 0.86)), (int(w * 0.88), int(h * 0.86))]
        draw.polygon(pts, fill=(225, 30, 30, 255))
        # Inner white/amber triangle
        pts_in = [(w // 2, int(h * 0.26)), (int(w * 0.22), int(h * 0.78)), (int(w * 0.78), int(h * 0.78))]
        draw.polygon(pts_in, fill=(255, 245, 230, 255))
        # Walking symbol
        cx, cy = w // 2, int(h * 0.58)
        draw.ellipse([cx - 4, cy - 14, cx + 4, cy - 6], fill=(20, 20, 20, 255))
        draw.line([(cx, cy - 5), (cx, cy + 6)], fill=(20, 20, 20, 255), width=3)
        draw.line([(cx, cy + 6), (cx + 5, cy + 15)], fill=(20, 20, 20, 255), width=3)
        draw.line([(cx, cy + 6), (cx - 5, cy + 15)], fill=(20, 20, 20, 255), width=3)

    # 8. No Entry Sign (Red Circle with White Bar)
    elif class_name == "No_Entry":
        margin = int(w * 0.12)
        draw.ellipse([margin, margin, w - margin, h - margin], fill=(215, 25, 25, 255))
        cx, cy = w // 2, h // 2
        bar_w = int(w * 0.56)
        bar_h = int(h * 0.16)
        draw.rectangle([cx - bar_w // 2, cy - bar_h // 2, cx + bar_w // 2, cy + bar_h // 2], fill=(255, 255, 255, 255))

    # 9. Mandatory Turn Right (Blue Circle with White Arrow)
    elif class_name == "Turn_Right_Mandatory":
        margin = int(w * 0.12)
        draw.ellipse([margin, margin, w - margin, h - margin], fill=(28, 95, 215, 255))
        # White inner ring border
        draw.ellipse([margin + 2, margin + 2, w - margin - 2, h - margin - 2], outline=(255, 255, 255, 255), width=2)
        cx, cy = w // 2, h // 2
        # Right arrow
        draw.line([(cx - 12, cy), (cx + 10, cy)], fill=(255, 255, 255, 255), width=5)
        draw.polygon([(cx + 6, cy - 8), (cx + 16, cy), (cx + 6, cy + 8)], fill=(255, 255, 255, 255))

    return canvas


def apply_photorealistic_augmentation(img_rgba, bg_bgr):
    """
    Blends the template onto a real road background patch and applies
    environmental and sensor augmentations:
    - Affine rotation (-14 to +14 deg) & perspective skew
    - Scale jitter (0.75x to 1.1x)
    - Ambient lighting / color temperature shifts
    - Motion blur or Gaussian sensor noise
    """
    h, w = bg_bgr.shape[:2]
    # Convert RGBA template to numpy
    template_np = np.array(img_rgba)

    # 1. Random Affine / Rotation
    angle = random.uniform(-14, 14)
    scale = random.uniform(0.75, 1.05)
    M = cv2.getRotationMatrix2D((w // 2, h // 2), angle, scale)
    transformed_template = cv2.warpAffine(
        template_np, M, (w, h),
        flags=cv2.INTER_LINEAR,
        borderMode=cv2.BORDER_CONSTANT,
        borderValue=(0, 0, 0, 0)
    )

    # 2. Extract alpha channel mask
    alpha = transformed_template[:, :, 3].astype(np.float32) / 255.0
    alpha = np.expand_dims(alpha, axis=2)
    fg_rgb = transformed_template[:, :, :3]

    # Convert bg to RGB
    bg_rgb = cv2.cvtColor(bg_bgr, cv2.COLOR_BGR2RGB)

    # 3. Blend foreground and background
    blended = (fg_rgb * alpha + bg_rgb * (1.0 - alpha)).astype(np.uint8)

    # 4. Illumination & Contrast Jitter
    # Simulate bright day, evening dusk, or dim conditions
    brightness = random.uniform(0.75, 1.25)
    contrast = random.uniform(0.8, 1.2)
    jittered = np.clip(blended.astype(np.float32) * contrast * brightness, 0, 255).astype(np.uint8)

    # 5. Motion blur or camera noise (30% probability)
    aug_mode = random.random()
    if aug_mode < 0.25:
        # Motion blur
        k_size = random.choice([3, 5])
        kernel = np.zeros((k_size, k_size))
        kernel[int((k_size - 1) / 2), :] = np.ones(k_size)
        kernel /= k_size
        jittered = cv2.filter2D(jittered, -1, kernel)
    elif aug_mode < 0.45:
        # Gaussian noise (sensor grain)
        noise = np.random.normal(0, random.uniform(3, 9), jittered.shape).astype(np.int16)
        jittered = np.clip(jittered.astype(np.int16) + noise, 0, 255).astype(np.uint8)

    return jittered


def build_dataset(
    output_dir="data/dataset",
    samples_dir="data/samples",
    samples_per_class=120
):
    """
    Builds the complete balanced dataset and extracts clean UI gallery samples.
    """
    os.makedirs(output_dir, exist_ok=True)
    os.makedirs(samples_dir, exist_ok=True)

    print("Loading Indian road backgrounds from ITD...")
    backgrounds = load_itd_backgrounds()
    print(f"Loaded {len(backgrounds)} real road background textures.")

    class_names = list(CLASSES.keys())
    total_images = 0

    for idx, class_name in enumerate(class_names):
        print(f"Generating [{idx+1}/{len(class_names)}] {class_name}...")
        class_folder = os.path.join(output_dir, class_name)
        os.makedirs(class_folder, exist_ok=True)

        # 1. Create Pristine Reference Image for UI Gallery
        master_img = draw_master_template(class_name, size=(128, 128))
        # Neutral road asphalt background for gallery preview
        gallery_bg = np.full((128, 128, 3), (35, 38, 42), dtype=np.uint8)
        gallery_sample = master_img.convert("RGB")
        gallery_path = os.path.join(samples_dir, f"{class_name}.jpg")
        # Alpha composite with neutral dark road surface
        bg_pil = Image.fromarray(gallery_bg)
        bg_pil.paste(master_img, (0, 0), master_img)
        bg_pil.save(gallery_path, "JPEG", quality=95)

        # Also save 2nd gallery variant with road context
        itd_bg = random.choice(backgrounds).copy()
        aug_gallery = apply_photorealistic_augmentation(master_img, itd_bg)
        cv2.imwrite(os.path.join(samples_dir, f"{class_name}_real.jpg"), cv2.cvtColor(aug_gallery, cv2.COLOR_RGB2BGR))

        # 2. Generate augmented training samples
        for i in range(samples_per_class):
            bg = random.choice(backgrounds).copy()
            # Slight template redraw variation
            template = draw_master_template(class_name, size=(128, 128))
            sample_img = apply_photorealistic_augmentation(template, bg)
            # Resize to standard 64x64
            sample_64 = cv2.resize(sample_img, (64, 64), interpolation=cv2.INTER_AREA)

            img_filename = f"{class_name}_{i:04d}.jpg"
            img_path = os.path.join(class_folder, img_filename)
            cv2.imwrite(img_path, cv2.cvtColor(sample_64, cv2.COLOR_RGB2BGR))
            total_images += 1

    print(f"\nSuccessfully generated {total_images} images across {len(class_names)} classes.")
    print(f"Dataset root: {output_dir}")
    print(f"Sample gallery previews: {samples_dir}")
    return class_names


if __name__ == "__main__":
    build_dataset(samples_per_class=120)
