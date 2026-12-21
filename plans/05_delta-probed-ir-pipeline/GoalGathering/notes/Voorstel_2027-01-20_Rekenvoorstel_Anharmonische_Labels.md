# Rekenvoorstel B: anharmonische DFT-labels

Voor de supervisor, voor het gesprek van 20 januari 2027. Eén pagina, naast rekenvoorstel A (de CCSD(T)-ankers). Alle prijzen zijn
schattingen uit gelogde rekentijden; er is niets berekend voor dit voorstel behalve de optelling.

## Wat het oplevert

Het netwerk leert nu een harmonische correctie; de anharmonische verschuiving komt er in het product apart bij, met VPT2 op
B3LYP-niveau. Een astrochemicus vergelijkt met gemeten banden, en die zijn anharmonisch. Met labels die het anharmonische deel
bevatten kan het netwerk dat deel zelf leren, in plaats van het voor elk nieuw molecuul te laten uitrekenen.

## Wat er gerekend wordt

De harmonische Hessianen die er liggen blijven de eerste bouwsteen. Erbij komt per molecuul en per rekenniveau het kubische en
het semi-diagonale kwartische krachtveld: twee verplaatste Hessianen per trilling, dus voor een molecuul van N atomen ongeveer
2 × (3N − 6) Hessianen, waar het harmonische label er één is.

## Wat het kost

Gemeten: de 23 volledige krachtvelden die we hebben (9 tot 26 atomen, 2.831 B3LYP/6-31G*-Hessianen, vijf threads op een
gehuurde server). Eén Hessiaan kost 0,038 × atomen^3,41 seconden; een molecuul wijkt daar een factor 1,07 van af (mediaan), hoogstens
1,37. Voor de 1.006 neutrale moleculen zonder fluor en chloor (9 tot 40 atomen):

| | Hessianen | serverdagen | prijs | op de laptop |
|---|---|---|---|---|
| één niveau (B3LYP), elke verplaatsing | 121.654 | 954 | ≈ € 4.800 | 3,9 jaar |
| idem, met de besparing voor vlakke moleculen | 102.552 | 803 | ≈ € 4.000 | 3,3 jaar |
| twee niveaus (ook ωB97X), wat het netwerk nodig heeft | | | orde € 10.000 | |

39 % van de prijs zit in de 134 moleculen boven 26 atomen, waar de regel is doorgetrokken voorbij het grootste gemeten molecuul.
In kernuren is één niveau ongeveer 344.000 (68.720 uren maal vijf threads): dat past in een gratis NWO-kleine aanvraag bij
SURF (tot 1.000.000 SBU). Of twee niveaus daarin passen hangt af van de niet gemeten prijs van het hogere niveau, en samen
met de breedte van voorstel A past het niet in één aanvraag.

## Goedkopere sneden

- **Alleen moleculen tot 26 atomen:** 872 van de 1.006 moleculen voor 61 % van de prijs.
- **Een deelverzameling per familie:** ongeveer 30 moleculen dekken een familie (onze eerdere telling voor harmonische labels);
  of dat voor het anharmonische deel ook geldt, is niet gemeten.

## Wat niet gemeten is

- De prijs van het hogere niveau. Een ωB97X-Hessiaan is duurder dan een B3LYP-Hessiaan; de verhouding op één rooster hebben we
  niet uitgelezen. "Orde € 10.000" is daarom een orde van grootte.
- Of het netwerk het anharmonische deel leert, en hoe goed. Er is geen netwerk op zulke labels getraind.
- Waar VPT2 zelf faalt. Voor trillingen uit het vlak van vlakke moleculen geeft VPT2 geen betrouwbare verschuiving; een label
  uit VPT2 erft dat. Het voorstel geldt dus eerst voor de trillingen in het vlak en de CH-strekken.
- De plaatsvervanger is geen CCSD(T): dit voorstel verbetert het anharmonische deel op DFT-niveau en staat los van voorstel A.

## Ons voorstel

Eerst een proef op twee kleine moleculen op beide niveaus (uren, geen dagen), die de verhouding van de twee niveaus en de hele
keten van label tot training laat zien. Daarna de snede tot 26 atomen, en de grotere moleculen alleen als de proef en de eerste
training het rechtvaardigen.

## De vraag aan u

Is een netwerk dat de anharmonische verschuiving zelf leert u de rekentijd waard naast de CCSD(T)-ankers, of blijft de
aparte VPT2-stap voor u voldoende?

## Waar het staat

`probes/results_m1/geometry_label_2026-12-20/anharmonic_label_price.py` en `.txt` in `thebreadishard/udacity-capstone-plan`, onder
`plans/05_delta-probed-ir-pipeline/`.
