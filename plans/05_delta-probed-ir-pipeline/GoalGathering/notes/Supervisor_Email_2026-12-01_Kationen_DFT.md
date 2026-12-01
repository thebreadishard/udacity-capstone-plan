# Aanvulling op de DFT-mail: de kationen — concept van 1 december 2026 (derde versie, op de definitieve lijst)

*Concept, niet verzonden; de gebruiker verstuurt zelf (TASKS 121). Het is een aanvulling op e-mail 1 van
`Supervisor_Emails_2026-11-29.md` (de DFT van 421 neutrale moleculen uit het budget van 2026), over rekenbudget, niet over
resultaten.*

*De lijst: `modules/05_support_predictor/out/anchor_plan/cation_list_2026-12-01c/cation_list.csv` met `cation_list.md`, gemaakt
door `probes/cation_list_by_kind.py` (in de hoofdlijn sinds 1 december, door twee onafhankelijke reviewers gelezen, 36 tests).
De regel, goedgekeurd door de gebruiker op 1 december: kationen van neutrale moleculen die vandaag in het corpus gerekend zijn
en die de lijst van 600 zou toelaten (C, H, N, O, P, S; geen formele lading in de schrijfwijze, dus geen nitrogroepen; alleen
vijf- en zesringen; geen beweeglijke waterstof in de minder stabiele vorm, voor kationen ook geen hydroxy- of
mercaptogroep op een aromatische vijfring en geen enol); per soort aangevuld tot dertig kationen, de al gerekende meegeteld;
binnen een soort gespreid over de groottes; tot 30 atomen en 16 GB, voor de zuivere PAK's tot 45 atomen en 32 GB, met de
geheugengrens tegen de schatting maal de grootste gemeten afwijking (1,28). Uitkomst: 253 kationen, 9–44 atomen (mediaan 23);
ongeveer 910 laptopuren op 6 threads = ongeveer 5.500 core-uren volgens de fit, 3.100 tot 9.500 als alle kationen zo ver van
de fit zouden lopen als de snelste of de traagste gemeten run; per kation 0,5–17 uur, mediaan 3,5. De fit rust op 25 gemeten
kation-runs tot 243 basisfuncties (twee runs zijn weggelaten: één hervat, één vastgelopen); 66 kationen van de lijst zijn
groter, dus daar is het een extrapolatie. Zeven kationen zitten als extrapolatie boven 90 % van hun geheugengrens (één
zuivere PAK op 31,3 GB, zes andere op 14,5–15,8 GB): ze blijven op de lijst omdat grote kationen het schaarsst zijn, en
krijgen bij het draaien meer geheugen dan de grens. Na deze lijst hebben negen soorten dertig kationen, de zuivere PAK's 19,
de ketonen 2; ringketonen, chinonen en fosfor nog geen, omdat het neutrale molecuul daarvan nog niet gerekend is (dat komt
met de DFT van de 421). De eerdere versies van vandaag (252 en 253 kationen) zijn vervangen: de eerste telde negen moleculen
dubbel.*

---

**Onderwerp:** Aanvulling op de DFT-berekeningen: kationen

Beste [naam],

Een korte aanvulling op mijn mail over de DFT-berekeningen uit het budget van 2026. Die ging over 421 neutrale moleculen.
We zouden er graag een tweede groep bij doen: de kationen van moleculen die we als neutraal molecuul al hebben gerekend.

**Welke moleculen.** Ongeveer 250 radicaalkationen (lading +1, doublet), van C, H, N, O en S, 9 tot 44 atomen (mediaan 23).
Ze volgen de indeling van de lijst van 600: per soort molecuul vullen we aan tot dertig kationen, gespreid over de groottes.
Bij de zuivere PAK's nemen we ook de grotere mee, tot 44 atomen.

**Wat we per kation berekenen.** Hetzelfde als voor de neutrale moleculen, nu als open-schilberekening: de geometrie, en op
die geometrie de harmonische Hessiaan, analytisch, met B3LYP/6-31G* en met ωB97X/6-31G* (PySCF).

**Waarvoor.** Het netwerk heeft tot nu toe ruim duizend neutrale moleculen gezien en enkele tientallen kationen, waarvan geen
enkele met een zuurstof- of zwavelring. Met deze groep rust de voorspelling voor geladen moleculen per soort op evenveel
voorbeelden.

**Rekentijd.** Naar schatting 5.500 core-uren, met een onzekerheid van ongeveer een factor twee naar beide kanten; per kation
een half uur tot zeventien uur op 6 cores, mediaan drieënhalf uur. De schatting komt uit de gemeten tijden van 25 kationen
op mijn laptop; voor de grotere is het een extrapolatie. Samen met de 4.500 core-uren van de vorige mail is het ongeveer
10.000 core-uren.

**Wat één taak nodig heeft.** Zoals in de vorige mail: één molecuul per taak, 8 cores, de taken onafhankelijk van elkaar en
per molecuul te hervatten. Geheugen: 16 GB per taak is genoeg voor het grootste deel. Voor zes grotere kationen is 24 GB
veiliger, en voor de dertien zuivere PAK's 48 GB: de grootste komt naar schatting op ruim 30 GB, en die schatting ligt ver
boven wat we gemeten hebben.

Deze groep hangt nergens van af: ze kan tegelijk met de neutrale moleculen lopen of erna.

Groet,
Frederic
