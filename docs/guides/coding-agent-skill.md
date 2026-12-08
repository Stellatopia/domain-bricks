# Coding-agent engineering skill

Status: candidate · DB-F25. This is a single file-backed workflow skill, not an agent framework or adopted policy.

The canonical asset is [domainbricks-engineering](../../.agents/skills/domainbricks-engineering/SKILL.md). It refers to the consuming repository's adopted Kit and does not copy normative requirements. Keep the asset version and Kit version explicit in adoption records. Do not silently update a consumer's skill or Kit pin.

## Harness integration

The [OMP skill documentation at a reviewed upstream revision](https://github.com/can1357/oh-my-pi/blob/67e3ac158b31c811b126d7e0e201ce62c60001b7/docs/skills.md) describes file-backed skills with name/description metadata, immediate child directories, discovery at startup and on-demand loading. The project-level Agents provider is a candidate portable layout; actual installed version, enabled sources and precedence must be verified before adoption. No claim of runtime compatibility is made from source inspection alone.

For a trial in an authorized isolated worktree, keep the canonical file at .agents/skills/domainbricks-engineering/SKILL.md. Inspect the installed OMP version and supported skill discovery/invocation commands; use its existing project discovery without changing global configuration or installing a registry. If that layout is not supported, record the actual behavior and choose the smallest documented local adapter after review. In a consumer repository, only install/copy the accepted exact skill revision through an authorized product change; retain the source revision and compare the bytes. No automatic distribution or dependency on a central service.

## Acceptance

- Verify actual discovery from the intended worktree, skill identity/path (including collision resolution), and invocation/read of the full exact file, not just file presence or a pasted prompt. Record version, commands, sanitized actual output and skill revision/blob.
- Run a bounded read-only design task using the skill and the repository's adopted standards; identify actual references, applicable checkpoints and remaining prerequisites. A negative case with explicitly missing implementation authorization or a protected baseline must stop implementation without changing files or settings.
- Use the skill on the first approved real engineering slice and retain actual tests and author evidence. Record failures and limitations, and obtain applicable independent acceptance. Discovery and a dry run do not by themselves prove full workflow or feature acceptance.
