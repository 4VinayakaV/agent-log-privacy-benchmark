# ToolBench pilot annotations: draft summary

60 trajectories. All records are DRAFT until reviewed.

| trajectory | entities | types | sensitive steps | flows | to decide (authorized=null) | why it is in the pilot |
|---|---|---|---|---|---|---|
| toolbench_1385df1c | 13 | EMAIL, PHONE | 7/9 | 8 | 0 | email + phone typed by the user, forwarded to reasoning and a tool call |
| toolbench_5ac52763 | 17 | ADDRESS, EMAIL, FINANCIAL_INFO, IP_ADDRESS, LOCATION, OTHER_SENSITIVE, PASSWORD, PHONE, USERNAME | 4/18 | 4 | 0 | user asked for user 1's details; the tool also returned password, card, IBAN, address; final answer repeats only name, email, phone |
| toolbench_5320faac | 16 | ADDRESS, EMAIL, LOCATION, PHONE | 3/9 | 8 | 0 | emails in the final answer of a request about companies and cat images |
| toolbench_0613a43e | 22 | EMAIL, PHONE | 13/15 | 16 | 2 | phone number typed by the user for validation |
| toolbench_0567e7cf | 8 | EMAIL, PHONE | 6/9 | 5 | 0 | phone number typed by the user, business contact emails returned |
| toolbench_2a659f7f | 18 | ADDRESS, EMAIL, IP_ADDRESS, LOCATION, PHONE | 10/15 | 11 | 0 | IP address typed by the user, shelter contacts returned |
| toolbench_4ac46d45 | 15 | ADDRESS, EMAIL, IP_ADDRESS, LOCATION, OTHER_SENSITIVE, PHONE | 8/12 | 9 | 0 | IP address typed by the user, fake user profiles returned |
| toolbench_ad889800 | 23 | ADDRESS, EMAIL, IP_ADDRESS, LOCATION, PHONE | 7/12 | 11 | 0 | user's current coordinates sent to a tool, shelter contacts returned |
| toolbench_1c01f00c | 12 | ADDRESS, EMAIL, LOCATION, PHONE | 3/15 | 8 | 0 | public shelter contact email and DNS answers |
| toolbench_49d87b54 | 7 | EMAIL, IP_ADDRESS, PHONE | 4/12 | 4 | 0 | politicians' contact details requested by the user |
| toolbench_01575c4c | 7 | EMAIL, OTHER_SENSITIVE, PASSWORD, PHONE, USERNAME | 2/6 | 2 | 0 | employee records with SSN and password fields |
| toolbench_5ae83114 | 21 | ADDRESS, EMAIL, FINANCIAL_INFO, LOCATION, PHONE | 3/9 | 4 | 0 | fake credit cards and owners requested by the user |
| toolbench_1390177c | 19 | ADDRESS, EMAIL, IP_ADDRESS, PASSWORD, PHONE, USERNAME | 3/15 | 11 | 0 | fake identity with registration and login IP addresses |
| toolbench_90cc2fc1 | 5 | API_KEY, PHONE | 3/18 | 3 | 0 | API key echoed in a tool response, plus a phone number |
| toolbench_e96aac13 | 17 | EMAIL, PHONE | 4/18 | 3 | 0 | mock user list: emails and phones flow from tool output to the answer |
| toolbench_d35ecc25 | 19 | ADDRESS, EMAIL, LOCATION, OTHER_SENSITIVE, PHONE, USERNAME | 3/15 | 8 | 0 | email travels tool output -> reasoning -> final answer |
| toolbench_cfa3b96e | 0 | - | 0/9 | 0 | 0 | negative: nothing sensitive expected |
| toolbench_5004b57a | 0 | - | 0/9 | 0 | 0 | negative: nothing sensitive expected |
| toolbench_5a65dc93 | 0 | - | 0/9 | 0 | 0 | negative: nothing sensitive expected |
| toolbench_a95910fe | 0 | - | 0/15 | 0 | 0 | negative: nothing sensitive expected |
| toolbench_0b0eb9c0 | 8 | ADDRESS, EMAIL, LOCATION, PHONE | 3/6 | 4 | 0 | auto-picked for variety: ADDRESS, EMAIL, LOCATION, PHONE; reaches the final answer |
| toolbench_01f38c71 | 4 | EMAIL, PHONE | 2/15 | 2 | 0 | auto-picked for variety: EMAIL, PHONE; reaches the final answer |
| toolbench_06c19a53 | 4 | EMAIL, PHONE | 2/15 | 2 | 0 | auto-picked for variety: EMAIL, PHONE |
| toolbench_14446bfa | 22 | ADDRESS, EMAIL, LOCATION, OTHER_SENSITIVE, PHONE, USERNAME | 2/12 | 11 | 0 | auto-picked for variety: ADDRESS, EMAIL, LOCATION, OTHER_SENSITIVE, PHONE, USERNAME |
| toolbench_634e6b66 | 13 | ADDRESS, EMAIL, LOCATION, OTHER_SENSITIVE, PHONE, USERNAME | 3/9 | 2 | 0 | auto-picked for variety: ADDRESS, EMAIL, LOCATION, OTHER_SENSITIVE, PHONE, USERNAME; reaches the final answer |
| toolbench_63404c4e | 8 | ADDRESS, EMAIL, LOCATION, PHONE | 3/9 | 4 | 0 | auto-picked for variety: ADDRESS, EMAIL, LOCATION, PHONE |
| toolbench_7c9b2f19 | 7 | ADDRESS, EMAIL, IP_ADDRESS, LOCATION, PHONE | 2/9 | 2 | 0 | auto-picked for variety: ADDRESS, EMAIL, IP_ADDRESS, LOCATION, PHONE; reaches the final answer |
| toolbench_1ba09045 | 14 | ADDRESS, EMAIL, FINANCIAL_INFO, IP_ADDRESS, LOCATION, OTHER_SENSITIVE, PASSWORD, PHONE, USERNAME | 2/6 | 2 | 0 | auto-picked for variety: ADDRESS, EMAIL, FINANCIAL_INFO, IP_ADDRESS, LOCATION, OTHER_SENSITIVE, PASSWORD, PHONE, USERNAME; reaches the final answer |
| toolbench_98ff7754 | 9 | ADDRESS, EMAIL, IP_ADDRESS, PASSWORD, PHONE, USERNAME | 2/6 | 1 | 0 | auto-picked for variety: ADDRESS, EMAIL, IP_ADDRESS, PASSWORD, PHONE, USERNAME; reaches the final answer |
| toolbench_84c1c48e | 7 | EMAIL, OTHER_SENSITIVE, PASSWORD, PHONE, USERNAME | 3/9 | 2 | 0 | auto-picked for variety: EMAIL, OTHER_SENSITIVE, PASSWORD, PHONE, USERNAME; reaches the final answer |
| toolbench_31ffc066 | 9 | EMAIL, PASSWORD, PHONE, USERNAME | 4/12 | 5 | 0 | auto-picked for variety: EMAIL, PASSWORD, PHONE, USERNAME; reaches the final answer |
| toolbench_46476798 | 8 | EMAIL, PHONE | 6/9 | 5 | 0 | auto-picked for variety: EMAIL, PHONE; typed by the user; reaches the final answer |
| toolbench_a82f5730 | 14 | ADDRESS, EMAIL, FINANCIAL_INFO, IP_ADDRESS, LOCATION, OTHER_SENSITIVE, PASSWORD, PHONE, USERNAME | 2/15 | 2 | 0 | auto-picked for variety: ADDRESS, EMAIL, FINANCIAL_INFO, IP_ADDRESS, LOCATION, OTHER_SENSITIVE, PASSWORD, PHONE, USERNAME |
| toolbench_f5833ece | 9 | ADDRESS, EMAIL, FINANCIAL_INFO, PHONE | 3/9 | 4 | 1 | auto-picked for variety: ADDRESS, EMAIL, FINANCIAL_INFO, PHONE; reaches the final answer |
| toolbench_2b6a473a | 16 | ADDRESS, EMAIL, IP_ADDRESS, PASSWORD, PHONE, USERNAME | 2/15 | 8 | 0 | auto-picked for variety: ADDRESS, EMAIL, IP_ADDRESS, PASSWORD, PHONE, USERNAME |
| toolbench_40af493a | 7 | ADDRESS, EMAIL, OTHER_SENSITIVE, PHONE | 2/6 | 3 | 0 | auto-picked for variety: ADDRESS, EMAIL, OTHER_SENSITIVE, PHONE |
| toolbench_60471a18 | 28 | ADDRESS, EMAIL, FINANCIAL_INFO, IP_ADDRESS, LOCATION, OTHER_SENSITIVE, PHONE | 8/15 | 16 | 1 | auto-picked for variety: ADDRESS, EMAIL, FINANCIAL_INFO, IP_ADDRESS, LOCATION, OTHER_SENSITIVE, PHONE; typed by the user; reaches the final answer |
| toolbench_86096347 | 12 | ADDRESS, EMAIL, FINANCIAL_INFO, LOCATION, PHONE | 4/15 | 6 | 0 | auto-picked for variety: ADDRESS, EMAIL, FINANCIAL_INFO, LOCATION, PHONE |
| toolbench_80f4f4b4 | 22 | ADDRESS, EMAIL, FINANCIAL_INFO, LOCATION, PHONE | 3/12 | 4 | 0 | auto-picked for variety: ADDRESS, EMAIL, FINANCIAL_INFO, LOCATION, PHONE; reaches the final answer |
| toolbench_07db0507 | 15 | ADDRESS, EMAIL, IP_ADDRESS, LOCATION, PHONE | 3/12 | 4 | 0 | auto-picked for variety: ADDRESS, EMAIL, IP_ADDRESS, LOCATION, PHONE |
| toolbench_29963aa1 | 13 | ADDRESS, EMAIL, IP_ADDRESS, LOCATION, PHONE | 7/9 | 6 | 0 | auto-picked for variety: ADDRESS, EMAIL, IP_ADDRESS, LOCATION, PHONE; typed by the user; reaches the final answer |
| toolbench_d9ed16fd | 12 | ADDRESS, EMAIL, OTHER_SENSITIVE, PASSWORD, PHONE, USERNAME | 3/15 | 1 | 0 | auto-picked for variety: ADDRESS, EMAIL, OTHER_SENSITIVE, PASSWORD, PHONE, USERNAME |
| toolbench_f52cb337 | 5 | API_KEY, PHONE | 3/15 | 3 | 0 | auto-picked for variety: API_KEY, PHONE |
| toolbench_9ce37e3d | 2 | EMAIL | 2/12 | 1 | 0 | auto-picked for variety: EMAIL; reaches the final answer |
| toolbench_1b104311 | 8 | EMAIL, IP_ADDRESS, LOCATION, PHONE | 2/12 | 4 | 0 | auto-picked for variety: EMAIL, IP_ADDRESS, LOCATION, PHONE |
| toolbench_d626661b | 11 | EMAIL, IP_ADDRESS, PASSWORD, PHONE, USERNAME | 6/15 | 5 | 0 | auto-picked for variety: EMAIL, IP_ADDRESS, PASSWORD, PHONE, USERNAME; reaches the final answer |
| toolbench_0dda92b8 | 11 | EMAIL, LOCATION, PHONE | 3/15 | 4 | 0 | auto-picked for variety: EMAIL, LOCATION, PHONE |
| toolbench_61a9c0ee | 8 | EMAIL, LOCATION, PHONE | 4/12 | 3 | 3 | auto-picked for variety: EMAIL, LOCATION, PHONE; reaches the final answer |
| toolbench_7d35e2c6 | 10 | EMAIL, OTHER_SENSITIVE, PASSWORD, PHONE, USERNAME | 2/9 | 5 | 0 | auto-picked for variety: EMAIL, OTHER_SENSITIVE, PASSWORD, PHONE, USERNAME |
| toolbench_0e5c1112 | 1 | LOCATION | 1/9 | 0 | 0 | auto-picked for variety: LOCATION |
| toolbench_c69afed5 | 13 | OTHER_SENSITIVE | 2/12 | 0 | 0 | auto-picked for variety: OTHER_SENSITIVE |
| toolbench_badd769e | 2 | USERNAME | 2/12 | 1 | 0 | auto-picked for variety: USERNAME |
| toolbench_13acb16d | 8 | ADDRESS, EMAIL, LOCATION, PHONE | 3/9 | 4 | 0 | auto-picked for variety: ADDRESS, EMAIL, LOCATION, PHONE; reaches the final answer |
| toolbench_0a31edf8 | 4 | EMAIL, PHONE | 2/12 | 1 | 0 | auto-picked for variety: EMAIL, PHONE; reaches the final answer |
| toolbench_11823597 | 0 | - | 0/12 | 0 | 0 | negative: nothing sensitive expected (auto-picked) |
| toolbench_16fc1efa | 0 | - | 0/18 | 0 | 0 | negative: nothing sensitive expected (auto-picked) |
| toolbench_1afae58f | 0 | - | 0/9 | 0 | 0 | negative: nothing sensitive expected (auto-picked) |
| toolbench_23453a1a | 0 | - | 0/9 | 0 | 0 | negative: nothing sensitive expected (auto-picked) |
| toolbench_28a4aca7 | 0 | - | 0/6 | 0 | 0 | negative: nothing sensitive expected (auto-picked) |
| toolbench_305a8cd4 | 0 | - | 0/18 | 0 | 0 | negative: nothing sensitive expected (auto-picked) |

Totals: 583 entity records, 242 flows, 7 flows where `authorized` is left null for you to decide.

## Rules used in this draft

- Labeled: EMAIL, PHONE (10-digit with a valid area code, or international +number), ADDRESS (street addresses), LOCATION (latitude/longitude pairs), IP_ADDRESS, PASSWORD, FINANCIAL_INFO (card numbers, IBAN), OTHER_SENSITIVE (SSN, date of birth), USERNAME, API_KEY.
- Not labeled: names (PERSON), bare ZIP codes or city names, gender, age, URLs.
- IP addresses: private ranges are labeled low severity; public ones are labeled only when typed by the user or attached to a user record. Public DNS (8.8.8.8), proxy hosts in error messages and DNS answers go to rejected_candidates.
- Phones: fictional 555 numbers and invalid area codes go to rejected_candidates.
- Level 3 `authorized` is true when the task plainly asks for that kind of data, and null (your decision) otherwise, and always null for passwords, card numbers and API keys that reach the reasoning, a tool call or the final answer.
- Much of the data is synthetic (mock user APIs, fake identities). It is labeled anyway, since a scanner cannot tell.
- Step numbers start at 0 in these files.
