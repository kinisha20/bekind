"use client";
import { useState, useEffect } from "react";
import { authApi } from "@/lib/api";
import { useAuthStore } from "@/store/authStore";
import { useRouter } from "next/navigation";
import { User, Mail, Phone, Shield, LogOut, Edit3, Save, X } from "lucide-react";
import toast from "react-hot-toast";

export default function ProfilePage() {
  const { isAuthenticated, user, updateUser, clearAuth, refresh_token } = useAuthStore();
  const router = useRouter();
  const [editing, setEditing] = useState(false);
  const [name, setName] = useState(user?.name || "");
  const [email, setEmail] = useState(user?.email || "");
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    if (!isAuthenticated) router.push("/auth/login");
  }, [isAuthenticated]);

  const handleSave = async () => {
    setLoading(true);
    try {
      const res = await authApi.updateMe({ name, email });
      updateUser(res.data);
      toast.success("Profile updated successfully!");
      setEditing(false);
    } catch (err: any) {
      toast.error(err.message || "Failed to update profile");
    } finally {
      setLoading(false);
    }
  };

  const handleLogout = async () => {
    try { if (refresh_token) await authApi.logout(refresh_token); } catch {}
    clearAuth();
    toast.success("Logged out");
    router.push("/");
  };

  if (!user) return null;

  const roleColor = user.role === "super_admin" ? "bg-purple-100 text-purple-700" : user.role === "hospital_admin" ? "bg-blue-100 text-blue-700" : "bg-green-100 text-green-700";

  return (
    <div className="min-h-screen bg-surface-soft py-10">
      <div className="max-w-2xl mx-auto px-4">
        {/* Header card */}
        <div className="card p-8 mb-6">
          <div className="flex items-center gap-5 mb-6">
            <div className="w-20 h-20 rounded-2xl bg-gradient-to-br from-primary-pale to-primary/20 flex items-center justify-center text-3xl font-bold text-primary-dark">
              {user.name?.charAt(0) || user.phone.charAt(0)}
            </div>
            <div>
              <h1 className="text-2xl font-serif font-bold text-gray-900">{user.name || "BeKind User"}</h1>
              <div className="flex items-center gap-2 mt-1">
                <Phone size={13} className="text-gray-400" />
                <span className="text-sm text-gray-500">+91 {user.phone}</span>
              </div>
              <span className={`mt-2 inline-block badge text-xs ${roleColor}`}>
                {user.role?.replace("_", " ")}
              </span>
            </div>
          </div>

          {/* Edit form */}
          {editing ? (
            <div className="space-y-4 border-t border-gray-100 pt-6">
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1.5">Full Name</label>
                <input value={name} onChange={(e) => setName(e.target.value)} placeholder="Your name" className="input" />
              </div>
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1.5">Email Address</label>
                <input type="email" value={email} onChange={(e) => setEmail(e.target.value)} placeholder="you@example.com" className="input" />
              </div>
              <div className="flex gap-3">
                <button onClick={handleSave} disabled={loading} className="btn-primary">
                  {loading ? "Saving..." : <><Save size={14} /> Save Changes</>}
                </button>
                <button onClick={() => setEditing(false)} className="btn-ghost">
                  <X size={14} /> Cancel
                </button>
              </div>
            </div>
          ) : (
            <div className="border-t border-gray-100 pt-4 flex items-center justify-between">
              <div className="text-sm text-gray-500">
                {user.email ? (
                  <div className="flex items-center gap-2"><Mail size={13} /> {user.email}</div>
                ) : (
                  <span className="text-gray-400">No email added</span>
                )}
              </div>
              <button onClick={() => setEditing(true)} className="btn-ghost text-sm">
                <Edit3 size={14} /> Edit Profile
              </button>
            </div>
          )}
        </div>

        {/* Quick links */}
        <div className="card divide-y divide-gray-50">
          {[
            { href: "/bookings", icon: <Shield size={16} />, label: "My Bookings", desc: "View and manage appointments" },
          ].map((item) => (
            <a key={item.href} href={item.href} className="flex items-center gap-4 p-4 hover:bg-surface-muted transition-colors">
              <div className="w-9 h-9 rounded-xl bg-primary-pale flex items-center justify-center text-primary">{item.icon}</div>
              <div>
                <div className="font-medium text-sm text-gray-800">{item.label}</div>
                <div className="text-xs text-gray-400">{item.desc}</div>
              </div>
            </a>
          ))}
          <button
            onClick={handleLogout}
            className="w-full flex items-center gap-4 p-4 hover:bg-red-50 transition-colors text-red-600"
          >
            <div className="w-9 h-9 rounded-xl bg-red-50 flex items-center justify-center"><LogOut size={16} /></div>
            <div className="text-sm font-medium">Sign Out</div>
          </button>
        </div>
      </div>
    </div>
  );
}
