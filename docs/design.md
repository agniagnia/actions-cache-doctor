# Design

Actions Cache Doctor is an offline, read-only static analyzer.

## Pipeline

1. Discover YAML files in the requested path.
2. Parse with PyYAML `SafeLoader` while preserving the GitHub Actions `on` key as a string.
3. Inspect workflow triggers, jobs, matrices, steps, action identifiers, and `with` inputs.
4. Apply independent rule functions and emit immutable `Finding` objects.
5. Render text, JSON, or SARIF and choose an exit status from the requested threshold.

## Safety boundaries

- Never executes workflow code, shell commands, GitHub expressions, composite actions, or package-manager commands.
- Never contacts GitHub or a package registry.
- Never uploads workflow content or emits cache contents.
- Uses safe YAML object construction.
- Treats the workflow as data, not instructions.

## Known analysis limits

- GitHub expression evaluation is not implemented.
- Reusable workflows and nested composite actions are not expanded in v0.1.
- Cache behavior in third-party actions is only recognized for a documented short list.
- Release-job detection is heuristic and may miss indirect publishing jobs.
- Source line/column locations are not yet emitted.
- The tool cannot inspect actual cache contents or prove a cache is free of secrets.
