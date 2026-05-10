"use client";
import { useState, useEffect } from "react";
import { serviceApi } from "@/lib/api";
import { Service, PriceComparison } from "@/types";
import { ArrowRight, TrendingDown, Shield, Star, MapPin, AlertTriangle } from "lucide-react";
import Link from "next/link";
import toast from "react-hot-toast";

export default function ComparePricesPage() {
  const [services, setServices] = useState<Service[]>([]);
  const [selectedService, setSelectedService] = useState("");
  const [results, setResults] = useState<PriceComparison[]>([]);
  const [loading, setLoading] = useState(false);
  const [searched, setSearched] = useState(false);

  useEffect(() => {
    serviceApi.list().then((res) => setServices(res.data?.data || res.data || [])).catch(() => {});
  }, []);

  const handleCompare = async () => {
    if (!selectedService) { toast.error("Please select a service"); return; }
    setLoading(true);
    try {
      const res = await serviceApi.compare({ service_id: selectedService, radius_km: 50 });
      setResults(res.data?.data || res.data || []);
      setSearched(true);
    } catch (err: any) {
      toast.error(err.message || "Failed to fetch prices");
    } finally {
      setLoading(false);
    }
  };

  const minPrice = results.length ? Math.min(...results.map((r) => r.price_min)) : 0;
  const maxPrice = results.length ? Math.max(...results.map((r) => r.price_max)) : 0;
  const savings = maxPrice - minPrice;

  return (
    <div className="min-h-screen bg-surface-soft">
      {/* Header */}
      <div className="bg-gradient-to-br from-primary-dark to-accent text-white py-16">
        <div className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8 text-center">
          <TrendingDown size={40} className="mx-auto mb-4 text-primary-light" />
          <h1 className="text-4xl font-serif font-bold mb-3">Compare Hospital Prices</h1>
          <p className="text-primary-light/80 text-lg max-w-xl mx-auto">
            See real-time pricing for any medical service across all verified hospitals in Delhi NCR.
          </p>

          {/* Service selector */}
          <div className="mt-8 flex flex-col sm:flex-row gap-3 max-w-2xl mx-auto">
            <select
              value={selectedService}
              onChange={(e) => setSelectedService(e.target.value)}
              className="flex-1 h-12 px-4 rounded-xl bg-white/10 border border-white/20 text-white placeholder-white/50 focus:outline-none focus:ring-2 focus:ring-white/30 text-sm"
            >
              <option value="" className="text-gray-800">Select a medical service...</option>
              {services.map((s) => (
                <option key={s.id} value={s.id} className="text-gray-800">{s.name}</option>
              ))}
            </select>
            <button
              onClick={handleCompare}
              disabled={loading || !selectedService}
              className="h-12 px-8 bg-white text-primary font-bold rounded-xl hover:bg-primary-light hover:text-white transition-all text-sm disabled:opacity-50"
            >
              {loading ? "Comparing..." : "Compare Prices →"}
            </button>
          </div>
        </div>
      </div>

      <div className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8 py-10">
        {searched && results.length > 0 && (
          <>
            {/* Savings banner */}
            {savings > 0 && (
              <div className="card bg-green-50 border-green-200 p-4 mb-6 flex items-center gap-3">
                <div className="text-2xl">💚</div>
                <div>
                  <p className="font-semibold text-green-800">You can save up to <span className="text-xl">₹{savings.toLocaleString("en-IN")}</span></p>
                  <p className="text-sm text-green-600">by choosing the most affordable verified hospital</p>
                </div>
              </div>
            )}

            <div className="flex items-center justify-between mb-4">
              <h2 className="text-lg font-semibold text-gray-900">{results.length} hospitals found</h2>
              <span className="text-xs text-gray-400">Sorted by price (lowest first)</span>
            </div>

            <div className="flex flex-col gap-4">
              {results.map((r, i) => {
                const isCheapest = r.price_min === minPrice;
                return (
                  <Link key={r.hospital_id} href={`/hospitals/${r.hospital_slug}`} className="block">
                    <div className={`card p-5 hover:shadow-float transition-all duration-300 hover:-translate-y-0.5 ${isCheapest ? "border-primary border-2" : ""}`}>
                      {isCheapest && (
                        <div className="flex items-center gap-1 text-xs font-bold text-primary mb-2">
                          <TrendingDown size={12} /> BEST PRICE
                        </div>
                      )}
                      <div className="flex items-center justify-between">
                        <div>
                          <div className="flex items-center gap-2">
                            <span className="text-sm font-semibold text-gray-900">{r.hospital_name}</span>
                            {r.is_verified && <Shield size={13} className="text-primary" />}
                          </div>
                          <div className="flex items-center gap-3 mt-1 text-xs text-gray-400">
                            {r.overall_rating && (
                              <span className="flex items-center gap-0.5">
                                <Star size={10} className="text-yellow-400 fill-current" /> {r.overall_rating.toFixed(1)}
                              </span>
                            )}
                            {r.distance_km && <span><MapPin size={10} className="inline" /> {r.distance_km.toFixed(1)} km</span>}
                          </div>
                        </div>
                        <div className="text-right">
                          <div className="text-xl font-bold text-primary-dark">
                            ₹{r.price_min.toLocaleString("en-IN")}
                          </div>
                          {r.price_max > r.price_min && (
                            <div className="text-xs text-gray-400">up to ₹{r.price_max.toLocaleString("en-IN")}</div>
                          )}
                        </div>
                      </div>
                    </div>
                  </Link>
                );
              })}
            </div>

            <p className="text-xs text-gray-400 text-center mt-6">
              * Prices are indicative and may vary. Contact the hospital to confirm before visiting.
            </p>
          </>
        )}

        {searched && results.length === 0 && !loading && (
          <div className="card p-12 text-center text-gray-400">
            <AlertTriangle size={32} className="mx-auto mb-3 opacity-30" />
            <p>No pricing data found for this service. Try a different service.</p>
          </div>
        )}

        {!searched && (
          <div className="text-center py-12 text-gray-400">
            <TrendingDown size={48} className="mx-auto mb-4 opacity-20" />
            <p>Select a service above to compare prices across hospitals</p>
          </div>
        )}
      </div>
    </div>
  );
}
