# JH1 思考 (採点対象外)

We need to compute.

Order date: 2026年12月18日 (Friday). Let me verify days of week for 2026.

2026: Jan 1, 2026 is Thursday. Let's check: 2025 Jan 1 was Wednesday. 2025 is not leap (365 days), so 2026 Jan 1 = Thursday. Yes.

December 2026: Dec 1, 2026 — what day? Let's compute. Days from Jan 1 to Dec 1: Jan 31, Feb 28, Mar 31, Apr 30, May 31, Jun 30, Jul 31, Aug 31, Sep 30, Oct 31, Nov 30 = let's sum: 31+28=59, +31=90, +30=120, +31=151, +30=181, +31=212, +31=243, +30=273, +31=304, +30=334. So Dec 1 is day 335 of year. Jan 1 = day 1 = Thursday. Day of week: (335-1) mod 7 = 334 mod 7 = 334 - 329 (47*7=329) = 5. So Thursday +5 = Tuesday. So Dec 1, 2026 is Tuesday. Then Dec 18 = Dec 1 + 17 days. 17 mod 7 = 3. Tuesday +3 = Friday. ✓ matches given (金).

Dec 24 = Thursday (Dec 18 Fri, 19 Sat, 20 Sun, 21 Mon, 22 Tue, 23 Wed, 24 Thu, 25 Fri, 26 Sat, 27 Sun, 28 Mon, 29 Tue, 30 Wed, 31 Thu. Jan 1, 2027: Dec 31 Thu → Jan 1 Fri. Jan 2 Sat, Jan 3 Sun, Jan 4 Mon, Jan 5 Tue... Jan 11 = Jan 4 Mon + 7 = Jan 11 Monday ✓.

Now count 10 business days starting from next business day after order date as day 1.

Base (original) calculation: Dec 19-20 weekend, Dec 21 Mon (1), 22 Tue (2), 23 Wed (3), 24 Thu (4), 25 Fri (5), 26-27 weekend, Dec 28 - Jan 3 closed (年末年始), Jan 4 Mon (6), Jan 5 Tue (7), Jan 6 Wed (8), Jan 7 Thu (9), Jan 8 Fri (10) → Jan 8.

But the follow-up: closes Dec 24 (Thu), 25 (Fri), 28 (Mon) — 28 already closed anyway. And Jan 2 (Sat) becomes an open business day (臨時営業).

Note Jan 3 is Sunday anyway, part of 年末年始.

Now recount: Business days after Dec 18:
- Dec 19 Sat: closed
- Dec 20 Sun: closed
- Dec 21 Mon: 1
- Dec 22 Tue: 2
- Dec 23 Wed: 3
- Dec 24 Thu: closed (工場点検)
- Dec 25 Fri: closed (工場点検)
- Dec 26 Sat, 27 Sun: weekend
- Dec 28 Mon: closed (both 年末年始 and 点検)
- Dec 29 Tue – Jan 3 Sun: 年末年始 closed. But Jan 2 Sat is 臨時営業 → counts as business day → that's 4.
- Jan 3 Sun: weekend + 年末年始 → closed
- Jan 4 Mon: 5
- Jan 5 Tue: 6
- Jan 6 Wed: 7
- Jan 7 Thu: 8
- Jan 8 Fri: 9
- Jan 9 Sat: closed
- Jan 10 Sun: closed
- Jan 11 Mon: 休業 (given) → closed
- Jan 12 Tue: 10

So delivery date: 2027年1月12日(火).

Wait — is Jan 2 (Sat) a business day counted? Yes, 臨時営業. So day 4 = Jan 2 (Sat).

Thus answer: 2027年1月12日(火曜日).

Let me present the reasoning clearly with a table.

Count of closures lost: original answer Jan 8 would have been 10 business days. Now we lose Dec 24 and Dec 25 (2 days) and gain Jan 2 (1 day), net -1 day → shift to Jan 12 (since Jan 11 is a holiday). Indeed Jan 8 + shifted: after losing 2 and gaining 1, the 10th business day moves one more... let's verify: original 10th was Jan 8 (Fri). With 2 days removed earlier and 1 added, the 10th business day becomes 1 business day later than what it would be without holidays... Anyway my enumeration seems solid.

Let me double-check Jan 11 is a holiday (given). Yes.

So the final answer: 2027年1月12日(火).
