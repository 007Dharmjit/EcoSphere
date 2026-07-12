# EcoSphere — ESG Management Platform (Odoo 19 Community)

EcoSphere brings **Environmental, Social & Governance** management into day-to-day
Odoo ERP operations: carbon accounting, CSR & employee participation, governance
compliance, gamification (challenges / XP / badges / rewards), and a weighted
per-department ESG score shown on an OWL dashboard.

Built for Odoo **19.0 Community** — no Enterprise modules required.

## Modules

| Module | Purpose |
| ------ | ------- |
| `ecosphere` | Core addon — all models, security, business rules, crons, standard views, QWeb report and demo data. Installable and demoable **on its own**. |
| `ecosphere_dashboard` | Optional UI addon (`depends: ecosphere`) — the OWL 2 dashboard client action and its assets. Contains no business logic; it only reads `esg.dashboard.get_data()`. |

## Install

1. Put both addon folders on your `--addons-path` (the repo root works, since the
   folders sit at the top level):

   ```bash
   cd /path/to/odoo-19
   source sf19/bin/activate       # your Odoo virtualenv
   ./odoo-bin --addons-path=addons,/path/to/EcoSphere/ -d ecosphere -i ecosphere,ecosphere_dashboard
   ```

   Install just the core if you prefer: `-i ecosphere`.

2. Open <http://localhost:8069>, log in as `admin` / `admin` (fresh DB), and open
   the **EcoSphere** app.

No extra Python packages are required beyond a standard Odoo 19 install.

## Demo logins

Demo data is loaded as regular data (so the dashboard is populated on first
install). Two demo users showcase the security groups — **change or remove them
on a real deployment**:

| Login | Password | Role |
| ----- | -------- | ---- |
| `esg_manager` | `esg_manager` | ESG Manager (approves, manages activities/audits) |
| `esg_employee` | `esg_employee` | Employee (joins challenges/CSR, redeems rewards) — linked to *Alice Green*, so **My ESG** shows only her records |

## What to try

- **Dashboard** — overall ESG gauge, E/S/G pillars, department & employee
  leaderboards, live count cards. *Recompute Scores* re-rolls the numbers.
- **Environmental → Carbon Transactions** — confirm a Purchase Order (with
  *Auto Emission Calculation* on in Settings) and watch a carbon transaction
  appear automatically. Pivot/Graph views give carbon analysis.
- **Social → Participations** — approve a CSR participation. With *Require
  Evidence* enabled in Settings, approval is blocked until a proof file is
  attached.
- **Gamification → Challenges / Rewards** — run a challenge through
  Draft → Active → Under Review → Completed (Archive from any state); redeem a
  reward to spend points (blocked when out of stock); badges auto-award when XP
  crosses a threshold.
- **Governance → Compliance Issues** — every issue needs an owner + due date; a
  daily cron flags overdue issues and schedules an activity for the owner.
- **Reporting** — Department Scores (+ *Print → ESG Summary Report* PDF),
  Carbon / Participation / Compliance analysis. Native list export covers
  Excel / CSV; saved filters + group-bys act as the custom report builder.

## Configuration (Settings → EcoSphere)

Toggle **Auto Emission Calculation**, **Require Evidence**, **Auto-Award
Badges**; set the **E / S / G scoring weights** (validated to sum to 100, default
40 / 30 / 30); and choose which **notifications** fire.

## Domain assumptions

- **Fleet fuel**: Odoo 19 merged fuel logs into `fleet.vehicle.log.services`, so
  each service log is treated as a fuel/emission event using its **cost** and the
  active *Fleet Fuel* emission factor (spend-based).
- **Expenses / purchases**: emissions are spend- or quantity-based via the
  matching active emission factor; a purchased product's own ESG profile factor
  takes precedence when set.
- **Scoring**: Environmental = performance vs. reduction goal (or benchmarked
  against the average department when no goal); Social = approved CSR
  participation rate; Governance = 100 minus severity-weighted open issues,
  blended 50/50 with the policy-acknowledgement rate.

## Development

See [CLAUDE.md](CLAUDE.md) for architecture, Odoo 19 conventions and the
smoke-test workflow (`-u ecosphere --stop-after-init` before every change).

## License

LGPL-3.
