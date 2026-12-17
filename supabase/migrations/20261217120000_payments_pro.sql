-- ORINNCO: Pro plans, Razorpay payments, certificates and college enquiries.
-- Run once in Supabase > SQL Editor. Safe to run again.
-- Plans, payments and certificates are written only by the app server (service key),
-- so a student cannot give themselves Pro or a fake certificate.

-- 1. Who has Pro, and until when
CREATE TABLE IF NOT EXISTS public.subscriptions (
    user_id UUID PRIMARY KEY REFERENCES auth.users(id) ON DELETE CASCADE,
    plan TEXT NOT NULL DEFAULT 'free' CHECK (plan IN ('free', 'pro', 'college')),
    status TEXT NOT NULL DEFAULT 'active' CHECK (status IN ('active', 'cancelled')),
    current_period_end TIMESTAMPTZ,
    institution TEXT,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
ALTER TABLE public.subscriptions ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON public.subscriptions FROM anon, authenticated;
GRANT SELECT ON public.subscriptions TO authenticated;
DROP POLICY IF EXISTS "Users read their own plan" ON public.subscriptions;
CREATE POLICY "Users read their own plan" ON public.subscriptions
FOR SELECT TO authenticated USING (user_id = auth.uid());

-- 2. Every Razorpay payment link we create
CREATE TABLE IF NOT EXISTS public.payments (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES auth.users(id) ON DELETE CASCADE,
    email TEXT,
    plan_id TEXT NOT NULL,
    amount_paise INTEGER NOT NULL CHECK (amount_paise > 0),
    payment_link_id TEXT NOT NULL UNIQUE,
    reference_id TEXT NOT NULL UNIQUE,
    short_url TEXT,
    status TEXT NOT NULL DEFAULT 'created' CHECK (status IN ('created', 'paid', 'refunded')),
    razorpay_payment_id TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    paid_at TIMESTAMPTZ
);
CREATE INDEX IF NOT EXISTS idx_payments_user ON public.payments(user_id, created_at DESC);
ALTER TABLE public.payments ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON public.payments FROM anon, authenticated;
GRANT SELECT ON public.payments TO authenticated;
DROP POLICY IF EXISTS "Users read their own payments" ON public.payments;
CREATE POLICY "Users read their own payments" ON public.payments
FOR SELECT TO authenticated USING (user_id = auth.uid());

-- 3. Certificates (checked on the public Verify tab through the server)
CREATE TABLE IF NOT EXISTS public.certificates (
    id TEXT PRIMARY KEY,
    user_id UUID NOT NULL REFERENCES auth.users(id) ON DELETE CASCADE,
    full_name TEXT NOT NULL,
    course_id TEXT NOT NULL,
    course_title TEXT NOT NULL,
    score INTEGER NOT NULL CHECK (score BETWEEN 0 AND 100),
    issued_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_certificates_user ON public.certificates(user_id);
ALTER TABLE public.certificates ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON public.certificates FROM anon, authenticated;
GRANT SELECT ON public.certificates TO authenticated;
DROP POLICY IF EXISTS "Users read their own certificates" ON public.certificates;
CREATE POLICY "Users read their own certificates" ON public.certificates
FOR SELECT TO authenticated USING (user_id = auth.uid());

-- 4. "For colleges" demo requests: anyone can send one, nobody can read them through the app.
--    You read them in Supabase > Table Editor > institution_enquiries.
CREATE TABLE IF NOT EXISTS public.institution_enquiries (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    institution TEXT NOT NULL CHECK (char_length(institution) BETWEEN 2 AND 150),
    contact_name TEXT NOT NULL CHECK (char_length(contact_name) BETWEEN 2 AND 100),
    role TEXT CHECK (char_length(role) <= 80),
    email TEXT NOT NULL CHECK (char_length(email) <= 150),
    phone TEXT CHECK (char_length(phone) <= 20),
    city TEXT CHECK (char_length(city) <= 100),
    courses TEXT CHECK (char_length(courses) <= 200),
    students INTEGER CHECK (students BETWEEN 0 AND 100000),
    message TEXT CHECK (char_length(message) <= 1500),
    status TEXT NOT NULL DEFAULT 'new',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
ALTER TABLE public.institution_enquiries ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON public.institution_enquiries FROM anon, authenticated;
GRANT INSERT (institution, contact_name, role, email, phone, city, courses, students, message)
ON public.institution_enquiries TO anon, authenticated;
DROP POLICY IF EXISTS "Anyone can send an enquiry" ON public.institution_enquiries;
CREATE POLICY "Anyone can send an enquiry" ON public.institution_enquiries
FOR INSERT TO anon, authenticated WITH CHECK (status = 'new');
