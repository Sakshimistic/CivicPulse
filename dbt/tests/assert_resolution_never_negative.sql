select case_id from {{ ref('stg_service_request') }} where resolution_hours < 0
