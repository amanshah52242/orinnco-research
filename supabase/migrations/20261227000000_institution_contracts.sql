-- ORINNCO Institutional Partnership: agreements for 1, 2 or 3 years. Run once in Supabase > SQL Editor,
-- BEFORE the app version that uses it goes live. Safe to run again. Nothing is deleted.
--
-- One new table only. Payments stay in college_plan_orders, and the live workspace stays in
-- colleges / college_members, so the College portal keeps working exactly as before.
-- Only the app server (service key) can read or write agreements.

CREATE SEQUENCE IF NOT EXISTS public.institution_contract_no_seq;

CREATE TABLE IF NOT EXISTS public.institution_contracts (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    contract_no TEXT NOT NULL UNIQUE DEFAULT ('ORN-INST-' || to_char(NOW() AT TIME ZONE 'Asia/Kolkata', 'YYYY') || '-'
                                              || to_char(nextval('public.institution_contract_no_seq'), 'FM0000')),
    partner_id TEXT NOT NULL UNIQUE CHECK (partner_id ~ '^ORN-P-[0-9A-F]{8}$'),   -- on the partner certificate
    kind TEXT NOT NULL DEFAULT 'agreement' CHECK (kind IN ('agreement', 'pilot')),
    access_token TEXT NOT NULL UNIQUE CHECK (char_length(access_token) >= 32),
    status TEXT NOT NULL DEFAULT 'submitted'
        CHECK (status IN ('submitted', 'approved', 'signed', 'active', 'rejected', 'cancelled')),
    institution_name TEXT NOT NULL CHECK (char_length(institution_name) BETWEEN 2 AND 150),
    institution_type TEXT NOT NULL CHECK (char_length(institution_type) <= 40),
    contact_name TEXT NOT NULL CHECK (char_length(contact_name) BETWEEN 2 AND 100),
    designation TEXT NOT NULL CHECK (char_length(designation) BETWEEN 2 AND 100),
    contact_email TEXT NOT NULL CHECK (char_length(contact_email) BETWEEN 5 AND 150),
    phone TEXT CHECK (char_length(phone) <= 30),
    city TEXT CHECK (char_length(city) <= 100),
    scope TEXT NOT NULL DEFAULT 'all' CHECK (scope IN ('all', 'departments')),
    campuses JSONB NOT NULL DEFAULT '[]'::jsonb,        -- other campuses: name, seats, admin_name, admin_email
    departments TEXT CHECK (char_length(departments) <= 500),
    message TEXT CHECK (char_length(message) <= 1000),
    admin_name TEXT NOT NULL CHECK (char_length(admin_name) BETWEEN 2 AND 120),
    admin_email TEXT NOT NULL CHECK (char_length(admin_email) BETWEEN 5 AND 150),
    seats INTEGER NOT NULL CHECK (seats BETWEEN 1 AND 100000),
    added_seats INTEGER NOT NULL DEFAULT 0 CHECK (added_seats >= 0),   -- bought later; seats stays as accepted
    duration_years INTEGER NOT NULL CHECK (duration_years BETWEEN 1 AND 3),
    payment_model TEXT NOT NULL CHECK (payment_model IN ('annual', 'advance')),
    start_date DATE,
    country TEXT NOT NULL DEFAULT 'IN',
    currency TEXT NOT NULL DEFAULT 'INR',
    list_rate NUMERIC NOT NULL CHECK (list_rate > 0),
    rate NUMERIC NOT NULL CHECK (rate > 0),
    discount_percent NUMERIC NOT NULL DEFAULT 0 CHECK (discount_percent BETWEEN 0 AND 90),
    tax_percent NUMERIC NOT NULL DEFAULT 0 CHECK (tax_percent BETWEEN 0 AND 50),
    terms_version TEXT NOT NULL,
    approved_at TIMESTAMPTZ,
    approved_by TEXT,
    signatory_name TEXT CHECK (char_length(signatory_name) <= 120),
    signatory_designation TEXT CHECK (char_length(signatory_designation) <= 120),
    signed_at TIMESTAMPTZ,
    college_id UUID REFERENCES public.colleges(id) ON DELETE SET NULL,
    years_paid INTEGER NOT NULL DEFAULT 0,
    starts_at TIMESTAMPTZ,
    paid_until TIMESTAMPTZ,
    reminder_key TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_institution_contracts_created ON public.institution_contracts (created_at DESC);
CREATE INDEX IF NOT EXISTS idx_institution_contracts_contact ON public.institution_contracts (contact_email);
CREATE INDEX IF NOT EXISTS idx_institution_contracts_admin ON public.institution_contracts (admin_email);
CREATE INDEX IF NOT EXISTS idx_institution_contracts_college ON public.institution_contracts (college_id);
CREATE INDEX IF NOT EXISTS idx_institution_contracts_renewal ON public.institution_contracts (paid_until) WHERE status = 'active';
ALTER TABLE public.institution_contracts ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON public.institution_contracts FROM anon, authenticated;
GRANT ALL ON public.institution_contracts TO service_role;
REVOKE ALL ON SEQUENCE public.institution_contract_no_seq FROM anon, authenticated;
GRANT USAGE, SELECT ON SEQUENCE public.institution_contract_no_seq TO service_role;

-- Workspaces that belong to one agreement (campus_name is empty for the main campus).
ALTER TABLE public.colleges
    ADD COLUMN IF NOT EXISTS contract_id UUID REFERENCES public.institution_contracts(id) ON DELETE SET NULL,
    ADD COLUMN IF NOT EXISTS campus_name TEXT;
CREATE UNIQUE INDEX IF NOT EXISTS uq_colleges_contract_campus ON public.colleges (contract_id, campus_name)
    WHERE campus_name IS NOT NULL;

-- Which agreement a payment belongs to and how many days it buys (old orders: one year).
ALTER TABLE public.college_plan_orders
    ADD COLUMN IF NOT EXISTS contract_id UUID REFERENCES public.institution_contracts(id) ON DELETE SET NULL,
    ADD COLUMN IF NOT EXISTS term_days INTEGER NOT NULL DEFAULT 365 CHECK (term_days BETWEEN 1 AND 1095),
    ADD COLUMN IF NOT EXISTS extra_seats INTEGER NOT NULL DEFAULT 0 CHECK (extra_seats >= 0),   -- more seats in a running year
    ADD COLUMN IF NOT EXISTS short_url TEXT,
    ADD COLUMN IF NOT EXISTS method TEXT NOT NULL DEFAULT 'razorpay' CHECK (method IN ('razorpay', 'offline')),
    ADD COLUMN IF NOT EXISTS offline_ref TEXT;
CREATE INDEX IF NOT EXISTS idx_college_plan_orders_contract ON public.college_plan_orders (contract_id);

-- Activation of a paid order: a new workspace, a renewal of the Dean's college, or the next year of an agreement.
-- (Includes the renewal handling of 20261224160000_payment_fixes.sql.)
CREATE OR REPLACE FUNCTION public.orinnco_activate_college_order(p_order_id UUID)
RETURNS UUID
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = public
AS $$
DECLARE
    v_order public.college_plan_orders%ROWTYPE;
    v_college public.colleges%ROWTYPE;
    v_member public.college_members%ROWTYPE;
    v_contract public.institution_contracts%ROWTYPE;
    v_term INTERVAL;
    v_seats INTEGER;                  -- seats of the main campus
    v_campus RECORD;
    v_campus_id UUID;
    v_installment BOOLEAN := FALSE;   -- a later yearly payment of an agreement that is already running
    v_existing BOOLEAN;
    v_college_id UUID;
    v_join_code TEXT;
    v_attempt INTEGER;
    v_valid_until TIMESTAMPTZ;
    v_user_id UUID;
    v_subscription public.subscriptions%ROWTYPE;
BEGIN
    SELECT * INTO v_order
    FROM public.college_plan_orders
    WHERE id = p_order_id
    FOR UPDATE;

    IF NOT FOUND THEN
        RAISE EXCEPTION 'College order not found';
    END IF;
    IF v_order.status = 'activated' AND v_order.college_id IS NOT NULL THEN
        RETURN v_order.college_id;
    END IF;
    IF v_order.status <> 'paid' THEN
        RAISE EXCEPTION 'Only a verified paid order can be activated';
    END IF;

    v_term := make_interval(days => v_order.term_days);
    IF v_order.contract_id IS NOT NULL THEN
        SELECT * INTO v_contract FROM public.institution_contracts WHERE id = v_order.contract_id FOR UPDATE;
        IF NOT FOUND THEN
            RAISE EXCEPTION 'Agreement not found';
        END IF;
        IF v_order.extra_seats > 0 THEN      -- only more seats: same dates, no other change
            IF v_contract.college_id IS NULL THEN
                RAISE EXCEPTION 'This agreement has no workspace to add seats to';
            END IF;
            UPDATE public.colleges
            SET seat_limit = seat_limit + v_order.extra_seats,
                note = LEFT(COALESCE(note || ' · ', '') || v_order.extra_seats::TEXT || ' more seats · ' || v_order.reference_id, 1000)
            WHERE id = v_contract.college_id;
            UPDATE public.institution_contracts SET added_seats = added_seats + v_order.extra_seats WHERE id = v_contract.id;
            UPDATE public.college_plan_orders SET status = 'activated', college_id = v_contract.college_id WHERE id = p_order_id;
            RETURN v_contract.college_id;
        END IF;
        v_installment := v_contract.years_paid > 0 AND v_contract.college_id IS NOT NULL;
    END IF;

    v_seats := v_order.seat_limit - COALESCE((SELECT SUM((x->>'seats')::INTEGER)
                                              FROM jsonb_array_elements(COALESCE(v_contract.campuses, '[]'::jsonb)) x), 0);

    IF v_installment THEN     -- same workspace, even if the college changed its Dean meanwhile
        v_existing := TRUE;
        v_college_id := v_contract.college_id;
    ELSE
        SELECT * INTO v_member
        FROM public.college_members
        WHERE LOWER(email) = LOWER(v_order.dean_email)
        LIMIT 1;
        v_existing := FOUND;
        v_college_id := v_member.college_id;
    END IF;

    IF v_existing AND NOT v_installment AND v_member.role <> 'dean' THEN
        RAISE EXCEPTION 'The Dean email % is already a % in another ORINNCO college. Remove it there first or activate with another Dean email.',
            v_order.dean_email, v_member.role;
    END IF;

    IF v_existing THEN
        -- Renewal: one more year on the Dean's college, and at least the seats just bought.
        SELECT * INTO v_college FROM public.colleges WHERE id = v_college_id FOR UPDATE;
        v_valid_until := CASE
            WHEN v_college.valid_until IS NULL THEN NULL      -- no end date: keep it that way
            WHEN v_installment THEN v_contract.paid_until + v_term   -- agreement years stay fixed
            ELSE GREATEST(NOW(), v_college.valid_until) + v_term
        END;
        UPDATE public.colleges
        SET valid_until = v_valid_until,
            seat_limit = GREATEST(seat_limit, v_seats),
            status = 'active',
            note = LEFT(COALESCE(note || ' · ', '') || 'Renewed with ' || v_order.seat_limit::TEXT
                        || ' seats via Razorpay · ' || v_order.reference_id, 1000)
        WHERE id = v_college_id;
    ELSE
        v_valid_until := GREATEST(NOW(), COALESCE(v_contract.start_date::TIMESTAMP AT TIME ZONE 'Asia/Kolkata', NOW())) + v_term;
        FOR v_attempt IN 1..10 LOOP
            v_join_code := UPPER(SUBSTRING(MD5(RANDOM()::TEXT || CLOCK_TIMESTAMP()::TEXT), 1, 8));
            BEGIN
                INSERT INTO public.colleges (
                    name, tier, seat_limit, valid_until, join_code, status, city, note
                ) VALUES (
                    v_order.institution_name, 'custom', v_seats, v_valid_until,
                    v_join_code, 'active', NULLIF(v_order.city, ''),
                    LEFT('Purchased ' || v_order.seat_limit::TEXT || ' seats via Razorpay · ' || v_order.reference_id, 1000)
                ) RETURNING id INTO v_college_id;
                EXIT;
            EXCEPTION WHEN unique_violation THEN
                IF v_attempt = 10 THEN
                    RAISE;
                END IF;
            END;
        END LOOP;

        INSERT INTO public.college_members (college_id, user_id, email, full_name, role, added_by)
        VALUES (
            v_college_id,
            (SELECT id FROM auth.users WHERE LOWER(email) = LOWER(v_order.dean_email) LIMIT 1),
            LOWER(v_order.dean_email), NULLIF(v_order.dean_name, ''), 'dean', 'ORINNCO payment'
        );
    END IF;

    IF NULLIF(v_order.second_admin_email, '') IS NOT NULL THEN
        INSERT INTO public.college_members (college_id, user_id, email, full_name, role, added_by)
        VALUES (
            v_college_id,
            (SELECT id FROM auth.users WHERE LOWER(email) = LOWER(v_order.second_admin_email) LIMIT 1),
            LOWER(v_order.second_admin_email), NULLIF(v_order.second_admin_name, ''),
            COALESCE(v_order.second_admin_role, 'hod'), 'ORINNCO payment'
        )
        ON CONFLICT DO NOTHING;   -- already in a college, or this college already has a second admin
    END IF;

    IF v_order.contract_id IS NOT NULL THEN
        UPDATE public.colleges SET contract_id = v_contract.id WHERE id = v_college_id;
        -- Other campuses of the same agreement: each has its own workspace, admin, join code and seats.
        FOR v_campus IN
            SELECT * FROM jsonb_to_recordset(v_contract.campuses) AS x(name TEXT, seats INTEGER, admin_name TEXT, admin_email TEXT)
        LOOP
            UPDATE public.colleges
            SET valid_until = v_valid_until, status = 'active'
            WHERE contract_id = v_contract.id AND campus_name = v_campus.name
            RETURNING id INTO v_campus_id;
            IF NOT FOUND THEN
                INSERT INTO public.colleges (name, tier, seat_limit, valid_until, join_code, status, note, contract_id, campus_name)
                VALUES (LEFT(v_order.institution_name || ' - ' || v_campus.name, 150), 'custom', v_campus.seats, v_valid_until,
                        UPPER(SUBSTRING(MD5(gen_random_uuid()::TEXT), 1, 8)), 'active',
                        'Campus of ' || v_contract.contract_no, v_contract.id, v_campus.name)
                RETURNING id INTO v_campus_id;
                INSERT INTO public.college_members (college_id, user_id, email, full_name, role, added_by)
                VALUES (v_campus_id, (SELECT id FROM auth.users WHERE LOWER(email) = LOWER(v_campus.admin_email) LIMIT 1),
                        LOWER(v_campus.admin_email), NULLIF(v_campus.admin_name, ''), 'dean', 'ORINNCO payment')
                ON CONFLICT DO NOTHING;   -- already in a college: the owner can set another admin
            END IF;
        END LOOP;
    END IF;

    -- Premium for everyone in the college who has an account (on a renewal, students too).
    FOR v_user_id IN
        SELECT user_id FROM public.college_members
        WHERE user_id IS NOT NULL
          AND (college_id = v_college_id OR college_id IN (
              SELECT id FROM public.colleges WHERE contract_id = v_order.contract_id AND campus_name IS NOT NULL))
    LOOP
        SELECT * INTO v_subscription
        FROM public.subscriptions
        WHERE user_id = v_user_id
        FOR UPDATE;

        -- Keep a plan the person bought themselves when it is better or lasts longer.
        IF FOUND AND v_subscription.status = 'active'
           AND v_subscription.source IS DISTINCT FROM 'college'
           AND v_subscription.plan = 'researcher'
           AND (v_subscription.current_period_end IS NULL OR v_subscription.current_period_end > NOW()) THEN
            CONTINUE;
        END IF;
        IF FOUND AND v_subscription.status = 'active'
           AND v_subscription.source IS DISTINCT FROM 'college'
           AND v_subscription.plan = 'pro'
           AND (v_subscription.current_period_end IS NULL
                OR (v_valid_until IS NOT NULL AND v_subscription.current_period_end >= v_valid_until)) THEN
            CONTINUE;
        END IF;

        INSERT INTO public.subscriptions (
            user_id, plan, status, current_period_end, source, note, launch_excluded, updated_at
        ) VALUES (
            v_user_id, 'college', 'active', v_valid_until, 'college',
            'Premium through ' || v_order.institution_name, FALSE, NOW()
        )
        ON CONFLICT (user_id) DO UPDATE SET
            plan = 'college', status = 'active', current_period_end = EXCLUDED.current_period_end,
            source = 'college', note = EXCLUDED.note, launch_excluded = FALSE, updated_at = NOW();
    END LOOP;

    IF v_order.contract_id IS NOT NULL THEN
        UPDATE public.institution_contracts
        SET status = 'active',
            college_id = v_college_id,
            years_paid = years_paid + v_order.term_days / 365,
            starts_at = COALESCE(starts_at, COALESCE(v_valid_until, NOW() + v_term) - v_term),
            paid_until = COALESCE(v_valid_until, NOW() + v_term),
            reminder_key = NULL
        WHERE id = v_order.contract_id;
    END IF;

    UPDATE public.college_plan_orders
    SET status = 'activated', college_id = v_college_id
    WHERE id = p_order_id;

    RETURN v_college_id;
END;
$$;

REVOKE ALL ON FUNCTION public.orinnco_activate_college_order(UUID) FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION public.orinnco_activate_college_order(UUID) TO service_role;
