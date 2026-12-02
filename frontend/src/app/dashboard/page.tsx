"use client";

import { useCallback, useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { Activity, Bot, Calendar, LayoutDashboard, LogOut, Shield, Stethoscope } from "lucide-react";
import { apiFetch, ApiUser } from "@/lib/api";

interface AdminOverview {
  patients: number;
  doctors: number;
  appointments: number;
  occupied_beds: number;
  total_beds: number;
  revenue_collected: number;
  departments: { id: number; name: string; description: string | null }[];
}

interface AppointmentRow {
  id: number;
  patient_name: string;
  doctor_name: string;
  date: string;
  time: string;
  token: number | null;
  status: string;
}

interface DoctorOption {
  id: number;
  full_name: string;
  specialization: string;
}

interface PatientOption {
  id: number;
  full_name: string;
  patient_code: string;
}

interface Snapshot {
  patients: PatientOption[];
  lab_tests: { id: number; name: string }[];
  beds: { id: number; bed_number: string; ward: string; status: string }[];
  admissions: { id: number; patient: string; bed: string; status: string }[];
  lab_orders: { id: number; patient: string; test: string; status: string; result: string | null }[];
  invoices: { id: number; invoice_number: string; patient: string; total: number; paid: number; status: string }[];
  medicines: { id: number; name: string; batch: string; expiry: string; stock_qty: number; reorder_level: number }[];
  prescriptions: { id: number; patient: string; status: string }[];
}

export default function DashboardPage() {
  const router = useRouter();
  const [user, setUser] = useState<ApiUser | null>(null);
  const [tab, setTab] = useState<"overview" | "appointments" | "operations" | "ai">("overview");
  const [adminData, setAdminData] = useState<AdminOverview | null>(null);
  const [appointments, setAppointments] = useState<AppointmentRow[]>([]);
  const [doctors, setDoctors] = useState<DoctorOption[]>([]);
  const [snapshot, setSnapshot] = useState<Snapshot | null>(null);
  const [notice, setNotice] = useState("");
  const [loading, setLoading] = useState(true);

  // Interactive form states
  const [deptName, setDeptName] = useState("");
  const [apptDocId, setApptDocId] = useState("");
  const [apptDate, setApptDate] = useState("");
  const [apptTime, setApptTime] = useState("10:00");
  const [apptReason, setApptReason] = useState("");
  const [vitalPatientId, setVitalPatientId] = useState("");
  const [vitalBp, setVitalBp] = useState("120/80");
  const [vitalSpo2, setVitalSpo2] = useState("98");
  const [invPatientId, setInvPatientId] = useState("");
  const [invAmount, setInvAmount] = useState("500");
  const [question, setQuestion] = useState("");
  const [aiAnswer, setAiAnswer] = useState("");

  const refreshData = useCallback(async (role: string) => {
    const [apptRes, snapRes] = await Promise.all([
      apiFetch<{ appointments: AppointmentRow[]; doctors: DoctorOption[] }>("/api/appointments"),
      apiFetch<Snapshot>("/api/operations/snapshot"),
    ]);
    setAppointments(apptRes.appointments);
    setDoctors(apptRes.doctors);
    if (apptRes.doctors.length && !apptDocId) setApptDocId(String(apptRes.doctors[0].id));
    setSnapshot(snapRes);
    if (snapRes.patients.length) {
      if (!vitalPatientId) setVitalPatientId(String(snapRes.patients[0].id));
      if (!invPatientId) setInvPatientId(String(snapRes.patients[0].id));
    }
    if (role === "admin") {
      setAdminData(await apiFetch<AdminOverview>("/api/admin/overview"));
    }
  }, [apptDocId, invPatientId, vitalPatientId]);

  useEffect(() => {
    async function init() {
      try {
        const auth = await apiFetch<{ authenticated: boolean; user: ApiUser | null }>("/api/auth/me");
        if (!auth.authenticated || !auth.user) {
          router.push("/login");
          return;
        }
        setUser(auth.user);
        await refreshData(auth.user.role);
      } catch {
        router.push("/login");
      } finally {
        setLoading(false);
      }
    }
    init();
  }, [refreshData, router]);

  async function runAction(fn: () => Promise<void>, successMsg: string) {
    setNotice("");
    try {
      await fn();
      setNotice(successMsg);
      if (user) await refreshData(user.role);
    } catch (err) {
      setNotice(err instanceof Error ? err.message : "Action failed");
    }
  }

  if (loading || !user) {
    return <div className="flex min-h-screen items-center justify-center bg-slate-50 text-slate-600">Loading CarePoint workspace...</div>;
  }

  return (
    <div className="flex min-h-screen bg-slate-50 text-slate-900">
      <aside className="flex w-64 flex-col justify-between border-r border-slate-200 bg-white p-5">
        <div>
          <div className="flex items-center gap-2 text-blue-600">
            <Activity className="h-6 w-6" />
            <span className="text-lg font-bold text-slate-900">CarePoint</span>
          </div>
          <div className="mt-4 rounded-xl bg-slate-100 px-3 py-2">
            <div className="text-sm font-semibold">{user.full_name}</div>
            <div className="text-xs font-semibold uppercase tracking-wider text-blue-600">{user.role}</div>
          </div>
          <nav className="mt-6 space-y-1">
            {(["overview", "appointments", "operations"] as const).map((t) => (
              <button
                key={t}
                onClick={() => setTab(t)}
                className={`flex w-full items-center gap-2.5 rounded-lg px-3 py-2 text-sm font-medium capitalize ${
                  tab === t ? "bg-blue-50 text-blue-700" : "text-slate-700 hover:bg-slate-100"
                }`}
              >
                {t === "overview" && <LayoutDashboard className="h-4 w-4" />}
                {t === "appointments" && <Calendar className="h-4 w-4" />}
                {t === "operations" && <Stethoscope className="h-4 w-4" />}
                {t}
              </button>
            ))}
            {user.role === "admin" && (
              <button
                onClick={() => setTab("ai")}
                className={`flex w-full items-center gap-2.5 rounded-lg px-3 py-2 text-sm font-medium ${
                  tab === "ai" ? "bg-blue-50 text-blue-700" : "text-slate-700 hover:bg-slate-100"
                }`}
              >
                <Bot className="h-4 w-4" /> AI Assistant
              </button>
            )}
          </nav>
        </div>

        <button
          onClick={async () => {
            await apiFetch("/api/auth/logout", { method: "POST" });
            router.push("/login");
          }}
          className="flex items-center gap-2 rounded-lg border border-slate-200 px-3 py-2 text-sm font-medium text-slate-700 hover:bg-slate-100"
        >
          <LogOut className="h-4 w-4" /> Logout
        </button>
      </aside>

      <main className="flex-1 p-8">
        {notice && (
          <div className="mb-4 rounded-xl border border-blue-200 bg-blue-50 px-4 py-2.5 text-sm text-blue-800">
            {notice}
          </div>
        )}

        {tab === "overview" && (
          <div>
            <h1 className="text-2xl font-bold">Hospital Overview</h1>
            {adminData ? (
              <>
                <div className="mt-6 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
                  <div className="rounded-2xl border border-slate-200 bg-white p-5"><div className="text-xs text-slate-500">Patients</div><div className="mt-1 text-3xl font-bold">{adminData.patients}</div></div>
                  <div className="rounded-2xl border border-slate-200 bg-white p-5"><div className="text-xs text-slate-500">Appointments</div><div className="mt-1 text-3xl font-bold">{adminData.appointments}</div></div>
                  <div className="rounded-2xl border border-slate-200 bg-white p-5"><div className="text-xs text-slate-500">Beds Occupied</div><div className="mt-1 text-3xl font-bold">{adminData.occupied_beds}/{adminData.total_beds}</div></div>
                  <div className="rounded-2xl border border-slate-200 bg-white p-5"><div className="text-xs text-slate-500">Collected Revenue</div><div className="mt-1 text-3xl font-bold">${adminData.revenue_collected}</div></div>
                </div>
                <form
                  onSubmit={(e) => {
                    e.preventDefault();
                    runAction(async () => {
                      await apiFetch("/api/admin/departments", { method: "POST", body: JSON.stringify({ name: deptName }) });
                      setDeptName("");
                    }, "Department added.");
                  }}
                  className="mt-6 flex gap-2 rounded-2xl border border-slate-200 bg-white p-4"
                >
                  <input value={deptName} onChange={(e) => setDeptName(e.target.value)} placeholder="New department name..." className="flex-1 rounded-lg border border-slate-300 px-3 py-2 text-sm" required />
                  <button className="rounded-lg bg-blue-600 px-4 py-2 text-sm font-semibold text-white hover:bg-blue-700">Add Department</button>
                </form>
              </>
            ) : (
              <div className="mt-6 rounded-2xl border border-slate-200 bg-white p-6">
                <div className="flex items-center gap-2 font-semibold text-blue-600"><Shield className="h-5 w-5" /> Role Workspace Active</div>
                <p className="mt-2 text-sm text-slate-600">Switch to Appointments or Operations to manage your daily workflows.</p>
              </div>
            )}
          </div>
        )}

        {tab === "appointments" && (
          <div>
            <h1 className="text-2xl font-bold">Appointments</h1>
            <form
              onSubmit={(e) => {
                e.preventDefault();
                runAction(async () => {
                  await apiFetch("/api/appointments", {
                    method: "POST",
                    body: JSON.stringify({
                      doctor_id: Number(apptDocId),
                      patient_id: snapshot?.patients[0]?.id,
                      appointment_date: apptDate,
                      appointment_time: apptTime,
                      reason: apptReason,
                    }),
                  });
                  setApptReason("");
                }, "Appointment scheduled.");
              }}
              className="mt-4 grid gap-2 rounded-2xl border border-slate-200 bg-white p-4 sm:grid-cols-5"
            >
              <select value={apptDocId} onChange={(e) => setApptDocId(e.target.value)} className="rounded-lg border border-slate-300 px-3 py-2 text-sm">
                {doctors.map((d) => <option key={d.id} value={d.id}>{d.full_name}</option>)}
              </select>
              <input type="date" required value={apptDate} onChange={(e) => setApptDate(e.target.value)} className="rounded-lg border border-slate-300 px-3 py-2 text-sm" />
              <input type="time" required value={apptTime} onChange={(e) => setApptTime(e.target.value)} className="rounded-lg border border-slate-300 px-3 py-2 text-sm" />
              <input value={apptReason} onChange={(e) => setApptReason(e.target.value)} placeholder="Reason" className="rounded-lg border border-slate-300 px-3 py-2 text-sm" />
              <button className="rounded-lg bg-blue-600 px-4 py-2 text-sm font-semibold text-white hover:bg-blue-700">Book Slot</button>
            </form>

            <div className="mt-6 overflow-hidden rounded-2xl border border-slate-200 bg-white">
              <table className="w-full text-left text-sm">
                <thead className="bg-slate-50 text-slate-600">
                  <tr><th className="p-3">Token</th><th className="p-3">Patient</th><th className="p-3">Doctor</th><th className="p-3">Date</th><th className="p-3">Status</th><th className="p-3">Action</th></tr>
                </thead>
                <tbody>
                  {appointments.map((a) => (
                    <tr key={a.id} className="border-t border-slate-100">
                      <td className="p-3 font-medium">#{a.token ?? "-"}</td>
                      <td className="p-3">{a.patient_name}</td>
                      <td className="p-3">{a.doctor_name}</td>
                      <td className="p-3">{a.date} {a.time}</td>
                      <td className="p-3"><span className="rounded-full bg-blue-50 px-2.5 py-0.5 text-xs font-medium text-blue-700">{a.status}</span></td>
                      <td className="p-3">
                        {a.status !== "cancelled" && (
                          <button
                            onClick={() => runAction(() => apiFetch(`/api/appointments/${a.id}/cancel`, { method: "POST" }).then(() => undefined), "Appointment cancelled.")}
                            className="text-xs font-semibold text-rose-600 hover:underline"
                          >
                            Cancel
                          </button>
                        )}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        )}

        {tab === "operations" && snapshot && (
          <div className="space-y-6">
            <h1 className="text-2xl font-bold">Live Operations</h1>
            <div className="grid gap-6 lg:grid-cols-2">
              <div className="rounded-2xl border border-slate-200 bg-white p-5">
                <h2 className="font-semibold">Ward Beds &amp; Vitals</h2>
                <div className="mt-3 flex flex-wrap gap-2">
                  {snapshot.beds.map((b) => (
                    <span key={b.id} className={`rounded-lg px-3 py-1 text-xs font-semibold ${b.status === "available" ? "bg-emerald-50 text-emerald-700" : "bg-rose-50 text-rose-700"}`}>
                      {b.ward} · {b.bed_number} ({b.status})
                    </span>
                  ))}
                </div>
                {(user.role === "nurse" || user.role === "doctor") && (
                  <form
                    onSubmit={(e) => {
                      e.preventDefault();
                      runAction(() => apiFetch("/api/nurse/vitals", {
                        method: "POST",
                        body: JSON.stringify({ patient_id: Number(vitalPatientId), blood_pressure: vitalBp, spo2: Number(vitalSpo2) }),
                      }).then(() => undefined), "Vitals recorded.");
                    }}
                    className="mt-4 flex gap-2"
                  >
                    <select value={vitalPatientId} onChange={(e) => setVitalPatientId(e.target.value)} className="rounded-lg border border-slate-300 px-2 py-1.5 text-xs">
                      {snapshot.patients.map((p) => <option key={p.id} value={p.id}>{p.full_name}</option>)}
                    </select>
                    <input value={vitalBp} onChange={(e) => setVitalBp(e.target.value)} className="w-24 rounded-lg border border-slate-300 px-2 py-1.5 text-xs" />
                    <input value={vitalSpo2} onChange={(e) => setVitalSpo2(e.target.value)} className="w-16 rounded-lg border border-slate-300 px-2 py-1.5 text-xs" />
                    <button className="rounded-lg bg-blue-600 px-3 py-1.5 text-xs font-semibold text-white">Save Vitals</button>
                  </form>
                )}
              </div>

              <div className="rounded-2xl border border-slate-200 bg-white p-5">
                <h2 className="font-semibold">Pharmacy &amp; Billing</h2>
                <div className="mt-3 space-y-2 text-sm">
                  {snapshot.medicines.map((m) => (
                    <div key={m.id} className="flex justify-between border-b border-slate-100 pb-1">
                      <span>{m.name} ({m.batch})</span>
                      <span className={m.stock_qty <= m.reorder_level ? "font-semibold text-amber-600" : "text-slate-600"}>Qty: {m.stock_qty}</span>
                    </div>
                  ))}
                </div>
                {(user.role === "billing" || user.role === "admin") && (
                  <form
                    onSubmit={(e) => {
                      e.preventDefault();
                      runAction(() => apiFetch("/api/billing/invoices", {
                        method: "POST",
                        body: JSON.stringify({ patient_id: Number(invPatientId), unit_price: Number(invAmount), description: "Hospital Service" }),
                      }).then(() => undefined), "Invoice created.");
                    }}
                    className="mt-4 flex gap-2"
                  >
                    <select value={invPatientId} onChange={(e) => setInvPatientId(e.target.value)} className="rounded-lg border border-slate-300 px-2 py-1.5 text-xs">
                      {snapshot.patients.map((p) => <option key={p.id} value={p.id}>{p.full_name}</option>)}
                    </select>
                    <input value={invAmount} onChange={(e) => setInvAmount(e.target.value)} type="number" className="w-24 rounded-lg border border-slate-300 px-2 py-1.5 text-xs" />
                    <button className="rounded-lg bg-blue-600 px-3 py-1.5 text-xs font-semibold text-white">Create Invoice</button>
                  </form>
                )}
              </div>
            </div>
          </div>
        )}

        {tab === "ai" && user.role === "admin" && (
          <div>
            <h1 className="text-2xl font-bold">Hospital AI Assistant</h1>
            <p className="mt-1 rounded-lg border border-amber-200 bg-amber-50 px-3 py-2 text-sm text-amber-700">
              Ask about patient counts, appointments, bed occupancy, medicine stock, or billing. Leave personal details out of your question.
            </p>
            <form
              onSubmit={async (e) => {
                e.preventDefault();
                if (!question.trim()) return;
                const res = await apiFetch<{ answer: string }>("/api/ai/assistant", {
                  method: "POST",
                  body: JSON.stringify({ question }),
                });
                setAiAnswer(res.answer);
              }}
              className="mt-4 flex gap-2"
            >
              <input value={question} onChange={(e) => setQuestion(e.target.value)} placeholder="Ask about bed occupancy, revenue, or low stock..." className="flex-1 rounded-lg border border-slate-300 bg-white px-4 py-2 text-sm" />
              <button className="rounded-lg bg-blue-600 px-5 py-2 text-sm font-semibold text-white hover:bg-blue-700">Ask AI</button>
            </form>
            {aiAnswer && <pre className="mt-4 whitespace-pre-wrap rounded-2xl border border-slate-200 bg-white p-5 text-sm">{aiAnswer}</pre>}
          </div>
        )}
      </main>
    </div>
  );
}
