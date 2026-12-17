{% macro secure_gold() %}
alter table {{ this }} enable row level security;
create policy portfolio_read on {{ this }} for select to bi_reader using (true);
{% for tenant in [1, 2, 3] %}
create policy tenant_{{ tenant }}_read on {{ this }} for select to fsm_tenant_{{ tenant }} using (
    {% if model.name == 'dim_date' %}
    true
    {% elif model.name in ['mart_technician_performance','mart_sla_monitoring','mart_field_operations_map'] %}
    tenant_key='{{ tenant }}/{{ tenant }}'
    {% else %}
    tenant_id={{ tenant }}
    {% endif %}
);
{% endfor %}
{% endmacro %}
