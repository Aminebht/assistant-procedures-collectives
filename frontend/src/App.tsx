import { Navigate, Route, Routes } from "react-router-dom";
import { Layout } from "@/components/layout";
import { RequireAuth } from "@/features/auth/require-auth";
import { ComptesRendusPage } from "@/pages/comptes-rendus-page";
import { DossierPage } from "@/pages/dossier-page";
import { HomePage } from "@/pages/home-page";
import { LoginPage } from "@/pages/login-page";

export function App() {
  return (
    <Routes>
      <Route path="/login" element={<LoginPage />} />
      <Route
        element={
          <RequireAuth>
            <Layout />
          </RequireAuth>
        }
      >
        <Route path="/home" element={<HomePage />} />
        <Route path="/projects/:id" element={<DossierPage />} />
        <Route path="/compte-rendus" element={<ComptesRendusPage />} />
      </Route>
      <Route path="*" element={<Navigate to="/home" replace />} />
    </Routes>
  );
}
