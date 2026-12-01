import sqlite3
import os
from datetime import datetime

CATALOG = {
    # 1. MANDATORY / REGULATORY SIGNS
    'Stop_Sign.jpg': {
        'class_key': 'Stop_Sign',
        'display_name': 'Stop Sign',
        'marathi_name': 'थांबा (Stop)',
        'category': 'mandatory',
        'action': 'COME TO A COMPLETE HALT',
        'meaning': 'Mandatory stop before the stop line or crosswalk. Yield right of way to vehicles on the priority road.',
        'penalty': '₹1,000 - ₹5,000 fine (Sec 119 MVA)',
        'irc_code': 'IRC:67-REG-01',
        'mva_section': 'Sec 119 / 177 MVA',
        'shape': 'Octagonal Red Disk with White Border',
        'color': '#ef4444'
    },
    'Give_Way.jpg': {
        'class_key': 'Give_Way',
        'display_name': 'Give Way / Yield',
        'marathi_name': 'रस्ता द्या (Give Way)',
        'category': 'mandatory',
        'action': 'SLOW DOWN & YIELD RIGHT OF WAY',
        'meaning': 'Slow down and surrender right-of-way to main road traffic. Stop if necessary to avoid collision.',
        'penalty': '₹1,000 fine (Sec 119 MVA)',
        'irc_code': 'IRC:67-REG-02',
        'mva_section': 'Sec 119 MVA',
        'shape': 'Inverted Equilateral Triangle with Red Border',
        'color': '#dc2626'
    },
    'No_Entry.jpg': {
        'class_key': 'No_Entry',
        'display_name': 'No Entry',
        'marathi_name': 'प्रवेश बंद (No Entry)',
        'category': 'mandatory',
        'action': 'DO NOT ENTER THIS ROADWAY',
        'meaning': 'Vehicular entry strictly prohibited in this direction. Often indicates one-way street opposite direction.',
        'penalty': '₹1,000 - ₹2,000 (Sec 119 MVA)',
        'irc_code': 'IRC:67-REG-03',
        'mva_section': 'Sec 119 MVA',
        'shape': 'Red Circle with Horizontal White Bar',
        'color': '#ef4444'
    },
    'One_Way.jpg': {
        'class_key': 'One_Way',
        'display_name': 'One Way Traffic',
        'marathi_name': 'एकतर्फी वाहतूक (One Way)',
        'category': 'mandatory',
        'action': 'DRIVE IN DESIGNATED DIRECTION ONLY',
        'meaning': 'Vehicles are permitted to travel only in the direction shown by the arrow. Opposite driving is illegal.',
        'penalty': '₹1,000 - ₹2,000 fine (Sec 119 MVA)',
        'irc_code': 'IRC:67-REG-04',
        'mva_section': 'Sec 119 MVA',
        'shape': 'Circular Disk with Directional Arrow',
        'color': '#3b82f6'
    },
    'Turn_Right_Mandatory.jpg': {
        'class_key': 'Turn_Right_Mandatory',
        'display_name': 'Compulsory Turn Right',
        'marathi_name': 'उजवीकडे वळणे बंधनकारक',
        'category': 'mandatory',
        'action': 'TURN RIGHT COMPULSORILY',
        'meaning': 'Vehicular traffic must make a right turn at the upcoming intersection. Going straight or left is prohibited.',
        'penalty': '₹1,000 fine (Sec 119 MVA)',
        'irc_code': 'IRC:67-REG-05',
        'mva_section': 'Sec 119 MVA',
        'shape': 'Blue Circle with White Right Arrow',
        'color': '#2563eb'
    },
    'Compulsory_Turn_Left.jpg': {
        'class_key': 'Compulsory_Turn_Left',
        'display_name': 'Compulsory Turn Left',
        'marathi_name': 'डावीकडे वळणे बंधनकारक',
        'category': 'mandatory',
        'action': 'TURN LEFT COMPULSORILY',
        'meaning': 'Vehicular traffic must make a left turn at the intersection. No other maneuver is permitted.',
        'penalty': '₹1,000 fine (Sec 119 MVA)',
        'irc_code': 'IRC:67-REG-06',
        'mva_section': 'Sec 119 MVA',
        'shape': 'Blue Circle with White Left Arrow',
        'color': '#2563eb'
    },
    'Compulsory_Ahead.jpg': {
        'class_key': 'Compulsory_Ahead',
        'display_name': 'Compulsory Ahead Only',
        'marathi_name': 'पुढे जाणे बंधनकारक',
        'category': 'mandatory',
        'action': 'PROCEED STRAIGHT ONLY',
        'meaning': 'Vehicles must travel straight ahead. Turning left or right into intersecting lanes is strictly disallowed.',
        'penalty': '₹1,000 fine (Sec 119 MVA)',
        'irc_code': 'IRC:67-REG-07',
        'mva_section': 'Sec 119 MVA',
        'shape': 'Blue Circle with Straight Arrow',
        'color': '#2563eb'
    },
    'Compulsory_Ahead_Right.jpg': {
        'class_key': 'Compulsory_Ahead_Right',
        'display_name': 'Compulsory Ahead or Turn Right',
        'marathi_name': 'पुढे जा किंवा उजवीकडे वळा',
        'category': 'mandatory',
        'action': 'PROCEED STRAIGHT OR TURN RIGHT',
        'meaning': 'Traffic must either proceed straight ahead or make a right turn. Left turns are strictly prohibited.',
        'penalty': '₹1,000 fine (Sec 119 MVA)',
        'irc_code': 'IRC:67-REG-08',
        'mva_section': 'Sec 119 MVA',
        'shape': 'Blue Circle with Bifurcated Arrow',
        'color': '#2563eb'
    },
    'Compulsory_Ahead_Left.jpg': {
        'class_key': 'Compulsory_Ahead_Left',
        'display_name': 'Compulsory Ahead or Turn Left',
        'marathi_name': 'पुढे जा किंवा डावीकडे वळा',
        'category': 'mandatory',
        'action': 'PROCEED STRAIGHT OR TURN LEFT',
        'meaning': 'Traffic must either go straight ahead or make a left turn. Right turns are strictly prohibited.',
        'penalty': '₹1,000 fine (Sec 119 MVA)',
        'irc_code': 'IRC:67-REG-09',
        'mva_section': 'Sec 119 MVA',
        'shape': 'Blue Circle with Bifurcated Arrow',
        'color': '#2563eb'
    },
    'Compulsory_Keep_Left.jpg': {
        'class_key': 'Compulsory_Keep_Left',
        'display_name': 'Compulsory Keep Left',
        'marathi_name': 'डाव्या बाजूने जाणे बंधनकारक',
        'category': 'mandatory',
        'action': 'KEEP TO THE LEFT SIDE OF DIVIDER',
        'meaning': 'Vehicles must pass on the left side of the road median, traffic island, or safety barrier.',
        'penalty': '₹1,000 fine (Sec 119 MVA)',
        'irc_code': 'IRC:67-REG-10',
        'mva_section': 'Sec 119 MVA',
        'shape': 'Blue Circle with Diagonal Downward Left Arrow',
        'color': '#2563eb'
    },
    'Compulsory_Cycle_Track.jpg': {
        'class_key': 'Compulsory_Cycle_Track',
        'display_name': 'Compulsory Cycle Track',
        'marathi_name': 'सायकल ट्रॅक बंधनकारक',
        'category': 'mandatory',
        'action': 'CYCLISTS MUST USE THIS DEDICATED TRACK',
        'meaning': 'Cyclists must use this separated cycle track. Motorized vehicles are strictly barred from entry.',
        'penalty': '₹500 fine (Sec 177 MVA)',
        'irc_code': 'IRC:67-REG-11',
        'mva_section': 'Sec 119 / 177 MVA',
        'shape': 'Blue Circle with White Bicycle Symbol',
        'color': '#2563eb'
    },
    'Compulsory_Sound_Horn.jpg': {
        'class_key': 'Compulsory_Sound_Horn',
        'display_name': 'Compulsory Sound Horn',
        'marathi_name': 'हॉर्न वाजवणे बंधनकारक',
        'category': 'mandatory',
        'action': 'SOUND HORN BEFORE BLIND CURVE',
        'meaning': 'Drivers must sound electric horn to alert opposing vehicles before entering blind hairpin bends or hill curves.',
        'penalty': '₹500 fine (Sec 177 MVA)',
        'irc_code': 'IRC:67-REG-12',
        'mva_section': 'Sec 119 MVA',
        'shape': 'Blue Circle with White Horn Symbol',
        'color': '#2563eb'
    },
    'Compulsory_Roundabout.jpg': {
        'class_key': 'Compulsory_Roundabout',
        'display_name': 'Compulsory Roundabout',
        'marathi_name': 'गोल चक्कर मार्ग बंधनकारक',
        'category': 'mandatory',
        'action': 'FOLLOW ROTARY CIRCULATION DIRECTION',
        'meaning': 'Traffic entering the rotary must travel clockwise and yield right of way to vehicles already in the roundabout.',
        'penalty': '₹1,000 fine (Sec 119 MVA)',
        'irc_code': 'IRC:67-REG-13',
        'mva_section': 'Sec 119 MVA',
        'shape': 'Blue Circle with Rotary Flow Arrows',
        'color': '#2563eb'
    },
    'Right_Turn_Prohibited.jpg': {
        'class_key': 'Right_Turn_Prohibited',
        'display_name': 'Right Turn Prohibited',
        'marathi_name': 'उजवे वळण मनाई',
        'category': 'mandatory',
        'action': 'DO NOT TURN RIGHT',
        'meaning': 'Right turns are prohibited at this junction to prevent opposing traffic gridlock and accidents.',
        'penalty': '₹1,000 fine (Sec 119 MVA)',
        'irc_code': 'IRC:67-REG-14',
        'mva_section': 'Sec 119 MVA',
        'shape': 'Red Circle with Slashed Right Arrow',
        'color': '#ef4444'
    },
    'U_Turn_Prohibited.jpg': {
        'class_key': 'U_Turn_Prohibited',
        'display_name': 'U-Turn Prohibited',
        'marathi_name': 'यू-टर्न मनाई',
        'category': 'mandatory',
        'action': 'DO NOT MAKE U-TURN',
        'meaning': 'Reversing vehicle direction via a U-turn is strictly forbidden across this median or intersection.',
        'penalty': '₹1,000 fine (Sec 119 MVA)',
        'irc_code': 'IRC:67-REG-15',
        'mva_section': 'Sec 119 MVA',
        'shape': 'Red Circle with Slashed U-Turn Arrow',
        'color': '#ef4444'
    },
    'Overtaking_Prohibited.jpg': {
        'class_key': 'Overtaking_Prohibited',
        'display_name': 'Overtaking Prohibited',
        'marathi_name': 'ओव्हरटेक करण्यास मनाई',
        'category': 'mandatory',
        'action': 'DO NOT OVERTAKE AHEAD',
        'meaning': 'Overtaking any moving vehicle is strictly prohibited due to limited sight distance or heavy opposing flow.',
        'penalty': '₹1,000 - ₹5,000 fine (Sec 184 MVA)',
        'irc_code': 'IRC:67-REG-16',
        'mva_section': 'Sec 119 / 184 MVA',
        'shape': 'Red Circle with Dual Cars Symbol',
        'color': '#ef4444'
    },
    'Horn_Prohibited.jpg': {
        'class_key': 'Horn_Prohibited',
        'display_name': 'Horn Prohibited (Silence Zone)',
        'marathi_name': 'हॉर्न वाजवण्यास बंदी (शांतता क्षेत्र)',
        'category': 'mandatory',
        'action': 'SILENCE ZONE - DO NOT HONK',
        'meaning': 'Designated silence zone around hospitals, courts, schools, and religious sites. Honking is an offense.',
        'penalty': '₹1,000 - ₹2,000 fine (Sec 194F MVA)',
        'irc_code': 'IRC:67-REG-17',
        'mva_section': 'Sec 194F MVA',
        'shape': 'Red Circle with Slashed Horn Symbol',
        'color': '#ef4444'
    },
    'No_Parking.jpg': {
        'class_key': 'No_Parking',
        'display_name': 'No Parking',
        'marathi_name': 'पार्किंग मनाई (No Parking)',
        'category': 'mandatory',
        'action': 'DO NOT PARK VEHICLE HERE',
        'meaning': 'Vehicles must not be parked on this roadway. Stopping momentarily to pick up or set down passengers is allowed.',
        'penalty': '₹500 - ₹1,000 + Vehicle Towing Charges',
        'irc_code': 'IRC:67-REG-18',
        'mva_section': 'Sec 122 / 177 MVA',
        'shape': 'Blue Disk with Red Border and Single Slash',
        'color': '#ef4444'
    },
    'No_Stopping.jpg': {
        'class_key': 'No_Stopping',
        'display_name': 'No Stopping or Standing',
        'marathi_name': 'थांबण्यास सक्त मनाई (No Stopping)',
        'category': 'mandatory',
        'action': 'DO NOT STOP VEHICLE UNDER ANY CIRCUMSTANCES',
        'meaning': 'Vehicles must not be stopped or parked for any duration. Road must remain entirely free-flowing.',
        'penalty': '₹1,000 fine + Immediate Towing',
        'irc_code': 'IRC:67-REG-19',
        'mva_section': 'Sec 122 / 177 MVA',
        'shape': 'Blue Disk with Red Border and Cross Slashes (X)',
        'color': '#ef4444'
    },
    'Speed_Limit_20.jpg': {
        'class_key': 'Speed_Limit_20',
        'display_name': 'Speed Limit 20 km/h',
        'marathi_name': 'गती मर्यादा २० किमी/तास',
        'category': 'mandatory',
        'action': 'RESTRICT SPEED TO 20 KM/H',
        'meaning': 'Maximum legal driving speed is 20 km/h. Applies inside school zones, hospital premises, and busy markets.',
        'penalty': '₹1,000 - ₹2,000 fine (Sec 183 MVA)',
        'irc_code': 'IRC:67-REG-20',
        'mva_section': 'Sec 112 / 183 MVA',
        'shape': 'Red Circle with Black Numeral 20',
        'color': '#ef4444'
    },
    'Speed_Limit_40.jpg': {
        'class_key': 'Speed_Limit_40',
        'display_name': 'Speed Limit 40 km/h',
        'marathi_name': 'गती मर्यादा ४० किमी/तास',
        'category': 'mandatory',
        'action': 'RESTRICT SPEED TO 40 KM/H',
        'meaning': 'Maximum legal speed is 40 km/h. Standard urban arterial road speed limit across Indian metropolitan cities.',
        'penalty': '₹1,000 - ₹2,000 fine (Sec 183 MVA)',
        'irc_code': 'IRC:67-REG-21',
        'mva_section': 'Sec 112 / 183 MVA',
        'shape': 'Red Circle with Black Numeral 40',
        'color': '#ef4444'
    },
    'Speed_Limit_60.jpg': {
        'class_key': 'Speed_Limit_60',
        'display_name': 'Speed Limit 60 km/h',
        'marathi_name': 'गती मर्यादा ६० किमी/तास',
        'category': 'mandatory',
        'action': 'RESTRICT SPEED TO 60 KM/H',
        'meaning': 'Maximum legal speed is 60 km/h. Standard speed on multi-lane ring roads and outer urban flyovers.',
        'penalty': '₹1,000 - ₹2,000 fine (Sec 183 MVA)',
        'irc_code': 'IRC:67-REG-22',
        'mva_section': 'Sec 112 / 183 MVA',
        'shape': 'Red Circle with Black Numeral 60',
        'color': '#ef4444'
    },
    'Speed_Limit_80.jpg': {
        'class_key': 'Speed_Limit_80',
        'display_name': 'Speed Limit 80 km/h',
        'marathi_name': 'गती मर्यादा ८० किमी/तास',
        'category': 'mandatory',
        'action': 'RESTRICT SPEED TO 80 KM/H',
        'meaning': 'Maximum speed 80 km/h. Standard speed for dual-carriageway National and State Highways across India.',
        'penalty': '₹1,000 - ₹2,000 fine (Sec 183 MVA)',
        'irc_code': 'IRC:67-REG-23',
        'mva_section': 'Sec 112 / 183 MVA',
        'shape': 'Red Circle with Black Numeral 80',
        'color': '#ef4444'
    },
    'Height_Limit.jpg': {
        'class_key': 'Height_Limit',
        'display_name': 'Height Limit (3.5m)',
        'marathi_name': 'उंची मर्यादा (३.५ मी)',
        'category': 'mandatory',
        'action': 'NO VEHICLES EXCEEDING 3.5M HEIGHT',
        'meaning': 'Vehicles with cargo or body height exceeding 3.5 meters are strictly prohibited due to low bridges or wires.',
        'penalty': '₹2,000 - ₹5,000 fine (Sec 113 MVA)',
        'irc_code': 'IRC:67-REG-24',
        'mva_section': 'Sec 113 MVA',
        'shape': 'Red Circle with Vertical Clearance Arrows',
        'color': '#ef4444'
    },
    'Weight_Limit.jpg': {
        'class_key': 'Weight_Limit',
        'display_name': 'Load Limit (5T)',
        'marathi_name': 'वजन मर्यादा (५ टन)',
        'category': 'mandatory',
        'action': 'NO VEHICLES OVER 5 TONNES GROSS WEIGHT',
        'meaning': 'Total registered laden weight must not exceed 5 metric tonnes to preserve weak bridge or road structures.',
        'penalty': '₹20,000 + ₹2,000 per extra tonne (Sec 194 MVA)',
        'irc_code': 'IRC:67-REG-25',
        'mva_section': 'Sec 113 / 194 MVA',
        'shape': 'Red Circle with Black Numeral 5T',
        'color': '#ef4444'
    },
    'Axle_Load_Limit.jpg': {
        'class_key': 'Axle_Load_Limit',
        'display_name': 'Axle Load Limit (4T)',
        'marathi_name': 'अ‍ॅक्सल भार मर्यादा (४ टन)',
        'category': 'mandatory',
        'action': 'MAXIMUM 4 TONNES PER AXLE',
        'meaning': 'Weight transmitted to the road surface by any single axle must not exceed 4 metric tonnes.',
        'penalty': '₹20,000 fine (Sec 194 MVA)',
        'irc_code': 'IRC:67-REG-26',
        'mva_section': 'Sec 114 / 194 MVA',
        'shape': 'Red Circle with Axle Diagram',
        'color': '#ef4444'
    },
    'Length_Limit.jpg': {
        'class_key': 'Length_Limit',
        'display_name': 'Length Limit (10m)',
        'marathi_name': 'लांबी मर्यादा (१० मी)',
        'category': 'mandatory',
        'action': 'MAXIMUM VEHICLE LENGTH 10 METERS',
        'meaning': 'Vehicles or combinations longer than 10 meters cannot negotiate narrow curves or turns ahead.',
        'penalty': '₹2,000 fine (Sec 113 MVA)',
        'irc_code': 'IRC:67-REG-27',
        'mva_section': 'Sec 113 MVA',
        'shape': 'Red Circle with Horizontal Clearance Arrows',
        'color': '#ef4444'
    },
    'Restriction_Ends.jpg': {
        'class_key': 'Restriction_Ends',
        'display_name': 'Restriction Ends Sign',
        'marathi_name': 'सर्व निर्बंध समाप्त',
        'category': 'mandatory',
        'action': 'STANDARD ROAD REGULATIONS RESUME',
        'meaning': 'Indicates the cancellation of previous specific mandatory prohibitions (such as speed limits or no overtaking).',
        'penalty': 'None (Informative Resumption)',
        'irc_code': 'IRC:67-REG-28',
        'mva_section': 'Sec 119 MVA',
        'shape': 'White Circle with Diagonal Black Hatching',
        'color': '#64748b'
    },

    # 2. CAUTIONARY / WARNING SIGNS
    'Right_Hand_Curve.jpg': {
        'class_key': 'Right_Hand_Curve',
        'display_name': 'Right Hand Curve Ahead',
        'marathi_name': 'उजवीकडे वळण रस्ता',
        'category': 'cautionary',
        'action': 'REDUCE SPEED & STEER RIGHT',
        'meaning': 'Sharp right curve in the roadway ahead. Reduce speed, stay in your lane, and do not overtake.',
        'penalty': '₹1,000 fine if driven recklessly',
        'irc_code': 'IRC:67-WARN-01',
        'mva_section': 'Sec 119 MVA',
        'shape': 'Equilateral Triangle with Red Border',
        'color': '#f59e0b'
    },
    'Left_Hand_Curve.jpg': {
        'class_key': 'Left_Hand_Curve',
        'display_name': 'Left Hand Curve Ahead',
        'marathi_name': 'डावीकडे वळण रस्ता',
        'category': 'cautionary',
        'action': 'REDUCE SPEED & STEER LEFT',
        'meaning': 'Sharp left curve ahead. Reduce speed and keep to the left edge of your lane.',
        'penalty': '₹1,000 fine if driven recklessly',
        'irc_code': 'IRC:67-WARN-02',
        'mva_section': 'Sec 119 MVA',
        'shape': 'Equilateral Triangle with Red Border',
        'color': '#f59e0b'
    },
    'Right_Hairpin_Bend.jpg': {
        'class_key': 'Right_Hairpin_Bend',
        'display_name': 'Right Hairpin Bend Ahead',
        'marathi_name': 'उजवे हेअरपिन तीव्र वळण',
        'category': 'cautionary',
        'action': 'SHIFT TO LOWER GEAR & SOUND HORN',
        'meaning': 'Extremely sharp 180-degree hairpin turn to the right ahead on ghat or hill roads. Sound horn and drive slow.',
        'penalty': '₹1,000 fine (Sec 119 MVA)',
        'irc_code': 'IRC:67-WARN-03',
        'mva_section': 'Sec 119 MVA',
        'shape': 'Equilateral Triangle with U-Turn Arrow',
        'color': '#f59e0b'
    },
    'Left_Hairpin_Bend.jpg': {
        'class_key': 'Left_Hairpin_Bend',
        'display_name': 'Left Hairpin Bend Ahead',
        'marathi_name': 'डावे हेअरपिन तीव्र वळण',
        'category': 'cautionary',
        'action': 'SHIFT TO LOWER GEAR & CAUTION',
        'meaning': 'Extremely sharp 180-degree hairpin turn to the left ahead. Maintain low gear and do not attempt overtaking.',
        'penalty': '₹1,000 fine (Sec 119 MVA)',
        'irc_code': 'IRC:67-WARN-04',
        'mva_section': 'Sec 119 MVA',
        'shape': 'Equilateral Triangle with U-Turn Arrow',
        'color': '#f59e0b'
    },
    'Right_Reverse_Bend.jpg': {
        'class_key': 'Right_Reverse_Bend',
        'display_name': 'Right Reverse Bend Ahead',
        'marathi_name': 'उजवे नागमोडी वळण',
        'category': 'cautionary',
        'action': 'PREPARE FOR DOUBLE CURVE (RIGHT THEN LEFT)',
        'meaning': 'Road curves to the right and then immediately reverses to the left in a zig-zag configuration.',
        'penalty': '₹1,000 fine (Sec 119 MVA)',
        'irc_code': 'IRC:67-WARN-05',
        'mva_section': 'Sec 119 MVA',
        'shape': 'Equilateral Triangle with Z-Arrow',
        'color': '#f59e0b'
    },
    'Left_Reverse_Bend.jpg': {
        'class_key': 'Left_Reverse_Bend',
        'display_name': 'Left Reverse Bend Ahead',
        'marathi_name': 'डावे नागमोडी वळण',
        'category': 'cautionary',
        'action': 'PREPARE FOR DOUBLE CURVE (LEFT THEN RIGHT)',
        'meaning': 'Road curves to the left and then reverses immediately to the right.',
        'penalty': '₹1,000 fine (Sec 119 MVA)',
        'irc_code': 'IRC:67-WARN-06',
        'mva_section': 'Sec 119 MVA',
        'shape': 'Equilateral Triangle with Z-Arrow',
        'color': '#f59e0b'
    },
    'Steep_Ascent.jpg': {
        'class_key': 'Steep_Ascent',
        'display_name': 'Steep Ascent Ahead',
        'marathi_name': 'तीव्र चढ पुढे आहे',
        'category': 'cautionary',
        'action': 'SHIFT TO LOWER GEAR & MAINTAIN MOMENTUM',
        'meaning': 'Steep upward slope ahead. Shift down to appropriate lower gear to avoid engine stalling.',
        'penalty': '₹1,000 fine (Sec 119 MVA)',
        'irc_code': 'IRC:67-WARN-07',
        'mva_section': 'Sec 119 MVA',
        'shape': 'Equilateral Triangle with Incline Profile',
        'color': '#f59e0b'
    },
    'Steep_Descent.jpg': {
        'class_key': 'Steep_Descent',
        'display_name': 'Steep Descent Ahead',
        'marathi_name': 'तीव्र उतार पुढे आहे',
        'category': 'cautionary',
        'action': 'USE ENGINE BRAKING IN LOWER GEAR',
        'meaning': 'Steep downhill gradient ahead. Do not coast in neutral; use lower gears for engine braking to prevent brake failure.',
        'penalty': '₹1,000 fine (Sec 119 MVA)',
        'irc_code': 'IRC:67-WARN-08',
        'mva_section': 'Sec 119 MVA',
        'shape': 'Equilateral Triangle with Decline Profile',
        'color': '#f59e0b'
    },
    'Narrow_Road_Ahead.jpg': {
        'class_key': 'Narrow_Road_Ahead',
        'display_name': 'Narrow Road Ahead',
        'marathi_name': 'अरुंद रस्ता पुढे आहे',
        'category': 'cautionary',
        'action': 'SLOW DOWN & WATCH ONCOMING TRAFFIC',
        'meaning': 'Carriageway width reduces ahead. Oncoming vehicles may need extra space to pass safely.',
        'penalty': '₹1,000 fine (Sec 119 MVA)',
        'irc_code': 'IRC:67-WARN-09',
        'mva_section': 'Sec 119 MVA',
        'shape': 'Equilateral Triangle with Narrowing Lanes',
        'color': '#f59e0b'
    },
    'Narrow_Bridge.jpg': {
        'class_key': 'Narrow_Bridge',
        'display_name': 'Narrow Bridge Ahead',
        'marathi_name': 'अरुंद पूल पुढे आहे',
        'category': 'cautionary',
        'action': 'YIELD TO OPPOSING TRAFFIC ON BRIDGE',
        'meaning': 'Bridge deck width is less than the approaching roadway. Two large commercial vehicles may not pass simultaneously.',
        'penalty': '₹1,000 fine (Sec 119 MVA)',
        'irc_code': 'IRC:67-WARN-10',
        'mva_section': 'Sec 119 MVA',
        'shape': 'Equilateral Triangle with Bridge Icon',
        'color': '#f59e0b'
    },
    'Slippery_Road.jpg': {
        'class_key': 'Slippery_Road',
        'display_name': 'Slippery Road Ahead',
        'marathi_name': 'घसरडा रस्ता पुढे आहे',
        'category': 'cautionary',
        'action': 'AVOID ABRUPT BRAKING OR HARSH TURNING',
        'meaning': 'Road surface has reduced tire adhesion due to oil slick, rain, or loose moss. Brake gently.',
        'penalty': '₹1,000 fine (Sec 119 MVA)',
        'irc_code': 'IRC:67-WARN-11',
        'mva_section': 'Sec 119 MVA',
        'shape': 'Equilateral Triangle with Skidding Vehicle',
        'color': '#f59e0b'
    },
    'Loose_Gravel.jpg': {
        'class_key': 'Loose_Gravel',
        'display_name': 'Loose Gravel Ahead',
        'marathi_name': 'सुटे खडे / खडीचा रस्ता',
        'category': 'cautionary',
        'action': 'INCREASE FOLLOWING DISTANCE',
        'meaning': 'Loose stone chips on road may be thrown up by passing tires and crack windshields. Keep safe distance.',
        'penalty': '₹1,000 fine (Sec 119 MVA)',
        'irc_code': 'IRC:67-WARN-12',
        'mva_section': 'Sec 119 MVA',
        'shape': 'Equilateral Triangle with Flying Gravel',
        'color': '#f59e0b'
    },
    'Cycle_Crossing.jpg': {
        'class_key': 'Cycle_Crossing',
        'display_name': 'Cycle Crossing Ahead',
        'marathi_name': 'सायकल क्रॉसिंग पुढे आहे',
        'category': 'cautionary',
        'action': 'WATCH FOR CROSSING CYCLISTS',
        'meaning': 'Bicycle track crosses the road ahead. Drivers must yield right-of-way to crossing bicycles.',
        'penalty': '₹1,000 fine (Sec 119 MVA)',
        'irc_code': 'IRC:67-WARN-13',
        'mva_section': 'Sec 119 MVA',
        'shape': 'Equilateral Triangle with Bicycle Symbol',
        'color': '#f59e0b'
    },
    'Pedestrian_Crossing.jpg': {
        'class_key': 'Pedestrian_Crossing',
        'display_name': 'Pedestrian Crossing Ahead',
        'marathi_name': 'पादचारी क्रॉसिंग (झेब्रा क्रॉसिंग)',
        'category': 'cautionary',
        'action': 'YIELD TO CROSSING PEDESTRIANS',
        'meaning': 'Zebra crosswalk ahead. Drivers must slow down and halt to give pedestrians complete right-of-way.',
        'penalty': '₹1,000 - ₹2,000 fine (Sec 119 MVA)',
        'irc_code': 'IRC:67-WARN-14',
        'mva_section': 'Sec 119 MVA',
        'shape': 'Equilateral Triangle with Walking Person',
        'color': '#f59e0b'
    },
    'School_Ahead.jpg': {
        'class_key': 'School_Ahead',
        'display_name': 'School Ahead Zone',
        'marathi_name': 'शाळा पुढे आहे (सावकाश चालवा)',
        'category': 'cautionary',
        'action': 'SLOW DOWN TO 25 KM/H & WATCH FOR CHILDREN',
        'meaning': 'Educational school institution zone ahead. Children may cross unpredictably. Maintain extreme vigilance.',
        'penalty': '₹2,000 fine (Sec 112 / 119 MVA)',
        'irc_code': 'IRC:67-WARN-15',
        'mva_section': 'Sec 112 / 119 MVA',
        'shape': 'Equilateral Triangle with School Children',
        'color': '#f59e0b'
    },
    'Men_At_Work.jpg': {
        'class_key': 'Men_At_Work',
        'display_name': 'Men at Work / Road Construction',
        'marathi_name': 'काम चालू आहे (रस्त्याचे काम)',
        'category': 'cautionary',
        'action': 'REDUCE SPEED & WATCH FOR WORKERS',
        'meaning': 'Road repair or highway construction in progress. Watch for barricades, construction equipment, and workers.',
        'penalty': '₹1,000 fine (Sec 119 MVA)',
        'irc_code': 'IRC:67-WARN-16',
        'mva_section': 'Sec 119 MVA',
        'shape': 'Equilateral Triangle with Laborer Shoveling',
        'color': '#f59e0b'
    },
    'Cattle_Crossing.jpg': {
        'class_key': 'Cattle_Crossing',
        'display_name': 'Cattle / Animal Crossing',
        'marathi_name': 'जनावरांचा रस्ता पुढे आहे',
        'category': 'cautionary',
        'action': 'BE ALERT FOR STRAY LIVESTOCK',
        'meaning': 'Livestock and stray domestic animals frequently cross or roam on this roadway section.',
        'penalty': '₹1,000 fine (Sec 119 MVA)',
        'irc_code': 'IRC:67-WARN-17',
        'mva_section': 'Sec 119 MVA',
        'shape': 'Equilateral Triangle with Cow Symbol',
        'color': '#f59e0b'
    },
    'Falling_Rocks.jpg': {
        'class_key': 'Falling_Rocks',
        'display_name': 'Falling Rocks Hazard',
        'marathi_name': 'दगड कोसळण्याचा धोका',
        'category': 'cautionary',
        'action': 'BEWARE OF FALLING DEBRIS ON GHAT ROADS',
        'meaning': 'Risk of boulders or loose landslide rocks falling onto the roadway. Avoid parking underneath rock cuts.',
        'penalty': '₹1,000 fine (Sec 119 MVA)',
        'irc_code': 'IRC:67-WARN-18',
        'mva_section': 'Sec 119 MVA',
        'shape': 'Equilateral Triangle with Cliff and Falling Rocks',
        'color': '#f59e0b'
    },
    'Roundabout_Ahead.jpg': {
        'class_key': 'Roundabout_Ahead',
        'display_name': 'Roundabout Ahead',
        'marathi_name': 'गोल चक्कर जंक्शन पुढे आहे',
        'category': 'cautionary',
        'action': 'SLOW DOWN & PREPARE TO MERGE ROTARY',
        'meaning': 'Traffic rotary junction approaching. Slow down and prepare to yield to vehicles circulating inside.',
        'penalty': '₹1,000 fine (Sec 119 MVA)',
        'irc_code': 'IRC:67-WARN-19',
        'mva_section': 'Sec 119 MVA',
        'shape': 'Equilateral Triangle with Rotary Symbol',
        'color': '#f59e0b'
    },
    'Dangerous_Dip.jpg': {
        'class_key': 'Dangerous_Dip',
        'display_name': 'Dangerous Dip Ahead',
        'marathi_name': 'खोल खड्डा / खचलेला रस्ता',
        'category': 'cautionary',
        'action': 'SLOW DOWN TO PREVENT UNDERBODY IMPACT',
        'meaning': 'Sudden depression or storm culvert dip in road level. Approaching at high speed can cause loss of steering control.',
        'penalty': '₹1,000 fine (Sec 119 MVA)',
        'irc_code': 'IRC:67-WARN-20',
        'mva_section': 'Sec 119 MVA',
        'shape': 'Equilateral Triangle with Road Dip Profile',
        'color': '#f59e0b'
    },
    'Speed_Breaker_Ahead.jpg': {
        'class_key': 'Speed_Breaker_Ahead',
        'display_name': 'Speed Breaker / Hump Ahead',
        'marathi_name': 'गतीरोधक पुढे आहे (स्पीड ब्रेकर)',
        'category': 'cautionary',
        'action': 'SLOW DOWN BEFORE ROAD HUMP',
        'meaning': 'Engineered road hump or speed calming table 40 meters ahead. Decelerate to avoid vehicle suspension damage.',
        'penalty': '₹1,000 fine (Sec 119 MVA)',
        'irc_code': 'IRC:67-WARN-21',
        'mva_section': 'Sec 119 MVA',
        'shape': 'Equilateral Triangle with Speed Hump Profile',
        'color': '#f59e0b'
    },
    'Barrier_Ahead.jpg': {
        'class_key': 'Barrier_Ahead',
        'display_name': 'Toll / Police Barrier Ahead',
        'marathi_name': 'तपासणी नाका / बॅरियर पुढे आहे',
        'category': 'cautionary',
        'action': 'PREPARE TO HALT FOR TOLL / INSPECTION',
        'meaning': 'Highway toll plaza barrier or police checkpoint across the highway lanes ahead.',
        'penalty': '₹1,000 fine (Sec 119 MVA)',
        'irc_code': 'IRC:67-WARN-22',
        'mva_section': 'Sec 119 MVA',
        'shape': 'Equilateral Triangle with Horizontal Barrier Gate',
        'color': '#f59e0b'
    },
    'Gap_In_Median.jpg': {
        'class_key': 'Gap_In_Median',
        'display_name': 'Gap in Median (U-Turn Point)',
        'marathi_name': 'दुभाजकामध्ये अंतर (यू-टर्न)',
        'category': 'cautionary',
        'action': 'WATCH FOR TURNING VEHICLES IN DIVIDER',
        'meaning': 'Opening in the central highway barrier for authorized U-turns and emergency vehicle crossovers.',
        'penalty': '₹1,000 fine (Sec 119 MVA)',
        'irc_code': 'IRC:67-WARN-23',
        'mva_section': 'Sec 119 MVA',
        'shape': 'Equilateral Triangle with Median Opening',
        'color': '#f59e0b'
    },
    'Side_Road_Left.jpg': {
        'class_key': 'Side_Road_Left',
        'display_name': 'Side Road Left Ahead',
        'marathi_name': 'डावीकडून उपमार्ग जोडला आहे',
        'category': 'cautionary',
        'action': 'BE ALERT FOR TRAFFIC ENTERING FROM LEFT',
        'meaning': 'A secondary road intersects from the left. Watch for merging vehicles joining the priority road.',
        'penalty': '₹1,000 fine (Sec 119 MVA)',
        'irc_code': 'IRC:67-WARN-24',
        'mva_section': 'Sec 119 MVA',
        'shape': 'Equilateral Triangle with Left Arm',
        'color': '#f59e0b'
    },
    'Side_Road_Right.jpg': {
        'class_key': 'Side_Road_Right',
        'display_name': 'Side Road Right Ahead',
        'marathi_name': 'उजवीकडून उपमार्ग जोडला आहे',
        'category': 'cautionary',
        'action': 'BE ALERT FOR TRAFFIC ENTERING FROM RIGHT',
        'meaning': 'A side road intersects from the right. Be prepared for vehicles turning into your lane.',
        'penalty': '₹1,000 fine (Sec 119 MVA)',
        'irc_code': 'IRC:67-WARN-25',
        'mva_section': 'Sec 119 MVA',
        'shape': 'Equilateral Triangle with Right Arm',
        'color': '#f59e0b'
    },
    'Major_Road_Ahead.jpg': {
        'class_key': 'Major_Road_Ahead',
        'display_name': 'Major Road Ahead (Intersection)',
        'marathi_name': 'मुख्य रस्ता पुढे आहे (थांबा व रस्ता द्या)',
        'category': 'cautionary',
        'action': 'YIELD TO HEAVY PRIORITY ARTERIAL TRAFFIC',
        'meaning': 'You are approaching a major highway from a minor branch road. Halt and yield right-of-way completely.',
        'penalty': '₹1,000 fine (Sec 119 MVA)',
        'irc_code': 'IRC:67-WARN-26',
        'mva_section': 'Sec 119 MVA',
        'shape': 'Equilateral Triangle with Bold Crossbar',
        'color': '#f59e0b'
    },
    'T_Intersection.jpg': {
        'class_key': 'T_Intersection',
        'display_name': 'T-Intersection Ahead',
        'marathi_name': 'टी-जंक्शन पुढे आहे',
        'category': 'cautionary',
        'action': 'ROAD ENDS - PREPARE TO TURN LEFT OR RIGHT',
        'meaning': 'Direct straight travel ends at a perpendicular roadway. Drivers must turn either left or right.',
        'penalty': '₹1,000 fine (Sec 119 MVA)',
        'irc_code': 'IRC:67-WARN-27',
        'mva_section': 'Sec 119 MVA',
        'shape': 'Equilateral Triangle with T-Joint',
        'color': '#f59e0b'
    },
    'Y_Intersection.jpg': {
        'class_key': 'Y_Intersection',
        'display_name': 'Y-Intersection Ahead',
        'marathi_name': 'वाय-जंक्शन पुढे आहे',
        'category': 'cautionary',
        'action': 'CHOOSE APPROPRIATE FORK LANE',
        'meaning': 'Road bifurcates into two diverging branches ahead. Select correct lane well in advance.',
        'penalty': '₹1,000 fine (Sec 119 MVA)',
        'irc_code': 'IRC:67-WARN-28',
        'mva_section': 'Sec 119 MVA',
        'shape': 'Equilateral Triangle with Forked Y',
        'color': '#f59e0b'
    },
    'Staggered_Intersection.jpg': {
        'class_key': 'Staggered_Intersection',
        'display_name': 'Staggered Intersection Ahead',
        'marathi_name': 'स्टॅगर्ड जंक्शन पुढे आहे',
        'category': 'cautionary',
        'action': 'BEWARE OF OFFSET CROSSING TRAFFIC',
        'meaning': 'Two secondary roads intersect the main carriageway at slightly offset locations rather than a direct crossroad.',
        'penalty': '₹1,000 fine (Sec 119 MVA)',
        'irc_code': 'IRC:67-WARN-29',
        'mva_section': 'Sec 119 MVA',
        'shape': 'Equilateral Triangle with Offset T-Arms',
        'color': '#f59e0b'
    },
    'Guarded_Railway_Crossing.jpg': {
        'class_key': 'Guarded_Railway_Crossing',
        'display_name': 'Guarded Level Crossing (With Barrier)',
        'marathi_name': 'फाटकासह रेल्वे क्रॉसिंग',
        'category': 'cautionary',
        'action': 'STOP WHEN GATE IS CLOSED OR LIGHTS FLASH',
        'meaning': 'Railway crossing ahead protected by physical mechanical barriers and red signal lights.',
        'penalty': '₹2,000 fine (Sec 119 MVA)',
        'irc_code': 'IRC:67-WARN-30',
        'mva_section': 'Sec 119 MVA',
        'shape': 'Equilateral Triangle with Picket Fence',
        'color': '#f59e0b'
    },
    'Unguarded_Railway_Crossing.jpg': {
        'class_key': 'Unguarded_Railway_Crossing',
        'display_name': 'Unguarded Level Crossing (No Barrier)',
        'marathi_name': 'फाटकाविना रेल्वे क्रॉसिंग (थांबा, पाहा)',
        'category': 'cautionary',
        'action': 'MANDATORY STOP, LOOK BOTH WAYS & LISTEN',
        'meaning': 'Railway tracks cross without physical barriers. Motor Vehicles Act requires stopping and verifying train approach.',
        'penalty': '₹5,000 & 6-month imprisonment (Sec 130 / 177 MVA)',
        'irc_code': 'IRC:67-WARN-31',
        'mva_section': 'Sec 130 / 177 MVA',
        'shape': 'Equilateral Triangle with Steam Locomotive',
        'color': '#ef4444'
    },

    # 3. INFORMATORY SIGNS
    'First_Aid_Post.jpg': {
        'class_key': 'First_Aid_Post',
        'display_name': 'First Aid Post',
        'marathi_name': 'प्रथमोपचार केंद्र',
        'category': 'informatory',
        'action': 'EMERGENCY MEDICAL AID AVAILABLE',
        'meaning': 'Highway first aid facility with trauma kits and emergency medical assistance.',
        'penalty': 'None (Informative Facility)',
        'irc_code': 'IRC:67-INFO-01',
        'mva_section': 'Sec 119 MVA',
        'shape': 'Blue Rectangle with Red Cross on White Square',
        'color': '#3b82f6'
    },
    'Hospital_Sign.jpg': {
        'class_key': 'Hospital_Sign',
        'display_name': 'Hospital Nearby',
        'marathi_name': 'रुग्णालय (शांतता राखा)',
        'category': 'informatory',
        'action': 'HOSPITAL ZONE - MAINTAIN SILENCE',
        'meaning': 'Medical hospital in immediate vicinity. Emergency ambulances frequent this area; no honking.',
        'penalty': 'None (Silence zone fine applies)',
        'irc_code': 'IRC:67-INFO-02',
        'mva_section': 'Sec 119 MVA',
        'shape': 'Blue Rectangle with Bed & Red Cross',
        'color': '#3b82f6'
    },
    'Eating_Place.jpg': {
        'class_key': 'Eating_Place',
        'display_name': 'Eating Place / Restaurant',
        'marathi_name': 'उपहारगृह / भोजनालय',
        'category': 'informatory',
        'action': 'HIGHWAY FOOD & DINING AHEAD',
        'meaning': 'Full meal restaurant or highway dhaba facilities available ahead.',
        'penalty': 'None (Highway Service)',
        'irc_code': 'IRC:67-INFO-03',
        'mva_section': 'Sec 119 MVA',
        'shape': 'Blue Rectangle with Fork and Spoon',
        'color': '#3b82f6'
    },
    'Light_Refreshment.jpg': {
        'class_key': 'Light_Refreshment',
        'display_name': 'Light Refreshments / Snacks',
        'marathi_name': 'अल्पोपहार केंद्र',
        'category': 'informatory',
        'action': 'TEA & SNACKS KIOSK AHEAD',
        'meaning': 'Tea stall, coffee shop, and light refreshment snacks available along the corridor.',
        'penalty': 'None (Highway Service)',
        'irc_code': 'IRC:67-INFO-04',
        'mva_section': 'Sec 119 MVA',
        'shape': 'Blue Rectangle with Teacup Symbol',
        'color': '#3b82f6'
    },
    'Resting_Place.jpg': {
        'class_key': 'Resting_Place',
        'display_name': 'Resting Place / Motel',
        'marathi_name': 'विश्रांती स्थान',
        'category': 'informatory',
        'action': 'REST FACILITY FOR TIRED DRIVERS',
        'meaning': 'Designated rest stop, highway motel, or public resting benches to mitigate driver fatigue.',
        'penalty': 'None (Driver Safety Service)',
        'irc_code': 'IRC:67-INFO-05',
        'mva_section': 'Sec 119 MVA',
        'shape': 'Blue Rectangle with Bed Symbol',
        'color': '#3b82f6'
    },
    'Petrol_Pump.jpg': {
        'class_key': 'Petrol_Pump',
        'display_name': 'Fuel / Petrol Pump Station',
        'marathi_name': 'पेट्रोल पंप (इंधन केंद्र)',
        'category': 'informatory',
        'action': 'REFUEL VEHICLE AHEAD',
        'meaning': 'Motor vehicle fuel dispenser (Petrol, Diesel, CNG) available ahead.',
        'penalty': 'None (Highway Service)',
        'irc_code': 'IRC:67-INFO-06',
        'mva_section': 'Sec 119 MVA',
        'shape': 'Blue Rectangle with Fuel Dispenser',
        'color': '#3b82f6'
    },
    'No_Through_Road.jpg': {
        'class_key': 'No_Through_Road',
        'display_name': 'No Through Road (Dead End)',
        'marathi_name': 'पुढे रस्ता बंद (बंद गल्ली)',
        'category': 'informatory',
        'action': 'DEAD END - NO OUTLET AHEAD',
        'meaning': 'Street has no through exit. Only enter if destination is inside this specific cul-de-sac.',
        'penalty': 'None (Informative Navigation)',
        'irc_code': 'IRC:67-INFO-07',
        'mva_section': 'Sec 119 MVA',
        'shape': 'Blue Rectangle with Red T-Bar',
        'color': '#3b82f6'
    },
    'No_Through_Side_Road.jpg': {
        'class_key': 'No_Through_Side_Road',
        'display_name': 'No Through Side Road',
        'marathi_name': 'बाजूचा उपमार्ग बंद आहे',
        'category': 'informatory',
        'action': 'SIDE STREET HAS NO OUTLET',
        'meaning': 'Branch road leading off to the side is a dead end without outlet to other thoroughfares.',
        'penalty': 'None (Informative Navigation)',
        'irc_code': 'IRC:67-INFO-08',
        'mva_section': 'Sec 119 MVA',
        'shape': 'Blue Rectangle with Branch T-Bar',
        'color': '#3b82f6'
    },
    'Parking_Both_Sides.jpg': {
        'class_key': 'Parking_Both_Sides',
        'display_name': 'Parking Permitted Both Sides',
        'marathi_name': 'दोन्ही बाजूस पार्किंग परवानगी',
        'category': 'informatory',
        'action': 'PARK VEHICLE ON EITHER SIDE OF STREET',
        'meaning': 'Designated street parking zones available on both left and right curbsides.',
        'penalty': 'None (Authorized Parking)',
        'irc_code': 'IRC:67-INFO-09',
        'mva_section': 'Sec 119 MVA',
        'shape': 'Blue Square with White P and Bidirectional Arrows',
        'color': '#3b82f6'
    },
    'Parking_Two_Wheelers.jpg': {
        'class_key': 'Parking_Two_Wheelers',
        'display_name': 'Parking for Scooters & Motorcycles',
        'marathi_name': 'दुचाकी वाहने पार्किंग',
        'category': 'informatory',
        'action': 'PARK TWO-WHEELERS IN MARKED SLOTS',
        'meaning': 'Exclusive parking bay reserved for motorcycles and scooters only.',
        'penalty': '₹500 for unauthorized four-wheelers',
        'irc_code': 'IRC:67-INFO-10',
        'mva_section': 'Sec 119 MVA',
        'shape': 'Blue Square with Scooter / Motorcycle Symbol',
        'color': '#3b82f6'
    },
    'Parking_Cycles.jpg': {
        'class_key': 'Parking_Cycles',
        'display_name': 'Parking for Bicycles',
        'marathi_name': 'सायकल पार्किंग',
        'category': 'informatory',
        'action': 'PARK BICYCLES IN DESIGNATED STANDS',
        'meaning': 'Dedicated bicycle parking stand area.',
        'penalty': 'None (Eco-mobility Service)',
        'irc_code': 'IRC:67-INFO-11',
        'mva_section': 'Sec 119 MVA',
        'shape': 'Blue Square with Bicycle Symbol',
        'color': '#3b82f6'
    },

    # 4. TRAFFIC SIGNALS & CROSSWALKS
    'Red_Signal.jpg': {
        'class_key': 'Red_Signal',
        'display_name': 'Red Signal (Stop)',
        'marathi_name': 'लाल दिवा - थांबा (Red Signal)',
        'category': 'signal',
        'action': 'STOP IMMEDIATELY BEHIND STOP LINE',
        'meaning': 'Mandatory traffic signal stop. All vehicles must halt completely before the white stop line.',
        'penalty': '₹1,000 - ₹5,000 fine & 3-month license suspension (Sec 119 MVA)',
        'irc_code': 'IRC:67-SIG-01',
        'mva_section': 'Sec 119 / 177 MVA',
        'shape': 'Vertical Housing with Illuminated Red Lamp',
        'color': '#ef4444'
    },
    'Yellow_Signal.jpg': {
        'class_key': 'Yellow_Signal',
        'display_name': 'Yellow / Amber Signal',
        'marathi_name': 'पिवळा दिवा - सावध राहा (Yellow Signal)',
        'category': 'signal',
        'action': 'CAUTION / PREPARE TO STOP',
        'meaning': 'Clear the intersection if already committed; otherwise come to a safe controlled halt.',
        'penalty': '₹1,000 fine if jumped',
        'irc_code': 'IRC:67-SIG-02',
        'mva_section': 'Sec 119 MVA',
        'shape': 'Vertical Housing with Middle Amber Lamp',
        'color': '#f59e0b'
    },
    'Green_Signal.jpg': {
        'class_key': 'Green_Signal',
        'display_name': 'Green Signal (Go)',
        'marathi_name': 'हिरवा दिवा - पुढे जा (Green Signal)',
        'category': 'signal',
        'action': 'PROCEED WITH CAUTION',
        'meaning': 'Traffic flow permitted in lawful lane directions. Watch for lingering crosswalk pedestrians.',
        'penalty': 'None (Lawful Right of Way)',
        'irc_code': 'IRC:67-SIG-03',
        'mva_section': 'Sec 119 MVA',
        'shape': 'Vertical Housing with Bottom Green Lamp',
        'color': '#10b981'
    },
    'Flashing_Red_Signal.jpg': {
        'class_key': 'Flashing_Red_Signal',
        'display_name': 'Flashing Red Signal',
        'marathi_name': 'टिमटिमणारा लाल दिवा (थांबा व पाहा)',
        'category': 'signal',
        'action': 'FULL STOP, OBSERVE & PROCEED WHEN CLEAR',
        'meaning': 'Equivalent to mandatory stop sign. Come to full stop, observe cross traffic, proceed when safe.',
        'penalty': '₹1,000 - ₹2,000 fine (Sec 119 MVA)',
        'irc_code': 'IRC:67-SIG-04',
        'mva_section': 'Sec 119 MVA',
        'shape': 'Pulsing Red Light Lamp',
        'color': '#dc2626'
    },
    'Green_Right_Arrow.jpg': {
        'class_key': 'Green_Right_Arrow',
        'display_name': 'Green Right Filter Arrow',
        'marathi_name': 'उजवीकडे वळण्याचा हिरवा बाण',
        'category': 'signal',
        'action': 'PROTECTED RIGHT TURN ALLOWED',
        'meaning': 'Dedicated protected right turn phase. Oncoming opposing traffic is halted by red signals.',
        'penalty': 'None (Protected Phase)',
        'irc_code': 'IRC:67-SIG-05',
        'mva_section': 'Sec 119 MVA',
        'shape': 'Illuminated Green Right Filter Arrow',
        'color': '#059669'
    },
    'Pedestrian_Signal_Stop.jpg': {
        'class_key': 'Pedestrian_Signal_Stop',
        'display_name': 'Pedestrian Signal (Don\'t Walk)',
        'marathi_name': 'पादचारी लाल दिवा - थांबा',
        'category': 'signal',
        'action': 'PEDESTRIANS MUST REMAIN ON FOOTPATH',
        'meaning': 'Vehicular traffic has the green right-of-way. Pedestrians must not step into the roadway crosswalk.',
        'penalty': 'Pedestrian Discipline (Rule 119)',
        'irc_code': 'IRC:67-SIG-06',
        'mva_section': 'Sec 119 MVA',
        'shape': 'Illuminated Standing Red Figure',
        'color': '#ef4444'
    },
    'Pedestrian_Signal_Walk.jpg': {
        'class_key': 'Pedestrian_Signal_Walk',
        'display_name': 'Pedestrian Signal (Walk)',
        'marathi_name': 'पादचारी हिरवा दिवा - रस्ता ओलांडा',
        'category': 'signal',
        'action': 'PEDESTRIANS CROSS WITHIN CROSSWALK',
        'meaning': 'Dedicated pedestrian walk interval active. Turning vehicles must yield right-of-way.',
        'penalty': '₹1,000 fine for vehicles failing to yield',
        'irc_code': 'IRC:67-SIG-07',
        'mva_section': 'Sec 119 MVA',
        'shape': 'Illuminated Walking Green Figure',
        'color': '#10b981'
    },

    # 5. ROAD MARKINGS (IRC:35 & PDF 2)
    'Broken_White_Line.jpg': {
        'class_key': 'Broken_White_Line',
        'display_name': 'Broken White Lane Line',
        'marathi_name': 'तुटक पांढरी रेषा (सावधपणे लेन बदला)',
        'category': 'marking',
        'action': 'LANE CHANGING PERMITTED WITH CAUTION',
        'meaning': 'Divides traffic lanes traveling in same direction. Changing lanes and overtaking permitted with indicator.',
        'penalty': '₹500 for unsafe lane changing',
        'irc_code': 'IRC:35-MARK-01',
        'mva_section': 'Sec 119 / 177 MVA',
        'shape': 'Segmented White Longitudinal Stripes',
        'color': '#e2e8f0'
    },
    'Solid_White_Line.jpg': {
        'class_key': 'Solid_White_Line',
        'display_name': 'Continuous Solid White Line',
        'marathi_name': 'सलग पांढरी रेषा (ओव्हरटेक बंदी)',
        'category': 'marking',
        'action': 'STAY IN YOUR LANE - NO OVERTAKING',
        'meaning': 'Strict lane discipline required. Crossing the line to overtake or change lanes is prohibited.',
        'penalty': '₹1,000 fine (Sec 119 MVA)',
        'irc_code': 'IRC:35-MARK-02',
        'mva_section': 'Sec 119 MVA',
        'shape': 'Continuous 150mm Solid White Line',
        'color': '#e2e8f0'
    },
    'Solid_Yellow_Line.jpg': {
        'class_key': 'Solid_Yellow_Line',
        'display_name': 'Continuous Solid Yellow Line',
        'marathi_name': 'सलग पिवळी रेषा (लेन बदलण्यास सक्त मनाई)',
        'category': 'marking',
        'action': 'DO NOT CROSS YELLOW LINE UNDER ANY CIRCUMSTANCES',
        'meaning': 'Separates opposing traffic flows on two-way undivided highways. Overtaking over yellow line is strictly illegal.',
        'penalty': '₹1,000 - ₹2,000 fine (Sec 184 MVA)',
        'irc_code': 'IRC:35-MARK-03',
        'mva_section': 'Sec 119 / 184 MVA',
        'shape': 'Continuous Solid Amber Yellow Line',
        'color': '#f59e0b'
    },
    'Double_Solid_Yellow_Line.jpg': {
        'class_key': 'Double_Solid_Yellow_Line',
        'display_name': 'Double Solid Yellow Lines',
        'marathi_name': 'दुहेरी सलग पिवळी रेषा (ओव्हरटेक कडक बंदी)',
        'category': 'marking',
        'action': 'STRICT NO-OVERTAKING BARRIER FOR BOTH SIDES',
        'meaning': 'Zero crossing allowed for traffic from either direction. High-hazard corridor or blind hill crest.',
        'penalty': '₹2,000 - ₹5,000 fine (Sec 184 MVA)',
        'irc_code': 'IRC:35-MARK-04',
        'mva_section': 'Sec 119 / 184 MVA',
        'shape': 'Dual Parallel Solid Yellow Lines',
        'color': '#f59e0b'
    },
    'Stop_Line_Marking.jpg': {
        'class_key': 'Stop_Line_Marking',
        'display_name': 'White Stop Line Marking',
        'marathi_name': 'स्टॉप लाईन (सिग्नलपूर्वी थांबण्याची रेषा)',
        'category': 'marking',
        'action': 'HALT COMPLETELY BEFORE THIS TRANSVERSE LINE',
        'meaning': 'Transverse white bar across lanes at junctions. Vehicles must not cross when red light is active.',
        'penalty': '₹1,000 fine for stop line violation',
        'irc_code': 'IRC:35-MARK-05',
        'mva_section': 'Sec 119 MVA',
        'shape': 'Broad Transverse Solid White Line',
        'color': '#e2e8f0'
    },
    'Zebra_Crossing_Marking.jpg': {
        'class_key': 'Zebra_Crossing_Marking',
        'display_name': 'Zebra Pedestrian Crossing Marking',
        'marathi_name': 'झेब्रा क्रॉसिंग (पादचाऱ्यांना प्रथम प्राधान्य)',
        'category': 'marking',
        'action': 'YIELD COMPLETE PRIORITY TO PEDESTRIANS',
        'meaning': 'Alternating longitudinal white stripes across the roadway. Absolute right of way belongs to pedestrians.',
        'penalty': '₹1,000 - ₹2,000 fine (Sec 119 MVA)',
        'irc_code': 'IRC:35-MARK-06',
        'mva_section': 'Sec 119 MVA',
        'shape': 'Broad Alternating White Stripe Crosswalk',
        'color': '#e2e8f0'
    },
    'Yellow_Box_Junction.jpg': {
        'class_key': 'Yellow_Box_Junction',
        'display_name': 'Yellow Box Junction Marking',
        'marathi_name': 'येलो बॉक्स जंक्शन (थांबण्यास मनाई)',
        'category': 'marking',
        'action': 'DO NOT ENTER BOX UNLESS YOUR EXIT IS CLEAR',
        'meaning': 'Criss-cross yellow lines within intersection. You must not enter box if stopped traffic blocks your exit.',
        'penalty': '₹1,000 fine (Sec 119 MVA)',
        'irc_code': 'IRC:35-MARK-07',
        'mva_section': 'Sec 119 MVA',
        'shape': 'Yellow Diagonal Grid Painted on Junction',
        'color': '#f59e0b'
    },

    # 6. HAND SIGNALS (POLICE & DRIVER - FROM PDF 2)
    'Police_Signal_Stop_Behind.jpg': {
        'class_key': 'Police_Signal_Stop_Behind',
        'display_name': 'Police Signal: Stop Traffic from Behind',
        'marathi_name': 'पोलीस इशारा - मागून येणाऱ्या वाहनांना थांबा',
        'category': 'handsignal',
        'action': 'STOP VEHICLE IF APPROACHING FROM OFFICER\'S REAR',
        'meaning': 'Traffic Police Officer extends left arm horizontally with palm facing backward. All trailing traffic must halt.',
        'penalty': '₹1,000 - ₹2,000 for disobeying police order (Sec 179 MVA)',
        'irc_code': 'IRC:67-HAND-01',
        'mva_section': 'Sec 179 / 119 MVA',
        'shape': 'Officer Extending Left Arm Horizontally to Rear',
        'color': '#3b82f6'
    },
    'Police_Signal_Stop_Front.jpg': {
        'class_key': 'Police_Signal_Stop_Front',
        'display_name': 'Police Signal: Stop Traffic from Front',
        'marathi_name': 'पोलीस इशारा - समोरून येणाऱ्या वाहनांना थांबा',
        'category': 'handsignal',
        'action': 'STOP VEHICLE IF FACING THE OFFICER',
        'meaning': 'Officer raises right arm vertically with palm facing front. All approaching frontal traffic must halt immediately.',
        'penalty': '₹1,000 - ₹2,000 fine (Sec 179 MVA)',
        'irc_code': 'IRC:67-HAND-02',
        'mva_section': 'Sec 179 / 119 MVA',
        'shape': 'Officer Raising Right Arm Upright with Open Palm',
        'color': '#3b82f6'
    },
    'Driver_Signal_Right_Turn.jpg': {
        'class_key': 'Driver_Signal_Right_Turn',
        'display_name': 'Driver Hand Signal: Right Turn',
        'marathi_name': 'चालकाचा हात इशारा - उजवीकडे वळणे',
        'category': 'handsignal',
        'action': 'VEHICLE AHEAD INTENDS TO TURN RIGHT',
        'meaning': 'Driver extends right arm horizontally out of window with palm facing front. Do not attempt overtaking on right.',
        'penalty': '₹500 for failing to signal (Rule 114 CMV)',
        'irc_code': 'CMVR Rule 114',
        'mva_section': 'Rule 114 CMV Rules',
        'shape': 'Arm Extended Horizontally to the Right',
        'color': '#06b6d4'
    },
    'Driver_Signal_Left_Turn.jpg': {
        'class_key': 'Driver_Signal_Left_Turn',
        'display_name': 'Driver Hand Signal: Left Turn',
        'marathi_name': 'चालकाचा हात इशारा - डावीकडे वळणे',
        'category': 'handsignal',
        'action': 'VEHICLE AHEAD INTENDS TO TURN LEFT',
        'meaning': 'Driver extends right arm and rotates forearm anticlockwise, indicating an upcoming left-hand turn.',
        'penalty': '₹500 for failing to signal (Rule 114 CMV)',
        'irc_code': 'CMVR Rule 114',
        'mva_section': 'Rule 114 CMV Rules',
        'shape': 'Forearm Rotating in Circular Direction',
        'color': '#06b6d4'
    },
    'Driver_Signal_Slow_Down.jpg': {
        'class_key': 'Driver_Signal_Slow_Down',
        'display_name': 'Driver Hand Signal: Slowing Down',
        'marathi_name': 'चालकाचा हात इशारा - वेग कमी करणे',
        'category': 'handsignal',
        'action': 'VEHICLE AHEAD IS DECELERATING',
        'meaning': 'Driver extends right arm horizontally with palm downward and waves up and down gently to warn trailing vehicles.',
        'penalty': '₹500 for failing to signal (Rule 114 CMV)',
        'irc_code': 'CMVR Rule 114',
        'mva_section': 'Rule 114 CMV Rules',
        'shape': 'Arm Moving Up and Down Palm Downward',
        'color': '#f59e0b'
    }
}

