# Contributing

Contributions that strengthen the 3-layer progressive disclosure pattern, tooling reliability, or AI agent compatibility are welcome.

## Development Workflow

1. Fork this repository and create a topic branch.
2. Make focused, minimal edits (keep starter notes generic and free of personal data or hardcoded machine paths).
3. Run the local checks before opening a pull request:
   ```bash
   make rebuild
   make validate
   make test
   ```
4. Ensure CI (`Validate Vault`) passes with `errors=0`.
