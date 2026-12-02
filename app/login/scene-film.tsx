"use client";

import { useEffect, useRef, useState } from "react";

import { cn } from "@/lib/utils";

/*
  THE SCENE: BLUEWAVE'S ROUTE AT NIGHT, AS A FILM.

  Owner, 2 Dec 2026, holding up his ZELab sign-in page: a designed, modelled,
  colourful scene that shows what the business does — and then: show both
  warehouses, and let the camera move. It is rendered in 3D by
  scripts/scene/world.py — the Foshan warehouse (China's flag, lorries at its
  bays, the forklift and people loading, cranes loading a ship) across the
  water from the Dar es Salaam warehouse (Tanzania's flag, cranes unloading,
  customers carrying cargo out to lorries and bodas), ships sailing between —
  as a 20-second looping video whose camera travels from one port to the
  other and back, one for each way of holding the screen.

  The poster (one frame, a few dozen KB, the film's first frame) is on screen at
  once. The film (a few MB, muted, H.264 so every phone plays it) comes only
  once the poster is up, the browser has a quiet moment and the line can carry
  it — never on data saver or a slow connection, where the poster is the page —
  and never for somebody who has asked for less motion. It fades in over the
  poster once it is actually playing, so nobody waits in the dark; a phone that
  refuses to play it (an iPhone in Low Power Mode) simply keeps the poster.
*/

const FILM = {
  poster: { portrait: "/scene/portrait-poster.webp", landscape: "/scene/landscape-poster.webp" },
  film: { portrait: "/scene/portrait.mp4", landscape: "/scene/landscape.mp4" },
} as const;

type Connection = { saveData?: boolean; effectiveType?: string };

function lineCanCarryFilm() {
  const c = (navigator as Navigator & { connection?: Connection }).connection;
  if (!c) return true;
  if (c.saveData) return false;
  return !["slow-2g", "2g", "3g"].includes(c.effectiveType ?? "");
}

function Poster({ onLoad }: { onLoad: () => void }) {
  const imgRef = useRef<HTMLImageElement>(null);

  useEffect(() => {
    /* A poster already in the cache can finish before React is listening. */
    if (imgRef.current?.complete && imgRef.current.naturalWidth > 0) onLoad();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  return (
    <picture className="bw-scene-film">
      <source media="(orientation: portrait)" srcSet={FILM.poster.portrait} />
      {/* eslint-disable-next-line @next/next/no-img-element -- one still frame, already sized */}
      <img
        ref={imgRef}
        src={FILM.poster.landscape}
        alt=""
        width={1600}
        height={900}
        decoding="async"
        fetchPriority="high"
        onLoad={onLoad}
      />
    </picture>
  );
}

const PORTRAIT = "(orientation: portrait)";

function Moving({ className, onPlaying }: { className?: string; onPlaying: () => void }) {
  const ref = useRef<HTMLVideoElement>(null);
  const [src, setSrc] = useState(() =>
    window.matchMedia(PORTRAIT).matches ? FILM.film.portrait : FILM.film.landscape,
  );

  /* Turning the phone swaps the film for the other one. */
  useEffect(() => {
    const mq = window.matchMedia(PORTRAIT);
    const turn = () => setSrc(mq.matches ? FILM.film.portrait : FILM.film.landscape);
    mq.addEventListener("change", turn);
    return () => mq.removeEventListener("change", turn);
  }, []);

  useEffect(() => {
    const v = ref.current;
    if (!v) return undefined;
    /* The muted attribute alone is not always read before play, and an
       unmuted video may not start by itself. A refusal leaves the poster. */
    v.muted = true;
    v.play().catch(() => undefined);
    return undefined;
  }, [src]);

  /* Leaving the page stops the download: emptying the source does that,
     taking the element away does not. */
  useEffect(
    () => () => {
      const v = ref.current;
      if (!v) return;
      v.pause();
      v.removeAttribute("src");
      v.load();
    },
    [],
  );

  return (
    <video
      ref={ref}
      className={className}
      src={src}
      muted
      autoPlay
      loop
      playsInline
      preload="auto"
      disablePictureInPicture
      onPlaying={onPlaying}
    />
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
      <Poster onLoad={() => setPosterIn(true)} />
      {start ? (
        <Moving className={cn("bw-scene-film bw-scene-moving", ready && "is-ready")} onPlaying={() => setReady(true)} />
      ) : null}
      {/* the words sit on the sea; a little night at the top keeps them readable */}
      <div className="bw-scene-shade" />
    </div>
  );
}
