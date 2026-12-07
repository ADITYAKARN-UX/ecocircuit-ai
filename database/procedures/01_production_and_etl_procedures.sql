-- ============================================================================
-- EcoCircuit AI: 01_production_and_etl_procedures.sql
-- Purpose: Stored procedures using explicit transaction semantics & validation.
-- ============================================================================

-- 1. Stored procedure to record a production batch receipt safely
CREATE OR REPLACE PROCEDURE inventory.sp_record_production_batch(
    p_product_id BIGINT,
    p_warehouse_id BIGINT,
    p_quantity INTEGER,
    p_reference_id VARCHAR(120)
)
LANGUAGE plpgsql
AS $$
BEGIN
    IF p_quantity <= 0 THEN
        RAISE EXCEPTION 'Production batch quantity must be positive, got %', p_quantity;
    END IF;

    INSERT INTO inventory.inventory_transactions (
        product_id, warehouse_id, transaction_type, quantity, reference_id, notes
    ) VALUES (
        p_product_id, p_warehouse_id, 'PRODUCTION_IN', p_quantity, p_reference_id,
        'Recorded via sp_record_production_batch'
    );
END;
$$;

-- 2. Stored procedure to refresh analytics materialized views
CREATE OR REPLACE PROCEDURE analytics.sp_refresh_materialized_views()
LANGUAGE plpgsql
AS $$
BEGIN
    REFRESH MATERIALIZED VIEW analytics.mv_monthly_ewaste_summary;
    REFRESH MATERIALIZED VIEW analytics.mv_material_recovery_summary;
END;
$$;
