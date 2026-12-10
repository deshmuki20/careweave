import type { Metadata } from "next";
import "./globals.css";
import { AuthProvider } from "@/context/AuthContext";

export const metadata: Metadata = {
  title: "CareWeave AI — Intelligent Multi-Domain Healthcare Coordination",
  description:
    "Connected healthcare ecosystem uniting Personal Healthcare Assistance, Doctor Coordination, Emergency SOS Safety, and Public Healthcare Reporting.",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body className="min-h-screen bg-slate-50 text-slate-900 antialiased">
        <AuthProvider>{children}</AuthProvider>
      </body>
    </html>
  );
}
