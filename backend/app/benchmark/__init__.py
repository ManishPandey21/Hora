"""Blind validation & benchmarking of the pyswisseph engine and the Parashara
prediction pipeline against verified charts of well-known figures.

Modules:
  anonymize  - strict anti-leakage: strip identity/dates/places, dashas -> ages
  audit      - math audit of the engine against reference / baseline values
  llm        - minimal Python LLM client (Anthropic/OpenAI, base-URL aware)
  blind      - the blind prediction runner (anonymise -> LLM -> locked JSON)
  evaluate   - unmask, score (domain / timing / grounding), build the report
"""
