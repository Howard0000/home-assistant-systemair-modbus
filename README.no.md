# 🌬️ Systemair Modbus v2.1.0 — Én integrasjon. Tre måter å koble til. 🚀

**Norsk** · [Read in English](README.md)

[![HACS](https://img.shields.io/badge/HACS-Default-green.svg)](https://hacs.xyz/) ![Versjon](https://img.shields.io/badge/Versjon-2.1.0-blue) ![Modbus TCP](https://img.shields.io/badge/Modbus-TCP%2FIP-0A7EA4) ![Modbus RTU](https://img.shields.io/badge/Modbus-RTU-0A7EA4)

### 🎉 En milepæl for Systemair Modbus

**Modbus TCP/IP + Modbus RTU — samlet i én Home Assistant-integrasjon.**

Versjon **2.1.0** legger til en tredje tilkoblingstype, det lokale **HTTP-API-et i SAVE Connect 2.0**, og støtte for eldre **CD3**-kontrollere, i tillegg til Modbus TCP/IP og Modbus RTU. **Systemair SAVE** og **eldre CD4/CD3-kontrollere (eksperimentell støtte)** støttes.

- 🌐 **Modbus TCP/IP:** Tilkobling via Ethernet-/Wi-Fi-gateway, for eksempel Elfin EW11 eller en kompatibel Systemair-gateway.
- 🔌 **Modbus RTU:** Tilkobling via ESPHome-seriegrensesnitt, inkludert Home Assistant Connect AUX-2 med USB–RS485-adapter og ESP32-baserte RS485-enheter med kompatibel ESPHome seriell proxy.
- 📡 **SAVE Connect 2.0 (HTTP-API):** Koble direkte til en SAVE Connect 2.0-enhet på nettverket, uten gateway eller kabling.
- 🏠 **Én integrasjon:** De samme kjente Home Assistant-entitetene og styringsmulighetene, der aggregatet støtter funksjonene.
- 🛠️ **Bedre dokumentasjon:** Egne veiledninger for [TCP/IP](docs/modbus-tcp.no.md), [RTU](docs/modbus-rtu.no.md) og [HTTP-API](docs/modbus-http.md) (engelsk).

Integrasjonen gir overvåking og styring av Systemair ventilasjonsaggregater med vekt på stabil kommunikasjon, energieffektiv drift og forutsigbare entiteter. Funksjoner varierer mellom modeller og konfigurasjoner; se kompatibilitetstabellen nedenfor for fysisk verifiserte tilkoblinger.

⚠️ **Merk:**\
Dette er et **uoffisielt community-prosjekt** og er **ikke utviklet,
støttet eller vedlikeholdt av Systemair**.

⚠️ **Ansvarsfraskrivelse:**\
Denne integrasjonen leveres **som den er**, uten noen form for garanti.\
Du bruker den **på eget ansvar**. Forfatteren er ikke ansvarlig for
eventuelle skader, datatap eller feilfunksjon på ventilasjonsanlegget
ditt, utstyr eller eiendom.

Verifiser alltid endringer direkte på aggregatet og sørg for at systemet
er korrekt konfigurert.\
Ved usikkerhet, kontakt kvalifisert fagperson.

------------------------------------------------------------------------

## ✨ Funksjoner

### Ventilasjon og drift

-   Visning av faktisk drift basert på aggregatets konfigurasjon
-   Temperaturer (ute, tilluft, avtrekk, ettervarmer, osv.)
-   Viftehastigheter og driftsstatus
-   Varmegjenvinning
-   Filterstatus, gjenværende tid og alarmer
-   Korrekt filter-reset (skriver tidsstempel til aggregatet)
-   Konfigurerbar filterbytte-periode

### Energieffektivitet

-   **Eco-modus**
-   Behovsstyrt ventilasjon (der aggregatet støtter dette)
-   Borte- og feriemodus
-   Energieffektiv drift basert på belastning og aggregatets
    konfigurasjon

### Komfort

-   **Frikjøling** når betingelser er oppfylt
-   Party- og Boost-modus
-   Manuell viftehastighetskontroll (Lav / Normal / Høy)
-   Skrivebart tilluft-temperatursetpunkt
-   Beregnet avkasttemperatur (utledet fra systemverdier)

-   Justerbar varighet for peismodus (SAVE, 1–60 minutter)

### Brukeropplevelse

-   Norsk og engelsk språkstøtte (følger Home Assistant-språk)
-   Konsistente og stabile entiteter
-   Innebygde **knapper** for vanlige handlinger
-   Robust håndtering av midlertidig tap av Modbus-tilkobling

------------------------------------------------------------------------

## Nytt i v2.1.0

- **SAVE Connect 2.0 (HTTP-API):** tilkobling via aggregatets lokale HTTP-API, uten Modbus TCP. Lesing og skriving er verifisert på ekte maskinvare.
- **CD3:** eldre aggregater med EC-versjon under 5 (for eksempel 4.02.00) blir gjenkjent automatisk og bruker registrene de har.
- **CD4/CD3:** digitale innganger (for eksempel peisfunksjon) kan styres fra Home Assistant.
- **CD4:** detaljerte alarmer, med egen sensor for hver alarm og en sensor som viser aktive alarmer.
- **SAVE:** ny sensor for varmegjenvinningsgrad, og rettet sensor for varmeveksler og beregnet avkasttemperatur.
- **SAVE:** estimert luftmengde virker nå også på aggregater som rapporterer modellen som for eksempel `SAVE VSR 500`.
- **Filter byttet** nullstiller nå filtertimeren.
- Justerbare innstillinger følger Systemairs dokumenterte grenser. Verdier aggregatet ville ignorert, avvises med en feilmelding. Tilluftssetpunkt 12–30 °C.
- Riktig status for filteralarm når alarmen er kvittert, men fortsatt aktiv.
- Stabilitetsrettinger: entitetene blir utilgjengelige når aggregatet ikke svarer, manglende verdier vises som ukjent i stedet for oppdiktede tall, og oppdateringsintervallet er minst 10 sekunder.
- **Modbus RTU:** et aggregat som ikke svarer, blir oppdaget etter omtrent 20 sekunder i stedet for flere minutter.
- Krever Home Assistant **2026.10** eller nyere.

Se [CHANGELOG.md](CHANGELOG.md) for detaljer.

## Nytt i v2.0.0

- Automatisk modellidentifikasjon for SAVE og CD4, med modellnavn i enhetsinformasjonen når tilgjengelig.
- Lesbar varmetype for CD4.
- Justerbar varighet for peismodus (SAVE, 1–60 minutter).
- Eco-varmeoffset (SAVE): 0–10 °C der registeret støttes.
- Slave-ID 1–247 for TCP og RTU; standardverdi 1.

## 🚀 Tidligere forbedringer (v1.3.0)

v1.3.0 inneholder betydelige forbedringer for både SAVE og eldre CD4-systemer:

- Forbedret status og entiteter for SAVE ettervarme / varmeeffekt
- Forbedret visning og diagnostikk for aktivert / aktiv ECO
- Utvidet styring og diagnostikk for frikjøling
- Nye diagnostiske entiteter for Auto / Demand Control
- Standard pollingintervall er endret fra 10 til 30 sekunder for å redusere
  Modbus-belastningen og potensielt forbedre stabiliteten til det fysiske touchdisplayet
- Betydelig utvidet støtte for eldre CD4-systemer
- Native CD4 Fan-entitet med sikker håndtering av manuell viftestopp
- Oppdatert CD4 Climate-entitet med automatisk temperaturområde basert på varmeelementkonfigurasjon
  - 12–22 °C med konfigurert varmeelement
  - 15–19 °C uten konfigurert varmeelement
- Støtte for CD4 Manual summer / temperatur AV
- Utvidet CD4-diagnostikk og registerstøtte

Integrasjonen er under aktiv utvikling med sterkt fokus på korrekthet,
stabilitet og transparent entitetsoppførsel.

---

## 📋 Støttede modeller og teststatus

Se kompatibilitetstabellen nedenfor for SAVE-, CD4- og CD3-modeller, TCP/IP, RTU og luftmengde-estimat.

### 🧪 CD4 (legacy) – eksperimentell støtte

Støtte for eldre Systemair-aggregater med **CD4-kontroller** er inkludert
i integrasjonen og har blitt betydelig utvidet i v1.3.0.

⚠️ **Viktig:**

- CD4 bruker et annet Modbus-registerkart enn SAVE
- Støtten er fortsatt **eksperimentell** mens testing på fysiske aggregater fortsetter
- Tilgjengelige funksjoner kan variere mellom eldre aggregatmodeller og konfigurasjoner

**CD3 (fra v2.1.0):** Eldre aggregater med EC-versjon under 5 (CD3-panel,
for eksempel EC 4.02.00) blir gjenkjent automatisk ut fra versjonen på
styrekortet. Registre som bare finnes på 5.x-styrekort, leses ikke, så noen
få CD4-sensorer er ikke tilgjengelige på CD3. Enheten viser *(CD3)* eller
*(CD4)* i modellnavnet og EC-versjonen som fastvare. Verifisert på en
VTR200/B og en VTR300/B med EC 4.02.00.

### Hva som fungerer per nå

- Native Home Assistant **Fan-entitet** for viftestyring
  - Av / Lav / Medium / Høy
  - Av er bare tilgjengelig dersom aggregatet tillater manuell viftestopp
- Native Home Assistant **Climate-entitet**
  - Temperaturstyring med automatisk valgt område:
    - 12–22 °C med konfigurert varmeelement
    - 15–19 °C uten konfigurert varmeelement
  - Av / Manual summer
  - Aktuell tillufttemperatur
  - Viftemodus kan styres direkte fra Climate-entiteten
  - Varmestatus basert på faktisk status for ettervarmer
- Tilluft-, avtrekk-, avkast-, ute- og overopphetings-/frostbeskyttelsestemperaturer
- Faktiske SF / EF RPM-verdier
- Status for rotor, ettervarmer, avriming og alarm
- Filterstatus og grunnleggende systemverdier
- Tekniske og rå CD4-verdier er tilgjengelige som diagnostiske entiteter der dette er relevant

**Climate Av og Fan Av er to separate funksjoner.**

Climate Av setter CD4-temperaturreguleringen til Manual summer /
temperatur AV. Dette stopper **ikke** ventilasjonsviftene.

Fan Av er bare tilgjengelig dersom aggregatet rapporterer at manuell
viftestopp er tillatt.

### 🔌 Digitale innganger på CD4/CD3 (fra v2.1.0)

CD4-kretskortet har sju **digitale innganger (DI1–DI7)**. Det er skrueklemmer der man kan koble en bryter eller kontakt, for eksempel en knapp på veggen. Når kontakten sluttes, gjør aggregatet det inngangen er satt opp til.

Integrasjonen kan **aktivere disse inngangene fra Home Assistant**, akkurat som om kontakten var sluttet fysisk:

| Bryter | Hva inngangen gjør |
|---|---|
| **DI 1, DI 2, DI 3** | Fritt valgbar viftekombinasjon. Hver inngang settes opp i CD-panelets servicemeny (**Config DI 1–3**) med tilluft (SF) og avtrekk (EF) på av, lav, normal eller høy. Eksempel: «SF high EF nom» gir overtrykk, som brukes som **peisfunksjon**. |
| **DI 5 forlenget drift/boost** | Forlenget drift / boost. Overstyrer valgt viftehastighet. |
| **DI 7 borte/hjemme** | Borte/hjemme-funksjonen. |

DI4 (varmer av/på) vises bevisst ikke, og DI6 (spjeldtest) er bare lesbar.

**Slik tar du det i bruk:**

1. Finn ut hvilken inngang som er satt opp til funksjonen du vil styre. Se i servicemenyen på CD-panelet under **Config DI 1–3**, eller i installasjonsdokumentasjonen.
2. Bryterne er **deaktivert som standard**. Åpne CD4-enheten i Home Assistant, aktiver bare den inngangen du bruker, og gi den gjerne et nytt navn, for eksempel «Peis» for DI 3.
3. Slå bryteren på for å aktivere funksjonen og av for å avslutte den.

**Godt å vite:**

- Bryteren viser om **funksjonen faktisk er aktiv**, uansett om den er utløst fra Home Assistant, en fysisk bryter eller trådløst.
- Er den fysiske kontakten sluttet, kan funksjonen **ikke** slås av fra Home Assistant. Bryteren går da tilbake til på ved neste oppdatering.
- Aktiverer du en inngang som ikke er satt opp, skjer det sannsynligvis ingenting. Er den satt opp til noe annet enn du tror, skjer *det*. Aktiver derfor bare innganger du vet hva gjør.
- Testet på VTR300 (CD4) over Modbus TCP, og på VTR300/B med CD3 (EC 4.02.00). Ikke tilgjengelig via SAVE Connect 2.0.

### Testing og tilbakemelding

CD4-støtten er omfattende testet på fysisk VSR 500/CD4-hardware før v1.3.0.

Følgende oppførsel er verifisert på ekte hardware:

- Toveis temperaturstyring mellom Home Assistant og CD4-kontrolleren
- Climate Av / Manual summer og retur til temperaturstyring
- Automatisk temperaturområde basert på varmeelementkonfigurasjon:
  - 12–22 °C med elektrisk varmeelement aktivert/konfigurert
  - 15–19 °C uten elektrisk varmeelement aktivert/konfigurert
- Status for varmegjenvinning som følger fysisk drift på aggregatet
- Status for elektrisk ettervarme som følger fysisk drift
- Viftestyring og relevante sensorverdier

CD4 er fortsatt merket som eksperimentell fordi eldre aggregater og
konfigurasjoner kan variere. Tilbakemeldinger fra andre CD4-baserte
anlegg er derfor fortsatt svært velkomne.

Rapporter gjerne både vellykkede tester og uventet oppførsel via GitHub Issues.

------------------------------------------------------------------------

## ✅ Testede aggregater / kompatibilitet

**✅ = fysisk testet tilkobling. — = ikke bekreftet fysisk testet (betyr ikke at tilkoblingen ikke støttes).** HTTP-API-et finnes bare på SAVE-aggregater med SAVE Connect 2.0.

**Luftmengde-estimat** betyr at modellen har en modellspesifikk beregning i integrasjonen. Det betyr ikke at beregningen er verifisert mot målte luftmengder. Spesielt er maksimumsverdien for VTR 300 SAVE ikke uavhengig verifisert. CD4 har ikke denne beregningen.

| Serie | Modell / type | Kontroller | TCP/IP testet | RTU testet | HTTP-API testet | Luftmengde-estimat (m³/h) |
|---|---|---|:---:|:---:|:---:|:---:|
| VSR | VSR 150 | CD4 | — | — | — | ❌ |
| VSR | VSR 150/B | SAVE | — | — | — | ✅ |
| VSR | VSR 200/B | SAVE | — | — | — | ✅ |
| VSR | VSR 300 | SAVE | ✅ | — | — | ✅ |
| VSR | VSR 300 | CD4 | — | — | — | ❌ |
| VSR | VSR 300DE | CD4 | — | — | — | ❌ |
| VSR | VSR 400 | SAVE | — | — | — | ✅ |
| VSR | VSR 500 | SAVE | — | — | ✅ | ✅ |
| VSR | VSR 500 | CD4 | ✅ | — | — | ❌ |
| VSR | VSR 700 | SAVE | — | — | — | ✅ |
| VTR | VTR 100/B | SAVE | — | — | — | ✅ |
| VTR | VTR 150K | SAVE | — | — | — | ✅ |
| VTR | VTR 150K | CD4 | ✅ | — | — | ❌ |
| VTR | VTR 150/B | SAVE | — | — | — | ✅ |
| VTR | VTR 200B | CD4 | ✅ | — | — | ❌ |
| VTR | VTR 200B | CD3 | — | ✅ | — | ❌ |
| VTR | VTR 250/B | SAVE | ✅ | — | ✅ | ✅ |
| VTR | VTR 275/B | SAVE | — | — | — | ✅ |
| VTR | VTR 300 | SAVE | ✅ | — | — | ✅ |
| VTR | VTR 300 | CD4 | ✅ | — | — | ❌ |
| VTR | VTR 300 | CD3 | — | — | — | ❌ |
| VTR | VTR 350/B | SAVE | ✅ | — | — | ✅ |
| VTR | VTR 500 | SAVE | ✅ | ✅ | — | ✅ |
| VTR | VTR 500 | CD4 | — | — | — | ❌ |
| VTR | VTR 700 | SAVE | — | — | — | ✅ |
| VTC | VTC 100 | CD4 | — | — | — | ❌ |
| VTC | VTC 200 | CD4 | — | — | — | ❌ |
| VTC | VTC 200-1 | SAVE | — | — | — | ✅ |
| VTC | VTC 300 | SAVE | — | — | — | ✅ |
| VTC | VTC 300 | CD4 | — | — | — | ❌ |
| VTC | VTC 500 | SAVE | — | — | — | ✅ |
| VTC | VTC 700 | SAVE | — | — | — | ✅ |
| VTC | VTC 700 | CD4 | — | — | — | ❌ |
| VSC | VSC 100 | SAVE | — | — | — | ✅ |
| VSC | VSC 200 | SAVE | — | — | — | ✅ |
| VSC | VSC 300 | SAVE | — | — | — | ✅ |
| VR | VR 400 | CD4 | — | — | — | ❌ |
| VR | VR 700 | CD4 | ✅ | — | — | ❌ |
| VR | VR 700DK | CD4 | — | — | — | ❌ |
| VR | VR 400DE | CD4 | — | — | — | ❌ |

**Bekreftet i tidligere dokumentasjon:** VSR 300, VTR 250/B, VTR 300 og VTR 500 (SAVE) via TCP/IP, samt VSR 500 (CD4) og VTR 150K (CD4) via TCP/IP. VTR 350/B er rapportert fungerende, men ikke fullstendig funksjonstestet. VTR 500 SAVE er testet med lesing og skriving via RTU med både AUX-2 og ESP32-C6. VTR 200B med CD4 (EC 5.09.00) er testet via TCP/IP, og VTR 300 med CD4 via TCP/IP. VTR 200B med CD3 (EC 4.02.00) er testet via RTU. VTR 300 med CD3 (EC 4.02.00) er rapportert fungerende (CD3-gjenkjenning, temperatur og digitale innganger), men tilkoblingstypen er ikke oppgitt.

**SAVE Connect 2.0 (HTTP-API):** lesing og alle skrivbare entiteter er verifisert på en SAVE VSR 500 (IAM SW 1.4.0, MB SW 1.23.0/1.24.0); lesing er verifisert på en SAVE VTR 250 (IAM SW 1.4.0).

---

## 🏗️ Forutsetninger -- valg av aggregat og luftmengde

Denne integrasjonen forutsetter at ventilasjonsanlegget er **riktig
prosjektert og korrekt dimensjonert**.

-   Aggregatet må velges basert på reelle luftmengdebehov (m³/h)
-   Luftmengder per sone må være riktig balansert og innregulert
-   Home Assistant erstatter **ikke** profesjonell
    ventilasjonsprosjektering

Integrasjonen bygger på aggregatets eksisterende konfigurasjon og gir: -
overvåking - styring - automasjon

Feil valg av aggregat eller luftmengdekonfigurasjon kan ikke kompenseres
med programvare.

------------------------------------------------------------------------

## 🖥️ Eksempel på Lovelace-kort

Bildet under viser et eksempel på et Lovelace-kort satt opp manuelt i
Home Assistant ved bruk av entiteter fra denne integrasjonen.

> Selve kortet er **ikke inkludert** og kan fritt tilpasses ditt
> oppsett.

![Ventilation Card](image/Ventilasjon%20kort.png)

------------------------------------------------------------------------

## 📦 Installasjon (HACS)

### Krav

- Home Assistant **2026.10** eller nyere
- Et Systemair SAVE- eller CD4-aggregat med kompatibel Modbus-tilgang
- HACS for anbefalt installasjonsmetode
- En kompatibel TCP/IP-gateway eller RTU-serieforbindelse

### Installer integrasjonen

1. Åpne **HACS → Integrations**.
2. Søk etter **Systemair Modbus** og velg **Download**. Dersom integrasjonen ikke er tilgjengelig i HACS-søket, kan repositoryet legges til som **Custom repository** av typen **Integration**.
3. Start Home Assistant på nytt.
4. Gå til **Innstillinger → Enheter og tjenester → Legg til integrasjon → Systemair Modbus**.
5. Velg **Modbus TCP/IP (nettverk)** eller **Modbus RTU (seriell)**.
6. Følg veiledningen for valgt tilkoblingstype nedenfor.

### 🔌 Tilkoblingsveiledninger

| Tilkobling | Veiledning | Eksempel på utstyr |
|---|---|---|
| Modbus TCP/IP | **[TCP/IP – norsk](docs/modbus-tcp.no.md)** · [English](docs/modbus-tcp.md) | Elfin EW11, Systemair SAVE Connect |
| Modbus RTU | **[RTU – norsk](docs/modbus-rtu.no.md)** · [English](docs/modbus-rtu.md) | Home Assistant Connect AUX-2 med USB–RS485-adapter |
| SAVE Connect 2.0 (HTTP-API) | **[HTTP-API – English](docs/modbus-http.md)** | Systemair SAVE Connect 2.0 med IAM-firmware 1.4.x |

Veiledningene for TCP/IP og RTU dekker fysisk tilkobling, konfigurering i Home Assistant og feilsøking. **AUX-2 krever en ekstern USB–RS485-adapter i AUX-2 sin USB-port** for tilkobling til RS485 A/B på aggregatet.

### 🌐 Systemair SAVE Connect 2.0 (HTTP-API)

> **Krever v2.1.0 eller nyere.**
>
> Lesing og alle skrivbare entiteter er verifisert på en SAVE VSR 500 med IAM SW 1.4.0 (MB SW 1.23.0 og 1.24.0), og lesing på en SAVE VTR 250 med IAM SW 1.4.0. Tilbakemeldinger fra andre modeller tas gjerne imot i issues.

Noen **SAVE Connect 2.0**-enheter har ikke Modbus TCP. Enheten har i stedet en liten webserver på **port 80** med et HTTP-API som gir tilgang til de samme registrene. Denne tilkoblingstypen bruker det API-et, så det trengs verken gateway, adapter eller kabling.

**Oppsett:** Velg **Systemair SAVE Connect 2.0 (HTTP-API)** når du legger til integrasjonen, og oppgi IP-adresse, port (`80`) og oppdateringsintervall. Bare SAVE støttes.

**Sikkerhet:** API-et har ikke passord. Alle som når port 80 på enheten, kan lese og skrive registre. Hold enheten på et nettverk du stoler på, og eksponer aldri port 80 mot internett. Integrasjonen skriver bare registre og verdier som står i skrivekontrakten.

Se **[veiledningen for HTTP-API](docs/modbus-http.md)** (engelsk) for verifisering og feilsøking.

---

## 🔄 Oppgradering fra tidligere versjoner

### Gjenopprett gamle SAVE-entitets-ID-er

Under **Innstillinger → Enheter og tjenester → Systemair Modbus → Konfigurer (Alternativer)** finnes valget **«Gjenopprett gamle SAVE-entitets-ID-er (engangsoperasjon, krever sikkerhetskopi)»**.

Dette er en engangsfunksjon for brukere som trenger å gjenopprette tidligere SAVE-entitets-ID-er etter endringer i integrasjonen. Funksjonen er normalt **ikke nødvendig** ved installasjon eller oppgradering.

**Ta en sikkerhetskopi av Home Assistant før du bruker funksjonen.** Ikke aktiver den dersom entitetene allerede fungerer som forventet.

Ved gjenoppretting av tidligere ID-er kan Recorder gi advarsler dersom det allerede finnes historikk. Historikk fra midlertidige ID-er blir ikke nødvendigvis slått sammen med opprinnelig historikk. Dette påvirker ikke Modbus-kommunikasjon eller styring. Kontroller entiteter etter oppgradering.

---

## ℹ️ Begrensninger og tekniske notater

-   **Pressure Guard** er en intern sikkerhetsfunksjon i aggregatet\
    → eksponeres kun som status (kun lesing)
-   Ikke alle SAVE-modeller støtter full stopp via Modbus\
    → der full stopp ikke er tilgjengelig brukes lavest mulige
    viftehastighet
-   Tilgjengelige funksjoner avhenger av modell og konfigurasjon
-   Justerbare innstillinger følger Systemairs dokumenterte grenser;
    start- og sluttime for frikjøling godtar bare 0–8 og 21–23
-   Skriving av temperaturer forutsetter at panelet er satt til °C

## 🙏 Takk / bidragsytere

Guiden for Elfin EW11 (Modbus RTU → TCP) er basert på arbeid publisert
på [domotics.no](https://www.domotics.no/), skrevet av **Mads
Nedrehagen**.

Spesiell takk til [**Ztaeyn**](https://github.com/Ztaeyn) for bidrag til
forbedret håndtering av climate state (`hvac_action`) basert på
TRIAC-register.

Spesiell takk til [**larstobi**](https://github.com/larstobi) for bidrag
og testing av CD4-støtten, inkludert registerinformasjon og arbeidet med
viftestyring som bidro til videreutviklingen av den nye
CD4-implementasjonen.

Spesiell takk til [**stboee**](https://github.com/stboee) for omfattende
registerundersøkelser, funksjonsforslag og testing av SAVE-funksjonalitet
knyttet til ettervarme, ECO, frikjøling og Auto / Demand Control.

Spesiell takk til [**gljo**](https://github.com/gljo) (Glen Tore Johansen)
for omfattende og svært verdifull testing på fysisk VSR 500/CD4-hardware.
Testingen hans har vært et viktig bidrag til CD4-implementasjonen i v1.3.0
og har verifisert toveis temperaturstyring, Manual summer / Av, de
varmeelementavhengige temperaturområdene 12–22 °C og 15–19 °C,
varmegjenvinningsstatus, elektrisk ettervarmestatus, viftestyring og
generell CD4-oppførsel.

Spesiell takk til [**technot80**](https://github.com/technot80) for
sikrere skriving over Modbus TCP, tilkoblingen via HTTP-API-et i
SAVE Connect 2.0 og rettelsen av varmegjenvinningssensorene.

Spesiell takk til [**ChristopherSkarsethstuen**](https://github.com/ChristopherSkarsethstuen)
for styring av de digitale inngangene, detaljerte alarmer på CD4 og CD3-støtten, og til
[**egilje**](https://github.com/egilje) for ønsket om peisstyring og
funnet av coil-adressen.

Spesiell takk til [**anbugge**](https://github.com/anbugge), [**egilje**](https://github.com/egilje),
[**eireit**](https://github.com/eireit) og [**markopill**](https://github.com/markopill) for
testing på ekte maskinvare i v2.1.0: CD3, Modbus RTU og SAVE Connect 2.0.

Spesiell takk til [**francisrath**](https://github.com/francisrath) for
registerfunn som rettet filternullstillingen, alarmstatusene og
setpunktgrensene.

En AI-assistent har blitt brukt til støtte i feilsøking, refaktorering
og dokumentasjonsforbedringer under utviklingen.

Denne integrasjonen er **uavhengig utviklet** som en moderne Home
Assistant-integrasjon.

------------------------------------------------------------------------

## 📝 Lisens

MIT -- se `LICENSE`

