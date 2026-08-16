import { expect, test } from "@playwright/test";
import { expectNoSeriousA11yViolations } from "./a11y";

const enabled = process.env.RUN_FULL_STACK_E2E === "1";

test.describe("evidência full-stack opcional", () => {
  test.skip(
    !enabled,
    "Defina RUN_FULL_STACK_E2E=1 com o backend em execução para habilitar esta evidência.",
  );

  test("consome ranking e comparação do backend ativo", async ({ page }) => {
    await page.setViewportSize({ width: 360, height: 800 });

    const rankingResponse = page.waitForResponse(
      (response) =>
        response.url().includes("/api/v1/rankings/strikers") && response.status() === 200,
    );
    await page.goto("/?min_age=0&max_age=60&min_minutes=0&sort=minutes&order=asc&page=1&page_size=25");
    const rankingPayload = await (await rankingResponse).json();

    expect(["synthetic", "real"]).toContain(rankingPayload.meta?.data_kind);
    expect(rankingPayload.data.length).toBeGreaterThanOrEqual(2);
    expect(rankingPayload.meta?.pagination?.page).toBe(1);
    expect(rankingPayload.meta?.pagination?.page_size).toBe(25);
    await expect(page).toHaveURL(/min_age=0/);
    await expect(page).toHaveURL(/max_age=60/);
    await expect(page).toHaveURL(/min_minutes=0/);
    await expect(page).toHaveURL(/sort=minutes/);
    await expect(page).toHaveURL(/order=asc/);
    await expect(page.getByRole("table", { name: "Ranking de centroavantes elegíveis ordenado conforme os filtros" })).toBeVisible();
    await expectNoSeriousA11yViolations(page);

    const nextPage = page.getByRole("button", { name: "Próxima página" });
    if (await nextPage.isEnabled()) {
      const nextRankingResponse = page.waitForResponse(
        (response) =>
          response.url().includes("/api/v1/rankings/strikers") &&
          new URL(response.url()).searchParams.get("page") === "2" &&
          response.status() === 200,
      );
      await nextPage.click();
      await nextRankingResponse;
      await expect(page).toHaveURL(/page=2/);
    }

    await page.goto("/?min_age=0&max_age=60&min_minutes=0&sort=minutes&order=asc&page=1&page_size=25");
    await expect(page.getByRole("link", { name: "Comparar jogadores" })).toHaveCount(0);

    const checkboxes = page.getByRole("checkbox");
    await checkboxes.nth(0).focus();
    await page.keyboard.press("Space");
    await checkboxes.nth(1).focus();
    await page.keyboard.press("Space");

    const compareResponse = page.waitForResponse(
      (response) => response.url().includes("/api/v1/comparisons") && response.status() === 200,
    );
    await page.getByRole("link", { name: "Comparar jogadores" }).click();
    const comparisonPayload = await (await compareResponse).json();

    expect(comparisonPayload.meta?.data_kind).toBe(rankingPayload.meta?.data_kind);
    await expect(page.getByRole("heading", { name: "Comparação de centroavantes" })).toBeVisible();
    await expectNoSeriousA11yViolations(page);
  });

  test("consome ranking real e abre o perfil correspondente", async ({ page }) => {
    await page.setViewportSize({ width: 1280, height: 900 });

    const rankingResponse = page.waitForResponse(
      (response) =>
        response.url().includes("/api/v1/rankings/strikers") && response.status() === 200,
    );
    await page.goto("/?min_minutes=0&page_size=25");
    const rankingPayload = await (await rankingResponse).json();
    const playerLink = page.locator(".player-link").first();
    const playerHref = await playerLink.getAttribute("href");
    expect(playerHref).toMatch(/^\/players\/.+/);

    const profileResponse = page.waitForResponse(
      (response) => response.url().includes("/api/v1/player-seasons/") && response.status() === 200,
    );
    await playerLink.click();
    const profilePayload = await (await profileResponse).json();
    const playerSeasonId = decodeURIComponent(playerHref!.replace("/players/", ""));

    expect(profilePayload.data.player_season_id).toBe(playerSeasonId);
    expect(profilePayload.meta?.data_kind).toBe(rankingPayload.meta?.data_kind);
    await expect(page.getByRole("heading", { name: profilePayload.data.player.display_name, exact: true })).toBeVisible();
    await expect(page.getByRole("heading", { name: "Cinco dimensões" })).toBeVisible();
    await expectNoSeriousA11yViolations(page);
  });
});
