# Twee e-mails aan de supervisor — concept van 29 november 2026

*Concept, niet verstuurd. De gebruiker verstuurt zelf. Alle rekentijden en bedragen zijn schattingen. Bijlagen bij beide:
de lijst van 600 als Excel-bestand (`Supervisor_List_600_2026-11-29.xlsx`, in deze map) en het voorstel van één pagina
(`Supervisor_Proposal_Reference_Hessians_2026-11-29.md`).*

---

## E-mail 1 — de vervolgmail: wat we met het budget van 2026 doen

*Gaat ná de Snellius-mail (e-mail 2 hieronder, door de gebruiker gepland voor 30 november 08:00). Herschreven op 29 november,
twee keer: de Snellius-mail zegt dat alle CCSD(T)- en MP2-berekeningen in één aanvraag passen; deze mail zegt wat we met het
budget zouden willen, zonder vragen, en legt de richting vast.*

**Onderwerp:** Vervolg op Snellius: DFT-berekeningen uit het budget van 2026

Beste [naam],

In mijn vorige mail stond dat alle CCSD(T)- en MP2-berekeningen van de lijst in één Snellius-aanvraag passen. Daarmee ligt
ook de richting vast: vanaf nu werken we aan één doel, het netwerk trainen tot 2 cm⁻¹ per soort trilling tegen de nieuwe
CCSD(T)-referenties.

Van het resterende budget van 2026 is dan maar een klein deel nodig. We zouden het graag gebruiken voor de DFT-berekeningen
van de moleculen van de lijst die ze nog niet hebben. Hieronder wat je nodig hebt als je er een aanvraag voor moet invullen.

**Welke moleculen.** 421 van de 600 moleculen van de lijst; in het Excel-bestand zijn het de rijen met "DFT aanwezig: nee".
Aromatisch, neutraal, gesloten schil, van C, H, N, O, P en S, 9 tot 30 atomen (mediaan 17). Naar soort: 145 met stikstof
(94 in de ring, 51 in een zijgroep), 80 carbonylen, 57 met zuurstof buiten een carbonyl, 36 met zwavel, 50 met fosfor en
53 koolwaterstoffen zonder heteroatoom.

**Wat we per molecuul berekenen.**
1. De geometrie, geoptimaliseerd met B3LYP/6-31G* (psi4).
2. Op die geometrie de harmonische Hessiaan en de dipoolafgeleiden, analytisch, met B3LYP/6-31G* en met ωB97X/6-31G* (PySCF).

**Waarvoor.** De B3LYP-geometrie is het punt waarop later de CCSD(T)-Hessiaan wordt berekend. De B3LYP-Hessiaan is de invoer
van het netwerk: dat is wat het naar CCSD(T) corrigeert. De ωB97X-Hessiaan gebruiken we als plaatsvervanger voor CCSD(T),
om vooraf te zien of de lijst goed is samengesteld.

**Rekentijd.** Ongeveer 540 taak-uren van 8 cores, dus ongeveer 4.500 core-uren. Per molecuul 6 minuten tot 7 uur, mediaan
een uur. De schatting komt uit de gemeten tijden van 705 moleculen die we met dezelfde methode al hebben gerekend, tot en
met 30 atomen. Het optimaliseren komt erbij en is klein: op de veertien ringen van vorige week 13 tot 19 seconden tegen
800 tot 1.500 seconden voor de Hessianen.

**Wat één taak nodig heeft.** Eén molecuul per taak, 8 cores, de taken onafhankelijk van elkaar en per molecuul te
hervatten. Geheugen: gemeten 1,2 tot 1,7 GB bij 7 tot 10 atomen en 3 tot 4 GB bij 16 tot 18 atomen; voor de grootste (30 atomen)
niet gemeten, naar schatting rond 10 GB. Met 16 GB per taak is er ruimte.
Uitvoer: enkele MB per molecuul. Software: psi4 en PySCF, beide open source, in een eigen Conda-omgeving, geen licentie.

