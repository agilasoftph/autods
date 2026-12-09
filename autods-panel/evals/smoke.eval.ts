import { defineEval } from "@grok/agent-sdk/evals";

export default defineEval({
  tags: ["smoke"],
  description:
    "A design-only Service brief runs design, then experience, then quality, records the decision, and does not launch a cloud agent.",
  async test(t) {
    await t.send(
      "Design round only. Module: Service. A service advisor needs a clearer next step on an open Repair Order. Do not implement.",
    );
    t.succeeded();
    t.eventsSatisfy("design, then experience, then quality", (events) => {
      const names: string[] = [];
      for (const event of events) {
        if (event.type === "subagent.called" && event.data.name !== undefined) {
          names.push(event.data.name);
        }
      }
      const design = names.indexOf("design");
      const experience = names.indexOf("experience");
      const quality = names.indexOf("quality");
      return design !== -1 && experience > design && quality > experience;
    });
    t.calledTool("record_decision", {
      input: { module: "Service", phase: "design" },
    });
    t.notCalledTool("cloud__launch");
    t.notCalledTool("cloud__reply");
  },
});
