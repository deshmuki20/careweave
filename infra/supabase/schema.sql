-- ==============================================================================
-- CareWeave AI - Supabase PostgreSQL & Storage Schema
-- Run this SQL in your Supabase Project -> SQL Editor
-- ==============================================================================

-- 1. Users (mirrors auth.users / local users with RBAC role)
CREATE TABLE IF NOT EXISTS public.users (
    user_id TEXT PRIMARY KEY,
    full_name TEXT NOT NULL,
    email TEXT UNIQUE NOT NULL,
    password_hash TEXT,
    role TEXT NOT NULL DEFAULT 'patient' CHECK (role IN ('patient', 'admin')),
    phone TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 2. Health Profiles (1:1 with user)
CREATE TABLE IF NOT EXISTS public.health_profiles (
    user_id TEXT PRIMARY KEY REFERENCES public.users(user_id) ON DELETE CASCADE,
    age INTEGER CHECK (age IS NULL OR (age >= 0 AND age <= 130)),
    blood_type TEXT,
    allergies JSONB NOT NULL DEFAULT '[]'::jsonb,
    chronic_conditions JSONB NOT NULL DEFAULT '[]'::jsonb,
    current_medications JSONB NOT NULL DEFAULT '[]'::jsonb,
    medical_history_notes TEXT NOT NULL DEFAULT '',
    emergency_trigger_keyword TEXT NOT NULL DEFAULT 'CODE RED',
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 3. Medical Records (private per user)
CREATE TABLE IF NOT EXISTS public.medical_records (
    user_id TEXT NOT NULL REFERENCES public.users(user_id) ON DELETE CASCADE,
    record_id TEXT NOT NULL,
    title TEXT NOT NULL,
    record_type TEXT NOT NULL DEFAULT 'lab_report',
    file_name TEXT NOT NULL,
    file_size_bytes BIGINT NOT NULL,
    content_type TEXT NOT NULL,
    storage_key TEXT NOT NULL,
    extracted_text TEXT NOT NULL DEFAULT '',
    ai_summary TEXT NOT NULL DEFAULT '',
    terminology_explanations JSONB NOT NULL DEFAULT '[]'::jsonb,
    disclaimer TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    PRIMARY KEY (user_id, record_id)
);

-- 4. Wellness Reminders
CREATE TABLE IF NOT EXISTS public.reminders (
    user_id TEXT NOT NULL REFERENCES public.users(user_id) ON DELETE CASCADE,
    reminder_id TEXT NOT NULL,
    title TEXT NOT NULL,
    category TEXT NOT NULL DEFAULT 'wellness',
    schedule_time TEXT NOT NULL,
    notes TEXT NOT NULL DEFAULT '',
    completed BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    PRIMARY KEY (user_id, reminder_id)
);

-- 5. Sample Doctors Directory
CREATE TABLE IF NOT EXISTS public.doctors (
    doctor_id TEXT PRIMARY KEY,
    full_name TEXT NOT NULL,
    specialty TEXT NOT NULL,
    hospital_name TEXT NOT NULL,
    city TEXT NOT NULL,
    latitude DOUBLE PRECISION NOT NULL,
    longitude DOUBLE PRECISION NOT NULL,
    years_experience INTEGER NOT NULL,
    bio TEXT NOT NULL,
    languages JSONB NOT NULL DEFAULT '[]'::jsonb,
    available_slots JSONB NOT NULL DEFAULT '[]'::jsonb,
    rating DOUBLE PRECISION NOT NULL DEFAULT 4.8,
    consultation_mode TEXT NOT NULL,
    is_sample_data BOOLEAN NOT NULL DEFAULT TRUE
);

-- 6. Appointments
CREATE TABLE IF NOT EXISTS public.appointments (
    user_id TEXT NOT NULL REFERENCES public.users(user_id) ON DELETE CASCADE,
    appointment_id TEXT NOT NULL,
    doctor_id TEXT NOT NULL REFERENCES public.doctors(doctor_id),
    doctor_name TEXT NOT NULL,
    specialty TEXT NOT NULL,
    hospital_name TEXT NOT NULL,
    preferred_slot TEXT NOT NULL,
    reason TEXT NOT NULL,
    consultation_type TEXT NOT NULL CHECK (consultation_type IN ('in_person', 'telehealth')),
    share_health_summary_consent BOOLEAN NOT NULL DEFAULT FALSE,
    status TEXT NOT NULL DEFAULT 'pending' CHECK (status IN ('pending', 'confirmed', 'completed', 'cancelled')),
    notes TEXT,
    is_sample_data BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    PRIMARY KEY (user_id, appointment_id)
);

-- 7. Emergency Requests (SOS)
CREATE TABLE IF NOT EXISTS public.emergency_requests (
    user_id TEXT NOT NULL REFERENCES public.users(user_id) ON DELETE CASCADE,
    request_id TEXT NOT NULL,
    trigger_type TEXT NOT NULL,
    severity TEXT NOT NULL,
    description TEXT NOT NULL,
    user_confirmed BOOLEAN NOT NULL DEFAULT FALSE,
    location_consent BOOLEAN NOT NULL DEFAULT FALSE,
    latitude DOUBLE PRECISION,
    longitude DOUBLE PRECISION,
    location_label TEXT,
    status TEXT NOT NULL DEFAULT 'active',
    contacts_notified_count INTEGER NOT NULL DEFAULT 0,
    prototype_notice TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    PRIMARY KEY (user_id, request_id)
);

-- 8. Emergency Contacts
CREATE TABLE IF NOT EXISTS public.emergency_contacts (
    user_id TEXT NOT NULL REFERENCES public.users(user_id) ON DELETE CASCADE,
    contact_id TEXT NOT NULL,
    name TEXT NOT NULL,
    relationship TEXT NOT NULL,
    phone TEXT NOT NULL,
    notify_on_sos BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    PRIMARY KEY (user_id, contact_id)
);

-- 9. Public Healthcare Reports
CREATE TABLE IF NOT EXISTS public.healthcare_reports (
    report_id TEXT PRIMARY KEY,
    tracking_id TEXT UNIQUE NOT NULL,
    user_id TEXT NOT NULL REFERENCES public.users(user_id) ON DELETE CASCADE,
    category TEXT NOT NULL,
    facility_or_subject TEXT NOT NULL,
    description TEXT NOT NULL,
    location_consent BOOLEAN NOT NULL DEFAULT FALSE,
    location_text TEXT,
    latitude DOUBLE PRECISION,
    longitude DOUBLE PRECISION,
    evidence_file_name TEXT,
    evidence_storage_key TEXT,
    status TEXT NOT NULL DEFAULT 'submitted',
    reviewer_notes TEXT,
    reviewed_by TEXT,
    human_review_notice TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_reports_user_id ON public.healthcare_reports(user_id);

-- 10. Notifications
CREATE TABLE IF NOT EXISTS public.notifications (
    user_id TEXT NOT NULL REFERENCES public.users(user_id) ON DELETE CASCADE,
    notification_id TEXT NOT NULL,
    channel TEXT NOT NULL,
    title TEXT NOT NULL,
    message TEXT NOT NULL,
    domain TEXT NOT NULL,
    is_read BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    PRIMARY KEY (user_id, notification_id)
);

-- 11. Conversation History (LangGraph AI Orchestrator turns)
CREATE TABLE IF NOT EXISTS public.conversation_history (
    user_id TEXT NOT NULL REFERENCES public.users(user_id) ON DELETE CASCADE,
    message_id TEXT NOT NULL,
    session_id TEXT NOT NULL,
    role TEXT NOT NULL CHECK (role IN ('user', 'assistant')),
    content TEXT NOT NULL,
    routed_domain TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    PRIMARY KEY (user_id, message_id)
);
CREATE INDEX IF NOT EXISTS idx_conv_session_id ON public.conversation_history(user_id, session_id);

-- 12. Security Audit Logs (PHI-redacted)
CREATE TABLE IF NOT EXISTS public.audit_logs (
    user_id TEXT NOT NULL,
    audit_id TEXT NOT NULL,
    actor_role TEXT NOT NULL,
    action TEXT NOT NULL,
    resource_type TEXT NOT NULL,
    resource_id TEXT,
    details JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    PRIMARY KEY (user_id, audit_id)
);

-- ==============================================================================
-- Row-Level Security (Defense-in-depth when using Supabase PostgREST / Auth)
-- Note: Backend FastAPI connects using service credentials / SUPABASE_DB_URL
-- and enforces ownership & RBAC explicitly in API handlers.
-- ==============================================================================
ALTER TABLE public.users ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.health_profiles ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.medical_records ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.reminders ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.appointments ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.emergency_requests ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.emergency_contacts ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.healthcare_reports ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.notifications ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.conversation_history ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.audit_logs ENABLE ROW LEVEL SECURITY;

-- Private Storage Bucket for Medical Records & Report Evidence
INSERT INTO storage.buckets (id, name, public)
VALUES ('careweave-medical-assets', 'careweave-medical-assets', FALSE)
ON CONFLICT (id) DO NOTHING;
