# Website

The Vite/TypeScript site projects saved claims and result records into `public/data.json`, renders static figures and builds `dist/`. The projection check compares the site fields with those saved records. Publication mappings for redacted paths and withheld original receipts are described in `RELEASE_COPY_PROVENANCE.json`; these checks do not independently revalidate original execution.

From this directory:

```sh
npm ci
SITE_URL=https://harsh-relbench-resampled.dhruv249983.chatgpt.site/ npm run build
npm run check
npm run preview
```

Preview serves on 127.0.0.1. `SITE_URL` supplies the canonical and social-image address; the configuration fallback is an unreserved example. `SITE_BASE` defaults to `/`, which also lets assets load on nested not-found routes. Use an absolute path prefix for a subpath deployment.

After downloading a gap record, run `python3 website/tools/check_export.py /path/to/record.json` from the repository root. It compares fields with saved endpoints, derived summaries and task scores; it does not train a model or independently recreate resampling intervals.

Font, icon and original interface-kit notices remain in `THIRD_PARTY_NOTICES.md`. The page’s individual and simultaneous interval readings retain their distinct scopes.
