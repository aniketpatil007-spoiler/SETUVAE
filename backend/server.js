// SETUVA — Express API (example, connect to Supabase)
// npm install express cors @supabase/supabase-js dotenv
require('dotenv').config();
const express = require('express');
const cors = require('cors');
const { createClient } = require('@supabase/supabase-js');

const app = express();
app.use(cors());
app.use(express.json());

const supabase = createClient(process.env.NEXT_PUBLIC_SUPABASE_URL, process.env.SUPABASE_SERVICE_ROLE_KEY);

// Health
app.get('/api/health', (req, res) => res.json({ ok: true, service: 'SETUVA API' }));

// Jobs list with filters
app.get('/api/jobs', async (req, res) => {
  const { city, category, type, q } = req.query;
  let query = supabase.from('job_requirements').select('*').eq('is_active', true).order('created_at', { ascending: false }).limit(50);
  if (city) query = query.eq('city', city);
  if (category) query = query.eq('category', category);
  if (type) query = query.eq('type', type);
  if (q) query = query.ilike('title', `%${q}%`);
  const { data, error } = await query;
  if (error) return res.status(500).json({ error: error.message });
  res.json(data);
});

// Nearby jobs (PostGIS via RPC — create function in Supabase SQL editor)
// select * from nearby_jobs(lat, lng, radius_meters)
app.get('/api/jobs/nearby', async (req, res) => {
  const { lat, lng, radius = 25000 } = req.query;
  const { data, error } = await supabase.rpc('nearby_jobs', { lat: parseFloat(lat), lng: parseFloat(lng), radius_meters: parseInt(radius) });
  if (error) return res.status(500).json({ error: error.message, hint: 'Create nearby_jobs RPC in Supabase (see schema.sql)' });
  res.json(data);
});

// Matching algorithm (deterministic, explainable — AI assists, never auto-rejects)
function computeMatch(job, worker) {
  const jobSkills = (job.required_skills || []).map(s => s.toLowerCase());
  const wSkills = (worker.skills || []).map(s => s.toLowerCase());
  const overlap = jobSkills.filter(s => wSkills.some(w => w.includes(s.split(' ')[0]) || s.includes(w.split(' ')[0]))).length;
  const skillScore = jobSkills.length ? Math.round((overlap / jobSkills.length) * 100) : 70;
  const distScore = 85; // replace with PostGIS distance in production
  const salScore = parseFloat(job.salary) >= parseFloat(worker.expected_wage || 0) ? 90 : 60;
  const availScore = worker.availability === 'Available Now' ? 95 : 70;
  const total = Math.round(skillScore * 0.4 + distScore * 0.2 + salScore * 0.2 + availScore * 0.2);
  return { total, breakdown: { skillScore, distScore, salScore, availScore }, overlap };
}

app.post('/api/match', async (req, res) => {
  const { job_id, worker_id } = req.body;
  const { data: job } = await supabase.from('job_requirements').select('*').eq('id', job_id).single();
  const { data: wp } = await supabase.from('worker_profiles').select('*').eq('user_id', worker_id).single();
  if (!job || !wp) return res.status(404).json({ error: 'Job or worker profile not found' });
  const result = computeMatch(job, wp);
  await supabase.from('candidate_matches').insert({ job_id, worker_id, score: result.total, breakdown: result.breakdown });
  res.json(result);
});

// Apply
app.post('/api/apply', async (req, res) => {
  const { job_id, worker_id } = req.body;
  const { data, error } = await supabase.from('job_applications').insert({ job_id, worker_id, status: 'Applied' }).select().single();
  if (error) return res.status(400).json({ error: error.message });
  res.json(data);
});

// AI Job Generator (LLM — requires OPENAI_API_KEY or GEMINI_API_KEY)
app.post('/api/ai/generate-job', async (req, res) => {
  const { text } = req.body;
  if (!process.env.OPENAI_API_KEY) return res.status(501).json({ error: 'LLM not configured. Set OPENAI_API_KEY in .env' });
  // TODO: call OpenAI with structured output prompt (title, vacancies, skills, salary, city...)
  res.json({ error: 'Connect your LLM provider here — see README' });
});

const PORT = process.env.PORT || 4000;
app.listen(PORT, () => console.log(`SETUVA API on :${PORT}`));
