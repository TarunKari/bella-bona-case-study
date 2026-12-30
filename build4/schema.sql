-- Leads from the calculator. n8n fetches rows with status 'new' and sets them to 'synced'.
CREATE TABLE IF NOT EXISTS leads (
  id TEXT PRIMARY KEY,
  created_at TEXT NOT NULL,
  name TEXT NOT NULL,
  company TEXT NOT NULL,
  email TEXT NOT NULL,
  headcount INTEGER NOT NULL,
  city TEXT,
  calc TEXT,                 -- inputs and results of the calculator, JSON
  utm_source TEXT, utm_campaign TEXT, utm_content TEXT,   -- utm_content = creative ID from Build 3
  consent_result INTEGER NOT NULL,
  consent_contact INTEGER NOT NULL,
  ip_hash TEXT,
  status TEXT NOT NULL DEFAULT 'new',   -- new -> claimed (n8n fetched it) -> synced (in the CRM)
  claimed_at TEXT
);
CREATE INDEX IF NOT EXISTS leads_status ON leads(status);
CREATE INDEX IF NOT EXISTS leads_ip ON leads(ip_hash, created_at);
