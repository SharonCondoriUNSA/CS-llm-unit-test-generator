import { expect, test } from "@playwright/test";
import { join } from "node:path";

test("demostración emparejada, evidencia y exportaciones", async ({ page }) => {
  const errors: string[] = [];
  page.on("pageerror", (e) => errors.push(e.message));
  await page.goto("/");
  await expect(
    page.getByRole("heading", { name: "Panel general" }),
  ).toBeVisible();
  await page.getByRole("button", { name: "Nuevo experimento" }).last().click();
  await page.getByLabel("Modelo de generación").selectOption("real");
  await expect(
    page.getByRole("button", { name: "Iniciar experimento" }),
  ).toBeDisabled();
  await page.getByLabel("Modelo de generación").selectOption("demo");
  await page.getByRole("button", { name: "Iniciar experimento" }).click();
  await expect(page.getByText("Experimento finalizado.")).toBeVisible();
  await page.getByLabel("Estrategia y repetición").selectOption("1");
  await page.getByRole("button", { name: "Diferencias", exact: true }).click();
  await expect(page.locator("pre").first()).toContainText("+def test_limites");
  await page.getByRole("button", { name: "Resultados", exact: true }).click();
  await expect(page.getByText("test_paridad", { exact: true })).toBeVisible();
  await page.getByRole("button", { name: "Comparación", exact: true }).click();
  await expect(
    page.getByRole("heading", { name: "Evolución por versión" }),
  ).toBeVisible();
  await page
    .getByRole("button", { name: "Exportaciones", exact: true })
    .click();
  const downloading = page.waitForEvent("download");
  await page.getByRole("link", { name: /Registro reproducible/ }).click();
  expect((await downloading).suggestedFilename()).toMatch(/\.json$/);
  await page
    .getByRole("button", { name: "Panel general", exact: true })
    .click();
  await page.getByRole("button", { name: "Demostración", exact: true }).click();
  await expect(page.getByText("piloto", { exact: true })).toBeVisible();
  if (process.env.TESTLAB_SCREENSHOT_DIR)
    await page.screenshot({
      path: join(process.env.TESTLAB_SCREENSHOT_DIR, "panel-demo.png"),
      fullPage: true,
      animations: "disabled",
    });
  await page.setViewportSize({ width: 390, height: 844 });
  await page.getByRole("button", { name: "Abrir menú" }).click();
  await page.getByRole("button", { name: "Historial", exact: true }).click();
  await expect(
    page.getByRole("heading", { name: "Experimentos guardados" }),
  ).toBeVisible();
  expect(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= window.innerWidth,
    ),
  ).toBe(true);
  expect(errors).toEqual([]);
});
