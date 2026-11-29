# Voorstel: welke referentie-Hessianen, met welke methode en welke software

*Concept van 29 november 2026. Alle bedragen en rekentijden zijn schattingen.*

Het voorstel in één zin. Een lijst van 600 moleculen met elk een CCSD(T)-referentie-Hessiaan, te maken in
één aanvraag voor Snellius, met het budget van 2026 voor de DFT-berekeningen die eraan voorafgaan; de methode is
CCSD(T)/cc-pVDZ plus een basissetstap uit MP2, de software is PySCF.

Waarom 600. Het doel is 2 cm⁻¹ per soort vibratie tegen de berekende referentie. In een oefening met ωB97X als
plaatsvervanger daalde de fout van de C–H-buiging uit het vlak van 3,5 cm⁻¹ bij 100 moleculen naar 2,9 bij 200 (rms, op
moleculen waarop het netwerk niet getraind is). Doorgetrokken komt 2,0 bij ongeveer 520 tot 550 moleculen; voorbij 200 is
dat niet gemeten. 600 laat daar ruimte boven.

Welke moleculen. Aromatische moleculen van C, H, N, O, P en S, neutraal, van 114 tot 315 basisfuncties in cc-pVDZ (benzeen
tot trifenyleen). Verdeeld naar wat het netwerk moet leren: stikstof in de ring 140, koolwaterstoffen met een zijgroep 65,
stikstof in een zijgroep 75, carbonylen 107 (waarvan 60 aldehyden, verder ketonen en chinonen), zuurstof in de ring 45,
zuurstof in een zijgroep 45, zwavel in de ring 40, zwavel in een zijgroep 20, fosfor in de ring 30 (fosfinines en
fosfolen), fosfor in een zijgroep 20 (fosfines), onvertakte PAK's 13. Daarvan bestaan er 22 al of
worden ze nu berekend; te maken zijn er 578. Zestien plaatsen zijn bewust voor de grootste moleculen, om de stap naar groter te kunnen
meten. De volledige lijst met naam, structuur en geschatte rekentijd per molecuul is bijgevoegd. Fosfor is nieuw in dit project: de
vijftig fosformoleculen hebben nog geen DFT-berekening en het netwerk kent het element nog niet. Het zijn alleen
verbindingen met driewaardig fosfor; fosfine-oxiden en fosfonaten staan er niet bij.

Methode. Per molecuul de Hessiaan uit eindige verschillen van analytische CCSD(T)/cc-pVDZ-gradiënten (bevroren kern), plus
het verschil tussen MP2/ano-pVQZ en MP2/cc-pVDZ, met dichtheidsfitting. Gecontroleerd op pyridine: de MP2-stap met en
zonder dichtheidsfitting verschilt 0,04 tot 0,26 cm⁻¹ (rms per soort vibratie), en de Hessiaan volgt de symmetrie van het
molecuul tot 1·10⁻⁵ a.u. De ano-pVQZ-stap verschuift pyridines banden ongeveer 5 cm⁻¹ (rms) ten opzichte van dezelfde stap
met cc-pVTZ, uit het vlak omhoog; dat is de richting die Semidalas en Martin voor benzeen vinden
([doi 10.1080/00268976.2023.2263593](https://doi.org/10.1080/00268976.2023.2263593)). Of het een verbetering is tegen
experiment, wordt gemeten op veertien ringen met gemeten gasfasespectra. Hun berekeningen zijn klaar; de vergelijking met de
gemeten banden volgt.

Software. PySCF voor beide delen, open source. De CCSD(T)-gradiënt is al in gebruik; de correcties daarop uit dit project zijn in
PySCF opgenomen. Voor de MP2-stap is in dit project een analytische gradiënt voor PySCF geschreven, die nog niet in de
officiële versie zit. Die geeft dezelfde Hessiaan als psi4: de frequenties verschillen hooguit 0,023 cm⁻¹ op pyridine,
0,001 op thiazool en 0,005 op furaan, in ano-pVQZ. In die basisset is deze code vier keer zo snel: op dezelfde server, met
dezelfde vier threads, kost een rij van furaans Hessiaan ongeveer 210 s tegen ongeveer 830 s met psi4. In cc-pVTZ zijn
de twee even snel; het verschil komt van de integraalbibliotheek van PySCF, die een algemeen gecontracteerde basisset als
ano-pVQZ beter afhandelt ([doi 10.1002/jcc.23981](https://doi.org/10.1002/jcc.23981)). Daarom is PySCF het voorstel; de
kosten hieronder zijn met die snelheid gerekend. psi4 blijft de gecontroleerde terugvaloptie.

Rekentijd en kosten. De 578 moleculen samen vragen ongeveer 780.000 core-uren (bij acht gemeten moleculen lag de
werkelijke tijd tussen 0,7 en 1,6 keer de schatting). Dat past in één kleine NWO-aanvraag voor Snellius: tot 1.000.000 core-uren, kosteloos, volgens SURF binnen één tot
twee weken toegang, in te dienen door een onderzoeker met een vaste aanstelling. Een concept met een tekst per veld van
het formulier is bijgevoegd. De marge is ongeveer een kwart. Volgens SURF's documentatie installeren gebruikers er hun
eigen software; dat is nog niet geprobeerd.

Het budget van 2026. Daarvan is dan maar een klein deel nodig: de DFT-berekeningen van de 421 moleculen van de lijst die
ze nog niet hebben (geometrie, B3LYP- en ωB97X-Hessiaan), ongeveer 4.500 core-uren plus het optimaliseren van de
geometrieën. Als dat nu al loopt, kan Snellius vanaf de eerste dag aan elk molecuul beginnen, en laat ωB97X als
plaatsvervanger vooraf zien of de lijst goed is samengesteld.

Volgorde. De goedkoopste moleculen eerst, de grootste het laatst. Bij 200 en bij 300 moleculen wordt de fout opnieuw gemeten;
dan is duidelijk of 600 nodig is of dat het doel eerder bereikt wordt.
