import { Navigate, Route, Routes } from "react-router-dom";

import { AppShell } from "./components/layout/AppShell";
import { AnalyzePage } from "./pages/AnalyzePage";
import { ApplicationsPage } from "./pages/ApplicationsPage";
import { MasterProfilePage } from "./pages/MasterProfilePage";
import { ScamCheckPage } from "./pages/ScamCheckPage";

export function App() {
  return (
    <AppShell>
      <Routes>
        <Route path="/" element={<Navigate to="/analyze" replace />} />
        <Route path="/analyze" element={<AnalyzePage />} />
        <Route path="/scam-check" element={<ScamCheckPage />} />
        <Route path="/profile" element={<MasterProfilePage />} />
        <Route path="/applications" element={<ApplicationsPage />} />
        <Route path="*" element={<Navigate to="/analyze" replace />} />
      </Routes>
    </AppShell>
  );
}

export default App;
