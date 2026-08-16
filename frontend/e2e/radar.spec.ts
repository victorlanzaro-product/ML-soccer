import { expect, test, type Page, type Route } from "@playwright/test";
import { expectNoSeriousA11yViolations } from "./a11y";

const API_ORIGIN = "http://localhost:8000";
const PLAYER_SEASON_ID = "ps-synthetic-1";
type ProvenanceScenario = "absent" | "divergent";

const rankingItem = {
  player_season_id: PLAYER_SEASON_ID,
  player: {
    player_id: "player-synthetic-1",
    display_name: "Camisa 9 Sintético",
  },
  team: { team_id: "team-synthetic-1", name: "Clube Fixture" },
  league: {
    competition_id: "league-synthetic",
    name: "Liga Fixture",
    country_code: "BR",
  },
  season: { season_id: "season-synthetic", label: "2025" },
  age: 23,
  minutes: 1_800,
  role_profile: "box_finisher",
  opportunity_score: 81.2,
  performance_score: 78,
  sample_confidence: 0.86,
  feature_profile_id: "CORE_v1",
  score_config_version: "score-v0.1",
  accessibility: {
    type: "accessibility_proxy",
    label: "Faixa sintética",
    value: "medium",
    confidence: 0.4,
  },
  top_factors: [
    {
      code: "finishing",
      direction: "positive",
      contribution: 12.4,
      message: "Finalização acima da referência",
    },
  ],
  data_kind: "synthetic",
  quality_flags: [],
};

const rankingItemTwo = {
  ...rankingItem,
  player_season_id: "ps-synthetic-2",
  player: {
    player_id: "player-synthetic-2",
    display_name: "Camisa 9 Reserva",
  },
  team: { team_id: "team-synthetic-2", name: "Clube Alternativo" },
  age: 25,
  minutes: 1_350,
  opportunity_score: 74.5,
  performance_score: 73,
  sample_confidence: 0.78,
};

const rankingResponse = {
  data: [rankingItem, rankingItemTwo],
  meta: {
    data_kind: "synthetic",
    ranking_version: "ranking-v1",
    pagination: { page: 1, page_size: 25, total: 2 },
    limitations: ["Fixture sintética para validação do frontend"],
  },
};

const comparisonResponse = {
  data: [
    {
      player_season_id: rankingItem.player_season_id,
      player: rankingItem.player,
      team: rankingItem.team,
      league: rankingItem.league,
      season: rankingItem.season,
      ranking: {
        opportunity_score: rankingItem.opportunity_score,
        performance_score: rankingItem.performance_score,
        sample_confidence: rankingItem.sample_confidence,
      },
      metrics: [
        {
          metric_name: "non_penalty_goals",
          raw_value: 0.55,
          per90_value: 0.55,
          adjusted_value: 0.55,
          percentile: 91,
          unit: "per90",
          coverage_status: "available",
          reference_group_id: "league-synthetic-CF",
        },
      ],
      data_kind: "synthetic",
    },
    {
      player_season_id: rankingItemTwo.player_season_id,
      player: rankingItemTwo.player,
      team: rankingItemTwo.team,
      league: rankingItemTwo.league,
      season: rankingItemTwo.season,
      ranking: {
        opportunity_score: rankingItemTwo.opportunity_score,
        performance_score: rankingItemTwo.performance_score,
        sample_confidence: rankingItemTwo.sample_confidence,
      },
      metrics: [
        {
          metric_name: "non_penalty_goals",
          raw_value: null,
          per90_value: null,
          adjusted_value: null,
          percentile: null,
          unit: "per90",
          coverage_status: "missing_source",
          reference_group_id: "league-synthetic-CF",
        },
      ],
      data_kind: "synthetic",
    },
  ],
  meta: {
    data_kind: "synthetic",
    comparison: {
      scores_comparable: true,
      warnings: ["Uma métrica não possui fonte para o segundo jogador"],
    },
  },
};

const profileResponse = {
  data: {
    player_season_id: PLAYER_SEASON_ID,
    player: rankingItem.player,
    team: rankingItem.team,
    league: rankingItem.league,
    season: rankingItem.season,
    age: 23,
    age_at_season_end: 23,
    minutes: 1_800,
    appearances: 25,
    starts: 20,
    role_profile: "box_finisher",
    position_code: "CF",
    ranking: {
      performance_score: 78,
      opportunity_score: 81.2,
      sample_confidence: 0.86,
      feature_profile_id: "CORE_v1",
      score_config_version: "score-v0.1",
      ranking_version: "ranking-v1",
      dimension_scores: {
        finishing: 85,
        box_presence: 80,
        creation: null,
        physical_play: 70,
        off_ball: 65,
      },
      dimension_weights: {
        finishing: 0.35,
        box_presence: 0.25,
        creation: 0.15,
        physical_play: 0.15,
        off_ball: 0.1,
      },
      opportunity_components: {
        performance: 78,
        age_potential: 75,
        consistency: 70,
        confidence: 86,
      },
      explanation_factors: rankingItem.top_factors,
      accessibility: rankingItem.accessibility,
    },
    metrics: [
      {
        metric_name: "non_penalty_goals",
        raw_value: 0.55,
        per90_value: 0.55,
        adjusted_value: 0.55,
        percentile: 91,
        unit: "per90",
        coverage_status: "available",
        reference_group_id: "league-synthetic-CF",
      },
    ],
    limitations: ["Fixture sintética para validação do frontend"],
    data_kind: "synthetic",
    quality_flags: [],
  },
  meta: {
    data_kind: "synthetic",
    ranking_version: "ranking-v1",
    limitations: [],
  },
};

