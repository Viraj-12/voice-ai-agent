-- PostgreSQL Schema for Voice AI Agent Booking & Scheduling System

CREATE TABLE IF NOT EXISTS customers (
    customer_id VARCHAR(32) PRIMARY KEY,
    name VARCHAR(120) NOT NULL,
    phone VARCHAR(32) NOT NULL UNIQUE,
    do_not_call BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS technicians (
    technician_id VARCHAR(32) PRIMARY KEY,
    name VARCHAR(120) NOT NULL,
    specialty VARCHAR(200) NOT NULL
);

CREATE TABLE IF NOT EXISTS visits (
    visit_id VARCHAR(32) PRIMARY KEY,
    customer_id VARCHAR(32) NOT NULL REFERENCES customers(customer_id),
    appliance VARCHAR(100) NOT NULL,
    scheduled_date DATE NOT NULL,
    booked_slot VARCHAR(32) NOT NULL,
    status VARCHAR(32) NOT NULL DEFAULT 'pending_confirmation'
        CHECK (status IN ('pending_confirmation', 'confirmed', 'cancelled', 'rescheduled', 'no_answer', 'human_handoff', 'opt_out'))
);

CREATE TABLE IF NOT EXISTS waiting_list (
    wait_id VARCHAR(32) PRIMARY KEY,
    customer_id VARCHAR(32) NOT NULL REFERENCES customers(customer_id),
    appliance VARCHAR(100) NOT NULL,
    problem TEXT NOT NULL,
    landmark VARCHAR(200) NOT NULL,
    preferred_slot VARCHAR(32) NOT NULL,
    priority INT NOT NULL,
    status VARCHAR(32) NOT NULL DEFAULT 'waiting'
        CHECK (status IN ('waiting', 'assigned', 'unassigned'))
);

CREATE TABLE IF NOT EXISTS call_responses (
    response_id SERIAL PRIMARY KEY,
    visit_id VARCHAR(32) NOT NULL REFERENCES visits(visit_id),
    customer_id VARCHAR(32) NOT NULL REFERENCES customers(customer_id),
    dtmf_input VARCHAR(32) NOT NULL,
    call_outcome VARCHAR(32) NOT NULL,
    reply_message TEXT NOT NULL,
    recorded_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- Final schedule table with UNIQUE constraint to guarantee the same technician slot cannot be booked twice
CREATE TABLE IF NOT EXISTS final_schedule (
    schedule_id SERIAL PRIMARY KEY,
    technician_id VARCHAR(32) NOT NULL REFERENCES technicians(technician_id),
    scheduled_date DATE NOT NULL,
    time_slot VARCHAR(32) NOT NULL,
    visit_id VARCHAR(32) NOT NULL,
    customer_id VARCHAR(32) NOT NULL REFERENCES customers(customer_id),
    appliance VARCHAR(100) NOT NULL,
    problem TEXT,
    landmark VARCHAR(200),
    source VARCHAR(32) NOT NULL CHECK (source IN ('booked', 'rescheduled', 'waitlist')),
    decision_reason TEXT NOT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT uq_technician_slot UNIQUE (technician_id, scheduled_date, time_slot)
);
