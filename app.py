"""
App Streamlit per l'anonimizzazione di dati sensibili in file Excel.

Utilizza Microsoft Presidio per rilevare e anonimizzare informazioni
personali identificabili (PII) con supporto per italiano e inglese.
"""

from __future__ import annotations

from io import BytesIO

import pandas as pd
import streamlit as st

from anonymizer import PresidioWrapper

# ──────────────────────────────────────────────────────────────────────
# Configurazione pagina
# ──────────────────────────────────────────────────────────────────────

st.set_page_config(
    page_title="Excel Data Anonymizer",
    page_icon="🔒",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ──────────────────────────────────────────────────────────────────────
# Sidebar
# ──────────────────────────────────────────────────────────────────────

with st.sidebar:
    st.image(
        "https://img.icons8.com/color/96/privacy.png",
        width=64,
    )
    st.title("🔒 Excel Anonymizer")
    st.markdown(
        """
        Anonimizza i dati sensibili contenuti nei tuoi file Excel
        utilizzando [Microsoft Presidio](https://microsoft.github.io/presidio/).

        **Entità rilevate:**
        - Nomi, email, telefoni
        - Codici fiscali italiani
        - IBAN, carte di credito
        - Indirizzi IP, URL
        - E molto altro…

        ---
        **Lingue supportate:** 🇮🇹 Italiano · 🇬🇧 Inglese
        """
    )
    st.caption("Powered by Microsoft Presidio + spaCy")


# ──────────────────────────────────────────────────────────────────────
# Helper – Export Excel in-memory
# ──────────────────────────────────────────────────────────────────────

def _dataframe_to_excel_bytes(df: pd.DataFrame, sheet_name: str) -> bytes:
    """Converte un DataFrame in bytes Excel (xlsx) in-memory."""
    buffer = BytesIO()
    with pd.ExcelWriter(buffer, engine="openpyxl") as writer:
        df.to_excel(writer, index=False, sheet_name=sheet_name)
    return buffer.getvalue()


# ──────────────────────────────────────────────────────────────────────
# Step 1 – Caricamento file
# ──────────────────────────────────────────────────────────────────────

st.header("📁 Step 1 — Carica il file Excel")

uploaded_file = st.file_uploader(
    "Seleziona un file Excel (.xlsx / .xls)",
    type=["xlsx", "xls"],
    help="Il file verrà processato localmente e non verrà salvato su alcun server.",
)

if uploaded_file is None:
    st.info("⬆️ Carica un file Excel per iniziare.")
    st.stop()


# ──────────────────────────────────────────────────────────────────────
# Step 2 – Selezione foglio
# ──────────────────────────────────────────────────────────────────────

st.header("📋 Step 2 — Seleziona il foglio")

try:
    xls = pd.ExcelFile(uploaded_file)
except Exception as exc:
    st.error(f"Errore nella lettura del file: {exc}")
    st.stop()

sheet_names = xls.sheet_names
selected_sheet = st.selectbox(
    "Foglio di lavoro",
    options=sheet_names,
    index=0,
)

df = pd.read_excel(xls, sheet_name=selected_sheet)

st.success(f"Foglio **{selected_sheet}** caricato: {len(df)} righe × {len(df.columns)} colonne")

# ──────────────────────────────────────────────────────────────────────
# Step 3 – Anteprima
# ──────────────────────────────────────────────────────────────────────

st.header("🔍 Step 3 — Anteprima dati")

st.dataframe(df.head(10), use_container_width=True, height=300)


# ──────────────────────────────────────────────────────────────────────
# Step 4 – Configurazione
# ──────────────────────────────────────────────────────────────────────

st.header("⚙️ Step 4 — Configurazione anonimizzazione")

col_left, col_right = st.columns(2)

with col_left:
    st.subheader("Colonne da anonimizzare")

    # Identifica solo le colonne che contengono testo (object/string)
    text_columns = df.select_dtypes(include=["object", "string"]).columns.tolist()
    all_columns = df.columns.tolist()

    select_all = st.checkbox("Seleziona tutte le colonne di testo", value=True)

    if select_all:
        selected_columns = st.multiselect(
            "Colonne",
            options=all_columns,
            default=text_columns,
            help="Le colonne non-testuali verranno saltate automaticamente durante l'analisi.",
        )
    else:
        selected_columns = st.multiselect(
            "Colonne",
            options=all_columns,
            default=[],
            help="Seleziona le colonne che contengono dati sensibili.",
        )

with col_right:
    st.subheader("Parametri")

    strategy = st.radio(
        "Strategia di anonimizzazione",
        options=["replace", "mask"],
        format_func=lambda x: {
            "replace": "🏷️ Replace — sostituisce con <COLONNA_REDACTED>",
            "mask": "🔤 Mask — maschera con asterischi (es. *****)",
        }[x],
        index=0,
    )


# ──────────────────────────────────────────────────────────────────────
# Validazione
# ──────────────────────────────────────────────────────────────────────

if not selected_columns:
    st.warning("⚠️ Seleziona almeno una colonna da anonimizzare.")
    st.stop()


# ──────────────────────────────────────────────────────────────────────
# Step 5 – Avvio anonimizzazione
# ──────────────────────────────────────────────────────────────────────

st.header("▶️ Step 5 — Avvia anonimizzazione")

st.markdown(
    f"**Riepilogo:** {len(selected_columns)} colonne · "
    f"{len(df)} righe · strategia **{strategy}**"
)

if st.button("🚀 Avvia anonimizzazione", type="primary", use_container_width=True):

    # Carica motore Presidio
    wrapper = PresidioWrapper()

    # Progress bar
    progress_bar = st.progress(0, text="Anonimizzazione in corso…")
    status_text = st.empty()

    def update_progress(current: int, total: int) -> None:
        pct = current / total if total > 0 else 1.0
        progress_bar.progress(pct, text=f"Anonimizzazione in corso… {current}/{total} celle")

    # Esegui anonimizzazione
    anonymized_df, stats = wrapper.anonymize_dataframe(
        df=df,
        columns=selected_columns,
        strategy=strategy,
        progress_callback=update_progress,
    )

    progress_bar.progress(1.0, text="✅ Anonimizzazione completata!")

    # Salva risultati in session state
    st.session_state["anonymized_df"] = anonymized_df
    st.session_state["stats"] = stats
    st.session_state["sheet_name"] = selected_sheet


# ──────────────────────────────────────────────────────────────────────
# Step 6 – Risultati
# ──────────────────────────────────────────────────────────────────────

if "anonymized_df" in st.session_state:
    st.header("📊 Step 6 — Risultati")

    tab_data, tab_stats = st.tabs(["📄 Dati anonimizzati", "📈 Statistiche rilevamenti"])

    anonymized_df: pd.DataFrame = st.session_state["anonymized_df"]
    stats: dict = st.session_state["stats"]

    with tab_data:
        st.dataframe(anonymized_df, use_container_width=True, height=400)

    with tab_stats:
        if not stats:
            st.info("Nessuna cella anonimizzata nelle colonne selezionate.")
        else:
            total_cells = sum(stats.values())
            st.metric("Celle totali anonimizzate", total_cells)

            st.markdown("---")

            stats_df = pd.DataFrame(
                [
                    {"Colonna": col, "Celle anonimizzate": count}
                    for col, count in sorted(
                        stats.items(), key=lambda x: x[1], reverse=True
                    )
                ]
            )
            st.dataframe(stats_df, use_container_width=True, hide_index=True)

    # ──────────────────────────────────────────────────────────────────
    # Step 7 – Download
    # ──────────────────────────────────────────────────────────────────

    st.header("⬇️ Step 7 — Download file anonimizzato")

    sheet_name = st.session_state.get("sheet_name", "Sheet1")
    excel_bytes = _dataframe_to_excel_bytes(anonymized_df, sheet_name)

    original_name = uploaded_file.name.rsplit(".", 1)[0] if uploaded_file else "output"
    output_filename = f"{original_name}_anonymized.xlsx"

    st.download_button(
        label=f"⬇️ Scarica {output_filename}",
        data=excel_bytes,
        file_name=output_filename,
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        type="primary",
        use_container_width=True,
    )
