# 🗺️ Sync Repo Map

Workflow manuale di GitHub Actions per generare o aggiornare `repo_map.json` in modo incrementale, con uno step opzionale di arricchimento tramite IA.

Per evitare di aggiornare a mano la mappa del progetto a ogni modifica, Action Gem supporta una generazione incrementale in due fasi:

1. Scanner locale deterministico (scripts/generate_repo_map.py):
   - Scansiona la directory del progetto ignorando cartelle di build/cache/IDE e i file generati.
   - Estrae i simboli principali (classi, enum, mixin, funzioni, export) con regex estendibili per linguaggio.
   - Preserva role e features già presenti nel repo_map.json esistente (idempotente).
   - Aggiorna l'elenco dei file e contrassegna con "Da descrivere:" solo i nuovi moduli.

Comando locale:

```bash
python3 scripts/generate_repo_map.py --project action_gem
```

2. Arricchimento AI (scripts/enrich_repo_map.py):
    - Aggiungendo come SECRET una chiave api Gemini, è possibile aggiornare i file contrassegnati "Da descrivere:" con la descrizione analizzata del file.


## <a id="repo-map"></a>📄 Cos'è repo_map.json
`repo_map.json` è un indice leggero e leggibile (sia da persone sia da strumenti o assistenti IA) che riassume la struttura del repository (ovvero le funzionalità per ogni file), senza dover rileggere ogni volta tutti i file sorgente. Viene generato/aggiornato in modo incrementale da `generate_repo_map.py` e può essere committato sul branch selezionato tramite il workflow manuale.
In sintesi è uno strumento da dare in pasto a qualsiasi IA per capire quali file inviare per modifiche o nuove creazioni (richiesta nuove funzionalità). L'app `"action-gem"` lavora con questo file.

### <a id="struttura-basilare"></a>🧩 Struttura basilare
- **`project`**: nome del progetto (es. `"ultron-barsantu"`).
- **`summary`**: descrizione sintetica dello scopo complessivo del repository.
- **`files`**: dizionario indicizzato per percorso relativo del file, dove ogni voce contiene:
  - **`role`**: responsabilità o funzione del file; per i file nuovi non ancora descritti, il generatore imposta `"Da descrivere: <nome_file>"`.
  - **`features`**: tag funzionali per la discovery mirata dei file.
  - **`exports`**: simboli principali esposti dal file, come classi, enum, provider o funzioni.


## <a id="file-coinvolti"></a>📁 File coinvolti
- **`.github/workflows/sync-repo-map.yml`**: job manuale (`workflow_dispatch`) senza dipendenze da altri job né trigger su `push`; gestisce checkout, Python 3.12, generazione, eventuale arricchimento IA e commit/push (anche alla prima creazione di `repo_map.json`).
- **`generate_repo_map.py`**: scansiona il progetto (ignorando cartelle di build/cache come `.git`, `build`, `node_modules`, `venv` e filtrando le estensioni consentite), estrae gli export principali e preserva le descrizioni già presenti.
- **`enrich_repo_map.py`**: script opzionale per lo step IA che compila i campi `role` ancora marcati come `"Da descrivere:"`.
- **`repo_map.json`**: file di output generato e aggiornato sul branch scelto al lancio.

## <a id="come-usarlo"></a>🚀 Come usarlo
1. Vai nella scheda **Actions** di GitHub e seleziona **Sync Repo Map**.
2. Scegli il **Branch** dal menu a tendina (il workflow usa `${{ github.ref_name }}` per checkout e push).
3. Compila (se vuoi) `version_label` per personalizzare il messaggio di commit (la `description` è solo testo di aiuto nel form; non ha effetti tecnici).
4. Attiva `describe_with_ai` solo se vuoi compilare con l'IA le voci `"Da descrivere:"`.
5. Clicca su **Run workflow**.

> N.B. Lo script fa delle chiamate gemini api che **potrebbero dare errori di sovraccarico o rate limit**. In questi casi l'action committa i file processati, ma i rimanenti devono essere completati con delle **run successive**.

## <a id="configurazione"></a>⚙️ Configurazione necessaria
- **Permessi**: `permissions: contents: write` (Settings → Actions → General → Workflow permissions) per consentire `git commit` e `git push`.
- **Secret IA**: se abiliti `describe_with_ai`, configura `GEMINI_API_KEY` in **Settings → Secrets and variables → Actions**.
- **Percorsi script**: controlla che `generate_repo_map.py` (e l'eventuale `enrich_repo_map.py`) si trovino nel percorso richiamato dal workflow.
- **`.gitignore`**: verifica che `repo_map.json` non sia ignorato se vuoi tracciarlo nel repository.

[⬆️ Torna al README](../README.md#indice)