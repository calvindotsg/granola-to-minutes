import { describe, expect, it } from "vitest";
import { INSIGHTS_SCHEMA } from "../../src/config.js";

describe("INSIGHTS_SCHEMA", () => {
  it("requires every field an entry cannot do without", () => {
    const { action_items, decisions, intents } = INSIGHTS_SCHEMA.properties;
    expect(INSIGHTS_SCHEMA.required).toEqual(["action_items", "decisions", "intents"]);
    expect(action_items.items.required).toEqual(["assignee", "task", "status"]);
    expect(decisions.items.required).toEqual(["text"]);
    expect(intents.items.required).toEqual(["kind", "what", "status"]);
  });

  it("restricts action_items status to open/done", () => {
    const statusEnum = INSIGHTS_SCHEMA.properties.action_items.items.properties.status.enum;
    expect(statusEnum).toEqual(["open", "done"]);
  });

  it("restricts intents kind to valid values", () => {
    const kindEnum = INSIGHTS_SCHEMA.properties.intents.items.properties.kind.enum;
    expect(kindEnum).toEqual(["action-item", "decision", "open-question", "commitment"]);
  });
});
