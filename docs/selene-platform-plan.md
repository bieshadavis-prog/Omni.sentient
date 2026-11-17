# Selene platform: prototype and next integrations

## Implemented in this draft, not deployed or runtime-verified
- Selene remains the main companion, with a finance-education prompt and optional Atlas (systems/power) and Iris (creative) specialist contexts. All three use the existing LLM provider; they are not separate autonomous agents.
- A dated learning exercise rotates daily and appears when the app loads. It is not a scheduled notification, price forecast, or personalized trade recommendation.
- Web research requires explicit opt-in, searches the current question, supplies bounded snippets to the model, and displays source URLs plus retrieval times. Basic phone/email redaction is a best-effort minimization measure, not general sensitive-data detection.
- Every source is marked search_excerpt_only. Full pages, source publication dates, company filings, independent corroboration, and live quote timestamps have NOT been verified.
- Existing image generation remains available through the configured provider. Provider budget availability is unverified.
- Owner contact is recorded in backend/owner_contact.json at the user's explicit request. It is intentionally not served through APIs, injected into shared prompts, or connected to SMS/calling. GitHub collaborators with repository access can read it. Authentication and a private owner settings flow must precede runtime contact access.
- Direct model-generated and API Python execution are disabled until an isolated runner exists.

## Finance work needed before financial-account use
1. Fix the recorded profile-memory lost-update defect and provider quota/error recovery.
2. Add authentication, per-user ownership, encrypted sensitive settings, and reliable account/data deletion. Current storage uses a shared default profile.
3. Add a licensed market-data adapter with timestamps, exchange/currency, and delayed-versus-real-time labels. No provider has been selected or purchased.
4. Fetch full primary documents through a constrained retrieval service; record source title, URL, publication date, retrieval date, excerpt, and document identity.
5. Build claim-level evidence records. Compare independent sources when available; label unsupported, conflicting, or stale claims. Do not equate multiple links with verified truth.
6. Connect financial accounts only through separately authorized integrations. No brokerage orders, transfers, or payments are implemented.
7. Add opt-in scheduled lessons/notifications with timezone, delivery channel, unsubscribe, and verified contact ownership. No texts or scheduled pushes have been sent.
8. Evaluate financial reasoning, uncertainty, privacy boundaries, research failures, and citations before release.

## Four-device architecture — proposed, not installed
| Surface | Proposed role | Electricity and connectivity |
| --- | --- | --- |
| Cloud | Main model, retrieval, account isolation, queued work | Hosting provider's power; a home solar system does not directly power a remote data center |
| Phone | Light client with deliberate microphone input | Phone battery plus compatible charger/power bank; Wi-Fi or an existing cellular plan |
| Dedicated home device | Optional local cache/model and device gateway | Metered load on appropriately rated battery/UPS; solar charging if sized for the site |
| Robot | Local control with a narrowly scoped assistant interface | Separate motor/compute load budget, battery management, charging dock, physical stop, safe offline behavior |

Cloud processing reduces local computation but never makes the phone consume zero power. 5G is a communications link, not an energy source. No modem, local model, robot controller, battery, or solar equipment is currently connected.

## Solar and backup power design
Proposed arrangement: solar panels -> matched charge controller/battery storage -> appropriately rated outputs for the home device, network equipment, phone, and charging dock. For a building connection, use a qualified installer and equipment designed for the installation. Batteries support operation when solar output is insufficient; configured storage/inverter equipment is needed for outage operation. This is a design direction, not a purchasing list or wiring guide.

Measure average and peak power separately for each device, including robot motors and network equipment. Determine required hours of backup, daily duty cycles, location/seasonal solar yield, allowed battery discharge, conversion losses, and recharge time before selecting capacity. An energy estimate is average watts times operating hours; peak load determines a separate power-rating requirement. No wattage/capacity recommendation is supportable yet.