Het voorstel en de lijst zaten bij mijn vorige mail.

Groet,
Frederic

---

## E-mail 2 — de aanvraag voor Snellius

**Onderwerp:** Snellius: de aanvraag veld voor veld

Beste [naam],

De aanvraag voor rekentijd op Snellius is een online formulier bij SURF ('Small Compute applications (NWO)'):
https://servicedesk.surf.nl/jira/plugins/servlet/desk/portal/12/create/55 . Het formulier zegt dat master- en
bachelorstudenten niet mogen aanvragen; de aanvraag moet dus op jouw naam, met mij als gebruiker van het project. Een kleine
aanvraag gaat tot 1.000.000 core-uren, kost niets en geeft volgens SURF binnen één tot twee weken toegang.

Ik heb de aanvraag geschreven voor de hele lijst: 578 moleculen, geschat op 780.000 core-uren. De marge onder de
1.000.000 is ongeveer een kwart; bij acht gemeten moleculen lag de werkelijke tijd tussen 0,7 en 1,6 keer onze schatting.
Valt het tegen, dan vangt het budget van de universiteit dat op.

Wat erin zit: 578 kleine aromatische moleculen van 9 tot 30 atomen, opgebouwd uit C, H, N, O, P en S. Ingedeeld naar
hun hoofdkenmerk zijn het 207 moleculen met stikstof (in de ring of in een zijgroep), 107 carbonylen, 86 met zuurstof
buiten een carbonyl, 56 met zwavel, 50 met fosfor en 72 koolwaterstoffen zonder heteroatoom. De hele lijst, met per
molecuul de soort en de geschatte rekentijd, staat in het Excel-bestand.

Eén keuze vooraf. De MP2-stap rekenen we met een gradiënt die we zelf voor PySCF hebben geschreven en die nog niet in een
officiële versie zit: een voorbereidende wijziging is door de beheerders van PySCF goedgekeurd, de gradiënt zelf dienen we
nog in. We kunnen (a) nu aanvragen en onze eigen build op Snellius installeren, wat SURF's documentatie toestaat, of
(b) wachten tot de gradiënt in een nieuwe versie van PySCF zit; dan is de installatie eenvoudiger, maar die datum hebben
we niet in de hand. Mijn voorkeur is (a), met psi4 als gecontroleerd alternatief: beide programma's geven dezelfde
Hessiaan (hooguit 0,023 cm⁻¹ verschil op pyridine), onze code is ruim vier keer zo snel.

Hieronder per veld wat je kunt invullen. De Engelse teksten kun je plakken.

**Title/Degree, First name, Last name, E-mail address, Phone, Function, Institute, Department** — jouw gegevens.

**For this application** — 'I declare that I have a permanent contract with my institution or I have a tenure track
agreement', als dat jouw aanstelling is.

**SURF contact** — leeg laten.

**Title of the project**

> Coupled-cluster reference force fields for a machine-learned correction of the infrared spectra of aromatic molecules

**Scientific Area** — een keuzelijst: chemie (theoretisch/computationeel) of sterrenkunde, wat bij jouw werk past.

**NWO or ZonMW number for project** — het nummer van je meest recente verwante NWO-subsidie, als die er is.

**Reference number of a previous grant** — leeg laten; het is geen voortzetting.

**Local facilities** — dit veld vraagt waarom de lokale faciliteiten niet volstaan. Een concept, aan te passen aan wat de
universiteit heeft:

> The project needs about 780,000 core-hours within a year, as 578 independent calculations of 16 cores each, the largest
> with more than 32 GB of memory. Our own means so far are rented 16-core cloud servers, on which the first 22 molecules
> were computed; the full set exceeds that budget many times over and the capacity available to us locally.

**Scientific project description**

