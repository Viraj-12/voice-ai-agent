"""Mock dataset for the Home Appliance Repair Voice AI Agent assignment.

Contains:
- 3 technicians with distinct skills and available tomorrow time slots
- 10 booked visits for tomorrow
- 4 waiting list customers to fill freed slots
"""

from datetime import date, timedelta

TOMORROW_DATE = (date.today() + timedelta(days=1)).isoformat()

TIME_SLOTS = ["09:00-11:00", "11:00-13:00", "14:00-16:00", "16:00-18:00"]

TECHNICIANS = [
    {
        "technician_id": "TECH-1",
        "name": "Ramesh Kumar",
        "specialty": "AC, Refrigerator",
        "available_slots": ["09:00-11:00", "11:00-13:00", "14:00-16:00", "16:00-18:00"],
    },
    {
        "technician_id": "TECH-2",
        "name": "Suresh Patel",
        "specialty": "Washing Machine, Microwave, Dishwasher",
        "available_slots": ["09:00-11:00", "11:00-13:00", "14:00-16:00", "16:00-18:00"],
    },
    {
        "technician_id": "TECH-3",
        "name": "Vikram Singh",
        "specialty": "TV, RO Water Purifier, Geyser",
        "available_slots": ["09:00-11:00", "11:00-13:00", "14:00-16:00", "16:00-18:00"],
    },
]

# 10 booked visits for tomorrow
MOCK_VISITS = [
    {
        "visit_id": "VIS-101",
        "customer_id": "CUST-01",
        "customer_name": "Ananya Sharma",
        "phone": "+91-9811000001",
        "appliance": "Split AC",
        "booked_slot": "09:00-11:00",
        "simulated_key": "1",
        "simulated_reply": "AC cooling nahi kar raha hai, near City Mall gate 2, subah 9 se 11 baje theek rahega.",
    },
    {
        "visit_id": "VIS-102",
        "customer_id": "CUST-02",
        "customer_name": "Rajesh Verma",
        "phone": "+91-9811000002",
        "appliance": "Washing Machine",
        "booked_slot": "09:00-11:00",
        "simulated_key": "2",
        "simulated_reply": "",
    },
    {
        "visit_id": "VIS-103",
        "customer_id": "CUST-03",
        "customer_name": "Priya Nair",
        "phone": "+91-9811000003",
        "appliance": "Refrigerator",
        "booked_slot": "11:00-13:00",
        "simulated_key": "3",
        "simulated_reply": "Fridge is making a loud humming noise. Opposite Metro Pillar 42. Please shift to 14:00-16:00.",
    },
    {
        "visit_id": "VIS-104",
        "customer_id": "CUST-04",
        "customer_name": "Amitabh Joshi",
        "phone": "+91-9811000004",
        "appliance": "Microwave",
        "booked_slot": "11:00-13:00",
        "simulated_key": "1",
        "simulated_reply": "Microwave turntable is stuck. Behind HDFC Bank, Sector 14. 11:00-13:00 works.",
    },
    {
        "visit_id": "VIS-105",
        "customer_id": "CUST-05",
        "customer_name": "Neha Gupta",
        "phone": "+91-9811000005",
        "appliance": "RO Water Purifier",
        "booked_slot": "09:00-11:00",
        "simulated_key": "NO_ANSWER",
        "simulated_reply": "",
    },
    {
        "visit_id": "VIS-106",
        "customer_id": "CUST-06",
        "customer_name": "Karan Malhotra",
        "phone": "+91-9811000006",
        "appliance": "Geyser",
        "booked_slot": "14:00-16:00",
        "simulated_key": "1",
        "simulated_reply": "Geyser se jalne ki badboo aa rahi hai aur switch garam ho raha hai! Near Sai Mandir.",
    },
    {
        "visit_id": "VIS-107",
        "customer_id": "CUST-07",
        "customer_name": "Sunita Rao",
        "phone": "+91-9811000007",
        "appliance": "Washing Machine",
        "booked_slot": "14:00-16:00",
        "simulated_key": "1",
        "simulated_reply": "Water is not draining from washing machine. Near Green Park main gate. 14:00-16:00.",
    },
    {
        "visit_id": "VIS-108",
        "customer_id": "CUST-08",
        "customer_name": "Deepak Mehta",
        "phone": "+91-9811000008",
        "appliance": "LED TV",
        "booked_slot": "16:00-18:00",
        "simulated_key": "1",
        "simulated_reply": "Come sometime after lunch, maybe. Near Reliance Fresh.",
    },
    {
        "visit_id": "VIS-109",
        "customer_id": "CUST-09",
        "customer_name": "Meera Iyer",
        "phone": "+91-9811000009",
        "appliance": "Split AC",
        "booked_slot": "16:00-18:00",
        "simulated_key": "1",
        "simulated_reply": "AC remote sensor issue, near Apollo Pharmacy. 16:00-18:00 is fine.",
    },
    {
        "visit_id": "VIS-110",
        "customer_id": "CUST-10",
        "customer_name": "Farhan Khan",
        "phone": "+91-9811000010",
        "appliance": "Refrigerator",
        "booked_slot": "14:00-16:00",
        "simulated_key": "2",
        "simulated_reply": "",
    },
]

# 4 waiting list customers to fill freed slots
WAITING_LIST = [
    {
        "wait_id": "WAIT-01",
        "customer_id": "CUST-W1",
        "customer_name": "Pooja Desai",
        "phone": "+91-9822000001",
        "appliance": "Washing Machine",
        "problem": "Spin cycle not working",
        "landmark": "Near Lotus Hospital",
        "preferred_slot": "09:00-11:00",
        "priority": 1,
    },
    {
        "wait_id": "WAIT-02",
        "customer_id": "CUST-W2",
        "customer_name": "Rohan Kapoor",
        "phone": "+91-9822000002",
        "appliance": "Split AC",
        "problem": "Water leaking from indoor unit",
        "landmark": "Opposite Central Park",
        "preferred_slot": "14:00-16:00",
        "priority": 2,
    },
    {
        "wait_id": "WAIT-03",
        "customer_id": "CUST-W3",
        "customer_name": "Sneha Kulkarni",
        "phone": "+91-9822000003",
        "appliance": "RO Water Purifier",
        "problem": "Filter change and low flow",
        "landmark": "Near D-Mart",
        "preferred_slot": "09:00-11:00",
        "priority": 3,
    },
    {
        "wait_id": "WAIT-04",
        "customer_id": "CUST-W4",
        "customer_name": "Vikash Tiwari",
        "phone": "+91-9822000004",
        "appliance": "Refrigerator",
        "problem": "Freezer frosting excessively",
        "landmark": "Behind Axis Bank",
        "preferred_slot": "11:00-13:00",
        "priority": 4,
    },
]
