import { test, expect } from "@playwright/test";

test("archive loads without the old fatal error message", async ({ page }) => {
  const pageErrors = [];
  page.on("pageerror", (error) => pageErrors.push(error.message));

  await page.goto("/media/", { waitUntil: "domcontentloaded" });
  await expect(page.locator(".wordmark")).toHaveText("Daniel Neves");
  await expect(page.locator('#year-track [data-year="2026"]')).toBeVisible();
  await expect(page.locator("#archive-list .media-row").first()).toBeVisible();
  await expect(page.locator("#empty-state")).toBeHidden();
  await expect(page.locator("body")).not.toContainText("Não foi possível carregar o arquivo");
  await expect(page.locator("body")).not.toContainText("Atualize a página e tente novamente");
  expect(pageErrors).toEqual([]);
});

test("books render before films in the same month", async ({ page }) => {
  await page.goto("/media/");
  await expect(page.locator("#archive-list .month-section").first()).toBeVisible();

  const categoryHeadings = page.locator("#archive-list .month-section").first().locator(".month-category > .category-heading > span:first-child");
  const labels = await categoryHeadings.allTextContents();
  const booksIndex = labels.indexOf("Livros");
  const moviesIndex = labels.indexOf("Filmes");

  expect(booksIndex).toBeGreaterThanOrEqual(0);
  expect(moviesIndex).toBeGreaterThanOrEqual(0);
  expect(booksIndex).toBeLessThan(moviesIndex);
});

test("year navigation reaches old Letterboxd history and returns to 2026", async ({ page }) => {
  await page.goto("/media/");
  await page.locator('#year-track [data-year="2019"]').click();
  await expect(page.locator('#year-track [data-year="2019"]')).toHaveAttribute("aria-current", "true");
  await expect(page.locator("#archive-list .month-section").first()).toBeVisible();
  expect(await page.locator("#archive-list .media-row").count()).toBeGreaterThan(0);

  await page.locator('#year-track [data-year="2026"]').click();
  await expect(page.locator('#year-track [data-year="2026"]')).toHaveAttribute("aria-current", "true");
  await expect(page.locator("#archive-list")).toContainText("Crime no Copan");
});

test("game platform is revealed through an accessible subtle info marker", async ({ page }) => {
  await page.goto("/media/");
  const marker = page.locator("#hero-games .platform-info").first();
  await expect(marker).toBeVisible();
  await marker.hover();
  await expect(marker.locator('[role="tooltip"]')).toBeVisible();
  await marker.focus();
  await expect(marker.locator('[role="tooltip"]')).toBeVisible();
});

test("archive rows animate from grayscale to color on hover", async ({ page }) => {
  await page.emulateMedia({ reducedMotion: "no-preference" });
  await page.goto("/media/");
  const row = page.locator("#archive-list .media-row").first();
  await expect(row).toBeVisible();
  await expect.poll(() => row.evaluate((element) => getComputedStyle(element).getPropertyValue("filter"))).toContain("grayscale(1)");
  await row.hover();
  await expect.poll(() => row.evaluate((element) => getComputedStyle(element).getPropertyValue("filter"))).toContain("grayscale(0)");
});
 
test("mobile layout does not overflow horizontally", async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/media/");
  await expect(page.locator("#archive-list .media-row").first()).toBeVisible();
  const dimensions = await page.evaluate(() => ({
    viewport: document.documentElement.clientWidth,
    content: document.documentElement.scrollWidth
  }));
  expect(dimensions.content).toBeLessThanOrEqual(dimensions.viewport + 1);
});

test("desktop layout follows the Figma 1440px composition", async ({ page }) => {
  await page.setViewportSize({ width: 1440, height: 900 });
  await page.goto("/media/");
  const layout = await page.evaluate(() => {
    const rect = (selector) => {
      const element = document.querySelector(selector);
      const box = element.getBoundingClientRect();
      const style = getComputedStyle(element);
      return {
        x: Math.round(box.x),
        y: Math.round(box.y),
        width: Math.round(box.width),
        height: Math.round(box.height),
        paddingLeft: style.paddingLeft,
        display: style.display
      };
    };
    return {
      header: rect(".topbar"),
      intro: rect(".intro"),
      title: rect(".intro h1"),
      hero: rect(".hero-now"),
      yearTrack: rect(".year-track"),
      archive: rect(".archive-list"),
      row: rect("#archive-list .month-category .media-row")
    };
  });
  expect(layout.header.x).toBe(0);
  expect(layout.header.paddingLeft).toBe("32px");
  expect(layout.intro.display).toBe("grid");
  expect(layout.intro.x).toBe(0);
  expect(layout.title.x).toBe(32);
  expect(layout.hero.x).toBeGreaterThan(layout.title.x + 700);
  expect(layout.yearTrack.paddingLeft).toBe("41px");
  expect(layout.archive.x).toBe(28);
  expect(layout.archive.width).toBe(1384);
  expect(layout.row.width).toBe(1040);
  await expect(page.locator("#archive-list .media-row:not(.music-row) .media-date-side").first()).toBeVisible();
});
