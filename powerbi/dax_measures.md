# Report measures

Create each measure separately in Power BI Desktop using the English DAX locale. Keep the SQL table names when importing. Use whole numbers for counts, one decimal for hours and one decimal percentage formatting for rates. DIVIDE returns blank for an empty denominator.

```dax
Total Created Tickets = COUNTROWS('mart_ticket_tracking')
```

```dax
Open Tickets = CALCULATE([Total Created Tickets], KEEPFILTERS('mart_ticket_tracking'[status] = "Open"))
```

```dax
In Progress Tickets = CALCULATE([Total Created Tickets], KEEPFILTERS('mart_ticket_tracking'[status] = "In Progress"))
```

```dax
Resolved Tickets = CALCULATE([Total Created Tickets], KEEPFILTERS('mart_ticket_tracking'[status] = "Resolved"))
```

```dax
Reopened Tickets = CALCULATE([Total Created Tickets], KEEPFILTERS('mart_ticket_tracking'[status] = "Reopened"))
```

```dax
Cancelled Tickets = CALCULATE([Total Created Tickets], KEEPFILTERS('mart_ticket_tracking'[status] = "Cancelled"))
```

```dax
Monthly Created Tickets = [Total Created Tickets]
```

```dax
Monthly Resolved Tickets = CALCULATE([Resolved Tickets], USERELATIONSHIP('dim_date'[date_key], 'mart_ticket_tracking'[resolved_date]))
```

```dax
Ticket Backlog = SUM('mart_ticket_tracking'[backlog])
```

```dax
Tickets Assigned = CALCULATE([Total Created Tickets], KEEPFILTERS('dim_technicians'[id] <> "~unassigned"))
```

```dax
Tickets Resolved = [Resolved Tickets]
```

```dax
First-Time Fix Rate = DIVIDE(SUM('mart_ticket_tracking'[fixes]), SUM('mart_ticket_tracking'[fix_eligible]))
```

```dax
MTTR Hours = DIVIDE(SUM('mart_ticket_tracking'[resolution_hours_sum]), [Resolved Tickets])
```

```dax
Average Resolution Duration = [MTTR Hours]
```

```dax
Reopening Rate = DIVIDE(SUM('mart_ticket_tracking'[ever_reopened]), SUM('mart_ticket_tracking'[ever_resolved]))
```

```dax
Technician Workload = CALCULATE([Ticket Backlog], KEEPFILTERS('dim_technicians'[id] <> "~unassigned"))
```

```dax
SLA Compliance = DIVIDE(SUM('mart_ticket_tracking'[sla_met]), SUM('mart_ticket_tracking'[sla_eligible]))
```

```dax
Breached On Resolution = CALCULATE([Resolved Tickets], KEEPFILTERS('mart_ticket_tracking'[sla_state] = "Breached"))
```

```dax
Open Overdue = CALCULATE([Ticket Backlog], KEEPFILTERS('mart_ticket_tracking'[sla_state] = "Open overdue"))
```

```dax
Reopening Events = CALCULATE(COUNTROWS('fact_ticket_events'), KEEPFILTERS('fact_ticket_events'[status] = "Reopened"))
```

```dax
Month End Backlog = VAR Cutoff = MAX('dim_date'[date_key]) + 1
VAR History = CALCULATETABLE('fact_ticket_events', REMOVEFILTERS('dim_date'), 'fact_ticket_events'[event_at] < Cutoff)
VAR Tickets = SUMMARIZE(History, 'fact_ticket_events'[ticket_key])
RETURN SUMX(Tickets,
    VAR Ticket = 'fact_ticket_events'[ticket_key]
    VAR LastEvent = TOPN(1, FILTER(History, 'fact_ticket_events'[ticket_key] = Ticket), 'fact_ticket_events'[sequence], DESC)
    RETURN INT(MAXX(LastEvent, 'fact_ticket_events'[status]) IN {"Open", "In Progress", "Reopened"}))
```
