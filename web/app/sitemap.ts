import { origin, catalog } from "./data";
export const dynamic = "force-dynamic";
export default async function sitemap() {
  const data = await catalog();
  return data.demo
    ? []
    : [
        { url: origin + "/" },
        ...data.items.map(([n]) => ({
          url: origin + "/exam/" + n.slug,
          lastModified: new Date(n.ts / 1000),
        })),
      ];
}
