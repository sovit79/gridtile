/* Add custom domain to Firebase Hosting using firebase-tools' own auth.
   Usage: node scripts/fb_domain.js <projectId> <domain> */
const path = require("path");
const fs = require("fs");

function findApiv2() {
  const candidates = [
    process.env.FBTOOLS || "",
    path.join(process.env.APPDATA, "npm", "node_modules", "firebase-tools"),
    path.join(process.env.LOCALAPPDATA, "npm", "node_modules", "firebase-tools"),
  ].filter(Boolean);
  for (const c of candidates) {
    try {
      const mod = require(c);
      if (mod.apiv2) return mod.apiv2;
      const sub = require(path.join(c, "lib", "apiv2.js"));
      if (sub.apiv2) return sub.apiv2;
      if (sub.default) return sub.default;
    } catch (e) { /* keep looking */ }
  }
  return null;
}

const [projectId, domain] = process.argv.slice(2);
const apiv2 = findApiv2();
if (!apiv2) {
  console.log("apiv2 not found; listing npm global dir:");
  const dir = path.join(process.env.APPDATA, "npm", "node_modules", "firebase-tools");
  console.log(fs.existsSync(dir) ? fs.readdirSync(dir).slice(0, 20) : "no dir " + dir);
  process.exit(2);
}
(async () => {
  const res = await apiv2.request({
    method: "POST",
    url: `v1beta1/projects/${projectId}/sites/default/domains`,
    body: { domain },
  });
  const out = res.body !== undefined ? res.body : res;
  console.log(JSON.stringify(out, null, 1));
})().catch(e => {
  console.log("ERR", JSON.stringify(e.context || e.message));
  process.exit(1);
});
