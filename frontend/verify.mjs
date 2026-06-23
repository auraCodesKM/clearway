import { chromium } from "playwright"
import { mkdirSync } from "fs"

mkdirSync("shots", { recursive: true })
const errors = []
const browser = await chromium.launch()
const page = await browser.newPage({ viewport: { width: 1440, height: 1000 }, deviceScaleFactor: 2 })
page.on("console", (m) => { if (m.type() === "error") errors.push("console: " + m.text()) })
page.on("pageerror", (e) => errors.push("pageerror: " + e.message))
const wait = (ms) => page.waitForTimeout(ms)

try {
  await page.goto("http://localhost:5173/", { waitUntil: "networkidle" })
  await page.waitForSelector("h1")
  await wait(2500)
  // full page
  await page.screenshot({ path: "shots/report-full.png", fullPage: true })
  // viewport sections
  await page.screenshot({ path: "shots/r1-verdict.png" })
  for (const [i, y] of [950, 1750, 2550, 3350, 4150].entries()) {
    await page.evaluate((yy) => window.scrollTo(0, yy), y)
    await wait(700)
    await page.screenshot({ path: `shots/r${i + 2}.png` })
  }
  // zone detail interaction
  await page.evaluate(() => window.scrollTo(0, 560))
  await wait(500)
  await page.getByText("Patrol & clear", { exact: false }).first().click()
  await wait(1400)
  await page.screenshot({ path: "shots/zone-detail.png" })
  // station-team view
  await page.getByRole("button", { name: "By station team" }).click()
  await wait(900)
  await page.screenshot({ path: "shots/team-view.png" })
} catch (e) {
  errors.push("SCRIPT: " + e.message)
}
await browser.close()
console.log("\n=== ERRORS (" + errors.length + ") ===")
errors.forEach((e) => console.log(" • " + e))
console.log(errors.length === 0 ? "CLEAN ✓" : "HAS ERRORS ✗")
