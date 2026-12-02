# BlueWave Cargo

Sea freight ERP: Foshan → Dar es Salaam. Loose cargo (LCL) and full
containers (FCL), ~28–30 days at sea. **This will be a live business.** Real
staff will record real money in it, so a wrong figure on a screen is a wrong
figure in somebody's books.

- A proven production sea-freight system rebuilt for BlueWave: the business
  logic is carried over unchanged, the identity is BlueWave's. See
  `docs/ARCHITECTURE.md` §1 for what is BlueWave's own and what is still to be
  confirmed by the company.
- Company facts (name, phones, addresses, TIN, accounts, VAT) start in
  `prisma/data/company.ts` and live in `CompanySetting` afterwards. Never
  hard-code them in a component.

## Stack

Next.js 15 App Router · React 19 (RSC + server actions) · Prisma 6 · Postgres ·
Tailwind · NextAuth v5.

## Rules that are not negotiable

**Every `"use server"` export calls `authorize(...)` itself.** A server action is
a public endpoint whether or not a button renders for it. A control that is
merely unrendered is not a permission.

**Money is derived, never stored.** Outstanding = `total − Σ(VERIFIED payments)`,
computed at read time. There is no balance column and there must never be one.

**Two measurements, both kept.** China and Dar each record their own weight,
count and CBM on their own receiving row. Neither row overwrites the other; the
screen shows both and the difference. That difference is the only evidence of
what happened at sea.

