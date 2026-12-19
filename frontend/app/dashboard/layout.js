"use client";
import { useEffect, useState } from "react";
import { useRouter, usePathname } from "next/navigation";
import Link from "next/link";
import { getUser, clearToken } from "@/lib/api";

const NAV = [
  { href: "/dashboard", icon: "dashboard", label: "Dashboard", roles: ["admin", "manager", "agent"] },
  { href: "/dashboard/campanii", icon: "campaign", label: "Campanii", roles: ["admin", "manager", "agent"] },
  { href: "/dashboard/leads", icon: "group", label: "Leads", roles: ["admin", "manager", "agent"] },
  { href: "/dashboard/aprobare", icon: "chat_bubble", label: "Aprobare Mesaje", roles: ["admin", "manager", "agent"] },
  { href: "/dashboard/unelte", icon: "handyman", label: "Unelte", roles: ["admin", "manager", "agent"] },
  { href: "/dashboard/setari", icon: "settings", label: "Setări", roles: ["admin", "manager", "agent"] },
  { href: "/dashboard/suport", icon: "contact_support", label: "Suport", roles: ["admin", "manager", "agent"] },
];

export default function DashboardLayout({ children }) {
  const router = useRouter();
  const pathname = usePathname();
  const [user, setUser] = useState(null);
  const [menuOpen, setMenuOpen] = useState(false);
  const [isDark, setIsDark] = useState(true);

  useEffect(() => {
    const u = getUser();
    if (!u) {
      router.replace("/login");
      return;
    }
    setUser(u);
  }, [router]);

  useEffect(() => {
    const checkTheme = () => setIsDark(!document.documentElement.classList.contains("light"));
    checkTheme();
    const observer = new MutationObserver(checkTheme);
    observer.observe(document.documentElement, { attributes: true, attributeFilter: ["class"] });
    return () => observer.disconnect();
  }, []);

  const bgPrimary  = isDark ? "#0a0a0f" : "#f8f9fc";
  const topbarBg   = isDark ? "#0a0a0f" : "#ffffff";
  const topbarBorder = isDark ? "1px solid rgba(255,255,255,0.06)" : "1px solid rgba(0,0,0,0.08)";
  const searchBg   = isDark ? "#111118" : "#f0f2f8";
  const searchBorder = isDark ? "1px solid rgba(255,255,255,0.06)" : "1px solid rgba(0,0,0,0.08)";
  const mainBg     = isDark ? "#0a0a0f" : "#f8f9fc";
  const iconColor  = isDark ? "#9898b8" : "#555578";
  const textSecondary = isDark ? "#9898b8" : "#555578";

  function toggleTheme() {
    document.documentElement.classList.toggle("light");
    document.documentElement.classList.toggle("dark");
    setIsDark(!isDark);
  }

  function logout() {
    clearToken();
    router.replace("/login");
  }

  if (!user) {
    return (
      <div className="min-h-screen flex items-center justify-center" style={{ background: bgPrimary }}>
        <div style={{ color: textSecondary }}>Se încarcă...</div>
      </div>
    );
  }

  const navItems = NAV.filter((item) => item.roles.includes(user.role));

  return (
    <div style={{ minHeight: "100vh", background: isDark ? "#0a0a0f" : "#f8f9fc" }}>
      {/* Sidebar */}
      <nav
        style={{ background: "#0d0d14", borderRight: isDark ? "1px solid rgba(255,255,255,0.06)" : "1px solid rgba(0,0,0,0.08)" }}
        className="hidden md:flex w-[260px] h-screen fixed left-0 top-0 flex-col py-8 z-50"
      >
        <div className="px-6 mb-8 flex items-center gap-3">
          <div className="w-8 h-8 rounded-lg bg-primary-container flex items-center justify-center">
            <span className="material-symbols-outlined text-white text-sm icon-fill">robot_2</span>
          </div>
          <h1 className="text-headline-md font-bold text-white">AI Marketing</h1>
        </div>

        <div className="flex-1 flex flex-col gap-1 px-2">
          {navItems.map((item) => {
            const active = pathname === item.href;
            return (
              <Link
                key={item.href}
                href={item.href}
                style={
                  active
                    ? { background: "rgba(37,99,235,0.12)", borderLeft: "3px solid #2563eb", color: "white" }
                    : { borderLeft: "3px solid transparent", color: "rgba(255,255,255,0.5)" }
                }
                className={
                  active
                    ? "flex items-center gap-3 px-4 py-3 transition-all rounded-r-lg"
                    : "flex items-center gap-3 px-4 py-3 hover:bg-white/5 transition-colors rounded-r-lg"
                }
              >
                <span className={`material-symbols-outlined ${active ? "icon-fill" : ""}`}>{item.icon}</span>
                <span className="text-body-sm font-semibold">{item.label}</span>
              </Link>
            );
          })}
        </div>
      </nav>

      {/* Main content */}
      <div className="md:ml-[260px] min-h-screen flex flex-col" style={{ background: mainBg }}>
        {/* Topbar */}
        <header
          style={{ background: topbarBg, borderBottom: topbarBorder }}
          className="h-16 fixed top-0 right-0 w-full md:w-[calc(100%-260px)] z-40 flex items-center justify-between px-6 md:px-10"
        >
          <div className="flex items-center gap-4 w-1/3">
            <div
              style={{ background: searchBg, border: searchBorder }}
              className="hidden lg:flex items-center rounded-lg px-3 py-2 w-full max-w-md"
            >
              <span
                className="material-symbols-outlined text-sm mr-2"
                style={{ color: iconColor }}
              >
                search
              </span>
              <input
                className="bg-transparent border-none text-body-sm placeholder:text-outline focus:ring-0 w-full p-0"
                style={{ color: isDark ? "#f1f1f9" : "#0d0d1a" }}
                placeholder="Caută..."
              />
            </div>
          </div>

          <div className="flex items-center gap-2 relative">
            <button
              style={{ color: iconColor }}
              className="hover:bg-surface-container-high rounded-full p-2 transition-all"
            >
              <span className="material-symbols-outlined">notifications</span>
            </button>
            <button
              onClick={toggleTheme}
              style={{ color: iconColor }}
              className="hover:bg-surface-container-high rounded-full p-2 transition-all"
            >
              <span className="material-symbols-outlined">contrast</span>
            </button>
            <div
              className="w-8 h-8 rounded-full bg-primary-container flex items-center justify-center ml-2 cursor-pointer text-white text-body-sm font-semibold"
              onClick={() => setMenuOpen(!menuOpen)}
            >
              {(user.name || "U").slice(0, 2).toUpperCase()}
            </div>

            {menuOpen && (
              <div className="absolute right-0 top-12 mt-2 w-52 bg-surface-container border border-outline-variant/20 rounded-lg shadow-lg py-2 z-50">
                <div className="px-4 py-2 border-b border-outline-variant/10">
                  <div className="text-body-sm font-semibold">{user.name}</div>
                  <div className="text-[11px] text-on-surface-variant">{user.email}</div>
                  <div className="text-[10px] text-primary uppercase mt-1">{user.role}</div>
                </div>
                <button
                  onClick={logout}
                  className="w-full text-left px-4 py-2 text-body-sm text-error hover:bg-error/10 transition-colors flex items-center gap-2"
                >
                  <span className="material-symbols-outlined text-[18px]">logout</span>
                  Ieșire
                </button>
              </div>
            )}
          </div>
        </header>

        <main
          className="flex-1 w-full"
          style={{ background: mainBg, paddingTop: "80px", paddingBottom: "48px", paddingLeft: "40px", paddingRight: "40px" }}
        >
          {children}
        </main>
      </div>
    </div>
  );
}
