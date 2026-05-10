// BeKind — Complete Hardcoded Data (NO API CALLS)

export type HospitalType = "Government" | "Private";

export interface Hospital {
  id: string;
  name: string;
  type: HospitalType;
  city: string;
  area: string;
  distanceKm: number;
  rating: number;
  reviewCount: number;
  mriPrice: number;
  ctPrice?: number;
  xrayPrice?: number;
  priceRange: "₹" | "₹₹" | "₹₹₹";
  openTime: string;   // "HH:MM" 24h
  closeTime: string;  // "HH:MM" 24h
  is24h: boolean;
  services: string[];
  emergency: boolean;
  phone: string;
  address: string;
}

export interface Doctor {
  id: string;
  name: string;
  specialization: string;
  hospital: string;
  hospitalId: string;
  qualifications: string[];
  rating: number;
  reviews: number;
  fee: number;
  availableToday: boolean;
  nextAvailable: string;
  experience: number;       // years
  bio: string;
  education: { year: string; degree: string; institution: string }[];
  experience_history: { period: string; role: string; place: string }[];
  awards: string[];
  languages: string[];
  services: string[];
}

export interface Service {
  id: string;
  name: string;
  duration: string;
  description: string;
  tags: string[];
  startingPrice: number;
  rating: number;
  icon: string;
}

export interface LabTest {
  id: string;
  name: string;
  category: string;
  price: number;
  rating: number;
  reportTime: string;
}

