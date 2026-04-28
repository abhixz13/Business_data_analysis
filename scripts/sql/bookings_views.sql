create or replace view vw_qbr_default as
select
    "DEAL_ID" as deal_id,
    "ORDER_NUMBER" as order_number,
    "ORDER_LINE_NUMBER" as order_line_number,
    "CUSTOMER_NAME" as customer_name,
    "END_CUSTOMER_NAME" as end_customer_name,
    "GLOBAL_ULTIMATE_NAME" as global_ultimate_name,
    "PARTNER_NAME" as partner_name,
    "PARTNER_TIER" as partner_tier,
    "LEVEL_1_NAME" as level_1_name,
    "LEVEL_2_NAME" as level_2_name,
    "LEVEL_3_NAME" as level_3_name,
    "CX_REGION_NAME" as cx_region_name,
    "CX_THEATRE_NAME" as cx_theatre_name,
    "SCMS_NAME" as scms_name,
    "COUNTRY" as country,
    "PRODUCT_FAMILY" as product_family,
    "PRODUCT_TYPE" as product_type,
    "PRODUCT_CATEGORY" as product_category,
    "IntersightProduct" as intersight_product,
    "IntersightLicenseTier" as intersight_license_tier,
    "IntersightConsumption" as intersight_consumption,
    "IntersightEnterpriseAgreement" as intersight_enterprise_agreement,
    "FISCAL_DATE" as fiscal_date,
    "DATE_NAME" as date_name,
    "QUARTER" as fiscal_quarter,
    "QUARTER_NAME" as quarter_name,
    "SHORT_QUARTER_NAME" as short_quarter_name,
    "MONTH_NAME" as fiscal_month_name,
    "WEEK_NAME" as fiscal_week_name,
    "RESTATED_BOOKINGS_PERIOD_YORN" as restated_bookings_period_yorn,
    "TRANSACTION_TYPE" as transaction_type,
    "ADJUSTMENT_CODE" as adjustment_code,
    "ADJUSTMENT_TYPE" as adjustment_type,
    "ACTUAL_BOOKINGS" as actual_bookings,
    "ACTUAL_BOOKINGS" as default_bookings,
    "ANNUALIZED_BOOKINGS" as annualized_bookings,
    "MULTIYEAR_BOOKINGS" as multiyear_bookings,
    "ANNUALIZED_MONTHLY_RECURRING_REVENUE" as annualized_mrr,
    "TRANSACTIONAL_MONTHLY_RECURRING_REVENUE" as transactional_mrr,
    "QUANTITY" as quantity,
    "QuantityAdj" as quantity_adj,
    "QTY_IN_SUBS_MONTHS" as qty_in_subs_months
from bookings;

create or replace view vw_bookings_pva as
select *
from vw_qbr_default
where intersight_consumption = 'pApp';

create or replace view vw_contract_dates as
select
    "DEAL_ID" as deal_id,
    "ORDER_NUMBER" as order_number,
    "CONTRACT_NUMBER" as contract_number_raw,
    case
        when "CONTRACT_NUMBER" in ('-999.000000', '-999', 'N/A', '') then null
        else "CONTRACT_NUMBER"
    end as contract_number_clean,
    "CONTRACT_DURATION" as contract_duration,
    "CONTRACT_DURATION_CLASSIFICATION" as contract_duration_classification,
    "ENRICHED_CONTRACT_DURATION_IN_FISCAL_MONTHS" as enriched_contract_duration_in_fiscal_months,
    case
        when try_cast("SERVICE_CONTRACT_START_DATE" as timestamp) is null then null
        when try_cast("SERVICE_CONTRACT_START_DATE" as timestamp) < timestamp '1900-01-01 00:00:00' then null
        else try_cast("SERVICE_CONTRACT_START_DATE" as timestamp)
    end as service_contract_start_date_clean,
    case
        when try_cast("SERVICE_CONTRACT_END_DATE" as timestamp) is null then null
        when try_cast("SERVICE_CONTRACT_END_DATE" as timestamp) < timestamp '1900-01-01 00:00:00' then null
        else try_cast("SERVICE_CONTRACT_END_DATE" as timestamp)
    end as service_contract_end_date_clean,
    case
        when try_cast("ENRICHED_SERVICE_CONTRACT_START_DATE" as timestamp) is null then null
        when try_cast("ENRICHED_SERVICE_CONTRACT_START_DATE" as timestamp) < timestamp '1900-01-01 00:00:00' then null
        else try_cast("ENRICHED_SERVICE_CONTRACT_START_DATE" as timestamp)
    end as enriched_service_contract_start_date_clean,
    case
        when try_cast("ENRICHED_SERVICE_CONTRACT_END_DATE" as timestamp) is null then null
        when try_cast("ENRICHED_SERVICE_CONTRACT_END_DATE" as timestamp) < timestamp '1900-01-01 00:00:00' then null
        else try_cast("ENRICHED_SERVICE_CONTRACT_END_DATE" as timestamp)
    end as enriched_service_contract_end_date_clean,
    case
        when try_cast("END_OF_SERVICE_CONTRACT_RENEWAL_DATE" as timestamp) is null then null
        when try_cast("END_OF_SERVICE_CONTRACT_RENEWAL_DATE" as timestamp) < timestamp '1900-01-01 00:00:00' then null
        else try_cast("END_OF_SERVICE_CONTRACT_RENEWAL_DATE" as timestamp)
    end as end_of_service_contract_renewal_date_clean,
    "FISCAL_DATE" as fiscal_date,
    "QUARTER" as fiscal_quarter,
    "ACTUAL_BOOKINGS" as actual_bookings
from bookings;

create or replace view vw_geo_rollup as
select
    "LEVEL_1_NAME" as level_1_name,
    "LEVEL_2_NAME" as level_2_name,
    "LEVEL_3_NAME" as level_3_name,
    "LEVEL_4_NAME" as level_4_name,
    "LEVEL_5_NAME" as level_5_name,
    "LEVEL_6_NAME" as level_6_name,
    "CX_REGION_NAME" as cx_region_name,
    "CX_THEATRE_NAME" as cx_theatre_name,
    "CX_OPERATIONS_NAME" as cx_operations_name,
    "SCMS_NAME" as scms_name,
    "SUB_SCMS_NAME" as sub_scms_name,
    "TOP_VERTICAL_MARKET_NAME" as top_vertical_market_name,
    "DETAIL_VERTICAL_MARKET_NAME" as detail_vertical_market_name,
    "SUB_VERTICAL_MARKET_NAME" as sub_vertical_market_name,
    "COUNTRY" as country,
    "FISCAL_DATE" as fiscal_date,
    "QUARTER" as fiscal_quarter,
    "ACTUAL_BOOKINGS" as actual_bookings,
    "QUANTITY" as quantity
from bookings;
