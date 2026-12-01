import Link from "next/link";
import { Activity, BedDouble, Bot, CalendarCheck, CreditCard, FlaskConical, Pill, ShieldCheck, Stethoscope } from "lucide-react";

const MODULES = [
  { icon: ShieldCheck, title: "Admin & Audit", desc: "Role-based access, departments, wards, audit logs, and CSV/PDF exports." },
  { icon: Stethoscope, title: "Doctor & Clinical", desc: "Schedules, consultations, prescriptions, and lab test ordering." },
  { icon: CalendarCheck, title: "Patient Portal", desc: "Self-registration, slot booking with conflict prevention, and PDF invoices." },
  { icon: BedDouble, title: "Nurse & Wards", desc: "Live bed occupancy, admissions, discharges, and patient vitals." },
  { icon: FlaskConical, title: "Laboratory", desc: "Test catalog, sample tracking, and abnormal result flagging." },
  { icon: Pill, title: "Pharmacy", desc: "Batch/expiry inventory, auto stock deduction, and low-stock alerts." },
  { icon: CreditCard, title: "Billing & Insurance", desc: "Invoices, multi-mode payments, insurance claims, and refunds." },
  { icon: Bot, title: "AI Analytics", desc: "De-identified operational insights and trend summaries with human review." },
];

export default function HomePage() {
  return (
    <div className="min-h-screen bg-slate-50 text-slate-900">
      <header className="border-b border-slate-200 bg-white">
        <div className="mx-auto flex max-w-6xl items-center justify-between px-6 py-4">
          <div className="flex items-center gap-2.5">
            <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-blue-600 text-white">
              <Activity className="h-5 w-5" />
            </div>
            <span className="text-lg font-bold tracking-tight">CarePoint HMS</span>
          </div>
          <div className="flex items-center gap-3">
            <Link href="/register" className="rounded-lg border border-slate-300 px-4 py-2 text-sm font-medium text-slate-700 hover:bg-slate-100">
              Register
            </Link>
            <Link href="/login" className="rounded-lg bg-blue-600 px-4 py-2 text-sm font-medium text-white hover:bg-blue-700">
              Sign In
            </Link>
          </div>
        </div>
      </header>

      <main className="mx-auto max-w-6xl px-6 py-16">
        <div className="rounded-3xl bg-gradient-to-br from-blue-600 to-indigo-700 p-10 text-white shadow-xl">
          <span className="inline-block rounded-full bg-white/15 px-3 py-1 text-xs font-semibold uppercase tracking-wider">
            Next.js + TypeScript + Flask API
          </span>
          <h1 className="mt-4 max-w-3xl text-4xl font-bold tracking-tight sm:text-5xl">
            CarePoint AI-Powered Hospital Management System
          </h1>
          <p className="mt-4 max-w-2xl text-base text-blue-100 sm:text-lg">
            Unified digital hospital platform for clinical workflows, inpatient wards, lab diagnostics,
            pharmacy inventory, billing, and de-identified AI administrative analytics.
          </p>
          <div className="mt-8 flex flex-wrap gap-3">
            <Link href="/login" className="rounded-xl bg-white px-6 py-3 text-sm font-semibold text-blue-700 shadow hover:bg-blue-50">
              Open Portal
            </Link>
            <Link href="/register" className="rounded-xl border border-white/30 px-6 py-3 text-sm font-semibold text-white hover:bg-white/10">
              Patient Registration
            </Link>
          </div>
        </div>

        <section className="mt-14">
          <h2 className="text-2xl font-bold tracking-tight">9 Integrated Hospital Modules</h2>
          <p className="mt-1 text-sm text-slate-600">
            AI features are strictly for administrative support and operate on de-identified data.
          </p>
          <div className="mt-6 grid gap-5 sm:grid-cols-2 lg:grid-cols-4">
            {MODULES.map((m) => (
              <div key={m.title} className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm transition hover:shadow-md">
                <m.icon className="h-6 w-6 text-blue-600" />
                <h3 className="mt-3 font-semibold text-slate-900">{m.title}</h3>
                <p className="mt-1.5 text-sm text-slate-600">{m.desc}</p>
              </div>
            ))}
          </div>
        </section>
      </main>
    </div>
  );
}
