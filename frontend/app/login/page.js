"use client";
import { useState } from "react";
import { useRouter } from "next/navigation";
import { api, setToken } from "@/lib/api";

export default function LoginPage() {
  const router = useRouter();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  async function handleLogin(e) {
    e.preventDefault();
    setError("");
    setLoading(true);
    try {
      const res = await api.login(email, password);
      setToken(res.access_token);
      localStorage.setItem("user", JSON.stringify(res.user));
      router.push("/dashboard");
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="min-h-screen flex items-center justify-center bg-background px-4">
      <div className="w-full max-w-md">
        <div className="bg-surface-container border border-white/5 rounded-2xl p-8">
          {/* Logo */}
          <div className="flex flex-col items-center mb-8">
            <div className="w-12 h-12 rounded-xl bg-primary-container flex items-center justify-center mb-4">
              <span className="material-symbols-outlined text-white text-2xl icon-fill">robot_2</span>
            </div>
            <h1 className="text-headline-md font-semibold">AI Marketing</h1>
            <p className="text-body-sm text-on-surface-variant mt-1 text-center">
              Acces la dashboard-ul tău de marketing imobiliar
            </p>
          </div>

          {error && (
            <div className="mb-4 px-4 py-3 rounded-lg bg-error/10 border border-error/30 text-error text-body-sm">
              {error}
            </div>
          )}

          <form onSubmit={handleLogin} className="space-y-5">
            <div>
              <label className="block text-label-md text-on-surface-variant uppercase tracking-wider mb-2">
                Email
              </label>
              <div className="flex items-center bg-surface border border-outline-variant/20 rounded-lg px-3 py-2.5 focus-within:border-primary-container transition-colors">
                <span className="material-symbols-outlined text-on-surface-variant text-[18px] mr-2">mail</span>
                <input
                  type="email"
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  placeholder="nume@company.com"
                  className="bg-transparent border-none text-body-sm text-on-surface placeholder:text-outline focus:ring-0 w-full p-0"
                  required
                />
              </div>
            </div>

            <div>
              <label className="block text-label-md text-on-surface-variant uppercase tracking-wider mb-2">
                Parolă
              </label>
              <div className="flex items-center bg-surface border border-outline-variant/20 rounded-lg px-3 py-2.5 focus-within:border-primary-container transition-colors">
                <span className="material-symbols-outlined text-on-surface-variant text-[18px] mr-2">lock</span>
                <input
                  type="password"
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder="••••••••"
                  className="bg-transparent border-none text-body-sm text-on-surface placeholder:text-outline focus:ring-0 w-full p-0"
                  required
                />
              </div>
            </div>

            <button
              type="submit"
              disabled={loading}
              className="w-full bg-primary-container text-white py-3 rounded-lg text-body-sm font-semibold hover:bg-primary-container/90 transition-colors flex items-center justify-center gap-2 disabled:opacity-60"
            >
              {loading ? "Se conectează..." : "Conectare"}
              {!loading && <span className="material-symbols-outlined text-[18px]">arrow_forward</span>}
            </button>
          </form>

          <div className="mt-6 text-center text-label-md text-outline uppercase tracking-wider">
            <span className="material-symbols-outlined text-[14px] align-middle mr-1">lock</span>
            Acces securizat
          </div>
        </div>
      </div>
    </div>
  );
}
