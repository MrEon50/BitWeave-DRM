# 🧵 `BitWeave DRM` – Self-Describing Bitwise Rule Matrix with Adaptive Memory

[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue.svg)](https://www.python.org/downloads/)
[![Tests](https://img.shields.io/badge/tests-72%2F72%20passed-success.svg)](run_all_tests.py)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Zero Float Core](https://img.shields.io/badge/Core-Zero%20Float-critical.svg)](#1-idea-i-filozofia-projektu)

**BitWeave DRM** (Dynamic Rule Matrix) to lekki, wysoce deterministyczny silnik reguł bitowych i adaptacyjnej pamięci operujący **wyłącznie na prymitywach niskopoziomowych** (`&`, `|`, `^`, `~`, `<<`, `>>`). Łączy wydajność sprzętowych operacji bitowych z elastycznością deklaratywnych, samoopisujących się schematów danych w formacie JSON.

---

## 💡 1. Idea i Filozofia Projektu

Współczesne systemy decyzyjne i modele adaptacyjne w ogromnym stopniu polegają na arytmetyce zmiennoprzecinkowej (`float`), co wprowadza narzut pamięciowy, błędy zaokrągleń, brak pełnego determinizmu między architekturami oraz zależność od ciężkich frameworków numerycznych.

**BitWeave DRM** powstał w oparciu o odmienną filozofię:

- **Zero Float at Core**: Rdzeń ewaluacji reguł, maskowania i wstrzykiwania bitów operuje w 100% na liczbach całkowitych o stałej szerokości (8, 16, 32, 64 bity).
- **Self-Describing Binary Layouts**: Układ bitów nie jest wpisany na sztywno w kodzie. Dowolne struktury danych (flagi, liczniki, stany, progi bezpieczeństwa) są definiowane deklaratywnie w JSON i kompilowane do masek bitowych w czasie wykonania.
- **Dyskretna Homeostaza i Adaptacja**: Zamiast ciągłego gradientu, system monitoruje równowagę polaryzacji reguł ($\Phi$ – balans reguł ekspansji vs ochrony) oraz entropię Shannona ($H$) satysfakcji reguł. Przy wystąpieniu stagnacji system stosuje deterministyczne perturbacje XOR oparte na generatorze LCG, wybijając matrycę ze stanu uśpienia.

---

## 🏗️ 2. Architektura Projektu

Projekt podzielony jest na modularne, spójne warstwy odpowiedzialności:

```
BitWeave DRM/
├── bitweave_drm/                    # Pakiet główny
│   ├── core/                        # Warstwa bitowa
│   │   ├── bitword.py               # Niezmienne słowo bitowe BitWord (8, 16, 32, 64-bit)
│   │   ├── fields.py                # BitFieldGroup – metadane wycinka pól i walidacja zakresów
│   │   ├── engine.py                # Silnik operacji bitowych i ewaluacji reguł relacyjnych
│   │   ├── rules.py                 # BitRule – reguły (eq, lte, gte, ne, all, any) + statystyki
│   │   └── file_mapper.py           # FileMapper – adaptacyjna kwantyzacja i mapowanie plików
│   ├── memory/                      # Pamięć samoopisująca
│   │   ├── schema.py                # Parser i walidator schematów JSON (ParsedSchema, RuleBinding)
│   │   └── memory.py                # BitMemory – rejestracja schematów i generowanie reguł
│   ├── adaptive/                    # Warstwa adaptacji i homeostazy
│   │   ├── tracker.py               # BitSatisfactionTracker – śledzenie dyskretnych hitów/prób
│   │   ├── governor.py              # BitGovernor – regulator balansu polaryzacji Φ
│   │   ├── entropy.py               # EntropyMonitor – monitor entropii Shannona H i Emergency Revive
│   │   └── chaos.py                 # DeterministicLCG – reprodukowalny generator pseudolosowy
│   ├── persistence/                 # Warstwa trwałości
│   │   └── state.py                 # StateManager – atomowe snapshoty JSON stanu systemu
│   ├── steganography/               # Moduł demonstracyjny bezpieczeństwa bitowego
│   │   ├── encoder.py               # StegoEncoder – ukrywanie danych w wolnych bitach PNG/plików
│   │   ├── decoder.py               # StegoDecoder – odzyskiwanie ukrytych wiadomości z weryfikacją CRC
│   │   └── detector.py              # StegoDetector – detekcja anomalii steganograficznych entropią
│   └── drm.py                       # BitWeaveDRM – fasada wysokiego poziomu (Unified API)
├── schemas/                         # Przykładowe schematy systemowe
│   └── system_state_v1.json
├── tests/                           # Zestaw 72 testów jednostkowych i integracyjnych
├── demo_cli.py                      # Interaktywne demo symulacji DRM
├── demo_cli_file_mapper.py          # Demo kwantyzowanego mapowania struktur plików
├── demo_cli_stego.py                # Demo steganografii i analizy bezpieczeństwa
└── pyproject.toml                   # Konfiguracja pakietu PEP 517/518
```

### Schemat Przepływu Danych w Cyklu:

```
                 ┌────────────────────────────────┐
                 │       Kontekst BitWord         │
                 └──────────────┬─────────────────┘
                                │
                                ▼
                 ┌────────────────────────────────┐
                 │       BitMemory / Engine       │
                 │   (Ewaluacja reguł bitowych)   │
                 └──────────────┬─────────────────┘
                                │ (hit / trial)
                                ▼
                 ┌────────────────────────────────┐
                 │     BitSatisfactionTracker     │
                 │  (Dyskretne okna i statystyki) │
                 └───────┬────────────────┬───────┘
                         │                │
            (Rates / Φ)  │                │  (Rates / H)
                         ▼                ▼
          ┌───────────────────┐    ┌───────────────────┐
          │    BitGovernor    │    │  EntropyMonitor   │
          │ (Balans Φ & XOR)  │    │(Stagnacja & Revive│
          └───────────────────┘    └───────────────────┘
```

---

## 🚀 3. Szybki Start

### Instalacja i Wymagania

Projekt wymaga Pythona 3.10+ i nie posiada żadnych zewnętrznych zależności w trybie produkcyjnym.

```bash
# Sklonowanie repozytorium
git clone https://github.com/twoj-login/bitweave-drm.git
cd "BitWeave DRM"
```

### Wykorzystanie Fasady Wysokiego Poziomu (`BitWeaveDRM`)

```python
from bitweave_drm import BitWeaveDRM

# 1. Załadowanie schematu i automatyczna inicjalizacja DRM
drm = BitWeaveDRM.from_schema("schemas/system_state_v1.json", seed=42)

# 2. Wykonanie pojedynczego cyklu symulacji
step_info = drm.step()
print(f"Cykl: {step_info['cycle']}, Φ: {step_info['phi']:+.2f}, H: {step_info['entropy']:.3f}")

# 3. Uruchomienie symulacji na 100 cykli
history = drm.run(100)

# 4. Pobranie podsumowania metryk
metrics = drm.get_metrics()
print(f"Ukończone cykle: {metrics['cycles_completed']}")
print(f"Pewność reguł: {metrics['rule_confidence_rates']}")

# 5. Atomowy zapis i odczyt pełnego stanu
drm.save_state("snapshot.json")
restored_drm = BitWeaveDRM.load_state("snapshot.json")
```

### Uruchomienie Dostępnych Narzędzi CLI

```bash
# 1. Główna symulacja adaptacyjnej matrycy reguł
python demo_cli.py --demo --cycles 100

# 2. Narzędzie do kwantyzowanej analizy struktur plików (FileMapper)
python demo_cli_file_mapper.py

# 3. Demonstracja steganografii i detekcji anomalii bitowych
python demo_cli_stego.py
```

---

## 🧪 4. Weryfikacja i Testy

Projekt posiada 100% pokrycia kluczowych ścieżek kodu testami jednostkowymi i integracyjnymi.

Uruchomienie wbudowanego runnera (bez zewnętrznych zależności):

```bash
python run_all_tests.py
```

Uruchomienie przez `pytest`:

```bash
python -m pytest -v
```

---

## 🌌 5. Potencjał i Zastosowania Projektu

Dzięki połączeniu zerowego narzutu float, deklaratywnych schematów i dyskretnej homeostazy, **BitWeave DRM** posiada szeroki wachlarz zastosowań:

1. **Systemy Wbudowane, Mikrokontrolery i Edge Computing (IoT):**
   - Zdolność do uruchomienia deterministycznej logiki decyzyjnej na mikrokontrolerach z minimalną ilością RAM/Flash (np. ARM Cortex-M, RISC-V, ESP32) bez konieczności wsparcia sprzętowego FPU.
2. **Deterministyczne Systemy Cyber-Fizyczne i Krytyczne:**
   - Całkowity brak dryfu numerycznego i nieoznaczoności zaokrągleń float – te same wejścia zawsze generują identyczny stan reguł, co ma kluczowe znaczenie w robotyce, lotnictwie i automatyce przemysłowej.
3. **Cyfrowa Forensyka, Bezpieczeństwo i Inspekcja Plików:**
   - Moduł `FileMapper` i `StegoDetector` umożliwiają błyskawiczną identyfikację zniekształceń strukturalnych, ukrytych ładunków steganograficznych czy uszkodzeń plików bez potrzeby czasochłonnej pełnej dekompresji.
4. **Symulacje Sztucznego Życia (ALife) i Pamięci Asocjacyjnej:**
   - Wykorzystanie sprzężenia zwrotnego pomiędzy entropią $H$, balansem $\Phi$ a perturbacjami XOR tworzy samoregulujący się organizm bitowy zdolny do unikania martwych punktów decyzyjnych.
5. **Bezpośrednia Akceleracja Sprzętowa (FPGA / ASIC / SIMD):**
   - Reprezentacja reguł w postaci masek `BitWord` i operacji bitowych mapuje się bezpośrednio 1:1 na instrukcje wektorowe procesora (AVX-512, NEON) lub sprzętowe komórki logiczne LUT w układach FPGA.

## ⚖️ Klauzula Odpowiedzialności (Dual-Use & Ethics)

> [!CAUTION]
> **Oświadczenie Autora:**
> Narzędzie zostało stworzone wyłącznie w celach badawczych, edukacyjnych oraz rozwoju metod obronnych i analizy struktur cyfrowych.
>
> _Twórca projektu nie ponosi odpowiedzialności za jego niegodne lub szkodliwe wykorzystanie — niczym wytwórca noży do chleba, który służąc rzemiosłu, czasem wolałby, aby ostrze w ogóle nie musiało istnieć._

---

## 📄 Licencja

Projekt udostępniany jest na warunkach licencji **MIT**. Szczegóły w pliku `LICENSE` (lub nagłówkach plików źródłowych).
