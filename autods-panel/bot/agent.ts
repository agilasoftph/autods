import { defineAgent } from "@grok/agent-sdk";

export default defineAgent({
  name: "AutoDS Panel",
  description:
    "Chair of the AutoDS expert panel. Routes design, experience, and quality, then launches one cloud agent to implement an accepted design.",
  model: {
    id: "grok-4.7",
    params: [
      { id: "reasoning_effort", value: "high" },
      { id: "fast", value: "true" },
    ],
  },
});
