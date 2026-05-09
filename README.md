# BeKind — Healthcare Transparency Platform

> Compare MRI, CT Scan, X-ray prices, book doctor appointments, and access emergency hospital services across Delhi NCR.

## Features

- **Hospital Finder** — 15 real Delhi NCR hospitals with live open/closed status, filters by service, type, distance, and price
- **Doctor Profiles** — 10 specialists with full education history, experience, awards, and certifications
- **Booking Flow** — 3-step appointment wizard with slot selection, patient details, and payment
- **First-Time Discount** — 15% off popup for new users (code: `FIRSTCARE`)
- **PDF Downloads** — Branded appointment letter and payment receipt (jsPDF)
- **Emergency Finder** — High-priority nearest hospitals with national emergency numbers
- **Auth Guard** — Login/Signup required before accessing protected pages

## Tech Stack

| Layer | Technology |
|---|---|
| Frontend | Next.js 16, TypeScript, Tailwind CSS v4 |
| State | Zustand (localStorage persist) |
| PDF | jsPDF |
| Icons | Lucide React |
| Fonts | Playfair Display, DM Sans, JetBrains Mono |
| Backend | FastAPI, Python 3.11, PostgreSQL |
| Testing | pytest (627+ tests) |

## Running Locally

```bash
cd frontend
npm install
npm run dev
# → http://localhost:3000
```

## Design System

- Primary: `#1B4332` (Dark Forest Green)
- Accent: `#52B788`
- Background: `#F0FFF4`
- Logo: `beKind` — Playfair Display bold with leaf replacing the i-tittle

## License

© 2026 BeKind Healthcare. All rights reserved.
