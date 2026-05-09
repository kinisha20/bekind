"""
BeKind Backend — Data Seeder
Run: python seed_data.py

Seeds realistic Delhi NCR hospitals, doctors, and services into the DB via the API.
Requires the backend to be running at http://localhost:8000
"""
import requests
import json

BASE = "http://localhost:8000/v1"

# ─── Step 1: Get super-admin token ─────────────────────────────────────────
def get_token():
    # Send OTP
    r = requests.post(f"{BASE}/auth/otp/send", json={"phone": "9000000001"})
    print("OTP send:", r.status_code, r.text[:120])
    # Verify OTP (test mode returns fixed OTP 123456)
    r = requests.post(f"{BASE}/auth/otp/verify", json={"phone": "9000000001", "otp": "123456"})
    print("OTP verify:", r.status_code)
    if r.status_code not in (200, 201):
        print("Auth failed — check backend is running")
        return None
    return r.json().get("access_token")

# ─── Step 2: Seed services ──────────────────────────────────────────────────
SERVICES = [
    # Imaging
    {"name": "MRI Scan (Brain)",          "slug": "mri-brain",         "category": "imaging",      "description": "Magnetic resonance imaging of the brain — detects tumors, strokes, and neurological conditions."},
    {"name": "MRI Scan (Spine)",          "slug": "mri-spine",         "category": "imaging",      "description": "Full spinal MRI with or without contrast for disc and nerve assessment."},
    {"name": "CT Scan (Chest)",           "slug": "ct-chest",          "category": "imaging",      "description": "High-resolution chest CT for pulmonary conditions and lung nodule detection."},
    {"name": "CT Scan (Abdomen)",         "slug": "ct-abdomen",        "category": "imaging",      "description": "Abdominal CT scan for liver, kidney, and gastrointestinal evaluation."},
    {"name": "X-Ray (Chest)",             "slug": "xray-chest",        "category": "imaging",      "description": "Standard PA chest radiograph."},
    {"name": "Ultrasound (Abdomen)",      "slug": "usg-abdomen",       "category": "imaging",      "description": "Upper and lower abdominal ultrasound for organ assessment."},
    {"name": "Mammography",               "slug": "mammography",       "category": "imaging",      "description": "Digital mammogram for breast cancer screening."},
    {"name": "PET Scan",                  "slug": "pet-scan",          "category": "imaging",      "description": "Positron emission tomography for oncology and neurology."},
    # Lab
    {"name": "Complete Blood Count",      "slug": "cbc",               "category": "lab",          "description": "Full CBC with differential — screens for anemia, infection, and blood disorders."},
    {"name": "Lipid Panel",               "slug": "lipid-panel",       "category": "lab",          "description": "Total cholesterol, LDL, HDL, and triglycerides."},
    {"name": "HbA1c",                     "slug": "hba1c",             "category": "lab",          "description": "Glycated hemoglobin — 3-month average blood sugar for diabetes management."},
    {"name": "Thyroid Panel (TSH, T3, T4)","slug":"thyroid-panel",     "category": "lab",          "description": "Complete thyroid function test."},
    {"name": "Vitamin D (25-OH)",         "slug": "vitamin-d",         "category": "lab",          "description": "25-hydroxyvitamin D serum level."},
    {"name": "COVID-19 RT-PCR",           "slug": "covid-rtpcr",       "category": "lab",          "description": "ICMR-approved RT-PCR test for SARS-CoV-2."},
    # Procedures
    {"name": "ECG (12-lead)",             "slug": "ecg",               "category": "procedure",    "description": "Resting 12-lead electrocardiogram."},
    {"name": "Echocardiogram",            "slug": "echo",              "category": "procedure",    "description": "2D transthoracic echocardiography for cardiac function assessment."},
    {"name": "Endoscopy (Upper GI)",      "slug": "endoscopy-ugi",     "category": "procedure",    "description": "Upper GI endoscopy (OGD) for esophagus, stomach, and duodenum."},
    {"name": "Colonoscopy",               "slug": "colonoscopy",       "category": "procedure",    "description": "Lower GI endoscopy for colon cancer screening."},
    # Consultation
    {"name": "General Physician",         "slug": "gp-consultation",   "category": "consultation", "description": "OPD consultation with a general physician."},
    {"name": "Cardiologist Consultation", "slug": "cardio-consult",    "category": "consultation", "description": "Heart specialist OPD consultation."},
    {"name": "Neurologist Consultation",  "slug": "neuro-consult",     "category": "consultation", "description": "Neurology specialist OPD visit."},
    {"name": "Orthopedic Consultation",   "slug": "ortho-consult",     "category": "consultation", "description": "Bone and joint specialist OPD."},
    {"name": "Gynecologist Consultation", "slug": "gynec-consult",     "category": "consultation", "description": "OB/GYN specialist consultation."},
    {"name": "Dermatologist Consultation","slug": "derm-consult",      "category": "consultation", "description": "Skin specialist OPD visit."},
    # Emergency
    {"name": "Emergency Room Visit",      "slug": "emergency-room",    "category": "emergency",    "description": "Emergency department triage, assessment, and stabilization."},
]

