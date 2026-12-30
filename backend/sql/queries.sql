-- Demo SQL Query: List tomorrow's final schedule grouped/ordered by technician and time slot

SELECT
    t.technician_id,
    t.name AS technician_name,
    t.specialty,
    fs.scheduled_date,
    fs.time_slot,
    fs.visit_id,
    c.name AS customer_name,
    c.phone,
    fs.appliance,
    fs.problem,
    fs.landmark,
    fs.source,
    fs.decision_reason
FROM final_schedule fs
JOIN technicians t ON fs.technician_id = t.technician_id
JOIN customers c ON fs.customer_id = c.customer_id
WHERE fs.scheduled_date = CURRENT_DATE + INTERVAL '1 day'
ORDER BY t.technician_id, fs.time_slot;
