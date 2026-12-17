# Proposal: which reference Hessians, with which method and which software

*Draft of 29 November 2026. All amounts and computing times are estimates.*

The proposal in one sentence. A list of 600 molecules, each with a CCSD(T) reference Hessian, to be computed in one
application for Snellius, with the 2026 budget for the DFT calculations; the method is CCSD(T)/cc-pVDZ plus a basis-set
step from MP2, the software is PySCF.

Why 600. The aim is 2 cm⁻¹ per kind of vibration against the computed reference. In a rehearsal with ωB97X as the
stand-in, the error of the C–H out-of-plane bend fell from 3.5 cm⁻¹ with 100 molecules to 2.9 with 200 (rms, on molecules
the network was not trained on). Extrapolated, 2.0 is reached at about 520 to 550 molecules; beyond 200 this has not been
measured. 600 leaves room above that.

Which molecules. Aromatic molecules of C, H, N, O, P and S, neutral, of 114 to 315 basis functions in cc-pVDZ (benzene to
triphenylene). Divided by what the network has to learn: nitrogen in the ring 140, hydrocarbons with a side group 65,
nitrogen in a side group 75, carbonyls 107 (60 of them aldehydes, the rest ketones and quinones), oxygen in the ring 45,
oxygen in a side group 45, sulfur in the ring 40, sulfur in a side group 20, phosphorus in the ring 30 (phosphinines and
phospholes), phosphorus in a side group 20 (phosphines), unsubstituted PAHs 13. Of these, 22 have been computed or are
being computed; 578 remain to be made. Sixteen places are deliberately for the largest molecules, so that the step to
larger sizes can be measured. The full list with name, structure and estimated computing time per molecule is attached.
Phosphorus is new in this project: the fifty phosphorus molecules have no DFT calculation yet and the network does not
know the element yet. They are compounds of trivalent phosphorus only; phosphine oxides and phosphonates are not included.

Method. Per molecule, the Hessian from finite differences of analytic CCSD(T)/cc-pVDZ gradients (frozen core), plus the
difference between MP2/ano-pVQZ and MP2/cc-pVDZ, with density fitting. Checked on pyridine: the MP2 step with and without
density fitting differs by 0.04 to 0.26 cm⁻¹ (rms per kind of vibration), and the Hessian follows the molecule's symmetry
to 1·10⁻⁵ a.u. The ano-pVQZ step shifts pyridine's bands by about 5 cm⁻¹ (rms) relative to the same step with cc-pVTZ,
upwards for the out-of-plane modes; that is the direction Semidalas and Martin find for benzene
([doi 10.1080/00268976.2023.2263593](https://doi.org/10.1080/00268976.2023.2263593)). Whether it is an improvement
against experiment is measured on fourteen rings with measured gas-phase spectra. Their calculations are finished; the
comparison with the measured bands follows.

Software. PySCF for both parts, open source. The CCSD(T) gradient is already in use; this project's corrections to it have
been merged into PySCF. For the MP2 step an analytic gradient for PySCF was written in this project, which is not yet in
the official release. It gives the same Hessian as psi4: the frequencies differ by at most 0.023 cm⁻¹ on pyridine, 0.001
on thiazole and 0.005 on furan, in ano-pVQZ. In that basis set this code is four times as fast: on the same server, with
the same four threads, a row of furan's Hessian takes about 210 s against about 830 s with psi4. In cc-pVTZ the two are
equally fast; the difference comes from PySCF's integral library, which handles a generally contracted basis set such as
ano-pVQZ better ([doi 10.1002/jcc.23981](https://doi.org/10.1002/jcc.23981)). PySCF is therefore the proposal; the costs
below are computed at that speed. psi4 remains the verified fallback.

Computing time and cost. The 578 molecules together need about 780,000 core-hours (on eight measured molecules the actual
time was between 0.7 and 1.6 times the estimate). That fits one small NWO application for Snellius: up to 1,000,000
core-hours, free of charge, access within one to two weeks according to SURF, to be submitted by a researcher with a
permanent position. A draft with a text for each field of the form is attached. The margin is about a quarter. According
to SURF's documentation users install their own software there; this has not been tried yet.

The 2026 budget. Only a small part of it is then needed: the DFT calculations of the 421 molecules of the list that do not
have them yet (geometry, B3LYP and ωB97X Hessian), about 4,500 core-hours plus the geometry optimisations. With ωB97X as
the stand-in, those calculations show in advance whether the list is well composed.

Order. The cheapest molecules first, the largest last. At 200 and at 300 molecules the error is measured again; it is then
clear whether 600 are needed or the aim is reached earlier.
