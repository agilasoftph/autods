import { defineAgent } from "@grok/agent-sdk";

export default defineAgent({
  description:
    "AutoDS quality review: test gaps on a design, or defects in a cloud-agent result, against the existing CI bar. Use after a design is accepted or a build finishes.",
});
