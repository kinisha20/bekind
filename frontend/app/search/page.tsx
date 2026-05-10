"use client";
import { useState, useEffect } from "react";
import { searchApi } from "@/lib/api";
import { useSearchParams, useRouter } from "next/navigation";
import { Search, Building2, Stethoscope, Activity, Loader2, MapPin, Star, Shield } from "lucide-react";
import Link from "next/link";
import toast from "react-hot-toast";
import { Suspense } from "react";

function SearchContent() {
  const searchParams = useSearchParams();
  const router = useRouter();
  const [query, setQuery] = useState(searchParams.get("q") || "");
  const [results, setResults] = useState<any[]>([]);
  const [loading, setLoading] = useState(false);
  const [type, setType] = useState<"hospital" | "doctor" | "service">("hospital");

  const doSearch = async (q: string) => {
    if (!q.trim()) return;
    setLoading(true);
    try {
      const res = await searchApi.search({ q, type });
      setResults(res.data?.results || res.data?.data || []);
    } catch {
      toast.error("Search failed");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    if (searchParams.get("q")) doSearch(searchParams.get("q") || "");
  }, []);

  const handleSearch = (e: React.FormEvent) => {
    e.preventDefault();
    router.push(`/search?q=${encodeURIComponent(query)}`);
    doSearch(query);
  };

  return (
    <div className="min-h-screen bg-surface-soft">
      <div className="bg-white border-b border-gray-100 py-8">
        <div className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8">
          <h1 className="text-2xl font-serif font-bold text-gray-900 mb-4">Search</h1>
          <form onSubmit={handleSearch} className="flex gap-3 mb-4">
            <div className="relative flex-1">
              <Search size={16} className="absolute left-4 top-1/2 -translate-y-1/2 text-gray-400" />
              <input
                value={query}
                onChange={(e) => setQuery(e.target.value)}
                placeholder="Search hospitals, doctors, services..."
                className="input pl-10 h-12 text-base"
                autoFocus
              />
            </div>
            <button type="submit" className="btn-primary h-12 px-6">Search</button>
          </form>
          <div className="flex gap-2">
            {(["hospital", "doctor", "service"] as const).map((t) => (
              <button
                key={t}
                onClick={() => setType(t)}
                className={`px-4 py-2 rounded-full text-sm font-medium transition-all capitalize ${
                  type === t ? "bg-primary text-white" : "bg-gray-100 text-gray-500 hover:bg-gray-200"
                }`}
              >
                {t}s
              </button>
            ))}
          </div>
        </div>
      </div>

      <div className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        {loading ? (
          <div className="flex justify-center py-16">
            <Loader2 size={32} className="animate-spin text-primary" />
          </div>
        ) : results.length === 0 && query ? (
          <div className="text-center py-16 text-gray-400">
            <Search size={48} className="mx-auto mb-4 opacity-20" />
            <p>No results found for "{query}"</p>
          </div>
        ) : (
          <div className="flex flex-col gap-3">
            {results.map((r: any) => (
              <Link
                key={r.id}
                href={type === "hospital" ? `/hospitals/${r.slug}` : type === "doctor" ? `/doctors/${r.id}` : `/services?category=${r.category}`}
                className="card p-4 hover:shadow-float transition-all duration-200 hover:-translate-y-0.5 flex items-center gap-4"
              >
                <div className="w-10 h-10 rounded-xl bg-primary-pale flex items-center justify-center text-primary shrink-0">
                  {type === "hospital" ? <Building2 size={18} /> : type === "doctor" ? <Stethoscope size={18} /> : <Activity size={18} />}
                </div>
                <div className="flex-1 min-w-0">
                  <div className="flex items-center gap-2">
                    <span className="font-medium text-gray-900 truncate">{r.name}</span>
                    {r.is_verified && <Shield size={12} className="text-primary shrink-0" />}
                  </div>
                  {(r.area || r.city || r.specialization) && (
                    <div className="flex items-center gap-1 text-xs text-gray-400 mt-0.5">
                      <MapPin size={10} /> {r.area || r.specialization || r.city}
                    </div>
                  )}
                </div>
                {r.overall_rating && (
                  <div className="flex items-center gap-1 text-sm text-gray-500 shrink-0">
                    <Star size={12} className="text-yellow-400 fill-current" /> {r.overall_rating.toFixed(1)}
                  </div>
                )}
              </Link>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}

export default function SearchPage() {
  return (
    <Suspense>
      <SearchContent />
    </Suspense>
  );
}
