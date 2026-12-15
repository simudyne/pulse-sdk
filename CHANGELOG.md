# CHANGELOG


## v0.9.0-dev.12 (2026-12-15)

### Bug Fixes

- **simulation**: Document the imbalance_response fallback
  ([`b326f29`](https://github.com/simudyne/pulse-sdk/commit/b326f2987e75957e6f547b9e6b6a6aa18a44f29a))

- Docstring only: a day without a fitted value runs with 0

Refs: CAP-148

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>

### Features

- **simulation**: Imbalance_response on run()
  ([`bb6cc8b`](https://github.com/simudyne/pulse-sdk/commit/bb6cc8ba040fa11122e19d76f7f6fb07bfcd7c64))

- run(imbalance_response=...) sends a number in [0, 1] or "calibrated" to POST /simulation/run; left
  out, the API's default ("calibrated") applies - Contract tests for the sent and omitted cases

Refs: CAP-148

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>


## v0.9.0-dev.11 (2026-12-04)

### Features

- **simulation**: Engine_overrides on run(), with queue_priority and tick_size
  ([`485e420`](https://github.com/simudyne/pulse-sdk/commit/485e420150f72fc263308b584ca0230cb40dfbfa))

- run(engine_overrides={...}) replaces matching_rules and sends engine_overrides to POST
  /simulation/run - New key tick_size: the run's minimum price increment - matching_rules is no
  longer an argument (a TypeError); the API rejects the old field too - Contract tests for both
  keys, the omitted case and the FM case

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>


## v0.9.0-dev.10 (2026-12-04)

### Features

- **validation**: Reference_sim_id and reference_file on validation.run
  ([`9d636a0`](https://github.com/simudyne/pulse-sdk/commit/9d636a0faa227d3c91afd441c546689b65c19e38))

Measure runs against a platform run or your own parquet instead of the historical day. The two files
  are compared as whole.


## v0.9.0-dev.9 (2026-12-03)

### Bug Fixes

- **simulation**: Matching_rules documents queue priority only
  ([`47d8f6f`](https://github.com/simudyne/pulse-sdk/commit/47d8f6fdef6ede75ef3df20cbfd61d731aa04b33))

- the amend setting is gone: the engine's amend rule is fixed

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>

### Features

- **simulation**: Matching_rules override on run()
  ([`03a8b39`](https://github.com/simudyne/pulse-sdk/commit/03a8b39ee8126633e0acd9691ce3623f9c6039f2))

- run(matching_rules={...}) sends queue_priority (price_time|price_size) and/or
  amend_reduce_keeps_priority to POST /simulation/run; keys left out keep the exchange's own rules -
  omitted when unset; sent on an FM run for the API to reject - contract tests for both

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>


## v0.9.0-dev.8 (2026-11-27)

### Bug Fixes

- Changes to the notebook wordings
  ([`f6a754e`](https://github.com/simudyne/pulse-sdk/commit/f6a754e5ae04e0df0f4696d14ed78b89e851f0dd))

### Features

- **examples**: Production API notebooks, run and saved with results
  ([`3dafc43`](https://github.com/simudyne/pulse-sdk/commit/3dafc439212cdae99b3c2f3e8d8c358f87570cfa))

- 00-first-run: models, a 3-draw FM run on the test day, poll, mid/book/spread, what models and GPUs
  your account has, how to request more, a T4 GPU run - 01-your-own-day: pick a symbol-day from the
  catalogue and run it - 02-exec-algos: TWAP, VWAP over 3 draws and a CSS schedule vs their
  baselines - 03-previous-results: get_jobs, rebuild a run from its id, the cached library - wait()
  polls until every run's results are readable, not just is_complete - Simudyne header with a
  Production banner and links to pulse.simudyne.com/docs - Executed against pulse-api.simudyne.com
  with simudyne-pulse 0.9.0

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>


## v0.9.0-dev.7 (2026-11-27)

### Bug Fixes

- **docs**: Order_schedule takes only rows or rows_csv, no random_offset
  ([`5e19c1c`](https://github.com/simudyne/pulse-sdk/commit/5e19c1c65c548a9e9a41e9099c97b45948763446))

- simulation.run docstring: any key on an order_schedule other than rows / rows_csv (side,
  random_offset, ...) is a 422; random_offset is a TWAP / VWAP option

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>

Claude-Session: https://claude.ai/code/session_01XFUfKECAtxRKhHspsXEkFa

- **simulation**: Event check basis follows the sourcing standard
  ([`9dff355`](https://github.com/simudyne/pulse-sdk/commit/9dff35533a86d0bc99b8ea568715557c359473d8))

- get_sim_events docstring: "doc" now means a qualifying source states the figure (legislation,
  official guidance, a final enforcement finding, a published peer-reviewed article); derived
  figures are "default" - Docstring only; no behaviour change

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>

- **simulation**: Schedule report docstring reads skips from end and end_reason
  ([`8bed2de`](https://github.com/simudyne/pulse-sdk/commit/8bed2de44ea1e1f300cd5713dac6ab0f5f078b16))

- get_sim_schedule_report no longer lists status/skip_reason; a skipped row is end "skipped" with
  the reason in end_reason

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>

Claude-Session: https://claude.ai/code/session_01XFUfKECAtxRKhHspsXEkFa

- **simulation**: Schedule report docstring says time order
  ([`70be852`](https://github.com/simudyne/pulse-sdk/commit/70be852cc1bf9404a00b7334afd5445e710f8ca5))

- get_sim_schedule_report rows come in time order; rows with the same time keep their file order

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>

Claude-Session: https://claude.ai/code/session_01XFUfKECAtxRKhHspsXEkFa

### Features

- **data**: One filter set and one row shape for available_data and calibrated_data
  ([`c36a955`](https://github.com/simudyne/pulse-sdk/commit/c36a9550e0de301a7f9699c819decb63b7978a13))

- Both calls take the same filters: date ranges, calibration_status (available only), stats bounds,
  reference data, calibratable, scanned_only, include_stats - Rows are per-date objects with the
  day's latest calibration state and error, and (demo tier) scanned, calibratable and its reason,
  event counts and stats; calibrated_data's available_dates becomes dates -
  include_calibration_state is gone: calibration state is always on each date - calibrate documents
  the new 422s (no market data, cannot be calibrated) and how to follow a failed day

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>

- **simulation**: Document v3 events, schedule rows and schedule-orders
  ([`04c4a6d`](https://github.com/simudyne/pulse-sdk/commit/04c4a6d475158b06e6e0c960795d486d463d550b))

- get_sim_events docstring: every event type (any data and simulation only), checks with basis and
  source, order_ids on order-level and window-level types, roles in refs, aggressor ids for the
  account rules - Notes on the schedule-orders endpoint (role, tested_against, rules, meets_rules,
  amends, thresholds), read through the client's session - run(): css rows documented, with
  peg_limit_ticks and amend rows; get_sim_event documents its signature

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>

- **simulation**: Get_sim_events and get_sim_event
  ([`636a7fc`](https://github.com/simudyne/pulse-sdk/commit/636a7fc9bad4ee2a4d163945d7f407116605ce06))

- simulation.get_sim_events(sim_id): the event detector's findings on a run, with the order ids
  behind spoofing-like events - simulation.get_sim_event(sim_id, event_id): one event with its
  signature - tests pin both paths and that css "rows" pass through unchanged

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>

- **simulation**: Get_sim_schedule_orders
  ([`ed30dc0`](https://github.com/simudyne/pulse-sdk/commit/ed30dc09d17dddfc443374b2f15ea536f114354e))

- client.simulation.get_sim_schedule_orders(sim_id) reads GET
  /simulation/results/{sim_id}/schedule-orders: every scheduled order with its role, tested_against,
  rules, meets_rules and amends, plus the thresholds the rules used - get_sim_events points to it
  instead of the raw URL - unit test for the path

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>

- **simulation**: Get_sim_schedule_report
  ([`168fd7d`](https://github.com/simudyne/pulse-sdk/commit/168fd7da665d2d0e3e7743fc419997e1b23e56da))

- client.simulation.get_sim_schedule_report(sim_id) returns the run's per-schedule-row report as a
  list of dicts, from GET /simulation/results/{sim_id}/schedule-report - Document
  schedule_rows_skipped / schedule_skip_reasons in exec_results, schedule_report.parquet in
  get_sim_data and has_schedule_report in list_sim_files

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>

Claude-Session: https://claude.ai/code/session_01XFUfKECAtxRKhHspsXEkFa

- **simulation**: Order_schedule replaces css in exec_algos
  ([`ed1754e`](https://github.com/simudyne/pulse-sdk/commit/ed1754ef0b706dc9011716f8dc6be3f7ef5ed528))

- Document type "order_schedule" with rows / rows_csv; css is refused by the API and a list of
  market orders is market rows - Drop the time -> quantity "orders" conversion from exec algo
  serialisation; no schedule-level side in docs or examples - Note execution metrics are for the
  side with the most volume and FM schedules must be one-sided market orders - Update tests to send
  order_schedule

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>

Claude-Session: https://claude.ai/code/session_01XFUfKECAtxRKhHspsXEkFa

- **simulation**: Schedules as CSV
  ([`4d7d285`](https://github.com/simudyne/pulse-sdk/commit/4d7d28526355470d425444a7177f8e643b111847))

- exec_algos css entries take rows_csv: CSV text, a .csv path (str or Path) or a pandas / polars
  DataFrame; the SDK sends CSV text - run() docstring describes rows_csv with an example

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>

Claude-Session: https://claude.ai/code/session_01XFUfKECAtxRKhHspsXEkFa


## v0.9.0-dev.6 (2026-11-24)

### Features

- **data**: Shared filters and per-date rows for available_data and calibrated_data
  ([`7d7d19a`](https://github.com/simudyne/pulse-sdk/commit/7d7d19ad1f26a78cf1ff9a27d09046eb180cc3c5))

- available_data and calibrated_data take the same filters: symbol, q, provider, exchange, date or
  date_from/date_to, and calibration_status ("calibrated", "failed", "in_progress"); available_data
  also keeps model_id, and both keep limit/offset - Both return {total, limit, offset, symbols};
  each instrument carries reference data, date_count, calibrated_count, first/last date, averages
  and a dates list of per-day objects with the day's latest calibration status, stage, error, update
  time, pulse_version and day stats - Breaking for callers: calibrated_data's available_dates is now
  dates; available_data's dates are objects, not strings; the include_calibration_state argument is
  removed (state is always on each date) - calibrate documents the 422 for a day with no raw data
  (weekend, holiday, not delivered) and how to see a failed day (calibration_status "failed",
  calibration_error) through available_data - README quick start reads dates from the new rows;
  tests cover the shared filters, the removed flag and the shared docstrings

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>


## v0.9.0-dev.5 (2026-11-11)

### Features

- **simulation**: Start_time for foundation-model runs
  ([`7d5343d`](https://github.com/simudyne/pulse-sdk/commit/7d5343dccc8490171b74bd6b9efc603d11709e92))

- simulation.run(start_time="HH:MM[:SS]") starts an FM run mid-session; sent only when set, so
  existing calls carry no new field - documented with the other FM-only arguments - test: sent when
  set, absent otherwise, never on an ABM run

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>


## v0.9.0-dev.4 (2026-10-21)

### Bug Fixes

- **deps**: Pin pip 26.2.2, uv 0.13.4 and certifi>=2026.10.19
  ([`cf16f74`](https://github.com/simudyne/pulse-sdk/commit/cf16f74deb6faefacce64676c8708cac3c575acc))

- Require certifi>=2026.10.19 - Upgrade pip to 26.2.2 and certifi in the test and release workflows

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>


## v0.9.0-dev.3 (2026-10-13)

### Bug Fixes

- **client**: Never resend a submit whose answer was lost
  ([`81f5840`](https://github.com/simudyne/pulse-sdk/commit/81f5840ef300197f4863dffa74f5dc92b7c40710))

- retries are now per method: reads (GET, and the bulk download) retry on 502/503/504, timeouts and
  connection errors as before; calls that create or change something (simulation.run,
  validation.run, run_lrm, api_keys.create/revoke, fm.live and the fm admin calls) retry only on 503
  or a connection that never opened, so a 502, 504 or read timeout after the API queued a job no
  longer queues a second one - 429 is retried only with Retry-After (honoured, capped at 60 s); the
  download-quota 429 is raised at once instead of after ~7 s of sleeps - validation.get_job writes
  figures and adds plot_paths only when something was drawn, not on every poll - validation.run
  reads generator groups once, so they are no longer exhausted by the count and sent empty -
  fm.register takes testdata, which the API already accepts - docstrings updated to the new retry
  behaviour

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>

### Features

- **validation**: Match_window, and docstrings corrected against the API
  ([`ee3fb6d`](https://github.com/simudyne/pulse-sdk/commit/ee3fb6d619d876cc1d9760d06d37061e9a6767ce))

- validation.run takes match_window: False/None (whole day), True (the historical day cut to the
  runs' own span) or [start, end] (both sides cut to that interval); the shape is checked locally,
  the interval by the API (422) - every public method's docstring checked against pulse-api-pod:
  tier gates (pro or demo; admin flag for fm registry/register/activate/ deactivate), return shapes
  (calibrate has no job id, run_lrm no sim_ids), the error codes each route really returns, and
  claims that were not true (key limit, malformed-date 422, synchronous validation failures, FIX 4.4
  — the venue is FIX 5.0 SP2 over FIXT.1.1) - examples made self-contained and correct:
  complete/completed and error/failed statuses, list_jobs params, plot file names

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>


## v0.9.0-dev.2 (2026-10-06)

### Features

- **sdk**: Resample_method and sessions replace sample_period and match_generated_sample
  ([`6a63873`](https://github.com/simudyne/pulse-sdk/commit/6a63873f1467476b427ae728016c3785547a427f))

Matches pulse-api-pod's ValidationConfig. validation.run() takes resample_method ("last" or
  "pulseflow") and sessions ([[start_h, start_m, end_h, end_m], ...], end exclusive). "pulseflow"
  puts the historical day on PulseFLOW's own training grid (pulse-check >= 1.24.1), so a PulseFLOW
  run is scored against the data it was trained on; it needs sessions, and sessions are refused
  without it, before any request is made.

sample_period and match_generated_sample are removed, as the API now rejects them: in lob mode the
  grid is read off the generated frames.

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>


## v0.9.0-dev.1 (2026-10-02)

### Bug Fixes

- **release**: Merge prod 0.8.0 into dev before promoting
  ([`8b75f47`](https://github.com/simudyne/pulse-sdk/commit/8b75f4779ecfd23065fde4842219cd253e56ba3d))

Only the version line and CHANGELOG conflicted; both keep dev's, since semantic-release derives
  versions from tags. With v0.8.0 reachable from dev, the promotion merges cleanly and the next
  stable cut is above 0.8.0.

Co-Authored-By: Claude Opus 5.5 (1M context) <noreply@anthropic.com>

Claude-Session: https://claude.ai/code/session_01L28mvB6kWYprwSiCiQCnUC


## v0.8.0 (2026-10-01)


## v0.8.0-dev.3 (2026-10-02)

### Features

- **sdk**: Remove the simulator_gym resource
  ([`ac546b3`](https://github.com/simudyne/pulse-sdk/commit/ac546b38f6095c9631bc4eebbe5865b098eccead))

- Drop client.simulator_gym (SimulatorGymResource and GymSession) and its tests; the gym is being
  retired, starting with the SDK - Drop the websocket-client dependency, which only the gym used -
  README resource table and the api-sync checklist no longer list it

Co-Authored-By: Claude Opus 5.5 (1M context) <noreply@anthropic.com>

Claude-Session: https://claude.ai/code/session_01L28mvB6kWYprwSiCiQCnUC


## v0.8.0-dev.2 (2026-10-01)

### Bug Fixes

- **docs**: No side in scenario_params, and no image from the registry
  ([`09c65a6`](https://github.com/simudyne/pulse-sdk/commit/09c65a6776be5873d0f7ab17bc16eb1b8538bc54))

- Scenarios set their own direction (flash_crash, gradual_selloff, trending_down sell; buy_panic,
  trending_up buy); pulse-api-pod now rejects scenario_params.side, so the docstring no longer
  offers it - fm.registry() says the container image is not returned, matching the API, which strips
  it from both model listings

Co-Authored-By: Claude Opus 5.5 (1M context) <noreply@anthropic.com>

Claude-Session: https://claude.ai/code/session_01L28mvB6kWYprwSiCiQCnUC


## v0.8.0-dev.1 (2026-10-01)

### Bug Fixes

- **release**: Merge prod 0.7.3 into dev so dev versions sort above it
  ([`f529605`](https://github.com/simudyne/pulse-sdk/commit/f5296055737995c17942619a14df6ef2e99ffd89))

Dev already supersedes every prod change (the numpy docstring passes are on dev; prod's validation
  run flags are the ones the API now rejects), so each conflict keeps dev. The merge makes v0.7.3
  reachable from dev, so the next prerelease is cut above 0.7.3 instead of as 0.7.0-dev.N.

Co-Authored-By: Claude Opus 5.5 (1M context) <noreply@anthropic.com>

Claude-Session: https://claude.ai/code/session_01L28mvB6kWYprwSiCiQCnUC

### Features

- **sdk**: Match pulse-api-pod 1.77 — engine fields, FM registry, readable errors
  ([`c3ea30f`](https://github.com/simudyne/pulse-sdk/commit/c3ea30fd6fc872a630fd8720e1c45fad79308aad))

- run() sends every engine-specific field the caller set, so the API rejects a misplaced model_id or
  scenario with a 422 instead of the SDK dropping it and running the job without the caller's input
  - Docs: scenario_params keys (incl. side) and the rules the API checks; exec order_size is in
  lots; model_id accepts production names (400 ambiguous, 404 unknown); job status engine and FM
  state fields - run_lrm takes start_time, scenario and scenario_params; get_jobs takes offset and
  documents the {total, limit, offset, jobs} envelope - client.fm gains the admin registry calls:
  registry, register, activate, deactivate - PulseAPIError keeps detail as sent plus the top-level
  errors list, and renders 422 lists as "field: message" lines; non-dict bodies no longer raise
  AttributeError - get_sim_data, get_sample_data and get_bulk_data go through the client's timeout,
  retries and error handling - validation.get_job documents errors, historical_window and the poll
  on get_job_status; api_keys.create(name) is optional - README quick start uses the current calls;
  api-sync checklist and the repository URL point at what exists

Co-Authored-By: Claude Opus 5.5 (1M context) <noreply@anthropic.com>

Claude-Session: https://claude.ai/code/session_01L28mvB6kWYprwSiCiQCnUC


## v0.7.3 (2026-09-22)

### Bug Fixes

- **sdk**: Numpy-style docstrings for the released endpoints
  ([`11601e9`](https://github.com/simudyne/pulse-sdk/commit/11601e901867995d6d38144feca95cf2fc2d0567))

Docs only — every file is byte-identical to 0.7.2 once docstrings are stripped, so no behaviour
  changes.

- Class docstrings for the 5 resources that had none, Examples sections for the methods missing one,
  and Raises throughout - Lift examples out of Returns blocks into real Examples sections - Every
  Raises block checked against pulse-api-pod rather than inferred: documents the 503/500 paths the
  SDK proxies, the 400s on bulk download, and drops a claimed API-key limit that does not exist -
  Rewrite example subscripts that mkdocs-autorefs misread as reference links, taking the pulse-sdk
  docs build to zero warnings

validation.py is left alone: its API on prod differs from dev's, so its docstrings need writing
  against this signature rather than porting.

Co-Authored-By: Claude Opus 5 (1M context) <noreply@anthropic.com>


## v0.7.2 (2026-09-21)

### Bug Fixes

- **docs**: Convert the SDK docstrings to numpy style
  ([`653b1e4`](https://github.com/simudyne/pulse-sdk/commit/653b1e4b330dbf8adf44d627b29ab020da673f3c))

pulse-docs sets docstring_style: numpy in mkdocs.yml and renders the SDK from this branch, but the
  docstrings here were Google style. griffe's numpy parser does not recognise Args:/Returns:, so
  each one collapsed into a single undifferentiated text section and the SDK reference rendered as
  flat prose with no parameter or returns tables.

- Convert the 23 Google-style docstrings across simulation, validation, simulator_gym and data -
  Give api_keys.create/list/revoke and profile.get/usage docstrings at all; five endpoints had none,
  so they rendered as a bare signature - Rewrite profile.downloads in numpy sections

All 34 public methods now parse with griffe's numpy parser, 72 parameters among them, with no
  undocumented arguments and no Google-style left.

Docstrings only: the executable code of every touched file is identical to origin/prod once
  docstrings are stripped. Nothing from dev is included.

Co-Authored-By: Claude Opus 4.6 <noreply@anthropic.com>


## v0.7.1 (2026-08-18)

### Bug Fixes

- **validation**: Restore the pre-0.7.0 run flag defaults
  ([`7eb73fe`](https://github.com/simudyne/pulse-sdk/commit/7eb73fec5a90868e0facd977d7cfa02e916f0303))

0.7.0 made run_metrics/run_impact/run_fid tri-state and omitted them when unset, which changed
  behaviour for existing callers: the API's non-demo default for run_impact is True, so a pro user
  passing no flags started paying for the impact pass that this SDK had always defaulted off. It
  also inserted a parameter mid-signature, shifting positional arguments.

- Send run_metrics/run_impact/run_fid explicitly again, with their original defaults, so any 0.6.x
  caller behaves identically - Keep run_stylised_facts as the one addition, appended last in both
  run() and run_pipeline() so no positional argument moves; omitted when unset so demo accounts
  still get stylised facts from the tier default

Co-Authored-By: Claude Opus 5 (1M context) <noreply@anthropic.com>


## v0.7.0 (2026-08-18)

### Features

- **validation**: Let the tier pick which validation passes run
  ([`a710031`](https://github.com/simudyne/pulse-sdk/commit/a7100314be2e03dc3a0105ac9c217dc89e3dd50a))

- Default run_metrics/run_impact/run_fid to None and omit them from the payload when unset, so the
  API applies the caller's tier default instead of an SDK-side False that opts demo accounts out of
  their extra results - Add run_stylised_facts, which the API accepted but the SDK never exposed -
  Document the demo-only result fields on get_job()

Co-Authored-By: Claude Opus 5 (1M context) <noreply@anthropic.com>


## v0.7.0-dev.19 (2026-09-29)

### Bug Fixes

- **docs**: Give every SDK method a See Also section
  ([`21dbbb2`](https://github.com/simudyne/pulse-sdk/commit/21dbbb2e7a9d354456d0e0678b8e4c87bef912ff))

- The 27 public methods without one now name their neighbours in numpydoc form, placed before
  Notes/Examples, so every reference page links to the calls that come before and after it -
  Docstring-only; no behaviour changes

Co-Authored-By: Claude Opus 5.5 (1M context) <noreply@anthropic.com>


## v0.7.0-dev.18 (2026-09-22)

### Features

- **validation**: Page the job list, and poll without the result
  ([`83eb849`](https://github.com/simudyne/pulse-sdk/commit/83eb849e9b58f562a4da632077fd42842fe89311))

pulse-api-pod 1.69.0 put GET /validation/jobs on the {total, limit, offset, jobs} envelope and added
  GET /validation/jobs/{job_id}/status. The SDK reached neither: list_jobs sent no offset, so there
  was no way past the first page, and a poll loop had to call get_job and pull the whole
  tier-filtered result to read one string.

- list_jobs(limit, offset), with the envelope documented and an example that pages to the end using
  total. - get_job_status(job_id) — {job_id, status, message, is_complete, created_at, updated_at},
  named to match simulation.get_job_status(). is_complete saves a caller keeping its own list of
  terminal states.

Nothing broke before this: list_jobs passed the API's dict straight through and never read the field
  that went.

Co-Authored-By: Claude Opus 5 (1M context) <noreply@anthropic.com>


## v0.7.0-dev.17 (2026-09-22)

### Features

- **sdk**: Follow the API onto one data prefix and one run call
  ([`cc91cc6`](https://github.com/simudyne/pulse-sdk/commit/cc91cc628365b017625d843812e9e51521635702))

Mirrors pulse-api-pod 1.69.0, which collapsed three overlapping data endpoints into two and merged
  foundation-model runs into the simulation routes.

- client.data gains available_data() (everything in the registry, with an opt-in
  include_calibration_state), calibrated_data() (what the ABM can simulate) and calibrate(), which
  moved off client.simulation. Replaces get_available_symbols(); calibrated_data returns {total,
  limit, offset, symbols} rather than a bare list, and the ticker is `symbol` with the issuer in
  `company_name`. - client.simulation.run() takes engine="abm"|"fm" and submits both. It sends only
  the fields belonging to the engine asked for, because the API rejects the other engine's fields
  rather than ignoring them, and omits n_runs when unset so the per-engine default (5 and 1) lives
  in one place. client.fm.run/job_status/job_logs/available_data are gone; FmResource keeps models()
  and live(). - The `prompt` argument is dropped everywhere: the orchestrator builds every prompt
  from the market identity and always discarded it. - Fixes a red test that still passed ticksize=
  to ValidationResource.run(), removed in 4dcf91c. The assertions there are about multipart shape
  and never checked it.

Co-Authored-By: Claude Opus 5 (1M context) <noreply@anthropic.com>


## v0.7.0-dev.16 (2026-09-22)

### Features

- **validation**: Validate your own runs beside platform runs
  ([`4ba3ddf`](https://github.com/simudyne/pulse-sdk/commit/4ba3ddf89d1f9a257759436da5676f52d1a7d17c))

sim_ids and sim_files were mutually exclusive, so comparing your own model against platform
  simulations meant two jobs and two sets of figures — never the one comparison you wanted.

- Both may now be given, 25 runs in total across the two. Anything with files goes multipart, since
  bytes cannot travel in a JSON body, and the upload endpoint takes sim_ids alongside them. - With
  both present each source is a population of its own: a bare list becomes "uploaded" or "platform"
  rather than merging into whatever else is there. Two mappings keep their own names. - Only the
  uploads' grouping is sent. The server stages the files, then offsets the platform runs past them,
  so the offset has one implementation rather than two that can disagree.

Co-Authored-By: Claude Opus 5 (1M context) <noreply@anthropic.com>


## v0.7.0-dev.15 (2026-09-22)

### Features

- **sdk**: Full numpy-style docstrings for every endpoint
  ([`6ebaa8a`](https://github.com/simudyne/pulse-sdk/commit/6ebaa8a4d6de3ea539f393dc079df0509348a8e5))

- Document all 9 resource modules: class docstrings for the 7 that had none, Examples sections for
  the 17 methods missing one, and Raises on every method that can raise - Lift 49 lines of examples
  out of Returns blocks into real Examples sections, where numpydoc renders them as runnable code -
  Rewrite example subscripts that mkdocs-autorefs misread as markdown reference links, taking the
  pulse-sdk docs build to zero warnings

Co-Authored-By: Claude Opus 5 (1M context) <noreply@anthropic.com>


## v0.7.0-dev.14 (2026-09-22)

### Features

- **validation**: Stop asking for a tick size
  ([`4dcf91c`](https://github.com/simudyne/pulse-sdk/commit/4dcf91cfbb1fb8667f7f742525398ab6735d1361))

run() took a ticksize that never reached a computation. pulse-check reads the value off the
  historical day — the metadata sidecar, else pulse_format's metadata for that day's
  full_data.parquet — and the impact response has always used that one. The value passed here was
  written over the result's metadata afterwards, so a job could report the tick size you sent beside
  numbers computed with another.

- ticksize is gone from run(), along with the "must be positive" check. - The docstring says where
  the value now comes from: metadata["ticksize"] is what was used and metadata["ticksize_source"] is
  where it came from, "fallback" meaning none was found and 1.0 was assumed — which puts the impact
  response in price units rather than ticks.

Co-Authored-By: Claude Opus 5 (1M context) <noreply@anthropic.com>


## v0.7.0-dev.13 (2026-09-22)

### Bug Fixes

- **validation**: Say what is wrong when a group is not a list
  ([`62c0455`](https://github.com/simudyne/pulse-sdk/commit/62c0455adf51c22a3f052c18a71da0e2a88a8653))

sim_files={"fm": "one.parquet"} is the natural thing to write for a group of one. A string is
  iterable, so it counted the path's 89 characters as 89 runs and failed with "Maximum 25
  simulations per validation job" — a number the caller never wrote anywhere.

- Each group's value is checked before it is counted, and the error names the group, its type, and
  the list to write instead. - A non-iterable group (None, an int) is named plainly rather than
  raising TypeError out of len().

Co-Authored-By: Claude Opus 5 (1M context) <noreply@anthropic.com>


## v0.7.0-dev.12 (2026-09-22)

### Bug Fixes

- **docs**: List the impact.event family id
  ([`60719d2`](https://github.com/simudyne/pulse-sdk/commit/60719d2f229456fb3a6f81a6fe5342ccb316a833))

The plot id list gave impact.event.{type} but not the bare family form, which is the one selector
  that draws every event type at once. Docs only — impact.event has always resolved.

Co-Authored-By: Claude Opus 5 (1M context) <noreply@anthropic.com>


## v0.7.0-dev.11 (2026-09-22)

### Features

- **validation**: Drop plot_all, document the plot ids
  ([`bd405ff`](https://github.com/simudyne/pulse-sdk/commit/bd405ffa48f273909c2b8b0e3222443b55e35400))

plot_all only ever meant plots=True — the service resolved it as `True if plot_all else plots` and
  had no other use for it, so one of the two had to go and plots is the one that can also name a
  figure.

- run(plots=...): unset draws nothing, True draws every figure the enabled areas can draw, a list
  draws just those ids. An area switched off draws nothing either way. - The ids are now written
  down in the docstring and the README rather than living in pulse-check's README, since naming one
  is the whole point of the list form.

Co-Authored-By: Claude Opus 5 (1M context) <noreply@anthropic.com>


## v0.7.0-dev.10 (2026-09-22)

### Bug Fixes

- **tests**: Take the in-progress test files back off dev
  ([`593e329`](https://github.com/simudyne/pulse-sdk/commit/593e3291be1f3518bc0fc4ee6869f9fb3b4d88d7))

They were staged in my working tree and my commit took the whole index rather than the paths I
  named, so four unfinished files went up with the validation change. test_run_lrm.py imports
  LRM_RUN_PATH, which simulation.py does not define, so `pytest tests/` aborted at collection on
  dev.

Removed from the branch and left in the working tree untouched, so they land when their author is
  ready.

Co-Authored-By: Claude Opus 5 (1M context) <noreply@anthropic.com>


## v0.7.0-dev.9 (2026-09-22)

### Features

- **validation**: Named populations and plot_all
  ([`46d5979`](https://github.com/simudyne/pulse-sdk/commit/46d5979b3daf4d05464303bd2ab790df2624ac1a))

- sim_ids and sim_files accept either a flat list — one unnamed population, unchanged — or a mapping
  of name to runs. Distances, distributions, verdicts and FID/MIND scores then come back keyed by
  name, and the summary figures draw one series per population instead of averaging them together -
  Grouped uploads travel flat with the grouping in the config, since multipart has no nesting - The
  25-run cap counts the total across groups - plot_all draws everything the enabled areas can draw,
  not just the summaries

Co-Authored-By: Claude Opus 5 (1M context) <noreply@anthropic.com>


## v0.7.0-dev.8 (2026-09-21)

### Bug Fixes

- **validation**: Restore the multipart content type, and document the dev install
  ([`deb242a`](https://github.com/simudyne/pulse-sdk/commit/deb242acfdd03462a6e86cd2bd1b8fe7052496fc))

- run() was sending two-tuple file parts, dropping the application/octet-stream content type
  run_upload used to set. The server's multipart parser cares; restored, with the test to hold it -
  Port the run_upload tests in test_new_resources onto run(sim_files=...) and onto the
  one-flag-per-area config - README: how to install from a checkout into the interpreter you
  actually import from, how to check which copy you loaded, and how to clear an older `simudyne`
  distribution shadowing the editable `simudyne-pulse` — the old one ships a real directory and wins
  over a .pth, which surfaces as attributes missing from a version that predates them

Co-Authored-By: Claude Opus 5 (1M context) <noreply@anthropic.com>


## v0.7.0-dev.7 (2026-09-21)

### Features

- **validation**: Three endpoints, one vocabulary
  ([`857e4c4`](https://github.com/simudyne/pulse-sdk/commit/857e4c4197c5006c3e54b9d7f5247186ec0d034a))

Matches pulse-check and the API pod so the same words mean the same thing everywhere.

- run submits and returns; get_job is the status endpoint; list_jobs reaches past runs.
  run_pipeline, run_upload, display_plots, PlotDisplay and inception_distances are gone — run_upload
  folds into run as sim_files - One flag per area: statistical, stylised_facts, impact,
  volume_correlation, fid, mind, plus lob/sample_period/match_generated_sample. Every run_*,
  l2_only, plot_data and historical_output alias is gone. plot_data in particular was never the
  caller's to set: the tier decides whether the historical half comes back, and dropping the
  parameter does not loosen that - provider and exchange are required: the same symbol exists under
  both providers with different dates and tick sizes, so (symbol, provider, exchange) is the
  identity - get_job takes plot_dir and writes any rendered figures to disk, defaulting to the
  current directory, returning the paths in plot_paths

822 lines to 346.

Co-Authored-By: Claude Opus 5 (1M context) <noreply@anthropic.com>


## v0.7.0-dev.6 (2026-09-21)

### Bug Fixes

- **docs**: Document every SDK endpoint in numpy style
  ([`3a86f16`](https://github.com/simudyne/pulse-sdk/commit/3a86f16e1feba720093e4dcd54fd16b82524b547))

An audit of all 45 public methods found gaps the format conversion did not touch, because these
  docstrings had nothing to convert.

- api_keys.create/list/revoke and profile.get/usage had NO docstring at all, so five endpoints
  rendered in pulse-docs as a bare signature - validation.run, run_pipeline and run_upload accept
  24-26 arguments and documented only some: the pulse-check 1.10.0 area flags (statistical,
  stylised_facts, impact, volume_correlation, fid, mind) and the extra schema fields (lob,
  sample_period, match_generated_sample, plots, historical_output) were described only in module
  comments. run_upload was also missing the seven config flags it shares with run -
  profile.downloads and display_plots had prose docstrings with no numpy sections

griffe's numpy parser now reads all 45 docstrings and 156 parameters, up from 132, with zero
  undocumented arguments across the SDK.

Docstrings only: the executable code of every touched file is identical to origin/dev once
  docstrings are stripped.

Co-Authored-By: Claude Opus 4.6 <noreply@anthropic.com>


## v0.7.0-dev.5 (2026-09-21)

### Bug Fixes

- **docs**: Convert the SDK docstrings to numpy style
  ([`0008571`](https://github.com/simudyne/pulse-sdk/commit/00085715413bbe9eac1a52b5734147704cb1e01c))

pulse-docs sets docstring_style: numpy in mkdocs.yml, but every docstring was Google style. griffe's
  numpy parser does not recognise Args:/Returns:, so each one collapsed into a single
  undifferentiated text section and the SDK reference rendered as flat prose with no parameter or
  returns tables.

- Convert 34 docstrings across simulation, validation, fm, simulator_gym, data and fix; griffe now
  parses 132 parameters that it previously saw as body text - Types and defaults come from the real
  signatures, so "str | None" with a None default renders as "str, optional" rather than repeating
  itself

Docstrings only: the executable code of every touched file is identical to origin/dev once
  docstrings are stripped.

Co-Authored-By: Claude Opus 4.6 <noreply@anthropic.com>


## v0.7.0-dev.4 (2026-09-18)

### Features

- **validation**: Areas, sampling, plot selection and DataFrame runs
  ([`b740519`](https://github.com/simudyne/pulse-sdk/commit/b7405191e9c402f48e4b6ae66f9a6033584a1c72))

Exposes what pulse-check 1.10.0 added, all opt-in: a job naming none of it sends exactly the config
  it sent before.

- statistical / stylised_facts / impact / volume_correlation / fid / mind select areas of checking
  individually - lob marks the frames as L2 snapshots; sample_period and match_generated_sample set
  the grid the book is resampled onto - plots takes True or a list of plot ids; historical_output is
  the demo-only gate that plot_data used to be - run_upload now accepts a polars or pandas DataFrame
  per run as well as a path or a (name, bytes) pair, written to parquet in memory. The frame must be
  pulse format, which the server validates

The options are explicit keyword parameters rather than **options: the suite asserts that removed
  spellings like run_fid raise TypeError, and a catch-all would have swallowed them into a
  ValueError deeper down.

Co-Authored-By: Claude Opus 5 (1M context) <noreply@anthropic.com>

Claude-Session: https://claude.ai/code/session_01MVGkF8JVCmPBi4UAcyS1K3


## v0.7.0-dev.3 (2026-09-09)

### Bug Fixes

- Accept the documented filter params — get_available_symbols(q), get_jobs(limit)
  ([`7ea5010`](https://github.com/simudyne/pulse-sdk/commit/7ea5010e90c68e40956b650feb25027e5bc20ee4))

The docs suite's Response Shapes job checks the SDK against the live API and found two documented
  parameters the SDK did not accept: the q substring search on /data/available-symbols (docs:
  "searches ticker and company name") and the limit on /simulation/jobs (docs promise
  jobs/total/returned paging). Both routes already support them; the SDK just never passed them
  through.

Co-Authored-By: Claude Fable 5 <noreply@anthropic.com>


## v0.7.0-dev.2 (2026-09-09)

### Documentation

- **validation**: Mind/fid reach every tier as of pulse-api-pod 1.56.0
  ([`fb92309`](https://github.com/simudyne/pulse-sdk/commit/fb923093bad9664b77e61adb7e277b27f6bd8efe))

The scores were demo-only; the API now shares them with every validation tier since they are
  aggregate scalars. Docstrings and the empty-score error message updated to say so.

Co-Authored-By: Claude Opus 5 <noreply@anthropic.com>

### Features

- Complete the documented 0.8.0 surface — fm, fix, run_upload, job logs, LRM
  ([`2cc74ee`](https://github.com/simudyne/pulse-sdk/commit/2cc74eec77cd21a664f1e93feaa6269893bd744f))

The website docs (and its docs code-block suite) describe SDK methods that did not exist yet, which
  is what the suite's simudyne-pulse>=0.8.0 tripwire pin guards against. This adds the missing
  surface, matching the docs pages and the pulse-api-pod routes each method wraps:

- validation.run_upload(): multipart POST /validation/run/upload for frames not stored in Pulse.
  sim_files takes paths or (filename, bytes) pairs; 1-25 enforced client-side with ValueError before
  any bytes move; same tri-state run flags as run() via a shared _build_config(). -
  simulation.get_job_logs(): GET /simulation/jobs/{id}/logs, returned as the plain text it is (via
  the retrying transport, not the JSON helper). - simulation.run_lrm(): POST /simulation/lrm/run,
  mirroring LRMRunRequest — one algo per order size over a shared baseline. - fm resource: models(),
  available_data() (registry search with server-side filters, None params omitted), run()
  (duration_minutes/horizon, n_runs 1-8, model_args, device, exec_algos — unset fields omitted so
  server defaults hold), live(), job_status(), job_logs(), and TERMINAL_STATUSES = {complete,
  failed}, which the foundation-models docs page imports. - fix resource: usage().

Also refreshes validation docstrings for the impact-response tier change (pulse 2.17.0 /
  pulse-api-pod 1.62.0): the pass runs at every tier, the simulated curves are returned everywhere,
  the historical block stays demo/plot_data-only, and get_job() documents impact_response_error.

13 new payload tests in the existing recorder style; the 10 pre-existing test_simulator_gym failures
  locally are a missing websocket-client in the local env, unchanged by this commit.

Co-Authored-By: Claude Fable 5 <noreply@anthropic.com>


## v0.7.0-dev.1 (2026-08-19)

### Chores

- **validation**: Take prod's validation.py (run_stylised_facts tri-state)
  ([`d83e31b`](https://github.com/simudyne/pulse-sdk/commit/d83e31b8eac4e1d2898ca276554513c18215d424))

dev is 4 commits behind prod and its validation.py lacks the run_stylised_facts tri-state added
  there. Bringing that one file forward first so the inception-distance work below builds on it
  instead of reverting it.

Co-Authored-By: Claude Opus 5 <noreply@anthropic.com>

### Features

- **validation**: Mind/fid via run_inception_distances, drop dead params
  ([`99cd8ba`](https://github.com/simudyne/pulse-sdk/commit/99cd8bad9f10b2cb8ef98a9518a4e258156ad77f))

pulse-check 1.8.0 replaced the raw-feature FID with MIND and FID on DeepLOB embeddings — one
  embedding pass computes both — and removed rescale_volumes/lot_size, since simudyne format is
  always denominated in shares. The API (>= 1.55.1) returns mind_scores alongside fid_scores.

- run_fid -> run_inception_distances, default True: the old name described one of the two metrics it
  gates, so run_fid=False silently disabled MIND too. Still sent as the API's run_fid config field,
  which keeps its name for existing HTTP clients. The old kwarg now raises TypeError rather than
  being quietly ignored. - inception_distances(): one call returning {mind, fid, sim_ids, job_id},
  forcing the other passes off so the job does a single embedding pass. Raises when the scores are
  absent — a skipped pass and a non-demo key are both silent in the raw response. -
  run_metrics/run_impact join run_stylised_facts and plot_data as tri-state (None = tier default,
  omitted from the payload). Previously the SDK always sent run_impact=False, opting demo keys out
  of a pass they are entitled to. - rescale_volumes/lot_size removed; l2_only, provider and exchange
  added to match the API. get_job() documents mind_scores, the demo-tier rule, and that fid_scores
  is now the embedding-space FID, not comparable with values stored by older jobs. -
  tests/test_validation.py: 9 tests pinning the wire payload, the rename and the score handling.
  None existed before.

Co-Authored-By: Claude Opus 5 <noreply@anthropic.com>


## v0.6.1 (2026-08-05)

### Bug Fixes

- **simulation**: Correct stale flash_crash/buy_panic scenario defaults
  ([`af10951`](https://github.com/simudyne/pulse-sdk/commit/af1095184277f593aeadded35fac34ac8d598823))

- both advertised 22.0/0.19/500ms while the engine has used 150.0/0.02/100ms since pulse 2.4.7
  (07c176e1), so anyone sizing a scenario from get_scenario_defaults got ~7x the impact shown - note
  the mirroring requirement against EIB/calcs/scenarios.py, whose builder signatures SimulationRun
  backfills from

Co-Authored-By: Claude Opus 5 (1M context) <noreply@anthropic.com>


## v0.6.0 (2026-08-05)


## v0.6.0-dev.2 (2026-08-04)

### Documentation

- **sdk**: Permanent group membership semantics for the download quota
  ([`b7c6584`](https://github.com/simudyne/pulse-sdk/commit/b7c6584854afa55e2b4d518ed47aa6b9cf0becf7))

- downloads() documents downloaded_groups and new-groups-per-window counting -
  get_sim_data/get_bulk_data note the per-file quota and free re-fetches

Co-Authored-By: Claude Opus 4.6 <noreply@anthropic.com>

### Features

- **data**: Forward catalog filters from get_available_symbols
  ([`675d98d`](https://github.com/simudyne/pulse-sdk/commit/675d98d26e88a52a313ea1043321019946e8e5ec))

- Accept optional symbol/exchange/provider/date/limit/offset and pass them as query params to GET
  /data/available-symbols - No-argument calls behave exactly as before

Co-Authored-By: Claude Opus 4.6 <noreply@anthropic.com>


## v0.6.0-dev.1 (2026-07-16)

### Chores

- **ci**: Add manual test workflow and sync dev with prod rename
  ([`7233349`](https://github.com/simudyne/pulse-sdk/commit/7233349592a65932a508827979d26c703b9b872f))

- Add .github/workflows/test.yml with workflow_dispatch trigger running pytest - Add optional "test"
  dependency group (pytest) to pyproject.toml - Bring dev up to date with the main->prod rename and
  PyPI publish step

Co-Authored-By: Claude Sonnet 5 <noreply@anthropic.com>

- **release**: Add dev prerelease channel alongside stable main
  ([`d5b0943`](https://github.com/simudyne/pulse-sdk/commit/d5b094353afa50cc40f6df0ff1ac9bff2e13d724))

- Configure semantic-release branches: main (stable) + dev (-dev.N prereleases) - Trigger release
  workflow on pushes to dev as well as main - Document `pip install git+...@dev` dev builds in
  README

Co-Authored-By: Claude Opus 4.8 (1M context) <noreply@anthropic.com>

- **release**: Rename stable branch main -> prod
  ([`1e3ad4b`](https://github.com/simudyne/pulse-sdk/commit/1e3ad4bfa2744508885cc97a61b3cbd90de5b7d8))

- Point semantic-release stable channel at prod (was main) - Trigger release workflow on prod
  instead of main - Update README promote-to-stable note

Co-Authored-By: Claude Opus 4.8 (1M context) <noreply@anthropic.com>

### Features

- **profile**: Add downloads() for the bulk-download quota endpoint
  ([`873893c`](https://github.com/simudyne/pulse-sdk/commit/873893c6e1d724fc334ec85b4f7ac750b23b759a))

- client.profile.downloads() wraps GET /profile/downloads (limit/used/remaining) - document
  free-tier quota semantics and 429 behaviour on get_bulk_data

Co-Authored-By: Claude Opus 4.6 <noreply@anthropic.com>


## v0.5.2 (2026-06-17)

### Bug Fixes

- Update client to catch connection errors
  ([`e26d3bf`](https://github.com/simudyne/pulse-sdk/commit/e26d3bf4b54e8849b2cdb1f2e07a52f4e28daedc))

### Documentation

- **sdk**: Use provider="omd" in examples (was "hkex")
  ([`687061b`](https://github.com/simudyne/pulse-sdk/commit/687061bc6dc2e4c74654208448c87f51341f4336))

The HKEX provider was renamed to 'omd'; run()/calibrate() docstring examples now match the API's
  valid providers.

Co-Authored-By: Claude Opus 4.8 (1M context) <noreply@anthropic.com>


## v0.5.1 (2026-06-05)


## v0.5.0 (2026-06-03)

### Features

- Add PlotDisplay with distributions/distances/impact_response methods
  ([`dc69de4`](https://github.com/simudyne/pulse-sdk/commit/dc69de435f56f5c0deabcfb68e2c526d74826032))


## v0.4.1 (2026-06-03)

### Bug Fixes

- Add rescale_volumes and lot_size to run_pipeline
  ([`890c47f`](https://github.com/simudyne/pulse-sdk/commit/890c47ff87382aa06de5feafe3c52772927fa573))


## v0.4.0 (2026-06-03)

### Features

- Change naming of val function
  ([`1302a4c`](https://github.com/simudyne/pulse-sdk/commit/1302a4caf945aacff02c94c95c7ddf7f061004a6))


## v0.3.0 (2026-06-02)

### Documentation

- Fix exec_algos documentation to match actual API
  ([`fe22ee8`](https://github.com/simudyne/pulse-sdk/commit/fe22ee8e1db47e6acc312c5fbd8e59d12752d744))

- Changed `horizon (timedelta)` to `horizon: SECONDS` (int) - Documented order_size sign convention:
  negative=buy, positive=sell - Fixed example: `horizon_mins: 60` → `horizon: 3600` - Added buy
  order example

Addresses UAT issues #2 (kwarg mismatch) and #5 (sign convention).

Co-Authored-By: Claude Opus 4.5 <noreply@anthropic.com>

### Features

- Adding validation endpoints to the SDK
  ([`d5e6708`](https://github.com/simudyne/pulse-sdk/commit/d5e6708c2ef2947ce959089a5cb44a82899cf9e4))


## v0.2.0 (2026-05-14)

### Bug Fixes

- Align sample data with pulse-api-pod
  ([`c79b372`](https://github.com/simudyne/pulse-sdk/commit/c79b372a114102a423bf78c93bffe81545d7ffad))


## v0.1.3 (2026-05-05)

### Bug Fixes

- Error logging
  ([`7b488b0`](https://github.com/simudyne/pulse-sdk/commit/7b488b0cff6b53194cd93992c62e78e83e678b9b))

### Features

- Add l2_by_second parquets
  ([`51d6d2a`](https://github.com/simudyne/pulse-sdk/commit/51d6d2ac81327037e520bdd621797e9231755850))


## v0.1.2 (2026-05-05)


## v0.1.1 (2026-05-05)

### Bug Fixes

- @main for release
  ([`247a6da`](https://github.com/simudyne/pulse-sdk/commit/247a6daa064fd3664dc2cef78f35219d8639074a))

- Added exponetial backoff and timeout.
  ([`f6810f0`](https://github.com/simudyne/pulse-sdk/commit/f6810f061ddd540379eee668210eea81d3ce74cd))

- Error logging
  ([`806720d`](https://github.com/simudyne/pulse-sdk/commit/806720d09058050749e5b0b98d3f899d9db25b11))

- Resolve build failure and clean up release workflow
  ([`40f5fb4`](https://github.com/simudyne/pulse-sdk/commit/40f5fb47d6c81d27eba27d352d935d0fdb4d9c85))

- Serialise the exec_algo params
  ([`05cf196`](https://github.com/simudyne/pulse-sdk/commit/05cf196c43e2d477f73f71623e501fa469385c15))

- Updated to improve the security pratices
  ([`824fc2b`](https://github.com/simudyne/pulse-sdk/commit/824fc2bef1295d3d88e6c6c42d99dcffa7e08d21))

- Updating api to include rl gym and point at the new cluster
  ([`01e9f08`](https://github.com/simudyne/pulse-sdk/commit/01e9f082f178b5cb8f1d6940e0d91502fa06aa24))

- Updating the new base url
  ([`df9b3f8`](https://github.com/simudyne/pulse-sdk/commit/df9b3f80e0edd186e5602ec7655d00ed9de4fdb5))


## v0.1.0 (2026-02-19)