**The record belongs to the floor holding the cargo, and the bill follows it.**
Foshan corrects a consignment until Dar books it in; Dar corrects it from
then on, and — by the owner's decision — may also correct one not yet booked
in. Dar edits the package lines just as Foshan does: type, count, sides,
weight, volume. Every field that moves goes to `FieldChange` with the old value
first. After Dar check-in China's receiving totals are left as China measured
them and Dar's volume follows its corrected lines; a line is never removed and
its count never lowered — a carton that came off the container and is gone is a
case. After release Dar's count may still rise, never fall. A bill is priced
from the lines as they stand (Dar's totals first for untyped cargo), and every
correction — line, Dar's count, a second check-in — re-prices a DRAFT from the
rate book. An issued bill is never moved by a measurement; that is Finance's,
by discount or re-price with a reason.

**CBM is a figure the warehouse owns, and every version of it is kept.**
`lib/cbm.ts` is the only place that multiplies three sides by a quantity. The
receiving counter also accepts a volume typed straight in, because the paper
book has one volume column and a pallet of engine parts has no three sides — a
volume the dimensions do not account for is stored with `cbmOverridden`, which
never comes off the line. Any later change writes old value, new value, actor
and reason to `FieldChange` before it takes effect. Correcting a line stops when
the cargo stops being amendable by that desk; after that it takes
`cbm.override`.

**The rate book prices cargo types, per line.** `ShippingRate` rows are named by
the company's own categories, and each measured line is charged at the rate for
its own type — two hundred cartons of shoes and a machine on one note are not
the same money per cubic metre. By the owner's decision, copied from the air
side, a type with no live rate of its own is charged at the general rate
(`cargoType` null) for the service; the price list shows the rate each row took.
Only a book with neither leaves a line unpriced, and that row is named and left
waiting while the rest are confirmed.

**Prices are confirmed a list at a time.** Dar check-in raises a DRAFT from the
rate book (`lib/price-confirmation.ts`), outside the check-in and never able to
fail it. The price list — each waiting container, and the cargo in Dar with no
container — shows every figure; the confirmer changes a row's cargo type or rate
on the row (FieldChange, old value first), and one press, "Confirm all N prices",
prices anything still without a draft and issues each bill in its own
transaction: exchange-rate row pinned, accounts snapshotted, customer told. An
agreed rate survives confirming; a row the book cannot price blocks only itself.
`invoice.priceConfirm` is Support's, Finance's and the Manager's.

**The system does the arithmetic; the warehouse does the counting.** Receiving
asks for what is physically there — customer, category, packages, pieces,
weight, volume, receipt number, photos — and everything derivable follows from
it: the reference, the CBM, the valuation snapshot, the delivery note, the
inventory row, the timeline, the customer notification, the packing list, the
container totals. A screen that asks a clerk for a figure the system already
holds is a bug.

**Cargo waits in China until somebody loads it.** Receiving never asks which
container. Loading is picking existing consignments off the floor list — never
re-entering customer, mark, packages, pieces, weight, volume or category.

**The packing list is derived, not typed.** It is the container's contents read
back out, live while the box is open, frozen automatically when it is sealed.

**Dar reviews before it accepts.** Expected against actual, per consignment. A
consignment that did not come off the container becomes `MISSING_AT_DAR` with a
case — never a receiving record with zero packages — and the rest of the
container carries on being booked in.

**The warehouse never sees a price.** `CHINA_WAREHOUSE` has no `finance.view`,
and the receiving screens carry no money at all. The floor is asked to measure
honestly, which is easier when measuring has no visible price attached.

**Priced in USD, collected in TZS.** An invoice pins the `ExchangeRate` row it
used when it is issued. Never re-read today's rate against an older bill.
Balances are kept in whole shillings: each payment stores `baseCurrencyAmount`
at its own rate and `lib/invoice-balance.ts` compares that with the bill in
shillings. `lib/currency.ts` is the only place money changes currency (Decimal,
rounded once: USD to the cent, TZS to the shilling). Never add a USD column to a
TZS column. `npm test` covers the arithmetic.

**An invoice keeps the accounts it was issued with.** Issuing writes the live
collection accounts to `Invoice.paymentSnapshot`, and the invoice page and PDF
print that copy (`lib/invoice-accounts.ts`). Only drafts and bills issued before
the copy existed print today's accounts. Editing an account never redraws a bill
a customer is holding.

**Storage charges itself; a person only takes it off.** By the owner's decision
every issued bill past the free days carries ONE "Storage" line — days beyond
the free ones at the rate on `CompanySetting` — and that line grows a day at a
time until handover. `lib/storage-charge.ts` is the only thing that writes it:
nightly just after Dar midnight (`/api/cron/storage-charge`), again when a bill
is issued, and again at the counter before a handover, so the release check
reads today's figure. It updates the one line rather than adding another, and a
line already at today's figure is left alone. The clock starts when the
container is marked arrived and stops at handover; a draft picks storage up on
the day it is issued. A bill paid before storage landed keeps its due date as
"on collection" rather than turning overdue. Finance takes it off with a reason
(`storageWaivedAt`), one press covering every ticked bill on the payment screen,
and a waived bill is never charged again until somebody puts it back by hand.
Customers are told once, the morning their free days end (`/api/cron/storage`),
and never again per day.

**VAT is on `CompanySetting`, not in code.** A tax rate changes by law, not by
deploy.

**A customer on the books opens their own portal login by phone number.**
Register asks for the phone first (`lib/actions/customer-access.ts`). A number
on the books with no login takes only an email and a password, and the login is
attached to THAT customer — one live customer per phone, one login per
customer, so nobody is registered twice; Support is told and it is audited, by
the owner's decision in place of a code. The plain register form only ever
creates a new customer. Forgot password is never phone-only: it needs a 6-digit
code from the office (`customer.activate` — Support and the manager),
stored as a hash, good once for 15 minutes and dead after five guesses
(`lib/customer-activation.ts`).

**The owner watches and administers; the manager supervises; the desks do the
work.** ADMIN (the Managing Director) and MANAGER (the Director) hold every `*.view`
permission and none of `DAILY_WORK` in `lib/rbac.ts` — receiving, scanning,
loading and sending containers, releasing cargo, recording and verifying
payments, billing, preparing payroll, answering customers. Those belong to
Foshan, Dar, Finance and Support, unchanged. The manager alone keeps the
management-level corrections and decisions (confirming prices and discounts,
correcting a consignment or CBM, closing a container, deleting cargo or a
customer, assigning and closing cases); ADMIN keeps staff, settings,
warehouses, website, exchange rate and the expense and payroll sign-off, and
reads the audit trail. Closing a sailing does not do the floor's part of it: a
consignment that never came off is reported missing by Dar, and one going onto
a box still loading is loaded by Foshan. A page that only *shows* progress must
be gated on a view permission, never on a desk's action. To do a desk's job,
work as the person who holds it.

**The customer gate is `customerId` from the session.** Never an id from a URL,
a form field or a request body. Changing a number in an address bar is the whole
attack, and the only defence that works is never reading the number.

**Release is computed, not asserted.** No permission grants "this may go" —
`release.execute` is only the authority to act on the answer. A warehouse never
releases on a screenshot, a phone call or a customer's word.

**Document numbers come from `Counter`, inside the caller's transaction.**
Never from the bare prisma singleton.

**Sender ≠ receiver.** Cargo has both. The receiver is invoiced and may collect.
Releasing to the sender is releasing to the wrong person.

**Every state change is appended** — `CargoStatusHistory`, `ContainerEvent`,
`ExceptionEvent`, `FieldChange`, `AuditLog`. None of those is ever updated or
deleted.

## Phone: full screen, like an app (owner, 9 Nov 2026)

- The page runs edge to edge (`viewportFit: "cover"` in `app/layout.tsx`).
  Anything fixed or sticky at the top or bottom pads itself with
  `env(safe-area-inset-*)`. The home-screen app runs under the status bar
  (`black-translucent`); `.status-strip` in `globals.css` keeps the clock
  readable, and the sign-in and register scenes (`data-login-scene`) run under
  it themselves.
- The phone's bar colour follows the look the person chose in BlueWave, not
  only the phone's setting: `components/theme-color.tsx`. The sign-in scene,
  the website (`data-site`) and the check page set their own navy. Colours
  there, in each route's `viewport` and in `globals.css` move together.
- Sign-in, on every screen (owner, 2 Dec 2026, like ZELab): one centred column
  — the logo, one line, "Sign in →" and "Create account" as plain words — over
  the scene, each word opening its own plain card as a pop-up
  (`app/login/login-gate.tsx`); Create account is the phone-first register flow
  (`PortalAccess`). The cards stay clean: no edge light, shine or glint. The
  scene is a looping 3D film of BlueWave's route at night, the camera moving
  between the two ports: the Foshan warehouse (China's flag, loading, cranes
  loading a ship) across the water from the Dar es Salaam warehouse
  (Tanzania's flag, unloading, customers collecting), ships between:
  `scripts/scene/world.py`
  renders `public/scene/{landscape,portrait}{,-poster}.webp` with the small
  renderer copied from ZELab (`scripts/scene/r3d.py`, Python + Pillow);
  `app/login/scene-film.tsx` shows the poster at once and the film only on a
  good line and without reduced motion. "Get the full-screen app" (`components/install-app.tsx`) shows
  how to add it to the home screen in the words of the browser in use (Safari,
  Chrome, Samsung, Huawei, WeChat/WhatsApp). On Android it is one tap ("Install
  the app"): a small script in `app/layout.tsx`'s head keeps Chrome's install
  offer (`window.__scInstall`) before the page's code loads. It opens by itself
  ~1.5s after a phone opens the sign-in page, the staff app or the portal, on
  every visit until installed (closing it is remembered in sessionStorage for
  that visit only), never on a computer, and sits in the person's menu as "App".
- `htmlLimitedBots: /.*/` in `next.config.mjs` keeps every page's metadata in
  the `<head>`. Without it Next sends it inside the body to ordinary browsers,
  Chrome never finds the manifest (no install offer at all) and an iPhone
  ignores its home-screen tags. iPhone launch pictures: `scripts/make-splash.mjs`.
- Fields are 16px on a phone so an iPhone never zooms into them; bottom tabs
  carry one word each.
- Homes look like the owner's ZELab system (owner, 16 Nov 2026): "Mambo vipi?"
  greeting banner (`components/app/greeting-banner.tsx`), the attention list as
  one line per item with a dot (`attention-center.tsx`, no heading over it),
  short plain cards (`kpi-card.tsx`, `money-tile.tsx`, `stat-tile.tsx`: no
  tinted wash, colour on the small round icon only), no shortcut icon row on a
  phone. The bottom bar has five real pages per desk and no "Menu" tab — the ☰
  in the top bar opens the menu (`mobile-tabbar.tsx`).

## "by Nino" credit (owner, 30 Nov 2026)

The sign-in page's foot, "Sea Cargo System by Nino ↗", links to Nino's
portfolio, https://www.casynino.com, in a new tab (`rel="noopener noreferrer"`).
The address lives in one place, `lib/nino-url.mjs` (`DEVELOPER_URL`). The old
in-app portfolio page (`/nino`, its pictures in `public/nino`) is gone: `/nino`
and anything under it redirect permanently to the portfolio (`next.config.mjs`),
and no file in the project may name another company (`tests/identity.test.ts`).

## Language

Every user-facing string goes through `t(locale, "English")`. English is the key;
`lib/i18n.ts` carries the Chinese for the Foshan floor, which opens in Chinese
(`defaultLocaleForRole`) and can switch at any time. Status keys, references,
numbers and money are never translated. Cargo descriptions keep their original
and show a translation beside it (`lib/locale.ts` `pickText`), so the words a
customer disputes are never lost. `npx tsx scripts/i18n-missing.ts` lists
strings still without Chinese.

## Comments

Comments explain constraints the code cannot show — why a guard exists, what
broke without it. Match the surrounding voice. Never write "fixed", "audit", or
reference a task.

## Verifying

Local Postgres (`bluewave`, demo data in `bluewave_test` — see docs/TESTING.md), dev server on `npx next dev -p 3188`. Drive the
real forms in a browser rather than trusting that it compiles. Seeded staff are
`<desk>@bluewavecargo.co.tz` with `SEED_ADMIN_PASSWORD` from `.env`:
`admin`, `manager`, `support`, `china`, `dar`, `finance`.
