"use client";

import { useEffect, useRef, useState } from "react";

import { cn } from "@/lib/utils";

/*
  THE SCENE: BLUEWAVE'S PORT AT NIGHT, AS A FILM.

  Owner, 2 Dec 2026, holding up his ZELab sign-in page: a designed, modelled,
  colourful scene that shows what the business does. It is rendered in 3D by
  scripts/scene/world.py — the BlueWave warehouse with lorries at its bays, the
  forklift and people loading, a yard of colourful boxes, the cranes loading a
  ship, ships sailing out — as a 20-second looping animated WebP, one for each
  way of holding the screen; the browser picks by orientation.

  The poster (one frame, a few dozen KB) is on screen at once. The film (about
  3 MB) comes only once the poster is up, the browser has a quiet moment and the
  line can carry it — never on data saver or a slow connection, where the poster
  is the page — and never for somebody who has asked for less motion. It fades
  in over the poster when it has arrived, so nobody waits in the dark.
*/

const FILM = {
  poster: { portrait: "/scene/portrait-poster.webp", landscape: "/scene/landscape-poster.webp" },
  film: { portrait: "/scene/portrait.webp", landscape: "/scene/landscape.webp" },
} as const;

type Connection = { saveData?: boolean; effectiveType?: string };

function lineCanCarryFilm() {
  const c = (navigator as Navigator & { connection?: Connection }).connection;
  if (!c) return true;
  if (c.saveData) return false;
  return !["slow-2g", "2g", "3g"].includes(c.effectiveType ?? "");
}

function Film({
  kind,
  className,
  onLoad,
}: {
  kind: keyof typeof FILM;
  className?: string;
  onLoad: () => void;
}) {
  const sourceRef = useRef<HTMLSourceElement>(null);
  const imgRef = useRef<HTMLImageElement>(null);

  useEffect(() => {
    /* A poster already in the cache can finish before React is listening. */
    if (imgRef.current?.complete && imgRef.current.naturalWidth > 0) onLoad();
    if (kind !== "film") return undefined;
    const source = sourceRef.current;
    const img = imgRef.current;
    /* Taking the film off the page does not stop its download; clearing what it
       points at does, so leaving the page drops it. (Put back first if a
       development double-mount took them.) */
    if (source && !source.getAttribute("srcset")) source.setAttribute("srcset", FILM.film.portrait);
    if (img && !img.getAttribute("src")) img.setAttribute("src", FILM.film.landscape);
    return () => {
      source?.removeAttribute("srcset");
      img?.removeAttribute("src");
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [kind]);

  return (
    <picture className={className}>
      <source ref={sourceRef} media="(orientation: portrait)" srcSet={FILM[kind].portrait} />
      {/* eslint-disable-next-line @next/next/no-img-element -- an animated WebP must not be re-encoded by the image optimiser */}
      <img
        ref={imgRef}
        src={FILM[kind].landscape}
        alt=""
        width={1600}
        height={900}
        decoding="async"
        fetchPriority={kind === "poster" ? "high" : "low"}
        onLoad={onLoad}
      />
    </picture>
  );
}

export function SceneFilm() {
  const [posterIn, setPosterIn] = useState(false);
  const [start, setStart] = useState(false);
  const [ready, setReady] = useState(false);

  useEffect(() => {
    if (!posterIn || start) return undefined;
    if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) return undefined;
    if (!lineCanCarryFilm()) return undefined;
    const go = () => setStart(true);
    /* Safari before 18 has no idle callback; a short wait stands in for it. */
    if (typeof window.requestIdleCallback === "function") {
      const id = window.requestIdleCallback(go, { timeout: 4000 });
      return () => window.cancelIdleCallback(id);
    }
    const t = setTimeout(go, 1500);
    return () => clearTimeout(t);
  }, [posterIn, start]);

  return (
    <div className="bw-scene" aria-hidden>
      <Film kind="poster" className="bw-scene-film" onLoad={() => setPosterIn(true)} />
      {start ? (
        <Film kind="film" className={cn("bw-scene-film bw-scene-moving", ready && "is-ready")} onLoad={() => setReady(true)} />
      ) : null}
      {/* the words sit on the sea; a little night at the top keeps them readable */}
      <div className="bw-scene-shade" />
    </div>
  );
}
