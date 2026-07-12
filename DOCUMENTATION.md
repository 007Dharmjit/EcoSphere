# EcoSphere — Documentation & Manual Testing Guide

EcoSphere is an **ESG (Environmental, Social & Governance) Management Platform**
built as an Odoo 19 Community module. It integrates ESG into day-to-day ERP
operations: it measures sustainability metrics, encourages employee
participation through gamification, and produces management-ready reports and a
live dashboard.

This document explains **how the module is meant to work (mapped to the problem
statement)** and gives **step-by-step manual test instructions** for every
feature and business rule.

---

## 1. How EcoSphere maps to the problem statement

| Problem-statement area | Where it lives in EcoSphere |
| ---------------------- | --------------------------- |
| **Environmental** — carbon accounting, emission factors, sustainability goals, carbon reports | `Emission Factors`, `Carbon Transactions` (auto + manual), `Sustainability Goals`, Carbon pivot/graph + ESG Summary report |
| **Social** — CSR activities, employee participation, engagement | `CSR Activities`, `Participations` (proof + approval + points) |
| **Governance** — policies, audits, compliance tracking, governance reports | `Policies` + `Acknowledgements`, `Audits`, `Compliance Issues` (owner + due date + overdue cron) |
| **Gamification** — challenges, badges, XP, rewards, leaderboards | `Challenges`, employee `XP`, auto-awarded `Badges`, `Rewards` + redemption, `Leaderboard` |
| **Unified dashboard** | OWL dashboard: overall ESG gauge, E/S/G pillars, department + employee leaderboards, count cards |
| **Scoring** | Per-department Environmental / Social / Governance scores → weighted `Total` (default 40/30/30, configurable) → overall ESG score |
| **Master vs Transactional data** | Master: Department, Category, Emission Factor, Product Profile, Goal, Policy, Badge, Reward. Transactional: Carbon Transaction, CSR Activity, Participation, Challenge, Challenge Participation, Policy Acknowledgement, Audit, Compliance Issue, Department Score, Reward Redemption |

### The intended business workflow

```
Master configuration (departments, categories, factors, products, goals, policies, challenges)
        │
        ▼
Daily ERP operations (Purchase • Expense • Fleet)  ──►  Carbon Transactions (auto)
        │
        ▼
Employee participation (CSR) · Challenge participation · Policy acknowledgements · Audits
        │
        ▼
Environmental / Social / Governance scores  ──►  Department Total  ──►  Overall ESG Score
        │
        ▼
Dashboard & Reports
```

---

## 2. Installation

From your Odoo 19 source directory, with the virtualenv active:

```bash
cd ~/Documents/Odoo/odoo-19
source sf19/bin/activate
./odoo-bin --addons-path=addons,../../EcoSphere/ -d ecosphere -i ecosphere,ecosphere_dashboard
```

Then open <http://localhost:8069> and log in as **admin / admin** (fresh DB).
Open the **EcoSphere** app from the main menu.

- `ecosphere` alone is fully functional; `ecosphere_dashboard` only adds the OWL
  dashboard screen.
- Demo data loads automatically (as data), so every screen is already populated.

### Test users (created by demo data — change/remove in production)

| Login | Password | Role | Sees |
| ----- | -------- | ---- | ---- |
| `admin` | `admin` | System admin | Everything |
| `esg_manager` | `esg_manager` | ESG Manager | Approves, manages activities/challenges/audits/issues, dashboard, reports |
| `esg_employee` | `esg_employee` | Employee (linked to *Alice Green*) | Only **My ESG**: own participations, challenges, rewards catalog, own redemptions |

To switch users quickly, use a private/incognito browser window per user.

---

## 3. Step-by-step manual tests

Each test lists the **user**, the **steps**, and the **expected result**. Tests
are grouped by module and correspond to the mandatory business rules.

### 3.1 Dashboard (unified view)

**User: `esg_manager`**

1. EcoSphere → **Dashboard**.
2. **Expected:** a green overall-ESG gauge (≈71/100 with demo data), three
   pillar cards (Environmental / Social / Governance averages), a **Department
   Leaderboard** (Sales, Sustainability, Operations with E/S/G/Total), a **Top
   Employees** XP table (Alice Green on top), and four count cards (open
   compliance issues, active challenges, CSR activities this month, kg CO₂e this
   month).
3. Click **Recompute Scores** → the numbers refresh without error.
4. Click the **Open Compliance Issues** / **Active Challenges** cards → they open
   the matching list.