# ─── Step 3: Hospitals ───────────────────────────────────────────────────────
HOSPITALS = [
    {
        "name": "AIIMS Delhi",
        "address": "Sri Aurobindo Marg, Ansari Nagar, New Delhi",
        "lat": 28.5672, "lng": 77.2100,
        "area": "Ansari Nagar", "city": "New Delhi",
        "phone": "01126588500",
        "hospital_type": "government",
        "emergency_available": True,
    },
    {
        "name": "Fortis Memorial Research Institute",
        "address": "Sector 44, Gurugram, Haryana",
        "lat": 28.4595, "lng": 77.0266,
        "area": "Sector 44", "city": "Gurugram",
        "phone": "01244962200",
        "hospital_type": "private",
        "emergency_available": True,
    },
    {
        "name": "Max Super Speciality Hospital, Saket",
        "address": "Press Enclave Road, Saket, New Delhi",
        "lat": 28.5289, "lng": 77.2065,
        "area": "Saket", "city": "New Delhi",
        "phone": "01126515050",
        "hospital_type": "private",
        "emergency_available": True,
    },
    {
        "name": "Medanta — The Medicity",
        "address": "CH Baktawar Singh Road, Sector 38, Gurugram",
        "lat": 28.4417, "lng": 77.0247,
        "area": "Sector 38", "city": "Gurugram",
        "phone": "01244141414",
        "hospital_type": "private",
        "emergency_available": True,
    },
    {
        "name": "Apollo Hospital, Jasola",
        "address": "Mathura Road, Jasola Vihar, New Delhi",
        "lat": 28.5458, "lng": 77.2860,
        "area": "Jasola", "city": "New Delhi",
        "phone": "01129871090",
        "hospital_type": "private",
        "emergency_available": True,
    },
    {
        "name": "Safdarjung Hospital",
        "address": "Ring Road, Safdarjung, New Delhi",
        "lat": 28.5688, "lng": 77.2063,
        "area": "Safdarjung", "city": "New Delhi",
        "phone": "01126730000",
        "hospital_type": "government",
        "emergency_available": True,
    },
    {
        "name": "BLK-Max Super Speciality Hospital",
        "address": "Pusa Road, Rajinder Nagar, New Delhi",
        "lat": 28.6418, "lng": 77.1715,
        "area": "Rajinder Nagar", "city": "New Delhi",
        "phone": "01130403040",
        "hospital_type": "private",
        "emergency_available": True,
    },
    {
        "name": "Yatharth Super Speciality Hospital",
        "address": "Sector 110, Noida, Uttar Pradesh",
        "lat": 28.5497, "lng": 77.3599,
        "area": "Sector 110", "city": "Noida",
        "phone": "01204177777",
        "hospital_type": "private",
        "emergency_available": False,
    },
    {
        "name": "Moolchand Hospital",
        "address": "Lala Lajpat Rai Marg, Defence Colony, New Delhi",
        "lat": 28.5686, "lng": 77.2438,
        "area": "Defence Colony", "city": "New Delhi",
        "phone": "01142000000",
        "hospital_type": "private",
        "emergency_available": True,
    },
    {
        "name": "Sir Ganga Ram Hospital",
        "address": "Rajinder Nagar, New Delhi",
        "lat": 28.6413, "lng": 77.1826,
        "area": "Rajinder Nagar", "city": "New Delhi",
        "phone": "01142251000",
        "hospital_type": "private",
        "emergency_available": True,
    },
]

