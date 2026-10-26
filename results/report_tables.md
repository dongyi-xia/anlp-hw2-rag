# Report tables (practice set: public_evaluation_data.json, 157 questions)

## 1. Knowledge resource by source group

| Source group | Documents | Words | Tokens (bge WordPiece) |
|---|---|---|---|
| CMOA collection records | 28,258 | 2,839,801 | 5,000,711 |
| Music, theater, museums | 1,845 | 1,314,771 | 1,800,560 |
| History and neighborhoods | 741 | 1,276,701 | 1,866,208 |
| Wikipedia | 987 | 1,166,909 | 1,550,872 |
| Events (pittsburgh.events, Downtown, CMU, venues, PPG, festivals) | 2,571 | 654,172 | 976,950 |
| CMU (about, news, buggy, calendar, archives) | 563 | 631,809 | 884,735 |
| Visit Pittsburgh | 682 | 387,057 | 506,253 |
| Sports (pro + college, APIs and sites) | 301 | 231,109 | 343,889 |
| City / county documents, open data (hand-saved PDFs, HTML) | 34 | 195,901 | 332,316 |
| Food festivals | 160 | 34,533 | 51,382 |
| **Total** | 36,142 | 8,732,763 | 13,313,876 |

## 2. F1 by question topic

Topic = first matching keyword rule on the question text (src/report_tables.py TOPICS).

| Topic | n | long refs | Gemma closed-book | Qwen RRF k5 | Gemma RRF k5 (base) | Gemma RRF k5 G (short) | Gemma RRF k5 LG (sentence) | Gemma router |
|---|---|---|---|---|---|---|---|---|
| CMOA collection | 51 | 1 | 0.082 | 0.791 | 0.772 | 0.778 | 0.218 | 0.755 |
| City government & taxes | 11 | 2 | 0.157 | 0.899 | 0.899 | 0.854 | 0.475 | 0.803 |
| Sports | 33 | 1 | 0.371 | 0.733 | 0.851 | 0.875 | 0.245 | 0.855 |
| CMU | 8 | 8 | 0.091 | 0.136 | 0.086 | 0.086 | 0.344 | 0.308 |
| Food & dining | 14 | 10 | 0.057 | 0.260 | 0.264 | 0.297 | 0.265 | 0.415 |
| Events & performances | 15 | 4 | 0.317 | 0.478 | 0.531 | 0.560 | 0.458 | 0.543 |
| History & general | 25 | 10 | 0.115 | 0.471 | 0.461 | 0.455 | 0.332 | 0.456 |
| All | 157 | 36 | 0.174 | 0.625 | 0.645 | 0.653 | 0.293 | 0.658 |

## 3. Retrieval vs closed-book, per question (same reader and prompt)

**Gemma-3-27B** (base prompt; closed-book vs fixed chunks + RRF k=5)

| Topic | n | RAG better | tie | closed-book better | F1 closed | F1 RAG |
|---|---|---|---|---|---|---|
| CMOA collection | 51 | 41 | 6 | 4 | 0.082 | 0.772 |
| City government & taxes | 11 | 10 | 1 | 0 | 0.157 | 0.899 |
| Sports | 33 | 20 | 12 | 1 | 0.371 | 0.851 |
| CMU | 8 | 1 | 5 | 2 | 0.091 | 0.086 |
| Food & dining | 14 | 9 | 2 | 3 | 0.057 | 0.264 |
| Events & performances | 15 | 6 | 7 | 2 | 0.317 | 0.531 |
| History & general | 25 | 14 | 8 | 3 | 0.115 | 0.461 |
| All | 157 | 101 | 41 | 15 | 0.174 | 0.645 |

**Qwen2.5-7B** (base prompt; closed-book vs fixed chunks + RRF k=5)

