# Literatuur: één regel per punt, voor de dia van 20 januari 2027

TASKS 308. Uit `Literature_2026-11-25_Supervisor_Papers.md` en `Literature_2026-12-20_Abundances_Size_Carbonyl.md`; daar staat
per artikel wat zelf gelezen is en wat niet. Elke DOI is op 21 december 2026 bij Crossref nagekeken. Niet verstuurd.

## De regels

1. **Welke elementen.** Per koolstofatoom zijn er 1,70 zuurstof-, 0,23 stikstof- en 0,046 zwavelatomen; fosfor is 1 op 1.100,
   chloor 1 op 1.400, fluor 1 op 11.500 ([Asplund 2021](https://doi.org/10.1051/0004-6361/202140445)). Onze lijst weegt N en O
   het zwaarst, dan S en P; F en Cl doen niet mee.
2. **Hoe groot.** In de Orion Bar is de gemiddelde PAK 60 tot 74 koolstofatomen groot
   ([Maragkoudakis 2026](https://doi.org/10.1051/0004-6361/202556975)): een gemiddelde uit een fit met harmonische, geschaalde
   spectra, geen bovengrens. Onze lijst gaat tot coroneen (24 C); de groottetest op DFT-niveau zegt iets over wat daarboven ligt.
3. **De band bij 6,0 µm.** Hij ligt op 6,024 µm (1660 cm⁻¹) en wordt toegeschreven aan de C=O-strek van geconjugeerde carbonylen;
   de waarnemers schrijven dat de kwantumchemie er weinig naar heeft gekeken
   ([Chown 2024](https://doi.org/10.1051/0004-6361/202346662)). Onze lijst heeft 10 chinonen en 15 ringketonen.
4. **Eerst combinatiebanden uitsluiten.** Bij indeen bestaan enkele banden van de groep bij 6,2 µm voor meer dan 85 % uit
   combinatiebanden ([Fleming 2026](https://doi.org/10.1063/5.0331629)). Onze anharmonische stap geeft alleen fundamentelen en
   kan dat nog niet laten zien.
5. **De basis voor trillingen uit het vlak.** cc-pVTZ geeft de ringplooiing en de CH-wip van benzeen 30 tot 40 cm⁻¹ te laag, een
   ANO-basis herstelt dat ([Martin, Taylor en Lee 1997](https://doi.org/10.1016/s0009-2614(97)00735-5)), en het geldt voor
   aromaten in het algemeen ([Moran 2006](https://doi.org/10.1021/ja0630285)). Ons recept neemt daarom ano-pVQZ in de MP2-stap:
   op benzeen van 30,2 naar 7,1 cm⁻¹.
6. **Ons recept naast het aanbevolen zuinige recept.** Dat houdt CCSD(T) in een triple-zeta-basis aan, met MP2 voor de
   basissetlimiet en de kern-valentieterm ([Puzzarini 2019](https://doi.org/10.1021/acs.chemrev.9b00007)). Wij hebben CCSD(T)
   in double-zeta met een MP2-stap naar ano-pVQZ en geen kern-valentieterm: triple-zeta in het CCSD(T)-deel is voor honderden
   moleculen niet te betalen.
7. **Waartegen 2 cm⁻¹ geldt.** Voor PAK's tot 33 atomen meldt de literatuur tegen experiment afwijkingen van gewoonlijk 5 tot 10
   cm⁻¹ ([Barone 2026](https://doi.org/10.1063/5.0313437)). Onze 2 cm⁻¹ is de fout van het netwerk tegen onze eigen referentie,
   niet tegen experiment.

## Niet opgenomen, en waarom

- De twee coroneentrillingen met een grote positieve anharmonische verschuiving (punt 5 van de korte lijst van 25 november): dat
  is een vraag over onze VPT2-stap, geen literatuurpunt voor deze dia.
- De correctie op dia 19 van november (JCP 165, 034104 is van Fleming, niet van Mackie): dat hoort bij de dia's zelf, niet bij deze lijst.

## Niet gedaan

- Hoeveel N, O of S de dragers van de banden zelf bevatten: geen bron gevonden.
- De artikelen over grootte van vóór 2026 en het overzicht van Tielens 2026 voorbij de samenvatting.
- De andere toeschrijvingen van de band bij 6,0 µm (olefinisch C=C of C=N), uit de eerste hand gelezen.
