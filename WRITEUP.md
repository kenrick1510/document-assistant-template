# Write-up

Fill in each section in your own words. Keep the whole write-up to about one page. Replace the text in *italics*.

## My documents and who the assistant is for

My document collection consists of 11 PDF documents covering data science topics, including Python, NumPy, SciPy, R programming, statistics and Bayesian analysis. I selected relevant sections from larger documents to reduce the amount of information being indexed. The assistant is designed for data science students, graduates and junior data analysts who want to retrieve technical information, understand statistical concepts and find programming guidance from reference materials.

## Why my chunks are this size

I selected a chunk size of 500 characters to balance retrieval relevance and contextual completeness while preserving sentence boundaries and keeping tables together.
## How it scores

*The scores from your best version, from results.csv. Say in a sentence what each score means for someone using the assistant.*
I evaluated the semantic version on 12 questions. It retrieved the expected page for all 10 answerable questions (recall 1.00), and 53% of the returned chunks came from an expected page (precision 0.53). Nine of the ten answers contained the expected phrase (0.90). The assistant correctly declined both questions outside the collection (1.00). The judge rated all 12 responses as supported by the passages (1.00) and found that nine of the ten answerable questions received a direct answer (0.90)

## Which version is better, and why

*Name the two versions you compared, by their labels in results.csv. Say which one is better and give the scores that show it. Then say why you think it turned out that way.*
I would use m4-meaning-judged for this collection. It matched the expected phrase on 9 of 10 answerable questions, compared with 7 of 9 scored for m4-hybrid-judged. The hybrid run’s tenth answerable question, Q02, produced invalid JSON and was excluded from that score. Q04 showed a difference in answer quality: semantic search returned vectorization, the term for expressing array operations without explicit loops, while the hybrid version answered broadcasting. Both runs reported the same recall and precision to two decimal places, so those page-level metrics alone would have missed the difference

## Where it still fails

*Two or three questions it still gets wrong. For each one, say whether the search missed the right passage or the answer went wrong.*

- Q01 — acupuncture trial. Both versions found the expected page and declined to give a count. The retrieved text referred to a table but omitted the entry showing that 10 patients were pain free. The assistant had the right page but insufficient evidence in its passages.
- Q02 — antibiotic trial. The hybrid response failed JSON validation, so the user received no answer. This was an output-format failure. The semantic run returned the expected 66 patients.
- Q04 — NumPy loops. The hybrid answer named a related concept, broadcasting, and the judge accepted it. This shows why I checked answers against the expected concept as well as the judge’s verdict

## What I would try next

*One or two changes you would make with more time, and what you expect each one to fix.*

Document cleaning reduced total token consumption from 11,244 to 10,926, representing a 2.83% reduction. However, phrase matching remained at 27%, and correct refusal remained at 0%. This suggests that removing unnecessary text alone was insufficient to improve answer accuracy, as limitations in chunking, retrieval and answer generation remained.