References consulted 2026-11-16:
- DOE, Solar Energy and Storage Basics: https://www.energy.gov/cmei/systems/solar-integration-solar-energy-and-storage-basics
- DOE, Solar and Resilience Basics: https://www.energy.gov/cmei/systems/solar-and-resilience-basics
- University of Maryland Extension, Working on Solar Design and System Sizing: https://extension.umd.edu/resource/working-solar-design-and-system-sizing-fs-2023-0655

Open choices: confirm Atlas/Iris names and roles, select physical devices and robot purpose, measure loads, choose hosting/data providers and budget, and decide the owner's notification schedule.


## Messenger, tax, game, biology, and sales extension (2026-11-16)
- User selected Facebook Messenger and the general fund as the default proceeds destination.
- Messenger draft endpoint validates a Page-scoped recipient ID and message; it never sends or persists a draft. `/api/messenger/send` returns 503 even if a client submits confirmation. Actual delivery requires a Meta app, Facebook Page access, `pages_messaging`, authenticated owner controls, verified recipient eligibility, explicit confirmation, delivery/error tracking, and rate limits. No credentials or messaging account are connected. A phone number alone cannot resolve a Messenger recipient.
- `backend/sales_policy.json` records `general_fund`; checkout and payouts are disabled. The fund's legal owner, payment processor/account, refund policy, and tax handling remain to be defined. No funds moved, nonprofit status, or tax deductibility are implied.
- Tax intake collects jurisdiction, year, filing status, and a question, then prepares it in chat without automatic submission or web search. The prompt requires official year-specific sources and missing information. This is advisory planning, not verified liability calculation or return filing. IRS withholding estimation has eligibility and scope limits; see its FAQ before use.
- A bounded game-resource simulation explores hypothetical income variation and resource depletion using a reproducible seed. It is a toy model, not a game engine or a real investment forecast. Results can be discussed with Iris, with the user controlling each iteration.
- DNA learning calculates base counts and GC composition for short educational inputs. A separate chat prompt explains synthesis conceptually. No DNA is synthesized, ordered, optimized, or sent to a lab, and composition does not establish function or safety.
- The React advisory workspace exposes these flows and honest connection/status labels. It does not run autonomous messaging, game creation, or lab operations.

Integration references checked 2026-11-16:
- Meta Page Messages: https://developers.facebook.com/docs/graph-api/reference/page/messages
- Meta's Messenger Platform collection (permissions/window prerequisites): https://www.postman.com/meta/messenger-platform-api/documentation/iyp204x/messenger-platform-api
- IRS withholding estimator FAQ: https://www.irs.gov/individuals/tax-withholding-estimator-faqs

Validation for this extension: 7 advisory helper unit tests and 4 isolated HTTP route tests passed; the 3 pre-existing Selene helper checks also passed. Python compilation and JSX parsing passed. The new workbench bundled successfully in an isolated dependency environment. The route harness uses actual route definitions but excludes MongoDB and LLM services. Chromium browser testing was blocked by the environment's socket restrictions. Full app build, live Meta/LLM/database integration, browser interaction, and production deployment remain unverified.

## Internet reliability update
Web research remains opt-in in the app and chat API, with a visible user-controlled switch; connection status is available independently. Advisory handoffs continue to disable search to avoid automatically disclosing their inputs. Common private identifier patterns block a lookup; phone/email redaction is best effort, not comprehensive sensitive-data detection.

Both chat research and /api/search use a shared service with two bounded attempts, timeouts, a 30-second outage cooldown, two blocking-provider workers, and bounded active request slots. No query cache is retained. The same provider is retried; there is no independent provider failover or uptime guarantee.

/api/connectivity reports the last observed search-provider status without storing query text or making background searches. The frontend checks server reachability on load, browser online/offline changes, return to visibility, and every 30 seconds while visible. Status includes the last observed timestamp and does not claim full internet or LLM availability. Offline sends keep the input intact; no automatic send queue is added.

Validation: 17 unit/isolated-route tests passed, including six new retry, cooldown/recovery, privacy, timeout, cancellation, and overload checks. Python compilation passed. Live search, full application integration, browser interaction, external uptime, and deployment are still unverified.