# Pricing per hospital: service_slug -> (price_min, price_max, wait_time_mins)
HOSPITAL_PRICING = {
    "AIIMS Delhi": {
        "mri-brain": (1200, 1800, 45), "ct-chest": (800, 1200, 30),
        "cbc": (120, 150, 20), "hba1c": (250, 300, 30), "ecg": (80, 120, 15),
        "gp-consultation": (100, 100, 60), "cardio-consult": (300, 400, 90),
        "emergency-room": (500, 800, 0),
    },
    "Fortis Memorial Research Institute": {
        "mri-brain": (7500, 9500, 60), "mri-spine": (8500, 10500, 60),
        "ct-chest": (5500, 7000, 30), "ct-abdomen": (6000, 8000, 30),
        "cbc": (350, 400, 15), "hba1c": (500, 600, 20), "lipid-panel": (650, 750, 20),
        "echo": (3500, 4500, 45), "ecg": (400, 500, 15),
        "gp-consultation": (800, 800, 30), "cardio-consult": (1500, 2000, 45),
        "emergency-room": (2500, 4000, 0),
    },
    "Max Super Speciality Hospital, Saket": {
        "mri-brain": (8000, 10000, 60), "ct-chest": (6000, 7500, 30),
        "cbc": (400, 500, 15), "hba1c": (550, 650, 20),
        "echo": (4000, 5000, 45), "ecg": (450, 550, 15),
        "gp-consultation": (900, 900, 30), "cardio-consult": (1800, 2200, 45),
        "neuro-consult": (2000, 2500, 45), "ortho-consult": (1200, 1500, 45),
        "emergency-room": (3000, 5000, 0),
    },
    "Medanta — The Medicity": {
        "mri-brain": (9000, 12000, 60), "mri-spine": (10000, 13000, 60),
        "pet-scan": (22000, 28000, 120), "ct-chest": (7000, 9000, 45),
        "cbc": (450, 550, 15), "hba1c": (600, 700, 20),
        "echo": (5000, 6500, 45), "ecg": (500, 600, 15),
        "cardio-consult": (2000, 2500, 60), "neuro-consult": (2200, 2800, 60),
        "emergency-room": (3500, 6000, 0),
    },
    "Apollo Hospital, Jasola": {
        "mri-brain": (7800, 9800, 60), "ct-abdomen": (6500, 8000, 30),
        "cbc": (380, 450, 15), "thyroid-panel": (800, 950, 25),
        "echo": (4500, 5500, 45), "ecg": (480, 580, 15),
        "gp-consultation": (850, 850, 30), "cardio-consult": (1800, 2200, 45),
        "emergency-room": (2800, 4500, 0),
    },
    "Safdarjung Hospital": {
        "mri-brain": (1500, 2200, 90), "ct-chest": (900, 1400, 60),
        "cbc": (100, 130, 30), "hba1c": (200, 250, 30), "ecg": (60, 100, 20),
        "gp-consultation": (80, 80, 120), "emergency-room": (300, 600, 0),
    },
    "BLK-Max Super Speciality Hospital": {
        "mri-brain": (7200, 9000, 60), "mri-spine": (8000, 10000, 60),
        "ct-chest": (5800, 7200, 30), "mammography": (2500, 3500, 45),
        "cbc": (380, 450, 15), "hba1c": (520, 620, 20),
        "echo": (4200, 5200, 45), "ecg": (420, 520, 15),
        "gp-consultation": (800, 800, 30), "cardio-consult": (1600, 2000, 45),
    },
    "Yatharth Super Speciality Hospital": {
        "mri-brain": (5500, 7000, 45), "ct-chest": (4500, 5800, 30),
        "cbc": (320, 380, 15), "hba1c": (480, 560, 20),
        "ecg": (350, 450, 15), "gp-consultation": (600, 600, 30),
        "ortho-consult": (1000, 1200, 45),
    },
    "Moolchand Hospital": {
        "mri-brain": (6800, 8500, 60), "ct-chest": (5200, 6500, 30),
        "cbc": (350, 420, 15), "lipid-panel": (600, 700, 20),
        "echo": (3800, 4800, 45), "ecg": (400, 500, 15),
        "gp-consultation": (750, 750, 30), "derm-consult": (1200, 1500, 45),
    },
    "Sir Ganga Ram Hospital": {
        "mri-brain": (7000, 9000, 60), "mri-spine": (7800, 9800, 60),
        "ct-chest": (5500, 6800, 30), "usg-abdomen": (1500, 2000, 30),
        "cbc": (360, 430, 15), "hba1c": (500, 580, 20),
        "echo": (4000, 5000, 45), "ecg": (430, 530, 15),
        "gp-consultation": (800, 800, 30), "gynec-consult": (1200, 1500, 45),
    },
}

