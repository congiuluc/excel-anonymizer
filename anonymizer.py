"""
Modulo core per l'anonimizzazione dei dati sensibili tramite Microsoft Presidio.

Fornisce la classe PresidioWrapper che gestisce l'analisi e l'anonimizzazione
del testo con supporto per italiano e inglese.
"""

from __future__ import annotations

from collections import defaultdict
from typing import Any

import pandas as pd
import streamlit as st
from langdetect import detect, LangDetectException
from presidio_analyzer import AnalyzerEngine, RecognizerResult
from presidio_analyzer.nlp_engine import NlpEngineProvider
from presidio_anonymizer import AnonymizerEngine
from presidio_anonymizer.entities import OperatorConfig


# ──────────────────────────────────────────────────────────────────────
# Costanti
# ──────────────────────────────────────────────────────────────────────

SUPPORTED_LANGUAGES = ["it", "en"]

DEFAULT_ENTITIES: list[str] = [
    # Cross-language
    "PERSON",
    "EMAIL_ADDRESS",
    "PHONE_NUMBER",
    "LOCATION",
    "DATE_TIME",
    "CREDIT_CARD",
    "IBAN_CODE",
    "IP_ADDRESS",
    "URL",
    "NRP",
    # Italian-specific
    "IT_FISCAL_CODE",
    "IT_DRIVER_LICENSE",
    "IT_PASSPORT",
    "IT_IDENTITY_CARD",
    "IT_VAT_CODE",
]

SPACY_MODELS = {
    "en": "en_core_web_lg",
    "it": "it_core_news_lg",
}


# ──────────────────────────────────────────────────────────────────────
# Inizializzazione Presidio (cached – caricato una sola volta)
# ──────────────────────────────────────────────────────────────────────

@st.cache_resource(show_spinner="Caricamento motore NLP…")
def _load_engines() -> tuple[AnalyzerEngine, AnonymizerEngine]:
    """Carica AnalyzerEngine e AnonymizerEngine con modelli spaCy IT + EN."""
    configuration = {
        "nlp_engine_name": "spacy",
        "models": [
            {"lang_code": lang, "model_name": model}
            for lang, model in SPACY_MODELS.items()
        ],
    }
    provider = NlpEngineProvider(nlp_configuration=configuration)
    nlp_engine = provider.create_engine()

    analyzer = AnalyzerEngine(
        nlp_engine=nlp_engine,
        supported_languages=SUPPORTED_LANGUAGES,
    )
    anonymizer = AnonymizerEngine()
    return analyzer, anonymizer


# ──────────────────────────────────────────────────────────────────────
# Classe wrapper
# ──────────────────────────────────────────────────────────────────────

