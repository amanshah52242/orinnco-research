-- ORINNCO payment fixes (24 Dec 2026). Run once in Supabase > SQL Editor. Safe to run again.

-- 1. A Researcher / PhD purchase saves plan = 'researcher'. Without this the payment is taken but
--    the plan cannot be switched on. (Same as 20261220140000_researcher_plan.sql, repeated here.)
DO $$
DECLARE c record;
BEGIN
    FOR c IN SELECT conname FROM pg_constraint
             WHERE conrelid = 'public.subscriptions'::regclass AND contype = 'c'
               AND pg_get_constraintdef(oid) ILIKE '%plan%'
    LOOP
        EXECUTE format('ALTER TABLE public.subscriptions DROP CONSTRAINT %I', c.conname);
    END LOOP;
END $$;
ALTER TABLE public.subscriptions ADD CONSTRAINT subscriptions_plan_check
    CHECK (plan IN ('free', 'pro', 'college', 'researcher'));


-- 2. College activation that also handles renewals.
--    * The Dean is already the Dean of an ORINNCO college: that college gets one more year
--      (from its current end date) and at least the seats just bought. No duplicate workspace.
--    * The Dean email is a student / HOD / lab instructor in another college: a clear error.
--    * A second admin who is already in a college is skipped instead of failing the activation.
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

    SELECT * INTO v_member
    FROM public.college_members
    WHERE LOWER(email) = LOWER(v_order.dean_email)
    LIMIT 1;
    v_existing := FOUND;

    IF v_existing AND v_member.role <> 'dean' THEN
        RAISE EXCEPTION 'The Dean email % is already a % in another ORINNCO college. Remove it there first or activate with another Dean email.',
            v_order.dean_email, v_member.role;
    END IF;

    IF v_existing THEN
        -- Renewal: one more year on the Dean's college, and at least the seats just bought.
        SELECT * INTO v_college FROM public.colleges WHERE id = v_member.college_id FOR UPDATE;
        v_college_id := v_college.id;
        v_valid_until := CASE
            WHEN v_college.valid_until IS NULL THEN NULL      -- no end date: keep it that way
            ELSE GREATEST(NOW(), v_college.valid_until) + INTERVAL '365 days'
        END;
        UPDATE public.colleges
        SET valid_until = v_valid_until,
            seat_limit = GREATEST(seat_limit, v_order.seat_limit),
            status = 'active',
            note = LEFT(COALESCE(note || ' · ', '') || 'Renewed with ' || v_order.seat_limit::TEXT
                        || ' seats via Razorpay · ' || v_order.reference_id, 1000)
        WHERE id = v_college_id;
    ELSE
        v_valid_until := NOW() + INTERVAL '365 days';
        FOR v_attempt IN 1..10 LOOP
            v_join_code := UPPER(SUBSTRING(MD5(RANDOM()::TEXT || CLOCK_TIMESTAMP()::TEXT), 1, 8));
            BEGIN
                INSERT INTO public.colleges (
                    name, tier, seat_limit, valid_until, join_code, status, city, note
                ) VALUES (
                    v_order.institution_name, 'custom', v_order.seat_limit, v_valid_until,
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

    -- Premium for everyone in the college who has an account (on a renewal, students too).
    FOR v_user_id IN
        SELECT user_id FROM public.college_members
        WHERE college_id = v_college_id AND user_id IS NOT NULL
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

    UPDATE public.college_plan_orders
    SET status = 'activated', college_id = v_college_id
    WHERE id = p_order_id;

    RETURN v_college_id;
END;
$$;

REVOKE ALL ON FUNCTION public.orinnco_activate_college_order(UUID) FROM PUBLIC, anon, authenticated;
GRANT EXECUTE ON FUNCTION public.orinnco_activate_college_order(UUID) TO service_role;
