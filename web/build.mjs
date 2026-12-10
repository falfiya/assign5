// proper bundler: esbuild + html plugin, single-file output into ../www
import esbuild from "esbuild";
import { htmlPlugin } from "@craftamap/esbuild-plugin-html";

await esbuild.build({
   entryPoints: ["web/app.ts"],
   bundle: true,
   metafile: true,
   minify: true,
   outdir: "www",
   plugins: [
      htmlPlugin({
         files: [
            {
               entryPoints: ["web/app.ts"],
               filename: "index.html",
               htmlTemplate: `
<!DOCTYPE html>
<html lang="en">
<head>
   <meta charset="UTF-8">
   <meta name="viewport" content="width=device-width, initial-scale=1.0">
   <title>Assign5: A feeble chess engine</title>
</head>
<body>
   <div id="chessground"></div>
   <div id="features"></div>
   <button id="engine-go">engine move</button>
   <button id="engine-toggle"><span id="engine-name">current engine: nn</span></button>
   <button id="newgame">new game</button>
</body>
</html>`,
               inline: { js: true, css: true },
            },
         ],
      }),
   ],
});
// the plugin inlines everything but esbuild still emits the raw artifacts;
// www/ is the single-file deliverable, so they go in the bin
const fs = await import("node:fs");
for (const stray of ["www/app.js", "www/app.css"]) {
   if (fs.existsSync(stray)) fs.rmSync(stray);
}
console.log("www/index.html built");
