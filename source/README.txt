VR Lab 0.0.01 - source code
main.js (scene, catalog, assembly, robots), ui.js (in-VR panels), flight.js (quadcopter flight model),
*.py (drone model conversion), tests/ (Puppeteer browser tests).
Build the website file main.js (Node.js 18+):
  npm install
  npx esbuild main.js --bundle --format=esm --minify --outfile=main.bundle.js
then copy main.bundle.js over main.js in the VR_Lab_website package.