// ─── HOSPITALS ─────────────────────────────────────────────────────────────
export const HOSPITALS: Hospital[] = [
  {
    id: "gims", name: "Government Institute of Medical Sciences",
    type: "Government", city: "Greater Noida", area: "Kasna, Greater Noida",
    distanceKm: 4.1, rating: 4.4, reviewCount: 4210,
    mriPrice: 1600, ctPrice: 900, xrayPrice: 150, priceRange: "₹",
    openTime: "09:00", closeTime: "17:00", is24h: false,
    services: ["MRI Scan","CT Scan","X-Ray","Ultrasound","Doctor Service","ECG","Lab Test","Blood Test"],
    emergency: true, phone: "0120-2326000",
    address: "Kasna, Greater Noida, Uttar Pradesh 201308",
  },
  {
    id: "sharda", name: "Sharda Hospital",
    type: "Private", city: "Greater Noida", area: "Knowledge Park III, Greater Noida",
    distanceKm: 5.3, rating: 4.5, reviewCount: 3890,
    mriPrice: 2400, ctPrice: 1800, xrayPrice: 300, priceRange: "₹₹",
    openTime: "08:00", closeTime: "20:00", is24h: false,
    services: ["MRI Scan","CT Scan","X-Ray","Ultrasound","Doctor Service","ECG","Lab Test","Blood Test"],
    emergency: true, phone: "0120-4300700",
    address: "Knowledge Park III, Greater Noida, Uttar Pradesh 201306",
  },
  {
    id: "yatharth", name: "Yatharth Super Speciality Hospital",
    type: "Private", city: "Greater Noida", area: "Omega I, Greater Noida",
    distanceKm: 6.2, rating: 4.7, reviewCount: 5120,
    mriPrice: 2600, ctPrice: 2000, xrayPrice: 350, priceRange: "₹₹",
    openTime: "08:00", closeTime: "20:00", is24h: false,
    services: ["MRI Scan","CT Scan","X-Ray","Ultrasound","Doctor Service","ECG","Lab Test","Blood Test"],
    emergency: true, phone: "0120-4177777",
    address: "Omega I, Greater Noida, Uttar Pradesh 201304",
  },
  {
    id: "kailash", name: "Kailash Hospital",
    type: "Private", city: "Greater Noida", area: "Alpha 1, Greater Noida",
    distanceKm: 7.1, rating: 4.5, reviewCount: 2140,
    mriPrice: 1900, ctPrice: 1400, xrayPrice: 250, priceRange: "₹₹",
    openTime: "08:00", closeTime: "21:00", is24h: false,
    services: ["MRI Scan","CT Scan","X-Ray","Ultrasound","Doctor Service","Lab Test"],
    emergency: true, phone: "0120-2325000",
    address: "Alpha 1, Greater Noida, Uttar Pradesh 201310",
  },
  {
    id: "fortis-noida", name: "Fortis Hospital Noida",
    type: "Private", city: "Noida", area: "Sector 62, Noida",
    distanceKm: 14.5, rating: 4.8, reviewCount: 6780,
    mriPrice: 2800, ctPrice: 2200, xrayPrice: 400, priceRange: "₹₹",
    openTime: "00:00", closeTime: "23:59", is24h: true,
    services: ["MRI Scan","CT Scan","X-Ray","Ultrasound","Doctor Service","ECG","Lab Test","Blood Test"],
    emergency: true, phone: "0120-5000000",
    address: "Sector 62, Noida, Uttar Pradesh 201307",
  },
  {
    id: "jaypee", name: "Jaypee Hospital",
    type: "Private", city: "Noida", area: "Sector 128, Noida",
    distanceKm: 15.8, rating: 4.7, reviewCount: 4930,
    mriPrice: 2200, ctPrice: 1700, xrayPrice: 320, priceRange: "₹₹",
    openTime: "00:00", closeTime: "23:59", is24h: true,
    services: ["MRI Scan","CT Scan","X-Ray","Ultrasound","Doctor Service","ECG","Lab Test","Blood Test"],
    emergency: true, phone: "0120-4144000",
    address: "Sector 128, Noida, Uttar Pradesh 201304",
  },
  {
    id: "felix", name: "Felix Hospital",
    type: "Private", city: "Noida", area: "Sector 137, Noida",
    distanceKm: 16.4, rating: 4.5, reviewCount: 3210,
    mriPrice: 1800, ctPrice: 1400, priceRange: "₹₹",
    openTime: "00:00", closeTime: "23:59", is24h: true,
    services: ["MRI Scan","CT Scan","X-Ray","Doctor Service","ECG","Lab Test"],
    emergency: true, phone: "0120-4500000",
    address: "Sector 137, Noida, Uttar Pradesh 201305",
  },
  {
    id: "max-noida", name: "Max Super Specialty Hospital Noida",
    type: "Private", city: "Noida", area: "Sector 19, Noida",
    distanceKm: 18.2, rating: 4.8, reviewCount: 7120,
    mriPrice: 3200, ctPrice: 2500, xrayPrice: 500, priceRange: "₹₹₹",
    openTime: "00:00", closeTime: "23:59", is24h: true,
    services: ["MRI Scan","CT Scan","X-Ray","Ultrasound","Doctor Service","ECG","Lab Test","Blood Test"],
    emergency: true, phone: "0120-4555000",
    address: "Sector 19, Noida, Uttar Pradesh 201301",
  },
  {
    id: "esic-noida", name: "ESIC Hospital Noida",
    type: "Government", city: "Noida", area: "Sector 24, Noida",
    distanceKm: 18.9, rating: 4.0, reviewCount: 1890,
    mriPrice: 400, ctPrice: 300, xrayPrice: 80, priceRange: "₹",
    openTime: "08:00", closeTime: "20:00", is24h: false,
    services: ["X-Ray","Ultrasound","Doctor Service","ECG","Lab Test","Blood Test"],
    emergency: false, phone: "0120-2411706",
    address: "Sector 24, Noida, Uttar Pradesh 201301",
  },
  {
    id: "yashoda", name: "Yashoda Hospital Ghaziabad",
    type: "Private", city: "Ghaziabad", area: "Kaushambi, Ghaziabad",
    distanceKm: 19.5, rating: 4.6, reviewCount: 4210,
    mriPrice: 2000, ctPrice: 1600, xrayPrice: 280, priceRange: "₹₹",
    openTime: "00:00", closeTime: "23:59", is24h: true,
    services: ["MRI Scan","CT Scan","X-Ray","Ultrasound","Doctor Service","ECG","Lab Test","Blood Test"],
    emergency: true, phone: "0120-4182000",
    address: "Kaushambi, Ghaziabad, Uttar Pradesh 201010",
  },
  {
    id: "apollo-delhi", name: "Apollo Hospitals Delhi",
    type: "Private", city: "Delhi", area: "Sarita Vihar, New Delhi",
    distanceKm: 32.4, rating: 4.8, reviewCount: 9340,
    mriPrice: 3500, ctPrice: 2800, xrayPrice: 550, priceRange: "₹₹₹",
    openTime: "00:00", closeTime: "23:59", is24h: true,
    services: ["MRI Scan","CT Scan","X-Ray","Ultrasound","Doctor Service","ECG","Lab Test","Blood Test"],
    emergency: true, phone: "011-29871090",
    address: "Sarita Vihar, New Delhi 110076",
  },
  {
    id: "max-saket", name: "Max Hospital Saket",
    type: "Private", city: "Delhi", area: "Saket, New Delhi",
    distanceKm: 33.2, rating: 4.8, reviewCount: 8120,
    mriPrice: 3200, ctPrice: 2600, xrayPrice: 500, priceRange: "₹₹₹",
    openTime: "00:00", closeTime: "23:59", is24h: true,
    services: ["MRI Scan","CT Scan","X-Ray","Ultrasound","Doctor Service","ECG","Lab Test","Blood Test"],
    emergency: true, phone: "011-26515050",
    address: "Press Enclave Road, Saket, New Delhi 110017",
  },
  {
    id: "safdarjung", name: "Safdarjung Hospital",
    type: "Government", city: "Delhi", area: "Ring Road, New Delhi",
    distanceKm: 38.1, rating: 4.6, reviewCount: 5670,
    mriPrice: 900, ctPrice: 600, xrayPrice: 100, priceRange: "₹",
    openTime: "08:00", closeTime: "17:00", is24h: false,
    services: ["MRI Scan","CT Scan","Lab Test","Doctor Service"],
    emergency: true, phone: "011-26730000",
    address: "Ring Road, New Delhi 110029",
  },
  {
    id: "aiims", name: "AIIMS Delhi",
    type: "Government", city: "Delhi", area: "Ansari Nagar, New Delhi",
    distanceKm: 37.5, rating: 4.9, reviewCount: 12400,
    mriPrice: 1200, ctPrice: 800, xrayPrice: 120, priceRange: "₹",
    openTime: "08:00", closeTime: "17:00", is24h: false,
    services: ["MRI Scan","CT Scan","X-Ray","Ultrasound","Doctor Service","ECG","Lab Test","Blood Test"],
    emergency: true, phone: "011-26588500",
    address: "Sri Aurobindo Marg, Ansari Nagar, New Delhi 110029",
  },
  {
    id: "medanta", name: "Medanta The Medicity",
    type: "Private", city: "Gurgaon", area: "Sector 38, Gurugram",
    distanceKm: 42.5, rating: 4.9, reviewCount: 11200,
    mriPrice: 4500, ctPrice: 3500, xrayPrice: 700, priceRange: "₹₹₹",
    openTime: "00:00", closeTime: "23:59", is24h: true,
    services: ["MRI Scan","CT Scan","X-Ray","Ultrasound","Doctor Service","ECG","Lab Test","Blood Test"],
    emergency: true, phone: "0124-4141414",
    address: "CH Baktawar Singh Road, Sector 38, Gurugram 122001",
  },
];

