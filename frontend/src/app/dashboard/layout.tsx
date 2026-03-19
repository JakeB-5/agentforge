"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import Sidebar from "@/components/Sidebar";
import { auth, workspaces } from "@/lib/api";

export default function DashboardLayout({ children }: { children: React.ReactNode }) {
  const router = useRouter();
  const [ready, setReady] = useState(false);

  useEffect(() => {
    async function init() {
      try {
        await auth.me();
        // Ensure we have a workspace ID stored
        const stored = localStorage.getItem("workspace_id");
        if (!stored) {
          const ws = await workspaces.list();
          if (ws.length > 0) {
            localStorage.setItem("workspace_id", ws[0].id);
          }
        }
        setReady(true);
      } catch {
        localStorage.removeItem("token");
        router.push("/login");
      }
    }
    init();
  }, [router]);

  if (!ready) {
    return (
      <div className="flex min-h-screen items-center justify-center">
        <div className="animate-pulse text-gray-500">Loading...</div>
      </div>
    );
  }

  return (
    <div className="flex min-h-screen">
      <Sidebar />
      <main className="flex-1 overflow-auto bg-gray-50 p-8">{children}</main>
    </div>
  );
}