async function fulfillJson(route: Route, payload: unknown) {
  await route.fulfill({
    status: 200,
    contentType: "application/json",
    body: JSON.stringify(payload),
  });
}

async function mockApi(page: Page, provenanceScenario?: ProvenanceScenario) {
  await page.route(`${API_ORIGIN}/api/v1/**`, async (route) => {
    const url = new URL(route.request().url());

    if (url.pathname === "/api/v1/filters") {
      return fulfillJson(route, {
        data: {
          leagues: [
            { id: "league-synthetic", name: "Liga Fixture", country_code: "BR" },
          ],
          seasons: [
            {
              id: "season-synthetic",
              label: "2025",
              league_id: "league-synthetic",
              is_complete: true,
            },
          ],
          age_range: { min: 17, max: 40 },
          minutes_range: { min: 0, max: 3_000, default_min: 900 },
          role_profiles: ["box_finisher"],
        },
        meta: { data_kind: "synthetic" },
      });
    }

    if (url.pathname === "/api/v1/metadata") {
      return fulfillJson(route, {
        data: {
          data_kind:
            provenanceScenario === "absent"
              ? undefined
              : provenanceScenario === "divergent"
                ? "real"
                : "synthetic",
          dataset_version: "fixture-v1",
        },
        meta: {
          data_kind:
            provenanceScenario === "absent"
              ? undefined
              : provenanceScenario === "divergent"
                ? "real"
                : "synthetic",
        },
      });
    }

    if (url.pathname === "/api/v1/rankings/strikers") {
      return fulfillJson(route, {
        data:
          provenanceScenario === "absent"
            ? rankingResponse.data.map((item) => ({ ...item, data_kind: undefined }))
            : rankingResponse.data,
        meta: {
          ...rankingResponse.meta,
          data_kind: provenanceScenario === "absent" ? undefined : "synthetic",
        },
      });
    }

    if (url.pathname === "/api/v1/comparisons") {
      return fulfillJson(route, comparisonResponse);
    }

    if (url.pathname === `/api/v1/player-seasons/${PLAYER_SEASON_ID}`) {
      return fulfillJson(route, profileResponse);
    }

    return route.fulfill({
      status: 404,
      contentType: "application/json",
      body: JSON.stringify({ error: { message: "Fixture não definida" } }),
    });
  });
}