> Infrared spectra of polycyclic aromatic hydrocarbons and their nitrogen-, oxygen-, sulfur- and phosphorus-containing
> relatives are needed to interpret astronomical observations, including those of JWST. Density-functional harmonic
> frequencies are affordable for molecules of this kind but are off by tens of cm⁻¹; coupled-cluster frequencies are
> accurate but affordable only for small molecules.
>
> We train a neural network that corrects a B3LYP force constant matrix (Hessian) towards a CCSD(T)-quality one. The
> network learns from reference Hessians of small aromatic molecules and is then applied to larger ones. Its target is an
> error of 2 cm⁻¹ per kind of vibration against the reference level. In a rehearsal with ωB97X as a stand-in reference,
> the error of the hardest kind (C–H out-of-plane bending) fell from 3.5 cm⁻¹ with 100 training molecules to 2.9 with 200;
> extrapolated, 2 cm⁻¹ needs about 520 to 550 molecules.
>
> We therefore compute a designed set of 600 reference Hessians at CCSD(T)/cc-pVDZ with an MP2 basis-set correction to
> ano-pVQZ: aromatic molecules of C, H, N, O, P and S, 114 to 315 cc-pVDZ basis functions, chosen by class (heteroatom in
> the ring or in a side group, carbonyls, unsubstituted PAHs). Twenty-two of them exist or are being computed on our own
> means; this application covers the other 578. The reference set, the network and the code will be published openly.

**Technical project requirements**

> One calculation is the Hessian of one molecule, built from finite differences of analytic gradients: the
> symmetry-unique displacements of 6N (N atoms) CCSD(T)/cc-pVDZ gradients, and the same displacements at density-fitted
> MP2 in the cc-pVDZ and ano-pVQZ basis sets. Every gradient is an independent, restartable job; a molecule's finished
> gradients are kept, so a job that reaches the wall-time limit loses one gradient at most. Molecules are independent of
> each other.
>
> A typical job uses 16 cores (CCSD(T)) or 4 cores (MP2). A CCSD(T) gradient takes from half an hour to several hours; a
> whole molecule takes from about 25 to about 15,600 core-hours, median about 670. Memory: molecules of up to 250 basis
> functions fit the 32 GB of the servers we rent now; the 16 largest, up to 315 basis functions, need more, which we would
> measure on a fat node first. Scratch on the node's local disk: up to roughly 100 GB per job, removed at the job's end.
> Output: under 1 GB per molecule, under 200 GB in total, copied to our own storage as each molecule finishes; no
> long-term storage at SURF is needed.
>
> Total: 578 molecules, estimated at 780,000 core-hours on thin nodes. On eight molecules measured so far the real time
> was 0.7 to 1.6 times our estimate, and the largest molecules will run on fat nodes at a higher rate. We therefore
> request 1,000,000 SBU on Snellius, CPU only, no GPU.
>
> Software: PySCF (open source), built by us from source in our own space, with our own analytic DF-MP2 gradient, which
> we are contributing to PySCF and which is not yet in a release; Python 3.12 with NumPy, SciPy and h5py in a virtual or
> Conda environment; compilers and CMake from the system's modules. Psi4 (Conda package) as a second program for
> cross-checks. No licensed software.
>
> From SURF we ask no development work: advice on the partition for the high-memory jobs and on submitting many small
> jobs (job arrays) within the queue limits.

**Start of the project / End of the project** (formaat d/MMM/yyyy) — een voorstel: 1/Feb/2027 tot 31/Jan/2028. Een kleine
toekenning loopt hooguit een jaar en het werk moet binnen twee maanden na de toekenning beginnen.

**Can we make this information public on the SURF/NWO website?** — jouw keuze; in de teksten staat niets vertrouwelijks.

**Will you be processing Personal Data in your project?** — No.

**Resources** — Snellius.

**SANE project type, Additional storage services, Type of tape** — leeg laten.

**Do you wish to receive a monthly usage report?** — Yes.

Twee dingen weet ik nog niet en zou ik bij SURF navragen voordat je indient: of een student van een andere instelling
gebruiker mag zijn op jouw project, en hoeveel geheugen de zestien grootste moleculen nodig hebben (dat meten we eerst op
één node).

Groet,
Frederic
