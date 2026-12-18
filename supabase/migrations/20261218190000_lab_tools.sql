-- ORINNCO Research: Laboratory Tools
-- 1. lab_results: virtual test results a student chooses to save (private to each user)
-- 2. equipment_enquiries: buy / quote requests and supplier listing requests from the
--    Laboratory Equipment Directory. Anyone can send one; only the admin (service key) reads them.

CREATE TABLE IF NOT EXISTS public.lab_results (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL DEFAULT auth.uid() REFERENCES auth.users(id) ON DELETE CASCADE,
    machine_id TEXT NOT NULL CHECK (char_length(machine_id) <= 80),
    machine_name TEXT NOT NULL CHECK (char_length(machine_name) <= 120),
    sample TEXT CHECK (char_length(sample) <= 200),
    settings JSONB NOT NULL DEFAULT '{}'::jsonb,
    headline TEXT CHECK (char_length(headline) <= 300),
    verdict TEXT CHECK (char_length(verdict) <= 500),
    metrics JSONB NOT NULL DEFAULT '[]'::jsonb,
    result_table JSONB NOT NULL DEFAULT '[]'::jsonb,
    notes JSONB NOT NULL DEFAULT '[]'::jsonb,
    title TEXT CHECK (char_length(title) <= 150),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_lab_results_user ON public.lab_results(user_id, created_at DESC);

ALTER TABLE public.lab_results ENABLE ROW LEVEL SECURITY;
GRANT SELECT, INSERT, DELETE ON public.lab_results TO authenticated;

DROP POLICY IF EXISTS "Users manage their own lab results" ON public.lab_results;
CREATE POLICY "Users manage their own lab results"
ON public.lab_results
FOR ALL TO authenticated
USING (user_id = auth.uid())
WITH CHECK (user_id = auth.uid());


CREATE TABLE IF NOT EXISTS public.equipment_enquiries (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    kind TEXT NOT NULL DEFAULT 'buyer' CHECK (kind IN ('buyer', 'supplier')),
    machine_id TEXT CHECK (char_length(machine_id) <= 80),
    machine_name TEXT CHECK (char_length(machine_name) <= 120),
    contact_name TEXT NOT NULL CHECK (char_length(contact_name) BETWEEN 2 AND 100),
    email TEXT NOT NULL CHECK (char_length(email) <= 150),
    phone TEXT CHECK (char_length(phone) <= 20),
    organisation TEXT CHECK (char_length(organisation) <= 150),
    city TEXT CHECK (char_length(city) <= 100),
    quantity INTEGER CHECK (quantity BETWEEN 0 AND 100000),
    message TEXT CHECK (char_length(message) <= 1500),
    status TEXT NOT NULL DEFAULT 'new',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

ALTER TABLE public.equipment_enquiries ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON public.equipment_enquiries FROM anon, authenticated;
GRANT INSERT (kind, machine_id, machine_name, contact_name, email, phone, organisation, city, quantity, message)
ON public.equipment_enquiries TO anon, authenticated;

DROP POLICY IF EXISTS "Anyone can send an equipment enquiry" ON public.equipment_enquiries;
CREATE POLICY "Anyone can send an equipment enquiry" ON public.equipment_enquiries
FOR INSERT TO anon, authenticated WITH CHECK (status = 'new');
