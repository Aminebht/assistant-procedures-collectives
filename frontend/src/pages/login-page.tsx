import { Navigate, useNavigate } from "react-router-dom";
import { Card } from "@/components/ui/card";
import { useAuth } from "@/features/auth/auth-context";
import { LoginForm } from "@/features/auth/login-form";

export function LoginPage() {
  const { user, login } = useAuth();
  const navigate = useNavigate();
  if (user) return <Navigate to="/home" replace />;

  return (
    <div className="flex min-h-screen items-center justify-center p-4">
      <Card className="w-full max-w-sm p-6">
        <h1 className="mb-1 text-xl font-semibold">Connexion</h1>
        <p className="mb-6 text-sm text-muted-foreground">Connectez-vous à votre espace.</p>
        <LoginForm
          onSubmit={async ({ email, password }) => {
            await login(email, password);
            navigate("/home", { replace: true });
          }}
        />
      </Card>
    </div>
  );
}
