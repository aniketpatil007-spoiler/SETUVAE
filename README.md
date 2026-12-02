# SETUVA — AI-Powered Recruitment Platform (MVP)

India's AI-powered recruitment marketplace connecting daily-wage workers, skilled professionals and businesses.

## What's in this MVP
- ✅ Landing page with AI match preview, job search, filters, interactive map
- ✅ Authentication (Email/Password, Server-side SMS OTP (requires Twilio Verify), Google demo) with role-based access (Worker / Employer / Admin)
- ✅ Worker dashboard with AI job recommendations + compatibility scores with reasons
- ✅ Employer dashboard: post jobs, AI job generator (natural language → structured listing), candidate discovery, shortlisting
- ✅ Job discovery with search, category/type/salary/distance filters, urgent hiring
- ✅ Application tracker pipeline: Applied → Under Review → Shortlisted → Interview → Offer → Accepted → Joined → Completed
- ✅ Real-time messaging, notifications, worker management (attendance/wages)
- ✅ AI Recruitment Assistant (chat) — job suggestions, resume generation, interview questions
- ✅ Multilingual UI (EN/HI/TE/KN/TA/MR), dark/light mode, voice search (Web Speech API)
- ✅ Admin dashboard (moderation, analytics)
- ✅ Demo data seeded in browser (localStorage) — clearly labelled as demo

## Demo Accounts
| Role | Email | Password |
|------|-------|----------|
| Worker | worker@demo.com | worker123 |
| Employer | employer@demo.com | employer123 |
| Admin | admin@demo.com | admin123 |
| SMS OTP | Valid Indian mobile | Real SMS via configured Twilio Verify; no demo code |

## Run Locally
```bash
# Option 1: Python
python3 -m http.server 8000
# Open http://localhost:8000

# Option 2: Node
npx serve .
```

## Production Roadmap (Next.js + Supabase)
See `database/schema.sql` for PostgreSQL + PostGIS schema with RLS policies.
See `backend/` for Express API example. See `.env.example` for required keys.

### Features requiring external credentials (NOT simulated as live)
- Supabase (DB + Auth + Storage + Realtime)
- Google Maps / OpenStreetMap tiles
- Firebase Cloud Messaging (push)
- Twilio / MSG91 (SMS OTP)
- Razorpay (payments)
- OpenAI / Gemini (LLM for AI assistant & resume parsing)

## Tech Stack (Recommended)
- Web: Next.js + TypeScript + Tailwind + shadcn/ui (Vercel)
- Mobile: React Native + Expo (EAS)
- Backend: Supabase (PostgreSQL + PostGIS) + Edge Functions
- AI: Configurable LLM provider + deterministic matching algorithm (skills 40%, distance 20%, salary 20%, availability 20%)

## Deployment
- Web → Vercel
- DB/Auth → Supabase
- Mobile → Expo EAS
- Repo → GitHub

## Compliance
- No recruitment fees charged to workers
- Transparent salary display, job reporting, verification, audit logs
- AI assists decisions — never auto-rejects/hires (human review required)

## Real SMS verification
The preview must run with `python3 backend/preview_server.py`, not `http.server`.
Set `TWILIO_ACCOUNT_SID`, `TWILIO_AUTH_TOKEN`, `TWILIO_VERIFY_SERVICE_SID` in the server environment before starting. The Python server does not auto-load .env files. Never put secrets in browser code, chat, Git or NEXT_PUBLIC variables.
Create a Twilio Verify service, enable India SMS delivery and meet your provider's India regulatory requirements. Trial accounts may only message verified recipients. SMS delivery is chargeable and not guaranteed.
Use Send SMS OTP, then enter the actual six-digit SMS code. No fixed codes or demo bypass are accepted. Without credentials the server returns 503 and explicitly states that no SMS was sent.
The server validates +91 numbers, uses provider-side verification, short-lived HttpOnly challenge cookies, attempt limits and resend cooldown. Phone verification does not make the rest of this localStorage marketplace production-secure. Before public launch add persistent server-side user sessions and authorization, shared durable rate limiting, TLS, monitoring, consent/privacy handling and backend persistence.
