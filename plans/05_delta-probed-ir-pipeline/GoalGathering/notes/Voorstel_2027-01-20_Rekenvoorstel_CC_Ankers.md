# Rekenvoorstel A: de CCSD(T)-ankers

Voor de supervisor, voor het gesprek van 20 januari 2027. Eén pagina, naast rekenvoorstel B (anharmonische DFT-labels). Alle
prijzen zijn schattingen; waar een regel buiten het gemeten gebied wordt doorgetrokken, staat dat erbij. Er is niets berekend of
aangevraagd: dat besluit valt in het gesprek.

## Wat het oplevert

Het netwerk leert nu het verschil tussen B3LYP en een plaatsvervanger (ωB97X). Met deze ankers leert het het verschil met
CCSD(T): het product drukt dan frequenties van CCSD(T)-niveau af voor een molecuul waarvoor alleen B3LYP is gerekend.

## Wat er gerekend wordt

De lijst van 600 moleculen in uw klassen, zonder fluor en chloor (`probes/results_m1/anchor_ideal_2026-12-20/ideal_list.md`):

| klasse | aantal |
|---|---|
| aromatische koolwaterstoffen, tot coroneen | 30 |
| koolwaterstoffen met een zijgroep | 65 |
| stikstof in de ring / als zijgroep | 110 / 75 |
| carbonyl: aldehyden, chinonen, ringketonen, ketonen, overig | 60 / 10 / 15 / 15 / 20 |
| zuurstof in de ring / als zijgroep | 45 / 45 |
| zwavel in de ring / als zijgroep | 40 / 20 |
| fosfor in de ring / als zijgroep | 30 / 20 |

Per molecuul het recept van de pagina "recept en geometrie": CCSD(T)/cc-pVDZ plus de MP2-stap naar ano-pVQZ, op het eigen minimum
van de composiet. 25 van de 600 hebben of maken we al; 575 zijn te maken.

## Wat het kost

| deel | moleculen | kernuren |
|---|---|---|
| breedte: tot 250 cc-pVDZ-functies (tot ongeveer antraceen) | 536 | 765.000 |
| diepte: tot 315 functies, zuivere PAK's tot 400 (coroneen) | 39 | 817.000 |
| samen | 575 | 1.582.000 |

Meer dan de helft van de rekentijd zit dus in 39 grote moleculen; de 30 aromatische koolwaterstoffen alleen zijn 701.000 kernuren.

Hoe de prijs is gemaakt: het CCSD(T)-deel met de regel van `probes/anchor_plan.py`, maal 1,3 (de mediaan van gemeten over
geschatte uren op acht ankers van november; spreiding 0,69 tot 1,59); de MP2-stap uit drie gemeten rekentijden. Boven 190 functies
is het CCSD(T)-deel een doorgetrokken vijfde macht; coroneen heeft er 396. Niet meegeteld: de optimalisatie naar het eigen minimum
(enkele procenten per anker, gemeten op de plaatsvervanger, niet op CCSD(T)).

**Geheugen bepaalt de machine.** Eén CCSD(T)-gradiënt van pyreen (274 functies) had meer dan 31,5 GB nodig en liep daarop vast
(1 december); de werkelijke piek is niet gemeten. Voor 312 tot 315 functies schatten we meer dan 55 GB en ongeveer een dag per
gradiënt op 8 kernen. De diepte vraagt dus knooppunten met veel geheugen.

## Waar

| route | omvang | prijs | doorlooptijd |
|---|---|---|---|
| NWO-kleine aanvraag, rechtstreeks bij SURF (Snellius) | tot 1.000.000 SBU | gratis | "binnen 2 weken" |
| contract van de universiteit met SURF | op aanvraag | € 17 per 1.000 SBU | na akkoord van de ICT-coördinator |
| NWO-grote aanvraag | boven 1.000.000 SBU | gratis | 2 tot 3 maanden |

Eén SBU is één kernuur op een gewoon knooppunt; een knooppunt met meer geheugen telt 1,5 tot 2 keer. De aanvraag wordt getekend
door een vaste onderzoeker; een student mag gebruiker zijn. Eigen software (pip, Conda, Apptainer) is volgens de documentatie
toegestaan. Tegen € 17 per 1.000 SBU kost de hele lijst € 27.000 of meer; uw resterende € 1.500 tot 2.000 koopt daar ongeveer
100.000 SBU.

## Ons voorstel

1. **Nu: een NWO-kleine aanvraag voor de breedte** (536 moleculen, 765.000 kernuren, binnen de 1.000.000 SBU als het
   merendeel op gewone knooppunten past).
2. **Daarna: de diepte** (39 grote moleculen) via een grote aanvraag of het contract, nadat de geheugenpiek op één groot
   molecuul is gemeten.

## Wat niet vaststaat

- Hoeveel ankers 2 cm⁻¹ vragen. Onze leercurve op plaatsvervangende labels kruist 3 cm⁻¹ bij ongeveer 167 ankers voor de moeilijkste
  soort trilling en komt, doorgetrokken tot 2,7 keer voorbij het laatste gemeten punt, bij 520 tot 550 op 2 cm⁻¹.
- Bij SURF: de maximale looptijd van een taak, PySCF en Psi4 op het systeem, internet vanaf de rekenknooppunten. Er is daar nog
  niets geprobeerd (`GoalGathering/notes/SURF_Compute_Options_2026-11-28.md`, een bron per bewering).
- De prijs van de grote moleculen: een doorgetrokken regel, en de geheugenpiek is alleen als ondergrens bekend.

## De vraag aan u

Wilt u de kleine aanvraag voor de breedte tekenen, en wilt u de diepte (grote zuivere PAK's, chinonen) in dezelfde ronde of later?
