import { CalendarDays, ChevronDown, Home, LogOut } from "lucide-react";
import type { ReactNode } from "react";
import { NavLink, Outlet } from "react-router-dom";
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu";
import { useAuth } from "@/features/auth/auth-context";
import { cn } from "@/lib/utils";

function SidebarLink({ to, icon, children }: { to: string; icon: ReactNode; children: ReactNode }) {
  return (
    <NavLink
      to={to}
      className={({ isActive }) =>
        cn(
          "flex items-center gap-3 rounded-lg px-3 py-2 text-sm text-muted-foreground hover:bg-muted",
          isActive && "bg-secondary font-medium text-secondary-foreground hover:bg-secondary",
        )
      }
    >
      {icon}
      {children}
    </NavLink>
  );
}

export function Layout() {
  const { user, logout } = useAuth();
  if (!user) return null;

  return (
    <div className="flex min-h-screen">
      <aside className="flex w-64 shrink-0 flex-col gap-6 border-r border-border bg-sidebar p-3">
        <DropdownMenu>
          <DropdownMenuTrigger className="flex items-center gap-3 rounded-lg p-2 text-left hover:bg-muted">
            <span className="flex h-9 w-9 items-center justify-center rounded-full bg-primary font-semibold text-primary-foreground">
              {user.prenom.charAt(0)}
            </span>
            <span className="min-w-0 flex-1">
              <span className="block truncate text-sm font-medium">
                {user.prenom} {user.nom}
              </span>
              <span className="block truncate text-xs text-muted-foreground">{user.etude.nom}</span>
            </span>
            <ChevronDown className="h-4 w-4 text-muted-foreground" />
          </DropdownMenuTrigger>
          <DropdownMenuContent align="start">
            <DropdownMenuItem onSelect={logout}>
              <LogOut className="h-4 w-4" /> Se déconnecter
            </DropdownMenuItem>
          </DropdownMenuContent>
        </DropdownMenu>

        <nav className="space-y-1">
          <SidebarLink to="/home" icon={<Home className="h-4 w-4" />}>
            Accueil
          </SidebarLink>
          <p className="px-3 pb-1 pt-4 text-xs font-semibold uppercase text-muted-foreground">Production</p>
          <SidebarLink to="/compte-rendus" icon={<CalendarDays className="h-4 w-4" />}>
            Comptes Rendus
          </SidebarLink>
        </nav>

        <div className="mt-auto px-3 text-sm font-semibold text-primary">Assistant procédures collectives</div>
      </aside>
      <main className="min-w-0 flex-1 p-8">
        <Outlet />
      </main>
    </div>
  );
}
