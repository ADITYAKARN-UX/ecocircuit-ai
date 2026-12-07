-- ============================================================================
-- EcoCircuit AI: 01_master_reference_seed.sql
-- Purpose: Seed master reference dimensions (9 core categories + subcategories,
--          regions, materials, documented environmental hazards, products,
--          warehouses, recycling facilities, and production policies).
-- Safe to re-run (ON CONFLICT DO NOTHING).
-- ============================================================================

-- 1. Top-level Product Categories (9 core domains)
INSERT INTO core.product_categories (category_name, parent_category_id, description) VALUES
('Computing', NULL, 'RAM, CPU, GPU, SSD, HDD, motherboards, laptops, desktops and servers'),
('Personal Electronics', NULL, 'Smartphones, tablets and smartwatches'),
('Batteries', NULL, 'Lithium-ion batteries and consumer electronics batteries'),
('Entertainment', NULL, 'TVs, monitors, gaming consoles and audio devices'),
('Appliances', NULL, 'Refrigerators, washing machines, air conditioners and microwaves'),
('Networking', NULL, 'Routers, switches and modems'),
('Accessories', NULL, 'Chargers, cables, keyboards, mice and headphones'),
('Office Electronics', NULL, 'Printers, scanners and projectors'),
('Industrial Electronics', NULL, 'Controllers, electronic components and industrial equipment')
ON CONFLICT (category_name) DO NOTHING;

-- Subcategories (demonstrating hierarchical self-referencing parent_category_id)
INSERT INTO core.product_categories (category_name, parent_category_id, description)
SELECT sub.name, pc.category_id, sub.descr
FROM (VALUES
    ('Laptops & Notebooks', 'Computing', 'Portable personal computers'),
    ('Servers & Data Center', 'Computing', 'Enterprise rack and blade servers'),
    ('Smartphones', 'Personal Electronics', 'Mobile handheld devices'),
    ('Lithium-Ion Cells', 'Batteries', 'Rechargeable Li-ion cells and packs'),
    ('Televisions & Monitors', 'Entertainment', 'LCD/OLED displays and TVs'),
    ('Large Home Appliances', 'Appliances', 'Refrigerators, washing machines, HVAC')
) AS sub(name, parent_name, descr)
JOIN core.product_categories pc ON pc.category_name = sub.parent_name
ON CONFLICT (category_name) DO NOTHING;

-- 2. Regions
INSERT INTO core.regions (region_name, country_code, iso3_code, continent, subregion, population_millions) VALUES
('Global', 'GL', 'GLB', 'Global', 'Global', 8045.00),
('India', 'IN', 'IND', 'Asia', 'Southern Asia', 1428.60),
('United States', 'US', 'USA', 'North America', 'Northern America', 339.90),
('Germany', 'DE', 'DEU', 'Europe', 'Western Europe', 83.30),
('China', 'CN', 'CHN', 'Asia', 'Eastern Asia', 1425.70),
('Japan', 'JP', 'JPN', 'Asia', 'Eastern Asia', 123.30),
('United Kingdom', 'GB', 'GBR', 'Europe', 'Northern Europe', 67.70),
('Brazil', 'BR', 'BRA', 'South America', 'South America', 216.40),
('Nigeria', 'NG', 'NGA', 'Africa', 'Western Africa', 223.80),
('Australia', 'AU', 'AUS', 'Oceania', 'Australia and New Zealand', 26.40)
ON CONFLICT (region_name) DO NOTHING;

-- 3. Materials
INSERT INTO core.materials (material_name, material_type, recovery_potential, documented_hazard_information, unit_recovery_value_usd) VALUES
('Copper', 'Base Metal', 92.00, 'Low acute toxicity; mining and smelting emissions require dust/slag control.', 9.20),
('Gold', 'Precious Metal', 96.00, 'Non-toxic in solid form; informal cyanide/mercury extraction is hazardous.', 68000.00),
('Lithium', 'Critical Mineral', 65.00, 'Reactive metal; electrolyte leakage poses fire and water-contamination risks.', 18.50),
('Cobalt', 'Critical Mineral', 78.00, 'Documented respiratory and aquatic toxicity at elevated concentrations.', 33.00),
('Lead', 'Hazardous Heavy Metal', 85.00, 'Neurotoxin; bioaccumulates in soil and groundwater if improperly landfilled.', 2.10),
('Aluminum', 'Base Metal', 95.00, 'Low toxicity; high energy savings from secondary recycling vs primary smelting.', 2.40),
('Rare Earth Elements (Nd/Dy)', 'Critical Mineral', 42.00, 'Processing tailings may contain thorium/uranium and acidic leachates.', 95.00),
('ABS / Polycarbonate Plastic', 'Polymer', 55.00, 'Brominated flame retardants (BFRs) can release dioxins if burned uncontrolled.', 1.10),
('Silicon', 'Metalloid', 70.00, 'Inert in solid state; wafer etching chemicals require neutralization.', 3.80),
('Mercury', 'Hazardous Heavy Metal', 80.00, 'Severe neurotoxin and bioaccumulative aquatic pollutant in legacy CCFL displays.', 35.00)
ON CONFLICT (material_name) DO NOTHING;

