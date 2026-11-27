-- Pregunta: ¿cuánto sube el precio de bolsa cuando hay El Niño frente a La Niña o Neutral?
-- Tablas: fact_mercado_horario + dim_fecha (fase ENSO del mes) + stg_trm (dolar)
select
    f.fase_enso,
    count(distinct f.periodo)                       as meses,
    round(avg(m.precio_cop_kwh), 1)           as precio_promedio_cop_kwh,
    round(median(m.precio_cop_kwh), 1)        as precio_mediano_cop_kwh,
    round(max(m.precio_cop_kwh), 1)           as precio_maximo_cop_kwh,
    round(avg(m.precio_cop_kwh * 1000 / t.trm_cop_usd), 1) as precio_promedio_usd_mwh,
    round(sum(m.demanda_kwh) / 1e9 / count(distinct f.periodo), 2) as demanda_mensual_twh
from main.fact_mercado_horario as m
join main.dim_fecha as f
    on f.fecha = m.fecha
-- La TRM del dia, para pasar el precio a dolares (USD/MWh)
left join main.stg_trm as t
    on t.fecha = m.fecha
group by f.fase_enso
order by precio_promedio_cop_kwh desc;