export const DOCTORS: Doctor[] = [
  {
    id:"d1", name:"Dr. Sameer Bansal", specialization:"Radiologist",
    hospital:"Sharda Hospital", hospitalId:"sharda",
    qualifications:["MBBS","MD Radiology"], rating:4.8, reviews:312, fee:600,
    availableToday:true, nextAvailable:"Today, 11:00 AM", experience:12,
    languages:["Hindi","English"], services:["MRI Scan","CT Scan","X-Ray","Ultrasound"],
    bio:"Dr. Sameer Bansal is a highly experienced radiologist with over 12 years of expertise in diagnostic imaging. He specialises in musculoskeletal MRI, neuro-imaging, and intervention radiology. Trained at premier institutions, he has reported over 80,000 scans and is known for his precise diagnosis and patient-friendly approach.",
    education:[
      { year:"2008", degree:"MBBS", institution:"Maulana Azad Medical College, New Delhi" },
      { year:"2012", degree:"MD Radiology", institution:"PGIMER, Chandigarh" },
    ],
    experience_history:[
      { period:"2012–2016", role:"Senior Resident, Radiology", place:"AIIMS Delhi" },
      { period:"2016–2020", role:"Consultant Radiologist", place:"Fortis Hospital, Noida" },
      { period:"2020–present", role:"Senior Consultant Radiologist", place:"Sharda Hospital, Greater Noida" },
    ],
    awards:["Best Radiologist Award — Delhi NCR Health Summit 2021","Excellence in Diagnostic Imaging — Sharda Hospital 2022"],
  },
  {
    id:"d2", name:"Dr. Priya Sharma", specialization:"Senior Radiologist",
    hospital:"AIIMS Delhi", hospitalId:"aiims",
    qualifications:["MBBS","MD","DNB"], rating:4.9, reviews:489, fee:800,
    availableToday:true, nextAvailable:"Today, 2:00 PM", experience:16,
    languages:["Hindi","English","Bengali"], services:["MRI Scan","CT Scan","PET Scan","Mammography"],
    bio:"Dr. Priya Sharma is one of the most respected radiologists at AIIMS Delhi, with 16 years of clinical and academic experience. Her areas of expertise include breast imaging, body MRI, and oncological radiology. She has co-authored 18 research papers in indexed journals and regularly lectures at national radiology conferences.",
    education:[
      { year:"2004", degree:"MBBS", institution:"Lady Hardinge Medical College, Delhi" },
      { year:"2008", degree:"MD Radiology", institution:"AIIMS, New Delhi" },
      { year:"2010", degree:"DNB Radiology", institution:"National Board of Examinations" },
    ],
    experience_history:[
      { period:"2008–2014", role:"Senior Resident, Radiology", place:"AIIMS Delhi" },
      { period:"2014–2018", role:"Assistant Professor, Radiology", place:"AIIMS Delhi" },
      { period:"2018–present", role:"Associate Professor & Senior Consultant", place:"AIIMS Delhi" },
    ],
    awards:["National Radiology Excellence Award 2019","AIIMS Best Faculty Award 2020","Best Research Paper — Indian Radiology Congress 2018"],
  },
  {
    id:"d3", name:"Dr. Arjun Mehta", specialization:"Cardiologist",
    hospital:"Apollo Hospitals Delhi", hospitalId:"apollo-delhi",
    qualifications:["MBBS","DM Cardiology"], rating:4.8, reviews:271, fee:1200,
    availableToday:false, nextAvailable:"Tomorrow, 10:00 AM", experience:18,
    languages:["Hindi","English","Gujarati"], services:["ECG","Echocardiography","Cardiac Consultation","Stress Test"],
    bio:"Dr. Arjun Mehta is a leading interventional cardiologist with 18 years of experience in complex coronary interventions, structural heart disease, and heart failure management. He has performed over 4,000 angioplasties and 600 structural heart procedures. He is a Fellow of the Cardiological Society of India and a member of the American College of Cardiology.",
    education:[
      { year:"2002", degree:"MBBS", institution:"B.J. Medical College, Ahmedabad" },
      { year:"2006", degree:"MD Medicine", institution:"Seth GS Medical College, Mumbai" },
      { year:"2009", degree:"DM Cardiology", institution:"AIIMS, New Delhi" },
      { year:"2010", degree:"Fellowship in Interventional Cardiology", institution:"Cleveland Clinic, USA" },
    ],
    experience_history:[
      { period:"2009–2012", role:"Cardiology Fellow", place:"Cleveland Clinic, USA" },
      { period:"2012–2018", role:"Senior Consultant Cardiologist", place:"Medanta The Medicity" },
      { period:"2018–present", role:"Head of Interventional Cardiology", place:"Apollo Hospitals Delhi" },
    ],
    awards:["Fellow, Cardiological Society of India (FCSI)","ACC Fellow (FACC) — American College of Cardiology","Best Interventional Cardiologist — Apollo Excellence Awards 2022","Young Achiever Award — CSI 2015"],
  },
  {
    id:"d4", name:"Dr. Neha Gupta", specialization:"Neurologist",
    hospital:"Jaypee Hospital", hospitalId:"jaypee",
    qualifications:["MBBS","MD","DM Neurology"], rating:4.7, reviews:198, fee:1000,
    availableToday:true, nextAvailable:"Today, 3:00 PM", experience:14,
    languages:["Hindi","English"], services:["Neurology Consultation","EEG","EMG","Epilepsy Management"],
    bio:"Dr. Neha Gupta is a senior neurologist with 14 years of experience in managing epilepsy, stroke, headache disorders, and neuromuscular diseases. She completed her DM Neurology from NIMHANS Bangalore and has trained at Kings College London. She runs a dedicated epilepsy clinic and headache clinic at Jaypee Hospital.",
    education:[
      { year:"2005", degree:"MBBS", institution:"Maulana Azad Medical College, Delhi" },
      { year:"2009", degree:"MD Medicine", institution:"University College of Medical Sciences, Delhi" },
      { year:"2012", degree:"DM Neurology", institution:"NIMHANS, Bangalore" },
    ],
    experience_history:[
      { period:"2012–2015", role:"Clinical Research Fellow, Neurology", place:"Kings College London, UK" },
      { period:"2015–2020", role:"Consultant Neurologist", place:"Fortis Escorts Hospital, Delhi" },
      { period:"2020–present", role:"Senior Consultant Neurologist", place:"Jaypee Hospital, Noida" },
    ],
    awards:["Best Neurology Paper — Neurological Society of India 2017","Excellence Award — Jaypee Hospital 2023"],
  },
  {
    id:"d5", name:"Dr. Rajesh Patel", specialization:"Orthopedic Surgeon",
    hospital:"Max Hospital Saket", hospitalId:"max-saket",
    qualifications:["MBBS","MS Ortho"], rating:4.9, reviews:402, fee:500,
    availableToday:true, nextAvailable:"Today, 4:00 PM", experience:20,
    languages:["Hindi","English","Marathi"], services:["Joint Replacement","Spine Surgery","Sports Injury","Arthroscopy"],
    bio:"Dr. Rajesh Patel is one of Delhi's leading orthopedic surgeons with 20 years of experience in joint replacement, spine surgery, and sports medicine. He has performed over 3,500 hip and knee replacements. He is the go-to surgeon for professional athletes in the Delhi NCR region and has treated players from IPL, Pro Kabaddi, and Hockey India League.",
    education:[
      { year:"2000", degree:"MBBS", institution:"Grant Medical College, Mumbai" },
      { year:"2004", degree:"MS Orthopedics", institution:"KEM Hospital, Mumbai" },
      { year:"2005", degree:"Fellowship in Joint Replacement", institution:"Müller Foundation, Berne, Switzerland" },
    ],
    experience_history:[
      { period:"2005–2010", role:"Senior Orthopedic Surgeon", place:"Kokilaben Dhirubhai Ambani Hospital, Mumbai" },
      { period:"2010–2018", role:"Consultant Orthopedic Surgeon", place:"Fortis Hospital, Delhi" },
      { period:"2018–present", role:"Senior Director, Orthopedics", place:"Max Hospital Saket" },
    ],
    awards:["Best Orthopedic Surgeon — Delhi Medical Association 2020","Excellence in Joint Replacement — Max Healthcare 2021","Sports Medicine Award — IOA 2019"],
  },
  {
    id:"d6", name:"Dr. Sunita Joshi", specialization:"Gynecologist",
    hospital:"Fortis Hospital Noida", hospitalId:"fortis-noida",
    qualifications:["MBBS","MS OBG"], rating:4.9, reviews:356, fee:700,
    availableToday:true, nextAvailable:"Today, 12:00 PM", experience:17,
    languages:["Hindi","English"], services:["Antenatal Care","High-Risk Pregnancy","Laparoscopy","Hysteroscopy"],
    bio:"Dr. Sunita Joshi is a highly skilled obstetrician and gynaecologist with 17 years of experience. She specialises in high-risk pregnancy management, minimal access surgery (laparoscopy and hysteroscopy), and reproductive medicine. She has delivered over 6,000 babies and performed 2,000+ laparoscopic procedures.",
    education:[
      { year:"2003", degree:"MBBS", institution:"SMS Medical College, Jaipur" },
      { year:"2007", degree:"MS Obstetrics & Gynaecology", institution:"PGIMS, Rohtak" },
    ],
    experience_history:[
      { period:"2007–2012", role:"Senior Resident OBG", place:"AIIMS Delhi" },
      { period:"2012–2018", role:"Consultant Gynaecologist", place:"Apollo Hospital Delhi" },
      { period:"2018–present", role:"Senior Consultant OBG & MAS", place:"Fortis Hospital Noida" },
    ],
    awards:["Best Gynaecologist — Noida Health Awards 2021","Excellence in MAS — Fortis Healthcare 2022"],
  },
  {
    id:"d7", name:"Dr. Vikram Khanna", specialization:"Pulmonologist",
    hospital:"AIIMS Delhi", hospitalId:"aiims",
    qualifications:["MBBS","MD","DM Pulmonology"], rating:4.8, reviews:223, fee:900,
    availableToday:false, nextAvailable:"Tomorrow, 9:00 AM", experience:15,
    languages:["Hindi","English","Punjabi"], services:["Spirometry","Bronchoscopy","Sleep Study","Asthma Clinic"],
    bio:"Dr. Vikram Khanna is a pulmonologist and critical care specialist with 15 years of expertise in asthma, COPD, ILD, sleep disorders, and respiratory failure. He runs one of Delhi's busiest asthma and allergy clinics and is trained in advanced bronchoscopic procedures including EBUS.",
    education:[
      { year:"2004", degree:"MBBS", institution:"Government Medical College, Amritsar" },
      { year:"2008", degree:"MD Respiratory Medicine", institution:"PGI Chandigarh" },
      { year:"2011", degree:"DM Pulmonology & Critical Care", institution:"AIIMS Delhi" },
    ],
    experience_history:[
      { period:"2011–2015", role:"Senior Resident, Pulmonology", place:"AIIMS Delhi" },
      { period:"2015–2019", role:"Assistant Professor, Pulmonology", place:"AIIMS Delhi" },
      { period:"2019–present", role:"Associate Professor & Consultant", place:"AIIMS Delhi" },
    ],
    awards:["Best Paper — Indian Chest Society 2018","AIIMS Teaching Excellence Award 2021"],
  },
  {
    id:"d8", name:"Dr. Aisha Khan", specialization:"General Physician",
    hospital:"Government Institute of Medical Sciences", hospitalId:"gims",
    qualifications:["MBBS","MD"], rating:4.6, reviews:145, fee:300,
    availableToday:true, nextAvailable:"Today, 11:30 AM", experience:9,
    languages:["Hindi","English","Urdu"], services:["OPD Consultation","Fever & Infections","Diabetes Management","Hypertension"],
    bio:"Dr. Aisha Khan is a compassionate general physician at GIMS, Greater Noida, with 9 years of experience. She provides comprehensive primary care, manages lifestyle diseases, and is particularly known for her patient communication skills and accessible consultations at affordable rates.",
    education:[
      { year:"2010", degree:"MBBS", institution:"Hamdard Institute of Medical Sciences, Delhi" },
      { year:"2014", degree:"MD General Medicine", institution:"University of Delhi" },
    ],
    experience_history:[
      { period:"2014–2018", role:"Senior Resident, Medicine", place:"LNJP Hospital Delhi" },
      { period:"2018–present", role:"Medical Officer / Consultant", place:"GIMS, Greater Noida" },
    ],
    awards:["Best Patient Satisfaction Score — GIMS 2022"],
  },
  {
    id:"d9", name:"Dr. Rohit Sharma", specialization:"Gastroenterologist",
    hospital:"Yatharth Super Speciality Hospital", hospitalId:"yatharth",
    qualifications:["MBBS","DM Gastro"], rating:4.7, reviews:189, fee:900,
    availableToday:true, nextAvailable:"Today, 1:00 PM", experience:13,
    languages:["Hindi","English"], services:["Endoscopy","Colonoscopy","ERCP","Liver Disease Management"],
    bio:"Dr. Rohit Sharma is a gastroenterologist with 13 years of experience in endoscopy, hepatology, and inflammatory bowel disease. He has performed over 10,000 upper GI endoscopies and 4,000 colonoscopies. He is trained in advanced therapeutic endoscopy including ERCP and EUS.",
    education:[
      { year:"2006", degree:"MBBS", institution:"University College of Medical Sciences, Delhi" },
      { year:"2010", degree:"MD Medicine", institution:"University of Delhi" },
      { year:"2013", degree:"DM Gastroenterology", institution:"GB Pant Hospital, Delhi" },
    ],
    experience_history:[
      { period:"2013–2017", role:"Consultant Gastroenterologist", place:"Kailash Hospital, Noida" },
      { period:"2017–present", role:"Senior Consultant Gastroenterology", place:"Yatharth Super Speciality Hospital" },
    ],
    awards:["Best Gastroenterologist — UP Medical Excellence Awards 2020","Advanced Endoscopy Training Certificate — SGEI 2014"],
  },
  {
    id:"d10", name:"Dr. Kavita Singh", specialization:"Endocrinologist",
    hospital:"Medanta The Medicity", hospitalId:"medanta",
    qualifications:["MBBS","MD","DM Endocrinology"], rating:4.8, reviews:267, fee:1400,
    availableToday:false, nextAvailable:"Tomorrow, 11:00 AM", experience:16,
    languages:["Hindi","English"], services:["Diabetes Care","Thyroid Management","PCOD","Obesity Clinic"],
    bio:"Dr. Kavita Singh is a leading endocrinologist at Medanta with 16 years of clinical experience. She heads the diabetes and metabolic disorders clinic and specialises in complex thyroid diseases, PCOS, adrenal disorders, and pituitary conditions. She is a national faculty member for diabetes education programmes.",
    education:[
      { year:"2003", degree:"MBBS", institution:"JIPMER, Puducherry" },
      { year:"2007", degree:"MD Medicine", institution:"JIPMER, Puducherry" },
      { year:"2010", degree:"DM Endocrinology", institution:"PGI Chandigarh" },
    ],
    experience_history:[
      { period:"2010–2015", role:"Consultant Endocrinologist", place:"Fortis Memorial Research Institute" },
      { period:"2015–present", role:"Senior Consultant Endocrinology & Diabetes", place:"Medanta The Medicity" },
    ],
    awards:["Best Endocrinologist — Haryana Medical Council 2021","National Faculty — RSSDI 2019,2020,2021","Medanta Excellence Award 2022"],
  },
];

