import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";
import { ApiError } from "@/api/client";
import { LoginForm } from "./login-form";

describe("LoginForm", () => {
  it("bloque un formulaire vide ou un e-mail invalide", async () => {
    const onSubmit = vi.fn();
    render(<LoginForm onSubmit={onSubmit} />);

    await userEvent.click(screen.getByRole("button", { name: /se connecter/i }));
    expect(await screen.findByText("Saisissez votre e-mail.")).toBeInTheDocument();
    expect(screen.getByText("Saisissez votre mot de passe.")).toBeInTheDocument();

    await userEvent.type(screen.getByLabelText("E-mail"), "pas-un-email");
    await userEvent.click(screen.getByRole("button", { name: /se connecter/i }));
    expect(await screen.findByText("E-mail invalide.")).toBeInTheDocument();
    expect(onSubmit).not.toHaveBeenCalled();
  });

  it("transmet les identifiants et affiche un refus du serveur", async () => {
    const onSubmit = vi.fn().mockRejectedValue(new ApiError(401, "Identifiants invalides"));
    render(<LoginForm onSubmit={onSubmit} />);

    await userEvent.type(screen.getByLabelText("E-mail"), "aj.martin@etude-a.test");
    await userEvent.type(screen.getByLabelText("Mot de passe"), "secret");
    await userEvent.click(screen.getByRole("button", { name: /se connecter/i }));

    expect(onSubmit).toHaveBeenCalledWith({ email: "aj.martin@etude-a.test", password: "secret" });
    expect(await screen.findByRole("alert")).toHaveTextContent("E-mail ou mot de passe incorrect.");
  });
});
