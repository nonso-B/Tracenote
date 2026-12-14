# Dataset license log

Every dataset and vocabulary is entered here before it is used (T2 Section 8).
A dataset whose license does not clearly permit the use is not used.

| Dataset or tool | Source address | License | Date checked | Checked by | Used for | In use |
|---|---|---|---|---|---|---|
| Authored synthetic encounters (v0.1, ENC-0001 to ENC-0005) | This repository, `tools/author_starter_encounters.py` | Project-owned. Invented content, no real patient information | 2026-11-29 | Prep | Transcripts, records, and notes | Yes |
| Starter drug-name table | This repository, `tracenote/normalize.py` | Project-owned. Common generic and brand names entered by hand | 2026-11-29 | Prep | Drug-name normalization until the RxNorm table is added | Yes |
| Synthea (The MITRE Corporation) | https://github.com/synthetichealth/synthea | Not yet checked | | | Synthetic structured patient records | No |
| ACI-Bench | https://github.com/wyim/aci-bench | Not yet checked | | | Role-played clinician and patient dialogues with notes | No |
| RxNorm (U.S. National Library of Medicine) | https://www.nlm.nih.gov/research/umls/rxnorm/ | Not yet checked | | | Drug-name normalization table | No |

Rows marked "Not yet checked" must be completed, with the license text read at
the source, before the dataset is added to the repository.
