import test from "node:test";
import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import vm from "node:vm";

const html = await readFile(new URL("../public/index.html", import.meta.url), "utf8");

test("Cloud Studio workspace exposes all primary Floot-style work areas", () => {
  for (const label of ["نمای کلی", "پیش‌نمایش برنامه", "فایل‌ها و کد", "عامل‌های هوشمند SILO", "تحلیل و استراتژی", "پرتفوی آزمایشی", "محیط‌های اجرا", "پایگاه داده و گزارش‌ها", "استقرارها", "گزارش اجرا و CI", "تنظیمات پروژه"]) {
    assert.ok(html.includes(label), "Missing workspace section: " + label);
  }
});

test("workspace includes mobile More navigation and real repository links", () => {
  assert.match(html, /data-page="more"/);
  assert.match(html, /github\.com\/farzinozgurturk-cmd\/Al-ver-/);
  assert.match(html, /notebooks\/kaggle_silo_worker\.ipynb/);
  assert.match(html, /notebooks\/colab_silo_research\.ipynb/);
});

test("all inline scripts parse without syntax errors", () => {
  const scripts = [...html.matchAll(/<script>([\s\S]*?)<\/script>/g)];
  assert.ok(scripts.length > 0);
  for (let i = 0; i < scripts.length; i++) { try { new vm.Script(scripts[i][1], { filename: "cloud-studio-inline-" + i + ".js" }); } catch (error) { throw new Error("Inline script " + i + " failed to parse: " + error.stack); } }
});

test("workspace keeps real trading and credential entry disabled", () => {
  assert.match(html, /LIVE DISABLED/);
  assert.match(html, /بدون سفارش واقعی/);
  assert.doesNotMatch(html, /type=["']password["']/);
});
