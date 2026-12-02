-- SETUVA — PostgreSQL + PostGIS Schema (Supabase)
-- Enable extensions
create extension if not exists "postgis";
create extension if not exists "pgcrypto";
create extension if not exists "unaccent";

-- ============ ENUMS ============
create type user_role as enum ('worker','employer','admin');
create type job_type as enum ('Daily Wage','Full-time','Part-time','Contract','Freelance');
create type app_status as enum ('Applied','Under Review','Shortlisted','Interview','Offer','Accepted','Joined','Completed','Rejected');
create type urgency as enum ('normal','urgent');
create type verify_status as enum ('pending','verified','rejected');

-- ============ USERS ============
create table users (
  id uuid primary key default gen_random_uuid(),
  email text unique,
  phone text unique,
  password_hash text,
  role user_role not null,
  full_name text not null,
  avatar_url text,
  city text,
  state text,
  location geography(Point,4326),
  is_verified boolean default false,
  is_active boolean default true,
  created_at timestamptz default now(),
  updated_at timestamptz default now()
);

create table worker_profiles (
  id uuid primary key default gen_random_uuid(),
  user_id uuid references users(id) on delete cascade unique,
  skills text[] default '{}',
  certifications text[] default '{}',
  experience_years int default 0,
  expected_wage numeric,
  wage_type text default 'per day',
  availability text default 'Available Now',
  preferred_hours text,
  preferred_categories text[] default '{}',
  languages text[] default '{}',
  willing_to_relocate boolean default false,
  resume_url text,
  portfolio_url text,
  education text,
  profile_completion int default 0,
  created_at timestamptz default now()
);

create table employer_profiles (
  id uuid primary key default gen_random_uuid(),
  user_id uuid references users(id) on delete cascade unique,
  company_name text,
  business_type text,
  gst_number text,
  business_address text,
  verification_status verify_status default 'pending',
  subscription_plan text default 'free',
  created_at timestamptz default now()
);

create table companies (
  id uuid primary key default gen_random_uuid(),
  employer_id uuid references users(id),
  name text not null,
  industry text,
  logo_url text,
  verified boolean default false,
  created_at timestamptz default now()
);

create table skills (
  id uuid primary key default gen_random_uuid(),
  name text unique not null,
  category text
);

-- ============ JOBS ============
create table job_requirements (
  id uuid primary key default gen_random_uuid(),
  employer_id uuid references users(id),
  company_id uuid references companies(id),
  title text not null,
  category text,
  type job_type default 'Daily Wage',
  vacancies int default 1,
  filled int default 0,
  required_skills text[] default '{}',
  experience_required text default 'Fresher OK',
  salary numeric not null,
  salary_type text default 'per day',
  city text,
  state text,
  location geography(Point,4326),
  working_hours text,
  duration text,
  joining_date date,
  responsibilities text,
  benefits text,
  urgency urgency default 'normal',
  is_featured boolean default false,
  is_active boolean default true,
  is_flagged boolean default false,
  created_at timestamptz default now()
);

create table job_applications (
  id uuid primary key default gen_random_uuid(),
  job_id uuid references job_requirements(id) on delete cascade,
  worker_id uuid references users(id),
  status app_status default 'Applied',
  match_score int,
  match_reasons jsonb default '{}',
  applied_at timestamptz default now(),
  unique(job_id, worker_id)
);

create table candidate_matches (
  id uuid primary key default gen_random_uuid(),
  job_id uuid references job_requirements(id),
  worker_id uuid references users(id),
  score int,
  breakdown jsonb,
  created_at timestamptz default now()
);

create table interviews (
  id uuid primary key default gen_random_uuid(),
  application_id uuid references job_applications(id),
  scheduled_at timestamptz,
  mode text default 'offline',
  location text,
  status text default 'scheduled',
  created_at timestamptz default now()
);

create table employment_contracts (
  id uuid primary key default gen_random_uuid(),
  application_id uuid references job_applications(id),
  start_date date, end_date date,
  agreed_wage numeric,
  terms text,
  created_at timestamptz default now()
);

create table attendance (
  id uuid primary key default gen_random_uuid(),
  worker_id uuid references users(id),
  employer_id uuid references users(id),
  date date not null,
  check_in timestamptz, check_out timestamptz,
  status text default 'Present',
  created_at timestamptz default now()
);

create table wage_records (
  id uuid primary key default gen_random_uuid(),
  worker_id uuid references users(id),
  employer_id uuid references users(id),
  amount numeric not null,
  period text,
  status text default 'pending',
  paid_at timestamptz,
  created_at timestamptz default now()
);

-- ============ COMMUNICATION ============
create table messages (
  id uuid primary key default gen_random_uuid(),
  sender_id uuid references users(id),
  receiver_id uuid references users(id),
  job_id uuid references job_requirements(id),
  body text not null,
  attachment_url text,
  is_read boolean default false,
  created_at timestamptz default now()
);

create table notifications (
  id uuid primary key default gen_random_uuid(),
  user_id uuid references users(id),
  title text, body text,
  type text, is_read boolean default false,
  created_at timestamptz default now()
);

create table reviews (
  id uuid primary key default gen_random_uuid(),
  reviewer_id uuid references users(id),
  reviewee_id uuid references users(id),
  job_id uuid references job_requirements(id),
  rating int check (rating between 1 and 5),
  comment text,
  is_moderated boolean default false,
  created_at timestamptz default now()
);

create table verification_records (
  id uuid primary key default gen_random_uuid(),
  user_id uuid references users(id),
  doc_type text, doc_url text,
  status verify_status default 'pending',
  reviewed_by uuid references users(id),
  created_at timestamptz default now()
);

create table complaints (
  id uuid primary key default gen_random_uuid(),
  reporter_id uuid references users(id),
  target_type text, target_id uuid,
  reason text, details text,
  status text default 'open',
  created_at timestamptz default now()
);

create table subscriptions (
  id uuid primary key default gen_random_uuid(),
  user_id uuid references users(id),
  plan text, amount numeric,
  status text default 'active',
  expires_at timestamptz,
  created_at timestamptz default now()
);

create table audit_logs (
  id uuid primary key default gen_random_uuid(),
  user_id uuid references users(id),
  action text, entity text, entity_id uuid,
  metadata jsonb default '{}',
  created_at timestamptz default now()
);

-- ============ INDEXES (incl. PostGIS) ============
create index idx_jobs_location on job_requirements using gist(location);
create index idx_jobs_city on job_requirements(city);
create index idx_jobs_category on job_requirements(category);
create index idx_jobs_urgency on job_requirements(urgency) where urgency='urgent';
create index idx_apps_worker on job_applications(worker_id);
create index idx_apps_job on job_applications(job_id);
create index idx_users_location on users using gist(location);
create index idx_worker_skills on worker_profiles using gin(skills);
create index idx_jobs_skills on job_requirements using gin(required_skills);

-- Example nearby query (PostGIS):
-- select * from job_requirements where ST_DWithin(location, ST_MakePoint(80.27,16.30)::geography, 25000);

-- ============ ROW LEVEL SECURITY (enable in Supabase) ============
alter table users enable row level security;
alter table job_requirements enable row level security;
alter table job_applications enable row level security;
-- Policies: users see own data; jobs are public-read; applications visible to owner + employer
create policy "jobs public read" on job_requirements for select using (is_active=true);
create policy "users own data" on users for all using (auth.uid()=id);
