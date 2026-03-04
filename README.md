# Excel Data Anonymizer

Applicazione web per l'anonimizzazione di dati sensibili in file Excel, basata su [Microsoft Presidio](https://microsoft.github.io/presidio/) e [Streamlit](https://streamlit.io/).

## Descrizione

L'app permette di:

- **Caricare** un file Excel (.xlsx / .xls)
- **Selezionare** il foglio e le colonne da anonimizzare
- **Rilevare automaticamente** entità PII (nomi, email, codici fiscali, IBAN, ecc.)
- **Anonimizzare** i dati con strategia Replace (`<PERSON>`) o Mask (`****`)
- **Scaricare** il file anonimizzato direttamente dal browser

### Entità supportate

| Categoria | Entità |
|-----------|--------|
| Cross-language | PERSON, EMAIL_ADDRESS, PHONE_NUMBER, LOCATION, DATE_TIME, CREDIT_CARD, IBAN_CODE, IP_ADDRESS, URL, NRP |
| Italian-specific | IT_FISCAL_CODE, IT_DRIVER_LICENSE, IT_PASSPORT, IT_IDENTITY_CARD, IT_VAT_CODE |

### Lingue supportate

- 🇮🇹 Italiano
- 🇬🇧 Inglese
- 🌐 Auto-detect (per colonna)

## Installazione

### 1. Crea un ambiente virtuale (consigliato)

```bash
python -m venv .venv

# Windows
.venv\Scripts\activate

# Linux / macOS
source .venv/bin/activate
```

### 2. Installa le dipendenze

```bash
pip install -r requirements.txt
```

### 3. Scarica i modelli spaCy

```bash
python -m spacy download en_core_web_lg
python -m spacy download it_core_news_lg
```

## Utilizzo

### Avvia l'applicazione

```bash
streamlit run app.py
```

L'app si aprirà nel browser all'indirizzo `http://localhost:8501`.

### Flusso di lavoro

1. **Carica** il file Excel tramite drag & drop o selezione
2. **Seleziona** il foglio di lavoro
3. **Visualizza** l'anteprima dei dati
4. **Configura** colonne, strategia, lingua e tipologie di entità
5. **Avvia** l'anonimizzazione
6. **Controlla** i risultati e le statistiche
7. **Scarica** il file anonimizzato

## Struttura del progetto

```
├── app.py              # Interfaccia Streamlit
├── anonymizer.py       # Logica core Presidio
├── requirements.txt    # Dipendenze Python
├── README.md           # Documentazione
├── data/               # Directory per file di esempio
├── .streamlit/
│   └── config.toml     # Configurazione Streamlit
├── .github/            # GitHub workflows e automazioni
└── .gitignore          # File da escludere da Git
```

## Configurazione

L'applicazione può essere personalizzata tramite il file `.streamlit/config.toml`. Esempio di configurazione:

```toml
[theme]
primaryColor = "#1f77b4"
backgroundColor = "#ffffff"
secondaryBackgroundColor = "#f0f2f6"
textColor = "#262730"
font = "sans serif"

[server]
maxUploadSize = 200
```

## Tecnologie utilizzate

- **Streamlit** - Framework per web app Python
- **Presidio** - Framework Microsoft per rilevamento e anonimizzazione PII
- **Pandas** - Manipolazione dati
- **spaCy** - NLP e Named Entity Recognition
- **openpyxl** - Lettura/scrittura file Excel

## Requisiti

- Python 3.8 o superiore
- 2GB di RAM minimo (per i modelli spaCy)
- Browser web moderno

## License

MIT