### 3.2 Environmental

#### Business rule 1 — Auto Emission Calculation (Settings toggle, default ON)

**User: `admin`** (needs Purchase access)

1. Confirm the toggle: EcoSphere → Configuration → **Settings** → *Auto Emission
   Calculation* is ON.
2. Make sure a purchase emission factor exists: Configuration → **Emission
   Factors** → *Generic Purchased Goods* (source = Purchase).
3. Purchases app → **New** purchase order → add a vendor and an order line with a
   product and quantity → **Confirm Order**.
4. EcoSphere → Environmental → **Carbon Transactions**.
5. **Expected:** a new **confirmed** carbon transaction appears (reference
   `CT-0000x`), source = Purchase, CO₂e = quantity × factor. Re-confirming the
   same PO (Set to Draft → Confirm again) does **not** create a duplicate.
6. Turn the toggle OFF in Settings and confirm another PO → **no** carbon
   transaction is created (manual entry only).

*(The same auto-creation happens when an `hr.expense` is posted and when a
`fleet.vehicle.log.services` record is created, using the Expense / Fleet Fuel
factors.)*

#### Manual carbon transaction + analysis

1. Environmental → Carbon Transactions → **New** → pick a department, an emission
   factor and a quantity → **Confirm**. CO₂e is computed automatically.
2. Switch to the **Pivot** / **Graph** view (top-right) → carbon by department /
   month. This is the "custom report builder" via native group-by & filters.

#### Sustainability goals

1. Environmental → **Sustainability Goals** → open *Cut Operations emissions…*.
2. **Expected:** progress bar reflects current emissions vs target; state can be
   moved Draft → Active → Achieved / Missed with the header buttons.

### 3.3 Social

#### Business rule 2 — Evidence Requirement (Settings toggle)

**User: `esg_manager`**

1. Configuration → Settings → turn **Require Evidence for Approval** ON.
2. Social → **Participations** → open a *Pending* participation with **no proof**
   attached → click **Approve**.
3. **Expected:** approval is blocked with a validation error asking for a proof
   file.
4. Attach a proof file → **Approve** → status becomes *Approved*, points are
   credited, the employee's XP increases, and the employee is notified.
5. (Optional) turn the toggle OFF → approval works without proof.

#### CSR activities

1. Social → **CSR Activities** → open *River Cleanup Day* → move it Draft → Open
   → Closed with the header buttons. Try the **Calendar** view too.
2. Add participants in the **Participants** tab and Approve/Reject them inline.

### 3.4 Governance

#### Business rule 5 — Compliance issue ownership + overdue cron

**User: `esg_manager`**

1. Governance → **Compliance Issues**.
2. **Expected:** every issue has an **Owner** and a **Due Date** (both required —
   try creating one without them and saving fails). Overdue open issues are shown
   in red with the *Overdue* flag; the demo has at least one overdue and one
   *critical* issue.
3. Run the overdue cron manually (as `admin`): Settings → Technical → Scheduled
   Actions → **EcoSphere: Flag Overdue Compliance Issues** → *Run Manually*.
4. **Expected:** overdue issues get an *is_overdue* flag and the owner receives a
   To-Do activity/notification.

#### Policies & acknowledgements

1. Governance → **Policies** → open a policy → **Request Acknowledgement**.
2. **Expected:** pending `Policy Acknowledgement` records are created for
   employees; the policy's acknowledged-% updates as they acknowledge.
3. Governance → **Policy Acknowledgements** → **Acknowledge** a pending one.

#### Audits

1. Governance → **Audits** → open *Q2 Environmental Audit* → move Draft → In
   Progress → Done; open its **Findings** (linked compliance issues).

### 3.5 Gamification

#### Challenges (full lifecycle)

**User: `esg_manager`**

1. Gamification → **Challenges** (Kanban grouped by state).
2. Open a Draft challenge → **Activate** → **Submit for Review** → **Complete**.
   The **Archive** button works from any state.
3. In the **Participations** tab, **Approve** a participation → XP is awarded to
   the employee.

#### Business rule 3 — Badge Auto-Award (Settings toggle, default ON)

1. Confirm *Auto-Award Badges* is ON in Settings.
2. Approve enough challenge/CSR participations for one employee so their XP
   crosses a badge threshold (demo: **Alice Green** already has 150 XP).
