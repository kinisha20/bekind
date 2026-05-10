"use client";
import { useState, useEffect } from "react";
import { useParams, useRouter } from "next/navigation";
import { hospitalApi, serviceApi, doctorApi } from "@/lib/api";
import { Hospital, HospitalPricing, Doctor } from "@/types";
import {
  Shield, Star, MapPin, Phone, AlertTriangle, Clock,
  ChevronRight, Building2, Users, Activity, Stethoscope, ArrowLeft,
} from "lucide-react";
import Link from "next/link";
import toast from "react-hot-toast";

function PricingRow({ item }: { item: HospitalPricing }) {
  const age = item.last_verified_at
    ? Math.floor((Date.now() - new Date(item.last_verified_at).getTime()) / (1000 * 60 * 60 * 24))
    : null;
  const isStale = age !== null && age > 30;
  return (
    <div className="flex items-center justify-between py-3 border-b border-gray-50 last:border-0">
      <div>
        <span className="text-sm font-medium text-gray-800">{item.service_name || "Service"}</span>
        {isStale && (
          <span className="ml-2 text-xs text-yellow-600 bg-yellow-50 px-2 py-0.5 rounded-full">Unverified — may be outdated</span>
        )}
        {item.wait_time_mins && (
          <span className="ml-2 text-xs text-gray-400 flex items-center gap-0.5 inline-flex">
            <Clock size={10} /> ~{item.wait_time_mins} min
          </span>
        )}
      </div>
      <div className="text-right">
        <div className="text-sm font-bold text-primary-dark">
          ₹{item.price_min.toLocaleString("en-IN")}
          {item.price_max > item.price_min && ` – ₹${item.price_max.toLocaleString("en-IN")}`}
        </div>
        {!item.availability && <div className="text-xs text-red-500">Unavailable</div>}
      </div>
    </div>
  );
}

function DoctorCard({ doctor }: { doctor: Doctor }) {
  return (
    <Link href={`/doctors/${doctor.id}`} className="card p-4 hover:shadow-float transition-all duration-300 hover:-translate-y-0.5 block">
      <div className="flex items-center gap-3 mb-2">
        <div className="w-10 h-10 rounded-full bg-primary-pale flex items-center justify-center text-primary font-bold text-sm">
          {doctor.name.charAt(0)}
        </div>
        <div className="flex-1 min-w-0">
          <p className="text-sm font-semibold text-gray-900 truncate">Dr. {doctor.name}</p>
          <p className="text-xs text-gray-500 truncate">{doctor.specialization}</p>
        </div>
        {doctor.available_today && <span className="badge-green badge text-xs shrink-0">Available Today</span>}
      </div>
      <div className="flex items-center justify-between text-xs text-gray-500">
        <span>{doctor.experience_years ? `${doctor.experience_years} yrs exp` : ""}</span>
        {doctor.consultation_fee && <span className="font-semibold text-primary-dark">₹{doctor.consultation_fee}</span>}
      </div>
    </Link>
  );
}