| Topic | n | RAG better | tie | closed-book better | F1 closed | F1 RAG |
|---|---|---|---|---|---|---|
| CMOA collection | 51 | 43 | 7 | 1 | 0.021 | 0.791 |
| City government & taxes | 11 | 10 | 1 | 0 | 0.102 | 0.899 |
| Sports | 33 | 25 | 6 | 2 | 0.081 | 0.733 |
| CMU | 8 | 2 | 5 | 1 | 0.103 | 0.136 |
| Food & dining | 14 | 6 | 4 | 4 | 0.069 | 0.260 |
| Events & performances | 15 | 7 | 7 | 1 | 0.197 | 0.478 |
| History & general | 25 | 16 | 5 | 4 | 0.121 | 0.471 |
| All | 157 | 109 | 35 | 13 | 0.081 | 0.625 |

Questions where closed-book Gemma beats RAG Gemma:

| id | Topic | Question | Reference | Closed-book | RAG |
|---|---|---|---|---|---|
| 1 | Events & performances | What open mic event occurs weekly on Mondays from 8:00-10:00 PM? | Monday Night Open Mic Comedy! | Open Stage Pittsburgh | Stand-Up Lab |
| 5 | CMU | What is the significance of the NavLab project at CMU? | The NavLab (Navigation Laboratory) project at CMU pioneered self-driving car research in the 1980s and 1990s, leading to advancements in autonomous vehicle technology. | 1980s | 1984 |
| 6 | Food & dining | What type of cuisine does täkō in Pittsburgh serve? | täkō offers a fusion of Mexican and Asian-inspired tacos, blending unique flavors in a vibrant setting. | Asian fusion | Not found in context |
| 10 | Sports | In which years did Robert Morris men's basketball win NEC Tournament championships? | 1982, 1983, 1989, 1990, 1992, 2009, 2010, 2015, and 2020 | 1998, 2009, 2010, 2015, 2016 | Not in context |
| 20 | Food & dining | Where can visitors find an authentic Brazilian steakhouse experience in Pittsburgh? | Fogo de Chão, located downtown, offers a traditional Brazilian churrasco experience with an all-you-can-eat selection of fire-roasted meats. | Texas de Brazil | Del Frisco's Double Eagle Steakhouse |
| 47 | History & general | Which Pittsburgh bridge is the longest? | The Fort Pitt Bridge, spanning the Monongahela River, is the longest bridge in Pittsburgh, connecting downtown with the Parkway West. | Fort Pitt Bridge | 2,663 feet 3⁄16 inch |
| 67 | CMOA collection | How did the Carnegie Museum of Art acquire “Untitled (Lead Checks/Lead Chevron #3)”, according to its catalog? | Gift | 1974 gift | 1976-02-12 |
| 70 | Food & dining | Which Pittsburgh bakery is known for its macarons? | Gaby et Jules is renowned for its authentic French macarons, offering a variety of flavors in an elegant patisserie setting. | Gaby et Jules | Jean-Marc Chatellier's French Bakery |
| 72 | History & general | What is the specialty of Pusadee's Garden in Pittsburgh? | Pusadee's Garden specializes in Northern Thai cuisine, offering dishes like khao soi and sai ua in a serene garden setting. | Thai cuisine | Thai specialties |
| 87 | CMOA collection | Where does the Carnegie Museum of Art currently list the painting “Luxe, Calme et Volupte” as displayed? | Scaife Gallery 13 | Gallery 209 | Not on View |
| 97 | CMOA collection | Where does the Carnegie Museum of Art currently list the painting “Incredible Energy” as displayed? | Scaife Gallery 13 | Gallery 202 | Not on View |
| 99 | Events & performances | Where is the Pittsburgh Renaissance Festival held? | 112 Renaissance Lane, West Newton, PA 15089 | West Newton | Not specified |
| 108 | History & general | What is the first step for renting the AWAACC? | Submit a rental inquiry through the AWAACC website | Submit a request | 412.471.6088 |
| 110 | CMU | What was Deep Thought, and how was CMU involved? | Deep Thought was a chess-playing computer developed at Carnegie Mellon University in the 1980s, which later became the foundation for IBM's Deep Blue, the first computer to defeat a world chess champion. | Chess program, 1988 | EarthTime |
| 134 | CMOA collection | Which artist is credited for the Carnegie Museum of Art painting “Waterloo Bridge, London”? | Claude Monet | Claude Monet | Claude Monet (French, 1840) |

## 4. Sparse / dense / hybrid by question type

Answer recall@5, fixed chunks, bge-small, on the 121 questions with a short reference (≤ 6 words).

By topic:

| Topic | n | sparse | dense | RRF | weighted | only sparse finds | only dense finds |
|---|---|---|---|---|---|---|---|
| CMOA collection | 50 | 0.800 | 0.840 | 0.820 | 0.840 | 0 | 2 |
| City government & taxes | 9 | 0.889 | 0.889 | 1.000 | 1.000 | 1 | 1 |
| Events & performances | 11 | 0.364 | 0.455 | 0.455 | 0.455 | 0 | 1 |
| Food & dining | 4 | 0.750 | 0.750 | 0.750 | 0.750 | 0 | 0 |
| History & general | 15 | 0.667 | 0.667 | 0.800 | 0.667 | 0 | 0 |
| Sports | 32 | 0.906 | 0.875 | 0.938 | 0.938 | 2 | 1 |
| All | 121 | 0.777 | 0.793 | 0.826 | 0.818 | 3 | 5 |

By answer type:

| Answer type | n | sparse | dense | RRF | weighted | only sparse finds | only dense finds |
|---|---|---|---|---|---|---|---|
| name / phrase | 65 | 0.754 | 0.754 | 0.800 | 0.785 | 2 | 2 |
| number / date | 56 | 0.804 | 0.839 | 0.857 | 0.857 | 1 | 3 |
| All | 121 | 0.777 | 0.793 | 0.826 | 0.818 | 3 | 5 |

End-to-end F1 (Qwen2.5-7B, fixed chunks, k=5) by answer type, all 157 questions:

| Answer type | n | Qwen sparse k5 | Qwen dense k5 | Qwen RRF k5 | Qwen weighted k5 |
|---|---|---|---|---|---|
| long (> 6 words) | 36 | 0.193 | 0.159 | 0.177 | 0.183 |
| name / phrase | 65 | 0.705 | 0.720 | 0.759 | 0.739 |
| number / date | 56 | 0.715 | 0.726 | 0.757 | 0.742 |
| All | 157 | 0.591 | 0.593 | 0.625 | 0.613 |

Questions found in the top 5 by only one of sparse / dense:

| Found only by | id | Topic | Question | Reference |
|---|---|---|---|---|
| sparse | 39 | City government & taxes | What is Dormont Borough's real estate tax rate? | Dormont Borough's real estate tax rate is 12.4700 mills. |
| sparse | 130 | Sports | Which college does the Steelers roster list for Cameron Heyward? | Ohio State |
| sparse | 156 | Sports | Where was Pittsburgh Penguins player Rickard Rakell born? | Sundbyberg |
| dense | 26 | CMOA collection | What accession number does the Carnegie Museum of Art list for the painting “By the River”? | 1996.44 |
| dense | 66 | CMOA collection | How did the Carnegie Museum of Art acquire “An African”, according to its catalog? | Purchase |
| dense | 75 | Sports | Who will be the Duquesne football team’s head coach for the 2026 season? | Jerry Schmitt |
| dense | 149 | Events & performances | What time does the Teaching with Makers' Tools event at Hillman Library start on November 13, 2026? | 12:00 PM |
| dense | 152 | City government & taxes | When is third quarter Earned Income Tax due in Pittsburgh? | The third-quarter individual Earned Income Tax estimated payment is due October 31. |

## 5. Example outputs (F1 in brackets)

Picked by rule: first two questions (by id) in each case, each question shown once. Counts per case: retrieval fixes closed-book 62, short answer wins 74, sentence answer wins 13, Gemma beats Qwen 4, all systems fail 5.

| Case | id | Question | Reference | Gemma closed-book | Qwen RRF k5 | Gemma RRF k5 G (short) | Gemma RRF k5 LG (sentence) | Gemma router |
|---|---|---|---|---|---|---|---|---|
| retrieval fixes closed-book | 2 | What accession number does the Carnegie Museum of Art list for the painting “Odalisque Coiffure Verte (Odalisque with Green Headdress)”? | 62.19.2 | 1923.1.1 (0.00) | 62.19.2 (1.00) | 62.19.2 (1.00) | Carnegie Museum of Art lists “Odalisque Coiffure Verte (Odalisque with Green Headdress)” with accession number 62.19.2. (0.12) | 62.19.2 (1.00) |
| retrieval fixes closed-book | 3 | Which artist is credited for the Carnegie Museum of Art painting “Metamorphosis (Homage to Kafka)”? | Manuel Rivera | Salvador Dalí (0.00) | Manuel Rivera (1.00) | Manuel Rivera (1.00) | The artist credited for “Metamorphosis (Homage to Kafka)” is Manuel Rivera (Spanish, 1927) (0.29) | Manuel Rivera (1.00) |
| short answer wins | 8 | When is the Pittsburgh Penguins game against the Florida Panthers scheduled in December? | December 10, 2026 | December 19 (0.50) | Saturday, December 12, 2026 (0.57) | December 10, 2026 (1.00) | The Pittsburgh Penguins play the Florida Panthers on December 10 and December 12, 2026 (0.40) | December 10, 2026 (1.00) |
| short answer wins | 9 | Which department does the Carnegie Museum of Art catalog assign to “Portrait of Mrs. Anne Dashwood”? | Fine Arts | Paintings & Sculpture (0.00) | Fine Arts (1.00) | Fine Arts (1.00) | The Carnegie Museum of Art catalogs “Portrait of Mrs. Anne Dashwood” under the Department of Fine Arts. (0.24) | The Carnegie Museum of Art catalogs “Portrait of Mrs. Anne Dashwood” under the Department of Fine Arts. (0.24) |
| sentence answer wins | 1 | What open mic event occurs weekly on Mondays from 8:00-10:00 PM? | Monday Night Open Mic Comedy! | Open Stage Pittsburgh (0.25) | Stand-Up Lab (0.00) | Stand-Up Lab (0.00) | The open mic event occurring weekly on Mondays from 8:00-10:00 PM is called “Monday Night Jam” at the Squirrel Hill Café (0.33) | The open mic event occurring weekly on Mondays from 8:00-10:00 PM is called “Monday Night Jam” at the Squirrel Hill Café (0.33) |
| sentence answer wins | 33 | What venue hosts the Pittsburgh Savoyards' Winter 2026 production of A Christmas Carol? | The Margaret Partee Performing Arts Center hosts the Pittsburgh Savoyards' Winter 2026 production of A Christmas Carol. | Stephen Foster Hall (0.00) | Byham Theater (0.00) | Byham Theater (0.00) | The Byham Theater hosts A Musical Christmas Carol in Pittsburgh during December 2026 (0.40) | Byham Theater (0.00) |
| Gemma beats Qwen | 31 | How many games are the Chatham Cougars men’s basketball scheduled to play in December 2026? | 5 games | 5 (1.00) | 3 (0.00) | 5 (1.00) | The Chatham Cougars men’s basketball is scheduled to play five games in December 2026 (0.13) | 5 (1.00) |
| Gemma beats Qwen | 43 | On how many days of the week is the Mt. Lebanon Public Library open? | 7 days per week | Six (0.00) | 5 (0.00) | 7 (1.00) | The Mt. Lebanon Public Library is open seven days of the week (0.29) | 7 (1.00) |
| all systems fail | 15 | Who is the conductor leading the Pittsburgh Symphony Orchestra concert "Fiddlesticks: Once Upon a Melody" at Heinz Hall on November 14, 2026? | Andrés Franco | Gustavo Gimeno (0.00) | Manfred Honeck (0.00) | Susanna Mälkki (0.00) | The conductor leading the Pittsburgh Symphony Orchestra’s "Fiddlesticks" concert on November 14, 2026, is Francesco Lecce-Chong (0.00) | Susanna Mälkki (0.00) |
| all systems fail | 61 | Which 2026 Pitt men's basketball opponent plays at Canastra Hammer Arena? | Rider | Duquesne (0.00) | Central Michigan (0.00) | Saint Joseph’s (0.00) | The 2026 Pitt men's basketball opponent playing at Canastra Hammer Arena is North Florida (0.00) | Saint Joseph’s (0.00) |
