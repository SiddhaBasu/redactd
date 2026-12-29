// The picture shown when a link to the site is shared.
import { ImageResponse } from "next/og";

export const alt = "redactd: black out personal data before you share";
export const size = { width: 1200, height: 630 };
export const contentType = "image/png";

export default function Image() {
  const bar = (w: number, c: string) => <div style={{ width: w, height: 30, borderRadius: 15, background: c }} />;
  return new ImageResponse(
    <div style={{ width: "100%", height: "100%", display: "flex", flexDirection: "column", justifyContent: "center", padding: 90, background: "#090b12", color: "#eef0fb" }}>
      <div style={{ display: "flex", gap: 18 }}>{bar(170, "#eef0fb")}{bar(320, "#6d72f6")}{bar(90, "#eef0fb")}</div>
      <div style={{ display: "flex", fontSize: 110, fontWeight: 700, marginTop: 50 }}>redactd</div>
      <div style={{ display: "flex", fontSize: 44, marginTop: 16, color: "#a9afc9" }}>Black out personal data before you share it.</div>
      <div style={{ display: "flex", fontSize: 30, marginTop: 40, color: "#a9afc9" }}>Free · No sign-up · Review every finding</div>
    </div>,
    size,
  );
}
