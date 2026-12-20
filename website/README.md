# website

Vite and TypeScript static site. `build/project_data.py` projects claims.json and results/ into the site data, `build/make_figures.py` draws the static figures, `build/check_projection.py` re-derives every projected field, `tools/check_export.py <record.json>` re-reads a saved record from results/.

```
npm ci
npm run build      # writes dist/
npm run check
npm run preview    # 127.0.0.1 only
```

`SITE_BASE` sets the base path (default `/`), `SITE_URL` the canonical and og:image address. Files under public/assets/ are copied unchanged from tasteskill 2.5.1 (THIRD_PARTY_NOTICES.md).

The default base is the domain root, so not-found assets also load at nested missing addresses. Set SITE_BASE to an absolute path prefix for a subpath deployment.