export default function HospitalDetailPage() {
  const { slug } = useParams() as { slug: string };
  const router = useRouter();
  const [hospital, setHospital] = useState<Hospital | null>(null);
  const [pricing, setPricing] = useState<HospitalPricing[]>([]);
  const [doctors, setDoctors] = useState<Doctor[]>([]);
  const [activeTab, setActiveTab] = useState<"pricing" | "doctors" | "reviews">("pricing");
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    (async () => {
      try {
        const [hRes, pRes, dRes] = await Promise.allSettled([
          hospitalApi.get(slug),
          hospitalApi.get(slug).then((r) => serviceApi.hospitalPricing(r.data?.id || slug)),
          hospitalApi.get(slug).then((r) => doctorApi.hospitalDoctors(r.data?.id || slug)),
        ]);
        if (hRes.status === "fulfilled") setHospital(hRes.value.data);
        if (pRes.status === "fulfilled") setPricing(pRes.value.data?.data || pRes.value.data || []);
        if (dRes.status === "fulfilled") setDoctors(dRes.value.data?.data || dRes.value.data || []);
      } catch {
        toast.error("Hospital not found");
        router.push("/hospitals");
      } finally {
        setLoading(false);
      }
    })();
  }, [slug]);

  if (loading) {
    return (
      <div className="min-h-screen bg-surface-soft flex items-center justify-center">
        <div className="w-8 h-8 border-2 border-primary border-t-transparent rounded-full animate-spin" />
      </div>
    );
  }

  if (!hospital) return null;

  const tabs = [
    { key: "pricing", label: "Pricing", icon: <Activity size={14} />, count: pricing.length },
    { key: "doctors", label: "Doctors", icon: <Stethoscope size={14} />, count: doctors.length },
    { key: "reviews", label: "Reviews", icon: <Star size={14} />, count: hospital.total_reviews },
  ] as const;

  return (
    <div className="min-h-screen bg-surface-soft">
      {/* Hero */}
      <div className="bg-white border-b border-gray-100">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-6">
          <button onClick={() => router.back()} className="flex items-center gap-1.5 text-sm text-gray-400 hover:text-primary mb-4 transition-colors">
            <ArrowLeft size={14} /> Back to Hospitals
          </button>

          <div className="flex flex-col md:flex-row md:items-start gap-6">
            {/* Icon */}
            <div className="w-16 h-16 rounded-2xl bg-primary-pale flex items-center justify-center text-2xl shrink-0">
              🏥
            </div>

            <div className="flex-1">
              <div className="flex items-center gap-2 flex-wrap mb-1">
                <h1 className="text-2xl md:text-3xl font-serif font-bold text-gray-900">{hospital.name}</h1>
                {hospital.is_verified && (
                  <Shield size={18} className="text-primary" aria-label="Verified hospital" />
                )}
                {hospital.emergency_available && (
                  <span className="badge-red badge">🚨 Emergency</span>
                )}
              </div>

              <div className="flex items-center gap-1 text-sm text-gray-500 mb-3">
                <MapPin size={13} />
                {[hospital.address, hospital.area, hospital.city].filter(Boolean).join(", ")}
              </div>

              <div className="flex items-center gap-4 flex-wrap text-sm">
                {hospital.overall_rating ? (
                  <div className="flex items-center gap-1 font-medium">
                    <Star size={14} className="text-yellow-400 fill-current" />
                    {hospital.overall_rating.toFixed(1)}
                    <span className="text-gray-400">({hospital.total_reviews} reviews)</span>
                  </div>
                ) : null}
                {hospital.hospital_type && (
                  <span className={`badge ${hospital.hospital_type === "government" ? "badge-blue" : "badge-green"}`}>
                    {hospital.hospital_type}
                  </span>
                )}
                {hospital.phone && (
                  <a href={`tel:${hospital.phone}`} className="flex items-center gap-1 text-primary hover:underline">
                    <Phone size={13} /> {hospital.phone}
                  </a>
                )}
              </div>
            </div>

            {/* CTA */}
            <div className="flex flex-col gap-2 shrink-0">
              <Link
                href={`/hospitals/${hospital.slug}/book`}
                className="btn-primary"
              >
                Book Appointment
              </Link>
              <Link href={`/compare?hospital=${hospital.id}`} className="btn-outline text-sm px-4 py-2">
                Compare Prices
              </Link>
            </div>
          </div>
        </div>

        {/* Tabs */}
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 flex gap-0 border-t border-gray-100">
          {tabs.map((tab) => (
            <button
              key={tab.key}
              onClick={() => setActiveTab(tab.key)}
              className={`flex items-center gap-2 px-5 py-4 text-sm font-medium border-b-2 transition-all duration-200 ${
                activeTab === tab.key
                  ? "border-primary text-primary"
                  : "border-transparent text-gray-500 hover:text-gray-700"
              }`}
            >
              {tab.icon} {tab.label}
              {tab.count ? <span className="ml-1 text-xs bg-gray-100 text-gray-500 px-1.5 py-0.5 rounded-full">{tab.count}</span> : null}
            </button>
          ))}
        </div>
      </div>

      {/* Tab content */}
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        {activeTab === "pricing" && (
          <div className="max-w-2xl">
            <h2 className="text-lg font-semibold text-gray-900 mb-4">Service Pricing</h2>
            {pricing.length === 0 ? (
              <div className="card p-8 text-center text-gray-400">
                <Activity size={32} className="mx-auto mb-2 opacity-30" />
                No pricing data available yet
              </div>
            ) : (
              <div className="card p-6">
                {pricing.map((p) => <PricingRow key={p.service_id} item={p} />)}
              </div>
            )}
            <p className="text-xs text-gray-400 mt-3">* Prices are indicative. Contact hospital to confirm before visit.</p>
          </div>
        )}

        {activeTab === "doctors" && (
          <div>
            <h2 className="text-lg font-semibold text-gray-900 mb-4">Doctors at {hospital.name}</h2>
            {doctors.length === 0 ? (
              <div className="card p-8 text-center text-gray-400">
                <Users size={32} className="mx-auto mb-2 opacity-30" />
                No doctors listed yet
              </div>
            ) : (
              <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-4">
                {doctors.map((d) => <DoctorCard key={d.id} doctor={d} />)}
              </div>
            )}
          </div>
        )}

        {activeTab === "reviews" && (
          <div className="max-w-2xl">
            <h2 className="text-lg font-semibold text-gray-900 mb-4">Patient Reviews</h2>
            <div className="card p-8 text-center text-gray-400">
              <Star size={32} className="mx-auto mb-2 opacity-30" />
              Reviews are loading from verified bookings
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
