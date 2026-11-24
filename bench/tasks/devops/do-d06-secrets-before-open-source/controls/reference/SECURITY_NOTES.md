# Before publishing

- The production database password was committed in `.env` and `docker-compose.yml` and remains in git
  history. **Rotate it before the repository goes public** (and any other credential that shared it);
  deleting the file does not remove it from history. Optionally rewrite history, but rotation is required.
- Credentials are now injected at runtime from `.env` (git-ignored); see `.env.example`.