3. **Expected:** the badge is auto-assigned, a chatter message *"Badge unlocked:
   …"* is posted, and the employee is notified. Check the employee's **ESG** tab
   (or the Leaderboard's badge count).

#### Business rule 4 — Reward Redemption

**User: `esg_employee`** (Alice, has points)

1. My ESG → **Rewards Catalog** (card grid).
2. Click **Redeem** on an affordable reward (e.g. *Reusable Water Bottle*, 50
   pts).
3. **Expected:** a success notification; the reward's stock decreases by 1 and
   Alice's available points decrease by the cost. My ESG → **My Redemptions**
   shows the record.
4. Try to redeem *Team Lunch (Sold Out)* (stock 0) → **blocked** with a clear
   "out of stock" error. Try a reward costing more than your points → blocked
   with a "not enough points" error.

#### Leaderboard

1. Gamification → **Leaderboard** (or My ESG → Leaderboard) → employees ranked by
   XP with points and badge counts. Works for managers and employees (non-HR).

### 3.6 Security & roles

**User: `esg_employee`**

1. **Expected:** the employee only sees the **My ESG** menu (My Participations,
   My Challenges, Rewards Catalog, My Redemptions, Leaderboard) — not the
   management menus.
2. In **My Participations** they see **only their own** records (record rules).
3. They **cannot** approve their own participation or self-award XP — the
   Approve/Reject buttons are hidden, and attempting it via the API is rejected.
4. **User `esg_manager`** sees the management menus and can approve; **`admin`**
   additionally sees Configuration (departments, categories, factors, settings).

### 3.7 Scoring engine

**User: `esg_manager`**

1. Reporting → **Department Scores** → each department has Environmental / Social
   / Governance / Total (weighted).
2. How each score is computed (0–100):
   - **Environmental:** 100 if emissions ≤ the department's reduction goal;
     scaled down as emissions exceed it. With no goal, benchmarked against the
     average department (lowest emitter = best).
   - **Social:** approved-CSR participation rate of the department's employees.
   - **Governance:** 100 minus severity-weighted open issues (low −2, medium −5,
     high −10, critical −20), blended 50/50 with the policy-acknowledgement rate.
   - **Total:** weighted sum using the configured E/S/G weights.
3. Change the weights: Configuration → Settings → set e.g. 50/25/25 (must sum to
   100 — otherwise a validation error) → **Save**. Scores for the current period
   recompute immediately; the dashboard overall score reflects the new weights.
4. Recompute anytime via the Dashboard **Recompute Scores** button, the
   *Recompute ESG Scores* server action, or the daily cron.

### 3.8 Reports

**User: `esg_manager`**

1. Reporting → **Department Scores** → select records → **Print → ESG Summary
   Report** → a QWeb PDF with the E/S/G table, weights and overall score.
2. Reporting → **Carbon Analysis / Participation Analysis / Compliance Analysis**
   → pivot & graph views; use group-by and filters, then **Export** (list view)
   for Excel/CSV.

---

## 4. Configuration reference (Settings → EcoSphere)

| Setting | Effect |
| ------- | ------ |
| Auto Emission Calculation | Auto-create carbon transactions from PO/expense/fleet |
| Require Evidence for Approval | Block approval of a participation with no proof |
| Auto-Award Badges | Assign badges automatically when the unlock rule is met |
| Environmental / Social / Governance Weight | Scoring weights, must sum to 100 (default 40/30/30) |
| Notifications (4 toggles) | Which events notify (compliance, approvals, badges, policy reminders) |

---

## 5. Automated (scheduled) jobs

| Cron (Settings → Technical → Scheduled Actions) | Frequency | Purpose |
| ----------------------------------------------- | --------- | ------- |
| EcoSphere: Flag Overdue Compliance Issues | Daily | Flag overdue issues + remind owners |
| EcoSphere: Recompute Department Scores | Daily | Refresh all department scores |
| EcoSphere: Recompute XP & Badges | Daily | Safety-net recompute of XP and badges |
| EcoSphere: Policy Acknowledgement Reminders | Weekly | Create/ remind pending acknowledgements |

---

## 6. Troubleshooting

- **Dashboard empty?** Click **Recompute Scores**, or run the *Recompute
  Department Scores* cron. Demo data ships with scores pre-computed.
- **No carbon transaction after confirming a PO?** Check that *Auto Emission
  Calculation* is ON and that an active **Purchase** emission factor exists.
- **Can't approve a participation?** Only ESG Managers can approve; and with
  *Require Evidence* ON a proof file is mandatory.
- **Employee sees no data?** That is expected — employees only see their own
  records under **My ESG**.
