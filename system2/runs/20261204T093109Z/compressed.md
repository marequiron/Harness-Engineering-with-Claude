# Compressed support context

## Critical facts (placed first to survive lost-in-the-middle)
- Orders: A-1042, B-2087, C-3311
- Warranty claims: W-7719
- Billing cases: BILL-441
- Amounts: $89.99, $54.00
- New address: 742 Cedar Lane, Apt 3B, Springfield, IL 62704; effective 2026-03-25

## Issue threads
- [general] status open
- [order] orders A-1042; products TrailRunner 7 running shoes; amounts $89.99; dates 2026-03-02, 2026-03-06; signals wrong size, pending, in transit, refund; status refund pending
- [order] orders B-2087; products AeroBrew coffee maker; dates 2026-03-10, 2026-03-14; tracking TRK-88213; signals damaged, in transit; status replacement in transit
- [order] orders C-3311; products LumaDesk lamp; dates 2026-03-18, 2026-03-22; signals missing, power adapter, awaiting the part; status awaiting part
- [warranty] orders B-2087; warranty claims W-7719; products PulseFit watch; dates 2026-03-20; signals approved, double charged; status approved
- [billing] billing cases BILL-441; amounts $54.00; dates 2026-03-21; signals duplicate charge, duplicate, refund, new address; status refund promised
- [address] dates 2026-03-25; signals new address; address 742 Cedar Lane, Apt 3B, Springfield, IL 62704; status address updated
- [summary] orders A-1042, B-2087, C-3311; warranty claims W-7719; billing cases BILL-441; amounts $89.99, $54.00; dates 2026-03-22, 2026-03-25; tracking TRK-88213; signals pending, in transit, power adapter, approved, duplicate charge, duplicate, refund, new address; address 742 Cedar Lane is effective 2026-03-25; status refund pending

## Open questions
- Which refunds are still pending?
- Which replacements are currently in transit?
- Which replacement parts are outstanding?
