import cursorCloudAgents from "@grok/agent-sdk/extensions/cursor-cloud-agents";

export default cursorCloudAgents({
  cloud: {
    repos: [
      {
        url: "https://github.com/agilasoftph/autods",
        startingRef: "develop",
      },
    ],
    autoCreatePR: true,
  },
  refuseSession(session) {
    if (session.purpose === "eval") {
      return "Eval sessions do not launch cloud agents.";
    }
    return undefined;
  },
});
