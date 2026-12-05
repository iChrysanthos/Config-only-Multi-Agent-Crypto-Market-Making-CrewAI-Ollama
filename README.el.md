# Config-only Multi-Agent Crypto Market Making (CrewAI + Ollama)

[![Language](https://img.shields.io/badge/Language-Python%203.12-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![Framework](https://img.shields.io/badge/Framework-CrewAI-FF5A50)](https://www.crewai.com/)
[![LLM](https://img.shields.io/badge/LLM-Ollama%20(llama3.2)-6E40C9)](https://ollama.com/)
[![Data](https://img.shields.io/badge/Data-Binance%20BTCUSDT%201m-F0B90B)](https://data.binance.vision/)
![Trading](https://img.shields.io/badge/Trading-Paper%20only-E67E22)
![MSc Thesis](https://img.shields.io/badge/MSc%20Thesis-Cyprus%20University%20of%20Technology-2E7D32)
[![License](https://img.shields.io/badge/License-MIT-4CAF50)](LICENSE)

[![English](https://img.shields.io/badge/-English-6E7781?style=for-the-badge)](README.md)
[![Ελληνικά](https://img.shields.io/badge/-%CE%95%CE%9B%CE%9B%CE%97%CE%9D%CE%99%CE%9A%CE%91-0969DA?style=for-the-badge)](README.el.md)

Μεταπτυχιακή εργασία: ένα σύστημα market making σε paper trading (χωρίς πραγματικές συναλλαγές), όπου οι ρόλοι των agents, οι εργασίες, τα prompts και τα όρια κινδύνου βρίσκονται σε αρχεία YAML (`src/config/`). Το CrewAI τα συντονίζει με ένα μοντέλο Ollama που τρέχει τοπικά. Το χρονοδιάγραμμα είναι στο `TIMELINE.md`.

## 1. Εγκατάσταση περιβάλλοντος

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Αντίγραψε το `.env.example` σε `.env` και άλλαξέ το αν χρειάζεται:

```
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=llama3.2
```

## 2. Εκκίνηση του Ollama

Εγκατάστησε το Ollama (https://ollama.com/download), αν δεν το έχεις ήδη. Η εφαρμογή τρέχει τον server στο παρασκήνιο. Από τερματικό μπορείς επίσης να τον ξεκινήσεις και να κατεβάσεις ένα μοντέλο:

```powershell
ollama serve
ollama pull llama3.2
ollama list
```

Το `OLLAMA_MODEL` στο `.env` πρέπει να είναι ένα μοντέλο που έχεις ήδη κατεβάσει.

## 3. Γρήγορος έλεγχος (smoke test)

Τρέχει μόνο τον Data Agent πάνω σε ένα δοκιμαστικό στιγμιότυπο, για να επιβεβαιωθεί ότι η διαδρομή CrewAI -> Ollama -> απάντηση δουλεύει πριν μπουν πραγματικά δεδομένα αγοράς:

```powershell
.\.venv\Scripts\python.exe src\smoke_test.py
```

Αναμένεται μία γραμμή αυστηρού JSON με τα πεδία του δοκιμαστικού στιγμιότυπου (`timestamp`, `bid`, `ask`, `last_price`, `recent_trades`).

## 4. Όλο το pipeline (δοκιμαστικά δεδομένα)

Τρέχει και τους 7 agents (Data -> Feature -> Regime -> Quote -> Risk -> Simulation -> Report) με τη σειρά, πάνω σε ένα σταθερό δοκιμαστικό στιγμιότυπο:

```powershell
.\.venv\Scripts\python.exe src\main.py
```

Είναι έλεγχος της δομής και των συνδέσεων, όχι ακόμα επικυρωμένο pipeline. Ο χειρισμός λαθών για τις απαντήσεις σε αυστηρό JSON υπάρχει μόνο από την Εβδομάδα 7 του `TIMELINE.md` και μετά, οπότε ένα μικρό τοπικό μοντέλο μπορεί κάποιες φορές να δώσει λάθος μορφή σε κάποιο βήμα και να σπάσει την αλυσίδα. Τα πραγματικά δεδομένα αγοράς, η βελτίωση των `agents.yaml`/`tasks.yaml` και ο έλεγχος κινδύνου έρχονται σε επόμενες εβδομάδες του χρονοδιαγράμματος.

## 5. Λήψη ιστορικών δεδομένων BTCUSDT (Εβδομάδα 2: κατανόηση δεδομένων)

Κατεβάζει δωρεάν δημόσια δεδομένα από το https://data.binance.vision (χωρίς API key) και τα μετατρέπει σε στιγμιότυπα με τη μορφή που περιμένει ο Data Agent. Το εύρος ημερομηνιών είναι σταθερό στο `src/download_data.py` (όχι «τις τελευταίες N ημέρες»), ώστε κάθε εκτέλεση να δίνει τα ίδια δεδομένα:

```powershell
.\.venv\Scripts\python.exe src\download_data.py
.\.venv\Scripts\python.exe src\build_snapshots.py
```

Γράφει τα ημερήσια αρχεία CSV (klines) στο `data/raw/` και ένα στιγμιότυπο ανά λεπτό στο `data/snapshots/BTCUSDT-1m-<start>-<end>.jsonl`. Και τα δύο είναι μέσα στο repo, ώστε να διατηρείται ακριβώς το σύνολο δεδομένων των πειραμάτων, ακόμα κι αν η Binance σβήσει αργότερα παλιά δεδομένα. Ξανατρέξε τα scripts μόνο αν θέλεις να αλλάξεις ή να επεκτείνεις το εύρος ημερομηνιών.

**Σημαντικός περιορισμός**: τα δωρεάν ιστορικά δεδομένα της Binance έχουν μόνο OHLCV και συναλλαγές, όχι πραγματικές ιστορικές τιμές bid/ask (order book). Τα `bid` και `ask` κάθε στιγμιότυπου είναι προσέγγιση από το εύρος high-low του κεριού (περιορισμένο στα 5-50 bps), και τα `recent_trades` κατασκευάζονται από τον όγκο και τον αριθμό συναλλαγών του κεριού, δεν είναι πραγματικές μεμονωμένες συναλλαγές. Είναι τεκμηριωμένη απλοποίηση για το εύρος της εργασίας, όχι πραγματικά δεδομένα μικροδομής της αγοράς.

## 6. Στατικό σύστημα αναφοράς (Baseline A)

Ντετερμινιστικό σύστημα με σταθερούς κανόνες (χωρίς LLM), σε όλο το σύνολο δεδομένων. Είναι το σημείο σύγκρισης που ζητά η εκφώνηση της εργασίας:

```powershell
.\.venv\Scripts\python.exe src\run_baseline.py
```

Γράφει το `BASELINE_METRICS.md` (Net PnL, Max Drawdown, Fill Ratio, Mean Absolute Inventory Deviation, Risk Violations Count, Kill-Switch Count).

## 7. Backtest με agents (Agentic B) σε σύγκριση με το Baseline A

Τρέχει όλο το pipeline των 5 agents με CrewAI + Ollama (Data -> Feature -> Regime -> Quote -> Risk) σε ένα σταθερό παράθυρο 30 στιγμιότυπων, και ξανατρέχει το Baseline A στο ίδιο ακριβώς παράθυρο, για δίκαιη σύγκριση:

```powershell
.\.venv\Scripts\python.exe src\run_agentic_backtest.py
```

Γράφει το `AGENTIC_METRICS.md`. Κάθε βήμα χρειάζεται 5 διαδοχικές κλήσεις στο τοπικό LLM, γι' αυτό καλύπτει μόνο ένα μικρό παράθυρο και όχι όλο το σύνολο δεδομένων (η κατάσταση, δηλαδή απόθεμα και μετρητά, μεταφέρεται από βήμα σε βήμα).

## 8. Έλεγχοι κινδύνου μέσα στον κώδικα (guardrails)

Τα `src/risk_validation.py` και `src/guardrails.py` προσθέτουν ντετερμινιστικό έλεγχο και διόρθωση σε 5 από τα 7 στάδια (Data, Feature, Regime, Quoting, Risk), μέσω του μηχανισμού `guardrail=` του CrewAI στο `crew.py`. Η «ωμή» απάντηση του μικρού τοπικού LLM δεν χρησιμοποιείται ποτέ χωρίς έλεγχο. Το guardrail του Risk agent (`clamp_quote`) εφαρμόζει τα όρια αποθέματος, spread και μεγέθους του `risk.yaml` και έναν έλεγχο λογικής τιμής: η προτεινόμενη τιμή πρέπει να είναι κοντά στην πραγματική τιμή της αγοράς του στιγμιότυπου, όχι απλώς εσωτερικά συνεπής. Σε ό,τι δεν διαβάζεται ή είναι εκτός ορίων, το σύστημα σταματά με ασφάλεια (kill-switch).

## Αποτελέσματα και περιγραφές πειραμάτων

Η πορεία των πειραμάτων (πολλά backtests, ρύθμιση prompts και guardrails, έλεγχοι επαναληψιμότητας) είναι καταγεγραμμένη όπως έγινε, όχι μόνο ως τελική σύνοψη:

- `DATA_NOTES.md`: δοκιμαστική επανάληψη των Data/Feature agents σε πραγματικά στιγμιότυπα, για την αξιοπιστία της «ωμής» εξόδου του LLM πριν υπάρξουν guardrails.
- `BASELINE_METRICS.md` / `AGENTIC_METRICS.md`: οι πιο πρόσφατες μετρικές για κάθε σύστημα.
- `REPRODUCIBILITY.md`: 2 ανεξάρτητες πλήρεις εκτελέσεις και των δύο συστημάτων, όπως ζητά η εκφώνηση για την επαναληψιμότητα.
- `TUNING_COMPARISON.md`: 7 εκτελέσεις του backtest στο ίδιο παράθυρο, σε όλη την πορεία ρύθμισης, διάγνωσης και διόρθωσης (ρύθμιση prompts, κάλυψη με guardrails, μια υπόθεση που απορρίφθηκε, η διόρθωση της πραγματικής αιτίας και έλεγχος επαναληψιμότητας της διόρθωσης), με τα ωμά αποτελέσματα κάθε εκτέλεσης στο `run_logs/`.

## Δομή του project

```
src/
  config/
    agents.yaml     # οι ρόλοι/στόχοι των 7 agents (Data, Feature, Regime,
                     Quote, Risk, Simulation, Report)
    tasks.yaml      # μία εργασία ανά agent, συνδεδεμένες μέσω `context`, με
                     αυστηρές μορφές απάντησης σε JSON
    risk.yaml       # όρια αποθέματος/spread/μεγέθους/λογικής τιμής, kill-switch,
                     βασική τιμή και προεπιλογές regime (μπαίνουν στο
                     tasks.yaml κατά την εκκίνηση, δεν είναι γραμμένα στην Python)
  crew.py           # η κλάση CrewBase που συνδέει agents.yaml/tasks.yaml/risk.yaml·
                     το LLM του Ollama είναι μία μοναδική `@llm` συνάρτηση
  risk_validation.py # clamp_quote/risk_guardrail: όρια κινδύνου μέσα στον κώδικα
                     + έλεγχος λογικής τιμής, κοινά για το guardrail του Risk
                     agent και για το στατικό baseline
  guardrails.py     # guardrails μέσα στον κώδικα για Data/Feature/Regime/Quote
  baseline.py       # Baseline A (σταθεροί κανόνες): features/regime/quote/fill
  main.py           # εκκίνηση: όλο το pipeline των 7 agents σε δοκιμαστικό στιγμιότυπο
  smoke_test.py     # εκκίνηση: μόνο ο Data Agent, σε δοκιμαστικό στιγμιότυπο
  download_data.py  # κατεβάζει τα klines BTCUSDT από το data.binance.vision
  build_snapshots.py # μετατρέπει τα klines σε στιγμιότυπα για τον Data Agent
  replay_sample.py  # δοκιμή αξιοπιστίας των Data/Feature agents (DATA_NOTES.md)
  run_baseline.py   # backtest του Baseline A σε όλα τα δεδομένα (BASELINE_METRICS.md)
  run_agentic_backtest.py # Agentic B έναντι Baseline A στο ίδιο παράθυρο (AGENTIC_METRICS.md)
data/                # τα δεδομένα των πειραμάτων· ξαναφτιάχνονται με τα δύο scripts παραπάνω
  raw/BTCUSDT/1m/*.csv
  snapshots/*.jsonl
run_logs/            # οι μετρικές κάθε μεμονωμένης εκτέλεσης backtest
```

## Άδεια χρήσης

Διατίθεται με την [άδεια MIT](LICENSE). Copyright © 2026 Chrysanthos Spyrou.

## Αποποίηση ευθύνης

Πρόκειται για ερευνητικό και εκπαιδευτικό project. Κάνει μόνο paper trading και δεν στέλνει ποτέ πραγματικές εντολές σε κανένα exchange. Τίποτα σε αυτό το repository δεν αποτελεί χρηματοοικονομική ή επενδυτική συμβουλή, και το λογισμικό δίνεται «ως έχει», χωρίς καμία εγγύηση.