// ─── SERVICES ──────────────────────────────────────────────────────────────
export const SERVICES: Service[] = [
  { id:"mri",    name:"MRI Scan",        duration:"30–60 min", rating:4.8, startingPrice:1200, icon:"🧲",
    description:"Brain, spine, knee, shoulder, whole-body and contrast MRI comparisons.",
    tags:["Radiologist report","DICOM images","Contrast option","Same-day slots"] },
  { id:"ct",     name:"CT Scan",         duration:"10–25 min", rating:4.7, startingPrice:800, icon:"📡",
    description:"Chest, abdomen, head, HRCT and contrast CT pricing across NCR hospitals.",
    tags:["Digital report","Emergency slots","Contrast support","Insurance bill"] },
  { id:"xray",   name:"X-Ray",           duration:"5–15 min",  rating:4.6, startingPrice:200, icon:"🦴",
    description:"Chest, limb, dental, spine and trauma X-ray services near Greater Noida.",
    tags:["Digital film","Quick report","Walk-in slots","Low-cost options"] },
  { id:"usg",    name:"Ultrasound",       duration:"15–30 min", rating:4.7, startingPrice:500, icon:"📳",
    description:"Abdomen, pelvis, pregnancy, KUB, thyroid and Doppler ultrasound.",
    tags:["Female radiologist options","Pregnancy scans","Doppler","Printed report"] },
  { id:"doctor", name:"Doctor Service",  duration:"10–20 min", rating:4.9, startingPrice:500, icon:"👨‍⚕️",
    description:"Book verified specialists working inside the selected hospital or nearby.",
    tags:["Hospital-linked doctors","Qualifications","Ratings","Live slots"] },
  { id:"ecg",    name:"ECG",             duration:"10 min",    rating:4.6, startingPrice:190, icon:"❤️",
    description:"Resting ECG, cardiac screening and cardiologist-reviewed reports.",
    tags:["Cardiac report","Emergency support","Low waiting time","Follow-up option"] },
  { id:"lab",    name:"Lab Test",        duration:"Varies",    rating:4.7, startingPrice:99,  icon:"🔬",
    description:"Complete blood panels, hormone tests, diabetes markers and more.",
    tags:["NABL accredited","Home collection","Same-day report","Insurance accepted"] },
  { id:"blood",  name:"Blood Test",      duration:"5–10 min",  rating:4.8, startingPrice:99,  icon:"🩸",
    description:"CBC, sugar, lipid profile and 100+ pathology tests at verified labs.",
    tags:["Home collection","NABL approved","Digital reports","Bulk discounts"] },
];

