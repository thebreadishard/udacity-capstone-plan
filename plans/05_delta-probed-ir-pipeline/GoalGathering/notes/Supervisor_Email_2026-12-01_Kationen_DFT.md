# Aanvulling op de DFT-mail: de kationen — concept van 1 december 2026 (tweede versie, op de nieuwe lijst)

*Concept, niet verzonden; de gebruiker verstuurt zelf (TASKS 121). Het is een aanvulling op e-mail 1 van
`Supervisor_Emails_2026-11-29.md` (de DFT van 421 neutrale moleculen uit het budget van 2026), over rekenbudget, niet over
resultaten.*

*De lijst waar de mail op rust is op 1 december opnieuw gemaakt en is een voorstel dat de gebruiker nog moet goedkeuren:
`probes/results_m1/cation_list_2026-12-01/cation_list_proposal.csv` (met `survey.txt` en het script als tekstbestand ernaast).
De regel: kationen van neutrale moleculen die vandaag in het corpus gerekend zijn; alleen C, H, N, O, P, S (de reikwijdte van
25 november; in de praktijk C, H, N, O, S, want van fosfor is nog geen neutraal molecuul gerekend); ingedeeld in de soorten
van de lijst van 600; per soort aangevuld tot dertig kationen, de al gerekende meegeteld; binnen een soort gespreid over de
groottes; tot 30 atomen en 16 GB, voor de zuivere PAK's tot 45 atomen en 32 GB. Uitkomst: 252 kationen, 9–44 atomen
(mediaan 23), 770 laptopuren op 6 threads = ongeveer 4.600 core-uren, per kation 0,5–12,8 uur (mediaan 3,0); grootste
geheugenpiek 24,4 GB (een zuivere PAK; de andere soorten blijven onder 16 GB). De tijden en pieken komen uit een fit op 27
gemeten kation-runs van 100–260 basisfuncties; de grootste kationen van de lijst hebben er 452, dus daar is het een
extrapolatie. Na deze lijst hebben negen soorten dertig kationen, de zuivere PAK's 21, de ketonen 2 en de ringketonen en
chinonen geen: daarvan is het neutrale molecuul nog niet gerekend (dat komt met de DFT van de 421). De vorige lijst (30
oktober, 415 kationen) bevatte 101 kationen met fluor of chloor en volgde de oude indeling, zonder zuurstof- en zwavelringen.*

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

**Waarvoor.** Het netwerk heeft tot nu toe ruim duizend neutrale moleculen gezien en vijftig kationen, waarvan geen enkele
met een zuurstof- of zwavelring. Met deze groep rust de voorspelling voor geladen moleculen per soort op evenveel voorbeelden.

**Rekentijd.** Ongeveer 4.600 core-uren; per kation een half uur tot dertien uur op 6 cores, mediaan drie uur. De schatting
komt uit de gemeten tijden van 27 kationen op mijn laptop; voor de grootste is het een extrapolatie en op het cluster kan
het afwijken. Samen met de 4.500 core-uren van de vorige mail is het ongeveer 9.000 core-uren.

**Wat één taak nodig heeft.** Zoals in de vorige mail: één molecuul per taak, 8 cores, de taken onafhankelijk van elkaar en
per molecuul te hervatten. Geheugen: 16 GB per taak is genoeg, behalve voor de vijftien zuivere PAK's, waar de grootste naar
schatting 24 GB vraagt; daarvoor 32 GB per taak.

Deze groep hangt nergens van af: ze kan tegelijk met de neutrale moleculen lopen of erna.

Groet,
Frederic
