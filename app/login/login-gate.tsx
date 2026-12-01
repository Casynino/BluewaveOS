"use client";

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { ArrowRight, X } from "lucide-react";

import { InstallButton, InstallPrompt } from "@/components/install-app";
import { AuthSwitch, AuthSwitchContext, type AuthView } from "@/components/site/auth-switch";
import { PortalAccess } from "@/components/site/portal-access";
import { cn } from "@/lib/utils";

/**
 * The sign-in page is the scene with two ways in, Sign in and Create account
 * (owner, 10 Nov 2026), on every screen — a computer too since 2 Dec 2026, as
 * on his ZELab system — and each opens its own small, plain card over the
 * scene (Escape, the X or a click outside closes it). Create account asks for
 * the phone number first: somebody already on our books is greeted by their
 * first name and only adds an email and a password; a new number makes a full
 * account. A notice the person must read — their sign-in ended, their account
 * was closed — opens the sign-in card straight away.
 */
export function LoginGate({ children, defaultOpen = false }: { children: React.ReactNode; defaultOpen?: boolean }) {
  const [view, setView] = useState<AuthView | null>(defaultOpen ? "signin" : null);
  /* bumped on every switch, so Create account always starts again at the phone number */
  const [round, setRound] = useState(0);
  const show = useCallback((next: AuthView) => {
    setView(next);
    setRound((n) => n + 1);
  }, []);

  useEffect(() => {
    if (!view) return;
    const onKey = (e: KeyboardEvent) => e.key === "Escape" && setView(null);
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [view]);

  const overlay = (open: boolean) =>
    open
      ? "fixed inset-0 z-50 flex items-start justify-center overflow-y-auto bg-[#030812]/45 p-5 pt-[max(12vh,calc(env(safe-area-inset-top)+1rem))] backdrop-blur-[3px]"
      : "hidden";
  const shut = (e: React.MouseEvent) => e.target === e.currentTarget && setView(null);

  const close = (
    <button
      type="button"
      onClick={() => setView(null)}
      aria-label="Close"
      className="absolute right-2.5 top-2.5 z-10 grid size-8 place-items-center rounded-[4px] text-white/40 transition-colors hover:bg-white/10 hover:text-white/80"
    >
      <X className="size-4" />
    </button>
  );

  return (
    <AuthSwitchContext.Provider value={show}>
      {/* No pills, no shapes (owner, 10 Nov 2026, like ZELab): the words alone.
          Sign in and its arrow are one pair with one thin cyan line under the
          pair; Create account sits beside it, plain, its line showing on hover. */}
      <div className="ls-up flex flex-wrap items-center justify-center gap-x-7 gap-y-1" style={{ "--rd": "0.35s" } as React.CSSProperties}>
        <button
          type="button"
          onClick={() => show("signin")}
          className="group inline-flex h-10 items-center rounded px-1 text-[15px] font-semibold tracking-[0.02em] text-white outline-none focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-4 focus-visible:outline-white/60"
        >
          <span className="relative inline-flex items-center gap-2 pb-1.5">
            Sign in
            <ArrowRight className="size-3.5 text-white/80 transition-transform duration-200 group-hover:translate-x-0.5" />
            <span aria-hidden className="absolute inset-x-0 bottom-0 h-[1.5px] rounded-full bg-[#40c0e8] transition-colors duration-200 group-hover:bg-white" />
          </span>
        </button>
        <button
          type="button"
          onClick={() => show("create")}
          className="group inline-flex h-10 items-center rounded px-1 text-[15px] font-medium tracking-[0.02em] text-white/75 outline-none transition-colors hover:text-white focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-4 focus-visible:outline-white/60"
        >
          <span className="relative inline-flex items-center pb-1.5">
            Create account
            <span aria-hidden className="absolute inset-x-0 bottom-0 h-[1.5px] rounded-full bg-white/0 transition-colors duration-200 group-hover:bg-white/40" />
          </span>
        </button>
      </div>
      {/* On a phone that has not installed BlueWave, the install card opens by itself a moment after the page does. */}
      <InstallPrompt />
      <InstallButton
        render={(openSheet) => (
          <button
            type="button"
            onClick={openSheet}
            className="ls-up mt-4 text-[13px] text-white/65 underline-offset-4 transition-colors hover:text-white hover:underline md:hidden"
            style={{ "--rd": "0.7s" } as React.CSSProperties}
          >
            Get the full-screen app
          </button>
        )}
      />
      {/* A computer has no app to get; it gets the way the service works instead, as on ZELab. */}
      <Link
        href="/how-it-works"
        className="ls-up mt-3 hidden text-[13px] text-white/60 underline-offset-4 transition-colors hover:text-white hover:underline md:inline-block"
        style={{ "--rd": "0.5s" } as React.CSSProperties}
      >
        How it works
      </Link>

      {/* Sign in: a card over the scene */}
      <div className={overlay(view === "signin")} onClick={shut}>
        <div className={cn("relative w-full max-w-[20rem] sm:max-w-[22rem]", view === "signin" && "ls-pop")}>
          {children}
          {view === "signin" ? close : null}
        </div>
      </div>

      {/* Create account: a card over the scene too */}
      {view === "create" ? (
        <div className={overlay(true)} onClick={shut}>
          <div key={round} className="ls-pop relative w-full max-w-[20rem] sm:max-w-[22rem]">
            <div className="ls-card dark w-full p-5 text-left text-foreground">
              <PortalAccess mode="register" title="Create account" intro="Start with your phone number. If you have shipped with us, we will find you." />
              <p className="mt-4 text-[12.5px] text-white/50">
                Have an account?{" "}
                <AuthSwitch to="signin" href="/login" className="font-medium text-[#7fd8f5] underline-offset-4 hover:underline">
                  Sign in
                </AuthSwitch>
              </p>
            </div>
            {close}
          </div>
        </div>
      ) : null}
    </AuthSwitchContext.Provider>
  );
}
