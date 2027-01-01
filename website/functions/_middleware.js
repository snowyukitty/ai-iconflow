const CANONICAL_HOST = "ai-iconflow.com";

// Hosts that must never serve content, only move the visitor to the canonical
// origin. rel=canonical is a hint to crawlers; it does not relocate a person,
// and every internal link here is root-relative, so a visitor who lands on the
// legacy host would otherwise stay on it for the whole session.
//
// Deployment and branch aliases (<hash>.iconflow.pages.dev, main.iconflow.pages.dev)
// are deliberately excluded: they exist to be tested before promotion.
const LEGACY_HOSTS = new Set(["iconflow.pages.dev"]);

export async function onRequest(context) {
  const url = new URL(context.request.url);
  const legacyHost = LEGACY_HOSTS.has(url.hostname);
  const oldChinese = /^\/zh-hans(?:\/|$)/.test(url.pathname);
  if (!legacyHost && !oldChinese) return context.next();
  if (legacyHost) {
    url.protocol = "https:";
    url.hostname = CANONICAL_HOST;
    url.port = "";
  }
  if (oldChinese) {
    // Keep the query. Browsers inherit the fragment when Location has none.
    let path = url.pathname.replace(/^\/zh-hans/, "/zh-hant").replace(/\/index\.html$/, "/");
    if (/^\/zh-hant(?:\/(?:archive|getting-started|how-icons-are-made|gallery))?$/.test(path)) {
      path += "/";
    }
    url.pathname = path;
  }
  return Response.redirect(url.toString(), 301);
}