-- 4. Documented Environmental Risk Factors (Material Hazards - NOT causal proof)
INSERT INTO environment.environmental_risk_factors (material_id, environmental_medium, documented_hazard, exposure_pathway, source_reference)
SELECT m.material_id, rf.medium, rf.hazard, rf.pathway, rf.src
FROM (VALUES
    ('Lead', 'soil', 'Heavy metal accumulation and persistence in topsoil near informal dismantling.', 'Dermal contact, dust inhalation, crop uptake', 'WHO / Global E-Waste Monitor'),
    ('Lead', 'water', 'Leaching into groundwater under acidic landfill conditions.', 'Drinking water ingestion', 'US EPA E-Waste Hazard Compendium'),
    ('Mercury', 'water', 'Methylmercury formation in aquatic sediments and bioaccumulation.', 'Fish consumption, contaminated surface water', 'UNEP Minamata Convention Technical Brief'),
    ('Cobalt', 'water', 'Elevated dissolved cobalt toxicity to freshwater invertebrates.', 'Effluent discharge from improper hydrometallurgy', 'ECHA Substance Information'),
    ('ABS / Polycarbonate Plastic', 'air', 'Release of dioxins, furans, and particulate matter during open burning.', 'Inhalation of combustion smoke', 'Basel Convention Technical Guidelines')
) AS rf(mat_name, medium, hazard, pathway, src)
JOIN core.materials m ON m.material_name = rf.mat_name
ON CONFLICT DO NOTHING;

-- 5. Representative Products across all 9 categories
INSERT INTO core.products (product_name, category_id, brand, model_number, material_composition, estimated_lifespan_months, product_weight_kg, launch_date, active_status)
SELECT p.pname, pc.category_id, p.brand, p.model, p.comp::jsonb, p.life, p.wt, p.ldate::date, TRUE
FROM (VALUES
    ('ProBook Enterprise Laptop 15', 'Computing', 'EcoTech', 'EC-LAP-1500', '{"Aluminum": 0.42, "Copper": 0.14, "Lithium": 0.06, "Plastic": 0.28}', 48, 1.8500, '2022-03-15'),
    ('CoreRack Xeon Server Node', 'Computing', 'EcoTech', 'EC-SRV-4000', '{"Aluminum": 0.50, "Copper": 0.22, "Gold": 0.002, "Silicon": 0.08}', 72, 14.5000, '2021-06-01'),
    ('NovaPhone 14 Pro', 'Personal Electronics', 'NovaMobile', 'NM-PHN-14P', '{"Aluminum": 0.30, "Lithium": 0.08, "Cobalt": 0.05, "Gold": 0.001}', 36, 0.2100, '2023-09-10'),
    ('VoltCell 18650 Li-Ion Pack', 'Batteries', 'VoltCore', 'VC-BAT-18650', '{"Lithium": 0.12, "Cobalt": 0.18, "Copper": 0.15, "Aluminum": 0.20}', 36, 0.4500, '2021-01-15'),
    ('VisionOLED 55" Smart TV', 'Entertainment', 'Lumina', 'LM-TV-55OLED', '{"Plastic": 0.40, "Aluminum": 0.25, "Copper": 0.10, "Silicon": 0.05}', 84, 16.2000, '2022-01-20'),
    ('FrostGuard Inverter Refrigerator', 'Appliances', 'GreenHome', 'GH-REF-320', '{"Aluminum": 0.35, "Copper": 0.18, "Plastic": 0.30}', 120, 58.0000, '2020-05-10'),
    ('NetMesh Wi-Fi 6E Router', 'Networking', 'NetPulse', 'NP-RTR-6E', '{"Plastic": 0.55, "Copper": 0.15, "Silicon": 0.08}', 60, 0.6500, '2022-11-01'),
    ('GaN 65W USB-C Fast Charger', 'Accessories', 'VoltCore', 'VC-CHG-65W', '{"Plastic": 0.50, "Copper": 0.25, "Silicon": 0.10}', 48, 0.1400, '2023-02-01'),
    ('LaserJet EcoOffice Pro', 'Office Electronics', 'PrintEco', 'PE-PRT-420', '{"Plastic": 0.52, "Aluminum": 0.22, "Copper": 0.12}', 60, 11.4000, '2021-08-15'),
    ('IndusPLC Automation Controller', 'Industrial Electronics', 'MechaCtrl', 'MC-PLC-900', '{"Aluminum": 0.40, "Copper": 0.20, "Silicon": 0.12, "Lead": 0.01}', 96, 3.2000, '2020-02-01')
) AS p(pname, cat_name, brand, model, comp, life, wt, ldate)
JOIN core.product_categories pc ON pc.category_name = p.cat_name
ON CONFLICT (brand, model_number) DO NOTHING;

