// Simple localStorage-backed auth store — no backend required
import { create } from "zustand";
import { persist } from "zustand/middleware";

interface SimpleAuthState {
  isLoggedIn: boolean;
  userName: string;
  userEmail: string;
  login: (name: string, email: string) => void;
  logout: () => void;
}

export const useSimpleAuth = create<SimpleAuthState>()(
  persist(
    (set) => ({
      isLoggedIn: false,
      userName: "",
      userEmail: "",
      login:  (name, email) => set({ isLoggedIn: true, userName: name, userEmail: email }),
      logout: ()            => set({ isLoggedIn: false, userName: "", userEmail: "" }),
    }),
    { name: "bekind-auth-v1" }
  )
);
