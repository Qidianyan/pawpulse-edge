import { defineConfig } from "vite";
import { readFileSync, writeFileSync } from "node:fs";
import { createHash } from "node:crypto";
import { join } from "node:path";
export default defineConfig(({ command }) => ({
  base: "./",
  publicDir: command === "build" ? false : "public",
  plugins: [
    {
      name: "offline-shell",
      apply: "build",
      generateBundle() {
        for (const fileName of [
          "kopi.webp",
          "NOTICE.txt",
          "paw192.png",
          "paw512.png",
          "manifest.webmanifest",
        ]) {
          this.emitFile({
            type: "asset",
            fileName,
            source: readFileSync("public/" + fileName),
          });
        }
      },
      writeBundle(options, bundle) {
        const paths = Object.keys(bundle)
          .filter((n) => n !== "NOTICE.txt")
          .sort();
        if (!paths.includes("index.html")) throw Error("Missing entry");
        const template = readFileSync("sw-template.js", "utf8");
        const hash = createHash("sha256").update(template);
        for (const n of paths)
          hash.update(n).update(readFileSync(join(options.dir!, n)));
        writeFileSync(
          join(options.dir!, "sw.js"),
          template
            .replace("__REVISION__", hash.digest("hex").slice(0, 20))
            .replace("__FILES__", JSON.stringify(paths)),
        );
      },
    },
  ],
}));
