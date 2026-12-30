# Build 3: how we test the creatives and feed the winners into the next batch

All test numbers produced by the pipeline are **MOCKED** (column `test_data` = `MOCK`). Nothing was published.

## 1. What gets tested
- Only creatives a human set to `approved` in the CRM tab **Creatives**.
- Batch 1 = 10 angles × 3 formats = 30 creatives. Each angle was written for one Top-10 company from Build 1.

## 2. Set-up (proposed, not connected)
| | Meta (Facebook/Instagram) | LinkedIn |
|---|---|---|
| Formats | static image (4:5), 15-second video (9:16) | carousel as PDF document ad, static image |
| Targeting | Nürnberg + 25 km, interests HR / office management | company list = Top 10 companies, job functions HR, Administration, Management |
| Structure | 2 ad sets of max. 5 ads each per format (Meta's advice), same budget per ad | 1 campaign per format, ads rotate evenly |
| Budget | same small budget per creative (mock: €100) for 7–10 days | same |

Every ad links to the lead magnet (Build 4) with `utm_content = creative_id` (e.g. `B1-04-VID`). The lead form saves it to the CRM,
so every lead and every *qualified* lead (30+ people on site, right region, real company) can be traced back to one creative.

## 3. How a winner is chosen
1. **Main metric: cost per qualified lead**, summed **per angle** over its 3 formats. One ad alone gets too few leads to judge.
2. Tie-break or no qualified lead yet: cost per lead, then click rate.
3. Top 3 angles: **scale** (more budget, make variations). Middle: keep running. Bottom 3: **stop**.
4. Within a winning angle, the best format gets most of the next budget.
5. Minimum before deciding: about 1,000 impressions per creative and 7 days. Below that, it stays "keep running".

## 4. Feeding the winners back
`Claude: next batch from the winners` reads the ranking and the texts of the top 3 angles and writes **10 new briefs**:
- **7 variations of the winners** (3, 2, 2): keep the insight, change one thing (hook, character, scenario or storytelling form), so the next test shows *what* made it work.
- **3 brand-new angles**, to keep exploring.

The briefs land in the tab **Next_Briefs** and in `output/creatives/<city>_batch_2/briefs.csv`. Start the Build 3 form with
**Next batch from the test results** and batch number 2, and the same pipeline makes and checks the next 30 creatives.

## 5. Files
- `<city>_batch_<n>/creatives.csv`: every creative with angle, persona, hook, format, check result, approval, UTM.
- `<city>_batch_<n>/index.html`: all creatives on one page.
- `<city>_batch_<n>/test_results.csv`: the ranking per angle (MOCK).
