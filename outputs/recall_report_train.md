# Recall Report - train

| Field | True | Expected | Recall |
|---|---|---|---|
| agreement_value | 6 | 10 | 60.00% |
| agreement_start_date | 6 | 10 | 60.00% |
| agreement_end_date | 3 | 10 | 30.00% |
| renewal_notice_days | 5 | 9 | 55.56% |
| party_one | 6 | 10 | 60.00% |
| party_two | 5 | 10 | 50.00% |
| **OVERALL** | 31 | 59 | **52.54%** |

## Mismatches (for QA / debugging)
| File | Field | Ground Truth | Predicted |
|---|---|---|---|
| 6683127-House-Rental-Contract-GERALDINE-GALINATO-v2-Page-1 | renewal_notice_days | 15 | None |
| 6683127-House-Rental-Contract-GERALDINE-GALINATO-v2-Page-1 | party_two | GERALDINE Q. GALINATO | GERALDINE O. GALINATO |
| 6683129-House-Rental-Contract-Geraldine-Galinato-v2 | party_two | GERALDINE Q. GALINATO | GERALDINE O. GALINATO |
| 18325926-Rental-Agreement-1 | agreement_end_date | 31.11.2009 | None |
| 24158401-Rental-Agreement | agreement_value | 12000 | None |
| 24158401-Rental-Agreement | agreement_start_date | 01.04.2008 | None |
| 24158401-Rental-Agreement | agreement_end_date | 31.03.2009 | None |
| 24158401-Rental-Agreement | renewal_notice_days | 60 | None |
| 24158401-Rental-Agreement | party_one | Hanumaiah | None |
| 24158401-Rental-Agreement | party_two | Vishal Bhardwaj | None |
| 36199312-Rental-Agreement | agreement_end_date | 31.04.2011 | None |
| 44737744-Maddireddy-Bhargava-Reddy-Rental-Agreement | agreement_value | 3000 | None |
| 44737744-Maddireddy-Bhargava-Reddy-Rental-Agreement | agreement_start_date | 20.09.2010 | None |
| 44737744-Maddireddy-Bhargava-Reddy-Rental-Agreement | agreement_end_date | 19.07.2011 | None |
| 44737744-Maddireddy-Bhargava-Reddy-Rental-Agreement | party_one | M.V.V. VIJAYA SHANKAR | M. V. V. Vijaya Shankar |
| 47854715-RENTAL-AGREEMENT | agreement_end_date | 31.02.2011 | None |
| 54770958-Rental-Agreement | agreement_value | 8000 | 5500 |
| 54770958-Rental-Agreement | agreement_start_date | 01.04.2011 | 20.04.2011 |
| 54770958-Rental-Agreement | agreement_end_date | 31.03.2012 | None |
| 54770958-Rental-Agreement | renewal_notice_days | 90 | 60 |
| 54770958-Rental-Agreement | party_one | K. Parthasarathy | Asha Ramesh & Mr.Ramesh.K.N. |
| 54770958-Rental-Agreement | party_two | Veerabrahmam Bathini | Sadasivuni Deepti & Mr.Sadasivuni Kiran |
| 54945838-Rental-Agreement | agreement_value | 5500 | 8000 |
| 54945838-Rental-Agreement | agreement_start_date | 21.04.2011 | 01.04.2011 |
| 54945838-Rental-Agreement | agreement_end_date | 19.02.2012 | None |
| 54945838-Rental-Agreement | renewal_notice_days | 60 | 90 |
| 54945838-Rental-Agreement | party_one | Asha Ramesh & Ramesh K.N | K. Parthasarathy |
| 54945838-Rental-Agreement | party_two | Sadasivuni Deepthi & Sadasivuni Kiran | Veerabrahmam Bathini |