// ─── LAB TESTS ─────────────────────────────────────────────────────────────
export const LAB_TESTS: LabTest[] = [
  { id:"cbc",       name:"Complete Blood Count (CBC)",       category:"Blood",    price:149, rating:4.8, reportTime:"6 hrs" },
  { id:"thyroid",   name:"Thyroid Profile Total T3/T4/TSH",  category:"Hormone",  price:399, rating:4.7, reportTime:"12 hrs" },
  { id:"lipid",     name:"Lipid Profile",                    category:"Heart",    price:349, rating:4.7, reportTime:"12 hrs" },
  { id:"lft",       name:"Liver Function Test (LFT)",        category:"Liver",    price:499, rating:4.8, reportTime:"12 hrs" },
  { id:"kft",       name:"Kidney Function Test (KFT)",       category:"Kidney",   price:449, rating:4.8, reportTime:"12 hrs" },
  { id:"hba1c",     name:"HbA1c Diabetes Monitoring",        category:"Diabetes", price:299, rating:4.9, reportTime:"8 hrs" },
  { id:"bsf",       name:"Blood Sugar Fasting",              category:"Diabetes", price:99,  rating:4.7, reportTime:"4 hrs" },
  { id:"bspp",      name:"Blood Sugar PP",                   category:"Diabetes", price:99,  rating:4.7, reportTime:"4 hrs" },
  { id:"vitd",      name:"Vitamin D Total",                  category:"Vitamin",  price:699, rating:4.8, reportTime:"24 hrs" },
  { id:"vitb12",    name:"Vitamin B12",                      category:"Vitamin",  price:549, rating:4.7, reportTime:"24 hrs" },
  { id:"iron",      name:"Iron Studies (TIBC + Ferritin)",   category:"Iron",     price:449, rating:4.7, reportTime:"12 hrs" },
  { id:"crp",       name:"CRP (C-Reactive Protein)",         category:"Infection",price:349, rating:4.8, reportTime:"8 hrs" },
  { id:"urine",     name:"Urine Routine & Microscopy",       category:"Urine",    price:99,  rating:4.7, reportTime:"4 hrs" },
  { id:"uricacid",  name:"Uric Acid",                        category:"Joint",    price:149, rating:4.7, reportTime:"6 hrs" },
  { id:"psa",       name:"PSA (Prostate Specific Antigen)",  category:"Prostate", price:499, rating:4.8, reportTime:"12 hrs" },
  { id:"dengue",    name:"Dengue NS1 Antigen",               category:"Infection",price:499, rating:4.8, reportTime:"6 hrs" },
];

// ─── HELPERS ───────────────────────────────────────────────────────────────
export function getHospitalStatus(h: Hospital): { label: string; color: "green" | "orange" | "red" } {
  if (h.is24h) return { label: "Available 24/7", color: "green" };
  const now  = new Date();
  const mins = now.getHours() * 60 + now.getMinutes();
  const [oh, om] = h.openTime.split(":").map(Number);
  const [ch, cm] = h.closeTime.split(":").map(Number);
  const open  = oh * 60 + om;
  const close = ch * 60 + cm;
  if (mins >= open && mins < close) {
    const closeH = ch > 12 ? ch - 12 : ch;
    const period = ch >= 12 ? "PM" : "AM";
    return { label: `Available today till ${closeH}:${cm.toString().padStart(2,"0")} ${period}`, color: "green" };
  }
  const openH = oh > 12 ? oh - 12 : oh;
  const period = oh >= 12 ? "PM" : "AM";
  return { label: `Opens tomorrow at ${openH}:${om.toString().padStart(2,"0")} ${period}`, color: "orange" };
}
