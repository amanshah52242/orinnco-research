-- Agreements for any duration from 1 month to 10 years. Run BEFORE the app version that uses it goes live.
-- Safe to run again. Nothing is deleted, and 1, 2 and 3 year agreements work exactly as before.
ALTER TABLE public.institution_contracts
    ADD COLUMN IF NOT EXISTS duration_months INTEGER;   -- empty on older rows: duration_years x 12
ALTER TABLE public.institution_contracts DROP CONSTRAINT IF EXISTS institution_contracts_duration_years_check;
ALTER TABLE public.institution_contracts ADD CONSTRAINT institution_contracts_duration_years_check CHECK (duration_years BETWEEN 1 AND 10);
ALTER TABLE public.institution_contracts DROP CONSTRAINT IF EXISTS institution_contracts_duration_months_check;
ALTER TABLE public.institution_contracts ADD CONSTRAINT institution_contracts_duration_months_check CHECK (duration_months BETWEEN 1 AND 120);
ALTER TABLE public.college_plan_orders DROP CONSTRAINT IF EXISTS college_plan_orders_term_days_check;
ALTER TABLE public.college_plan_orders ADD CONSTRAINT college_plan_orders_term_days_check CHECK (term_days BETWEEN 1 AND 3650);

-- The same function as in 20261227000000_institution_contracts.sql, with two changes: a very late payment
-- still switches the access on, and a payment for part of a year
-- (for example the last 6 months) counts as a paid period. Before, it counted as 0 and would be asked for again.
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
            -- Agreement years stay fixed, but a payment always gives access: if its whole period has passed, count from today.
            WHEN v_installment AND v_contract.paid_until + v_term > NOW() THEN v_contract.paid_until + v_term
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
            years_paid = years_paid + CEIL(v_order.term_days / 365.0)::INTEGER,   -- yearly periods; the last one can be shorter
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
