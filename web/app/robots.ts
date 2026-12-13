import { origin } from "./data";
export default function robots() {
  return {
    rules: {
      userAgent: "*",
      disallow: ["/api/", "/admin", "/saved", "/dashboard"],
    },
    sitemap: origin + "/sitemap.xml",
  };
}
