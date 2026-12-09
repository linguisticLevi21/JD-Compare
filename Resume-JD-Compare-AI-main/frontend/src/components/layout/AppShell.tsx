import type { ReactNode } from "react";

import { Footer } from "./Footer";
import { Navbar } from "./Navbar";

interface AppShellProps {
  children: ReactNode;
}

export function AppShell({ children }: AppShellProps) {
  return (
    <div className="min-h-screen flex flex-col bg-navy-950">
      <Navbar />
      <main className="flex-1 mx-auto w-full max-w-6xl px-4 pb-12 md:px-6">
        {children}
      </main>
      <Footer />
    </div>
  );
}
