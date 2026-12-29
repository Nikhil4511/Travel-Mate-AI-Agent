"""Offline coordinates (approximate, about 1 km) of well-known Indian destinations, north, south, east and west.

Why this exists: a free-text geocoder returns the most famous match for a name, and Indian place names repeat (Manali is
also a suburb of Chennai). For these destinations we do not ask a geocoder at all: the nearest airports are computed
from these coordinates and the offline airport table, and the straight-line distance is shown to the traveller.
Entries are (latitude, longitude, state). Add a place by adding a line; `tests/unit/test_gazetteer.py` checks that every
entry is inside India and has an airport within 400 km.
"""

from __future__ import annotations

GAZETTEER: dict[str, tuple[float, float, str]] = {
    # North
    "leh": (34.15, 77.58, "Ladakh"), "ladakh": (34.15, 77.58, "Ladakh"), "nubra valley": (34.69, 77.56, "Ladakh"),
    "pangong lake": (33.75, 78.65, "Ladakh"),
    "srinagar": (34.08, 74.80, "Jammu and Kashmir"), "kashmir": (34.08, 74.80, "Jammu and Kashmir"),
    "gulmarg": (34.05, 74.38, "Jammu and Kashmir"), "pahalgam": (34.02, 75.32, "Jammu and Kashmir"),
    "jammu": (32.73, 74.87, "Jammu and Kashmir"), "katra": (32.99, 74.93, "Jammu and Kashmir"),
    "vaishno devi": (32.99, 74.93, "Jammu and Kashmir"),
    "amritsar": (31.63, 74.87, "Punjab"), "chandigarh": (30.73, 76.78, "Chandigarh"),
    "shimla": (31.10, 77.17, "Himachal Pradesh"), "manali": (32.24, 77.19, "Himachal Pradesh"),
    "kullu": (31.96, 77.11, "Himachal Pradesh"), "kasol": (32.01, 77.31, "Himachal Pradesh"),
    "dharamshala": (32.22, 76.32, "Himachal Pradesh"), "mcleod ganj": (32.24, 76.32, "Himachal Pradesh"),
    "dalhousie": (32.54, 75.97, "Himachal Pradesh"), "kaza": (32.23, 78.07, "Himachal Pradesh"),
    "spiti": (32.23, 78.07, "Himachal Pradesh"),
    "dehradun": (30.32, 78.03, "Uttarakhand"), "mussoorie": (30.46, 78.07, "Uttarakhand"),
    "rishikesh": (30.09, 78.27, "Uttarakhand"), "haridwar": (29.95, 78.16, "Uttarakhand"),
    "nainital": (29.38, 79.46, "Uttarakhand"), "jim corbett": (29.53, 78.77, "Uttarakhand"),
    "auli": (30.53, 79.57, "Uttarakhand"), "kedarnath": (30.73, 79.07, "Uttarakhand"),
    "badrinath": (30.74, 79.49, "Uttarakhand"),
    "delhi": (28.61, 77.21, "Delhi"), "agra": (27.18, 78.01, "Uttar Pradesh"),
    "mathura": (27.49, 77.67, "Uttar Pradesh"), "vrindavan": (27.58, 77.70, "Uttar Pradesh"),
    "varanasi": (25.32, 83.01, "Uttar Pradesh"), "ayodhya": (26.80, 82.20, "Uttar Pradesh"),
    "prayagraj": (25.44, 81.85, "Uttar Pradesh"), "lucknow": (26.85, 80.95, "Uttar Pradesh"),
    "jaipur": (26.91, 75.79, "Rajasthan"), "jodhpur": (26.24, 73.02, "Rajasthan"),
    "jaisalmer": (26.92, 70.91, "Rajasthan"), "udaipur": (24.58, 73.68, "Rajasthan"),
    "pushkar": (26.49, 74.55, "Rajasthan"), "ajmer": (26.45, 74.64, "Rajasthan"),
    "mount abu": (24.59, 72.71, "Rajasthan"), "bikaner": (28.02, 73.31, "Rajasthan"),
    "ranthambore": (26.02, 76.50, "Rajasthan"), "chittorgarh": (24.88, 74.63, "Rajasthan"),
    # Centre
    "khajuraho": (24.85, 79.92, "Madhya Pradesh"), "gwalior": (26.22, 78.18, "Madhya Pradesh"),
    "bhopal": (23.26, 77.41, "Madhya Pradesh"), "indore": (22.72, 75.86, "Madhya Pradesh"),
    "ujjain": (23.18, 75.78, "Madhya Pradesh"), "orchha": (25.35, 78.64, "Madhya Pradesh"),
    "pachmarhi": (22.47, 78.43, "Madhya Pradesh"), "kanha": (22.33, 80.63, "Madhya Pradesh"),
    "bandhavgarh": (23.70, 81.03, "Madhya Pradesh"),
    # West
    "mumbai": (19.08, 72.88, "Maharashtra"), "pune": (18.52, 73.86, "Maharashtra"),
    "lonavala": (18.75, 73.41, "Maharashtra"), "mahabaleshwar": (17.92, 73.66, "Maharashtra"),
    "nashik": (20.00, 73.79, "Maharashtra"), "shirdi": (19.77, 74.48, "Maharashtra"),
    "aurangabad": (19.88, 75.34, "Maharashtra"), "ellora": (20.03, 75.18, "Maharashtra"),
    "alibaug": (18.64, 72.87, "Maharashtra"),
    "goa": (15.50, 73.83, "Goa"), "panaji": (15.50, 73.83, "Goa"), "gokarna": (14.55, 74.32, "Karnataka"),
    "ahmedabad": (23.02, 72.57, "Gujarat"), "dwarka": (22.24, 68.97, "Gujarat"),
    "somnath": (20.89, 70.40, "Gujarat"), "gir": (21.12, 70.80, "Gujarat"), "bhuj": (23.25, 69.67, "Gujarat"),
    "rann of kutch": (23.84, 69.68, "Gujarat"), "diu": (20.71, 70.99, "Daman and Diu"),
    "statue of unity": (21.84, 73.72, "Gujarat"), "vadodara": (22.31, 73.18, "Gujarat"),
    # South
    "bengaluru": (12.97, 77.59, "Karnataka"), "bangalore": (12.97, 77.59, "Karnataka"),
    "mysuru": (12.30, 76.64, "Karnataka"), "mysore": (12.30, 76.64, "Karnataka"),
    "coorg": (12.42, 75.74, "Karnataka"), "madikeri": (12.42, 75.74, "Karnataka"),
    "hampi": (15.34, 76.46, "Karnataka"), "badami": (15.92, 75.68, "Karnataka"),
    "chikmagalur": (13.32, 75.77, "Karnataka"), "udupi": (13.34, 74.75, "Karnataka"),
    "chennai": (13.08, 80.27, "Tamil Nadu"), "mahabalipuram": (12.62, 80.19, "Tamil Nadu"),
    "pondicherry": (11.94, 79.81, "Puducherry"), "puducherry": (11.94, 79.81, "Puducherry"),
    "madurai": (9.92, 78.12, "Tamil Nadu"), "rameswaram": (9.29, 79.31, "Tamil Nadu"),
    "kanyakumari": (8.08, 77.54, "Tamil Nadu"), "thanjavur": (10.79, 79.14, "Tamil Nadu"),
    "ooty": (11.41, 76.70, "Tamil Nadu"), "kodaikanal": (10.24, 77.49, "Tamil Nadu"),
    "coimbatore": (11.02, 76.96, "Tamil Nadu"),
    "munnar": (10.09, 77.06, "Kerala"), "kochi": (9.93, 76.27, "Kerala"), "kerala": (9.93, 76.27, "Kerala"),
    "alleppey": (9.49, 76.34, "Kerala"), "alappuzha": (9.49, 76.34, "Kerala"),
    "thekkady": (9.60, 77.17, "Kerala"), "varkala": (8.74, 76.71, "Kerala"), "kovalam": (8.40, 76.98, "Kerala"),
    "thiruvananthapuram": (8.52, 76.94, "Kerala"), "wayanad": (11.61, 76.08, "Kerala"),
    "hyderabad": (17.39, 78.49, "Telangana"), "tirupati": (13.63, 79.42, "Andhra Pradesh"),
    "visakhapatnam": (17.69, 83.22, "Andhra Pradesh"), "vizag": (17.69, 83.22, "Andhra Pradesh"),
    "araku": (18.33, 82.88, "Andhra Pradesh"),
    "andaman": (11.62, 92.73, "Andaman and Nicobar"), "port blair": (11.62, 92.73, "Andaman and Nicobar"),
    "havelock": (12.00, 92.98, "Andaman and Nicobar"), "lakshadweep": (10.85, 72.19, "Lakshadweep"),
    # East and north-east
    "kolkata": (22.57, 88.36, "West Bengal"), "darjeeling": (27.04, 88.26, "West Bengal"),
    "kalimpong": (27.07, 88.47, "West Bengal"), "siliguri": (26.73, 88.40, "West Bengal"),
    "sundarbans": (22.16, 88.80, "West Bengal"),
    "gangtok": (27.33, 88.61, "Sikkim"), "sikkim": (27.33, 88.61, "Sikkim"), "pelling": (27.30, 88.24, "Sikkim"),
    "puri": (19.81, 85.83, "Odisha"), "bhubaneswar": (20.30, 85.82, "Odisha"), "konark": (19.89, 86.09, "Odisha"),
    "chilika": (19.72, 85.32, "Odisha"),
    "ranchi": (23.34, 85.31, "Jharkhand"), "deoghar": (24.49, 86.70, "Jharkhand"),
    "bodh gaya": (24.70, 84.99, "Bihar"), "patna": (25.59, 85.14, "Bihar"),
    "guwahati": (26.14, 91.74, "Assam"), "kaziranga": (26.58, 93.17, "Assam"),
    "shillong": (25.57, 91.88, "Meghalaya"), "cherrapunji": (25.30, 91.70, "Meghalaya"),
    "tawang": (27.59, 91.86, "Arunachal Pradesh"), "kohima": (25.67, 94.11, "Nagaland"),
    "imphal": (24.82, 93.95, "Manipur"), "aizawl": (23.73, 92.72, "Mizoram"), "agartala": (23.83, 91.28, "Tripura"),
}


def lookup(place: str) -> tuple[float, float, str] | None:
    """Coordinates for the first part of "Manali, Himachal Pradesh"; None when the name is not in the list."""
    return GAZETTEER.get(place.strip().split(",")[0].strip().lower())
