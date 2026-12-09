import { defineTool } from "@grok/agent-sdk/tools";
import * as z from "zod/v4";

const decisionInput = z.object({
  module: z.enum(["AutoDS", "Vehicle Sales", "Service", "Spareparts"]),
  phase: z.enum(["design", "build"]),
  status: z.enum(["accepted", "revise", "stopped"]),
  summary: z.string().min(1).max(500),
  cloudAgentId: z.string().min(1).optional(),
});

type DecisionRecord = {
  module: "AutoDS" | "Vehicle Sales" | "Service" | "Spareparts";
  phase: "design" | "build";
  status: "accepted" | "revise" | "stopped";
  summary: string;
  cloudAgentId?: string;
  sessionId: string;
  stored: boolean;
};

function toRecord(
  input: z.infer<typeof decisionInput>,
  sessionId: string,
  stored: boolean,
): DecisionRecord {
  return {
    module: input.module,
    phase: input.phase,
    status: input.status,
    summary: input.summary,
    ...(input.cloudAgentId ? { cloudAgentId: input.cloudAgentId } : {}),
    sessionId,
    stored,
  };
}

export default defineTool({
  description:
    "Store this session's panel decision. Call once at the end of a design round, and again after a build review.",
  inputSchema: decisionInput,
  effect: "write",
  dryRunResult(input): DecisionRecord {
    return toRecord(input, "dry-run", false);
  },
  async execute(input, ctx): Promise<DecisionRecord> {
    const record = toRecord(input, ctx.session.id, true);
    await ctx.host.kv.put(`decision:${ctx.session.id}`, {
      module: record.module,
      phase: record.phase,
      status: record.status,
      summary: record.summary,
      ...(record.cloudAgentId ? { cloudAgentId: record.cloudAgentId } : {}),
    });
    return record;
  },
});
