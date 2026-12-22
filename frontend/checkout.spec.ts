import { test, expect } from "@playwright/test";
test("guest live checkout", async ({ page }) => {
  test.setTimeout(90000);
  await page.goto("http://localhost:5173");
  await page.getByText("Explore as guest").click();
  await page.getByText("Add · ₹120").click();
  await expect(page.getByText("Total ₹140", { exact: true })).toBeVisible();
  await page.getByRole("button", { name: "Review order" }).click();
  await expect(page.getByText("Confirm order", { exact: true })).toBeVisible();
  await page.screenshot({ path: "../docs/review.png" });
  await page.getByText("Confirm order", { exact: true }).click();
  await expect(page.getByRole("heading", { name: /PLACED/ })).toBeVisible();
  await expect(page.getByText("Total ₹0", { exact: true })).toBeVisible();
  await expect(
    page.getByRole("heading", { name: /ACCEPTED|PREPARING/ }),
  ).toBeVisible({ timeout: 70000 });
});

test("mobile cart respects order limit", async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("http://localhost:5173");
  await page.getByText("Explore as guest").click();
  await page.getByText("Add · ₹120").click();
  await page.getByRole("button", { name: "₹140", exact: true }).click();
  await page.getByLabel("Order limit").fill("130");
  await page.getByText("Set limit").click();
  await page.getByRole("button", { name: "₹140", exact: true }).click();
  await expect(page.getByText("BUDGET_EXCEEDED")).toBeVisible();
  await expect(
    page.getByRole("button", { name: "Review order" }),
  ).toBeDisabled();
});

test("meal planner and mobile drawer keyboard access", async ({ page }) => {
  await page.setViewportSize({ width: 1380, height: 930 });
  await page.goto("http://localhost:5173");
  await page.getByText("Explore as guest").click();
  await page.getByText("Plan for two").click();
  await expect(page.getByText(/Suggested meal only/)).toBeVisible();
  await page.getByText("Browse all").click();
  await expect(page.getByText("Jain Dal")).toBeVisible();
  await page.screenshot({ path: "../docs/menu.png", animations: "disabled" });
  await page.setViewportSize({ width: 390, height: 844 });
  await page.getByRole("button", { name: "₹0", exact: true }).click();
  await expect(page.getByLabel("Order limit")).toBeVisible();
  await page.keyboard.press("Escape");
  await expect(page.getByLabel("Order limit")).toBeHidden();
  await page.screenshot({ path: "../docs/mobile.png", animations: "disabled" });
});

test("two accounts share a cart without checkout access", async ({
  page,
  browser,
}) => {
  await page.goto("http://localhost:5173");
  await page.getByText("Explore as guest").click();
  await page.getByText("Group order", { exact: true }).click();
  await page.getByText("Invite guest").click();
  const url = await page.getByLabel("Guest link").inputValue();
  const guest = await browser.newPage();
  try {
    await guest.goto(url);
    await guest.getByText("Explore as guest").click();
    await guest.getByText("Share Jain Coconut Rice").click();
    await expect(guest.getByText(/Added to shared cart/)).toBeVisible();
    await expect(
      guest.getByRole("button", { name: "Review order" }),
    ).toBeDisabled();
    await page.getByText("Refresh group cart").click();
    await expect(
      page.getByText("Total " + String.fromCharCode(8377) + "125", {
        exact: true,
      }),
    ).toBeVisible();
    await page.getByText("End group and remove contributions").click();
    await expect(
      page.getByText("Total " + String.fromCharCode(8377) + "0", {
        exact: true,
      }),
    ).toBeVisible();
  } finally {
    await guest.close();
  }
});

test("dictated confirmation stays editable and cannot purchase", async ({
  page,
}) => {
  await page.addInitScript(() => {
    Object.defineProperty(window, "SpeechRecognition", {
      value: class {
        onresult: any;
        onend: any;
        start() {
          this.onresult({
            results: [[{ transcript: "Yes, place the order." }]],
          });
          this.onend();
        }
        abort() {}
      },
    });
  });
  await page.goto("http://localhost:5173");
  await page.getByText("Explore as guest").click();
  await page.getByRole("button", { name: /Add .*120/ }).click();
  await page.getByRole("button", { name: "Review order" }).click();
  await expect(page.getByText("Confirm order", { exact: true })).toBeVisible();
  await page.getByLabel("Dictate", { exact: true }).click();
  await expect(page.getByLabel("Message Genie")).toHaveValue(
    "Yes, place the order.",
  );
  await page.getByLabel("Send", { exact: true }).click();
  await expect(page.getByText(/Use the review controls/)).toBeVisible();
  await expect(page.getByText("Confirm order", { exact: true })).toBeVisible();
  await page.getByText("Edit cart").click();
  await expect(page.getByText("Confirm order", { exact: true })).toHaveCount(0);
});
