const runtime = "https://cdn.jsdelivr.net/npm/@stlite/browser@1.12.3/build/stlite.js";

const app = document.getElementById("app");
const message = document.getElementById("startup-message");
const progress = document.getElementById("startup-progress");
const stliteStyle = document.getElementById("stlite-style");
progress.hidden = false;
if (stliteStyle) stliteStyle.media = "all";

try {
  const { mount } = await import(runtime);
  const { _kernel } = mount({
    entrypoint: "app.py",
    // Mount accepts archives and requirements in Stlite 1.12.3.
    // Bundle the application packages because mount drops the installs option.
    archives: ["./gridscope-v2.zip", "./python-deps-v2.zip"].map(url => ({
      url,
      format: "zip",
      options: { extractDir: "/home/pyodide" },
    })),
    prebuiltPackageNames: ["numpy", "pandas", "scipy", "pydantic", "pyarrow", "requests", "setuptools"],
    requirements: ["toml==0.10.2"],
    streamlitConfig: {
      "theme.base": "dark",
      "theme.primaryColor": "#63DEC5",
      "theme.backgroundColor": "#0B1423",
      "theme.secondaryBackgroundColor": "#131F31",
      "theme.textColor": "#E7F0FA",
      "theme.borderColor": "#293C54",
      "theme.font": "sans-serif",
      "client.toolbarMode": "minimal",
      "browser.gatherUsageStats": false,
    },
    sharedWorker: false,
    disableProgressToasts: true,
  }, app);
  await _kernel.loaded;
  message.textContent = "A calcular o cenário inicial e a preparar o diagrama da rede…";
} catch (error) {
  console.error(error);
  progress.hidden = true;
  message.textContent = "O motor de cálculo não arrancou. Atualiza a página para tentar novamente.";
}
