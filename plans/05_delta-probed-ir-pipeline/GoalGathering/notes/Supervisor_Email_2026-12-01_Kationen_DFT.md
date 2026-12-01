# Aanvulling op de DFT-mail: de kationen — concept van 1 december 2026

*Concept, niet verzonden; de gebruiker verstuurt zelf (TASKS 121). Het is een aanvulling op e-mail 1 van
`Supervisor_Emails_2026-11-29.md` (de DFT van 421 neutrale moleculen uit het budget van 2026), over rekenbudget, niet over
resultaten. Bronnen van de getallen: de goedgekeurde kandidatenlijst van 30 oktober
(`modules/05_support_predictor/out/anchor_plan/cation_candidates.csv`, 415 kationen), daaruit de 314 zonder fluor of chloor
(de reikwijdte van 25 november: C, H, N, O, P, S): 13–30 atomen, mediaan 23; 906 laptopuren op 6 threads = 5.437 core-uren,
per kation 0,8–5,3 uur, mediaan 3,0; grootste geheugenpiek 11,4 GB volgens de fit op 27 gemeten kation-runs; het netwerk
(v1.4) trainde op 50 kationen. Vóór verzenden te beslissen: de lijst is van 30 oktober en het corpus is sindsdien gegroeid —
opnieuw getrokken tegen het corpus van vandaag is de lijst korter (305 kationen, waarvan 217 zonder fluor of chloor, tot 39
atomen en 18,7 GB), dus het aantal in de mail is "ongeveer 300" en de definitieve lijst wordt vóór een run opnieuw gemaakt.
Fosfor zit er niet in: van de fosformoleculen is nog geen neutraal molecuul gerekend.*

---

**Onderwerp:** Aanvulling op de DFT-berekeningen: kationen

Beste [naam],

Een korte aanvulling op mijn mail over de DFT-berekeningen uit het budget van 2026. Die ging over 421 neutrale moleculen.
We zouden er graag een tweede groep bij doen: de kationen van moleculen die we als neutraal molecuul al hebben gerekend.

**Welke moleculen.** Ongeveer 300 radicaalkationen (lading +1, doublet) van aromaten uit onze dataset. Van C, H, N, O en S,
13 tot 30 atomen (mediaan 23).

**Wat we per kation berekenen.** Hetzelfde als voor de neutrale moleculen, nu als open-schilberekening: de geometrie, en op
die geometrie de harmonische Hessiaan, analytisch, met B3LYP/6-31G* en met ωB97X/6-31G* (PySCF).

**Waarvoor.** Het netwerk heeft tot nu toe ruim duizend neutrale moleculen gezien en vijftig kationen. Met deze groep
krijgen de meeste soorten moleculen in de dataset ook hun kation, zodat de voorspelling voor geladen PAK's op evenveel
voorbeelden rust als die voor neutrale.

**Rekentijd.** Ongeveer 5.500 core-uren; per kation 1 tot 5 uur op 6 cores, mediaan 3 uur. De schatting komt uit de gemeten
tijden van 27 kationen op mijn laptop, dus op het cluster kan het afwijken. Samen met de 4.500 core-uren van de vorige mail
is het ongeveer 10.000 core-uren.

**Wat één taak nodig heeft.** Zoals in de vorige mail: één molecuul per taak, 8 cores, de taken onafhankelijk van elkaar en
per molecuul te hervatten. Geheugen: voor het grootste kation naar schatting 11 tot 12 GB; met 16 GB per taak is er ruimte.

Deze groep hangt nergens van af: ze kan tegelijk met de neutrale moleculen lopen of erna.

Groet,
Frederic
