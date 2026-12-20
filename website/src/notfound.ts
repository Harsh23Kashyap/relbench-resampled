import "@fontsource-variable/instrument-sans/standard.css";
import "./base.css";
import "./site.css";

const home = document.querySelector<HTMLAnchorElement>("#study-home");
if (home) home.href = new URL("../", import.meta.url).href;
