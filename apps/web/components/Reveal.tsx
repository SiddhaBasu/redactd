"use client";
// Plays an entrance animation when its content scrolls into view. Content is fully visible without JavaScript:
// the hidden start state is only applied to blocks that are below the screen when the page loads.
import { useEffect, useRef, type ReactNode } from "react";

export function Reveal({ children, className = "" }: { children: ReactNode; className?: string }) {
  const ref = useRef<HTMLDivElement>(null);
  useEffect(() => {
    const el = ref.current;
    if (!el || el.getBoundingClientRect().top < window.innerHeight) return;
    el.dataset.wait = "";
    const io = new IntersectionObserver(([e]) => { if (e.isIntersecting) { delete el.dataset.wait; io.disconnect(); } }, { rootMargin: "0px 0px -15% 0px" });
    io.observe(el);
    return () => io.disconnect();
  }, []);
  return <div ref={ref} className={`reveal ${className}`}>{children}</div>;
}