DOCTORS = [
    {"name": "Dr. Rajesh Sharma",    "specialization": "Cardiologist",    "qualification": "MD, DM Cardiology (AIIMS)", "experience_years": 18, "consultation_fee": 1500},
    {"name": "Dr. Priya Mehta",      "specialization": "Neurologist",     "qualification": "MD, DM Neurology",          "experience_years": 14, "consultation_fee": 1800},
    {"name": "Dr. Anil Gupta",       "specialization": "Orthopedist",     "qualification": "MS Orthopedics (PGI)",     "experience_years": 22, "consultation_fee": 1200},
    {"name": "Dr. Sunita Kapoor",    "specialization": "Gynecologist",    "qualification": "MD, DNB OB/GYN",           "experience_years": 16, "consultation_fee": 1000},
    {"name": "Dr. Vikram Singh",     "specialization": "Gastroenterologist","qualification": "MD, DM Gastro",          "experience_years": 12, "consultation_fee": 1600},
    {"name": "Dr. Meena Verma",      "specialization": "Dermatologist",   "qualification": "MD Dermatology (AIIMS)",   "experience_years": 10, "consultation_fee": 900},
    {"name": "Dr. Suresh Nair",      "specialization": "General Physician","qualification": "MBBS, MD Internal Medicine","experience_years": 8, "consultation_fee": 700},
    {"name": "Dr. Ananya Rao",       "specialization": "Pediatrician",    "qualification": "MD Pediatrics",            "experience_years": 11, "consultation_fee": 800},
    {"name": "Dr. Rohit Bansal",     "specialization": "Oncologist",      "qualification": "MD, DM Oncology",          "experience_years": 15, "consultation_fee": 2000},
    {"name": "Dr. Kavita Joshi",     "specialization": "Endocrinologist", "qualification": "MD, DM Endocrinology",     "experience_years": 13, "consultation_fee": 1400},
    {"name": "Dr. Amit Kumar",       "specialization": "Urologist",       "qualification": "MS, MCh Urology",          "experience_years": 17, "consultation_fee": 1300},
    {"name": "Dr. Poonam Saxena",    "specialization": "Radiologist",     "qualification": "MD Radiology (AIIMS)",     "experience_years": 9,  "consultation_fee": 1100},
]


