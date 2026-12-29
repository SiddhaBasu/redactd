import type { MetadataRoute } from "next";
import { SITE_URL } from "../lib/site";

export default function sitemap(): MetadataRoute.Sitemap {
  return ["", "/redact", "/bulk", "/restore", "/privacy", "/terms", "/licences"].map((p) => ({ url: `${SITE_URL}${p}` }));
}