def seed_gallery_from_catalog(conn=None):
    """Insert or update all Indian traffic sign catalog entries with Marathi names."""
    owns_conn = conn is None
    if owns_conn:
        db_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'traffic_system.db')
        conn = sqlite3.connect(db_path)

    cursor = conn.cursor()

    # Ensure marathi_name column exists
    cursor.execute('PRAGMA table_info(gallery_items)')
    cols = [c[1] for c in cursor.fetchall()]
    if 'marathi_name' not in cols:
        cursor.execute('ALTER TABLE gallery_items ADD COLUMN marathi_name TEXT')

    inserted = 0
    updated = 0

    for fname, item in CATALOG.items():
        cursor.execute('SELECT id FROM gallery_items WHERE filename = ?', (fname,))
        row = cursor.fetchone()
        if row is None:
            cursor.execute('''
                INSERT INTO gallery_items (
                    filename, class_key, display_name, marathi_name, category,
                    action, meaning, penalty, irc_code, mva_section, shape, color, is_active, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1, ?)
            ''', (
                fname, item['class_key'], item['display_name'], item['marathi_name'],
                item['category'], item['action'], item['meaning'], item['penalty'],
                item['irc_code'], item['mva_section'], item['shape'], item['color'],
                datetime.now().isoformat()
            ))
            inserted += 1
        else:
            cursor.execute('''
                UPDATE gallery_items
                SET class_key = ?, display_name = ?, marathi_name = ?, category = ?,
                    action = ?, meaning = ?, penalty = ?, irc_code = ?, mva_section = ?,
                    shape = ?, color = ?, is_active = 1
                WHERE filename = ?
            ''', (
                item['class_key'], item['display_name'], item['marathi_name'], item['category'],
                item['action'], item['meaning'], item['penalty'], item['irc_code'], item['mva_section'],
                item['shape'], item['color'], fname
            ))
            updated += 1

    conn.commit()
    cursor.execute('SELECT COUNT(*) FROM gallery_items')
    total = cursor.fetchone()[0]
    if owns_conn:
        conn.close()
    return inserted, updated, total


if __name__ == '__main__':
    inserted, updated, total = seed_gallery_from_catalog()
    print(f'Populated database: {inserted} inserted, {updated} updated. Total gallery items: {total}')
