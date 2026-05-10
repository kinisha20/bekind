// BeKind — TypeScript Types & Interfaces

export interface User {
  id: string;
  phone: string;
  email?: string;
  name?: string;
  role: "patient" | "hospital_admin" | "super_admin";
  created_at: string;
}

export interface AuthTokens {
  access_token: string;
  refresh_token: string;
  user: User;
}

export interface Hospital {
  id: string;
  slug: string;
  name: string;
  address?: string;
  phone?: string;
  area?: string;
  city?: string;
  lat?: number;
  lng?: number;
  hospital_type?: "government" | "private" | "clinic";
  is_verified?: boolean;
  is_active?: boolean;
  emergency_available?: boolean;
  verification_status?: string;
  overall_rating?: number;
  total_reviews?: number;
  distance_km?: number;
  er_wait_time_mins?: number;
}

export interface Service {
  id: string;
  slug: string;
  name: string;
  category: "imaging" | "lab" | "procedure" | "consultation" | "emergency";
  description?: string;
  icon_url?: string;
}

export interface HospitalPricing {
  service_id: string;
  service_name?: string;
  price_min: number;
  price_max: number;
  currency: string;
  availability: boolean;
  wait_time_mins?: number;
  last_verified_at?: string;
}

export interface PriceComparison {
  hospital_id: string;
  hospital_name: string;
  hospital_slug: string;
  price_min: number;
  price_max: number;
  distance_km?: number;
  is_verified?: boolean;
  overall_rating?: number;
}

export interface Doctor {
  id: string;
  name: string;
  specialization: string;
  qualification?: string;
  experience_years?: number;
  consultation_fee?: number;
  rating?: number;
  available_today?: boolean;
  hospital_id: string;
  hospital_name?: string;
}

export interface Slot {
  id: string;
  doctor_id: string;
  hospital_id: string;
  date: string;
  start_time: string;
  end_time: string;
  status: "available" | "booked" | "blocked" | "expired";
  slot_type: "consultation" | "procedure";
}

export interface Booking {
  id: string;
  booking_ref: string;
  user_id: string;
  slot_id: string;
  hospital_id: string;
  service_id?: string;
  status: "pending" | "confirmed" | "cancelled_by_patient" | "cancelled_by_hospital" | "completed" | "no_show";
  payment_status: "unpaid" | "paid" | "refunded" | "failed";
  amount_paid?: number;
  booked_at: string;
  slot_date?: string;
  slot_start_time?: string;
  slot_end_time?: string;
  hospital_name?: string;
  patient_name?: string;
  patient_phone?: string;
}

export interface Review {
  id: string;
  user_id: string;
  hospital_id: string;
  booking_id: string;
  rating: number;
  title: string;
  body: string;
  moderation_status: string;
  created_at: string;
  reviewer_name?: string;
}

export interface Payment {
  id: string;
  booking_id: string;
  razorpay_order_id: string;
  razorpay_payment_id?: string;
  amount: number;
  currency: string;
  status: "initiated" | "paid" | "failed" | "refunded";
}

export interface EmergencyHospital extends Hospital {
  emergency_phone?: string;
  route_url?: string;
}

export interface ApiResponse<T = unknown> {
  success: boolean;
  data?: T;
  error?: {
    code: string;
    message: string;
    field?: string;
    request_id?: string;
  };
}

export interface PaginatedResponse<T> {
  data: T[];
  total: number;
  page: number;
  limit: number;
  has_more: boolean;
}

export interface BookingFlowState {
  hospital?: Hospital;
  service?: Service;
  doctor?: Doctor;
  slot?: Slot;
  patientName: string;
  patientPhone: string;
  patientAge?: number;
  notes: string;
}
