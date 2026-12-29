"use client";
import { useEffect } from "react";
import { count, type Event } from "../lib/analytics";

export function CountVisit({ event }: { event: Event }) {
  useEffect(() => count(event), [event]);
  return null;
}
