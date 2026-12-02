# JIRA plan, sprint plan and defect handling

Project key suggestion: **SMS**. Issue types: Epic > Story > Task > Sub-task. Story points are suggestions.

## Epics
| Key | Epic |
|---|---|
| SMS-1 | Project setup and database |
| SMS-2 | Player registration and management |
| SMS-3 | Equipment catalogue |
| SMS-4 | Cart and checkout |
| SMS-5 | Administration and security |
| SMS-6 | Testing, documentation and report |

## SMS-1 Project setup and database
* **Story:** As a developer I can run the project locally so that I can start building. (3 pts)
  * Task: Create virtual environment and `requirements.txt` - sub-tasks: install Flask, Flask-SQLAlchemy, Flask-WTF, pytest
  * Task: Create application factory, config and extensions - sub-tasks: read secret key from environment, enable CSRF
* **Story:** As a developer I have a database with all required tables. (5 pts)
  * Task: Define models and constraints - sub-tasks: players, products, orders, order items, admin users, non-negative checks
  * Task: Write idempotent seed script - sub-tasks: sample products, run twice and confirm no duplicates
  * Task: Add `init-db`, `seed` and `create-admin` commands

## SMS-2 Player registration and management
* **Story:** As an administrator I can register a player. (5 pts)
  * Task: Registration form - sub-tasks: fields and labels, gender and sport lists, date picker
  * Task: Server-side validation - sub-tasks: required fields, age range, email format, contact format, duplicate email
  * Task: Generate unique player ID - sub-tasks: temporary code, final `PLY-xxxx` code from database id
* **Story:** As an administrator I can view and search players. (3 pts)
  * Task: Responsive players table - sub-tasks: columns, empty state
  * Task: Search by name, ID, sport
* **Story:** As an administrator I can edit and delete players. (3 pts)
  * Task: Edit form with pre-filled values - sub-tasks: duplicate-email check ignoring self
  * Task: Delete with confirmation - sub-tasks: POST-only route, confirmation dialog

## SMS-3 Equipment catalogue
* **Story:** As a customer I can browse equipment. (5 pts)
  * Task: Product cards - sub-tasks: local images with fallback, price display, stock status
  * Task: Search and category filter
  * Task: Product details page

## SMS-4 Cart and checkout
* **Story:** As a customer I can manage a cart. (5 pts)
  * Task: Add, update, remove - sub-tasks: quantity validation, stock limit
  * Task: Server-side totals - sub-tasks: integer paise, delivery fee rule, ignore browser prices
* **Story:** As a customer I can place an order. (8 pts)
  * Task: Checkout form and validation
  * Task: Order transaction - sub-tasks: conditional stock update, order and items, rollback on failure
  * Task: Duplicate-submission protection - sub-tasks: one-time token, unique constraint, disable button
  * Task: Confirmation, order history and lookup pages

## SMS-5 Administration and security
* **Story:** As an administrator I can log in securely. (5 pts)
  * Task: Password hashing and login/logout - sub-tasks: safe `next` redirect, generic error message
  * Task: Route protection decorator
* **Story:** As an administrator I can manage products and stock. (5 pts)
  * Task: Add/edit product form - sub-tasks: price and stock validation, image choice
  * Task: Inline stock update and delete rules - sub-tasks: block deleting ordered products
  * Task: Admin dashboard and order list

## SMS-6 Testing, documentation and report
* **Story:** As a tester I can verify the system with automated tests. (5 pts)
  * Task: Player tests, product tests, cart tests, order tests, admin tests
* **Story:** As a tester I record manual test results. (3 pts)
  * Task: Execute `docs/manual_test_cases.csv` and fill *Actual Result* and *Status* honestly
* **Story:** As a student I can submit the PBL report. (3 pts)
  * Task: Take screenshots (see `SCREENSHOT_GUIDE.md`), finalise README, export JIRA board

## Suggested sprint plan (3 sprints x 1 week)
| Sprint | Goal | Work |
|---|---|---|
| Sprint 1 | Foundations and Module 1 | SMS-1, SMS-2, player tests |
| Sprint 2 | Module 2 shopping flow | SMS-3, SMS-4, product/cart/order tests |
| Sprint 3 | Admin, quality and report | SMS-5, SMS-6, defect fixing, retesting, screenshots |

Each sprint: planning (set goal, pick stories), daily self-check (move cards), review (demo), retrospective (note what to improve).

## Defect handling (only for real defects you observe)
1. **Run** a test (automated or manual). If the result differs from the expected result, write the observed result in *Actual Result* and set *Status = Fail*.
2. **Create a JIRA issue** of type *Bug* with: summary, steps to reproduce, test data, expected vs actual result, screenshot or pytest output, severity, and link to the test case ID.
3. **Fix** the code on a branch or in a commit, referencing the key (e.g. `SMS-42 fix duplicate email check`). Move the bug to *In Progress*, then *Ready for Test*.
4. **Retest** the failed case and run the full pytest suite to check nothing else broke. Update the manual sheet (Status = Pass) and note the retest date.
5. **Close** the bug with a comment explaining the cause and the fix. If the retest fails, reopen it.
If you find no defects, do not invent any: record that no defects were found in the executed tests.
