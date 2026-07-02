# Χρονοδιάγραμμα

Στόχος ολοκλήρωσης: **τέλος Δεκεμβρίου 2026**
Απόλυτο όριο (hard deadline): **Μάιος 2027**
Έναρξη: **3 Ιουλίου 2026**

Το αρχικό assignment brief πρότεινε 10 εβδομάδες με έναρξη 16 Φεβρουαρίου 2026 (ημερομηνία που έχει παρέλθει). Παρακάτω το πρόγραμμα προσαρμόστηκε σε ρεαλιστική βάση ~26 εβδομάδων (Ιούλιος–Δεκέμβριος 2026), με ~5 μήνες buffer μέχρι το Μάιο 2027 σε περίπτωση καθυστέρησης.

## Φάση 1 — Setup & Θεμέλια (Ιούλ 3 – Ιούλ 24, 2026, 3 εβδ.)

| Εβδομάδα | Περίοδος | Εργασία | Παραδοτέο |
|---|---|---|---|
| 1 | 3–9 Ιουλ | Setup CrewAI + Ollama, smoke test | Proof of run |
| 2 | 10–16 Ιουλ | Data understanding & sample replay (BTCUSDT) | Data notes |
| 3 | 17–24 Ιουλ | Βιβλιογραφική επισκόπηση (draft κεφ. 3 thesis) | Literature review v1 |

## Φάση 2 — Config & Agents (Ιούλ 25 – Αυγ 21, 2026, 4 εβδ.)

| Εβδομάδα | Περίοδος | Εργασία | Παραδοτέο |
|---|---|---|---|
| 4 | 25–31 Ιουλ | agents.yaml v1 (Data, Feature, Regime, Quote, Risk, Simulation, Report) | Agent definitions |
| 5 | 1–7 Αυγ | tasks.yaml v1 | End-to-end flow v1 |
| 6 | 8–14 Αυγ | risk.yaml + validations (inventory limits, kill-switch) | Safety constraints |
| 7 | 15–21 Αυγ | Strict JSON output contracts + fallback handling | Stable pipeline v1 |

## Φάση 3 — Πειράματα (Αυγ 22 – Οκτ 2, 2026, 6 εβδ.)

| Εβδομάδα | Περίοδος | Εργασία | Παραδοτέο |
|---|---|---|---|
| 8 | 22–28 Αυγ | Baseline experiments (static rules) | Metrics table v1 |
| 9 | 29 Αυγ–4 Σεπ | Agentic experiments (LLM-assisted) | Metrics table v2 |
| 10 | 5–11 Σεπ | Prompt/config tuning, round 1 | Stability logs v1 |
| 11 | 12–18 Σεπ | Prompt/config tuning, round 2 | Stability logs v2 |
| 12 | 19–25 Σεπ | Επιπλέον runs για αναπαραγωγιμότητα (≥2 πλήρεις εκτελέσεις) | Run logs |
| 13 | 26 Σεπ–2 Οκτ | Ανάλυση Baseline vs Agentic, buffer για ξαναδοκιμές | Comparative analysis |

## Φάση 4 — Συγγραφή Πλήρους Thesis (Οκτ 3 – Δεκ 4, 2026, 9 εβδ.)

| Εβδομάδα | Περίοδος | Εργασία | Παραδοτέο |
|---|---|---|---|
| 14 | 3–9 Οκτ | Κεφ. 1 Introduction + 2 Research Methodology | Draft κεφ. 1-2 |
| 15 | 10–16 Οκτ | Κεφ. 3 Review of Literature (οριστικό) | Draft κεφ. 3 |
| 16 | 17–23 Οκτ | Κεφ. 4 Discussion (open questions, suggestions) | Draft κεφ. 4 |
| 17 | 24–30 Οκτ | Κεφ. 5 Results / Findings | Draft κεφ. 5 |
| 18 | 31 Οκτ–6 Νοε | Κεφ. 6 Discussion of the Findings | Draft κεφ. 6 |
| 19 | 7–13 Νοε | Κεφ. 7 Conclusions + Abstract + Acknowledgements | Draft κεφ. 7 |
| 20 | 14–20 Νοε | Πίνακες, σχήματα, βιβλιογραφία, formatting (40-60 σελ.) | Πλήρες draft report |
| 21 | 21–27 Νοε | Ανασκόπηση από επιβλέποντα + διορθώσεις | Revised draft |
| 22 | 28 Νοε–4 Δεκ | Τελικές διορθώσεις κειμένου | Final report |

## Φάση 5 — Demo & Παράδοση (Δεκ 5 – Δεκ 31, 2026, 4 εβδ.)

| Εβδομάδα | Περίοδος | Εργασία | Παραδοτέο |
|---|---|---|---|
| 23 | 5–11 Δεκ | Προετοιμασία 12-15λεπτης παρουσίασης | Slides v1 |
| 24 | 12–18 Δεκ | Πρόβες demo (live end-to-end) | Slides v2 + demo script |
| 25 | 19–25 Δεκ | Buffer / τελικές ρυθμίσεις | — |
| 26 | 26–31 Δεκ | **Τελική υποβολή** | Final package (YAML configs, run logs, report, slides) |

## Buffer ζώνη (Ιαν – Μάιος 2027)

Αν χρειαστεί παράταση πέραν του Δεκεμβρίου 2026 (π.χ. καθυστέρηση feedback επιβλέποντα, τεχνικά προβλήματα με Ollama/CrewAI, επανάληψη πειραμάτων), υπάρχει περιθώριο ~5 μηνών μέχρι το **Μάιο 2027** ως απόλυτο όριο.

## Automatic fail conditions (από το brief — παραμένουν σε ισχύ ανεξαρτήτως χρονοδιαγράμματος)

1. Οποιαδήποτε χρήση live trading με πραγματικά κεφάλαια.
2. Απουσία baseline σύγκρισης.
3. Απουσία υποχρεωτικών metrics.
4. Μη αναπαραγώγιμη εκτέλεση.
