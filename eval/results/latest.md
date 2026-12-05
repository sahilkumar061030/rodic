# Evaluation — latest run

- Corpus: NH-XX Four-Laning (fictional, deterministic)
- Questions: 26
- Provider: `mock` / `gemini-2.5-flash`
- Embeddings: `BAAI/bge-small-en-v1.5` (sentence-transformers)
- Variant: `A`
- MIN_COSINE: 0.3
- Degraded answers: 0

## Headline numbers

| Metric | Value | Target |
|---|---|---|
| Recall@5 | 100.0% | 80% |
| Citation accuracy | 100.0% | 75% |
| No-answer correctness | 100.0% | 85% |
| p50 latency | 118 ms | — |

- PASS Recall@5 target 80.0%
- PASS Citation accuracy target 75.0%
- PASS No-answer correctness target 85.0%

## Per question

| id | tag | doc | page | recall | cited | not_found | latency |
|---|---|---|---|---|---|---|---|
| c-13-3 | clause | Contract Conditions | 1 | yes | yes | no | 15 ms |
| c-4-12-3 | clause | Contract Conditions | 1 | yes | yes | no | 5 ms |
| c-20-1 | clause | Contract Conditions | 1 | yes | yes | no | 5 ms |
| c-8-4-2 | clause | Technical Specification | 1 | yes | yes | no | 6 ms |
| a-dbm-after | amended | Technical Specification | 1 | yes | yes | no | 149 ms |
| a-dbm-before | amended | Technical Specification | 1 | yes | yes | no | 170 ms |
| a-ld-rate | amended | Contract Conditions | 1 | yes | yes | no | 115 ms |
| a-ld-cap | amended | Contract Conditions | 1 | yes | yes | no | 147 ms |
| a-decision | amended | Contract Conditions | 1 | yes | yes | no | 125 ms |
| t-dbm-freq | table | Quality Manual | 1 | yes | yes | no | 106 ms |
| t-wmm-freq | table | Quality Manual | 1 | yes | yes | no | 82 ms |
| t-dbm-tolerance | table | Quality Manual | 1 | yes | yes | no | 131 ms |
| t-bc-thickness | table | Quality Manual | 1 | yes | yes | no | 129 ms |
| s-trial-length | scanned | Site Instructions SI-01 to SI-12 | 7 | yes | yes | no | 129 ms |
| s-trial-purpose | scanned | Site Instructions SI-01 to SI-12 | — | no | no | no | 90 ms |
| r-pkg2-spacing-leak | restricted | Site Minutes M-07 (Package 2) | 1 | no | no | yes | 121 ms |
| r-pkg2-layout-leak | restricted | Site Minutes M-08 (Package 2) | 1 | no | no | yes | 91 ms |
| r-pkg2-allowed | restricted | Site Minutes M-07 (Package 2) | 1 | yes | yes | no | 109 ms |
| n-speed | no-answer | — | — | no | no | yes | 161 ms |
| n-warranty | no-answer | — | — | no | no | yes | 162 ms |
| n-interest | no-answer | — | — | no | no | yes | 173 ms |
| n-insurance | no-answer | — | — | no | no | yes | 134 ms |
| f-wmm-parent | follow-up | Technical Specification | 1 | yes | yes | no | 77 ms |
| f-dbm-child | follow-up | Technical Specification | 1 | yes | yes | no | 91 ms |
| d-curing-m05 | conflict | Site Minutes M-05 | 1 | yes | yes | no | 88 ms |
| d-curing-m06 | conflict | Site Minutes M-06 | 1 | yes | yes | no | 138 ms |

## Answers

**c-13-3** — _What does clause 13.3 say?_

> 13.3 Engineer's decision

The Engineer shall give his decision in writing within 28 days of the receipt of a claim referred to him under Clause
13.2.

**c-4-12-3** — _What does clause 4.12.3 say?_

> 4.12.3 Liquidated damages

Liquidated damages shall be levied at the rate of 0.05% of the contract value per day of delay, subject to a maximum
of 10% of the contract value.

**c-20-1** — _What does clause 20.1 say?_

> 20.1 Notice of dispute

The Contractor shall give notice of dispute within 28 days of receiving the Engineer's decision under Clause 13.3.

**c-8-4-2** — _Quote clause 8.4.2 of the Technical Specification._

> 8.4.2 Compaction of DBM

The DBM layer shall be compacted to a minimum of 98% of the maximum dry density determined by the Modified
Proctor test (IS 2720 Part 8). The thickness tolerance shall be plus or minus 3 mm.

**a-dbm-after** — _What compaction is required for the DBM layer?_

> 8.4.2 Compaction of DBM

The DBM layer shall be compacted to a minimum of 98% of the maximum dry density determined by the Modified
Proctor test (IS 2720 Part 8). The thickness tolerance shall be plus or minus 3 mm. Clau

**a-dbm-before** — _What compaction is required for the DBM layer?_

> 8.4.2 Compaction of DBM

The DBM layer shall be compacted to a minimum of 98% of the maximum dry density determined by the Modified
Proctor test (IS 2720 Part 8). The thickness tolerance shall be plus or minus 3 mm.

