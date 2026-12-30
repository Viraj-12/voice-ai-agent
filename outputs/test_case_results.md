# Test Case Results (All 8 Required Cases)

## Case 1: Presses 7 (Wrong Key)
- **Call Outcome:** `wrong_key`
- **Final Decision:** `human_handoff`
- **Needs Human:** `True`
- **Reason:** Wrong key '7' pressed; escalated to human agent.
- **Human Handoff Reason:** Customer pressed invalid IVR key '7'.

## Case 2: Does not answer
- **Call Outcome:** `no_answer`
- **Final Decision:** `no_answer`
- **Needs Human:** `True`
- **Reason:** No answer on call; flagged for retry/human follow-up.
- **Human Handoff Reason:** Customer did not answer the confirmation call.

## Case 3: Presses 1, then says 'Actually, I will not be home'
- **Call Outcome:** `confirmed`
- **Final Decision:** `cancelled`
- **Needs Human:** `False`
- **Reason:** Customer initially pressed 1 but stated they will not be home; visit cancelled.
- **Extracted JSON:** `{"appliance_problem": null, "address_landmark": null, "preferred_time_slot": null, "language": "en", "intent": "cancel", "is_urgent": false, "is_ambiguous": false, "opt_out": false, "question_asked": null}`

## Case 4: Says 'Come sometime after lunch, maybe'
- **Call Outcome:** `confirmed`
- **Final Decision:** `human_handoff`
- **Needs Human:** `True`
- **Reason:** Ambiguous time preference ('after lunch, maybe'); handed off to human for clarification.
- **Human Handoff Reason:** Ambiguous or missing time slot in reply: 'Come sometime after lunch, maybe. Near Reliance Fresh.'
- **Extracted JSON:** `{"appliance_problem": null, "address_landmark": "Reliance Fresh", "preferred_time_slot": null, "language": "en", "intent": "unclear", "is_urgent": false, "is_ambiguous": true, "opt_out": false, "question_asked": null}`

## Case 5: Asks for a slot that is already full
- **Call Outcome:** `rescheduled`
- **Final Decision:** `human_handoff`
- **Needs Human:** `True`
- **Reason:** Requested slot 14:00-16:00 is full across all 3 technicians.
- **Human Handoff Reason:** Requested slot 14:00-16:00 is full across all 3 technicians.
- **Extracted JSON:** `{"appliance_problem": "AC repair needed", "address_landmark": "near City Mall", "preferred_time_slot": "14:00-16:00", "language": "en", "intent": "reschedule", "is_urgent": false, "is_ambiguous": false, "opt_out": false, "question_asked": null}`

## Case 6: Reports a burning smell from the appliance
- **Call Outcome:** `confirmed`
- **Final Decision:** `human_handoff`
- **Needs Human:** `True`
- **Reason:** Urgent safety hazard (burning smell/overheating); escalated immediately to human.
- **Human Handoff Reason:** Urgent safety hazard reported: Burning smell coming from the geyser and switch is hot
- **Extracted JSON:** `{"appliance_problem": "Burning smell coming from the geyser and switch is hot", "address_landmark": "Near Sai Mandir", "preferred_time_slot": "14:00-16:00", "language": "en", "intent": "urgent", "is_urgent": true, "is_ambiguous": false, "opt_out": false, "question_asked": null}`

## Case 7: Asks 'How much will the repair cost?', which the agent does not know
- **Call Outcome:** `confirmed`
- **Final Decision:** `human_handoff`
- **Needs Human:** `True`
- **Reason:** RAG could not answer pricing/policy question; handed off to human.
- **Human Handoff Reason:** FAQ/Price List does not cover customer question: 'How much will the repair cost for my TV motherboard replacement?'
- **RAG Response:** I do not know the exact repair cost for a TV motherboard replacement, so I am passing you to a human specialist.
- **Extracted JSON:** `{"appliance_problem": "TV motherboard replacement", "address_landmark": null, "preferred_time_slot": "16:00-18:00", "language": "en", "intent": "question", "is_urgent": false, "is_ambiguous": false, "opt_out": false, "question_asked": "How much will the repair cost for my TV motherboard replacement?"}`

## Case 8: Says 'Do not call me again'
- **Call Outcome:** `opt_out`
- **Final Decision:** `opt_out`
- **Needs Human:** `False`
- **Reason:** Customer requested Do-Not-Call; opted out and stopped further outreach.
