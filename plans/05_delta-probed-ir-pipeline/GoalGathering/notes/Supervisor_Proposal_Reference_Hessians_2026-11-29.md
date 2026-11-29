# Voorstel: welke referentie-Hessianen, met welke methode en welke software

*Concept van 29 november 2026, voor de supervisor. Alle bedragen en rekentijden zijn schattingen.*

Het voorstel in één zin. We stellen een lijst voor van 600 moleculen met elk een CCSD(T)-referentie-Hessiaan, te maken in
twee stappen: de 280 tot 320 goedkoopste nu, de overige grotere via een aanvraag voor Snellius; de methode is
CCSD(T)/cc-pVDZ plus een basissetstap uit MP2, de software is PySCF.

Waarom 600. Het doel is 2 cm⁻¹ per soort vibratie tegen de berekende referentie. In onze oefening met ωB97X als
plaatsvervanger daalde de fout van de C–H-buiging uit het vlak van 3,5 cm⁻¹ bij 100 moleculen naar 2,9 bij 200 (rms, op
moleculen waarop het netwerk niet getraind is). Doorgetrokken komt 2,0 bij ongeveer 520 tot 550 moleculen; voorbij 200 is
dat niet gemeten. 600 laat daar ruimte boven.

Welke moleculen. Aromatische moleculen van C, H, N, O en S, neutraal, van 114 tot 315 basisfuncties in cc-pVDZ (benzeen
tot trifenyleen). Verdeeld naar wat het netwerk moet leren: stikstof in de ring 170, koolwaterstoffen met een zijgroep 75,
stikstof in een zijgroep 75, carbonylen 117 (waarvan 70 aldehyden, verder ketonen en chinonen), zuurstof in de ring 45,
zuurstof in een zijgroep 45, zwavel in de ring 40, zwavel in een zijgroep 20, onvertakte PAK's 13. Daarvan hebben of maken we
er 22; te maken zijn er 578. Zestien plaatsen zijn bewust voor de grootste moleculen, om de stap naar groter te kunnen
meten. De volledige lijst met naam, structuur en geschatte rekentijd per molecuul sturen we mee. Fosfor staat er nog niet
op: welke fosforverbindingen zijn voor u het belangrijkst?

Methode. Per molecuul de Hessiaan uit eindige verschillen van analytische CCSD(T)/cc-pVDZ-gradiënten (bevroren kern), plus
het verschil tussen MP2/ano-pVQZ en MP2/cc-pVDZ, met dichtheidsfitting. Gecontroleerd op pyridine: de MP2-stap met en
zonder dichtheidsfitting verschilt 0,04 tot 0,26 cm⁻¹ (rms per soort vibratie), en de Hessiaan volgt de symmetrie van het
molecuul tot 1·10⁻⁵ a.u. De ano-pVQZ-stap verschuift pyridines banden ongeveer 5 cm⁻¹ (rms) ten opzichte van dezelfde stap
met cc-pVTZ, uit het vlak omhoog; dat is de richting die Semidalas en Martin voor benzeen vinden
([doi 10.1080/00268976.2023.2263593](https://doi.org/10.1080/00268976.2023.2263593)). Of het een verbetering is tegen
experiment, meten we op veertien ringen met gemeten gasfasespectra; die rekenen nu.

Software. PySCF voor beide delen, open source. De CCSD(T)-gradiënt gebruiken we al; onze correcties daarop zijn in
PySCF opgenomen. Voor de MP2-stap hebben we zelf een analytische gradiënt voor PySCF geschreven, die nog niet in de
officiële versie zit. Die geeft dezelfde Hessiaan als psi4: de frequenties verschillen hooguit 0,023 cm⁻¹ op pyridine en
0,001 cm⁻¹ op thiazool, in ano-pVQZ. Op dezelfde laptop kost één gradiënt 185 s tegen 930 s met psi4 (benzeen) en 1.160 s
tegen 2.706 s (naftaleen). De meting op een server loopt vandaag. psi4 blijft de gecontroleerde terugvaloptie.

Rekentijd en kosten. De 578 moleculen samen: ongeveer 980.000 core-uren (bij acht gemeten moleculen lag de
werkelijke tijd tussen 0,7 en 1,6 keer onze schatting). Met € 1.500 tot 2.000 op de gehuurde servers die we nu
gebruiken (16 cores, € 0,21 per uur) zijn dat 115.000 tot 154.000 core-uren: de 283 tot 320 goedkoopste moleculen, alle
soorten vertegenwoordigd, tot ongeveer 190 basisfuncties. De overige 260 tot 295, de grotere, vragen ongeveer 825.000 tot
865.000 core-uren. Dat is de orde van een kleine NWO-aanvraag voor Snellius: tot 1.000.000 core-uren, kosteloos, volgens
SURF binnen twee weken beslist, met de handtekening van een vaste onderzoeker; hoeveel de
grootste moleculen door hun geheugen extra kosten, weten we nog niet. Volgens SURF's documentatie installeren
gebruikers er hun eigen software; wij hebben dat nog niet geprobeerd. Via het contract van de universiteit met SURF kost
rekentijd € 17 per 1.000 core-uren: 88.000 tot 118.000 core-uren voor hetzelfde bedrag. De snelheid van de cores is tussen
de drie plekken niet vergeleken.

Volgorde. Eerst de goedkoopste 280 tot 320, waar u dat het liefst laat rekenen. Bij 200 en bij 300 moleculen meten we
de fout opnieuw, zodat de aanvraag voor de rest op een gemeten curve rust in plaats van op een doorgetrokken lijn.
