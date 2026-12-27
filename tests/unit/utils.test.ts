import { describe, expect, it } from "vitest";
import { errorMessage, stripControlChars } from "../../src/utils.js";

describe("errorMessage", () => {
  it("extracts message from Error instance", () => {
    expect(errorMessage(new Error("something broke"))).toBe("something broke");
  });

  it("converts string to string", () => {
    expect(errorMessage("plain string error")).toBe("plain string error");
  });
});

describe("stripControlChars", () => {
  it("strips the C0 range", () => {
    expect(stripControlChars("Quarterly\u001B]0;pwned\u0007 review")).toBe(
      "Quarterly ]0;pwned  review",
    );
  });

  it("strips DEL and the C1 range as well as C0", () => {
    // \u009B is the 8-bit CSI: a terminal in 8-bit mode treats it exactly as ESC[. Tests that use
    // only \u001B leave this half of the character class deletable with the suite still green.
    expect(stripControlChars("a\u007Fb\u009Bc\u009Fd")).toBe("a b c d");
  });

  it("leaves ordinary text alone", () => {
    expect(stripControlChars("Q2 Pricing — 東京")).toBe("Q2 Pricing — 東京");
  });
});
