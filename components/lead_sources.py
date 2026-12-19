"""
Strat de validare a sursei lead-urilor.

Doar lead-urile cu sursă consimțită intră în fluxul de contactare directă:
  - manual      : introdus de agent, care confirmă că are temei legal de contact
  - csv_import  : import listă a agenției, cu confirmare explicită de temei legal
  - meta_ads    : formular Meta Lead Ads completat voluntar de cumpărător
  - google_ads  : formular Google Ads lead-gen
  - crm_import  : contacte existente din CRM-ul agenției

Sursele istorice de scraping (facebook_group, olx) NU mai sunt valide pentru
contactare — lead-urile vechi cu aceste surse rămân în DB doar ca istoric.
"""

SOURCE_MANUAL = "manual"
SOURCE_CSV_IMPORT = "csv_import"
SOURCE_META_ADS = "meta_ads"
SOURCE_GOOGLE_ADS = "google_ads"
SOURCE_CRM_IMPORT = "crm_import"

VALID_CONTACT_SOURCES = {
    SOURCE_MANUAL,
    SOURCE_CSV_IMPORT,
    SOURCE_META_ADS,
    SOURCE_GOOGLE_ADS,
    SOURCE_CRM_IMPORT,
}

# Surse vechi, păstrate doar pentru afișarea istoricului
LEGACY_SOURCES = {"facebook_group", "olx"}


def is_contactable_source(source: str) -> bool:
    return (source or "").strip().lower() in VALID_CONTACT_SOURCES
