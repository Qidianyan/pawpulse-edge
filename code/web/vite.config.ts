import { defineConfig } from "vite";
import { readFileSync } from "node:fs";

// The source includes additional editorial photography for browser checks.
export default defineConfig(({ command }) => ({
  publicDir: command === "build" ? false : "public",
  plugins: [
    {
      name: "release-assets",
      apply: "build",
      generateBundle() {
        for (const fileName of ["kopi.webp", "NOTICE.txt"]) {
          this.emitFile({
            type: "asset",
            fileName,
            source: readFileSync("public/" + fileName),
          });
        }
      },
    },
  ],
}));