def seed(token: str):
    headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}

    # ── Seed services ──
    service_map = {}  # slug -> id
    print("\n--- Seeding services ---")
    for svc in SERVICES:
        r = requests.post(f"{BASE}/services", json=svc, headers=headers)
        if r.status_code in (200, 201):
            sid = r.json().get("id") or r.json().get("data", {}).get("id")
            service_map[svc["slug"]] = sid
            print(f"  + {svc['name']} ({sid})")
        elif r.status_code == 409:
            # Already exists — fetch
            r2 = requests.get(f"{BASE}/services?search={svc['name']}", headers=headers)
            data = r2.json()
            items = data.get("data") or data if isinstance(data, list) else []
            match = next((i for i in items if i.get("slug") == svc["slug"]), None)
            if match:
                service_map[svc["slug"]] = match["id"]
                print(f"  ~ {svc['name']} (already exists)")
        else:
            print(f"  ! {svc['name']}: {r.status_code} {r.text[:80]}")

    # ── Seed hospitals ──
    hospital_map = {}  # name -> {id, slug}
    print("\n--- Seeding hospitals ---")
    for h in HOSPITALS:
        r = requests.post(f"{BASE}/hospitals", json=h, headers=headers)
        if r.status_code in (200, 201):
            d = r.json()
            hid = d.get("id") or d.get("data", {}).get("id")
            slug = d.get("slug") or d.get("data", {}).get("slug")
            hospital_map[h["name"]] = {"id": hid, "slug": slug}
            print(f"  + {h['name']} ({hid})")
        elif r.status_code == 409:
            r2 = requests.get(f"{BASE}/hospitals?city={h['city']}", headers=headers)
            data = r2.json()
            items = data.get("data") or data if isinstance(data, list) else []
            match = next((i for i in items if i.get("name") == h["name"]), None)
            if match:
                hospital_map[h["name"]] = {"id": match["id"], "slug": match["slug"]}
                print(f"  ~ {h['name']} (already exists)")
        else:
            print(f"  ! {h['name']}: {r.status_code} {r.text[:100]}")

    # ── Verify all hospitals ──
    print("\n--- Verifying hospitals ---")
    for hname, hdata in hospital_map.items():
        r = requests.patch(f"{BASE}/hospitals/{hdata['id']}/verify", json={"status": "verified"}, headers=headers)
        print(f"  {'OK' if r.status_code in (200,201) else 'ERR'} {hname}")

    # ── Seed pricing ──
    print("\n--- Seeding pricing ---")
    for hname, pricing in HOSPITAL_PRICING.items():
        if hname not in hospital_map:
            continue
        hid = hospital_map[hname]["id"]
        for slug, (pmin, pmax, wait) in pricing.items():
            if slug not in service_map:
                continue
            sid = service_map[slug]
            payload = {"price_min": pmin, "price_max": pmax, "availability": True, "wait_time_mins": wait}
            r = requests.put(f"{BASE}/hospitals/{hid}/pricing/{sid}", json=payload, headers=headers)
            status = "OK" if r.status_code in (200, 201) else f"ERR {r.status_code}"
            print(f"  {status} {hname} / {slug}")

    # ── Seed doctors (distribute across hospitals) ──
    print("\n--- Seeding doctors ---")
    hospital_ids = list(hospital_map.values())
    for i, doc in enumerate(DOCTORS):
        hid = hospital_ids[i % len(hospital_ids)]["id"]
        payload = {**doc, "hospital_id": hid}
        r = requests.post(f"{BASE}/doctors", json=payload, headers=headers)
        print(f"  {'OK' if r.status_code in (200,201) else 'ERR'} Dr. {doc['name']}: {r.status_code}")

    print("\nDone! Backend seeded with real Delhi NCR data.")


if __name__ == "__main__":
    token = get_token()
    if token:
        seed(token)
    else:
        print("Could not authenticate. Make sure backend is running at", BASE)
