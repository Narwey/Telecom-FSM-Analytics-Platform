# Four report pages

| Page | Layout and interactions | Checks |
|---|---|---|
| Executive Ticket Tracking | Put total, current Open, In Progress, Reopened, Resolved and Cancelled counts across the top. Use a status bar and monthly lines for created and latest resolved. Plot Month End Backlog by month_start using event history. Add tenant and region slicers. | Status counts sum to total. Ticket Backlog shows current open work in the selected creation cohort. |
| Technician Performance | Rank dim_technicians.name by Tickets Resolved. Add a table of assignments, workload, MTTR, reopening rate and first-time fix rate. Use creation month, technician region assignment or tenant as filters. Show the eligible population alongside the fix percentage. | Attribute resolution to the final responsible technician. Unknown and unassigned members keep totals reconcilable. |
| SLA Monitoring | Show SLA Compliance and Open Overdue cards, cohort compliance by creation month, and breached counts grouped by priority, region and type. Use sla_state in a stacked bar for all five outcomes. | Weighted totals equal total met divided by resolved eligible. Cancelled tickets contribute zero to both. |
| Field Operations Map | Use Azure Maps with dim_clients latitude and longitude, Total Created Tickets as bubble size, plus city and SLA Compliance in tooltips. Filter valid_location to true for the map. Add a heat layer for incident concentration, regional workload bars, type mix and SLA/type slicers. | Allow dimension coordinates with identical values to aggregate. Retain unmapped tickets in regional totals. |

Use ticket measures from dax_measures.md. Make tenant and region slicers single-direction through the shared dimensions. For the map use the ticket fact in visual values and filter blank results. Keep all locations synthetic. An organization administrator may need to enable Azure Maps in Desktop.