test.describe("evidência do frontend — Gate 2", () => {
  test("renderiza ranking sintético com landmarks e nomes acessíveis", async ({ page }) => {
    await mockApi(page);
    await page.goto("/");

    await expect(page).toHaveTitle(/Radar do 9/);
    await expect(page.getByRole("banner")).toBeVisible();
    await expect(page.getByRole("navigation", { name: "Navegação principal" })).toBeVisible();
    await expect(page.getByRole("main")).toBeVisible();
    await expect(page.getByRole("heading", { name: "Oportunidades encontradas" })).toBeVisible();
    await expect(page.getByRole("form", { name: "Filtros do ranking" })).toBeVisible();
    await expect(page.getByRole("table", { name: "Ranking de centroavantes elegíveis ordenado conforme os filtros" })).toBeVisible();
    await expect(page.getByRole("link", { name: "Camisa 9 Sintético" })).toBeVisible();
    await expect(page.getByRole("checkbox", { name: "Selecionar Camisa 9 Sintético para comparação" })).toBeVisible();

    await expectNoSeriousA11yViolations(page);
  });

  test("preserva o banner sintético na jornada ranking → perfil", async ({ page }) => {
    await mockApi(page);
    await page.goto("/");

    const banner = page.getByLabel("Aviso sobre os dados");
    await expect(banner).toContainText("dados 100% sintéticos");
    await expect(banner).toContainText("Não use estes resultados para avaliar atletas reais");

    await Promise.all([
      page.waitForURL(/\/players\/ps-synthetic-1$/, { timeout: 30_000 }),
      page.getByRole("link", { name: "Camisa 9 Sintético" }).click(),
    ]);
    await expect(page.getByRole("heading", { name: "Camisa 9 Sintético", exact: true })).toBeVisible();
    await expect(page.getByRole("link", { name: "← Voltar ao ranking" })).toBeVisible();
    await expect(page.getByRole("heading", { name: "Cinco dimensões" })).toBeVisible();
    await expect(page.getByRole("heading", { name: "Métricas e percentis" })).toBeVisible();
    await expect(page.locator(".score-bar.unavailable")).toBeVisible();

    const profileBanner = page.getByRole("complementary", { name: "Aviso sobre os dados" });
    await expect(profileBanner).toContainText("dados 100% sintéticos");
    await expect(profileBanner).toContainText("Não use estes resultados para avaliar atletas reais");

    await expectNoSeriousA11yViolations(page);
  });

  test("preserva o perfil acessível em viewport móvel", async ({ page }) => {
    await page.setViewportSize({ width: 360, height: 800 });
    await mockApi(page);
    await page.goto(`/players/${PLAYER_SEASON_ID}`);

    await expect(page.getByRole("heading", { name: "Camisa 9 Sintético", exact: true })).toBeVisible();
    const metricsTable = page.locator(".table-wrap[aria-label='Tabela de métricas do jogador']");
    await metricsTable.focus();
    await expect(metricsTable).toBeFocused();
    await expectNoSeriousA11yViolations(page);
  });

  test("aplica filtros e compara dois jogadores com teclado em viewport móvel", async ({ page }) => {
    await page.setViewportSize({ width: 360, height: 800 });
    await mockApi(page);
    await page.goto("/");

    const league = page.getByLabel("Liga");
    await league.focus();
    await league.selectOption("league-synthetic");
    await expect(league).toHaveValue("league-synthetic");

    const minutes = page.getByLabel("Minutos mínimos");
    await minutes.focus();
    await page.keyboard.press("ControlOrMeta+A");
    await page.keyboard.type("0");
    await page.getByRole("button", { name: "Aplicar filtros" }).focus();
    await page.keyboard.press("Enter");

    await expect(page).toHaveURL(/league_id=league-synthetic/);
    await expect(page).toHaveURL(/min_minutes=0/);
    await expect(page.getByRole("link", { name: "Camisa 9 Sintético" })).toBeVisible();
    await expect(page.getByRole("link", { name: "Camisa 9 Reserva" })).toBeVisible();
    await expectNoSeriousA11yViolations(page);

    const first = page.getByRole("checkbox", { name: "Selecionar Camisa 9 Sintético para comparação" });
    const second = page.getByRole("checkbox", { name: "Selecionar Camisa 9 Reserva para comparação" });
    await first.focus();
    await page.keyboard.press("Space");
    await second.focus();
    await page.keyboard.press("Space");
    await expect(page.getByRole("status")).toContainText("2/4 selecionados");

    const compareLink = page.getByRole("link", { name: "Comparar jogadores" });
    await compareLink.focus();
    await page.keyboard.press("Enter");

    await expect(page).toHaveURL(/\/compare\?ids=ps-synthetic-1%2Cps-synthetic-2/);
    await expect(page.getByRole("heading", { name: "Comparação de centroavantes" })).toBeVisible();
    await expect(page.getByRole("heading", { name: "Valores ajustados e percentis" })).toBeVisible();
    await expect(page.locator(".comparison-table").getByText("Percentil indisponível").first()).toBeVisible();
    await expectNoSeriousA11yViolations(page);
  });

  test("compara com axe sem bloqueios em desktop", async ({ page }) => {
    await mockApi(page);
    await page.goto(`/compare?ids=${PLAYER_SEASON_ID},ps-synthetic-2`);

    await expect(page.getByRole("heading", { name: "Comparação de centroavantes" })).toBeVisible();
    await expect(page.getByRole("complementary", { name: "Aviso sobre os dados" })).toContainText("dados 100% sintéticos");
    await expectNoSeriousA11yViolations(page);
  });

  test("não trata proveniência ausente como sintética válida", async ({ page }) => {
    await mockApi(page, "absent");
    await page.goto("/");

    const banner = page.getByLabel("Aviso sobre os dados");
    await expect(banner).toContainText("Proveniência não confirmada");
    await expect(banner).not.toContainText("dados 100% sintéticos");
    await expect(page.locator(".tag.synthetic")).toHaveCount(0);
    await expectNoSeriousA11yViolations(page);
  });

  test("não trata proveniência divergente como sintética válida", async ({ page }) => {
    await mockApi(page, "divergent");
    await page.goto("/");

    const banner = page.getByLabel("Aviso sobre os dados");
    await expect(banner).toContainText("Proveniência não confirmada");
    await expect(banner).not.toContainText("dados 100% sintéticos");
    await expect(page.locator(".tag.synthetic")).toHaveCount(0);
    await expectNoSeriousA11yViolations(page);
  });
});
