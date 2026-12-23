import { test, expect } from "@playwright/test";
for (const [device, width, height] of [
  ["desktop", 1440, 960],
  ["tablet", 820, 1180],
  ["mobile", 375, 812],
] as const) {
  test(device + " viewport, media and real cart", async ({ page }) => {
    const errors: string[] = [];
    page.on("pageerror", (e) => errors.push(e.message));
    page.on("console", (m) => {
      if (m.type() === "error") errors.push(m.text());
    });
    await page.setViewportSize({ width, height });
    await page.goto("http://localhost:5173");
    async function layout() {
      expect(
        await page.evaluate(() =>
          Array.from(
            document.querySelectorAll(
              "html,body,main,.content,aside.open,section,.composer",
            ),
          ).every((el) => el.scrollWidth <= el.clientWidth + 1),
        ),
      ).toBe(true);
      expect(
        await page.evaluate(() =>
          [...document.images].every((i) => i.complete && i.naturalWidth > 0),
        ),
      ).toBe(true);
    }
    await layout();
    await page.getByText("Explore as guest").click();
    await expect(page.getByText("Chilli Paneer Dosa")).toBeVisible();
    await layout();
    await page.screenshot({
      path: "../docs/final-" + device + ".png",
      animations: "disabled",
    });
    await page.getByRole("button", { name: /Add .*120/ }).click();
    if (width < 961) await page.getByRole("button", { name: /^₹140$/ }).click();
    await expect(page.getByText("Total ₹140", { exact: true })).toBeVisible();
    await layout();
    await page.getByRole("button", { name: "Review order" }).click();
    await expect(
      page.getByText("Confirm order", { exact: true }),
    ).toBeVisible();
    await layout();
    expect(errors).toEqual([]);
  });
}
test("microphone rejection and keyboard fallback", async ({ page }) => {
  await page.addInitScript(() => {
    Object.defineProperty(window, "SpeechRecognition", {
      value: class {
        onerror: any;
        start() {
          this.onerror({ error: "not-allowed" });
        }
        abort() {}
      },
    });
  });
  await page.goto("http://localhost:5173");
  await page.getByText("Explore as guest").click();
  await page.getByLabel("Dictate", { exact: true }).click();
  await expect(page.getByRole("alert")).toContainText("permission denied");
  await page.getByLabel("Message Genie").fill("Search for rice");
  await expect(page.getByLabel("Message Genie")).toHaveValue("Search for rice");
});
test("no microphone support and synthesis playback controls", async ({
  page,
}) => {
  await page.addInitScript(() => {
    for (const key of ["SpeechRecognition", "webkitSpeechRecognition"])
      Object.defineProperty(window, key, { value: undefined });
    Object.defineProperty(window, "speechSynthesis", {
      value: {
        speak: (v: any) => (document.title = v.text),
        cancel: () => (document.title = "Stopped"),
      },
    });
  });
  await page.goto("http://localhost:5173");
  await page.getByText("Explore as guest").click();
  await expect(page.getByLabel("Dictate", { exact: true })).toHaveCount(0);
  await page.getByLabel("Message Genie").fill("yes");
  await page.getByLabel("Send", { exact: true }).click();
  await page.getByLabel("Read response").click();
  await expect(page).toHaveTitle(/Review your cart/);
  await page.getByLabel("Stop playback").click();
  await expect(page).toHaveTitle("Stopped");
});
