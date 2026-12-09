import { Menu, X } from "lucide-react";
import { useState } from "react";
import { NavLink } from "react-router-dom";

const NAV_ITEMS = [
  { to: "/analyze", label: "Analyze" },
  { to: "/scam-check", label: "Scam Check" },
  { to: "/profile", label: "Master Profile" },
  { to: "/applications", label: "Applications" },
];

export function Navbar() {
  const [mobileOpen, setMobileOpen] = useState(false);

  return (
    <header className="border-b border-navy-800 bg-navy-950/95">
      <div className="mx-auto flex max-w-6xl items-center justify-between px-4 py-4 md:px-6">
        <NavLink
          to="/analyze"
          className="flex items-center gap-2.5 text-white no-underline"
        >
          <span className="inline-flex h-8 w-8 items-center justify-center rounded-xl bg-lime text-navy-950 font-mono text-sm font-extrabold">
            PO
          </span>
          <span className="font-mono text-lg font-extrabold tracking-tight text-white">
            PrepOps
          </span>
        </NavLink>

        <nav className="hidden md:flex items-center gap-2" aria-label="Primary">
          {NAV_ITEMS.map((item) => (
            <NavLink
              key={item.to}
              to={item.to}
              className={({ isActive }) =>
                `px-3.5 py-2 rounded-xl font-mono text-sm font-semibold transition-colors ${
                  isActive
                    ? "bg-lime text-lime-ink"
                    : "text-slate-200 hover:bg-navy-800 hover:text-white"
                }`
              }
            >
              {item.label}
            </NavLink>
          ))}
        </nav>

        <button
          type="button"
          className="md:hidden rounded-xl border border-navy-800 p-2 text-slate-200 hover:bg-navy-800 cursor-pointer"
          onClick={() => setMobileOpen((prev) => !prev)}
          aria-label="Toggle navigation menu"
        >
          {mobileOpen ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
        </button>
      </div>

      {mobileOpen && (
        <nav
          className="md:hidden border-t border-navy-800 px-4 py-3 space-y-1.5"
          aria-label="Mobile"
        >
          {NAV_ITEMS.map((item) => (
            <NavLink
              key={item.to}
              to={item.to}
              onClick={() => setMobileOpen(false)}
              className={({ isActive }) =>
                `block px-3.5 py-2 rounded-xl font-mono text-sm font-semibold ${
                  isActive
                    ? "bg-lime text-lime-ink"
                    : "text-slate-200 hover:bg-navy-800"
                }`
              }
            >
              {item.label}
            </NavLink>
          ))}
        </nav>
      )}
    </header>
  );
}
