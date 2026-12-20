import { defineConfig, type Plugin } from "vite";
import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";

// SITE_URL is the proposed production address (og:image, canonical); override it at deploy time. No sitemap is built: the page stays noindex until it is published.
const SITE_URL = process.env.SITE_URL ?? "https://relbench-resampled.pages.dev/";
const SITE_BASE = (process.env.SITE_BASE ?? "/").replace(/\/?$/, "/");

// build/make_figures.py writes the static figures; they are inlined where index.html has <!--fig:name-->.
function figures(): Plugin {
  const dir = fileURLToPath(new URL("./src/figures/", import.meta.url));
  return {
    name: "inline-figures",
    transformIndexHtml(html) {
      const site = SITE_URL;
      return html
        .replace(/<!--fig:([a-z-]+)-->/g, (_, name: string) => readFileSync(`${dir}${name}.html`, "utf8"))
        .replaceAll("%SITE_URL%", site)
        .replace("%CANONICAL%", site ? `<link rel="canonical" href="${site}">` : "");
    },
  };
}

// The text face is preloaded from the head so the first screen does not wait for the stylesheet that names it.
function preloadFont(): Plugin {
  return {
    name: "preload-font",
    transformIndexHtml: {
      order: "post",
      handler(html, ctx) {
        const font = Object.keys(ctx.bundle ?? {}).find((f) => /instrument-sans-latin-standard-normal-.*\.woff2$/.test(f));
        if (!font) return html;
        return html.replace("<link rel=\"stylesheet\"", `<link rel="preload" href="${SITE_BASE}${font}" as="font" type="font/woff2" crossorigin>\n<link rel="stylesheet"`);
      },
    },
  };
}

// SITE_BASE is the path the host serves the site under.
export default defineConfig({
  base: SITE_BASE,
  plugins: [figures(), preloadFont()],
  build: { outDir: "dist", emptyOutDir: true, assetsDir: "static", assetsInlineLimit: 0, rollupOptions: { input: { main: "index.html", notfound: "404.html" } } },
  preview: { host: "127.0.0.1" },
  server: { host: "127.0.0.1" },
});
