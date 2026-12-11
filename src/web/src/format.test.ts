import { describe, expect, it } from "vitest";
import { formatMs } from "./format";
import { t } from "./i18n";

describe("formatMs", () => {
  it("formats minutes and seconds", () => expect(formatMs(75_300)).toBe("01:15"));
  it("adds hours when needed", () => expect(formatMs(3_725_000)).toBe("1:02:05"));
  it("handles zero", () => expect(formatMs(0)).toBe("00:00"));
});

describe("i18n", () => {
  it("has every key in kk, ru and en", () => {
    for (const key of Object.keys(t.ru) as (keyof typeof t.ru)[]) {
      expect(t.kk[key], key).toBeTruthy();
      expect(t.en[key], key).toBeTruthy();
    }
  });
});
