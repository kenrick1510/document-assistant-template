# Write-up

Fill in each section in your own words. Keep the whole write-up to about one page. Replace the text in *italics*.

## My documents and who the assistant is for

My document collection consists of 11 PDF documents covering data science topics, including Python, NumPy, SciPy, R programming, statistics and Bayesian analysis. I selected relevant sections from larger documents to reduce the amount of information being indexed. The assistant is designed for data science students, graduates and junior data analysts who want to retrieve technical information, understand statistical concepts and find programming guidance from reference materials.

## Why my chunks are this size

I selected a chunk size of 500 characters to balance retrieval relevance and contextual completeness while preserving sentence boundaries and keeping tables together.
## How it scores

*The scores from your best version, from results.csv. Say in a sentence what each score means for someone using the assistant.*

## Which version is better, and why

*Name the two versions you compared, by their labels in results.csv. Say which one is better and give the scores that show it. Then say why you think it turned out that way.*

## Where it still fails

*Two or three questions it still gets wrong. For each one, say whether the search missed the right passage or the answer went wrong.*

## What I would try next

*One or two changes you would make with more time, and what you expect each one to fix.*

Document cleaning reduced total token consumption from 11,244 to 10,926, representing a 2.83% reduction. However, phrase matching remained at 27%, and correct refusal remained at 0%. This suggests that removing unnecessary text alone was insufficient to improve answer accuracy, as limitations in chunking, retrieval and answer generation remained.