# Voorstel: het recept en de geometrie van een CCSD(T)-anker

Voor de supervisor, voor het gesprek van 20 januari 2027. Eén pagina. Het vervangt de vragen 2 en 3 van
`Composiet_Referentie_Voor_Supervisor_2026-11-25.md`: daar vroegen we wat u zou kiezen, hier staat wat we voorstellen en waarom.
Elk getal staat naast datgene waartegen het gemeten is. De ankers zelf worden pas na uw besluit berekend, alle opnieuw.

## 1. Het recept

    H = H[CCSD(T)/cc-pVDZ] + ( H[DF-MP2/ano-pVQZ] − H[DF-MP2/cc-pVDZ] )

Bevroren kern, centrale verschillen van analytische gradiënten (stap 0,005 bohr), gesloten schil. Nieuw tegenover november is
de basis van de MP2-stap: ano-pVQZ (Neese en Valeev 2011) in plaats van cc-pVTZ.

Waarom, op benzeen, tegen gepubliceerde harmonische CCSD(T)/ano-pV5Z-frequenties (Semidalas en Martin 2023), rms in cm⁻¹, met de
geometriecorrectie van november:

| MP2-stap naar | CH-strekken | uit het vlak | overig in het vlak |
|---|---|---|---|
| cc-pVTZ (het recept van november) | 7,6 | 30,2 | 8,9 |
| ano-pVQZ (dit voorstel) | 3,5 | 7,1 | 8,9 |

Het houdt op een tweede molecuul: bij naftaleen gaat de trilling B2g 770 van 32,6 onder naar 20,0 boven de gemeten fundamentele
(Martin, El-Yazal en François 1996), en alle 13 beoordeelde trillingen uit het vlak liggen boven hun fundamentele, zoals een
harmonische waarde hoort te liggen. Een grotere hulpbasis verandert daar geen beoordeelde trilling met meer dan 0,10 cm⁻¹.

Wat de stap niet herstelt: 7 tot 10 cm⁻¹ op de CH-wiptrillingen van benzeen. Die zitten in het CCSD(T)-deel in cc-pVDZ; twee
pogingen om ze goedkoop weg te nemen gaven geen winst (26 november).

## 2. De geometrie

**Het eigen minimum van de composiet**, niet de B3LYP-geometrie. De composietenergie is E[CCSD(T)/cc-pVDZ] + E[MP2/ano-pVQZ] −
E[MP2/cc-pVDZ]; haar gradiënt is de som van drie analytische gradiënten, en daarop optimaliseren we. Een harmonische analyse hoort
op een stationair punt van de energie waarvan ze de tweede afgeleide neemt.

Waarom niet de B3LYP-geometrie met een correctie achteraf, zoals in november: gemeten op 18 moleculen (12 tot 20 atomen) met onze
plaatsvervanger, ωB97X/6-31G* boven B3LYP/6-31G*:

| | verschil met de referentie op haar eigen minimum, rms |
|---|---|
| Hessiaan op de B3LYP-geometrie, zonder correctie | 10,6 cm⁻¹ (hoogstens 43; 820 trillingen) |
| idem, met de eerste-orde-geometriecorrectie | 2,4 cm⁻¹ |

De correctie laat dus meer over dan het hele doel van 2 cm⁻¹.

De prijs: op die 18 moleculen 3 tot 9 Newton-stappen, mediaan 4, en elke stap is één gradiënt. Een Hessiaan van N atomen is
tot 6N gradiënten; vier stappen zijn enkele procenten van een anker. Controle per anker: grootste gradiëntcomponent ≤ 10⁻⁶
Eh/bohr, geen imaginaire trilling, en de bindingslengten naast een gepubliceerde structuur waar die bestaat (voor benzeen Martin, Taylor en Lee 1997).

## 3. Wat het netwerk leert

Het netwerk blijft de B3LYP-geometrie en de B3LYP-Hessiaan lezen. Zijn doel wordt de referentie-Hessiaan van haar eigen minimum,
overgezet op de B3LYP-geometrie (massagewogen beste passing), min de B3LYP-Hessiaan daar. Die overzetting verliest 0,0016 cm⁻¹
rms en hoogstens 0,036 (822 trillingen). Het product drukt zo de frequenties van de referentie op haar eigen minimum af, zonder
dat minimum ooit te berekenen. De anharmonische stap verandert niet.

## Wat niet gemeten is

- De optimalisatie op CCSD(T)-niveau zelf. De 3 tot 9 stappen zijn van de plaatsvervanger; voor CCSD(T) meten we het op één klein
  molecuul.
- Of het netwerk het grotere doel van punt 3 even goed leert als het huidige. Het bewijs van 2 cm⁻¹ staat op labels van de
  B3LYP-geometrie. De verschuiving is systematisch (de bindingslengten verschillen van molecuul tot molecuul op dezelfde manier),
  wat ervoor pleit; het is beredeneerd, niet gemeten. Meten kan op de plaatsvervanger: ongeveer een week op twee servers.
- De 35 ankers die er liggen staan op de B3LYP-geometrie. Ze blijven een eigen set en worden niet met de nieuwe gemengd.

## De twee vragen aan u

1. Aanvaardt u dit recept en dit minimum als "CCSD(T)-niveau" voor de ankers van 2027?
2. Tegen welke gepubliceerde of gemeten waarden zou u het toetsen voordat de rekentijd wordt besteed?

## Waar het staat

In `thebreadishard/udacity-capstone-plan`, onder `plans/05_delta-probed-ir-pipeline/`:

- de MP2-stap op benzeen: `probes/results_m1/ano_step_benzene_2026-11-25/read.md`; op naftaleen:
  `probes/results_m1/ano_step_naphthalene_2026-11-26/read.md`; de hulpbasis:
  `GoalGathering/notes/Draft_2026-11-27_ANO_Step_Recipe_Change.md`;
- de geometrie en het label: `GoalGathering/notes/Design_2026-12-20_Reference_Geometry_And_Label.md`, met de tabel per molecuul in
  `probes/results_m1/geometry_label_2026-12-20/label_at_own_minimum.md`.

## Literatuur

- Semidalas en Martin, Mol. Phys. 122 (online 2023):
  [doi.org/10.1080/00268976.2023.2263593](https://doi.org/10.1080/00268976.2023.2263593)
- Neese en Valeev, J. Chem. Theory Comput. 7, 33 (2011): [doi.org/10.1021/ct100396y](https://doi.org/10.1021/ct100396y)
- Martin, El-Yazal en François, J. Phys. Chem. 100, 15358 (1996): [doi.org/10.1021/jp960598q](https://doi.org/10.1021/jp960598q)
- Martin, Taylor en Lee, Chem. Phys. Lett. 275, 414 (1997):
  [doi.org/10.1016/s0009-2614(97)00735-5](https://doi.org/10.1016/s0009-2614(97)00735-5)
