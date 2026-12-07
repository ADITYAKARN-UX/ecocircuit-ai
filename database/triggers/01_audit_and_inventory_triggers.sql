-- ============================================================================
-- EcoCircuit AI: 01_audit_and_inventory_triggers.sql
-- Purpose: Automatic audit logging, updated_at maintenance, and inventory
--          stock synchronization on transaction insert.
-- ============================================================================

-- 1. Generic updated_at trigger function
CREATE OR REPLACE FUNCTION audit.fn_set_updated_at()
RETURNS TRIGGER
LANGUAGE plpgsql
AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$;

DROP TRIGGER IF EXISTS trg_products_updated_at ON core.products;
CREATE TRIGGER trg_products_updated_at
    BEFORE UPDATE ON core.products
    FOR EACH ROW
    EXECUTE FUNCTION audit.fn_set_updated_at();

-- 2. Audit log trigger for critical tables (products, production_policies)
CREATE OR REPLACE FUNCTION audit.fn_log_row_change()
RETURNS TRIGGER
LANGUAGE plpgsql
AS $$
DECLARE
    v_pk TEXT;
BEGIN
    IF TG_OP = 'DELETE' THEN
        v_pk := COALESCE(to_jsonb(OLD)->>'product_id', to_jsonb(OLD)->>'policy_id', 'unknown');
        INSERT INTO audit.audit_log(schema_name, table_name, operation, record_pk, old_data)
        VALUES (TG_TABLE_SCHEMA, TG_TABLE_NAME, TG_OP, v_pk, to_jsonb(OLD));
        RETURN OLD;
    ELSIF TG_OP = 'UPDATE' THEN
        v_pk := COALESCE(to_jsonb(NEW)->>'product_id', to_jsonb(NEW)->>'policy_id', 'unknown');
        INSERT INTO audit.audit_log(schema_name, table_name, operation, record_pk, old_data, new_data)
        VALUES (TG_TABLE_SCHEMA, TG_TABLE_NAME, TG_OP, v_pk, to_jsonb(OLD), to_jsonb(NEW));
        RETURN NEW;
    ELSE
        v_pk := COALESCE(to_jsonb(NEW)->>'product_id', to_jsonb(NEW)->>'policy_id', 'unknown');
        INSERT INTO audit.audit_log(schema_name, table_name, operation, record_pk, new_data)
        VALUES (TG_TABLE_SCHEMA, TG_TABLE_NAME, TG_OP, v_pk, to_jsonb(NEW));
        RETURN NEW;
    END IF;
END;
$$;

DROP TRIGGER IF EXISTS trg_audit_production_policies ON inventory.production_policies;
CREATE TRIGGER trg_audit_production_policies
    AFTER INSERT OR UPDATE OR DELETE ON inventory.production_policies
    FOR EACH ROW
    EXECUTE FUNCTION audit.fn_log_row_change();

-- 3. Inventory transaction synchronization trigger
CREATE OR REPLACE FUNCTION inventory.fn_sync_inventory_on_tx()
RETURNS TRIGGER
LANGUAGE plpgsql
AS $$
BEGIN
    INSERT INTO inventory.inventory (product_id, warehouse_id, available_quantity, reserved_quantity, damaged_quantity, last_updated)
    VALUES (NEW.product_id, NEW.warehouse_id, 0, 0, 0, NOW())
    ON CONFLICT (product_id, warehouse_id) DO NOTHING;

    IF NEW.transaction_type IN ('RECEIPT', 'PRODUCTION_IN', 'RETURN_USABLE') THEN
        UPDATE inventory.inventory
        SET available_quantity = available_quantity + NEW.quantity,
            last_updated = NOW()
        WHERE product_id = NEW.product_id AND warehouse_id = NEW.warehouse_id;

    ELSIF NEW.transaction_type = 'SALE' THEN
        UPDATE inventory.inventory
        SET available_quantity = available_quantity - NEW.quantity,
            last_updated = NOW()
        WHERE product_id = NEW.product_id AND warehouse_id = NEW.warehouse_id;

    ELSIF NEW.transaction_type = 'RESERVE' THEN
        UPDATE inventory.inventory
        SET available_quantity = available_quantity - NEW.quantity,
            reserved_quantity = reserved_quantity + NEW.quantity,
            last_updated = NOW()
        WHERE product_id = NEW.product_id AND warehouse_id = NEW.warehouse_id;

    ELSIF NEW.transaction_type = 'RELEASE' THEN
        UPDATE inventory.inventory
        SET available_quantity = available_quantity + NEW.quantity,
            reserved_quantity = reserved_quantity - NEW.quantity,
            last_updated = NOW()
        WHERE product_id = NEW.product_id AND warehouse_id = NEW.warehouse_id;

    ELSIF NEW.transaction_type = 'DAMAGE' THEN
        UPDATE inventory.inventory
        SET available_quantity = available_quantity - NEW.quantity,
            damaged_quantity = damaged_quantity + NEW.quantity,
            last_updated = NOW()
        WHERE product_id = NEW.product_id AND warehouse_id = NEW.warehouse_id;
    END IF;

    RETURN NEW;
END;
$$;

DROP TRIGGER IF EXISTS trg_sync_inventory_on_tx ON inventory.inventory_transactions;
CREATE TRIGGER trg_sync_inventory_on_tx
    AFTER INSERT ON inventory.inventory_transactions
    FOR EACH ROW
    EXECUTE FUNCTION inventory.fn_sync_inventory_on_tx();
