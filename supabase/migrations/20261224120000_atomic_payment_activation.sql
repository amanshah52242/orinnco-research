-- Make individual subscription activation and payment marking one atomic,
-- idempotent database transaction. The caller must verify the Razorpay link,
-- amount and currency before invoking this function.
CREATE OR REPLACE FUNCTION public.orinnco_activate_payment(
    p_payment_link_id TEXT,
    p_days INTEGER,
    p_bought_plan TEXT,
    p_razorpay_payment_id TEXT DEFAULT NULL
) RETURNS TEXT
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = public
AS $$
DECLARE
    v_payment public.payments%ROWTYPE;
    v_subscription public.subscriptions%ROWTYPE;
    v_start TIMESTAMPTZ := NOW();
    v_plan TEXT;
    v_lifetime BOOLEAN := FALSE;
BEGIN
    IF p_days IS NULL OR p_days < 1 OR p_days > 3650 THEN
        RAISE EXCEPTION 'Invalid subscription duration';
    END IF;
    IF p_bought_plan NOT IN ('pro', 'researcher') THEN
        RAISE EXCEPTION 'Invalid purchased plan';
    END IF;

    SELECT * INTO v_payment
    FROM public.payments
    WHERE payment_link_id = p_payment_link_id
    FOR UPDATE;

    IF NOT FOUND THEN
        RETURN 'unknown';
    END IF;
    IF v_payment.status = 'paid' THEN
        RETURN 'already';
    END IF;
    IF v_payment.status <> 'created' THEN
        RETURN 'not_pending';
    END IF;

    SELECT * INTO v_subscription
    FROM public.subscriptions
    WHERE user_id = v_payment.user_id
    FOR UPDATE;

    IF FOUND AND v_subscription.status = 'active' THEN
        v_lifetime := v_subscription.plan IN ('pro', 'researcher')
                      AND v_subscription.source IS DISTINCT FROM 'college'
                      AND v_subscription.current_period_end IS NULL;
        IF v_subscription.current_period_end > v_start THEN
            v_start := v_subscription.current_period_end;
        END IF;
    END IF;

    v_plan := CASE
        WHEN p_bought_plan = 'researcher' THEN 'researcher'
        WHEN v_subscription.plan = 'researcher'
             AND v_subscription.status = 'active'
             AND (v_subscription.current_period_end IS NULL
                  OR v_subscription.current_period_end > NOW()) THEN 'researcher'
        ELSE 'pro'
    END;

    INSERT INTO public.subscriptions (
        user_id, plan, status, current_period_end, source, updated_at
    ) VALUES (
        v_payment.user_id, v_plan, 'active',
        CASE WHEN v_lifetime THEN NULL ELSE v_start + make_interval(days => p_days) END,
        'payment', NOW()
    )
    ON CONFLICT (user_id) DO UPDATE SET
        plan = EXCLUDED.plan,
        status = 'active',
        current_period_end = EXCLUDED.current_period_end,
        source = 'payment',
        updated_at = NOW();

    UPDATE public.payments
    SET status = 'paid',
        razorpay_payment_id = COALESCE(p_razorpay_payment_id, razorpay_payment_id),
        paid_at = NOW()
    WHERE id = v_payment.id;

    RETURN 'paid';
END;
$$;

REVOKE ALL ON FUNCTION public.orinnco_activate_payment(TEXT, INTEGER, TEXT, TEXT) FROM PUBLIC;
REVOKE ALL ON FUNCTION public.orinnco_activate_payment(TEXT, INTEGER, TEXT, TEXT) FROM anon, authenticated;
GRANT EXECUTE ON FUNCTION public.orinnco_activate_payment(TEXT, INTEGER, TEXT, TEXT) TO service_role;


-- Provision a paid college, its admin memberships and college entitlements atomically.
-- This avoids duplicate workspaces if the admin retries after a browser/session failure.
CREATE OR REPLACE FUNCTION public.orinnco_activate_college_order(p_order_id UUID)
RETURNS UUID
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = public
AS $$
DECLARE
    v_order public.college_plan_orders%ROWTYPE;
    v_college_id UUID;
    v_join_code TEXT;
    v_attempt INTEGER;
    v_valid_until TIMESTAMPTZ := NOW() + INTERVAL '365 days';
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
        LOWER(v_order.dean_email), NULLIF(v_order.dean_name, ''), 'dean', 'ORINNCO Admin'
    );

    IF NULLIF(v_order.second_admin_email, '') IS NOT NULL THEN
        INSERT INTO public.college_members (college_id, user_id, email, full_name, role, added_by)
        VALUES (
            v_college_id,
            (SELECT id FROM auth.users WHERE LOWER(email) = LOWER(v_order.second_admin_email) LIMIT 1),
            LOWER(v_order.second_admin_email), NULLIF(v_order.second_admin_name, ''),
            COALESCE(v_order.second_admin_role, 'hod'), 'ORINNCO Admin'
        );
    END IF;

    FOR v_user_id IN
        SELECT user_id FROM public.college_members
        WHERE college_id = v_college_id AND user_id IS NOT NULL
    LOOP
        SELECT * INTO v_subscription
        FROM public.subscriptions
        WHERE user_id = v_user_id
        FOR UPDATE;

        IF FOUND AND v_subscription.status = 'active'
           AND v_subscription.source IS DISTINCT FROM 'college'
           AND v_subscription.plan = 'researcher'
           AND (v_subscription.current_period_end IS NULL OR v_subscription.current_period_end > NOW()) THEN
            CONTINUE;
        END IF;

        IF FOUND AND v_subscription.status = 'active'
           AND v_subscription.source IS DISTINCT FROM 'college'
           AND v_subscription.plan = 'pro'
           AND (v_subscription.current_period_end IS NULL OR v_subscription.current_period_end >= v_valid_until) THEN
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

REVOKE ALL ON FUNCTION public.orinnco_activate_college_order(UUID) FROM PUBLIC;
REVOKE ALL ON FUNCTION public.orinnco_activate_college_order(UUID) FROM anon, authenticated;
GRANT EXECUTE ON FUNCTION public.orinnco_activate_college_order(UUID) TO service_role;


-- Exact lifetime revenue totals by currency; avoids truncation from UI pagination.
CREATE OR REPLACE FUNCTION public.orinnco_revenue_totals()
RETURNS TABLE(currency TEXT, total_minor NUMERIC, transaction_count BIGINT)
LANGUAGE SQL
SECURITY DEFINER
SET search_path = public
AS $$
    SELECT revenue.currency, SUM(revenue.amount_minor)::NUMERIC, COUNT(*)::BIGINT
    FROM (
        SELECT COALESCE(currency, 'INR') AS currency,
               COALESCE(amount_minor, amount_paise)::NUMERIC AS amount_minor,
               status
        FROM public.payments
        UNION ALL
        SELECT COALESCE(currency, 'INR') AS currency,
               COALESCE(amount_minor, amount_paise)::NUMERIC AS amount_minor,
               status
        FROM public.college_plan_orders
    ) AS revenue
    WHERE LOWER(revenue.status) IN ('paid', 'captured', 'success', 'successful', 'activated')
    GROUP BY revenue.currency
    ORDER BY revenue.currency;
$$;

REVOKE ALL ON FUNCTION public.orinnco_revenue_totals() FROM PUBLIC;
REVOKE ALL ON FUNCTION public.orinnco_revenue_totals() FROM anon, authenticated;
GRANT EXECUTE ON FUNCTION public.orinnco_revenue_totals() TO service_role;
