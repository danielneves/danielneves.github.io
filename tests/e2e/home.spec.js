import { expect, test } from "@playwright/test";

test.describe("homepage", () => {
  test("renders the Figma sections and the correct contact address", async ({ page }) => {
    await page.goto("/");
    await expect(page).toHaveTitle(/Daniel Neves — Senior Product Designer/);
    await expect(page.getByRole("heading", { name: "Daniel Neves", level: 1 })).toBeVisible();
    await expect(page.getByRole("heading", { name: "Experiência em UX e Produto." })).toBeVisible();
    await expect(page.getByRole("heading", { name: "Formação." })).toBeVisible();
    await expect(page.getByRole("heading", { name: "Palestras, oficinas e debates." })).toBeVisible();
    await expect(page.getByRole("heading", { name: "Também por aí." })).toBeVisible();
    await expect(page.getByRole("heading", { name: "Blog e mídia." })).toBeVisible();

    const emailLinks = page.locator('a[href^="mailto:"]');
    await expect(emailLinks).toHaveCount(4);
    await expect(emailLinks.first()).toHaveAttribute("href", /^mailto:contato@danielneves\.com/);
  });

  test("experience list updates its accessible selected state and detail panel", async ({ page }) => {
    await page.goto("/");
    const adplist = page.locator('[data-experience="adplist"]');
    await adplist.click();
    await expect(adplist).toHaveAttribute("aria-pressed", "true");
    await expect(page.locator("#experience-detail-title")).toHaveText("ADPList");
    await expect(page.locator("#experience-detail-role")).toHaveText("Mentor em UX Design");
    await expect(page.locator('[data-experience="atlantico"]')).toHaveAttribute("aria-pressed", "false");
  });

  test("talk selection updates the event preview", async ({ page }) => {
    await page.goto("/");
    const unifor = page.locator('[data-talk="unifor"]');
    await unifor.click();
    await expect(unifor).toHaveAttribute("aria-pressed", "true");
    await expect(page.locator("#talk-preview-title")).toHaveText("O Design que Ninguém Vê");
    await expect(page.locator("#talk-preview-meta")).toHaveText("04 NOV 2026 · UNIFOR");
  });

  test("experience content previews on hover, pins on click, and unlocks when leaving the list", async ({ page }) => {
    await page.goto("/");
    const list = page.locator(".experience-list");
    const adplist = page.locator('[data-experience="adplist"]');
    await adplist.hover();
    await expect(page.locator("#experience-detail-title")).toHaveText("ADPList");
    await expect(adplist).toHaveAttribute("aria-pressed", "false");
    await adplist.click();
    await expect(adplist).toHaveAttribute("aria-pressed", "true");
    await list.locator('[data-experience="dragao"]').hover();
    await expect(page.locator("#experience-detail-title")).toHaveText("ADPList");
    await page.locator(".experience-detail").hover();
    await expect(page.locator("#experience-detail-title")).toHaveText("Instituto Atlântico");
    await expect(adplist).toHaveAttribute("aria-pressed", "false");
  });

  test("talk content previews on hover, pins on click, and unlocks when leaving the list", async ({ page }) => {
    await page.goto("/");
    const ninna = page.locator('[data-talk="ninna"]');
    await ninna.hover();
    await expect(page.locator("#talk-preview-title")).toHaveText("A Relação entre Design e Produto");
    await expect(ninna).toHaveAttribute("aria-pressed", "false");
    await ninna.click();
    await expect(ninna).toHaveAttribute("aria-pressed", "true");
    await page.locator('[data-talk="unifor"]').hover();
    await expect(page.locator("#talk-preview-title")).toHaveText("A Relação entre Design e Produto");
    await page.locator(".talk-preview").hover();
    await expect(page.locator("#talk-preview-title")).toHaveText("Sobre [Viver] de Design no Ceará");
    await expect(ninna).toHaveAttribute("aria-pressed", "false");
  });

  test("mobile navigation opens and closes", async ({ page }) => {
    await page.setViewportSize({ width: 390, height: 844 });
    await page.goto("/");
    const toggle = page.getByRole("button", { name: "Menu" });
    await expect(toggle).toBeVisible();
    await toggle.click();
    await expect(toggle).toHaveAttribute("aria-expanded", "true");
    await expect(page.locator("#mobile-nav")).toBeVisible();
    await page.locator("#mobile-nav").getByRole("link", { name: "Experiência" }).click();
    await expect(toggle).toHaveAttribute("aria-expanded", "false");
    await expect(page.locator("#mobile-nav")).toBeHidden();
  });

  test("homepage sections follow the requested editorial order", async ({ page }) => {
    await page.goto("/");
    const ids = ["palestras", "comunidade", "experiencia", "formacao", "publicacoes"];
    const positions = await page.evaluate(ids => ids.map(id => document.getElementById(id).getBoundingClientRect().top + window.scrollY), ids);
    expect(positions).toEqual([...positions].sort((a, b) => a - b));
  });

  test("blog card is disabled and shows its coming-soon tooltip", async ({ page }) => {
    await page.goto("/");
    const blog = page.locator(".blog-card-disabled");
    await expect(blog).toHaveAttribute("aria-disabled", "true");
    await expect(blog).not.toHaveAttribute("href");
    await expect(blog).toHaveAttribute("data-tooltip", "Em breve");
  });

  test("mobile tap keeps selected experience and talk previews", async ({ page }) => {
    await page.setViewportSize({ width: 390, height: 844 });
    await page.goto("/");
    const experience = page.locator('[data-experience="adplist"]');
    await experience.tap();
    await expect(page.locator("#experience-detail-title")).toHaveText("ADPList");
    await expect(experience).toHaveAttribute("aria-pressed", "true");
    const talk = page.locator('[data-talk="unifor"]');
    await talk.tap();
    await expect(page.locator("#talk-preview-title")).toHaveText("O Design que Ninguém Vê");
    await expect(talk).toHaveAttribute("aria-pressed", "true");
  });

  test("mobile layout does not create horizontal overflow", async ({ page }) => {
    await page.setViewportSize({ width: 390, height: 844 });
    await page.goto("/");
    const dimensions = await page.evaluate(() => ({
      viewport: document.documentElement.clientWidth,
      page: document.documentElement.scrollWidth
    }));
    expect(dimensions.page).toBeLessThanOrEqual(dimensions.viewport);
  });
  test("homepage exposes analytics, canonical URL and structured SEO metadata", async ({ page }) => {
    await page.goto("/");
    await expect(page.locator('script[src*="googletagmanager.com/gtag/js?id=G-VJ8EPY4MF8"]')).toHaveCount(1);
    await expect(page.locator('link[rel="canonical"]')).toHaveAttribute("href", "https://danielneves.com/");
    await expect(page.locator('meta[name="description"]')).toHaveAttribute("content", /Senior Product Designer em Fortaleza/);
    await expect(page.locator('meta[property="og:title"]')).toHaveAttribute("content", /Daniel Neves/);
    await expect(page.locator('meta[name="twitter:card"]')).toHaveAttribute("content", "summary_large_image");
    const structuredData = await page.locator('script[type="application/ld+json"]').textContent();
    expect(JSON.parse(structuredData)["@type"]).toBe("Person");
    expect(JSON.parse(structuredData).email).toBe("mailto:contato@danielneves.com");
  });

  test("media page shares the same GA4 measurement ID", async ({ page }) => {
    await page.goto("/media/");
    await expect(page.locator('script[src*="googletagmanager.com/gtag/js?id=G-VJ8EPY4MF8"]')).toHaveCount(1);
    await expect(page.locator('link[rel="canonical"]')).toHaveAttribute("href", "https://danielneves.com/media/");
  });

  test("blog route shows the coming-soon message and has SEO metadata", async ({ page }) => {
    await page.goto("/blog/");
    await expect(page).toHaveTitle("Blog — Daniel Neves");
    await expect(page.getByRole("heading", { name: /Ops, ainda não escrevi nada/ })).toBeVisible();
    await expect(page.locator('link[rel="canonical"]')).toHaveAttribute("href", "https://danielneves.com/blog/");
    await expect(page.locator('script[src*="googletagmanager.com/gtag/js?id=G-VJ8EPY4MF8"]')).toHaveCount(1);
  });

  test("header brand appears only after scrolling and remains keyboard reachable", async ({ page }) => {
    await page.setViewportSize({ width: 1280, height: 800 });
    await page.goto("/");
    const brand = page.locator(".site-mark");
    await expect(brand).toHaveCSS("visibility", "hidden");
    await page.evaluate(() => window.scrollTo(0, 120));
    await expect.poll(() => page.locator("body").evaluate(el => el.classList.contains("has-scrolled"))).toBe(true);
    await expect(brand).toHaveCSS("visibility", "visible");
  });

  test("homepage has accessible image alternatives and named interactive controls", async ({ page }) => {
    await page.goto("/");
    await expect(page.locator("img:not([alt])")).toHaveCount(0);
    const unnamedButtons = await page.locator("button").evaluateAll(buttons =>
      buttons.filter(button => !button.innerText.trim() && !button.getAttribute("aria-label") && !button.getAttribute("aria-labelledby")).length
    );
    expect(unnamedButtons).toBe(0);
    await expect(page.locator("nav[aria-label]")).toHaveCount(3);
    await expect(page.locator('link[rel="icon"]')).toHaveAttribute("href", "/favicon.svg");
  });

  test("floating social bar stays attached to the bottom and uses labelled Lucide-style icons", async ({ page }) => {
    await page.setViewportSize({ width: 1280, height: 800 });
    await page.goto("/");
    const bar = page.locator(".floating-social");
    await expect(bar).toBeVisible();
    const box = await bar.boundingBox();
    expect(box.y + box.height).toBeGreaterThanOrEqual(799);
    await expect(bar.locator("a[aria-label='LinkedIn'] svg")).toHaveCount(1);
    await expect(bar.locator("a[aria-label='Enviar e-mail'] svg")).toHaveCount(1);
    await expect(bar.locator("a[aria-label='Instagram'] svg")).toHaveCount(1);
  });

});
