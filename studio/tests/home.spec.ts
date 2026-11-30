import { test, expect } from "@playwright/test";

test.describe("NEXORA STUDIO — parcours critiques", () => {
  test("la page d'accueil affiche la connexion ou le workspace", async ({ page }) => {
    await page.goto("/");
    await expect(page).toHaveTitle(/NEXORA STUDIO/);
    const loginVisible = await page.getByText("Connexion à NEXORA").isVisible().catch(() => false);
    const workspaceVisible = await page.getByText("Nouveau projet").isVisible().catch(() => false);
    expect(loginVisible || workspaceVisible).toBeTruthy();
  });

  test("la page configuration affiche l'état des intégrations", async ({ page }) => {
    await page.goto("/configuration");
    await expect(page.getByRole("heading", { name: "Configuration" })).toBeVisible();
    await expect(page.getByText("Webhook NEXORA CORE")).toBeVisible();
  });

  test("le formulaire de création exige un brief", async ({ page }) => {
    await page.goto("/");
    const hasWorkspace = await page.getByText("Nouveau projet").isVisible().catch(() => false);
    test.skip(!hasWorkspace, "Utilisateur non connecté dans l'environnement de test");
    await page.getByRole("button", { name: /Lancer la conception/ }).click();
    await expect(page.getByText("Nom du projet et brief obligatoires.")).toBeVisible();
  });
});
