"""
Comprehensive Indian Traffic Signal & Sign Dataset Generator
Compliant with IRC:67-2012 (Code of Practice for Road Signs)
and Motor Vehicles (Amendment) Act 2019.

Generates:
1. Traffic Signals (Red, Amber, Green, Arrows, Pedestrian Signals)
2. Mandatory / Regulatory Signs (Prohibitory & Compulsory circular signs)
3. Cautionary / Warning Signs (Triangular warning signs)
4. Informatory Signs (Facility & Guidance signs)
5. Normal Road / No Sign (Background negative class to prevent false positives)
"""

import os
import random
import json
import numpy as np
import cv2
from PIL import Image, ImageDraw, ImageFont

# Complete Indian Traffic Signs & Signals Specification (IRC:67-2012)
CLASSES = {
    # ----------------- TRAFFIC SIGNALS -----------------
    "Red_Signal": {
        "category": "signal",
        "display_name": "Red Signal (Stop)",
        "hindi_name": "लाल बत्ती (रुकिए)",
        "irc_code": "IRC:67-SIG-01",
        "mva_section": "Sec 119 / 177 MVA",
        "penalty": "₹1,000 - ₹5,000 & 3-month license suspension",
        "action": "STOP IMMEDIATELY",
        "meaning": "Traffic light red. All vehicles must halt completely before the stop line or pedestrian crosswalk.",
        "shape": "Vertical Housing with Top Illuminated Red Aperture",
        "color": "#ef4444"
    },
    "Yellow_Signal": {
        "category": "signal",
        "display_name": "Yellow / Amber Signal",
        "hindi_name": "पीली बत्ती (तैयार रहिए)",
        "irc_code": "IRC:67-SIG-02",
        "mva_section": "Sec 119 MVA",
        "penalty": "₹1,000 (if jumped at amber onset)",
        "action": "CAUTION / PREPARE TO STOP",
        "meaning": "Clear the junction intersection if already committed; otherwise come to a safe, controlled stop.",
        "shape": "Vertical Housing with Middle Illuminated Amber Aperture",
        "color": "#f59e0b"
    },
    "Green_Signal": {
        "category": "signal",
        "display_name": "Green Signal (Go)",
        "hindi_name": "हरी बत्ती (आगे बढ़िए)",
        "irc_code": "IRC:67-SIG-03",
        "mva_section": "Sec 119 MVA",
        "penalty": "None (Lawful Right of Way)",
        "action": "PROCEED WITH CAUTION",
        "meaning": "Traffic flow permitted in permitted lane directions. Watch for lingering crosswalk pedestrians.",
        "shape": "Vertical Housing with Bottom Illuminated Green Aperture",
        "color": "#10b981"
    },
    "Flashing_Red_Signal": {
        "category": "signal",
        "display_name": "Flashing Red Signal",
        "hindi_name": "टिमटिमाती लाल बत्ती",
        "irc_code": "IRC:67-SIG-04",
        "mva_section": "Sec 119 MVA",
        "penalty": "₹1,000 - ₹2,000",
        "action": "STOP, LOOK & PROCEED WHEN CLEAR",
        "meaning": "Equivalent to a mandatory STOP sign. Come to a full halt, yield right-of-way, and proceed only when safe.",
        "shape": "Pulsing Red Light",
        "color": "#dc2626"
    },
    "Green_Right_Arrow": {
        "category": "signal",
        "display_name": "Green Right Filter Arrow",
        "hindi_name": "दाएं मुड़ने का हरा तीर",
        "irc_code": "IRC:67-SIG-05",
        "mva_section": "Sec 119 MVA",
        "penalty": "None (Protected Right Turn)",
        "action": "PROTECTED RIGHT TURN ALLOWED",
        "meaning": "Dedicated protected right turn active. Oncoming opposing traffic is halted by red signals.",
        "shape": "Vertical Housing with Illuminated Green Right Arrow",
        "color": "#059669"
    },
    "Pedestrian_Signal_Stop": {
        "category": "signal",
        "display_name": "Pedestrian Signal (Don't Walk)",
        "hindi_name": "पैदल यात्री लाल संकेत",
        "irc_code": "IRC:67-PED-01",
        "mva_section": "Sec 119 / Pedestrian Rules",
        "penalty": "₹500 (Jaywalking in notified corridors)",
        "action": "PEDESTRIANS HALT",
        "meaning": "Red standing silhouette indicates active vehicular phase. Pedestrians must remain on footpath.",
        "shape": "2-Aspect Box with Red Standing Figure",
        "color": "#b91c1c"
    },
    "Pedestrian_Signal_Walk": {
        "category": "signal",
        "display_name": "Pedestrian Signal (Walk)",
        "hindi_name": "पैदल यात्री हरा संकेत",
        "irc_code": "IRC:67-PED-02",
        "mva_section": "Sec 119 MVA",
        "penalty": "None (Pedestrian Priority)",
        "action": "PEDESTRIAN CROSSING ALLOWED",
        "meaning": "Green walking silhouette. Pedestrians have exclusive right of way across zebra crossing.",
        "shape": "2-Aspect Box with Green Walking Figure",
        "color": "#16a34a"
    },

    # ----------------- MANDATORY / REGULATORY SIGNS -----------------
    "Stop_Sign": {
        "category": "mandatory",
        "display_name": "Stop Sign",
        "hindi_name": "रुकिए",
        "irc_code": "IRC:67-M01",
        "mva_section": "Sec 119 / 177 MVA",
        "penalty": "₹1,000 - ₹2,000",
        "action": "MANDATORY FULL STOP",
        "meaning": "Octagonal red sign. Every vehicle must come to a complete halt before the stop line, yield to all cross traffic.",
        "shape": "Octagonal (8-sided) Red with White Border",
        "color": "#b91c1c"
    },
    "Give_Way": {
        "category": "mandatory",
        "display_name": "Give Way / Yield",
        "hindi_name": "रास्ता दीजिए",
        "irc_code": "IRC:67-M02",
        "mva_section": "Sec 119 MVA",
        "penalty": "₹1,000",
        "action": "YIELD TO MAIN CORRIDOR TRAFFIC",
        "meaning": "Inverted triangle. Slow down and give way to traffic moving along the major arterial roadway.",
        "shape": "Inverted Equilateral Triangle with Red Border",
        "color": "#dc2626"
    },
    "No_Entry": {
        "category": "mandatory",
        "display_name": "No Entry",
        "hindi_name": "प्रवेश निषेध",
        "irc_code": "IRC:67-M03",
        "mva_section": "Sec 119 / 177 MVA",
        "penalty": "₹1,000 - ₹5,000",
        "action": "ENTRY PROHIBITED — DO NOT ENTER",
        "meaning": "Entry of all vehicles is strictly prohibited. Often posted at the wrong-way entry of one-way corridors.",
        "shape": "Circular Red with Horizontal White Bar",
        "color": "#b91c1c"
    },
    "One_Way": {
        "category": "mandatory",
        "display_name": "One Way Traffic",
        "hindi_name": "एकतरफा रास्ता",
        "irc_code": "IRC:67-M04",
        "mva_section": "Sec 119 MVA",
        "penalty": "₹1,000 - ₹2,000",
        "action": "PROCEED IN DESIGNATED DIRECTION ONLY",
        "meaning": "Vehicles may travel only in the direction pointed by the arrow. Driving in opposite direction is illegal.",
        "shape": "Circular White with Red Border & Directional Arrow",
        "color": "#dc2626"
    },
    "Right_Turn_Prohibited": {
        "category": "mandatory",
        "display_name": "Right Turn Prohibited",
        "hindi_name": "दाएं मुड़ना मना है",
        "irc_code": "IRC:67-M05",
        "mva_section": "Sec 119 MVA",
        "penalty": "₹1,000",
        "action": "NO RIGHT TURN",
        "meaning": "Taking a right turn at this intersection or junction is strictly prohibited.",
        "shape": "Circular White with Red Border & Diagonal Red Slash",
        "color": "#dc2626"
    },
    "U_Turn_Prohibited": {
        "category": "mandatory",
        "display_name": "U-Turn Prohibited",
        "hindi_name": "यू-टर्न लेना मना है",
        "irc_code": "IRC:67-M07",
        "mva_section": "Sec 119 MVA",
        "penalty": "₹1,000 - ₹2,000",
        "action": "NO U-TURN PERMITTED",
        "meaning": "Making a 180-degree U-turn is forbidden due to heavy opposing traffic or median hazard.",
        "shape": "Circular White with Red Border & Slashed U-Arrow",
        "color": "#dc2626"
    },
    "Overtaking_Prohibited": {
        "category": "mandatory",
        "display_name": "Overtaking Prohibited",
        "hindi_name": "ओवरटेकिंग निषेध",
        "irc_code": "IRC:67-M08",
        "mva_section": "Sec 119 MVA",
        "penalty": "₹1,000 - ₹5,000 (Dangerous driving)",
        "action": "DO NOT OVERTAKE",
        "meaning": "Passing or overtaking other motor vehicles is forbidden due to blind curves or narrow carriageways.",
        "shape": "Circular White with Red Border & Two Cars",
        "color": "#dc2626"
    },
    "Horn_Prohibited": {
        "category": "mandatory",
        "display_name": "Horn Prohibited (Silence Zone)",
        "hindi_name": "हॉर्न बजाना मना है",
        "irc_code": "IRC:67-M09",
        "mva_section": "Sec 194F MVA",
        "penalty": "₹1,000 - ₹2,000",
        "action": "MAINTAIN SILENCE — NO HONKING",
        "meaning": "Sounding vehicle horns is strictly prohibited near hospitals, schools, courts, and notified silence zones.",
        "shape": "Circular White with Red Border & Slashed Bugle",
        "color": "#dc2626"
    },
    "Speed_Limit_20": {
        "category": "mandatory",
        "display_name": "Speed Limit 20 km/h",
        "hindi_name": "अधिकतम गति 20 किमी/घंटा",
        "irc_code": "IRC:67-M10-20",
        "mva_section": "Sec 112 / 183 MVA",
        "penalty": "₹1,000 - ₹2,000 (Speed violation)",
        "action": "MAX SPEED 20 KM/H",
        "meaning": "Drive at or below 20 km/h. Placed near school gates, hospital entrances, and narrow pedestrian market zones.",
        "shape": "Circular White with Red Border & Black '20'",
        "color": "#dc2626"
    },
    "Speed_Limit_40": {
        "category": "mandatory",
        "display_name": "Speed Limit 40 km/h",
        "hindi_name": "अधिकतम गति 40 किमी/घंटा",
        "irc_code": "IRC:67-M10-40",
        "mva_section": "Sec 112 / 183 MVA",
        "penalty": "₹1,000 - ₹2,000",
        "action": "MAX SPEED 40 KM/H",
        "meaning": "Mandatory urban road speed ceiling. Vehicles must not exceed 40 km/h in this sector.",
        "shape": "Circular White with Red Border & Black '40'",
        "color": "#dc2626"
    },
    "Speed_Limit_60": {
        "category": "mandatory",
        "display_name": "Speed Limit 60 km/h",
        "hindi_name": "अधिकतम गति 60 किमी/घंटा",
        "irc_code": "IRC:67-M10-60",
        "mva_section": "Sec 112 / 183 MVA",
        "penalty": "₹1,000 - ₹2,000",
        "action": "MAX SPEED 60 KM/H",
        "meaning": "Arterial city highway and ring road maximum legal speed ceiling.",
        "shape": "Circular White with Red Border & Black '60'",
        "color": "#dc2626"
    },
    "Speed_Limit_80": {
        "category": "mandatory",
        "display_name": "Speed Limit 80 km/h",
        "hindi_name": "अधिकतम गति 80 किमी/घंटा",
        "irc_code": "IRC:67-M10-80",
        "mva_section": "Sec 112 / 183 MVA",
        "penalty": "₹1,000 - ₹2,000",
        "action": "MAX SPEED 80 KM/H",
        "meaning": "High-speed national expressway and divided multilane highway speed ceiling.",
        "shape": "Circular White with Red Border & Black '80'",
        "color": "#dc2626"
    },
    "Compulsory_Ahead": {
        "category": "mandatory",
        "display_name": "Compulsory Ahead Only",
        "hindi_name": "अनिवार्य रूप से सीधा चलें",
        "irc_code": "IRC:67-M15",
        "mva_section": "Sec 119 MVA",
        "penalty": "₹1,000",
        "action": "PROCEED STRAIGHT ONLY",
        "meaning": "Blue circular sign. Vehicles must continue straight; no turning left or right permitted.",
        "shape": "Circular Blue with White Up Arrow",
        "color": "#2563eb"
    },
    "Compulsory_Turn_Right": {
        "category": "mandatory",
        "display_name": "Compulsory Turn Right Ahead",
        "hindi_name": "अनिवार्य रूप से दाएं मुड़ें",
        "irc_code": "IRC:67-M16",
        "mva_section": "Sec 119 MVA",
        "penalty": "₹1,000",
        "action": "MANDATORY RIGHT TURN",
        "meaning": "Blue circular sign with white right arrow. Traffic must make a mandatory right turn.",
        "shape": "Circular Blue with White Right Arrow",
        "color": "#2563eb"
    },
    "Compulsory_Turn_Left": {
        "category": "mandatory",
        "display_name": "Compulsory Turn Left Ahead",
        "hindi_name": "अनिवार्य रूप से बाएं मुड़ें",
        "irc_code": "IRC:67-M17",
        "mva_section": "Sec 119 MVA",
        "penalty": "₹1,000",
        "action": "MANDATORY LEFT TURN",
        "meaning": "Blue circular sign with white left arrow. Traffic must take a left turn ahead.",
        "shape": "Circular Blue with White Left Arrow",
        "color": "#2563eb"
    },
    "Compulsory_Roundabout": {
        "category": "mandatory",
        "display_name": "Compulsory Roundabout",
        "hindi_name": "अनिवार्य गोल चक्कर",
        "irc_code": "IRC:67-M19",
        "mva_section": "Sec 119 MVA",
        "penalty": "₹1,000",
        "action": "ENTER ROTARY / YIELD TO RIGHT",
        "meaning": "Traffic must follow clockwise flow around the roundabout island, yielding right-of-way to vehicles already in the rotary.",
        "shape": "Circular Blue with Circular White Arrows",
        "color": "#2563eb"
    },
    "Compulsory_Sound_Horn": {
        "category": "mandatory",
        "display_name": "Compulsory Sound Horn",
        "hindi_name": "अनिवार्य रूप से हॉर्न बजाएं",
        "irc_code": "IRC:67-M20",
        "mva_section": "Sec 119 MVA",
        "penalty": "₹500",
        "action": "SOUND HORN BEFORE PROCEEDING",
        "meaning": "Drivers must sound horn before entering blind hill curves, single-lane tunnels, or concealed road intersections.",
        "shape": "Circular Blue with White Horn Icon",
        "color": "#2563eb"
    },

    # ----------------- CAUTIONARY / WARNING SIGNS -----------------
    "Right_Hand_Curve": {
        "category": "cautionary",
        "display_name": "Right Hand Curve Ahead",
        "hindi_name": "दाहिना मोड़",
        "irc_code": "IRC:67-C01",
        "mva_section": "Sec 116 MVA",
        "penalty": "Cautionary (Driver Alert)",
        "action": "SLOW DOWN FOR RIGHT CURVE",
        "meaning": "Triangular red border warning. Road ahead bends to the right. Reduce speed and maintain lane.",
        "shape": "Equilateral Triangle with Red Border & Right Bending Arrow",
        "color": "#f59e0b"
    },
    "Left_Hand_Curve": {
        "category": "cautionary",
        "display_name": "Left Hand Curve Ahead",
        "hindi_name": "बायां मोड़",
        "irc_code": "IRC:67-C02",
        "mva_section": "Sec 116 MVA",
        "penalty": "Cautionary (Driver Alert)",
        "action": "SLOW DOWN FOR LEFT CURVE",
        "meaning": "Road ahead curves sharply to the left. Reduce speed and watch oncoming traffic.",
        "shape": "Equilateral Triangle with Red Border & Left Bending Arrow",
        "color": "#f59e0b"
    },
    "Narrow_Road_Ahead": {
        "category": "cautionary",
        "display_name": "Narrow Road Ahead",
        "hindi_name": "आगे रास्ता संकरा है",
        "irc_code": "IRC:67-C05",
        "mva_section": "Sec 116 MVA",
        "penalty": "Cautionary (Driver Alert)",
        "action": "REDUCE SPEED — ROAD NARROWS",
        "meaning": "The carriageway width narrows ahead from two sides. Beware of oncoming vehicles.",
        "shape": "Equilateral Triangle with Inward Bottleneck Lines",
        "color": "#f59e0b"
    },
    "Pedestrian_Crossing": {
        "category": "cautionary",
        "display_name": "Pedestrian Crossing Ahead",
        "hindi_name": "पैदल यात्री क्रॉसिंग",
        "irc_code": "IRC:67-C08",
        "mva_section": "Sec 116 / 119 MVA",
        "penalty": "₹1,000 (Failure to yield to crossing pedestrians)",
        "action": "YIELD TO CROSSING PEDESTRIANS",
        "meaning": "Designated zebra pedestrian crossing ahead. Slow down and prepare to yield right-of-way.",
        "shape": "Equilateral Triangle with Pedestrian on Zebra Stripes",
        "color": "#f59e0b"
    },
    "School_Ahead": {
        "category": "cautionary",
        "display_name": "School Ahead",
        "hindi_name": "आगे स्कूल है",
        "irc_code": "IRC:67-C09",
        "mva_section": "Sec 116 MVA",
        "penalty": "₹1,000 - ₹2,000 (Speed violation in school zone)",
        "action": "DRIVE SLOWLY — SCHOOL CHILDREN PRESENT",
        "meaning": "School zone within 200m. Children may abruptly step into the street. Reduce speed to 20-25 km/h.",
        "shape": "Equilateral Triangle with Running School Children Icon",
        "color": "#f59e0b"
    },
    "Roundabout_Ahead": {
        "category": "cautionary",
        "display_name": "Roundabout Ahead",
        "hindi_name": "आगे गोल चक्कर है",
        "irc_code": "IRC:67-C11",
        "mva_section": "Sec 116 MVA",
        "penalty": "Cautionary",
        "action": "SLOW DOWN FOR ROTARY INTERSECTION",
        "meaning": "Approaching a circular traffic island. Decelerate, select appropriate entry lane, and yield to right.",
        "shape": "Equilateral Triangle with Triangular Rotary Arrows",
        "color": "#f59e0b"
    },
    "Speed_Breaker_Ahead": {
        "category": "cautionary",
        "display_name": "Speed Breaker / Hump Ahead",
        "hindi_name": "आगे गति अवरोधक (स्पीड ब्रेकर) है",
        "irc_code": "IRC:67-C13",
        "mva_section": "Sec 116 MVA",
        "penalty": "Cautionary",
        "action": "DECELERATE FOR SPEED HUMP",
        "meaning": "Speed bump / asphalt table ahead. Slow down to avoid vehicle undercarriage damage or loss of control.",
        "shape": "Equilateral Triangle with Raised Road Bump",
        "color": "#f59e0b"
    },
    "Men_At_Work": {
        "category": "cautionary",
        "display_name": "Men at Work / Road Construction",
        "hindi_name": "सड़क पर काम चल रहा है",
        "irc_code": "IRC:67-C14",
        "mva_section": "Sec 116 MVA",
        "penalty": "Cautionary (Watch construction workers)",
        "action": "SLOW DOWN — ROAD REPAIR CREW AHEAD",
        "meaning": "Road maintenance or civil excavation underway ahead. Expect loose gravel, diversions, or machinery.",
        "shape": "Equilateral Triangle with Worker Shoveling Icon",
        "color": "#f59e0b"
    },

    # ----------------- INFORMATORY SIGNS -----------------
    "Hospital_Sign": {
        "category": "informatory",
        "display_name": "Hospital Nearby",
        "hindi_name": "अस्पताल",
        "irc_code": "IRC:67-I01",
        "mva_section": "Informatory",
        "penalty": "Silence Zone rules apply",
        "action": "HOSPITAL ZONE — AVOID HONKING",
        "meaning": "Hospital or medical center located on the roadside. Yield priority to arriving ambulances.",
        "shape": "Blue Rectangle with Red Cross and Hospital Bed",
        "color": "#3b82f6"
    },
    "Petrol_Pump": {
        "category": "informatory",
        "display_name": "Fuel / Petrol Pump Station",
        "hindi_name": "पेट्रोल पंप",
        "irc_code": "IRC:67-I03",
        "mva_section": "Informatory",
        "penalty": "None",
        "action": "FUEL STATION AVAILABLE",
        "meaning": "Petrol / Diesel / CNG filling station situated ahead along the corridor.",
        "shape": "Blue Rectangle with Black Fuel Dispenser Icon",
        "color": "#3b82f6"
    },

    # ----------------- NORMAL ROADWAY / NEGATIVE CLASS -----------------
    "Normal_Road_No_Sign": {
        "category": "road",
        "display_name": "Normal Road (No Sign Detected)",
        "hindi_name": "सामान्य सड़क (कोई संकेत नहीं)",
        "irc_code": "IRC:67-BG-00",
        "mva_section": "Standard Rules of the Road Regulations 1989",
        "penalty": "Standard Road Discipline",
        "action": "NORMAL ROADWAY — MAINTAIN LANE & SAFE SPEED",
        "meaning": "No regulated traffic control signal or sign board is detected in the current camera view. Drive safely maintaining speed and lane discipline.",
        "shape": "Road Carriageway / Asphalt / Traffic Environment",
        "color": "#64748b"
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
                crop_size = min(300, h // 2, w // 2)
                if crop_size >= 64:
                    for _ in range(8):
                        y = random.randint(0, h - crop_size)
                        x = random.randint(0, w - crop_size)
                        crop = full_img[y:y+crop_size, x:x+crop_size]
                        bg_patches.append(cv2.resize(crop, (128, 128)))
            except Exception:
                pass

    if not bg_patches:
        for _ in range(25):
            base_col = random.choice([(70, 75, 80), (120, 130, 140), (190, 200, 210), (40, 42, 45)])
            patch = np.full((128, 128, 3), base_col, dtype=np.uint8)
            noise = np.random.randint(-15, 15, (128, 128, 3), dtype=np.int16)
            patch = np.clip(patch.astype(np.int16) + noise, 0, 255).astype(np.uint8)
            bg_patches.append(patch)

    return bg_patches


def draw_master_template(class_name, size=(128, 128)):
    """
    Renders high-fidelity graphical prototype for each class (RGBA).
    """
    w, h = size
    canvas = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(canvas)
    cx, cy = w // 2, h // 2

    # If Normal_Road_No_Sign, return empty transparent canvas
    if class_name == "Normal_Road_No_Sign":
        return canvas

    # 1. 3-Aspect Traffic Signals
    if class_name in ["Red_Signal", "Yellow_Signal", "Green_Signal", "Flashing_Red_Signal", "Green_Right_Arrow"]:
        housing_w = int(w * 0.44)
        housing_h = int(h * 0.92)
        hx1, hy1 = (w - housing_w) // 2, (h - housing_h) // 2
        hx2, hy2 = hx1 + housing_w, hy1 + housing_h

        draw.rounded_rectangle([hx1, hy1, hx2, hy2], radius=10, fill=(28, 30, 34, 255), outline=(15, 15, 18, 255), width=2)
        light_r = int(housing_w * 0.35)

        y_red = hy1 + int(housing_h * 0.20)
        y_yellow = hy1 + int(housing_h * 0.50)
        y_green = hy1 + int(housing_h * 0.80)

        # Default off colors
        col_red = (60, 15, 15, 255)
        col_yellow = (60, 50, 10, 255)
        col_green = (10, 45, 25, 255)

        if class_name in ["Red_Signal", "Flashing_Red_Signal"]:
            col_red = (255, 30, 30, 255)
        elif class_name == "Yellow_Signal":
            col_yellow = (255, 200, 20, 255)
        elif class_name in ["Green_Signal", "Green_Right_Arrow"]:
            col_green = (30, 255, 100, 255)

        draw.ellipse([cx - light_r, y_red - light_r, cx + light_r, y_red + light_r], fill=col_red, outline=(20, 20, 20, 255), width=2)
        draw.ellipse([cx - light_r, y_yellow - light_r, cx + light_r, y_yellow + light_r], fill=col_yellow, outline=(20, 20, 20, 255), width=2)
        draw.ellipse([cx - light_r, y_green - light_r, cx + light_r, y_green + light_r], fill=col_green, outline=(20, 20, 20, 255), width=2)

        if class_name == "Green_Right_Arrow":
            draw.line([(cx - 7, y_green), (cx + 5, y_green)], fill=(0, 0, 0, 255), width=3)
            draw.polygon([(cx + 3, y_green - 6), (cx + 10, y_green), (cx + 3, y_green + 6)], fill=(0, 0, 0, 255))

    # 2. Pedestrian Signals
    elif class_name in ["Pedestrian_Signal_Stop", "Pedestrian_Signal_Walk"]:
        housing_w = int(w * 0.46)
        housing_h = int(h * 0.82)
        hx1, hy1 = (w - housing_w) // 2, (h - housing_h) // 2
        hx2, hy2 = hx1 + housing_w, hy1 + housing_h

        draw.rounded_rectangle([hx1, hy1, hx2, hy2], radius=8, fill=(25, 27, 30, 255), outline=(10, 10, 12, 255), width=2)
        light_r = int(housing_w * 0.35)
        y_top = hy1 + int(housing_h * 0.30)
        y_bot = hy1 + int(housing_h * 0.70)

        if class_name == "Pedestrian_Signal_Stop":
            draw.ellipse([cx - light_r, y_top - light_r, cx + light_r, y_top + light_r], fill=(250, 30, 30, 255))
            draw.ellipse([cx - light_r, y_bot - light_r, cx + light_r, y_bot + light_r], fill=(10, 35, 20, 255))
            draw.ellipse([cx - 4, y_top - 12, cx + 4, y_top - 4], fill=(255, 255, 255, 255))
            draw.rectangle([cx - 4, y_top - 3, cx + 4, y_top + 8], fill=(255, 255, 255, 255))
        else:
            draw.ellipse([cx - light_r, y_top - light_r, cx + light_r, y_top + light_r], fill=(50, 15, 15, 255))
            draw.ellipse([cx - light_r, y_bot - light_r, cx + light_r, y_bot + light_r], fill=(20, 240, 80, 255))
            draw.ellipse([cx - 3, y_bot - 12, cx + 5, y_bot - 4], fill=(255, 255, 255, 255))
            draw.line([(cx, y_bot - 3), (cx + 2, y_bot + 4), (cx + 8, y_bot + 12)], fill=(255, 255, 255, 255), width=3)
            draw.line([(cx, y_bot - 3), (cx - 4, y_bot + 6), (cx - 7, y_bot + 12)], fill=(255, 255, 255, 255), width=3)

    # 3. Stop Sign (Red Octagon)
    elif class_name == "Stop_Sign":
        margin = int(w * 0.12)
        r = (w // 2) - margin
        pts = [(cx + r * np.cos(np.deg2rad(i * 45 + 22.5)), cy + r * np.sin(np.deg2rad(i * 45 + 22.5))) for i in range(8)]
        draw.polygon(pts, fill=(210, 25, 25, 255))
        pts_in = [(cx + (r - 4) * np.cos(np.deg2rad(i * 45 + 22.5)), cy + (r - 4) * np.sin(np.deg2rad(i * 45 + 22.5))) for i in range(8)]
        draw.line(pts_in + [pts_in[0]], fill=(255, 255, 255, 255), width=2)
        draw.text((cx - 24, cy - 10), "STOP", fill=(255, 255, 255, 255))

    # 4. Give Way (Inverted Triangle)
    elif class_name == "Give_Way":
        pts = [(w // 2, int(h * 0.88)), (int(w * 0.12), int(h * 0.16)), (int(w * 0.88), int(h * 0.16))]
        draw.polygon(pts, fill=(220, 30, 30, 255))
        pts_in = [(w // 2, int(h * 0.76)), (int(w * 0.22), int(h * 0.24)), (int(w * 0.78), int(h * 0.24))]
        draw.polygon(pts_in, fill=(250, 250, 250, 255))

    # 5. Speed Limits (Circular Red Border)
    elif class_name.startswith("Speed_Limit_"):
        speed_num = class_name.split("_")[-1]
        margin = int(w * 0.12)
        draw.ellipse([margin, margin, w - margin, h - margin], fill=(225, 28, 28, 255))
        bw = 9
        draw.ellipse([margin + bw, margin + bw, w - margin - bw, h - margin - bw], fill=(250, 250, 250, 255))
        draw.text((cx - 14, cy - 10), speed_num, fill=(15, 15, 15, 255))

    # 6. No Entry (Red Circle with White Bar)
    elif class_name == "No_Entry":
        margin = int(w * 0.12)
        draw.ellipse([margin, margin, w - margin, h - margin], fill=(215, 25, 25, 255))
        bar_w, bar_h = int(w * 0.56), int(h * 0.16)
        draw.rectangle([cx - bar_w // 2, cy - bar_h // 2, cx + bar_w // 2, cy + bar_h // 2], fill=(255, 255, 255, 255))

    # 7. One Way
    elif class_name == "One_Way":
        margin = int(w * 0.12)
        draw.ellipse([margin, margin, w - margin, h - margin], fill=(220, 28, 28, 255))
        draw.ellipse([margin + 8, margin + 8, w - margin - 8, h - margin - 8], fill=(250, 250, 250, 255))
        draw.line([(cx, cy + 18), (cx, cy - 14)], fill=(15, 15, 15, 255), width=5)
        draw.polygon([(cx - 8, cy - 10), (cx, cy - 22), (cx + 8, cy - 10)], fill=(15, 15, 15, 255))

    # 8. Turn Prohibitions (Right Turn, U Turn, Overtaking, Horn Prohibited)
    elif class_name in ["Right_Turn_Prohibited", "U_Turn_Prohibited", "Overtaking_Prohibited", "Horn_Prohibited"]:
        margin = int(w * 0.12)
        draw.ellipse([margin, margin, w - margin, h - margin], fill=(220, 28, 28, 255))
        draw.ellipse([margin + 8, margin + 8, w - margin - 8, h - margin - 8], fill=(250, 250, 250, 255))

        if class_name == "Right_Turn_Prohibited":
            draw.line([(cx - 10, cy + 12), (cx - 10, cy), (cx + 8, cy)], fill=(15, 15, 15, 255), width=4)
            draw.polygon([(cx + 6, cy - 6), (cx + 15, cy), (cx + 6, cy + 6)], fill=(15, 15, 15, 255))
        elif class_name == "U_Turn_Prohibited":
            draw.arc([cx - 12, cy - 14, cx + 8, cy + 10], start=180, end=0, fill=(15, 15, 15, 255), width=4)
            draw.line([(cx - 12, cy - 2), (cx - 12, cy + 14)], fill=(15, 15, 15, 255), width=4)
            draw.line([(cx + 8, cy - 2), (cx + 8, cy + 14)], fill=(15, 15, 15, 255), width=4)
            draw.polygon([(cx - 17, cy + 10), (cx - 12, cy + 18), (cx - 7, cy + 10)], fill=(15, 15, 15, 255))
        elif class_name == "Horn_Prohibited":
            draw.rectangle([cx - 14, cy - 4, cx + 2, cy + 4], fill=(15, 15, 15, 255))
            draw.polygon([(cx + 2, cy - 4), (cx + 12, cy - 10), (cx + 12, cy + 10), (cx + 2, cy + 4)], fill=(15, 15, 15, 255))
            draw.ellipse([cx - 18, cy - 6, cx - 12, cy + 6], fill=(15, 15, 15, 255))
        elif class_name == "Overtaking_Prohibited":
            draw.rectangle([cx - 16, cy - 6, cx - 4, cy + 8], fill=(220, 28, 28, 255))
            draw.rectangle([cx + 2, cy - 6, cx + 14, cy + 8], fill=(15, 15, 15, 255))

        # Red diagonal prohibition bar
        draw.line([(cx - 24, cy - 24), (cx + 24, cy + 24)], fill=(220, 28, 28, 255), width=5)

    # 9. Compulsory Blue Signs
    elif class_name in ["Compulsory_Ahead", "Compulsory_Turn_Right", "Compulsory_Turn_Left", "Compulsory_Roundabout", "Compulsory_Sound_Horn"]:
        margin = int(w * 0.12)
        draw.ellipse([margin, margin, w - margin, h - margin], fill=(28, 95, 215, 255))
        draw.ellipse([margin + 3, margin + 3, w - margin - 3, h - margin - 3], outline=(255, 255, 255, 255), width=2)

        if class_name == "Compulsory_Ahead":
            draw.line([(cx, cy + 16), (cx, cy - 12)], fill=(255, 255, 255, 255), width=5)
            draw.polygon([(cx - 8, cy - 8), (cx, cy - 20), (cx + 8, cy - 8)], fill=(255, 255, 255, 255))
        elif class_name == "Compulsory_Turn_Right":
            draw.line([(cx - 12, cy), (cx + 10, cy)], fill=(255, 255, 255, 255), width=5)
            draw.polygon([(cx + 6, cy - 8), (cx + 16, cy), (cx + 6, cy + 8)], fill=(255, 255, 255, 255))
        elif class_name == "Compulsory_Turn_Left":
            draw.line([(cx + 12, cy), (cx - 10, cy)], fill=(255, 255, 255, 255), width=5)
            draw.polygon([(cx - 6, cy - 8), (cx - 16, cy), (cx - 6, cy + 8)], fill=(255, 255, 255, 255))
        elif class_name == "Compulsory_Roundabout":
            draw.arc([cx - 16, cy - 16, cx + 16, cy + 16], start=30, end=330, fill=(255, 255, 255, 255), width=4)
            draw.polygon([(cx + 12, cy - 8), (cx + 18, cy - 4), (cx + 12, cy)], fill=(255, 255, 255, 255))
            draw.polygon([(cx - 18, cy + 4), (cx - 12, cy + 8), (cx - 12, cy)], fill=(255, 255, 255, 255))
        elif class_name == "Compulsory_Sound_Horn":
            draw.rectangle([cx - 12, cy - 4, cx + 2, cy + 4], fill=(255, 255, 255, 255))
            draw.polygon([(cx + 2, cy - 4), (cx + 12, cy - 10), (cx + 12, cy + 10), (cx + 2, cy + 4)], fill=(255, 255, 255, 255))

    # 10. Cautionary Triangular Signs
    elif class_name in ["Right_Hand_Curve", "Left_Hand_Curve", "Narrow_Road_Ahead", "Pedestrian_Crossing", "School_Ahead", "Roundabout_Ahead", "Speed_Breaker_Ahead", "Men_At_Work"]:
        pts = [(cx, int(h * 0.12)), (int(w * 0.10), int(h * 0.88)), (int(w * 0.90), int(h * 0.88))]
        draw.polygon(pts, fill=(225, 30, 30, 255))
        pts_in = [(cx, int(h * 0.25)), (int(w * 0.22), int(h * 0.80)), (int(w * 0.78), int(h * 0.80))]
        draw.polygon(pts_in, fill=(255, 255, 255, 255))

        if class_name == "Right_Hand_Curve":
            draw.arc([cx - 16, cy - 10, cx + 8, cy + 18], start=180, end=270, fill=(20, 20, 20, 255), width=4)
            draw.line([(cx - 4, cy - 10), (cx + 8, cy - 10)], fill=(20, 20, 20, 255), width=4)
            draw.polygon([(cx + 6, cy - 16), (cx + 14, cy - 10), (cx + 6, cy - 4)], fill=(20, 20, 20, 255))
        elif class_name == "Left_Hand_Curve":
            draw.arc([cx - 8, cy - 10, cx + 16, cy + 18], start=270, end=360, fill=(20, 20, 20, 255), width=4)
            draw.line([(cx - 8, cy - 10), (cx + 4, cy - 10)], fill=(20, 20, 20, 255), width=4)
            draw.polygon([(cx - 6, cy - 16), (cx - 14, cy - 10), (cx - 6, cy - 4)], fill=(20, 20, 20, 255))
        elif class_name == "Narrow_Road_Ahead":
            draw.line([(cx - 14, cy + 15), (cx - 14, cy + 4), (cx - 6, cy - 10)], fill=(20, 20, 20, 255), width=4)
            draw.line([(cx + 14, cy + 15), (cx + 14, cy + 4), (cx + 6, cy - 10)], fill=(20, 20, 20, 255), width=4)
        elif class_name == "Pedestrian_Crossing":
            draw.ellipse([cx - 4, cy - 14, cx + 4, cy - 6], fill=(20, 20, 20, 255))
            draw.line([(cx, cy - 5), (cx, cy + 6)], fill=(20, 20, 20, 255), width=3)
            draw.line([(cx, cy + 6), (cx + 5, cy + 15)], fill=(20, 20, 20, 255), width=3)
            draw.line([(cx, cy + 6), (cx - 5, cy + 15)], fill=(20, 20, 20, 255), width=3)
        elif class_name == "School_Ahead":
            draw.ellipse([cx - 7, cy - 14, cx - 1, cy - 8], fill=(20, 20, 20, 255))
            draw.line([(cx - 4, cy - 7), (cx - 4, cy + 8)], fill=(20, 20, 20, 255), width=3)
            draw.ellipse([cx + 2, cy - 10, cx + 7, cy - 5], fill=(20, 20, 20, 255))
            draw.line([(cx + 5, cy - 4), (cx + 5, cy + 8)], fill=(20, 20, 20, 255), width=2)
        elif class_name == "Speed_Breaker_Ahead":
            draw.arc([cx - 16, cy, cx + 16, cy + 18], start=180, end=360, fill=(20, 20, 20, 255), width=4)
            draw.line([(cx - 20, cy + 9), (cx - 16, cy + 9)], fill=(20, 20, 20, 255), width=3)
            draw.line([(cx + 16, cy + 9), (cx + 20, cy + 9)], fill=(20, 20, 20, 255), width=3)
        elif class_name == "Men_At_Work":
            draw.ellipse([cx - 2, cy - 12, cx + 4, cy - 6], fill=(20, 20, 20, 255))
            draw.line([(cx + 1, cy - 5), (cx - 4, cy + 6)], fill=(20, 20, 20, 255), width=3)
            draw.line([(cx - 4, cy + 6), (cx + 10, cy + 12)], fill=(20, 20, 20, 255), width=2)
            draw.line([(cx + 10, cy + 10), (cx + 15, cy + 14)], fill=(20, 20, 20, 255), width=3)

    # 11. Informatory Signs (Blue Rectangles)
    elif class_name in ["Hospital_Sign", "Petrol_Pump"]:
        draw.rounded_rectangle([int(w * 0.14), int(h * 0.14), int(w * 0.86), int(h * 0.86)], radius=6, fill=(25, 95, 215, 255))
        draw.rounded_rectangle([int(w * 0.22), int(h * 0.22), int(w * 0.78), int(h * 0.78)], radius=4, fill=(255, 255, 255, 255))

        if class_name == "Hospital_Sign":
            draw.rectangle([cx - 3, cy - 14, cx + 3, cy + 14], fill=(220, 28, 28, 255))
            draw.rectangle([cx - 14, cy - 3, cx + 14, cy + 3], fill=(220, 28, 28, 255))
        elif class_name == "Petrol_Pump":
            draw.rectangle([cx - 8, cy - 10, cx + 4, cy + 12], fill=(20, 20, 20, 255))
            draw.arc([cx + 2, cy - 8, cx + 12, cy + 4], start=270, end=90, fill=(20, 20, 20, 255), width=2)

    return canvas


def apply_photorealistic_augmentation(img_rgba, bg_bgr, is_background_class=False):
    """
    Blends template onto Indian road background texture with realistic physics:
    illumination variation, motion blur, and sensor grain.
    """
    h, w = bg_bgr.shape[:2]
    bg_rgb = cv2.cvtColor(bg_bgr, cv2.COLOR_BGR2RGB)

    # If background class (Normal_Road_No_Sign), return augmented road directly!
    if is_background_class:
        jittered = bg_rgb.copy()
        brightness = random.uniform(0.70, 1.30)
        contrast = random.uniform(0.75, 1.25)
        jittered = np.clip(jittered.astype(np.float32) * contrast * brightness, 0, 255).astype(np.uint8)
        if random.random() < 0.35:
            noise = np.random.normal(0, random.uniform(3, 8), jittered.shape).astype(np.int16)
            jittered = np.clip(jittered.astype(np.int16) + noise, 0, 255).astype(np.uint8)
        return jittered

    template_np = np.array(img_rgba)
    angle = random.uniform(-12, 12)
    scale = random.uniform(0.78, 1.05)
    M = cv2.getRotationMatrix2D((w // 2, h // 2), angle, scale)
    transformed_template = cv2.warpAffine(
        template_np, M, (w, h),
        flags=cv2.INTER_LINEAR,
        borderMode=cv2.BORDER_CONSTANT,
        borderValue=(0, 0, 0, 0)
    )

    alpha = transformed_template[:, :, 3].astype(np.float32) / 255.0
    alpha = np.expand_dims(alpha, axis=2)
    fg_rgb = transformed_template[:, :, :3]

    blended = (fg_rgb * alpha + bg_rgb * (1.0 - alpha)).astype(np.uint8)

    brightness = random.uniform(0.75, 1.25)
    contrast = random.uniform(0.80, 1.20)
    jittered = np.clip(blended.astype(np.float32) * contrast * brightness, 0, 255).astype(np.uint8)

    if random.random() < 0.3:
        k_size = random.choice([3, 5])
        kernel = np.zeros((k_size, k_size))
        kernel[int((k_size - 1) / 2), :] = np.ones(k_size) / k_size
        jittered = cv2.filter2D(jittered, -1, kernel)
    elif random.random() < 0.5:
        noise = np.random.normal(0, random.uniform(3, 8), jittered.shape).astype(np.int16)
        jittered = np.clip(jittered.astype(np.int16) + noise, 0, 255).astype(np.uint8)

    return jittered


def build_dataset(output_dir="data/dataset", samples_dir="data/samples", samples_per_class=65):
    """
    Generates balanced training dataset & high-resolution Indian road sign gallery previews.
    """
    os.makedirs(output_dir, exist_ok=True)
    os.makedirs(samples_dir, exist_ok=True)

    print("Loading Indian road textures from ITD...")
    backgrounds = load_itd_backgrounds()
    print(f"Loaded {len(backgrounds)} real road background textures.")

    class_names = list(CLASSES.keys())
    total_images = 0

    for idx, class_name in enumerate(class_names):
        print(f"Generating [{idx+1}/{len(class_names)}] {class_name}...")
        class_folder = os.path.join(output_dir, class_name)
        os.makedirs(class_folder, exist_ok=True)

        is_bg = (class_name == "Normal_Road_No_Sign")
        master_img = draw_master_template(class_name, size=(128, 128))

        # Save gallery sample
        if is_bg:
            bg_raw = random.choice(backgrounds).copy()
            cv2.imwrite(os.path.join(samples_dir, f"{class_name}.jpg"), bg_raw)
        else:
            # Composite on dark asphalt base
            bg_pil = Image.fromarray(np.full((128, 128, 3), (35, 38, 42), dtype=np.uint8))
            bg_pil.paste(master_img, (0, 0), master_img)
            bg_pil.save(os.path.join(samples_dir, f"{class_name}.jpg"), "JPEG", quality=95)

        for i in range(samples_per_class):
            bg = random.choice(backgrounds).copy()
            template = draw_master_template(class_name, size=(128, 128))
            sample_img = apply_photorealistic_augmentation(template, bg, is_background_class=is_bg)
            sample_64 = cv2.resize(sample_img, (64, 64), interpolation=cv2.INTER_AREA)

            img_path = os.path.join(class_folder, f"{class_name}_{i:04d}.jpg")
            cv2.imwrite(img_path, cv2.cvtColor(sample_64, cv2.COLOR_RGB2BGR))
            total_images += 1

    print(f"\nGenerated {total_images} samples across {len(class_names)} Indian sign & signal classes.")
    return class_names


if __name__ == "__main__":
    build_dataset(samples_per_class=65)
