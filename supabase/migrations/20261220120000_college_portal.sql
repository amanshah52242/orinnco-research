-- ORINNCO: College portal (colleges with Premium, their two admins, students,
-- homework / classwork, submissions and student activity).
-- Run once in Supabase > SQL Editor after 20261218120000_admin_controls.sql. Safe to run again.
--
-- Every table here is read and written only by the app server (service key). The app checks
-- who may see what: the owner sees every college; a college's two admins (Dean + HOD or Lab
-- instructor) see only their own college; a student sees only their own tasks.

-- 1. Colleges that bought (or were given) the college plan
CREATE TABLE IF NOT EXISTS public.colleges (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name TEXT NOT NULL CHECK (char_length(name) BETWEEN 2 AND 150),
    tier TEXT NOT NULL DEFAULT 'department' CHECK (tier IN ('department', 'campus', 'custom')),
    seat_limit INTEGER NOT NULL DEFAULT 100 CHECK (seat_limit BETWEEN 1 AND 100000),
    valid_until TIMESTAMPTZ NOT NULL,
    join_code TEXT NOT NULL UNIQUE CHECK (char_length(join_code) BETWEEN 6 AND 20),
    status TEXT NOT NULL DEFAULT 'active' CHECK (status IN ('active', 'paused')),
    city TEXT CHECK (char_length(city) <= 100),
    note TEXT CHECK (char_length(note) <= 1000),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 2. People in a college. role: dean / hod / lab_instructor (the two admins) or student.
--    Students must have a roll number (the app asks for it when they are added or join).
--    user_id is empty until an invited email signs up or logs in (then the app fills it in).
--    One email belongs to one college only.
CREATE TABLE IF NOT EXISTS public.college_members (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    college_id UUID NOT NULL REFERENCES public.colleges(id) ON DELETE CASCADE,
    user_id UUID REFERENCES auth.users(id) ON DELETE SET NULL,
    email TEXT NOT NULL CHECK (char_length(email) BETWEEN 3 AND 150),
    full_name TEXT CHECK (char_length(full_name) <= 120),
    role TEXT NOT NULL DEFAULT 'student' CHECK (role IN ('dean', 'hod', 'lab_instructor', 'student')),
    roll_no TEXT CHECK (char_length(roll_no) <= 40),
    class_name TEXT CHECK (char_length(class_name) <= 80),
    added_by TEXT CHECK (char_length(added_by) <= 150),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
ALTER TABLE public.college_members ADD COLUMN IF NOT EXISTS roll_no TEXT;
CREATE UNIQUE INDEX IF NOT EXISTS uq_college_members_email ON public.college_members (lower(email));
-- Every student has a roll number, unique inside their college
CREATE UNIQUE INDEX IF NOT EXISTS uq_college_members_roll ON public.college_members (college_id, lower(roll_no))
    WHERE roll_no IS NOT NULL;
CREATE INDEX IF NOT EXISTS idx_college_members_college ON public.college_members (college_id, role);
CREATE INDEX IF NOT EXISTS idx_college_members_user ON public.college_members (user_id);
-- At most one Dean and one second admin (HOD or Lab instructor) per college
CREATE UNIQUE INDEX IF NOT EXISTS uq_college_dean ON public.college_members (college_id) WHERE role = 'dean';
CREATE UNIQUE INDEX IF NOT EXISTS uq_college_second_admin ON public.college_members (college_id)
    WHERE role IN ('hod', 'lab_instructor');

-- 3. Homework and classwork given by a college admin
CREATE TABLE IF NOT EXISTS public.college_assignments (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    college_id UUID NOT NULL REFERENCES public.colleges(id) ON DELETE CASCADE,
    kind TEXT NOT NULL DEFAULT 'homework' CHECK (kind IN ('homework', 'classwork')),
    title TEXT NOT NULL CHECK (char_length(title) BETWEEN 2 AND 150),
    instructions TEXT CHECK (char_length(instructions) <= 3000),
    machine_id TEXT CHECK (char_length(machine_id) <= 80),
    machine_name TEXT CHECK (char_length(machine_name) <= 120),
    class_name TEXT CHECK (char_length(class_name) <= 80),
    due_at TIMESTAMPTZ,
    status TEXT NOT NULL DEFAULT 'open' CHECK (status IN ('open', 'closed')),
    created_by TEXT CHECK (char_length(created_by) <= 150),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_college_assignments_college ON public.college_assignments (college_id, created_at DESC);

-- 4. A student's answer to an assignment: the machine test result made by the app, and/or a note
CREATE TABLE IF NOT EXISTS public.assignment_submissions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    assignment_id UUID NOT NULL REFERENCES public.college_assignments(id) ON DELETE CASCADE,
    college_id UUID NOT NULL REFERENCES public.colleges(id) ON DELETE CASCADE,
    user_id UUID NOT NULL REFERENCES auth.users(id) ON DELETE CASCADE,
    machine_id TEXT CHECK (char_length(machine_id) <= 80),
    test_name TEXT CHECK (char_length(test_name) <= 150),
    sample TEXT CHECK (char_length(sample) <= 200),
    settings JSONB NOT NULL DEFAULT '{}'::jsonb,
    headline TEXT CHECK (char_length(headline) <= 300),
    verdict_level TEXT CHECK (char_length(verdict_level) <= 20),
    verdict TEXT CHECK (char_length(verdict) <= 500),
    metrics JSONB NOT NULL DEFAULT '[]'::jsonb,
    note TEXT CHECK (char_length(note) <= 3000),
    feedback TEXT CHECK (char_length(feedback) <= 2000),
    grade TEXT CHECK (char_length(grade) <= 20),
    submitted_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    reviewed_at TIMESTAMPTZ,
    UNIQUE (assignment_id, user_id)
);
CREATE INDEX IF NOT EXISTS idx_assignment_submissions_college ON public.assignment_submissions (college_id, submitted_at DESC);

-- 5. What each user did in the app (machine opened, test run, result saved, certificate ...)
CREATE TABLE IF NOT EXISTS public.user_activity (
    id BIGSERIAL PRIMARY KEY,
    user_id UUID NOT NULL REFERENCES auth.users(id) ON DELETE CASCADE,
    college_id UUID REFERENCES public.colleges(id) ON DELETE SET NULL,
    kind TEXT NOT NULL CHECK (char_length(kind) <= 40),
    machine_id TEXT CHECK (char_length(machine_id) <= 80),
    detail TEXT CHECK (char_length(detail) <= 300),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_user_activity_user ON public.user_activity (user_id, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_user_activity_college ON public.user_activity (college_id, created_at DESC);

-- Only the app server (service key) may touch these tables.
ALTER TABLE public.colleges ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.college_members ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.college_assignments ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.assignment_submissions ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.user_activity ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON public.colleges, public.college_members, public.college_assignments,
    public.assignment_submissions, public.user_activity FROM anon, authenticated;
REVOKE ALL ON SEQUENCE public.user_activity_id_seq FROM anon, authenticated;

-- Students and admins get Premium through their college: subscriptions.plan = 'college',
-- subscriptions.source = 'college' (the column comes from 20261218120000_admin_controls.sql).
ALTER TABLE public.subscriptions ADD COLUMN IF NOT EXISTS source TEXT;
ALTER TABLE public.subscriptions ADD COLUMN IF NOT EXISTS note TEXT;