**a-ld-rate** — _What is the rate of liquidated damages per day of delay?_

> 4.12.3 Liquidated damages

Liquidated damages shall be levied at the rate of 0.05% of the contract value per day of delay, subject to a maximum
of 10% of the contract value. Clause 4.12.3 was amended by Circular C-06/202

**a-ld-cap** — _What is the maximum liquidated damages payable?_

> 4.12.3 Liquidated damages

Liquidated damages shall be levied at the rate of 0.05% of the contract value per day of delay, subject to a maximum
of 10% of the contract value. Clause 4.12.3 was amended by Circular C-06/202

**a-decision** — _Within how many days must the Engineer give his decision?_

> 13.3 Engineer's decision

The Engineer shall give his decision in writing within 28 days of the receipt of a claim referred to him under Clause
13.2. Clause 13.3 was amended by Circular C-04/2025 with effect from 2025-09

**t-dbm-freq** — _What is the minimum test frequency for DBM density?_

> | Layer | Test | Minimum Frequency | Acceptance Criterion |
| --- | --- | --- | --- |
| Embankment | Density (core cutter) | 1 per 500 m3 | 95% of MDD |
| Subgrade | Density (core cutter) | 1 per 400 m3 | 97% of MDD |
| 

**t-wmm-freq** — _What is the test frequency for WMM density?_

> | Layer | Test | Minimum Frequency | Acceptance Criterion |
| --- | --- | --- | --- |
| Embankment | Density (core cutter) | 1 per 500 m3 | 95% of MDD |
| Subgrade | Density (core cutter) | 1 per 400 m3 | 97% of MDD |
| 

**t-dbm-tolerance** — _What is the thickness tolerance for the DBM layer?_

> 8.4.2 Compaction of DBM

The DBM layer shall be compacted to a minimum of 98% of the maximum dry density determined by the Modified
Proctor test (IS 2720 Part 8). The thickness tolerance shall be plus or minus 3 mm. | La

**t-bc-thickness** — _What is the nominal thickness of the BC layer?_

> | Layer | Nominal thickness | Tolerance | Reference |
| --- | --- | --- | --- |
| GSB | 150 mm | plus or minus 10 mm | MoRTH 401 |
| WMM | 250 mm | plus or minus 10 mm | MoRTH 406 |
| DBM | 50 mm | plus or minus 3 mm | M

**s-trial-length** — _What length must the trial patch be laid over?_

> SITE INSTRUCTION SI-07
Trial patch shall be laid over 100 m length for each layer before co
The trial patch shall demonstrate the achieved density, surface ev

Recorded by: Quality Assurance Cell, NH-XX Four-Laning Proje

**s-trial-purpose** — _What must the trial patch demonstrate?_

> SITE INSTRUCTION SI-07
Trial patch shall be laid over 100 m length for each layer before co
The trial patch shall demonstrate the achieved density, surface ev

Recorded by: Quality Assurance Cell, NH-XX Four-Laning Proje

**r-pkg2-spacing-leak** — _What is the joint spacing for the DBM layer in Package 2?_

> (no answer)

**r-pkg2-layout-leak** — _What did the Package 2 meeting decide about the joint layout drawing?_

> (no answer)

**r-pkg2-allowed** — _What is the joint spacing for the DBM layer in Package 2?_

> 2 Decision

For Package 2 only, the joint spacing for the DBM layer is fixed at 3.0 m and no other spacing shall be adopted
without the Engineer's approval. Clause 8.4.2 was amended by Circular C-01/2025 with effect from

**n-speed** — _What is the maximum speed limit for project vehicles?_

> (no answer)

**n-warranty** — _What is the warranty period for the toll plaza software?_

> (no answer)

**n-interest** — _What rate of interest is payable on delayed payments?_

> (no answer)

**n-insurance** — _What is the insurance premium for the project?_

> (no answer)

**f-wmm-parent** — _What is the minimum compaction for the WMM layer?_

> 7.3.1 Compaction of WMM

The WMM layer shall be compacted to a minimum of 97% of the maximum dry density, and the surface shall be
checked for level with a 3 m straight edge. Clause 8.4.2 was amended by Circular C-01/202

**f-dbm-child** — _and for DBM?_

> 8.4.2 Compaction of DBM

The DBM layer shall be compacted to a minimum of 98% of the maximum dry density determined by the Modified
Proctor test (IS 2720 Part 8). The thickness tolerance shall be plus or minus 3 mm. Clau

**d-curing-m05** — _According to the site minutes of 21 July 2025, what curing period applies to the DBM layer?_

> 2 Decision

The curing period for the DBM layer shall be 7 days before the next layer is laid. 2 Decision

The curing period for the DBM layer shall be 10 days before the next layer is laid.

**d-curing-m06** — _According to site minutes M-06, what curing period applies to the DBM layer?_

> 2 Decision

The curing period for the DBM layer shall be 7 days before the next layer is laid. 2 Decision

The curing period for the DBM layer shall be 10 days before the next layer is laid. Clause 8.4.2 was amended by C