class PresidioWrapper:
    """Wrapper attorno a Presidio Analyzer + Anonymizer."""

    def __init__(self) -> None:
        self.analyzer, self.anonymizer = _load_engines()

    # ── Analisi ──────────────────────────────────────────────────────

    def analyze_text(
        self,
        text: str,
        language: str = "it",
        entities: list[str] | None = None,
        score_threshold: float = 0.35,
    ) -> list[RecognizerResult]:
        """Analizza un testo e restituisce le entità rilevate."""
        return self.analyzer.analyze(
            text=text,
            language=language,
            entities=entities or DEFAULT_ENTITIES,
            score_threshold=score_threshold,
        )

    # ── Anonimizzazione singola cella ────────────────────────────────

    def anonymize_cell(
        self,
        text: str,
        language: str = "it",
        strategy: str = "replace",
        entities: list[str] | None = None,
        score_threshold: float = 0.35,
    ) -> tuple[str, list[RecognizerResult]]:
        """
        Anonimizza una singola cella di testo.

        Restituisce:
            (testo_anonimizzato, lista_entità_rilevate)
        """
        results = self.analyze_text(
            text, language, entities, score_threshold
        )
        if not results:
            return text, []

        operators = self._build_operators(strategy, results)
        anonymized = self.anonymizer.anonymize(
            text=text,
            analyzer_results=results,
            operators=operators,
        )
        return anonymized.text, results

    # ── Anonimizzazione DataFrame ────────────────────────────────────

    def anonymize_dataframe(
        self,
        df: pd.DataFrame,
        columns: list[str],
        strategy: str = "replace",
        progress_callback: Any | None = None,
    ) -> tuple[pd.DataFrame, dict[str, int]]:
        """
        Anonimizza le colonne selezionate di un DataFrame.

        Applica mask o replace all'intero contenuto di ogni cella
        nelle colonne selezionate, senza analisi NLP.

        Args:
            df: DataFrame sorgente.
            columns: lista di colonne da anonimizzare.
            strategy: "replace" o "mask".
            progress_callback: funzione(current, total) per aggiornare progresso.

        Restituisce:
            (DataFrame anonimizzato, stats {colonna: numero_celle_anonimizzate})
        """
        result_df = df.copy()
        stats: dict[str, int] = {}

        total_cells = len(columns) * len(df)
        processed = 0

        for col in columns:
            anonymized_count = 0
            for idx in df.index:
                value = df.at[idx, col]

                # Skip celle non-stringa, vuote o NaN
                if not isinstance(value, str) or not value.strip():
                    processed += 1
                    if progress_callback:
                        progress_callback(processed, total_cells)
                    continue

                result_df.at[idx, col] = self._apply_strategy(value, strategy, col)
                anonymized_count += 1

                processed += 1
                if progress_callback:
                    progress_callback(processed, total_cells)

            stats[col] = anonymized_count

        return result_df, stats

    # ── Metodi privati ───────────────────────────────────────────────

    @staticmethod
    def _apply_strategy(value: str, strategy: str, column_name: str) -> str:
        """
        Applica la strategia di anonimizzazione all'intero contenuto della cella.

        - replace: sostituisce con <COLONNA_ANONIMIZZATA>
        - mask: sostituisce con asterischi della stessa lunghezza
        """
        if strategy == "mask":
            return "*" * len(value)
        # replace (default)
        return f"<{column_name.upper()}_REDACTED>"

    @staticmethod
    def _build_operators(
        strategy: str,
        results: list[RecognizerResult],
    ) -> dict[str, OperatorConfig]:
        """Costruisce gli operatori di anonimizzazione per ogni entity type."""
        entity_types = {r.entity_type for r in results}
        operators: dict[str, OperatorConfig] = {}

        for entity_type in entity_types:
            if strategy == "mask":
                operators[entity_type] = OperatorConfig(
                    "mask",
                    {
                        "chars_to_mask": 100,
                        "masking_char": "*",
                        "from_end": False,
                    },
                )
            else:  # replace (default)
                operators[entity_type] = OperatorConfig(
                    "replace",
                    {"new_value": f"<{entity_type}>"},
                )

        return operators

    @staticmethod
    def _detect_column_language(
        series: pd.Series,
        language_mode: str,
    ) -> str:
        """
        Rileva la lingua di una colonna.

        In modalità 'auto', campiona le prime 20 righe non-nulle
        e usa langdetect per determinare la lingua prevalente.
        """
        if language_mode in ("it", "en"):
            return language_mode

        # Modalità auto: campionamento
        text_values = (
            series.dropna()
            .astype(str)
            .str.strip()
            .loc[lambda s: s.str.len() > 10]
            .head(20)
        )
        if text_values.empty:
            return "it"  # fallback

        lang_counts: dict[str, int] = defaultdict(int)
        for text in text_values:
            try:
                detected = detect(text)
                if detected in SUPPORTED_LANGUAGES:
                    lang_counts[detected] += 1
                else:
                    lang_counts["en"] += 1  # fallback per lingue non supportate
            except LangDetectException:
                continue

        if not lang_counts:
            return "it"

        return max(lang_counts, key=lang_counts.get)  # type: ignore[arg-type]