-- 6. Product Materials mapping
INSERT INTO core.product_materials (product_id, material_id, material_weight_kg, percentage_composition)
SELECT p.product_id, m.material_id, ROUND(p.product_weight_kg * pm.pct / 100.0, 5), pm.pct
FROM (VALUES
    ('EC-LAP-1500', 'Aluminum', 42.000),
    ('EC-LAP-1500', 'Copper', 14.000),
    ('EC-LAP-1500', 'Lithium', 6.000),
    ('EC-LAP-1500', 'ABS / Polycarbonate Plastic', 28.000),
    ('NM-PHN-14P', 'Aluminum', 30.000),
    ('NM-PHN-14P', 'Lithium', 8.000),
    ('NM-PHN-14P', 'Cobalt', 5.000),
    ('NM-PHN-14P', 'Gold', 0.050),
    ('VC-BAT-18650', 'Lithium', 12.000),
    ('VC-BAT-18650', 'Cobalt', 18.000),
    ('VC-BAT-18650', 'Copper', 15.000),
    ('VC-BAT-18650', 'Aluminum', 20.000),
    ('EC-SRV-4000', 'Aluminum', 50.000),
    ('EC-SRV-4000', 'Copper', 22.000),
    ('EC-SRV-4000', 'Gold', 0.150),
    ('MC-PLC-900', 'Aluminum', 40.000),
    ('MC-PLC-900', 'Copper', 20.000),
    ('MC-PLC-900', 'Lead', 1.000)
) AS pm(model, mat_name, pct)
JOIN core.products p ON p.model_number = pm.model
JOIN core.materials m ON m.material_name = pm.mat_name
ON CONFLICT (product_id, material_id) DO NOTHING;

-- 7. Warehouses
INSERT INTO inventory.warehouses (warehouse_name, region_id, capacity_units)
SELECT w.wname, r.region_id, w.cap
FROM (VALUES
    ('Bengaluru Circular Hub', 'India', 50000),
    ('Austin North Distribution', 'United States', 80000),
    ('Frankfurt Green Logistics', 'Germany', 60000)
) AS w(wname, rname, cap)
JOIN core.regions r ON r.region_name = w.rname
ON CONFLICT (warehouse_name) DO NOTHING;

-- 8. Recycling Facilities
INSERT INTO lifecycle.recycling_facilities (facility_name, region_id, certification, processing_capacity_kg_year)
SELECT f.fname, r.region_id, f.cert, f.cap
FROM (VALUES
    ('Attero Eco-Refinery Noida', 'India', 'CPCB Authorized / R2v3', 12000000.00),
    ('Redwood Materials Nevada', 'United States', 'R2v3 / ISO 14001', 25000000.00),
    ('Aurubis Hamburg Recycling', 'Germany', 'WEEE / ISO 14001', 18000000.00),
    ('Dowa Eco-System Akita', 'Japan', 'ISO 14001 / JIS', 15000000.00)
) AS f(fname, rname, cert, cap)
JOIN core.regions r ON r.region_name = f.rname
ON CONFLICT (facility_name) DO NOTHING;

-- 9. Default Production Policies
INSERT INTO inventory.production_policies (category_id, safety_stock_days, min_safety_stock_units, return_usability_rate, component_recovery_rate, notes)
SELECT pc.category_id, 14, 15, 0.3500, 0.2500, 'Default circular economy safety stock & recovery policy'
FROM core.product_categories pc
WHERE pc.parent_category_id IS NULL
ON CONFLICT DO NOTHING;
