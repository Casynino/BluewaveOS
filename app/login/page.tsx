import type { CSSProperties } from "react";
import Image from "next/image";
import Link from "next/link";
import type { Metadata, Viewport } from "next";
import { ArrowLeft, ArrowUpRight } from "lucide-react";

import { LoginForm } from "@/components/login-form";
import { DEVELOPER_URL } from "@/lib/nino-url.mjs";
import { AuthSwitch } from "@/components/site/auth-switch";
import { LoginGate } from "./login-gate";
import { SceneFilm } from "./scene-film";
import "./login.css";

export const metadata: Metadata = {
  title: "Sign in",
  description:
    "Sign in to your BlueWave Cargo account to see all your cargo from China, your invoices, pickup notes and updates. BlueWave staff sign in here too.",
  alternates: { canonical: "/login" },
  openGraph: {
    type: "website",
    title: "Sign in · BlueWave Cargo",
    description: "Your cargo, invoices, pickup notes and updates in one account.",
    url: "/login",
  },
};

/* The scene is always the night sea, so the phone's top bar is navy too, in either theme. */
export const viewport: Viewport = { themeColor: "#06142b" };

const delay = (s: number) => ({ "--rd": `${s}s` }) as CSSProperties;

/* The scene is always dark, so it always takes the logo cut with white lettering. */
const Logo = ({ className }: { className: string }) => (
  <Image src="/brand/bluewave-logo-light.png" alt="BlueWave Cargo" width={630} height={400} priority className={className} />
);

/**
 * THE SIGN-IN PAGE IS THE SCENE.
 *
 * Owner, 2 Dec 2026, holding up his ZELab system: one centred column over a
 * designed, moving picture of what the business does — the logo, one line,
 * and the two ways in as plain words — the same on a phone and a computer.
 * The sign-in and create-account cards open over the scene (login-gate.tsx);
 * the credit sits at the foot.
 */
export default async function LoginPage({
  searchParams,
}: {
  searchParams: Promise<{ callbackUrl?: string; revoked?: string; reason?: string }>;
}) {
  const params = await searchParams;
  const revoked = params.revoked === "1";
  const sessionEnded = revoked && params.reason === "session-ended";

  return (
    <div data-login-scene className="relative isolate min-h-dvh overflow-hidden bg-[#06142b]">
      <SceneFilm />

      {/* Top left on a phone, where the thumb reaches back; top right on a computer. */}
      <Link
        href="/"
        className="absolute left-[max(1rem,env(safe-area-inset-left))] top-[calc(env(safe-area-inset-top)+1rem)] z-20 -mx-2 -my-1 inline-flex items-center gap-1.5 whitespace-nowrap px-2 py-2.5 text-[12px] text-white/75 underline-offset-4 transition-colors hover:text-white hover:underline md:left-auto md:right-[max(1.5rem,env(safe-area-inset-right))] md:text-[13px] lg:right-8 lg:top-6"
      >
        <ArrowLeft className="size-3.5" aria-hidden />
        Back to site
      </Link>

      <main className="relative z-10 flex min-h-dvh flex-col items-center px-5 pb-16 pt-[calc(env(safe-area-inset-top)+4.5rem)] text-center md:pt-[4.5vh]">
        <div className="ls-up ls-brand" style={delay(0.05)}>
          {/* a short phone (an SE, a small Android) takes a smaller logo so the words stay over the sea */}
          <Logo className="h-28 w-auto sm:h-32 md:h-24 lg:h-[6.5rem] [@media(min-height:601px)_and_(max-height:700px)]:h-24 [@media(max-height:600px)]:h-20" />
        </div>
        <h1
          className="ls-up mt-4 max-w-[19rem] text-balance text-[23px] font-semibold leading-tight tracking-tight text-white sm:max-w-none sm:text-[28px] md:mt-3 md:text-[32px]"
          style={delay(0.2)}
        >
          Your cargo from China, <span className="text-[#40c0e8]">in one place.</span>
        </h1>
        <div className="mt-5 flex flex-col items-center md:mt-3">
          <LoginGate defaultOpen={revoked}>
            <div className="ls-card dark w-full p-5 text-left text-foreground sm:p-6">
              <h2 className="text-[17px] font-semibold tracking-tight text-white">Sign in</h2>
              <p className="mt-1 text-[12.5px] text-white/55">Staff and customers use the same door.</p>

              {revoked ? (
                <div
                  role="alert"
                  className="mt-4 rounded-lg border border-amber-500/40 bg-amber-500/15 p-3 text-sm text-amber-100"
                >
                  <p>
                    {sessionEnded
                      ? "That sign-in has ended. Sign in again to continue."
                      : "Your account is no longer active. Speak to your manager if you think this is wrong."}
                  </p>
                </div>
              ) : null}

              <LoginForm callbackUrl={params.callbackUrl ?? ""} />

              {/* The two ways out sit on one small line. */}
              <div className="mt-3.5 flex items-center justify-between gap-3 text-[12.5px]">
                <Link href="/register?mode=reset" className="text-white/60 underline-offset-4 hover:text-white hover:underline">
                  Forgot password?
                </Link>
                <AuthSwitch to="create" href="/register" className="font-medium text-[#7fd8f5] underline-offset-4 hover:underline">
                  Create account
                </AuthSwitch>
              </div>
            </div>
          </LoginGate>
        </div>
      </main>

      {/* Who made the system — one quiet line to Nino's portfolio
          (DEVELOPER_URL, owner, 30 Nov 2026), opening in a new tab: the
          system's name and "by Nino", worded like the other systems' sign-in
          pages ("The Distribution Chain by Nino", "Pad Distribution Chain by
          Nino"). The company's name is not repeated: the logo above says it
          (owner, 9 Nov 2026). */}
      <p className="fixed inset-x-0 bottom-[max(0.5rem,env(safe-area-inset-bottom))] z-10 flex flex-wrap items-center justify-center gap-x-1.5 text-xs text-white/55">
        <span>Sea Cargo System</span>
        <a
          href={DEVELOPER_URL}
          target="_blank"
          rel="noopener noreferrer"
          aria-label="Sea Cargo System by Nino: see his work (opens in a new tab)"
          className="group -my-2 inline-flex min-h-10 items-center gap-1 rounded-sm transition-colors hover:text-white focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#40c0e8]"
        >
          by <span className="font-semibold text-white/80 transition-colors group-hover:text-[#40c0e8]">Nino</span>
          {/* kept on purpose: the same "by Nino ↗" foot as the owner's other systems (ZELab, ORA) */}
          <ArrowUpRight
            className="size-3.5 transition-transform duration-200 group-hover:-translate-y-0.5 group-hover:translate-x-0.5 motion-reduce:transition-none"
            aria-hidden
          />
        </a>
      </p>
    </div>
  );
}
