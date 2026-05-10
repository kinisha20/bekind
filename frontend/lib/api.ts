import axios from "axios";

const BASE_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000/v1";

export const api = axios.create({
  baseURL: BASE_URL,
  timeout: 15000,
  headers: { "Content-Type": "application/json" },
});

// Request interceptor — attach auth token
api.interceptors.request.use((config) => {
  if (typeof window !== "undefined") {
    const raw = localStorage.getItem("bekind_auth");
    if (raw) {
      try {
        const auth = JSON.parse(raw);
        const token = auth?.state?.access_token;
        if (token) config.headers.Authorization = `Bearer ${token}`;
      } catch {}
    }
  }
  return config;
});

// Response interceptor — normalize errors
api.interceptors.response.use(
  (res) => res,
  (err) => {
    const msg = err?.response?.data?.detail || err?.response?.data?.error?.message || err.message;
    return Promise.reject(new Error(msg));
  }
);

// ── Auth ─────────────────────────────────────────────────────────────
export const authApi = {
  sendOtp: (phone: string) => api.post("/auth/otp/send", { phone }),
  verifyOtp: (phone: string, otp: string) => api.post("/auth/otp/verify", { phone, otp }),
  refresh: (refresh_token: string) => api.post("/auth/refresh", { refresh_token }),
  logout: (refresh_token: string) => api.post("/auth/logout", { refresh_token }),
  me: () => api.get("/users/me"),
  updateMe: (data: { name?: string; email?: string }) => api.patch("/users/me", data),
};

// ── Hospitals ─────────────────────────────────────────────────────────
export const hospitalApi = {
  list: (params?: Record<string, unknown>) => api.get("/hospitals", { params }),
  get: (slugOrId: string) => api.get(`/hospitals/${slugOrId}`),
  create: (data: Record<string, unknown>) => api.post("/hospitals", data),
  update: (id: string, data: Record<string, unknown>) => api.patch(`/hospitals/${id}`, data),
  verify: (id: string, status: string) => api.patch(`/hospitals/${id}/verify`, { status }),
  compare: (params: Record<string, unknown>) => api.get("/hospitals/compare", { params }),
  stats: (id: string, params?: Record<string, unknown>) => api.get(`/hospitals/${id}/stats`, { params }),
  admins: (id: string) => api.get(`/hospitals/${id}/admins`),
  getBookings: (id: string, params?: Record<string, unknown>) => api.get(`/hospitals/${id}/bookings`, { params }),
};

// ── Services & Pricing ───────────────────────────────────────────────
export const serviceApi = {
  list: (params?: Record<string, unknown>) => api.get("/services", { params }),
  categories: () => api.get("/services/categories"),
  compare: (params: Record<string, unknown>) => api.get("/pricing/compare", { params }),
  hospitalPricing: (id: string) => api.get(`/hospitals/${id}/pricing`),
  upsertPricing: (id: string, serviceId: string, data: Record<string, unknown>) =>
    api.put(`/hospitals/${id}/pricing/${serviceId}`, data),
  pricingHistory: (id: string, serviceId: string) => api.get(`/hospitals/${id}/pricing/${serviceId}/history`),
  createAlert: (data: Record<string, unknown>) => api.post("/pricing/alerts", data),
  myAlerts: () => api.get("/pricing/alerts"),
  deleteAlert: (id: string) => api.delete(`/pricing/alerts/${id}`),
  flagPrice: (hospitalId: string, serviceId: string, data: Record<string, unknown>) =>
    api.post(`/pricing/${hospitalId}/${serviceId}/flag`, data),
};

// ── Doctors & Slots ──────────────────────────────────────────────────
export const doctorApi = {
  list: (params?: Record<string, unknown>) => api.get("/doctors", { params }),
  get: (id: string) => api.get(`/doctors/${id}`),
  slots: (id: string, date: string) => api.get(`/doctors/${id}/slots`, { params: { date } }),
  hospitalDoctors: (hospitalId: string, params?: Record<string, unknown>) =>
    api.get(`/hospitals/${hospitalId}/doctors`, { params }),
  hospitalSlots: (hospitalId: string, params?: Record<string, unknown>) =>
    api.get(`/hospitals/${hospitalId}/slots`, { params }),
  create: (data: Record<string, unknown>) => api.post("/doctors", data),
  update: (id: string, data: Record<string, unknown>) => api.patch(`/doctors/${id}`, data),
  generateSlots: (id: string, data: Record<string, unknown>) => api.post(`/doctors/${id}/slots/generate`, data),
};

// ── Bookings ─────────────────────────────────────────────────────────
export const bookingApi = {
  create: (data: Record<string, unknown>) => api.post("/appointments", data),
  myBookings: (params?: Record<string, unknown>) => api.get("/appointments/me", { params }),
  get: (id: string) => api.get(`/appointments/${id}`),
  cancel: (id: string) => api.delete(`/appointments/${id}`),
  complete: (id: string) => api.patch(`/appointments/${id}/complete`),
  noShow: (id: string) => api.patch(`/appointments/${id}/no_show`),
};

// ── Payments ─────────────────────────────────────────────────────────
export const paymentApi = {
  initiate: (booking_id: string) => api.post("/payments/initiate", { booking_id }),
  verify: (data: Record<string, unknown>) => api.post("/payments/verify", data),
  get: (id: string) => api.get(`/payments/${id}`),
  invoice: (id: string) => api.get(`/payments/${id}/invoice`),
  refund: (id: string) => api.post(`/payments/${id}/refund`),
};

// ── Reviews ──────────────────────────────────────────────────────────
export const reviewApi = {
  submit: (data: Record<string, unknown>) => api.post("/reviews", data),
  hospitalReviews: (hospitalId: string, params?: Record<string, unknown>) =>
    api.get(`/hospitals/${hospitalId}/reviews`, { params }),
  myReviews: () => api.get("/reviews/me"),
  flag: (id: string, data: Record<string, unknown>) => api.post(`/reviews/${id}/flag`, data),
  moderate: (id: string, data: Record<string, unknown>) => api.patch(`/admin/reviews/${id}/moderate`, data),
  queue: (params?: Record<string, unknown>) => api.get("/admin/reviews/queue", { params }),
};

// ── Search ───────────────────────────────────────────────────────────
export const searchApi = {
  search: (params: Record<string, unknown>) => api.get("/search", { params }),
  autocomplete: (q: string) => api.get("/search/autocomplete", { params: { q } }),
  nearby: (lat: number, lng: number, radius_km = 10) =>
    api.get("/search/nearby", { params: { lat, lng, radius_km } }),
  filters: (city?: string) => api.get("/search/filters", { params: { city } }),
};

// ── Emergency ────────────────────────────────────────────────────────
export const emergencyApi = {
  nearby: (lat: number, lng: number, radius_km = 5) =>
    api.get("/emergency/nearby", { params: { lat, lng, radius_km } }),
  get: (id: string) => api.get(`/emergency/hospitals/${id}`),
  updateStatus: (id: string, data: Record<string, unknown>) =>
    api.patch(`/hospitals/${id}/emergency-status`, data),
};
